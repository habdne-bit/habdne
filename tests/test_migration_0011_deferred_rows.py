"""Migration 0011: the options of CONSTRUCTION_STATE, and the images of a property.

Ref: `docs/gate/SLICE_9_PLAN.md` §11.3; Developer Reference Spec v0.1 §8.2, §9.2.
The database is the second layer: these tests write by SQL, past the service
(`tests/test_slice9_step5.py` is the first). A scratch database,
`turab_migration_0011_test`, carries the downgrade.

Not K06 (EN-02): the application role is a superuser that owns every table.
"""
from __future__ import annotations

import os
import pathlib
import subprocess

import pytest
from sqlalchemy import create_engine, text
from sqlalchemy.exc import DBAPIError

ROOT = pathlib.Path(__file__).resolve().parents[1]
REVISION, PREVIOUS = "0011_deferred_rows", "0010_ai_proposals"
#: The user's decision of 2026-12-26 (Q9-2), in its order.
OPTIONS = [
    ("FINISHED", "مكتمل", "Fini"),
    ("SEMI_FINISHED", "نصف مكتمل", "Semi-fini"),
    ("SHELL", "كركاسة / هيكل خرساني", "Carcasse / Gros œuvre"),
    ("UNDER_CONSTRUCTION", "قيد الإنجاز", "En cours de construction")]
HASH = "ab" * 32


def _needs_0011(session):
    present = session.execute(text("SELECT to_regclass('turab.property_images')")).scalar_one()
    assert present is not None, "0011 is not applied: turab.property_images does not exist"


def _world(c, account):
    return {
        "a": account, "h": HASH,
        "e": c.execute(text("INSERT INTO turab.evidence_artifacts (kind, content_hash) "
                            "VALUES ('IMAGE_FILE', :h) RETURNING evidence_id"),
                       {"h": HASH}).scalar_one(),
        "p": c.execute(text(
            "INSERT INTO turab.properties (property_type, management_mode, claim_status) "
            "VALUES ('APARTMENT', 'ASSISTED', 'UNCLAIMED') RETURNING property_id")).scalar_one()}


@pytest.fixture
def world(session, ids):
    return _world(session, ids.ACC_OPERATOR)


def _image_sql(**over):
    values = {"property_id": ":p", "evidence_id": ":e", "content_hash": ":h",
              "media_type": "'image/png'", "byte_size": "10", "created_by_account_id": ":a", **over}
    return (f"INSERT INTO turab.property_images ({', '.join(values)}) "
            f"VALUES ({', '.join(values.values())}) RETURNING property_image_id")


def _refused(session, sql, params, match):
    nested = session.begin_nested()
    with pytest.raises(DBAPIError, match=match):
        session.execute(text(sql), params)
    nested.rollback()


def test_construction_state_has_the_four_options_the_user_chose(session):
    found = session.execute(text("""
        SELECT o.option_code, o.label_ar, o.label_fr
          FROM turab.attribute_options o JOIN turab.attribute_definitions d USING (attribute_definition_id)
         WHERE d.code = 'CONSTRUCTION_STATE' AND o.active ORDER BY o.sort_order""")).all()
    assert [tuple(r) for r in found] == OPTIONS


def test_no_request_can_ask_for_the_state(session):
    """So the downgrade need not look at the requests' criteria."""
    assert session.execute(text("SELECT count(*) FROM turab.criterion_definitions "
                                "WHERE code = 'CONSTRUCTION_STATE'")).scalar_one() == 0


def test_no_option_is_a_property_type(session):
    """§9.2: the state is apart from the type."""
    types = set(session.execute(text(
        "SELECT unnest(enum_range(NULL::turab.property_type))::text")).scalars())
    assert types.isdisjoint(code for code, *_ in OPTIONS)


@pytest.mark.parametrize("over, match", [
    ({"content_hash": "'abc'"}, "ck_property_image_hash"),
    ({"content_hash": "upper(:h)"}, "ck_property_image_hash"),
    ({"media_type": "'image/gif'"}, "ck_property_image_type"),
    ({"byte_size": "0"}, "ck_property_image_size"),
    ({"property_id": "NULL"}, "not-null"), ({"evidence_id": "NULL"}, "not-null"),
    ({"content_hash": "NULL"}, "not-null"), ({"media_type": "NULL"}, "not-null"),
    ({"byte_size": "NULL"}, "not-null"), ({"created_by_account_id": "NULL"}, "not-null"),
])
def test_an_image_out_of_shape_is_refused(session, world, over, match):
    _needs_0011(session)
    _refused(session, _image_sql(**over), world, match)


def test_one_row_for_a_property_and_a_digest(session, world):
    _needs_0011(session)
    session.execute(text(_image_sql()), world)
    _refused(session, _image_sql(), world, "ux_property_image")
    session.execute(text(_image_sql(content_hash=f"'{'cd' * 32}'")), world)


def test_two_properties_may_be_seen_with_the_same_image(session, ids, world):
    """That is the signal (§8.2), so the database must hold it."""
    other = _world(session, ids.ACC_OPERATOR)
    for params in (world, other):
        session.execute(text(_image_sql()), params)
    assert session.execute(text("SELECT count(*) FROM turab.property_images WHERE "
                                "property_id IN (:a, :b)"),
                           {"a": world["p"], "b": other["p"]}).scalar_one() == 2


def test_an_image_is_never_changed_or_deleted(session, world):
    _needs_0011(session)
    i = {"i": session.execute(text(_image_sql()), world).scalar_one()}
    _refused(session, "UPDATE turab.property_images SET byte_size = 11 "
                      "WHERE property_image_id = :i", i, "property_images is append-only")
    _refused(session, "DELETE FROM turab.property_images WHERE property_image_id = :i", i,
             "property_images is append-only")


@pytest.mark.parametrize("table", ["properties", "evidence_artifacts"])
def test_the_property_and_the_evidence_of_an_image_are_kept(session, table):
    _needs_0011(session)
    rule = session.execute(text(
        "SELECT confdeltype::text FROM pg_constraint "
        "WHERE conrelid = 'turab.property_images'::regclass "
        "AND confrelid = CAST(:t AS regclass)"), {"t": f"turab.{table}"}).scalar_one()
    assert rule == "r", "ON DELETE RESTRICT"


def test_an_image_is_audited_on_insert(session, world):
    _needs_0011(session)
    i = session.execute(text(_image_sql()), world).scalar_one()
    assert [tuple(r) for r in session.execute(text(
        "SELECT entity_table, action, new_row->>'content_hash' FROM turab.audit_log "
        "WHERE entity_id = :i"), {"i": i})] == [("property_images", "INSERT", HASH)]


def test_the_table_has_no_room_for_the_image(session):
    """The bytes are not stored (plan §11.3)."""
    _needs_0011(session)
    assert {tuple(r) for r in session.execute(text(
        "SELECT column_name, data_type FROM information_schema.columns "
        "WHERE table_schema = 'turab' AND table_name = 'property_images'"))} == {
        ("property_image_id", "uuid"), ("property_id", "uuid"), ("evidence_id", "uuid"),
        ("content_hash", "text"), ("media_type", "text"), ("byte_size", "integer"),
        ("created_by_account_id", "uuid"), ("created_at", "timestamp with time zone")}


# ======================================================================================
# The migration run
# ======================================================================================

PGHOST = os.environ.get("PGHOST", "127.0.0.1")
PGUSER = os.environ.get("PGUSER", "turab")
PGPASSWORD = os.environ.get("PGPASSWORD", "turab")
SCRATCH = os.environ.get("TURAB_MIGRATION_0011_DB", "turab_migration_0011_test")
SCRATCH_URL = f"postgresql+psycopg://{PGUSER}:{PGPASSWORD}@{PGHOST}/{SCRATCH}"


def _alembic(*args):
    exe = ROOT / ".venv" / "bin" / "alembic"
    return subprocess.run([str(exe) if exe.exists() else "alembic", *args], cwd=ROOT,
                          capture_output=True, text=True,
                          env={**os.environ, "PGHOST": PGHOST, "PGUSER": PGUSER,
                               "PGPASSWORD": PGPASSWORD, "TURAB_DATABASE_URL": SCRATCH_URL})


@pytest.fixture(scope="module")
def scratch():
    """Built as `db/dev/reset_db.sh` builds one, stopped at this revision
    (0012 on is not what these tests measure), dropped afterwards."""
    env = {**os.environ, "TURAB_RESET_REVISION": REVISION, "PGDATABASE": SCRATCH,
           "PGHOST": PGHOST, "PGUSER": PGUSER, "PGPASSWORD": PGPASSWORD, "PATH": f"{ROOT / '.venv' / 'bin'}:{os.environ['PATH']}"}
    built = subprocess.run([str(ROOT / "db" / "dev" / "reset_db.sh")], env=env,
                           capture_output=True, text=True)
    assert built.returncode == 0, built.stdout + built.stderr
    eng = create_engine(SCRATCH_URL, future=True)
    yield eng
    eng.dispose()
    subprocess.run(["dropdb", "-h", PGHOST, "-U", PGUSER, "--if-exists", SCRATCH],
                   env={**os.environ, "PGPASSWORD": PGPASSWORD}, check=False)


def _version(eng):
    with eng.connect() as c:
        return c.execute(text("SELECT version_num FROM public.alembic_version")).scalar_one()


#: Each table that can hold a value of the attribute, and one row that does.
HOLDERS = {
    "claims": "INSERT INTO turab.claims (property_id, attribute_code, claimed_value) "
              "VALUES (:p, 'CONSTRUCTION_STATE', '\"SHELL\"')",
    "resolved_values": "INSERT INTO turab.resolved_values (property_id, attribute_code, "
                       "resolved_value) VALUES (:p, 'CONSTRUCTION_STATE', '\"SHELL\"')",
    "property_attributes": "INSERT INTO turab.property_attributes (property_id, "
                           "attribute_definition_id, value) SELECT :p, attribute_definition_id, "
                           "'\"SHELL\"' FROM turab.attribute_definitions "
                           "WHERE code = 'CONSTRUCTION_STATE'",
    "ai_proposals": "INSERT INTO turab.ai_proposals (observation_id, property_id, kind, "
                    "attribute_code, value, span_start, span_end, provider, model, model_version, "
                    "parser_version, extraction_confidence, created_by_account_id) VALUES (:o, :p, "
                    "'ATTRIBUTE', 'CONSTRUCTION_STATE', '\"SHELL\"', 0, 1, 'x', 'x', '1', 'p', "
                    "0.9, :a)",
}


def test_the_downgrade_is_refused_while_a_row_would_be_orphaned_and_runs_without(scratch):
    assert _version(scratch) == REVISION
    with scratch.begin() as c:
        account = c.execute(text("INSERT INTO turab.user_accounts DEFAULT VALUES "
                                 "RETURNING account_id")).scalar_one()
        world = _world(c, account)
        world["o"] = c.execute(text("INSERT INTO turab.observations (kind) VALUES ('TEXT') "
                                    "RETURNING observation_id")).scalar_one()

    def refused_for(message):
        done = _alembic("downgrade", PREVIOUS)
        assert done.returncode != 0 and message in done.stdout + done.stderr, (
            message, (done.stdout + done.stderr)[-600:])
        assert _version(scratch) == REVISION

    def emptied(c, table):
        # Append-only tables, by triggers; the test removes its own row with
        # them set aside, as the superuser it runs as (EN-02).
        c.execute(text(f"ALTER TABLE turab.{table} DISABLE TRIGGER USER"))
        c.execute(text(f"DELETE FROM turab.{table}"))
        c.execute(text(f"ALTER TABLE turab.{table} ENABLE TRIGGER USER"))

    for table, sql in HOLDERS.items():
        with scratch.begin() as c:
            c.execute(text(sql), world)
        refused_for(f"0011 downgrade refused: {table} holds a CONSTRUCTION_STATE")
        with scratch.begin() as c:
            emptied(c, table)
    with scratch.begin() as c:
        c.execute(text(_image_sql()), world)
    refused_for("0011 downgrade refused: 1 image(s)")
    with scratch.begin() as c:
        emptied(c, "property_images")

    down = _alembic("downgrade", PREVIOUS)
    assert down.returncode == 0, (down.stdout + down.stderr)[-800:]
    with scratch.connect() as c:
        assert c.execute(text("SELECT to_regclass('turab.property_images')")).scalar() is None
        assert c.execute(text(
            "SELECT count(*) FROM turab.attribute_options JOIN turab.attribute_definitions d "
            "USING (attribute_definition_id) WHERE d.code = 'CONSTRUCTION_STATE'")).scalar_one() == 0
        assert c.execute(text("SELECT count(*) FROM pg_proc WHERE proname LIKE "
                              "'%property_image%'")).scalar_one() == 0
    up = _alembic("upgrade", REVISION)
    assert up.returncode == 0, (up.stdout + up.stderr)[-800:]
    assert _version(scratch) == REVISION
