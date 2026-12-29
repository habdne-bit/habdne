"""Build the policy table from the frozen OpenAPI contract.

Ref: RFC-001 R10.2, R14.1-R14.3.

The contract is the authority; the policy table is derived from it rather than
transcribed beside it. Hand-maintaining a parallel table is exactly how a
policy silently drifts from the contract it is supposed to enforce.
"""
from __future__ import annotations

import copy
import decimal
import functools
import json
import math
import pathlib
import re
import uuid
from typing import Any

import yaml

from .policy import (
    CONTRACT_ROLE_EXCEPTIONS,
    PUBLIC_OPERATIONS,
    PolicyTable,
    RoutePolicy,
)
from .roles import Role

_METHODS = ("get", "put", "post", "delete", "patch", "options", "head", "trace")

#: The frozen contract, vendored unmodified. Never written to (R14.1).
CONTRACT_PATH = (
    pathlib.Path(__file__).resolve().parents[3]
    / "docs"
    / "handoff"
    / "05_API"
    / "openapi_v0.2.3.yaml"
)

#: Approved decisions that correct the frozen contract's declared roles.
#: The frozen file is never edited; this is the audited difference.
CORRECTIONS_PATH = (
    pathlib.Path(__file__).resolve().parents[3]
    / "docs" / "contract" / "CONTRACT_CORRECTIONS.yaml"
)


#: Approved contract ADDITIONS — operations the frozen contract does not have.
#: Distinct from the corrections overlay, which may only narrow.
ADDENDA_DIR = (
    pathlib.Path(__file__).resolve().parents[3] / "docs" / "contract" / "addenda"
)
_REPO_ROOT = pathlib.Path(__file__).resolve().parents[3]


class ContractError(RuntimeError):
    """The contract and the policy layer disagree. Fails at startup."""


@functools.cache
def load_addenda(directory: pathlib.Path | None = None) -> tuple[dict, ...]:
    """Every approved addendum, validated. Refuses to return a partial set.

    An addendum can only ADD. Each rule below exists so that this directory
    cannot become a quieter way to change the frozen contract than the
    decision process allows:

      * it names its decision and the Delta text it implements, and the
        Delta's sha256 must match — an edit to the approved wording without
        re-binding the addendum stops the service rather than drifting;
      * none of its operations may exist in the frozen contract, by
        operationId or by METHOD+PATH;
      * every operation is authenticated and carries `x-roles`;
      * no two addenda declare the same operation.
    """
    import hashlib

    frozen = load_contract()
    frozen_ids = {op["operationId"] for _, _, op in _operations(frozen)}
    frozen_routes = {(m, r) for r, m, _ in _operations(frozen)}
    seen: set[str] = set()
    out: list[dict] = []
    for path in sorted((directory or ADDENDA_DIR).glob("*.yaml")):
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        meta = doc.get("addendum") or {}
        aid = meta.get("id") or path.name
        if meta.get("kind") != "ADDITION":
            raise ContractError(f"{aid}: an addendum must declare kind ADDITION")
        if not meta.get("decision"):
            raise ContractError(f"{aid}: names no decision")
        delta = _REPO_ROOT / str(meta.get("delta_document", ""))
        if not delta.is_file():
            raise ContractError(f"{aid}: its Delta document {delta} does not exist")
        actual = hashlib.sha256(delta.read_bytes()).hexdigest()
        if actual != meta.get("delta_sha256"):
            raise ContractError(
                f"{aid}: bound to Delta sha256 {meta.get('delta_sha256')}, but "
                f"the document is now {actual}. The approved text changed; the "
                "addendum must be re-bound to it deliberately."
            )
        for route, method, op in _operations(doc):
            oid = op.get("operationId")
            if not oid:
                raise ContractError(f"{aid}: {method.upper()} {route} has no operationId")
            if oid in frozen_ids or (method, route) in frozen_routes:
                raise ContractError(
                    f"{aid}: {oid} ({method.upper()} {route}) already exists in "
                    "the frozen contract; an addendum may only add"
                )
            if oid in seen:
                raise ContractError(f"{aid}: {oid} is declared twice")
            seen.add(oid)
            if op.get("security") == [] or not op.get("x-roles"):
                raise ContractError(
                    f"{aid}: {oid} must be authenticated and carry x-roles")
        out.append(doc)
    return tuple(out)


def _all_operations(frozen: dict[str, Any]):
    """The frozen contract's operations, then every approved addendum's."""
    yield from _operations(frozen)
    for addendum in load_addenda():
        yield from _operations(addendum)


@functools.cache
def _correction_entries(path: pathlib.Path | None = None) -> tuple[dict, ...]:
    doc = yaml.safe_load((path or CORRECTIONS_PATH).read_text(encoding="utf-8"))
    return tuple(doc.get("corrections") or ())


def load_corrections(
    path: pathlib.Path | None = None,
) -> dict[str, frozenset[Role]]:
    """Read the numbered corrections and return operation_id -> corrected roles.

    Every check here exists to stop this file being a quieter way to grant
    access than changing the contract.
    """
    out: dict[str, frozenset[Role]] = {}
    seen_ids: set[str] = set()

    for entry in _correction_entries(path):
        cid = entry.get("id")
        if not cid or cid in seen_ids:
            raise ContractError(f"correction {cid!r}: missing or duplicated id")
        seen_ids.add(cid)
        if not entry.get("decision"):
            raise ContractError(
                f"{cid}: names no decision. A correction without an approved "
                "decision behind it is an opinion, not a contract change."
            )
        operation_id = entry.get("operation_id")
        if operation_id in out:
            raise ContractError(f"{cid}: {operation_id} is corrected twice")

        frozen = frozenset(Role(r) for r in entry.get("frozen") or [])
        corrected = frozenset(Role(r) for r in entry.get("corrected") or [])
        if not corrected:
            raise ContractError(
                f"{cid}: an empty role set makes the operation unreachable; "
                "remove the operation from the contract instead"
            )
        if not corrected <= frozen:
            raise ContractError(
                f"{cid}: {sorted(r.value for r in corrected - frozen)} is not in "
                "the frozen contract. A correction may only NARROW — widening "
                "access needs a new official handoff package (R14.1)."
            )
        out[operation_id] = corrected

    return out


def _corrected_roles(
    operation_id: str, declared: frozenset[Role], corrections: dict[str, frozenset[Role]]
) -> frozenset[Role]:
    return corrections.get(operation_id, declared)


#: The keys a request-body narrowing may carry. Anything else is refused, so
#: no other kind of change can travel under this heading.
_BODY_NARROWING_KEYS = frozenset({
    "id", "decision", "approved", "operation_id", "require", "non_null", "enum",
    "add_all_of", "frozen_defaults", "rationale", "runtime_rule", "reference",
})

#: JSON Schema types a narrowing `enum` value may have, as Python types. A
#: bool is not an integer or a number here, as in JSON.
_JSON_TYPES: dict[str, tuple[type, ...]] = {
    "string": (str,), "integer": (int,), "number": (int, float), "boolean": (bool,),
}
_SCHEMA_REF = "#/components/schemas/"


def _refs(node: Any, out: dict[str, int]) -> dict[str, int]:
    """Every `$ref` value in a parsed document, with its count."""
    if isinstance(node, dict):
        ref = node.get("$ref")
        if isinstance(ref, str):
            out[ref] = out.get(ref, 0) + 1
        for value in node.values():
            _refs(value, out)
    elif isinstance(node, list):
        for value in node:
            _refs(value, out)
    return out


def _frozen_body(cid: str, op: dict[str, Any], contract: dict[str, Any]
                 ) -> tuple[dict[str, Any], str | None]:
    """The operation's JSON object body, and the `$ref` it was given by, if any.

    A body given by `$ref` (CORRECTION-005, F6-19) is accepted only when the
    component is referenced by this operation alone, counted in the frozen
    document: narrowing a shared component would narrow another operation
    too. The component itself is never changed; the effective contract gets
    an operation-local copy (`narrowed_body_schema`)."""
    try:
        schema = op["requestBody"]["content"]["application/json"]["schema"]
    except (KeyError, TypeError):
        raise ContractError(f"{cid}: {op.get('operationId')} has no JSON body") from None
    ref = None
    if isinstance(schema, dict) and "$ref" in schema:
        ref = schema["$ref"]
        if set(schema) != {"$ref"} or not str(ref).startswith(_SCHEMA_REF):
            raise ContractError(f"{cid}: the body is not a plain reference to a schema "
                                "component")
        uses = _refs(contract, {}).get(ref, 0)
        if uses != 1:
            raise ContractError(f"{cid}: {ref} is referenced {uses} times in the frozen "
                                "contract; a narrowing may only change a component this "
                                "operation alone uses")
        schema = (contract.get("components", {}).get("schemas", {})
                  .get(ref[len(_SCHEMA_REF):]))
    if not isinstance(schema, dict) or not isinstance(schema.get("properties"), dict):
        raise ContractError(f"{cid}: {op.get('operationId')} has no JSON object body")
    return schema, ref


def _non_null_types(field_schema: dict[str, Any]) -> list[str]:
    declared = field_schema.get("type")
    types = declared if isinstance(declared, list) else [declared]
    return [t for t in types if t != "null"]


_NULL_BRANCH = {"type": "null"}


def _admits_null(branch: Any) -> bool:
    """Whether one `anyOf` branch, other than the null branch itself, could
    accept null. Only a branch whose `type` is a string or a list without
    "null", and which has no combinator of its own, is known not to; any
    other shape counts as admitting null, so a narrowing is never assumed."""
    if not isinstance(branch, dict):
        return True
    if any(k in branch for k in ("anyOf", "oneOf", "allOf", "not", "$ref")):
        return True
    declared = branch.get("type")
    if isinstance(declared, str):
        return declared == "null"
    if isinstance(declared, list) and declared:
        return "null" in declared
    return True


def _null_branches(field_schema: dict[str, Any]) -> tuple[list[Any], list[Any]] | None:
    """For a field written `anyOf: [..., {type: 'null'}]` (CORRECTION-006,
    `CommunicationThreadCreate.party_id`): the null branches and the others,
    or None when the field has no `anyOf`."""
    branches = field_schema.get("anyOf")
    if not isinstance(branches, list):
        return None
    nulls = [b for b in branches if b == _NULL_BRANCH]
    return nulls, [b for b in branches if b != _NULL_BRANCH]


def narrowed_body_schema(entry: dict[str, Any], contract: dict[str, Any]) -> dict[str, Any]:
    """The effective body schema of a VALIDATED narrowing, as a new object.

    The one implementation of the transformation: the generator writes it into
    the effective contract, and the runtime reads its enum (CORRECTION-005).
    - `require`: appended to `required`; each field's `default` removed;
    - `non_null`: `null` removed from the field's type list, or the
      `{type: 'null'}` branch removed from its `anyOf` (CORRECTION-006);
    - `enum`: the field's values.
    A body given by `$ref` is copied, so the frozen component is unchanged.

    Only the levels that change are new objects: the schema, its `required`,
    its `properties` and each narrowed field. Every other value is the frozen
    object itself, so a YAML dump keeps its anchors, and the effective text of
    CORRECTION-004 is unchanged byte for byte. A body given by `$ref` is
    copied whole instead: the copy then shares nothing with the component,
    which a YAML dump would otherwise write with aliases into the operation."""
    op = next(o for _, _, o in _operations(contract)
              if o.get("operationId") == entry["operation_id"])
    frozen, ref = _frozen_body(entry["id"], op, contract)
    if ref is not None:
        # A JSON round trip, not `deepcopy`: deepcopy keeps the objects the
        # component shares within itself shared in the copy, which a YAML dump
        # then writes as aliases, renumbering every later anchor of the file.
        # Measured on CORRECTION-006 (three `anyOf` branches of one object).
        frozen = json.loads(json.dumps(frozen))
    schema = dict(frozen)
    schema["required"] = list(frozen.get("required") or []) + list(entry["require"])
    properties = schema["properties"] = dict(frozen["properties"])
    for field in entry["require"]:
        properties[field] = {k: v for k, v in properties[field].items() if k != "default"}
    for field in entry.get("non_null") or ():
        split = _null_branches(properties[field])
        if split is not None:
            # CORRECTION-006: the null branch removed. One branch left
            # replaces the `anyOf`; the field's other keywords are kept.
            others = split[1]
            rest = {k: v for k, v in properties[field].items() if k != "anyOf"}
            properties[field] = ({**rest, **copy.deepcopy(others[0])} if len(others) == 1
                                 else {**rest, "anyOf": copy.deepcopy(others)})
            continue
        remaining = _non_null_types(properties[field])
        properties[field] = {**properties[field],
                             "type": remaining[0] if len(remaining) == 1 else remaining}
    for field, values in (entry.get("enum") or {}).items():
        properties[field] = {**properties[field], "enum": list(values)}
    if entry.get("add_all_of"):
        # Slice 8 Q-B3 (a): appended, never merged. A new list, and a JSON
        # copy of the entry's branches, so neither the frozen body nor the
        # corrections document is reachable from the effective schema.
        schema["allOf"] = (list(frozen.get("allOf") or [])
                           + json.loads(json.dumps(entry["add_all_of"])))
    return schema


def _check_non_null(cid: str, fields: Any, properties: dict[str, Any]) -> None:
    if not isinstance(fields, list) or not fields:
        raise ContractError(f"{cid}: non_null must be a non-empty list of fields")
    repeated = sorted({f for f in fields if fields.count(f) > 1})
    if repeated:
        raise ContractError(f"{cid}: {repeated} listed more than once in non_null")
    for field in fields:
        if field not in properties:
            raise ContractError(f"{cid}: {field!r} is not a property of the body")
        split = _null_branches(properties[field])
        if split is not None:
            # CORRECTION-006: `anyOf` with exactly one `{type: 'null'}` branch,
            # and other branches none of which admits null. Removing that
            # branch then refuses null and nothing else. The field may carry
            # no `type` beside its `anyOf`, which could admit null on its own.
            nulls, others = split
            if len(nulls) != 1:
                raise ContractError(f"{cid}: {field!r} has {len(nulls)} null branches in "
                                    "its anyOf; non_null needs exactly one")
            if not others:
                raise ContractError(f"{cid}: {field!r} admits null only; non_null would "
                                    "refuse every value")
            if any(_admits_null(b) for b in others):
                raise ContractError(f"{cid}: another anyOf branch of {field!r} may admit "
                                    "null; removing the null branch would not refuse it")
            if "type" in properties[field]:
                raise ContractError(f"{cid}: {field!r} declares a type beside its anyOf; "
                                    "nothing is narrowed with certainty")
            continue
        declared = properties[field].get("type")
        if not isinstance(declared, list) or "null" not in declared:
            raise ContractError(f"{cid}: {field!r} has no type list admitting null; "
                                "nothing to narrow by non_null")
        if not _non_null_types(properties[field]):
            raise ContractError(f"{cid}: {field!r} admits null only; non_null would "
                                "refuse every value")


def _check_enum(cid: str, enums: Any, properties: dict[str, Any]) -> None:
    if not isinstance(enums, dict) or not enums:
        raise ContractError(f"{cid}: enum must map fields to their values")
    for field, values in enums.items():
        if field not in properties:
            raise ContractError(f"{cid}: {field!r} is not a property of the body")
        if not isinstance(values, list) or not values:
            raise ContractError(f"{cid}: the enum of {field!r} is empty")
        if any(values.count(v) > 1 for v in values):
            raise ContractError(f"{cid}: the enum of {field!r} repeats a value")
        types = _non_null_types(properties[field])
        allowed = tuple(c for t in types for c in _JSON_TYPES.get(t, ()))
        for value in values:
            if (not allowed or not isinstance(value, allowed)
                    or (isinstance(value, bool) and bool not in allowed)):
                raise ContractError(f"{cid}: an enum value of {field!r} is not of its "
                                    f"type {types}")
        frozen = properties[field].get("enum")
        if frozen is not None and not set(values) <= set(frozen):
            raise ContractError(f"{cid}: the enum of {field!r} admits a value the frozen "
                                "enum does not; a narrowing may only remove values")


# --- add_all_of (Slice 8 plan Q-B3 (a), review of 0a78e91) -----------------------------

#: The JSON Schema keywords an `add_all_of` branch may use, the schemas it
#: references included, and the ONLY ones `body_violations` reads. The loader
#: refuses any other keyword, so nothing narrowed goes unvalidated; the
#: validator refuses to judge one, so it never reads a schema as narrower than
#: what it checks.
_ALL_OF_KEYWORDS = frozenset({
    "type", "enum", "const", "required", "properties", "additionalProperties", "items",
    "anyOf", "if", "then", "minimum", "exclusiveMinimum", "format", "default", "$ref",
})
#: The formats asserted: `uuid`, as the project's routes and CORRECTION-006's
#: judge do. `date-time` is NOT admitted (review of a7a4fe9): its JSON Schema
#: meaning is RFC 3339's date-time, which `datetime.fromisoformat` does not
#: check exactly, and CORRECTION-009 does not need it. A referenced component
#: carrying it is refused too.
_ALL_OF_FORMATS = frozenset({"uuid"})
_ALL_OF_TYPES = frozenset({"object", "array", "string", "integer", "number", "boolean",
                           "null"})


def _is_json(value: Any) -> bool:
    """A JSON value: what YAML may give that JSON has not (a date, a
    non-finite number, a non-string key) is not one."""
    if value is None or isinstance(value, (str, bool, int)):
        return True
    if isinstance(value, float):
        return math.isfinite(value)
    if isinstance(value, list):
        return all(_is_json(v) for v in value)
    if isinstance(value, dict):
        return all(isinstance(k, str) and _is_json(v) for k, v in value.items())
    return False


def _inexact(value: Any) -> bool:
    """A non-integral float anywhere in a schema value. YAML reads `0.1` as
    the binary float nearest to it, so an exact instance `0.1` would not equal
    it; the frozen components hold none (Slice 8 plan Q-C1 (a))."""
    if isinstance(value, float):
        return not value.is_integer()
    if isinstance(value, list):
        return any(_inexact(v) for v in value)
    if isinstance(value, dict):
        return any(_inexact(v) for v in value.values())
    return False


def _value_problems(node: dict[str, Any]) -> list[str]:
    """What makes the VALUE of one of `node`'s own keywords malformed (JSON
    Schema 2020-12, Validation §6), so that it would be read as something it
    is not (review of a7a4fe9). Shared by the loader and `body_violations`."""
    problems = []
    if "type" in node:
        declared = node["type"]
        kinds = declared if isinstance(declared, list) else [declared]
        if not kinds or not all(isinstance(k, str) for k in kinds) \
                or len(set(kinds)) != len(kinds):
            problems.append("'type' must be a type name or a non-empty list of distinct "
                            "type names")
        else:
            problems += [f"type {k!r} is not a JSON type" for k in kinds
                         if k not in _ALL_OF_TYPES]
    if "enum" in node:
        values = node["enum"]
        if not isinstance(values, list) or not values or not all(map(_is_json, values)) \
                or any(_json_same(a, b) for i, a in enumerate(values) for b in values[i + 1:]):
            problems.append("'enum' must be a non-empty list of distinct JSON values")
    for key in ("const", "default"):
        if key in node and not _is_json(node[key]):
            problems.append(f"{key!r} must be a JSON value")
    for key in ("const", "enum", "default", "minimum", "exclusiveMinimum"):
        if key in node and _inexact(node[key]):
            problems.append(f"{key!r} holds a non-integral number, which YAML reads as an "
                            "inexact binary float")
    if "required" in node:
        names = node["required"]
        if not isinstance(names, list) or not all(isinstance(n, str) for n in names) \
                or len(set(names)) != len(names):
            problems.append("'required' must be a list of distinct property names")
    if "properties" in node and not (isinstance(node["properties"], dict)
                                     and all(isinstance(k, str) for k in node["properties"])):
        problems.append("'properties' must be a mapping of property names to schemas")
    if "anyOf" in node and not (isinstance(node["anyOf"], list) and node["anyOf"]):
        problems.append("'anyOf' must be a non-empty list of schemas")
    if "minimum" in node and not _type_holds("number", node["minimum"]):
        problems.append("'minimum' must be a number")
    # A number (JSON Schema 2020-12, Validation §6.2.5): draft 4's boolean
    # is refused.
    if "exclusiveMinimum" in node and not _type_holds("number", node["exclusiveMinimum"]):
        problems.append("'exclusiveMinimum' must be a number")
    if "format" in node and not (isinstance(node["format"], str)
                                 and node["format"] in _ALL_OF_FORMATS):
        problems.append(f"format {node['format']!r} is not asserted by the validator")
    if "additionalProperties" in node and not isinstance(node["additionalProperties"], bool):
        problems.append("'additionalProperties' must be true or false: a schema there is "
                        "not read")
    if "then" in node and "if" not in node:
        problems.append("'then' without 'if'")
    if "if" in node and "then" not in node:
        problems.append("'if' without 'then'")
    return problems


def _component(ref: Any, contract: dict[str, Any]) -> tuple[str | None, Any]:
    """The frozen component a `$ref` names: (its name, its schema or None);
    (None, None) when it is not a reference to the frozen components."""
    if not (isinstance(ref, str) and ref.startswith(_SCHEMA_REF)):
        return None, None
    name = ref[len(_SCHEMA_REF):]
    return name, contract.get("components", {}).get("schemas", {}).get(name)


def _schema_problems(node: Any, contract: dict[str, Any], *, branch: bool,
                     seen: frozenset[str] = frozenset()) -> list[str]:
    """What makes `node` outside the subset. `branch`: inside the entry's own
    text, where `additionalProperties` may only be `false` (a narrowing);
    a referenced frozen component may say `true`, which narrows nothing."""
    if not isinstance(node, dict):
        return [f"{node!r} is not a schema object"]
    problems = [f"keyword {k!r} is not one the validator reads"
                for k in sorted(set(node) - _ALL_OF_KEYWORDS)]
    problems += _value_problems(node)
    if branch and node.get("additionalProperties", False) is not False:
        problems.append("additionalProperties may only be false in an added branch")
    if "$ref" in node:
        ref = node["$ref"]
        name, target = _component(ref, contract)
        if name is None:
            problems.append(f"$ref {ref!r} is not a reference to the frozen components")
        elif target is None:
            problems.append(f"$ref {ref!r}: no component {name}")
        elif name not in seen:
            problems += [f"{name}: {p}" for p in
                         _schema_problems(target, contract, branch=False, seen=seen | {name})]
    if isinstance(node.get("properties"), dict):
        for sub in node["properties"].values():
            problems += _schema_problems(sub, contract, branch=branch, seen=seen)
    for key in ("items", "if", "then"):
        if key in node:
            problems += _schema_problems(node[key], contract, branch=branch, seen=seen)
    if isinstance(node.get("anyOf"), list):
        for sub in node["anyOf"]:
            problems += _schema_problems(sub, contract, branch=branch, seen=seen)
    return problems


def _check_add_all_of(cid: str, branches: Any, contract: dict[str, Any]) -> None:
    if not isinstance(branches, list) or not branches or \
            not all(isinstance(b, dict) for b in branches):
        raise ContractError(f"{cid}: add_all_of must be a non-empty list of schema objects")
    problems = [p for b in branches for p in _schema_problems(b, contract, branch=True)]
    if problems:
        raise ContractError(f"{cid}: add_all_of: " + "; ".join(problems))


def _json_same(a: Any, b: Any) -> bool:
    """JSON equality (JSON Schema 2020-12 Core §4.2.2): numbers by their
    mathematical value (1 and 1.0 alike); arrays item by item; objects key by
    key; a boolean is never a number, at any depth (review of 44c3d65)."""
    if _type_holds("number", a) and _type_holds("number", b):
        return a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_json_same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(_json_same(a[k], b[k]) for k in a)
    return type(a) is type(b) and a == b


def _type_holds(kind: str, value: Any) -> bool:
    """JSON Schema 2020-12 Validation §6.1.1. A number is not a boolean, and a
    float only if finite (JSON has neither NaN nor infinity); `integer` is any
    number with a zero fractional part, so 1.0 is one (review of 44c3d65). A
    Python int is never converted to a float: no OverflowError, exact
    comparison. A finite `decimal.Decimal` is a number too: it is how
    `api.exact_json` keeps a non-integer number's value (Slice 8 plan Q-C1
    (a), review of 5054bd0), and it compares exactly with an int or a float."""
    number = (isinstance(value, int) and not isinstance(value, bool)) \
        or (isinstance(value, float) and math.isfinite(value)) \
        or (isinstance(value, decimal.Decimal) and value.is_finite())
    return {
        "object": isinstance(value, dict), "array": isinstance(value, list),
        "string": isinstance(value, str), "null": value is None,
        "boolean": isinstance(value, bool),
        "integer": number and (isinstance(value, int) or _integral(value)),
        "number": number,
    }[kind]


def _integral(value: float | decimal.Decimal) -> bool:
    """A zero fractional part, exactly (Slice 8 plan Q-C1 (a)). A `Decimal`
    (`api.exact_json`'s non-integer numbers) is read from its digits, with no
    arithmetic context, so no exponent can round, overflow or trap."""
    if isinstance(value, float):
        return value.is_integer()
    _sign, digits, exponent = value.as_tuple()
    return exponent >= 0 or not any(digits[max(len(digits) + exponent, 0):])


def _format_holds(fmt: str, value: str) -> bool:
    """`fmt` is one of `_ALL_OF_FORMATS` (`_value_problems` refused any other)."""
    assert fmt == "uuid", fmt
    try:
        uuid.UUID(value)
    except ValueError:
        return False
    return True


def body_violations(schema: dict[str, Any], value: Any, contract: dict[str, Any],
                    where: str = "body") -> list[str]:
    """Where `value` fails `schema`, for the keywords of `_ALL_OF_KEYWORDS`
    (JSON Schema 2020-12 semantics, `format` asserted for uuid).
    Empty when it holds. A message names the place, never the value.

    The runtime's judge of an effective body narrowed by `add_all_of`: it
    reads every keyword it is given, or refuses with ContractError. It never
    judges a schema as if an unread keyword were absent, nor a keyword's value
    of the wrong structure as something else (review of a7a4fe9)."""
    if not isinstance(schema, dict):
        raise ContractError(f"{where}: {schema!r} is not a schema object")
    unread = sorted(set(schema) - _ALL_OF_KEYWORDS - {"allOf"})
    if unread:
        raise ContractError(f"{where}: keyword(s) {unread} not read by body_violations")
    malformed = _value_problems(schema)
    if "allOf" in schema and not (isinstance(schema["allOf"], list) and schema["allOf"]):
        malformed.append("'allOf' must be a non-empty list of schemas")
    if malformed:
        raise ContractError(f"{where}: " + "; ".join(malformed))
    out: list[str] = []
    if "$ref" in schema:
        name, target = _component(schema["$ref"], contract)
        if target is None:
            raise ContractError(f"{where}: $ref {schema['$ref']!r}: no component {name}")
        out += body_violations(target, value, contract, where)
    for branch in schema.get("allOf") or ():
        out += body_violations(branch, value, contract, where)
    if "anyOf" in schema and all(body_violations(b, value, contract, where)
                                 for b in schema["anyOf"]):
        out.append(f"{where}: matches none of its alternatives")
    if "if" in schema and not body_violations(schema["if"], value, contract, where):
        out += body_violations(schema["then"], value, contract, where)
    if "type" in schema:
        declared = schema["type"]
        if not any(_type_holds(k, value)
                   for k in (declared if isinstance(declared, list) else [declared])):
            out.append(f"{where}: not of type {declared}")
            return out
    if "enum" in schema and not any(_json_same(value, e) for e in schema["enum"]):
        out.append(f"{where}: not one of the allowed values")
    if "const" in schema and not _json_same(value, schema["const"]):
        out.append(f"{where}: not the required value")
    if "minimum" in schema and _type_holds("number", value) and value < schema["minimum"]:
        out.append(f"{where}: below {schema['minimum']}")
    if "exclusiveMinimum" in schema and _type_holds("number", value) \
            and value <= schema["exclusiveMinimum"]:
        out.append(f"{where}: not above {schema['exclusiveMinimum']}")
    if "format" in schema and isinstance(value, str) and \
            not _format_holds(schema["format"], value):
        out.append(f"{where}: not a {schema['format']}")
    if isinstance(value, dict):
        properties = schema.get("properties") or {}
        out += [f"{where}.{f}: required" for f in schema.get("required") or ()
                if f not in value]
        if schema.get("additionalProperties") is False:
            out += [f"{where}.{k}: not allowed" for k in sorted(set(value) - set(properties))]
        for key in sorted(set(value) & set(properties)):
            out += body_violations(properties[key], value[key], contract, f"{where}.{key}")
    if isinstance(value, list) and "items" in schema:
        for i, item in enumerate(value):
            out += body_violations(schema["items"], item, contract, f"{where}[{i}]")
    return out


def load_request_body_narrowings(
    path: pathlib.Path | None = None, contract: dict[str, Any] | None = None,
) -> tuple[dict, ...]:
    """Read and validate the approved request-body narrowings (CORRECTION-004,
    CORRECTION-005).

    A narrowing makes fields of an operation's JSON request body REQUIRED.
    That accepts strictly fewer requests than the frozen contract, so it
    narrows. It also removes each such field's `default`. A default applies
    only when the field is omitted, and omission is now refused, so removing
    it changes no request that is still accepted. The removed defaults are
    recorded in `frozen_defaults`, and must equal what the frozen package
    declares today (the staleness invariant of the role corrections).

    Slice 6 step 2 (F6-19; plan §5.2) adds, each a narrowing check:
    - a body given by `$ref`, only when that component is referenced by this
      operation alone (`_frozen_body`); the frozen component is unchanged;
    - `non_null`: each field's frozen type must be a list that admits null;
      the effective type removes it;
    - `enum`: each field's frozen schema must have no enum, or a superset of
      the values, and every value must be of the field's type.

    Refused:
    - an unknown key;
    - a missing id or decision;
    - an id used twice;
    - a second narrowing of the same operation, which would replace the first
      (review of aad9f34);
    - a field listed twice in `require`;
    - an operation that is also role-corrected;
    - an operation absent from the frozen contract;
    - a field the body does not declare, or already requires;
    - `frozen_defaults` that differ from the package.

    The generator of the effective contract applies what this returns, so
    the two cannot accept different narrowings.
    """
    doc = yaml.safe_load((path or CORRECTIONS_PATH).read_text(encoding="utf-8"))
    entries = tuple(doc.get("request_body_narrowings") or ())
    frozen = contract if contract is not None else load_contract()
    by_operation = {op.get("operationId"): op for _, _, op in _operations(frozen)}
    role_corrected = {e.get("operation_id") for e in doc.get("corrections") or ()}
    taken = {e.get("id") for e in doc.get("corrections") or ()} | {
        e.get("id") for e in doc.get("workflow_adoptions") or ()}
    seen: set[str] = set()
    narrowed: dict[str, str] = {}
    for entry in entries:
        cid = entry.get("id")
        unknown = set(entry) - _BODY_NARROWING_KEYS
        if unknown:
            raise ContractError(f"{cid}: unknown key(s) {sorted(unknown)}; a request-body "
                                "narrowing may only require fields, remove null or "
                                "restrict values")
        if not cid or cid in seen or cid in taken:
            raise ContractError(f"narrowing {cid!r}: missing or duplicated id")
        seen.add(cid)
        if not entry.get("decision"):
            raise ContractError(f"{cid}: names no decision")
        operation_id = entry.get("operation_id")
        if operation_id in role_corrected:
            raise ContractError(f"{cid}: {operation_id} is already role-corrected; one "
                                "correction per operation")
        # One narrowing per operation (review of aad9f34). The generator and
        # any caller index narrowings by operation, so a second entry would
        # REPLACE the first. A later narrowing could then silently undo an
        # approved one: measured, a second entry requiring `property_ids` made
        # `matching_policy_version` optional again, with its default back.
        if operation_id in narrowed:
            raise ContractError(
                f"{cid}: {operation_id} is already narrowed by {narrowed[operation_id]}; "
                "one narrowing per operation. Amend that one instead.")
        narrowed[operation_id] = cid
        op = by_operation.get(operation_id)
        if op is None:
            raise ContractError(f"{cid}: {operation_id!r} is not in the frozen contract")
        schema, _ = _frozen_body(cid, op, frozen)
        properties = schema["properties"]
        require = list(entry.get("require") or ())
        if not require and not entry.get("add_all_of"):
            # CORRECTION-011 narrows by a condition alone (Slice 10 step 1).
            raise ContractError(f"{cid}: requires nothing")
        repeated = sorted({f for f in require if require.count(f) > 1})
        if repeated:
            raise ContractError(f"{cid}: {repeated} listed more than once in require; "
                                "a required array must not repeat a field")
        already = set(schema.get("required") or ())
        for field in require:
            if field not in properties:
                raise ContractError(f"{cid}: {field!r} is not a property of the body")
            if field in already:
                raise ContractError(f"{cid}: {field!r} is already required; nothing "
                                    "to narrow")
        declared = {f: properties[f]["default"] for f in require
                    if "default" in properties[f]}
        if dict(entry.get("frozen_defaults") or {}) != declared:
            raise ContractError(
                f"{cid}: frozen_defaults {entry.get('frozen_defaults')!r} but the "
                f"package declares {declared!r}. The correction is stale and must "
                "be re-approved against the current package.")
        if "non_null" in entry:
            _check_non_null(cid, entry["non_null"], properties)
        if "enum" in entry:
            _check_enum(cid, entry["enum"], properties)
        if "add_all_of" in entry:
            _check_add_all_of(cid, entry["add_all_of"], frozen)
    return entries


_RESPONSE_ADDITION_KEYS = frozenset({
    "id", "decision", "approved", "operation_id", "status", "code", "description",
    "frozen_statuses", "rationale", "runtime_rule", "reference",
})
_PROBLEM_REF = "#/components/schemas/Problem"
_CODE = re.compile(r"^[A-Z][A-Z0-9_]*$")


def load_response_additions(
    path: pathlib.Path | None = None, contract: dict[str, Any] | None = None,
) -> tuple[dict, ...]:
    """Read and validate the approved response additions (CORRECTION-007,
    CORRECTION-008; Slice 7 plan G7-17 (vi), decided in the review of
    bf1fe3d).

    An addition gives an operation ONE error response it does not declare:
    a 5xx, `application/problem+json` with the contract's `Problem`, and a
    fixed problem `code`. It is not a narrowing, and it was the first kind of
    addition the overlay accepted. Refused:
    - an unknown key; a missing or reused id; a missing decision;
    - an operation absent from the frozen contract;
    - a second addition of the same (operation, status) pair;
    - a status that is not a 5xx written as three digits, or that the frozen
      operation already declares;
    - `frozen_statuses` that differ from the statuses the package declares
      today: the entry is then stale and must be re-approved;
    - a code that is not an upper-case identifier; an empty description.
    The generator of the effective contract applies what this returns, with
    `added_response`."""
    doc = yaml.safe_load((path or CORRECTIONS_PATH).read_text(encoding="utf-8"))
    entries = tuple(doc.get("response_additions") or ())
    frozen = contract if contract is not None else load_contract()
    by_operation = {op.get("operationId"): op for _, _, op in _operations(frozen)}
    taken = {e.get("id") for section in ("corrections", "workflow_adoptions",
                                         "request_body_narrowings")
             for e in doc.get(section) or ()}
    seen: set[str] = set()
    pairs: set[tuple[str, str]] = set()
    for entry in entries:
        cid = entry.get("id")
        unknown = set(entry) - _RESPONSE_ADDITION_KEYS
        if unknown:
            raise ContractError(f"{cid}: unknown key(s) {sorted(unknown)}; a response "
                                "addition only adds one error response")
        if not cid or cid in seen or cid in taken:
            raise ContractError(f"response addition {cid!r}: missing or duplicated id")
        seen.add(cid)
        if not entry.get("decision"):
            raise ContractError(f"{cid}: names no decision")
        operation_id = entry.get("operation_id")
        op = by_operation.get(operation_id)
        if op is None:
            raise ContractError(f"{cid}: {operation_id!r} is not in the frozen contract")
        status = entry.get("status")
        if not (isinstance(status, str) and re.fullmatch(r"5[0-9]{2}", status)):
            raise ContractError(f"{cid}: status {status!r} is not a 5xx written as three "
                                "digits; only an error response may be added")
        if (operation_id, status) in pairs:
            raise ContractError(f"{cid}: {operation_id} {status} is already added; one "
                                "addition per (operation, status)")
        pairs.add((operation_id, status))
        declared = sorted(str(k) for k in (op.get("responses") or {}))
        if status in declared:
            raise ContractError(f"{cid}: {operation_id} already declares {status}; "
                                "nothing to add")
        if sorted(str(s) for s in entry.get("frozen_statuses") or ()) != declared:
            raise ContractError(
                f"{cid}: frozen_statuses {entry.get('frozen_statuses')!r} but the package "
                f"declares {declared!r}. The correction is stale and must be "
                "re-approved against the current package.")
        code = entry.get("code")
        if not (isinstance(code, str) and _CODE.match(code)):
            raise ContractError(f"{cid}: code {code!r} is not an upper-case identifier")
        if not (isinstance(entry.get("description"), str) and entry["description"].strip()):
            raise ContractError(f"{cid}: the response has no description")
    return entries


def added_response(entry: dict[str, Any]) -> dict[str, Any]:
    """The response a VALIDATED addition adds, with its annotation. The one
    implementation, used by the generator."""
    return {
        "description": " ".join(entry["description"].split()),
        "content": {"application/problem+json": {"schema": {"$ref": _PROBLEM_REF}}},
        "x-turab-correction": {
            "id": entry["id"],
            "kind": "RESPONSE_ADDITION",
            "decision": " ".join(entry["decision"].split()),
            "approved": str(entry.get("approved", "")),
            "code": entry["code"],
            "frozen-statuses": sorted(str(s) for s in entry["frozen_statuses"]),
            "reference": entry.get("reference"),
        },
    }


_DEFAULT_CHANGE_KEYS = frozenset({
    "id", "decision", "approved", "operation_id", "field", "frozen_default",
    "effective_default", "rationale", "runtime_rule", "reference",
})


def load_request_default_changes(
    path: pathlib.Path | None = None, contract: dict[str, Any] | None = None,
) -> tuple[dict, ...]:
    """Read and validate the approved changes of a request default
    (CORRECTION-010; Slice 9 plan §11.2).

    An entry gives ONE field of ONE operation's body another default. It
    narrows nothing and accepts nothing new: every request stays accepted, and
    one that omits the field means something else. Refused:
    - an unknown key; a missing or reused id; a missing decision;
    - an operation absent from the frozen contract, changed twice, or already
      marked by a role correction or a body narrowing;
    - a body not written in the operation itself: changing a shared component
      would change another operation;
    - a field the body does not declare, or declares without a default;
    - a `frozen_default` that differs from what the package declares today;
    - an effective default equal to it, or of another type."""
    doc = yaml.safe_load((path or CORRECTIONS_PATH).read_text(encoding="utf-8"))
    entries = tuple(doc.get("request_default_changes") or ())
    frozen = contract if contract is not None else load_contract()
    by_operation = {op.get("operationId"): op for _, _, op in _operations(frozen)}
    others = {section: doc.get(section) or () for section in (
        "corrections", "workflow_adoptions", "request_body_narrowings", "response_additions")}
    taken = {e.get("id") for section in others.values() for e in section}
    marked = {e.get("operation_id") for section in ("corrections", "request_body_narrowings")
              for e in others[section]}
    seen: set[str] = set()
    changed: set[str] = set()
    for entry in entries:
        cid, operation_id = entry.get("id"), entry.get("operation_id")
        unknown = set(entry) - _DEFAULT_CHANGE_KEYS
        if unknown:
            raise ContractError(f"{cid}: unknown key(s) {sorted(unknown)}; a default change "
                                "only changes one default")
        if not cid or cid in seen or cid in taken:
            raise ContractError(f"default change {cid!r}: missing or duplicated id")
        seen.add(cid)
        if not entry.get("decision"):
            raise ContractError(f"{cid}: names no decision")
        if operation_id not in by_operation:
            raise ContractError(f"{cid}: {operation_id!r} is not in the frozen contract")
        if operation_id in changed:
            raise ContractError(f"{cid}: {operation_id}'s default is already changed")
        changed.add(operation_id)
        if operation_id in marked:
            raise ContractError(f"{cid}: {operation_id} is already corrected; one marker "
                                "per operation")
        schema = _inline_body(by_operation[operation_id])
        if schema is None:
            raise ContractError(f"{cid}: {operation_id} has no inline body")
        declared = schema.get("properties", {}).get(entry.get("field"), {})
        if "default" not in declared:
            raise ContractError(f"{cid}: {operation_id} declares no default for "
                                f"{entry.get('field')!r}")
        was, now = declared["default"], entry.get("effective_default")
        if entry.get("frozen_default") != was:
            raise ContractError(
                f"{cid}: frozen_default {entry.get('frozen_default')!r} but the package "
                f"declares {was!r}. The correction is stale and must be re-approved "
                "against the current package.")
        if type(now) is not type(was):
            raise ContractError(f"{cid}: the effective default is of another type")
        if now == was:
            raise ContractError(f"{cid}: the effective default changes nothing")
    return entries


_FIELD_ADDITION_KEYS = frozenset({
    "id", "decision", "approved", "operation_id", "field", "schema", "frozen_properties",
    "rationale", "runtime_rule", "reference",
})
_ADDED_FIELD_TYPES = ("string", "integer", "number", "boolean")


def _is_added_field(schema: Any) -> bool:
    """One described scalar: no null, no default, no reference, no nesting."""
    return (isinstance(schema, dict)
            and set(schema) <= {"type", "format", "description"}
            and schema.get("type") in _ADDED_FIELD_TYPES
            and isinstance(schema.get("description"), str)
            and bool(schema["description"].strip()))


def load_request_field_additions(
    path: pathlib.Path | None = None, contract: dict[str, Any] | None = None,
) -> tuple[dict, ...]:
    """Read and validate the approved additions of an optional request field
    (CORRECTION-012, F05).

    An entry declares ONE more field in ONE operation's body. It is always
    optional: no key can say otherwise. It accepts no request the frozen
    contract refuses, because it is taken only by a body the package leaves
    open, where an undeclared field is already allowed. Refused:
    - an unknown key; a missing or reused id; a missing decision;
    - an operation absent from the frozen contract, extended twice, or already
      marked by another correction;
    - a body not written in the operation itself, or closed by the package;
    - no field, or one the body already declares;
    - `frozen_properties` that differ from what the package declares today;
    - a schema that is not one described scalar (`_is_added_field`)."""
    doc = yaml.safe_load((path or CORRECTIONS_PATH).read_text(encoding="utf-8"))
    entries = tuple(doc.get("request_field_additions") or ())
    frozen = contract if contract is not None else load_contract()
    by_operation = {op.get("operationId"): op for _, _, op in _operations(frozen)}
    markers = ("corrections", "request_body_narrowings", "request_default_changes")
    taken = {e.get("id") for section in (*markers, "workflow_adoptions", "response_additions")
             for e in doc.get(section) or ()}
    corrected = {e.get("operation_id") for section in markers for e in doc.get(section) or ()}
    seen: set[str] = set()
    extended: set[str] = set()
    for entry in entries:
        cid, operation_id = entry.get("id"), entry.get("operation_id")
        unknown = set(entry) - _FIELD_ADDITION_KEYS
        if unknown:
            raise ContractError(f"{cid}: unknown key(s) {sorted(unknown)}; a field addition "
                                "only adds one optional field")
        if not cid or cid in seen or cid in taken:
            raise ContractError(f"field addition {cid!r}: missing or duplicated id")
        seen.add(cid)
        if not entry.get("decision"):
            raise ContractError(f"{cid}: names no decision")
        if operation_id not in by_operation:
            raise ContractError(f"{cid}: {operation_id!r} is not in the frozen contract")
        if operation_id in extended:
            raise ContractError(f"{cid}: {operation_id}'s body is already extended")
        extended.add(operation_id)
        if operation_id in corrected:
            raise ContractError(f"{cid}: {operation_id} is already corrected; one marker "
                                "per operation")
        body = _inline_body(by_operation[operation_id])
        if body is None:
            raise ContractError(f"{cid}: {operation_id} has no inline body")
        if body.get("additionalProperties", True) is not True:
            raise ContractError(f"{cid}: {operation_id}'s body is closed; another field would "
                                "accept what the frozen contract refuses")
        declared = sorted(body["properties"])
        field = entry.get("field")
        if not (isinstance(field, str) and field):
            raise ContractError(f"{cid}: names no field")
        if field in declared:
            raise ContractError(f"{cid}: {operation_id} already declares {field!r}")
        if sorted(entry.get("frozen_properties") or ()) != declared:
            raise ContractError(
                f"{cid}: frozen_properties {entry.get('frozen_properties')!r} but the package "
                f"declares {declared!r}. The correction is stale and must be re-approved "
                "against the current package.")
        if not _is_added_field(entry.get("schema")):
            raise ContractError(f"{cid}: the field's schema is not one described scalar")
    return entries


def _inline_body(op: dict[str, Any]) -> dict[str, Any] | None:
    """The JSON body schema written in the operation itself, or None."""
    schema = (op.get("requestBody", {}).get("content", {})
              .get("application/json", {}).get("schema", {}))
    return schema if "properties" in schema else None


@functools.cache
def effective_request_body(operation_id: str) -> dict[str, Any] | None:
    """The effective body schema of a narrowed operation, or None. The runtime
    reads its rules from here, so they are the effective contract's (one
    loader, as CORRECTION-004)."""
    frozen = load_contract()
    for entry in load_request_body_narrowings(contract=frozen):
        if entry["operation_id"] == operation_id:
            return narrowed_body_schema(entry, frozen)
    return None


def _operations(doc: dict[str, Any]):
    for path, item in doc.get("paths", {}).items():
        for method in _METHODS:
            if method in item:
                yield path, method, item[method]


@functools.cache
def load_contract(path: pathlib.Path | None = None) -> dict[str, Any]:
    return yaml.safe_load((path or CONTRACT_PATH).read_text(encoding="utf-8"))


def build_policy_table(path: pathlib.Path | None = None) -> PolicyTable:
    """Derive the policy table, and verify the contract's own consistency.

    Raises ContractError when the contract carries an operation this module has
    no rule for, so a contract change cannot land silently unenforced.
    """
    doc = load_contract(path)
    corrections = load_corrections()
    # Validated here too, so a stale or widening body narrowing stops the
    # application at startup, as a bad role correction does (CORRECTION-004).
    load_request_body_narrowings(contract=doc)
    # And the response additions (CORRECTION-007, CORRECTION-008), likewise.
    load_response_additions(contract=doc)
    # And the changed defaults (CORRECTION-010).
    load_request_default_changes(contract=doc)
    # And the added request fields (CORRECTION-012).
    load_request_field_additions(contract=doc)
    policies: dict[str, RoutePolicy] = {}
    unannotated: list[str] = []
    corrected_frozen: dict[str, frozenset[Role]] = {}

    for route, method, op in _all_operations(doc):
        operation_id = op.get("operationId")
        if not operation_id:
            raise ContractError(f"{method.upper()} {route} has no operationId")

        is_public = op.get("security") == []
        declared = op.get("x-roles") or []

        if is_public:
            if operation_id not in PUBLIC_OPERATIONS:
                raise ContractError(
                    f"{operation_id} is unauthenticated in the contract but is "
                    "not in the closed list PUBLIC_OPERATIONS (RFC-001 R10.4)"
                )
            roles: frozenset[Role] = frozenset()
        elif declared:
            as_declared = frozenset(Role(r) for r in declared)
            corrected_frozen[operation_id] = as_declared
            roles = _corrected_roles(operation_id, as_declared, corrections)
        elif operation_id in CONTRACT_ROLE_EXCEPTIONS:
            # R10.3a. Authenticated, no x-roles, ruled on explicitly.
            roles = CONTRACT_ROLE_EXCEPTIONS[operation_id]
        else:
            unannotated.append(f"{operation_id} ({method.upper()} {route})")
            continue

        param_refs = " ".join(
            p.get("$ref", "") for p in op.get("parameters", [])
        )
        policies[operation_id] = RoutePolicy(
            operation_id=operation_id,
            method=method.upper(),
            path=route,
            roles=roles,
            public=is_public,
            customer_scoped=route.startswith("/me/"),
            requires_idempotency="IdempotencyKey" in param_refs,
            requires_if_match="IfMatchVersion" in param_refs,
        )

    if unannotated:
        raise ContractError(
            "authenticated operations with no x-roles and no explicit ruling: "
            + ", ".join(sorted(unannotated))
            + " — each needs a decision before it can be reachable"
        )

    # Every correction must name a real, role-annotated operation, and must
    # still describe the contract as it stands today (invariant 2).
    addendum_ids = {op["operationId"] for a in load_addenda()
                    for _, _, op in _operations(a)}
    for entry in _correction_entries():
        operation_id = entry["operation_id"]
        if operation_id in addendum_ids:
            raise ContractError(
                f"{entry['id']}: {operation_id} is an addendum operation; it is "
                "changed by amending its addendum under a decision, not by a "
                "correction"
            )
        if operation_id not in corrected_frozen:
            raise ContractError(
                f"{entry['id']}: {operation_id} is not an operation the frozen "
                "contract annotates with x-roles"
            )
        stated = frozenset(Role(r) for r in entry["frozen"])
        if stated != corrected_frozen[operation_id]:
            raise ContractError(
                f"{entry['id']}: declares the frozen roles as "
                f"{sorted(r.value for r in stated)}, but the contract now says "
                f"{sorted(r.value for r in corrected_frozen[operation_id])}. "
                "The correction is stale and must be re-approved against the "
                "current package."
            )
    # PUBLIC_OPERATIONS must not claim anything the contract does not.
    declared_public = {p.operation_id for p in policies.values() if p.public}
    if declared_public != PUBLIC_OPERATIONS:
        raise ContractError(
            "PUBLIC_OPERATIONS disagrees with the contract: "
            f"only in code {sorted(PUBLIC_OPERATIONS - declared_public)}, "
            f"only in contract {sorted(declared_public - PUBLIC_OPERATIONS)}"
        )

    # The exception list must stay minimal: every entry must really be an
    # authenticated operation the contract left without roles.
    for operation_id in CONTRACT_ROLE_EXCEPTIONS:
        policy = policies.get(operation_id)
        if policy is None or policy.public:
            raise ContractError(
                f"{operation_id} is listed in CONTRACT_ROLE_EXCEPTIONS but is "
                "not an authenticated contract operation"
            )

    return PolicyTable(policies)


def verify_policy_matches_contract(table: PolicyTable, path: pathlib.Path | None = None) -> None:
    """R10.2. Assert the table equals what the contract declares, role for role.

    Run at startup and as a test, so code and contract cannot drift apart.
    """
    doc = load_contract(path)
    corrections = load_corrections()
    problems: list[str] = []

    for route, method, op in _all_operations(doc):
        operation_id = op["operationId"]
        policy = table.get(operation_id)
        if policy is None:
            problems.append(f"{operation_id}: in the contract, absent from the policy table")
            continue
        if op.get("security") == []:
            if not policy.public:
                problems.append(f"{operation_id}: unauthenticated in contract, not in policy")
            continue
        declared = frozenset(Role(r) for r in (op.get("x-roles") or []))
        expected = _corrected_roles(operation_id, declared, corrections) if declared else (
            CONTRACT_ROLE_EXCEPTIONS.get(operation_id, frozenset())
        )
        if policy.roles != expected:
            problems.append(
                f"{operation_id}: contract {sorted(r.value for r in expected)} "
                f"!= policy {sorted(r.value for r in policy.roles)}"
            )

    contract_ops = {op["operationId"] for _, _, op in _all_operations(doc)}
    for extra in sorted(table.operations() - contract_ops):
        problems.append(f"{extra}: in the policy table, absent from the contract")

    if problems:
        raise ContractError("policy/contract drift:\n  " + "\n  ".join(problems))
