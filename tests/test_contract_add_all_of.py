"""`add_all_of`: a request-body narrowing that appends `allOf` branches.

Ref: Slice 8 plan (`docs/gate/SLICE_8_PLAN.md`) Q-B3 (a), decided in the
review of `0a78e91`: "a separate, limited preparatory step: `add_all_of` in
the corrections loader, the contract generator and their tests". That step
activated nothing; **Slice 8 step 3 activated CORRECTION-009** (approved under
the delegation of 2026-12-18), the one entry of
`docs/contract/CONTRACT_CORRECTIONS.yaml` that uses the key.

What the review asked this file to prove:
- the addition applies to an **operation-local copy** of the body; the frozen
  contract is unchanged;
- **the effective contract and the runtime validation refuse the same
  payload**: the body the GENERATOR writes, judged by an independent judge
  below, against `contract.body_violations` on the loader's body, body for
  body, with the expected verdict stated too;
- invalid correction input is refused;
- **no other operation changes** in the effective contract.

The review of `a7a4fe9` found that the loader checked the NAMES of the
keywords, not the structure of their values (`required: "target"`,
`minimum: "1"` were admitted), and asked that `format: date-time` be checked
to its stated bound or not admitted. Its cases are pinned below
(`INVALID_VALUES`, the judge's own refusals, `date-time` not admitted).

The narrowing used here is a TEST entry, `TEST-ADD-ALL-OF`, in a temporary
copy of the corrections file. It is not CORRECTION-009: since step 3 it
REPLACES CORRECTION-009 in that copy, because the loader admits one narrowing
per operation.
"""
from __future__ import annotations

import copy
import datetime
import decimal
import json
import math
import pathlib
import uuid

import pytest
import yaml

from turab.auth import contract as C

ROOT = pathlib.Path(__file__).resolve().parents[1]
OPERATION = "postExternalLeadsLeadIdConvert"
ROUTE = ("/external-leads/{lead_id}/convert", "post")

PAYLOAD = {
    "type": "object",
    "additionalProperties": False,
    "required": ["intent", "transaction_intent"],
    "properties": {
        "intent": {"type": "string", "enum": ["EXPLORING", "ACTIVE_SEARCH", "READY_TO_ACT"]},
        "transaction_intent": {"type": "string", "enum": ["BUY", "RENT"]},
        "primary_location_id": {"anyOf": [{"type": "string", "format": "uuid"},
                                          {"type": "null"}]},
        "budget_max_dzd": {"type": "integer", "minimum": 0},
        "criteria": {"type": "array", "items": {"$ref": "#/components/schemas/RequestCriterion"}},
    },
}
ALL_OF = [{"if": {"properties": {"target": {"const": "REQUEST"}}, "required": ["target"]},
           "then": {"properties": {"payload": PAYLOAD}}}]


def _entry(**changes):
    entry = {"id": "TEST-ADD-ALL-OF", "decision": "a test entry, not an approved correction",
             "approved": "2026-10-31", "operation_id": OPERATION,
             "require": ["target", "payload"], "add_all_of": copy.deepcopy(ALL_OF),
             "frozen_defaults": {}, "rationale": "test", "runtime_rule": "test",
             "reference": "tests/test_contract_add_all_of.py"}
    entry.update(changes)
    return {k: v for k, v in entry.items() if v is not None}


def _corrections_with(tmp_path, entry) -> pathlib.Path:
    """A temporary copy of the corrections file, `entry` in the place of any
    narrowing of the same operation (CORRECTION-009 since Slice 8 step 3)."""
    doc = yaml.safe_load(C.CORRECTIONS_PATH.read_text(encoding="utf-8"))
    doc["request_body_narrowings"] = [
        e for e in doc.get("request_body_narrowings") or []
        if e["operation_id"] != entry.get("operation_id")] + [entry]
    path = tmp_path / "CONTRACT_CORRECTIONS.yaml"
    path.write_text(yaml.safe_dump(doc, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return path


def _loaded(tmp_path, **changes):
    path = _corrections_with(tmp_path, _entry(**changes))
    entries = C.load_request_body_narrowings(path, C.load_contract())
    [entry] = [e for e in entries if e["id"] == "TEST-ADD-ALL-OF"]
    return entry


def _generate(monkeypatch, corrections: pathlib.Path) -> dict:
    import importlib.util

    spec = importlib.util.spec_from_file_location(
        "generate_effective_contract", ROOT / "db" / "gate" / "generate_effective_contract.py")
    gen = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(gen)
    monkeypatch.setattr(gen, "CORRECTIONS", corrections)
    text, _ = gen.build()
    return yaml.safe_load(text)


def _body(doc) -> dict:
    return doc["paths"][ROUTE[0]][ROUTE[1]]["requestBody"]["content"]["application/json"][
        "schema"]


# --- the operation-local copy ---------------------------------------------------------------

def test_the_effective_body_is_the_frozen_body_required_and_with_the_branches_appended(
        tmp_path):
    frozen = C.load_contract()
    before = copy.deepcopy(frozen)
    entry = _loaded(tmp_path)
    body = C.narrowed_body_schema(entry, frozen)
    assert body["allOf"][0] is not entry["add_all_of"][0], "a copy, not the entry's object"
    expected = copy.deepcopy(_body(before))
    expected["required"] = expected["required"] + ["target", "payload"]
    expected["allOf"] = ALL_OF
    assert body == expected
    assert frozen == before, "the frozen contract is unchanged"
    assert body is not _body(frozen) and body["allOf"] is not ALL_OF


def test_the_generator_writes_that_body_and_changes_no_other_operation(tmp_path, monkeypatch):
    baseline = _generate(monkeypatch, C.CORRECTIONS_PATH)
    narrowed = _generate(monkeypatch, _corrections_with(tmp_path, _entry()))
    assert _body(narrowed) == C.narrowed_body_schema(_loaded(tmp_path), C.load_contract())
    assert narrowed["paths"][ROUTE[0]][ROUTE[1]]["x-turab-correction"]["add-all-of"] == ALL_OF
    for route, item in baseline["paths"].items():
        for method, op in item.items():
            if (route, method) != ROUTE:
                assert narrowed["paths"][route][method] == op, (route, method)
    assert narrowed["components"] == baseline["components"]
    assert set(narrowed["paths"]) == set(baseline["paths"])


def test_only_corrections_009_011_and_013_use_add_all_of_and_009_is_the_effective_body():
    """The preparatory step activated nothing (review of 0a78e91); Slice 8
    step 3 activated CORRECTION-009, Slice 10 step 1 CORRECTION-011 (its body:
    tests/test_slice10_step1.py), and OQ8-1 CORRECTION-013 (its body:
    tests/test_correction_013.py). Only they use the key. The runtime's
    effective body is the loader's narrowed body of that entry."""
    doc = yaml.safe_load(C.CORRECTIONS_PATH.read_text(encoding="utf-8"))
    assert [e["id"] for e in doc.get("request_body_narrowings") or ()
            if "add_all_of" in e] == ["CORRECTION-009", "CORRECTION-011", "CORRECTION-013"]
    [entry] = [e for e in C.load_request_body_narrowings(C.CORRECTIONS_PATH,
                                                         C.load_contract())
               if e["id"] == "CORRECTION-009"]
    assert C.effective_request_body(OPERATION) == C.narrowed_body_schema(
        entry, C.load_contract())


# --- the effective contract and the runtime refuse the same payload -------------------------

def _number(v) -> bool:
    """A JSON number: not a boolean; a float only if finite (JSON has no NaN
    or infinity)."""
    return (isinstance(v, int) and not isinstance(v, bool)) or \
        (isinstance(v, float) and math.isfinite(v))


def _same(a, b) -> bool:
    """JSON equality (Core §4.2.2): numbers by their mathematical value,
    arrays item by item, objects key by key; a boolean is not a number."""
    if _number(a) and _number(b):
        return a == b
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(_same(x, y) for x, y in zip(a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        return set(a) == set(b) and all(_same(a[k], b[k]) for k in a)
    return type(a) is type(b) and a == b


def _judge(schema, value, components) -> bool:
    """An independent verdict, written here for the subset the loader admits,
    to JSON Schema 2020-12's text: `integer` is any number with a zero
    fractional part (Validation §6.1.1), so 1.0 is one (review of 44c3d65)."""
    if "$ref" in schema:
        if not _judge(components[schema["$ref"].rsplit("/", 1)[1]], value, components):
            return False
    if "anyOf" in schema and not any(_judge(s, value, components) for s in schema["anyOf"]):
        return False
    for branch in schema.get("allOf", ()):
        if not _judge(branch, value, components):
            return False
    if "if" in schema and _judge(schema["if"], value, components):
        if not _judge(schema["then"], value, components):
            return False
    if "type" in schema:
        kinds = {"object": isinstance(value, dict), "array": isinstance(value, list),
                 "string": isinstance(value, str), "null": value is None,
                 "boolean": isinstance(value, bool),
                 "integer": _number(value) and value == math.floor(value),
                 "number": _number(value)}
        declared = schema["type"]
        if not any(kinds[t] for t in (declared if isinstance(declared, list) else [declared])):
            return False
    if "enum" in schema and not any(_same(value, e) for e in schema["enum"]):
        return False
    if "const" in schema and not _same(value, schema["const"]):
        return False
    if "minimum" in schema and _number(value) and value < schema["minimum"]:
        return False
    if "exclusiveMinimum" in schema and _number(value) and value <= schema["exclusiveMinimum"]:
        return False
    if schema.get("format") == "uuid" and isinstance(value, str):
        try:
            uuid.UUID(value)
        except ValueError:
            return False
    if isinstance(value, dict):
        if not set(schema.get("required", ())) <= set(value):
            return False
        properties = schema.get("properties", {})
        if schema.get("additionalProperties") is False and set(value) - set(properties):
            return False
        if not all(_judge(properties[k], v, components) for k, v in value.items()
                   if k in properties):
            return False
    if isinstance(value, list) and "items" in schema:
        if not all(_judge(schema["items"], v, components) for v in value):
            return False
    return True


P, C1 = str(uuid.uuid4()), str(uuid.uuid4())
GOOD = {"intent": "EXPLORING", "transaction_intent": "BUY"}
CRITERION = {"criterion_code": "ROOMS", "importance": "REQUIRED", "operator": "GTE", "value": 3}
BODIES = [
    ("REQUEST, a minimal payload", True,
     {"party_id": P, "consent_id": C1, "target": "REQUEST", "payload": GOOD}),
    ("REQUEST, RENT", True,
     {"party_id": P, "consent_id": C1, "target": "REQUEST",
      "payload": {**GOOD, "transaction_intent": "RENT"}}),
    ("REQUEST, every field", True,
     {"party_id": P, "consent_id": C1, "target": "REQUEST",
      "payload": {**GOOD, "primary_location_id": None, "budget_max_dzd": 0,
                  "criteria": [CRITERION]}}),
    ("target absent", False, {"party_id": P, "consent_id": C1, "payload": GOOD}),
    ("payload absent", False, {"party_id": P, "consent_id": C1, "target": "REQUEST"}),
    ("payload without intent", False,
     {"party_id": P, "consent_id": C1, "target": "REQUEST",
      "payload": {"transaction_intent": "BUY"}}),
    ("payload carries party_id", False,
     {"party_id": P, "consent_id": C1, "target": "REQUEST", "payload": {**GOOD, "party_id": P}}),
    ("payload carries management_mode", False,
     {"party_id": P, "consent_id": C1, "target": "REQUEST",
      "payload": {**GOOD, "management_mode": "ASSISTED"}}),
    ("payload, an unknown intent", False,
     {"party_id": P, "consent_id": C1, "target": "REQUEST",
      "payload": {**GOOD, "intent": "LATER"}}),
    ("payload, a negative budget", False,
     {"party_id": P, "consent_id": C1, "target": "REQUEST",
      "payload": {**GOOD, "budget_max_dzd": -1}}),
    # JSON Schema 2020-12 Validation §6.1.1: "integer" matches any number
    # with a zero fractional part: 1.0 is an integer, 1.5 is not (review of
    # 44c3d65).
    ("payload, a budget of 1.0", True,
     {"party_id": P, "consent_id": C1, "target": "REQUEST",
      "payload": {**GOOD, "budget_max_dzd": 1.0}}),
    ("payload, a budget of 1.5", False,
     {"party_id": P, "consent_id": C1, "target": "REQUEST",
      "payload": {**GOOD, "budget_max_dzd": 1.5}}),
    ("payload, a budget of 10**400", True,
     {"party_id": P, "consent_id": C1, "target": "REQUEST",
      "payload": {**GOOD, "budget_max_dzd": 10 ** 400}}),
    ("payload, a budget given as true", False,
     {"party_id": P, "consent_id": C1, "target": "REQUEST",
      "payload": {**GOOD, "budget_max_dzd": True}}),
    ("payload, a location not a uuid", False,
     {"party_id": P, "consent_id": C1, "target": "REQUEST",
      "payload": {**GOOD, "primary_location_id": "nowhere"}}),
    ("payload, a criterion without its code", False,
     {"party_id": P, "consent_id": C1, "target": "REQUEST",
      "payload": {**GOOD, "criteria": [{k: v for k, v in CRITERION.items()
                                        if k != "criterion_code"}]}}),
    ("payload, criteria not a list", False,
     {"party_id": P, "consent_id": C1, "target": "REQUEST",
      "payload": {**GOOD, "criteria": CRITERION}}),
    ("PROPERTY, any payload: not narrowed here", True,
     {"party_id": P, "consent_id": C1, "target": "PROPERTY", "payload": {"anything": 1}}),
    ("target unknown", False,
     {"party_id": P, "consent_id": C1, "target": "OFFER", "payload": GOOD}),
    ("party_id not a uuid", False,
     {"party_id": "x", "consent_id": C1, "target": "REQUEST", "payload": GOOD}),
    # The frozen body declares no `additionalProperties: false`: the contract
    # admits an unknown top-level key, and a narrowing of the payload does not
    # change that.
    ("an unknown top-level key: the frozen body admits it", True,
     {"party_id": P, "consent_id": C1, "target": "REQUEST", "payload": GOOD, "x": 1}),
]


@pytest.fixture(scope="module")
def both(tmp_path_factory):
    """The body the GENERATOR writes, and the body the LOADER gives the
    runtime, from the same test entry: generated once for the module."""
    tmp = tmp_path_factory.mktemp("add-all-of")
    with pytest.MonkeyPatch.context() as mp:
        generated = _generate(mp, _corrections_with(tmp, _entry()))
    return generated, C.narrowed_body_schema(_loaded(tmp), C.load_contract())


@pytest.mark.parametrize("label, expected, body", BODIES, ids=[b[0] for b in BODIES])
def test_the_effective_contract_and_the_runtime_refuse_the_same_payload(both, label,
                                                                       expected, body):
    generated, loaded = both
    by_contract = _judge(_body(generated), body, generated["components"]["schemas"])
    runtime = C.body_violations(loaded, body, C.load_contract())
    assert by_contract is expected, label
    assert (runtime == []) is expected, (label, runtime)


def test_a_violation_names_where_it_is_and_never_the_value():
    schema = C.narrowed_body_schema(_entry(), C.load_contract())
    body = {"party_id": P, "consent_id": C1, "target": "REQUEST",
            "payload": {**GOOD, "intent": "SECRET-VALUE-q3"}}
    violations = C.body_violations(schema, body, C.load_contract())
    assert violations and all("payload.intent" in v for v in violations)
    assert not any("SECRET-VALUE-q3" in v for v in violations)


def test_the_runtime_refuses_to_judge_a_keyword_it_does_not_read():
    """Fail closed: a schema carrying a keyword the validator does not read is
    not validated as if the keyword were absent."""
    with pytest.raises(C.ContractError, match="pattern"):
        C.body_violations({"type": "string", "pattern": "^a"}, "b", C.load_contract())


# --- invalid correction input is refused ----------------------------------------------------

INVALID = [
    ("not a list", {"type": "object"}, "a non-empty list"),
    ("an empty list", [], "a non-empty list"),
    ("a branch that is not an object", ["x"], "a non-empty list"),
    ("an unread keyword", [{"properties": {"payload": {"pattern": "^a"}}}], "pattern"),
    ("$defs", [{"$defs": {"x": {"type": "object"}}}], r"\$defs"),
    ("a $ref outside the components", [{"$ref": "#/paths/x"}], "components"),
    ("a $ref to no component", [{"$ref": "#/components/schemas/NoSuchThing"}], "NoSuchThing"),
    ("a $ref to a component with an unread keyword",
     [{"properties": {"payload": {"$ref": "#/components/schemas/PhoneInput"}}}], "pattern"),
    ("a format the validator does not assert", [{"properties": {"payload": {"format": "uri"}}}],
     "uri"),
    ("additionalProperties true", [{"additionalProperties": True}], "additionalProperties"),
    ("additionalProperties as a schema", [{"additionalProperties": {"type": "string"}}],
     "additionalProperties"),
    ("then without if", [{"then": {"required": ["target"]}}], "then"),
    ("if without then", [{"if": {"required": ["target"]}}], "if"),
    ("an unknown type", [{"type": "date"}], "date"),
]


@pytest.mark.parametrize("label, value, message", INVALID, ids=[i[0] for i in INVALID])
def test_invalid_add_all_of_is_refused(tmp_path, label, value, message):
    with pytest.raises(C.ContractError, match=message):
        _loaded(tmp_path, add_all_of=value)


# --- the structure of each keyword's value (review of a7a4fe9) ------------------------------
# JSON Schema 2020-12, Validation §6: `required` an array of distinct
# strings; `minimum` a number; `enum` an array (SHOULD be non-empty, its
# items SHOULD be unique: required here); `type` a type name or an array of
# distinct names; `properties` an object of schemas; `anyOf` a non-empty
# array of schemas; `const`, `enum`'s items and `default` JSON values (a YAML
# date is not one). `additionalProperties` true or false only: a schema
# there would not be read by the judge.

A_DATE = datetime.date(2026, 10, 31)

INVALID_VALUES = [
    ("required, a string", [{"required": "target"}], "'required' must be"),
    ("required, a non-string name", [{"required": [1]}], "'required' must be"),
    ("required, a name twice", [{"required": ["target", "target"]}], "'required' must be"),
    ("minimum, a string", [{"properties": {"payload": {"minimum": "1"}}}],
     "'minimum' must be a number"),
    ("minimum, a boolean", [{"properties": {"payload": {"minimum": True}}}],
     "'minimum' must be a number"),
    ("minimum, not finite", [{"properties": {"payload": {"minimum": float("nan")}}}],
     "'minimum' must be a number"),
    ("exclusiveMinimum, a string", [{"properties": {"payload": {"exclusiveMinimum": "0"}}}],
     "'exclusiveMinimum' must be a number"),
    ("exclusiveMinimum, draft 4's boolean",
     [{"properties": {"payload": {"minimum": 0, "exclusiveMinimum": True}}}],
     "'exclusiveMinimum' must be a number"),
    ("exclusiveMinimum, not finite",
     [{"properties": {"payload": {"exclusiveMinimum": float("nan")}}}],
     "'exclusiveMinimum' must be a number"),
    ("exclusiveMinimum, inexact", [{"properties": {"payload": {"exclusiveMinimum": 0.1}}}],
     "'exclusiveMinimum' holds a non-integral number"),
    ("properties, a list", [{"properties": ["payload"]}], "'properties' must be"),
    ("properties, a name not a string", [{"properties": {1: {"type": "string"}}}],
     "'properties' must be"),
    ("enum, a string", [{"properties": {"target": {"enum": "REQUEST"}}}], "'enum' must be"),
    ("enum, empty", [{"properties": {"target": {"enum": []}}}], "'enum' must be"),
    ("enum, a value twice", [{"properties": {"target": {"enum": ["REQUEST", "REQUEST"]}}}],
     "'enum' must be"),
    ("enum, a date", [{"properties": {"target": {"enum": [A_DATE]}}}], "'enum' must be"),
    ("const, a date", [{"properties": {"target": {"const": A_DATE}}}], "'const' must be"),
    ("const, not finite", [{"properties": {"target": {"const": float("inf")}}}],
     "'const' must be"),
    ("default, a date", [{"properties": {"target": {"default": A_DATE}}}], "'default' must be"),
    ("type, an empty list", [{"type": []}], "'type' must be"),
    ("type, a name twice", [{"type": ["string", "string"]}], "'type' must be"),
    ("anyOf, empty", [{"properties": {"payload": {"anyOf": []}}}], "'anyOf' must be"),
    ("anyOf, a mapping", [{"properties": {"payload": {"anyOf": {"type": "string"}}}}],
     "'anyOf' must be"),
    ("format, not a string", [{"properties": {"payload": {"format": ["uuid"]}}}], "format"),
    ("format date-time, in a branch", [{"properties": {"payload": {"format": "date-time"}}}],
     "date-time"),
    ("format date-time, in a referenced component",
     [{"properties": {"payload": {"$ref": "#/components/schemas/StateReconfirm"}}}],
     "date-time"),
]


@pytest.mark.parametrize("label, value, message", INVALID_VALUES,
                         ids=[i[0] for i in INVALID_VALUES])
def test_a_keyword_value_of_the_wrong_structure_is_refused_at_load(tmp_path, label, value,
                                                                   message):
    with pytest.raises(C.ContractError, match=message):
        _loaded(tmp_path, add_all_of=value)


JUDGE_REFUSES = [
    ("required, a string", {"type": "object", "required": "target"}, {"t": 1},
     "'required' must be"),
    ("minimum, a string", {"type": "integer", "minimum": "1"}, 5, "'minimum' must be a number"),
    ("exclusiveMinimum, a string", {"type": "number", "exclusiveMinimum": "0"}, 5,
     "'exclusiveMinimum' must be a number"),
    ("enum, a string", {"enum": "REQUEST"}, "R", "'enum' must be"),
    ("properties, a list", {"type": "object", "properties": ["a"]}, {"a": 1},
     "'properties' must be"),
    ("anyOf, empty", {"anyOf": []}, 1, "'anyOf' must be"),
    ("format date-time", {"type": "string", "format": "date-time"}, "2026-10-31T00:00:00Z",
     "date-time"),
    ("additionalProperties, a schema", {"type": "object", "additionalProperties": {}}, {},
     "additionalProperties"),
    ("if without then", {"if": {"type": "string"}}, "x", "'if' without 'then'"),
    ("a $ref to no component", {"$ref": "#/components/schemas/NoSuchThing"}, 1, "NoSuchThing"),
    ("allOf, empty", {"allOf": []}, 1, "'allOf' must be"),
    ("items, not a schema", {"type": "array", "items": "x"}, [1], "not a schema object"),
]


@pytest.mark.parametrize("label, schema, value, message", JUDGE_REFUSES,
                         ids=[j[0] for j in JUDGE_REFUSES])
def test_the_runtime_refuses_to_judge_a_malformed_keyword_value(label, schema, value,
                                                                message):
    """Fail closed, as for an unread keyword: the judge never reads a value of
    the wrong structure as something else (a string as a list of names, a
    string as a number)."""
    with pytest.raises(C.ContractError, match=message):
        C.body_violations(schema, value, C.load_contract())


def test_the_draft_correction_009_entry_is_accepted_by_the_loader(tmp_path):
    """The literal entry of the draft (its §3), loaded as it stands: the
    stricter checks refuse nothing it needs. The draft file stays as it was;
    the applied entry is checked against it in tests/test_slice8_step3.py."""
    import re

    text = (ROOT / "docs" / "gate" / "drafts"
            / "CORRECTION-009-lead-conversion-payload.DRAFT.md").read_text(encoding="utf-8")
    block = re.search(r"## 3\. The entry, literally.*?```yaml\n(.*?)```", text, re.S).group(1)
    [entry] = yaml.safe_load(block)
    entry["approved"] = "2026-10-31"  # loaded in a temporary copy only
    path = _corrections_with(tmp_path, entry)
    loaded = C.load_request_body_narrowings(path, C.load_contract())
    assert {e["id"] for e in loaded if "add_all_of" in e} == {"CORRECTION-009",
                                                              "CORRECTION-011",
                                                              "CORRECTION-013"}


# --- numbers and equality as JSON Schema states them (review of 44c3d65) --------------------

def test_a_minimum_too_large_for_a_float_is_judged_not_overflowed(tmp_path):
    """`math.isfinite` on a very large int raises OverflowError: the check
    must give a verdict instead. JSON allows the number; it is admitted, and
    compared exactly."""
    huge = 10 ** 400
    _loaded(tmp_path, add_all_of=[{"properties": {"payload": {"properties": {
        "n": {"type": "integer", "minimum": huge}}}}}])
    schema = {"type": "integer", "minimum": huge}
    assert C.body_violations(schema, huge, C.load_contract()) == []
    assert C.body_violations(schema, huge - 1, C.load_contract()) == [f"body: below {huge}"]


@pytest.mark.parametrize("value, holds", [
    (0, False), (0.0, False), (decimal.Decimal("0.0"), False), (-1, False),
    (decimal.Decimal("1e-400"), True), (decimal.Decimal("0.01"), True), (1, True),
    (10 ** 400, True)])
def test_an_exclusive_minimum_is_strict_and_exact(value, holds):
    """JSON Schema 2020-12 Validation §6.2.5: "strictly greater than (not equal to)". An
    exact decimal is compared as it is: `1e-400`, which a float reads as 0, is above 0.
    A value that is no number is not judged by it (§6.2.5 applies to numbers)."""
    schema = {"type": "number", "exclusiveMinimum": 0}
    assert C.body_violations(schema, value, C.load_contract()) == (
        [] if holds else ["body: not above 0"])
    assert C.body_violations({"exclusiveMinimum": 0}, "a", C.load_contract()) == []


def test_equality_is_json_equality_item_by_item():
    """[1] and [true] are different JSON values; 1 and 1.0 the same number."""
    frozen = C.load_contract()
    assert C.body_violations({"const": [1]}, [True], frozen) == ["body: not the required value"]
    assert C.body_violations({"const": [1]}, [1.0], frozen) == []
    assert C.body_violations({"enum": [{"a": 1}]}, {"a": True}, frozen) == [
        "body: not one of the allowed values"]


def test_distinct_json_values_are_not_duplicates_in_an_enum(tmp_path):
    _loaded(tmp_path, add_all_of=[{"properties": {"target": {"enum": [[1], [True]]}}}])


def test_a_number_json_cannot_carry_is_refused_and_the_limit_is_stated():
    """Declared limit: Python's json reads 1e400 as infinity and accepts NaN,
    neither a JSON value. The judge refuses both as not a number; the
    mathematical integer 1e400 is lost by the parser before the judge sees
    it, so an `integer` field refuses it where the contract would not."""
    frozen = C.load_contract()
    for text in ("1e400", "NaN", "-Infinity"):
        assert C.body_violations({"type": "integer"}, json.loads(text), frozen) == [
            "body: not of type integer"], text
        assert C.body_violations({"type": "number"}, json.loads(text), frozen) == [
            "body: not of type number"], text



# --- a narrowing by a condition alone (Slice 10 step 1, CORRECTION-011) ----------------------

def test_an_entry_may_narrow_by_its_branches_alone(tmp_path):
    """`require` may be empty when `add_all_of` narrows; an entry with neither
    is still refused (`requires nothing`, tests/test_correction_004.py)."""
    entry = {**_entry(), "require": [], "frozen_defaults": {}}
    path = _corrections_with(tmp_path, entry)
    loaded = {e["id"]: e for e in C.load_request_body_narrowings(path, C.load_contract())}
    body = C.narrowed_body_schema(loaded[entry["id"]], C.load_contract())
    assert body["allOf"] == ALL_OF
