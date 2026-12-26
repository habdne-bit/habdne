"""Slice 10 plan: the facts it rests on, measured before any code. Not part of the suite: run as a test file of a throwaway worktree."""
import uuid, pytest
from sqlalchemy import text
from tests.test_slice4_step7 import _all, _exec, _one, _run
from tests.test_slice5_step5 import client, sink, _share, _cmd  # noqa
from tests.test_slice5_step4 import _opportunity

def say(k, v): print(f"MEASURE {k}: {v}")

def _try(engine, sql, **p):
    try:
        with engine.begin() as c:
            return f"accepted, {c.execute(text(sql), p).rowcount} row"
    except Exception as e:
        return "refused: " + str(e.__cause__ or e).splitlines()[0]

@pytest.fixture
def world(client, engine, ids):
    return _opportunity(client, engine, ids)

def test_m1(client, engine, ids, world):
    o = world["opportunity"]
    from turab.app import create_app
    import yaml, pathlib
    c = yaml.safe_load(pathlib.Path("docs/api/openapi_effective_v0.2.3.yaml").read_text())
    want = {v["operationId"] for p in c["paths"].values() for m, v in p.items() if isinstance(v, dict) and "operationId" in v}
    have = {v["operationId"] for p in client.app.openapi()["paths"].values() for v in p.values()}
    say("M1 contract, served, missing", (len(want), len(want & have), sorted(want - have)))
    r = client.post(f"/opportunities/{o}/responses", json={"response": "INTERESTED"},
        headers={"Authorization": f"Bearer {ids.ACC_BRAHIM}", "Idempotency-Key": str(uuid.uuid4())})
    say("M2 POST responses today", (r.status_code, r.json().get("code")))
    say("M3 insert a response by SQL", _try(engine, "INSERT INTO turab.opportunity_responses(opportunity_id,response,reason_code) VALUES (:o,'NOT_SUITABLE','OTHER')", o=o))
    say("M3 rewrite it", _try(engine, "UPDATE turab.opportunity_responses SET response='INTERESTED' WHERE opportunity_id=:o", o=o))
    say("M3 delete it", _try(engine, "DELETE FROM turab.opportunity_responses WHERE opportunity_id=:o", o=o))
    say("M4 SHARED -> ENGAGED by SQL", _try(engine, "UPDATE turab.opportunities SET status='ENGAGED', engaged_at=clock_timestamp() WHERE opportunity_id=:o", o=o))
    say("M4 ENGAGED -> SHARED by SQL", _try(engine, "UPDATE turab.opportunities SET status='SHARED' WHERE opportunity_id=:o", o=o))

def test_m5(client, engine, ids, world):
    o = world["opportunity"]
    q = """SELECT o.validity_status::text AS stored, m.freshness_snapshot->'threshold_days' AS days,
      r.last_confirmed_at < now() - make_interval(days => (m.freshness_snapshot->'threshold_days'->>'request')::int) AS request_stale
      FROM turab.opportunities o JOIN turab.match_candidates m ON m.match_id=o.approved_match_id
      JOIN turab.requests r ON r.request_id=o.request_id WHERE o.opportunity_id=:o"""
    _exec(engine, "UPDATE turab.requests SET last_confirmed_at = now() - interval '40 days' WHERE request_id=(SELECT request_id FROM turab.opportunities WHERE opportunity_id=:o)", o=o)
    say("M5 request 40 days old", _all(engine, q, o=o))
    q5 = client.get("/backoffice/queues/opportunities", headers={"Authorization": f"Bearer {ids.ACC_OPERATOR}"}); say("M5 opportunity queue lists it", (q5.status_code, str(o) in q5.text))

def test_m6(client, engine, ids, world):
    req, prop = _all(engine, "SELECT request_id, property_id FROM turab.opportunities WHERE opportunity_id=:o", o=world["opportunity"])[0].values()
    n = lambda: _one(engine, "SELECT count(*) FROM turab.match_candidates WHERE request_id=:r AND property_id=:p", r=req, p=prop)
    a = n(); _run(client, ids, req, [prop]); b = n()
    _exec(engine, "UPDATE turab.properties SET land_area_m2=401 WHERE property_id=:p", p=prop)
    _run(client, ids, req, [prop]); c = n()
    say("M6 match rows for ONE pair: first run, same inputs again, after a changed area", (a, b, c))

def _h(ids): return {"Authorization": f"Bearer {ids.ACC_OPERATOR}", "Idempotency-Key": str(uuid.uuid4())}

def test_m7(client, engine, ids):
    party = _one(engine, "SELECT party_id FROM turab.user_accounts WHERE account_id=:a", a=ids.ACC_BRAHIM)
    r = client.post("/requests", json={"party_id": str(party), "transaction_intent": "BUY", "intent": "ACTIVE_SEARCH", "management_mode": "ASSISTED", "claim_status": "UNCLAIMED"}, headers=_h(ids))
    say("M7 create", r.status_code); rid = r.json()["request_id"]
    for s in ("CONTACTED", "QUALIFIED", "ACTIVE", "PAUSED"):
        x = client.post(f"/requests/{rid}/state", json={"target_status": s}, headers=_h(ids)); assert x.status_code == 200, x.text
    say("M7 audit rows that show ACTIVE", _all(engine, "SELECT action, old_row->>'status' AS before, new_row->>'status' AS after FROM turab.audit_log WHERE entity_table='requests' AND entity_id=:r AND new_row->>'status' IS DISTINCT FROM old_row->>'status' ORDER BY audit_id", r=rid))
    say("M7 columns of requests holding that time", _all(engine, "SELECT column_name FROM information_schema.columns WHERE table_schema='turab' AND table_name='requests' AND data_type LIKE 'timestamp%' ORDER BY 1"))
    say("M8 its provenance", _all(engine, "SELECT DISTINCT o.payload->>'channel' AS channel, c.source_id FROM turab.claims c JOIN turab.observations o USING (observation_id) WHERE c.request_id=:r", r=rid))
    p = client.post("/properties", json={"property_type": "LAND", "supply_mode": "PUBLIC", "management_mode": "ASSISTED", "claim_status": "UNCLAIMED"}, headers=_h(ids))
    say("M8 property's provenance", _all(engine, "SELECT DISTINCT o.payload->>'channel' AS channel, c.source_id FROM turab.claims c JOIN turab.observations o USING (observation_id) WHERE c.property_id=:p", p=p.json()["property_id"]))
    say("M9 snapshot", _one(engine, "SHOW default_transaction_isolation"))

def test_m10(client, engine, ids, world):
    n = _one(engine, "SELECT count(*) FROM turab.reason_codes WHERE active")
    r = client.get("/reason-codes", headers={"Authorization": f"Bearer {ids.ACC_OPERATOR}"})
    say("M10 active reason codes stored; answered by GET /reason-codes", (n, r.status_code, len(r.json()["items"])))
    m = _one(engine, "SELECT count(*) FROM turab.requests WHERE status='ACTIVE'")
    r = client.get("/backoffice/queues/requests", headers={"Authorization": f"Bearer {ids.ACC_OPERATOR}"})
    say("M10 ACTIVE requests stored; items in GET /backoffice/queues/requests", (m, r.status_code, len(r.json()["items"])))
