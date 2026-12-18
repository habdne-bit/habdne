"""M17 (Q-C3): today's parsing on the other JsonInteger routes, as stored.

    .venv/bin/python docs/gate/evidence/SLICE8-JSONINTEGER-ROUTES-MEASUREMENTS.py

M16.3 measured POST /requests. Q-C3 said the same parsing serves PATCH
/requests and the offers' prices, "read from the code, not measured". This
measures them: each budget or price literal is sent, raw, to the production
route, and the value its bigint column holds is read back.

Routes: POST /properties/{id}/offers (asking_price_dzd), PATCH /offers/{id}
(asking_price_dzd), PATCH /requests/{id} (budget_max_dzd). Against the suite's
test database (turab_authz_test, as the last suite run left it); it creates a
property, offers and requests there. Changes no code.
"""
import sys
import uuid

sys.path.insert(0, "src")
import warnings  # noqa: E402
warnings.filterwarnings("ignore")
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402
from turab.app import create_app  # noqa: E402
from turab.db.session import create_app_engine  # noqa: E402

OPERATOR = "f3000000-0000-4000-8000-000000000002"
AMINA = "f1000000-0000-4000-8000-000000000001"
BRAHIM = "f1000000-0000-4000-8000-000000000002"
LITERALS = ("1e-400", "9007199254740993.0", "9223372036854775807.0", "9007199254740993", "1.0")


def headers(**extra):
    return {"Authorization": f"Bearer {OPERATOR}", "Content-Type": "application/json", **extra}


def held(engine, table, column, key, value):
    with engine.connect() as c:
        return c.execute(text(f"SELECT {column} FROM turab.{table} WHERE {key} = :v"),
                         {"v": value}).scalar_one()


engine = create_app_engine("postgresql+psycopg://turab:turab@127.0.0.1/turab_authz_test")
with TestClient(create_app(engine=engine), raise_server_exceptions=False) as client:
    pid = client.post("/properties", headers=headers(**{"Idempotency-Key": str(uuid.uuid4())}),
                      json={"property_type": "APARTMENT", "supply_mode": "PUBLIC",
                            "management_mode": "ASSISTED", "claim_status": "UNCLAIMED"}).json()["property_id"]

    print("M17.1 POST /properties/{id}/offers, asking_price_dzd: the answer and the value held")
    for literal in LITERALS:
        raw = ('{"party_id": "%s", "transaction_type": "SALE", "asking_price_dzd": %s}'
               % (BRAHIM, literal)).encode()
        r = client.post(f"/properties/{pid}/offers", content=raw,
                        headers=headers(**{"Idempotency-Key": str(uuid.uuid4())}))
        value = (held(engine, "property_offers", "asking_price_dzd", "offer_id", r.json()["offer_id"])
                 if r.status_code == 201 else None)
        print(f"  {literal:24} {r.status_code} {r.json().get('code', '')!s:18} held={value}")

    offer = client.post(f"/properties/{pid}/offers",
                        headers=headers(**{"Idempotency-Key": str(uuid.uuid4())}),
                        json={"party_id": BRAHIM, "transaction_type": "SALE"}).json()
    print()
    print("M17.2 PATCH /offers/{id}, asking_price_dzd: the answer and the value held")
    for literal in LITERALS:
        version = held(engine, "property_offers", "version", "offer_id", offer["offer_id"])
        r = client.patch(f"/offers/{offer['offer_id']}",
                         content=('{"asking_price_dzd": %s}' % literal).encode(),
                         headers=headers(**{"If-Match-Version": str(version)}))
        value = (held(engine, "property_offers", "asking_price_dzd", "offer_id", offer["offer_id"])
                 if r.status_code == 200 else None)
        print(f"  {literal:24} {r.status_code} {r.json().get('code', '')!s:18} held={value}")

    request_id = client.post("/requests", headers=headers(**{"Idempotency-Key": str(uuid.uuid4())}),
                             json={"party_id": AMINA, "transaction_intent": "BUY",
                                   "intent": "EXPLORING", "management_mode": "ASSISTED",
                                   "claim_status": "UNCLAIMED"}).json()["request_id"]
    print()
    print("M17.3 PATCH /requests/{id}, budget_max_dzd: the answer and the value held")
    for literal in LITERALS:
        version = held(engine, "requests", "version", "request_id", request_id)
        r = client.patch(f"/requests/{request_id}",
                         content=('{"budget_max_dzd": %s}' % literal).encode(),
                         headers=headers(**{"If-Match-Version": str(version)}))
        value = (held(engine, "requests", "budget_max_dzd", "request_id", request_id)
                 if r.status_code == 200 else None)
        print(f"  {literal:24} {r.status_code} {r.json().get('code', '')!s:18} held={value}")
engine.dispose()
