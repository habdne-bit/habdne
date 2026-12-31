"""CORRECTION-001 / decision D7 — POST /parties is ADMIN and OPERATOR only.

The acceptance criteria are the approver's, stated in the decision, and each
one is a test below:

  1. creation succeeds for ADMIN and for OPERATOR;
  2. CUSTOMER is refused 403, unauthenticated 401;
  3. a refusal creates no PARTY, no account, and assigns no role;
  4. idempotency and audit guarantees still hold;
  5. POST /requests remains available to CUSTOMER within their own resources.

The last one matters most: narrowing PARTY creation must not quietly narrow
the customer's own path. It is asserted at the policy layer because the
endpoint itself is Slice 2 work.

Also tested here is the correction MECHANISM, because an overlay that can
change what the contract says is only safe while it can only ever say less.
"""
from __future__ import annotations

import copy
import pathlib
import subprocess
import sys
import uuid

import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from turab.auth.audit import AccessAuditor, RecordingAuditSink
from turab.auth.contract import (
    load_contract,
    CORRECTIONS_PATH,
    ContractError,
    build_policy_table,
    load_corrections,
    load_request_body_narrowings,
    verify_policy_matches_contract,
)
from turab.auth.roles import Role


@pytest.fixture
def sink():
    return RecordingAuditSink()


@pytest.fixture
def client(app_engine, sink):
    from turab.app import create_app

    app = create_app(engine=app_engine, auditor=AccessAuditor(sink))
    with TestClient(app, raise_server_exceptions=False) as c:
        yield c


@pytest.fixture(autouse=True)
def clean(engine):
    yield
    with Session(bind=engine, future=True) as s:
        s.execute(text("DELETE FROM turab.idempotency_records"))
        s.execute(text("DELETE FROM turab.parties WHERE display_name LIKE 'c001-%'"))
        s.commit()


def _counts(engine) -> tuple[int, int, int]:
    with Session(bind=engine, future=True) as s:
        return (
            s.execute(text("SELECT count(*) FROM turab.parties")).scalar_one(),
            s.execute(text("SELECT count(*) FROM turab.user_accounts")).scalar_one(),
            s.execute(text("SELECT count(*) FROM turab.user_account_roles")).scalar_one(),
        )


def body(name: str) -> dict:
    return {"kind": "PERSON", "display_name": name}


# --- 1. the authorized roles succeed --------------------------------------

@pytest.mark.parametrize("who", ["ACC_ADMIN", "ACC_OPERATOR"])
def test_an_authorized_staff_role_creates_a_party(client, ids, engine, who):
    r = client.post(
        "/parties", json=body(f"c001-{who}"),
        headers={"Authorization": f"Bearer {getattr(ids, who)}",
                 "Idempotency-Key": f"c001-ok-{who}"},
    )
    assert r.status_code == 201, r.text
    assert r.json()["display_name"] == f"c001-{who}"
    with Session(bind=engine, future=True) as s:
        assert s.execute(
            text("SELECT count(*) FROM turab.parties WHERE party_id = :p"),
            {"p": uuid.UUID(r.json()["party_id"])},
        ).scalar_one() == 1


# --- 2. the refusals ------------------------------------------------------

def test_a_customer_is_refused_403(client, ids):
    r = client.post("/parties", json=body("c001-cust"),
                    headers={"Authorization": f"Bearer {ids.ACC_AMINA}",
                             "Idempotency-Key": "c001-cust"})
    assert r.status_code == 403
    assert r.json()["code"] == "ROLE_NOT_PERMITTED"


def test_an_unauthenticated_caller_is_refused_401(client):
    r = client.post("/parties", json=body("c001-anon"),
                    headers={"Idempotency-Key": "c001-anon"})
    assert r.status_code == 401


def test_a_reviewer_is_also_refused(client, ids):
    """REVIEWER is not in the corrected set either, and was never in the
    frozen one. The correction removed CUSTOMER; it added nobody."""
    r = client.post("/parties", json=body("c001-rev"),
                    headers={"Authorization": f"Bearer {ids.ACC_REVIEWER}",
                             "Idempotency-Key": "c001-rev"})
    assert r.status_code == 403


# --- 3. a refusal writes nothing -----------------------------------------

@pytest.mark.parametrize("headers", [
    {"Authorization": "CUSTOMER"},   # resolved below
    {},                              # unauthenticated
])
def test_a_refusal_creates_no_party_no_account_and_no_role(
    client, ids, engine, headers
):
    if headers.get("Authorization") == "CUSTOMER":
        headers = {"Authorization": f"Bearer {ids.ACC_AMINA}"}
    before = _counts(engine)
    r = client.post("/parties", json=body("c001-nothing"),
                    headers={**headers, "Idempotency-Key": "c001-nothing"})
    assert r.status_code in (401, 403)
    assert _counts(engine) == before


def test_a_refusal_claims_no_idempotency_record_in_its_own_scope(client, ids, engine):
    """A denied command must not consume its key.

    Checked DIRECTLY, in the scope the contract defines: §2.3 keys the record
    on (actor, route, key), so the question is whether a row exists for THAT
    actor on THAT route with THAT key. An earlier version of this test also
    retried with a different actor and treated the success as proof; it was
    not, because a different actor is a different scope and would have
    succeeded either way. The claim has been narrowed to what is tested.
    """
    key = "c001-denied-key"
    denied = client.post(
        "/parties", json=body("c001-denied"),
        headers={"Authorization": f"Bearer {ids.ACC_AMINA}", "Idempotency-Key": key},
    )
    assert denied.status_code == 403

    with Session(bind=engine, future=True) as s:
        in_scope = s.execute(
            text("""SELECT count(*) FROM turab.idempotency_records
                     WHERE actor_account_id = :a
                       AND route_key = :r
                       AND idempotency_key = :k"""),
            {"a": ids.ACC_AMINA, "r": "POST /parties", "k": key},
        ).scalar_one()
        anywhere = s.execute(
            text("SELECT count(*) FROM turab.idempotency_records "
                 "WHERE idempotency_key = :k"),
            {"k": key},
        ).scalar_one()
    assert in_scope == 0, "the refused attempt claimed a key it never executed"
    assert anywhere == 0


def test_the_refusal_is_audited(client, ids, sink):
    client.post("/parties", json=body("c001-audit"),
                headers={"Authorization": f"Bearer {ids.ACC_AMINA}",
                         "Idempotency-Key": "c001-audit"})
    denials = [r for r in sink.records
               if r.operation_id == "postParties" and r.decision == "DENY"]
    assert denials, "a denied command must leave an audit record (R6.3a)"


# --- 4. idempotency still holds for the callers who ARE authorized --------

def test_idempotency_is_unchanged_for_an_authorized_caller(client, ids, engine):
    headers = {"Authorization": f"Bearer {ids.ACC_OPERATOR}",
               "Idempotency-Key": "c001-replay"}
    first = client.post("/parties", json=body("c001-replay"), headers=headers)
    second = client.post("/parties", json=body("c001-replay"), headers=headers)
    assert first.status_code == 201 and second.status_code == 201
    assert first.json()["party_id"] == second.json()["party_id"]
    with Session(bind=engine, future=True) as s:
        assert s.execute(
            text("SELECT count(*) FROM turab.parties WHERE display_name = :d"),
            {"d": "c001-replay"},
        ).scalar_one() == 1


def test_the_key_is_still_required(client, ids):
    r = client.post("/parties", json=body("c001-nokey"),
                    headers={"Authorization": f"Bearer {ids.ACC_OPERATOR}"})
    assert r.status_code != 201
    assert r.json()["code"] == "IDEMPOTENCY_KEY_REQUIRED"


# --- 5. the customer's own path is untouched ------------------------------

def test_the_customer_may_still_create_their_own_request(ids):
    """The decision says so explicitly: restricting PARTY creation to staff
    does not remove the customer's REQUEST path. Asserted at the policy layer
    because the endpoint itself is Slice 2."""
    policy = build_policy_table().get("postRequests")
    assert policy is not None
    assert Role.CUSTOMER in policy.roles


def test_the_correction_touched_exactly_one_operation():
    corrections = load_corrections()
    assert set(corrections) == {"postParties"}


def test_no_other_operation_lost_a_role(ids):
    """A correction file is a blunt instrument; prove it cut once."""
    doc = yaml.safe_load(
        pathlib.Path("docs/handoff/05_API/openapi_v0.2.3.yaml").read_text(encoding="utf-8")
    )
    table = build_policy_table()
    for path, item in doc["paths"].items():
        for method, op in item.items():
            if not isinstance(op, dict) or "operationId" not in op:
                continue
            declared = op.get("x-roles")
            if not declared:
                continue
            policy = table.get(op["operationId"])
            expected = frozenset(Role(r) for r in declared)
            if op["operationId"] == "postParties":
                assert policy.roles == frozenset({Role.ADMIN, Role.OPERATOR})
            else:
                assert policy.roles == expected, op["operationId"]


# --- the mechanism itself -------------------------------------------------

def test_the_policy_table_still_matches_the_contract_as_corrected():
    verify_policy_matches_contract(build_policy_table())


def test_the_frozen_contract_is_not_edited():
    """The whole point: the published package stays byte-for-byte."""
    import hashlib

    frozen = pathlib.Path("docs/handoff/05_API/openapi_v0.2.3.yaml")
    assert hashlib.sha256(frozen.read_bytes()).hexdigest() == (
        "b3b1eb864836d14e275d58e312f960e0e45c7e5b80d2170b54c0e8b39c1f7b72"
    )


def test_a_correction_may_only_narrow(tmp_path):
    """The invariant that keeps this file from being a back door.

    A correction that ADDS a role is a grant of access, and a grant of access
    is a contract change requiring a new official package — never a local
    overlay.
    """
    widening = tmp_path / "widen.yaml"
    widening.write_text(yaml.safe_dump({
        "baseline": "0.2.3",
        "corrections": [{
            "id": "TEST-WIDEN", "decision": "none", "operation_id": "getMeParty",
            "field": "x-roles", "frozen": ["CUSTOMER"],
            "corrected": ["CUSTOMER", "ADMIN"],
        }],
    }))
    with pytest.raises(ContractError) as exc:
        load_corrections(widening)
    assert "only NARROW" in str(exc.value)


def test_a_correction_must_name_a_decision(tmp_path):
    f = tmp_path / "nodecision.yaml"
    f.write_text(yaml.safe_dump({
        "baseline": "0.2.3",
        "corrections": [{
            "id": "TEST-NODEC", "operation_id": "postParties", "field": "x-roles",
            "frozen": ["ADMIN", "OPERATOR", "CUSTOMER"], "corrected": ["ADMIN"],
        }],
    }))
    with pytest.raises(ContractError) as exc:
        load_corrections(f)
    assert "names no decision" in str(exc.value)


def test_a_correction_cannot_empty_an_operation(tmp_path):
    f = tmp_path / "empty.yaml"
    f.write_text(yaml.safe_dump({
        "baseline": "0.2.3",
        "corrections": [{
            "id": "TEST-EMPTY", "decision": "x", "operation_id": "postParties",
            "field": "x-roles", "frozen": ["ADMIN"], "corrected": [],
        }],
    }))
    with pytest.raises(ContractError):
        load_corrections(f)


def test_the_committed_correction_describes_the_contract_as_it_stands():
    """Invariant 2: if the published package changes, a correction written
    against the old text must fail loudly rather than apply to the new."""
    doc = yaml.safe_load(CORRECTIONS_PATH.read_text(encoding="utf-8"))
    contract = yaml.safe_load(
        pathlib.Path("docs/handoff/05_API/openapi_v0.2.3.yaml").read_text(encoding="utf-8")
    )
    by_id = {
        op["operationId"]: op
        for item in contract["paths"].values()
        for op in item.values()
        if isinstance(op, dict) and "operationId" in op
    }
    for entry in doc["corrections"]:
        assert sorted(entry["frozen"]) == sorted(by_id[entry["operation_id"]]["x-roles"])


# --- the effective contract -----------------------------------------------
#
# Applying a correction to the runtime policy table alone leaves everyone who
# READS a contract — developers, documentation, client generators — looking at
# roles that are not the ones enforced. The effective contract is the derived
# artifact that says what is actually in force; these tests keep it derived.

ROOT = pathlib.Path(__file__).resolve().parents[1]
EFFECTIVE = ROOT / "docs" / "api" / "openapi_effective_v0.2.3.yaml"


def _effective() -> dict:
    return yaml.safe_load(EFFECTIVE.read_text(encoding="utf-8"))


def _operations(doc: dict):
    for path, item in doc["paths"].items():
        for method, op in item.items():
            if isinstance(op, dict) and "operationId" in op:
                yield path, method, op


def test_the_effective_contract_is_current():
    """It is generated; a stale copy is worse than none, because it reads as
    authoritative while describing something that is no longer enforced."""
    result = subprocess.run(
        [sys.executable, "db/gate/generate_effective_contract.py", "--check"],
        capture_output=True, text=True, cwd=pathlib.Path.cwd(),
    )
    assert result.returncode == 0, result.stdout + result.stderr


def test_the_effective_contract_matches_the_policy_table():
    """The binding claim, in BOTH directions.

    This test used to walk the effective contract and look each operation up
    in the policy table — one direction only — so the three G3-6 operations,
    enforced by the table and absent from the document, passed it (review of
    0a66f8e). It now runs the gate's own parity check: documented, listed and
    enforced must be one set; the effective contract's roles must equal
    the policy table's. (The inventory's own text, roles included, is held to
    the effective contract by `generate_api_inventory.py --check`.)
    """
    sys.path.insert(0, str(ROOT / "db" / "gate"))
    import verify_policy_parity

    assert verify_policy_parity.problems() == []


def test_every_added_operation_carries_its_addendum_identity():
    """An addition is recoverable from the document: which addendum, which
    decision, and which Delta text by sha256 — and that digest is the one the
    Delta has NOW."""
    import hashlib

    from turab.auth.contract import load_addenda

    added = {op["operationId"]: op for _, _, op in _operations(_effective())
             if "x-turab-addendum" in op}
    declared_by = {op["operationId"]: a["addendum"]["id"] for a in load_addenda()
                   for _, _, op in _operations(a)}
    # ADD-G3-6's three, the Slice 8 addendum's four, the Slice 9 addendum's six,
    # the three of Slice 9's deferred rows, Slice 10's report, C02's conversion,
    # D05's two and Q10-5's one.
    assert set(added) == set(declared_by) and len(declared_by) == 21
    assert sorted(set(declared_by.values())) == [
        "ADD-C02", "ADD-D05", "ADD-G3-6", "ADD-Q10-5", "ADD-SLICE10", "ADD-SLICE8", "ADD-SLICE9",
        "ADD-SLICE9-B"]
    for oid, op in added.items():
        identity = op["x-turab-addendum"]
        assert identity["id"] == declared_by[oid] and identity["kind"] == "ADDITION"
        delta = ROOT / identity["delta_document"]
        assert hashlib.sha256(delta.read_bytes()).hexdigest() == identity["delta_sha256"]


def test_no_added_operation_exists_in_the_frozen_package():
    frozen = {op["operationId"] for _, _, op in _operations(load_contract())}
    added = {op["operationId"] for _, _, op in _operations(_effective())
             if "x-turab-addendum" in op}
    assert added and not (added & frozen)


def test_every_corrected_operation_carries_its_correction_identity():
    """The published text must stay recoverable from the generated file."""
    corrected = {
        op["operationId"]: op for _, _, op in _operations(_effective())
        if "x-turab-correction" in op
    }
    narrowed = {e["operation_id"] for e in load_request_body_narrowings()}
    from turab.auth.contract import load_request_default_changes, load_request_field_additions

    changed = {e["operation_id"] for e in load_request_default_changes()}
    extended = {e["operation_id"] for e in load_request_field_additions()}
    assert set(corrected) == set(load_corrections()) | narrowed | changed | extended
    marker = corrected["postParties"]["x-turab-correction"]
    assert marker["id"] == "CORRECTION-001"
    assert marker["decision"] == "D7"
    assert sorted(marker["frozen-x-roles"]) == ["ADMIN", "CUSTOMER", "OPERATOR"]
    assert sorted(corrected["postParties"]["x-roles"]) == ["ADMIN", "OPERATOR"]


ANNOTATIONS = ("x-turab-correction", "x-turab-workflow")


def test_the_effective_contract_changes_nothing_else():
    """A generated contract is a blunt instrument too: prove it edited exactly
    what the corrections name and copied the rest verbatim.

    TURAB's own annotations are stripped before comparing — they are additive
    metadata, not a change to the contract's shape — and asserted separately
    below so stripping them cannot hide an edit.
    """
    frozen = yaml.safe_load(
        pathlib.Path("docs/handoff/05_API/openapi_v0.2.3.yaml").read_text(encoding="utf-8")
    )
    effective = _effective()
    # Frozen paths, plus exactly the paths the approved addenda add — nothing
    # else. The additions themselves are compared with their addendum below.
    from turab.auth.contract import load_addenda

    addenda = load_addenda()
    added_paths = {p for a in addenda for p in a["paths"]}
    assert set(effective["paths"]) == set(frozen["paths"]) | added_paths

    for addendum in addenda:
        for path, method, op in _operations(addendum):
            got = dict(effective["paths"][path][method])
            assert got.pop("x-turab-addendum")["id"] == addendum["addendum"]["id"]
            assert got == op, f"{op['operationId']} differs from its addendum"
        for section, entries in (addendum.get("components") or {}).items():
            assert not set(entries) & set(frozen["components"].get(section, {}))
            for name, value in entries.items():
                assert effective["components"][section][name] == value
    for section, entries in frozen["components"].items():
        for name, value in entries.items():
            assert effective["components"][section][name] == value, (
                f"components.{section}.{name} was altered")

    role_corrected = set(load_corrections())
    narrowings = {e["operation_id"]: e for e in load_request_body_narrowings()}
    from turab.auth.contract import (load_request_default_changes,
                                     load_request_field_additions, load_response_additions)

    defaults = {e["operation_id"]: e for e in load_request_default_changes()}
    extensions = {e["operation_id"]: e for e in load_request_field_additions()}
    additions: dict[str, list] = {}
    for entry in load_response_additions():
        additions.setdefault(entry["operation_id"], []).append(entry)
    for path, method, op in _operations(frozen):
        other = {
            k: v for k, v in effective["paths"][path][method].items()
            if k not in ANNOTATIONS
        }
        # CORRECTION-007 / CORRECTION-008 kind (G7-17 (vi)): an added error
        # response, checked against its entry here, written out without the
        # production transformation, then removed, so that every other part
        # of the operation must still equal the frozen one.
        for entry in additions.get(op["operationId"], ()):
            responses = dict(other["responses"])
            got = responses.pop(entry["status"])
            assert entry["status"] not in op["responses"]
            assert got == {
                "description": " ".join(entry["description"].split()),
                "content": {"application/problem+json": {
                    "schema": {"$ref": "#/components/schemas/Problem"}}},
                "x-turab-correction": {
                    "id": entry["id"], "kind": "RESPONSE_ADDITION",
                    "decision": " ".join(entry["decision"].split()),
                    "approved": str(entry.get("approved", "")), "code": entry["code"],
                    "frozen-statuses": sorted(entry["frozen_statuses"]),
                    "reference": entry["reference"]},
            }, f"{entry['id']} adds a response other than its entry"
            other = {**other, "responses": responses}
        if op["operationId"] in narrowings:
            # CORRECTION-004 kind: exactly the named fields become required
            # and lose their default. The expected operation is built by that
            # transformation of the frozen one, and nothing else may differ.
            entry = narrowings[op["operationId"]]
            expected = copy.deepcopy(op)
            holder = expected["requestBody"]["content"]["application/json"]
            ref = holder["schema"].get("$ref")
            if ref is not None:
                # CORRECTION-005 kind: the body becomes an operation-local copy
                # of the component; the component itself is compared above.
                holder["schema"] = copy.deepcopy(
                    frozen["components"]["schemas"][ref.rsplit("/", 1)[1]])
            schema = holder["schema"]
            schema["required"] = list(schema.get("required") or []) + list(entry["require"])
            for field in entry["require"]:
                schema["properties"][field].pop("default", None)
            for field in entry.get("non_null") or ():
                declared = schema["properties"][field]
                if "anyOf" in declared:
                    # CORRECTION-006 kind: the `{type: 'null'}` branch goes;
                    # one branch left replaces the `anyOf`.
                    kept = [b for b in declared["anyOf"] if b != {"type": "null"}]
                    rest = {k: v for k, v in declared.items() if k != "anyOf"}
                    schema["properties"][field] = (
                        {**rest, **kept[0]} if len(kept) == 1 else {**rest, "anyOf": kept})
                    continue
                kept = [t for t in declared["type"] if t != "null"]
                declared["type"] = kept[0] if len(kept) == 1 else kept
            for field, values in (entry.get("enum") or {}).items():
                schema["properties"][field]["enum"] = list(values)
            if entry.get("add_all_of"):
                # CORRECTION-009 kind (Slice 8 Q-B3 (a); in force since Slice 8
                # step 3): the entry's branches appended to the body's allOf.
                schema["allOf"] = (list(schema.get("allOf") or [])
                                   + copy.deepcopy(entry["add_all_of"]))
            assert other == expected, f"{op['operationId']} changed beyond its narrowing"
        elif op["operationId"] in role_corrected:
            # Only x-roles may differ, and it is asserted exactly elsewhere.
            other.pop("x-roles", None)
            expected = {k: v for k, v in op.items() if k != "x-roles"}
            assert other == expected, f"{op['operationId']} changed beyond its roles"
        elif op["operationId"] in defaults:
            # CORRECTION-010 kind: one field of the inline body has another default.
            entry = defaults[op["operationId"]]
            expected = copy.deepcopy(op)
            expected["requestBody"]["content"]["application/json"]["schema"]["properties"][
                entry["field"]]["default"] = entry["effective_default"]
            assert other == expected, f"{op['operationId']} changed beyond its default"
        elif op["operationId"] in extensions:
            # CORRECTION-012 kind: one more optional field in the inline body.
            entry = extensions[op["operationId"]]
            expected = copy.deepcopy(op)
            expected["requestBody"]["content"]["application/json"]["schema"]["properties"][
                entry["field"]] = {**entry["schema"], "description": " ".join(
                    entry["schema"]["description"].split())}
            assert other == expected, f"{op['operationId']} changed beyond its added field"
        else:
            assert other == op, f"{op['operationId']} changed unexpectedly"


def test_annotations_appear_only_where_a_correction_names_them():
    """Stripping the annotations above is only safe if they are accounted for."""
    corrections = yaml.safe_load(CORRECTIONS_PATH.read_text(encoding="utf-8"))
    named = {
        "x-turab-correction": {
            e["operation_id"] for e in (corrections.get("corrections") or [])
        } | {
            e["operation_id"] for e in (corrections.get("request_body_narrowings") or [])
        } | {
            e["operation_id"] for e in (corrections.get("request_default_changes") or [])
        } | {
            e["operation_id"] for e in (corrections.get("request_field_additions") or [])
        },
        "x-turab-workflow": {
            e["operation_id"] for e in (corrections.get("workflow_adoptions") or [])
        },
    }
    for annotation, expected in named.items():
        carrying = {
            op["operationId"] for _, _, op in _operations(_effective())
            if annotation in op
        }
        assert carrying == expected, (annotation, carrying, expected)


def test_the_adopted_workflow_is_recorded_in_the_effective_contract():
    """A reader of the contract must be able to learn that ACTIVE -> PAUSED
    was adopted, and where it is written down."""
    state_op = next(
        op for _, _, op in _operations(_effective())
        if op["operationId"] == "postRequestsRequestIdState"
    )
    marker = state_op["x-turab-workflow"]
    assert marker["id"] == "CORRECTION-002"
    assert "ACTIVE -> PAUSED" in marker["summary"]
    assert marker["reference"] == "docs/gate/REQUEST_STATE_TRANSITIONS.md"
    assert pathlib.Path(marker["reference"]).exists()


def test_the_api_inventory_is_generated_from_the_effective_contract():
    """Developer-facing documentation must show enforced roles, not narrowed
    ones. The inventory is what a developer reads to know who may call what."""
    inventory = pathlib.Path("docs/api/API_INVENTORY_GENERATED.md").read_text(
        encoding="utf-8"
    )
    row = next(ln for ln in inventory.splitlines() if "`postParties`" in ln)
    assert "`ADMIN`, `OPERATOR`" in row
    assert "CUSTOMER" not in row.split("|")[4]


def test_the_parity_check_fails_on_the_documents_that_shipped_in_0a66f8e(
    tmp_path, monkeypatch
):
    """The regression, reproduced: an effective contract and an inventory
    without the three G3-6 operations — what 0a66f8e shipped — must fail,
    naming exactly those three, in the enforced-but-undocumented direction."""
    sys.path.insert(0, str(ROOT / "db" / "gate"))
    import verify_policy_parity

    doc = _effective()
    added = {op["operationId"] for _, _, op in _operations(doc)
             if "x-turab-addendum" in op}
    for path in [p for p, item in doc["paths"].items()
                 if any(isinstance(op, dict) and "x-turab-addendum" in op
                        for op in item.values())]:
        del doc["paths"][path]
    stale = tmp_path / "effective.yaml"
    stale.write_text(yaml.safe_dump(doc), encoding="utf-8")
    inventory = (ROOT / "docs" / "api" / "API_INVENTORY_GENERATED.md").read_text(
        encoding="utf-8")
    stale_inventory = tmp_path / "inventory.md"
    stale_inventory.write_text("\n".join(
        line for line in inventory.splitlines()
        if not any(f"`{op}`" in line for op in added)) + "\n", encoding="utf-8")
    monkeypatch.setattr(verify_policy_parity, "EFFECTIVE", stale)
    monkeypatch.setattr(verify_policy_parity, "INVENTORY", stale_inventory)

    found = verify_policy_parity.problems()
    assert sorted(found) == sorted(
        f"{op}: in the policy table, absent from the effective contract"
        for op in added)
