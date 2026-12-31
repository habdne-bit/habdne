"""CORRECTION-013 (OQ8-1): what is kept of a post before its author's consent.

Ref: the user's decision of 2026-12-31, OQ8-1 (b);
`docs/contract/CORRECTION-013-lead-capture-fields.md`; Foundation Baseline v1.0
("we neither store nor display personal data without contact and clear consent",
and §22.1: the author's consent before their data is entered).

A captured lead keeps the kind of its source, a web link and the date it was
seen. Every other field the frozen body takes is refused, and the refusal does
not repeat what was sent.
"""
from __future__ import annotations

import copy
import json
import pathlib
import uuid

import pytest
import yaml
from fastapi.testclient import TestClient
from sqlalchemy import text

from turab.auth.contract import CORRECTIONS_PATH, body_violations, load_contract

ROOT = pathlib.Path(__file__).resolve().parents[1]
EFFECTIVE = ROOT / "docs" / "api" / "openapi_effective_v0.2.3.yaml"
#: Synthetic: what a post may hold. Never to be stored, nor answered back.
SECRET = "synthetic-name-0555000013"
URL = "https://example.invalid/post/13"
WHEN = "2026-12-01T10:00:00Z"


@pytest.fixture
def client(app_engine):
    from turab.app import create_app

    with TestClient(create_app(engine=app_engine), raise_server_exceptions=False) as c:
        yield c


def _headers(ids, key=None):
    return {"Authorization": f"Bearer {ids.ACC_OPERATOR}",
            "Idempotency-Key": key or f"c13-{uuid.uuid4()}"}


def _body(**source):
    return {"lead_kind": "REQUEST",
            "source": {"kind": "FACEBOOK_POST", "external_url": URL, "captured_at": WHEN,
                       **source}}


def _rows(engine, sql, **params):
    with engine.connect() as c:
        return c.execute(text(sql), params).mappings().all()


def _counts(engine):
    return dict(_rows(engine, """SELECT (SELECT count(*) FROM turab.sources) AS sources,
        (SELECT count(*) FROM turab.external_leads) AS leads,
        (SELECT count(*) FROM turab.audit_log) AS audit""")[0])


def _entry():
    doc = yaml.safe_load(CORRECTIONS_PATH.read_text(encoding="utf-8"))
    found = [e for e in doc["request_body_narrowings"] if e["id"] == "CORRECTION-013"]
    assert found, "CORRECTION-013 is not in the corrections file"
    return found[0]


def _effective_schema():
    doc = yaml.safe_load(EFFECTIVE.read_text(encoding="utf-8"))
    return doc["paths"]["/external-leads"]["post"]["requestBody"]["content"][
        "application/json"]["schema"]


def _judge(body):
    """The effective contract's verdict, on its added branch alone: the frozen
    part holds formats that judge does not read."""
    _entry()
    [branch] = _effective_schema()["allOf"]
    return body_violations(branch, body, load_contract())


# --- the contract ----------------------------------------------------------------------------

def test_the_effective_body_is_the_frozen_one_closed_on_the_three_fields():
    """The expectation is written here, independently of the generator."""
    entry = _entry()
    assert entry["operation_id"] == "postExternalLeads"
    assert (ROOT / entry["reference"]).is_file()
    expected = copy.deepcopy(load_contract()["components"]["schemas"]["ExternalLeadCreate"])
    allowed = [{
        "additionalProperties": False,
        "properties": {
            "lead_kind": {"type": "string"},
            "source": {"type": "object", "additionalProperties": False, "properties": {
                "kind": {"type": "string"}, "external_url": {"type": "string"},
                "captured_at": {"type": "string"}}}}}]
    assert entry["add_all_of"] == allowed
    expected["allOf"] = allowed
    assert _effective_schema() == expected


def test_the_frozen_package_still_declares_the_refused_fields():
    frozen = load_contract()["components"]["schemas"]["ExternalLeadCreate"]["properties"]
    assert "raw_payload" in frozen
    assert {"external_ref", "title", "raw_text", "metadata"} <= set(
        frozen["source"]["properties"])


def test_the_body_model_takes_the_fields_the_effective_contract_admits():
    from turab.api.routes.external_leads import ExternalLeadCreate, SourceInput

    [branch] = _effective_schema()["allOf"]
    assert set(ExternalLeadCreate.model_fields) == set(branch["properties"])
    assert set(SourceInput.model_fields) == set(branch["properties"]["source"]["properties"])


# --- the refusals ----------------------------------------------------------------------------

REFUSED = [
    ("raw_text", _body(raw_text=SECRET)),
    ("title", _body(title=SECRET)),
    ("external_ref", _body(external_ref=SECRET)),
    ("metadata", _body(metadata={"author": SECRET})),
    ("raw_payload", {**_body(), "raw_payload": {"phone": SECRET}}),
    ("an empty text", _body(raw_text="")),
    ("empty metadata", _body(metadata={})),
    ("an empty payload", {**_body(), "raw_payload": {}}),
]


@pytest.mark.parametrize("label, body", REFUSED, ids=[r[0] for r in REFUSED])
def test_a_field_that_can_hold_the_post_is_refused(client, engine, ids, label, body):
    """422; nothing written, the audit log included; the key free; the text in
    neither the answer nor, by that, any log of it."""
    before, headers = _counts(engine), _headers(ids)
    r = client.post("/external-leads", headers=headers, json=body)
    assert (r.status_code, r.json()["code"]) == (422, "VALIDATION_FAILED"), r.text
    assert SECRET not in r.text
    assert _counts(engine) == before
    assert _judge(body), "the effective contract admits what the route refuses"
    assert client.post("/external-leads", headers=headers, json=_body()).status_code == 201


@pytest.mark.parametrize("url", [
    f"tel:+213{SECRET}", f"mailto:{SECRET}@example.invalid", f"data:text/plain,{SECRET}",
    f"sms:{SECRET}", f"whatsapp:{SECRET}", f"example.invalid/{SECRET}", "https://",
    f"{URL}\n", f"{URL} {SECRET}", ""])
def test_only_a_web_link_is_a_link(client, engine, ids, url):
    """A scheme such as `tel:` or `data:` would carry a number or a text."""
    before = _counts(engine)
    r = client.post("/external-leads", headers=_headers(ids), json=_body(external_url=url))
    assert (r.status_code, r.json()["code"]) == (422, "VALIDATION_FAILED"), r.text
    assert SECRET not in r.text
    assert _counts(engine) == before


# --- what is kept ----------------------------------------------------------------------------

@pytest.mark.parametrize("url", [URL, "http://example.invalid/1", "HTTPS://Example.invalid"])
def test_a_lead_keeps_the_kind_the_link_and_the_date_alone(client, engine, ids, url):
    """In the two rows, and in the two audit rows that copy them."""
    body = _body(external_url=url)
    assert _judge(body) == []
    lead = client.post("/external-leads", headers=_headers(ids), json=body)
    assert lead.status_code == 201, lead.text
    source_id, lead_id = lead.json()["source_id"], lead.json()["external_lead_id"]
    [source] = _rows(engine, "SELECT to_jsonb(s) AS row FROM turab.sources s "
                             "WHERE source_id = :i", i=source_id)
    [stored] = _rows(engine, "SELECT to_jsonb(l) AS row FROM turab.external_leads l "
                             "WHERE external_lead_id = :i", i=lead_id)
    kept = {k: v for k, v in source["row"].items() if v not in (None, {})}
    assert (kept.pop("kind"), kept.pop("external_url")) == ("FACEBOOK_POST", url)
    assert kept.pop("captured_at").startswith("2026-12-01T10:00:00")
    assert set(kept) == {"source_id", "created_by_account_id", "created_at"}
    assert stored["row"]["raw_payload"] == {}
    audited = _rows(engine, "SELECT entity_table, new_row FROM turab.audit_log "
                            "WHERE entity_id IN (:s, :l)", s=source_id, l=lead_id)
    assert {a["entity_table"]: a["new_row"] for a in audited} == {
        "sources": source["row"], "external_leads": stored["row"]}


def test_a_lead_with_no_link_is_still_captured(client, ids):
    body = {"lead_kind": "PROPERTY", "source": {"kind": "PHONE_CALL"}}
    assert _judge(body) == []
    assert client.post("/external-leads", headers=_headers(ids), json=body).status_code == 201


def test_the_service_writes_none_of_the_refused_fields(session, ids):
    """The second lock: a caller that is not the route."""
    from turab.services import external_leads

    row = external_leads.capture(
        session, lead_kind="REQUEST", created_by_account_id=ids.ACC_OPERATOR,
        source={"kind": "OTHER", "raw_text": SECRET, "title": SECRET, "external_ref": SECRET,
                "metadata": {"x": SECRET}})
    dump = session.execute(text(
        "SELECT to_jsonb(s)::text || to_jsonb(l)::text || (SELECT string_agg(a::text, '') "
        "FROM turab.audit_log a WHERE a.entity_id IN (s.source_id, l.external_lead_id)) "
        "FROM turab.external_leads l JOIN turab.sources s USING (source_id) "
        "WHERE l.external_lead_id = :l"), {"l": row["external_lead_id"]}).scalar_one()
    assert json.dumps(str(row["external_lead_id"])) in dump and SECRET not in dump
