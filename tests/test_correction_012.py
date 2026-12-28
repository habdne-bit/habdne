"""CORRECTION-012 and F05: a reconfirmation may say since when the availability
holds.

Ref: `docs/contract/CORRECTION-012-availability-valid-from.md`;
`RED_TEAM_ACCEPTANCE_TESTS_v0.2.md` F05 ("Owner says on Sep 20 that property was
sold Sep 5. `recorded_at` and `valid_from` must preserve the distinction");
Developer Reference Spec v0.1 §7 and M-15. The frozen package declares no such
field and is not modified.

What this file proves: the entry, the effective contract and the body model say
the same thing; the loader refuses every shape that is not one optional field
added to an open inline body; and the command writes the date where F05 asks for
it, and nowhere else.
"""
from __future__ import annotations

import copy
import pathlib
import uuid
from datetime import UTC, datetime, timedelta

import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import text

from turab.auth.contract import CORRECTIONS_PATH, ContractError, load_contract

ROOT = pathlib.Path(__file__).resolve().parents[1]
EFFECTIVE = ROOT / "docs" / "api" / "openapi_effective_v0.2.3.yaml"
PATH = "/properties/{property_id}/reconfirm"


def load_request_field_additions(*a, **kw):
    """Imported where used: this file is collected on a tree without it."""
    import turab.auth.contract as contract

    assert hasattr(contract, "load_request_field_additions"), "the loader does not exist"
    return contract.load_request_field_additions(*a, **kw)


def _operation(doc, path=PATH):
    return doc["paths"][path]["post"]


def _schema(doc, path=PATH):
    return _operation(doc, path)["requestBody"]["content"]["application/json"]["schema"]


def _entry():
    entries = load_request_field_additions()
    assert [e["id"] for e in entries] == ["CORRECTION-012"]
    return entries[0]


# --- the entry and the effective contract -----------------------------------------------

def test_the_entry_adds_one_optional_instant():
    e = _entry()
    assert (e["operation_id"], e["field"]) == ("postPropertiesPropertyIdReconfirm", "valid_from")
    assert (e["schema"]["type"], e["schema"]["format"]) == ("string", "date-time")
    assert e["frozen_properties"] == ["availability", "confirmed_at", "notes"]
    assert (ROOT / e["reference"]).is_file()


def test_the_effective_operation_is_the_frozen_one_with_the_field_added():
    """The expectation is written here, independently of the generator."""
    frozen, effective = load_contract(), yaml.safe_load(EFFECTIVE.read_text(encoding="utf-8"))
    entry = _entry()
    expected = copy.deepcopy(_operation(frozen))
    expected["requestBody"]["content"]["application/json"]["schema"]["properties"][
        "valid_from"] = {"type": "string", "format": "date-time",
                         "description": " ".join(entry["schema"]["description"].split())}
    expected["x-turab-correction"] = {
        "id": "CORRECTION-012", "kind": "REQUEST_FIELD_ADDITION",
        "decision": " ".join(entry["decision"].split()), "approved": "2026-12-28",
        "field": "valid_from", "frozen-properties": ["availability", "confirmed_at", "notes"],
        "runtime-rule": " ".join(entry["runtime_rule"].split()),
        "reference": entry["reference"]}
    assert _operation(effective) == expected
    assert _schema(effective)["required"] == ["availability"], "the field stays optional"


def test_the_frozen_package_does_not_declare_it():
    assert "valid_from" not in _schema(load_contract())["properties"]


def test_the_body_model_has_the_fields_the_effective_contract_declares():
    from turab.api.routes.properties import PropertyReconfirm

    declared = _schema(yaml.safe_load(EFFECTIVE.read_text(encoding="utf-8")))["properties"]
    assert set(PropertyReconfirm.model_fields) == set(declared)


# --- the loader's refusals --------------------------------------------------------------

def _refusal(tmp_path, change, contract=None):
    doc = yaml.safe_load(CORRECTIONS_PATH.read_text(encoding="utf-8"))
    assert doc.get("request_field_additions"), "no request_field_additions section"
    change(doc["request_field_additions"])
    path = tmp_path / "corrections.yaml"
    path.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
    return lambda: load_request_field_additions(path, contract=contract)


def _set(key, value):
    return lambda entries: entries[0].update({key: value})


def _again(**over):
    return lambda entries: entries.append({**entries[0], **over})


INSTANT = {"type": "string", "format": "date-time", "description": "x"}


@pytest.mark.parametrize("label, change, message", [
    ("an unknown key: the field cannot be made required", _set("require", ["valid_from"]),
     "unknown key"),
    ("no id", _set("id", None), "missing or duplicated id"),
    ("a reused id", _again(), "missing or duplicated id"),
    ("an id of another section", _set("id", "CORRECTION-010"), "missing or duplicated id"),
    ("no decision", _set("decision", ""), "names no decision"),
    ("an unknown operation", _set("operation_id", "postNothing"), "not in the frozen contract"),
    ("the same operation twice", _again(id="CORRECTION-900"), "already extended"),
    ("an operation a role correction marks", _set("operation_id", "postParties"),
     "already corrected"),
    ("an operation a narrowing marks", _set("operation_id", "postRequestsRequestIdMatchingRun"),
     "already corrected"),
    ("an operation a default change marks",
     _set("operation_id", "postIdentityCandidatesGenerate"), "already corrected"),
    ("a body that is not written in the operation", _set("operation_id", "postClaims"),
     "no inline body"),
    ("a field the body declares", _set("field", "notes"), "already declares"),
    ("no field", _set("field", ""), "names no field"),
    ("stale frozen properties", _set("frozen_properties", ["availability"]), "stale"),
    ("no schema", _set("schema", None), "schema"),
    ("no description", _set("schema", {"type": "string"}), "schema"),
    ("a reference", _set("schema", {"$ref": "#/components/schemas/Problem"}), "schema"),
    ("a default", _set("schema", {**INSTANT, "default": "2026-01-01T00:00:00Z"}), "schema"),
    ("a nullable field", _set("schema", {**INSTANT, "type": ["string", "null"]}), "schema"),
    ("an object", _set("schema", {"type": "object", "description": "x"}), "schema"),
])
def test_the_loader_refuses_what_is_not_one_optional_field(tmp_path, label, change, message):
    with pytest.raises(ContractError, match=message):
        _refusal(tmp_path, change)()


def test_the_loader_refuses_a_package_whose_body_changed(tmp_path):
    contract = copy.deepcopy(load_contract())
    _schema(contract)["properties"]["channel"] = {"type": "string"}
    with pytest.raises(ContractError, match="stale"):
        _refusal(tmp_path, lambda entries: None, contract)()


def test_the_loader_refuses_a_closed_body(tmp_path):
    """A field added to a closed body would accept what the package refuses."""
    contract = copy.deepcopy(load_contract())
    _schema(contract)["additionalProperties"] = False
    with pytest.raises(ContractError, match="closed"):
        _refusal(tmp_path, lambda entries: None, contract)()


def test_the_application_refuses_to_start_on_a_bad_entry(monkeypatch):
    import turab.auth.contract as contract

    def bad(*a, **kw):
        raise ContractError("CORRECTION-012: refused here")

    monkeypatch.setattr(contract, "load_request_field_additions", bad, raising=False)
    with pytest.raises(ContractError, match="refused here"):
        contract.build_policy_table()


# --- the command ------------------------------------------------------------------------

@pytest.fixture
def client(app_engine):
    from turab.app import create_app

    with TestClient(create_app(engine=app_engine), raise_server_exceptions=False) as c:
        yield c


def _headers(account, key=None):
    return {"Authorization": f"Bearer {account}", "Idempotency-Key": key or str(uuid.uuid4())}


@pytest.fixture
def prop(client, ids):
    r = client.post("/properties", headers=_headers(ids.ACC_AMINA), json={
        "property_type": "LAND", "supply_mode": "PUBLIC", "management_mode": "SELF_MANAGED",
        "claim_status": "CLAIMED"})
    assert r.status_code == 201, r.text
    return r.json()["property_id"]


def _reconfirm(client, account, prop, key=None, **body):
    return client.post(f"/properties/{prop}/reconfirm", headers=_headers(account, key), json=body)


def _all(engine, sql, **p):
    with engine.connect() as conn:
        return [dict(r) for r in conn.execute(text(sql), p).mappings()]


def _claims(engine, prop, attribute):
    return _all(engine, """SELECT * FROM turab.claims WHERE property_id = :p
                              AND attribute_code = :a ORDER BY recorded_at""",
                p=prop, a=attribute)


def _property(engine, prop):
    [row] = _all(engine, "SELECT * FROM turab.properties WHERE property_id = :p", p=prop)
    return row


def _state(engine):
    [row] = _all(engine, """SELECT (SELECT count(*) FROM turab.claims) AS claims,
                                   (SELECT count(*) FROM turab.observations) AS observations,
                                   (SELECT count(*) FROM turab.idempotency_records) AS keys""")
    return row


NOW = datetime.now(UTC).replace(microsecond=0)
SOLD, LEARNED = NOW - timedelta(days=20), NOW - timedelta(days=5)


@pytest.mark.parametrize("who", ["ACC_AMINA", "ACC_OPERATOR"])
def test_f05_the_date_of_the_sale_is_kept_apart_from_the_date_it_was_recorded(
        client, engine, ids, prop, who):
    """The scenario: the sale is fifteen days older than the call that told of
    it, and the call is entered now. Three different instants, none lost."""
    r = _reconfirm(client, getattr(ids, who), prop, availability="UNAVAILABLE",
                   confirmed_at=LEARNED.isoformat(), valid_from=SOLD.isoformat(), notes="sold")
    assert r.status_code == 200, r.text
    claim = _claims(engine, prop, "current_availability")[-1]
    assert (claim["claimed_value"], claim["valid_from"], claim["valid_to"]) == (
        "UNAVAILABLE", SOLD, None)
    assert NOW <= claim["recorded_at"] <= datetime.now(UTC), "when TURAB was told"
    row = _property(engine, prop)
    assert row["current_availability"] == "UNAVAILABLE"
    assert row["availability_last_confirmed_at"] == LEARNED, "not the date of the sale"


def test_the_date_belongs_to_the_availability_alone(client, engine, ids, prop):
    """`availability_last_confirmed_at` did not become true on the date of the sale."""
    assert _reconfirm(client, ids.ACC_AMINA, prop, availability="UNAVAILABLE",
                      valid_from=SOLD.isoformat()).status_code == 200
    [other] = _claims(engine, prop, "availability_last_confirmed_at")
    assert other["valid_from"] is None


def test_without_the_date_nothing_is_supposed(client, engine, ids, prop):
    """TURAB does not say "since today" for a caller who gave no date."""
    r = _reconfirm(client, ids.ACC_AMINA, prop, availability="AVAILABLE",
                   confirmed_at=LEARNED.isoformat())
    assert r.status_code == 200, r.text
    assert _claims(engine, prop, "current_availability")[-1]["valid_from"] is None


def test_the_answer_is_the_declared_property_and_nothing_more(client, ids, prop):
    plain = _reconfirm(client, ids.ACC_AMINA, prop, availability="AVAILABLE").json()
    dated = _reconfirm(client, ids.ACC_AMINA, prop, availability="UNAVAILABLE",
                       valid_from=SOLD.isoformat()).json()
    assert set(dated) == set(plain)


def test_the_date_may_equal_the_confirmation(client, engine, ids, prop):
    r = _reconfirm(client, ids.ACC_AMINA, prop, availability="UNAVAILABLE",
                   confirmed_at=LEARNED.isoformat(), valid_from=LEARNED.isoformat())
    assert r.status_code == 200, r.text
    assert _claims(engine, prop, "current_availability")[-1]["valid_from"] == LEARNED


@pytest.mark.parametrize("label, dates", [
    ("null", {"valid_from": None}),
    ("empty", {"valid_from": ""}),
    ("no offset", {"valid_from": "2026-01-01T00:00:00"}),
    ("in the future", {"valid_from": (NOW + timedelta(days=2)).isoformat()}),
    ("after the confirmation", {"valid_from": LEARNED.isoformat(),
                                "confirmed_at": SOLD.isoformat()}),
])
def test_a_bad_date_is_refused_and_writes_nothing(client, engine, ids, prop, label, dates):
    before, row = _state(engine), _property(engine, prop)
    key = str(uuid.uuid4())
    r = _reconfirm(client, ids.ACC_AMINA, prop, key, availability="UNAVAILABLE", **dates)
    assert (r.status_code, r.json().get("code")) == (422, "VALIDATION_FAILED"), f"{label}: {r.text}"
    assert "valid_from" in r.text, "the refused field is named"
    assert (_state(engine), _property(engine, prop)) == (before, row)
    assert _reconfirm(client, ids.ACC_AMINA, prop, key,
                      availability="UNAVAILABLE").status_code == 200, "the key stayed free"


def test_the_date_is_part_of_what_the_key_covers(client, engine, ids, prop):
    key = str(uuid.uuid4())
    body = {"availability": "UNAVAILABLE", "valid_from": SOLD.isoformat()}
    first = _reconfirm(client, ids.ACC_AMINA, prop, key, **body)
    assert first.status_code == 200, first.text
    after = _state(engine)
    again = _reconfirm(client, ids.ACC_AMINA, prop, key, **body)
    assert (again.status_code, again.json()) == (200, first.json())
    other = _reconfirm(client, ids.ACC_AMINA, prop, key,
                       **{**body, "valid_from": LEARNED.isoformat()})
    assert (other.status_code, other.json().get("code")) == (409, "IDEMPOTENCY_KEY_CONFLICT")
    assert _state(engine) == after


def test_the_offers_reconfirmation_does_not_take_it(client, ids):
    """Added to one operation only."""
    effective = yaml.safe_load(EFFECTIVE.read_text(encoding="utf-8"))
    path = "/offers/{offer_id}/reconfirm"
    assert _operation(effective, path) == _operation(load_contract(), path)
