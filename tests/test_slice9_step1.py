"""Slice 9, step 1: the extractor, and the proposal and decision service.

Ref: `docs/gate/SLICE_9_PLAN.md` §5.1, §5.2, §7; Developer Reference Spec
v0.1 §9 (locations), §9.3 (documents and rights), §9.4 (prices), §17.1 to
§17.3; invariant 9 of §23. Every text below is synthetic, written by us.

`X` and `P` reach the modules under test where they are used, so that this
file is collected on a tree without them (the before record).
"""
from __future__ import annotations

import importlib
import threading
import time
import uuid
from decimal import Decimal

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from test_slice2_concurrency import wait_for_blocked_backend


class _Module:
    def __init__(self, name):
        self._name = name

    def __getattr__(self, attribute):
        if attribute.startswith("_") or "pytest" in attribute:
            raise AttributeError(attribute)  # pytest's own probing at collection
        try:
            module = importlib.import_module(self._name)
        except ModuleNotFoundError:
            pytest.fail(f"{self._name} does not exist")
        return getattr(module, attribute)


X = _Module("turab.assistance.extract")
P = _Module("turab.services.ai_proposals")

#: (id, parent, code, names) — the seeded list's own shape, ids made readable.
W, C, KSOUR, NEW_TIL, KSAR_TIL, MERAGUEN, SEBAA, AIRPORT = (
    "w-adrar", "c-adrar", "ksour", "new-til", "ksar-til", "meraguen", "sebaa", "airport")


def _locations():
    L = X.LocationName
    return [
        L(W, None, "ولاية أدرار"), L(W, None, "Wilaya d'Adrar"),
        L(C, W, "أدرار"), L(C, W, "Adrar"),
        L(SEBAA, W, "السبع"), L(SEBAA, W, "Sebaa"),
        L(KSOUR, C, "قصور أدرار"), L(KSOUR, C, "Ksour d'Adrar"),
        L(NEW_TIL, C, "المدينة الجديدة تيليلان"), L(NEW_TIL, C, "Nouvelle ville Tililane"),
        L(NEW_TIL, C, "تيليلان الجديدة"),
        L(AIRPORT, C, "طريق المطار"),
        L(KSAR_TIL, KSOUR, "قصر تيليلان"), L(KSAR_TIL, KSOUR, "Ksar Tililane"),
        L(MERAGUEN, KSOUR, "قصر مراقن"), L(MERAGUEN, KSOUR, "مراقن"),
    ]


def _found(text_, locations=()):
    """{field: proposal}; a field is the kind, or the attribute's code."""
    out = {}
    for p in X.extract(text_, locations):
        field = p.attribute_code or p.kind
        assert field not in out, f"two proposals for {field}"
        out[field] = p
    return out


# ======================================================================================
# Prices (§9.4)
# ======================================================================================

@pytest.mark.parametrize("words, dinars", [
    ("السعر 3 مليار سنتيم", 30_000_000),
    ("السعر ٣ مليار سنتيم", 30_000_000),
    ("بـ 300 مليون سنتيم", 3_000_000),
    ("3 مليار و 200 مليون سنتيم", 32_000_000),
    ("3 ملاير و200 مليون سنتيم", 32_000_000),
    ("مليار ونصف سنتيم", 15_000_000),
    ("مليارين سنتيم", 20_000_000),
    ("2.5 مليار سنتيم", 25_000_000),
    ("prix 3 milliards de centimes", 30_000_000),
    ("1,5 milliard de centimes", 15_000_000),
    ("350 millions centimes", 3_500_000),
    ("prix: 12 000 000 DA", 12_000_000),
    ("12.000.000 DZD", 12_000_000),
    ("8500000 دج", 8_500_000),
    ("800 ألف دينار", 800_000),
    ("12 مليون دينار جزائري", 12_000_000),
    ("3000000 سنتيم", 30_000),
    ("1.200.000.000 cts", 12_000_000),
    ("خمسة ملايين سنتيم", 50_000), ("السعر ثلاث ملاير سنتيم", 30_000_000),
    ("السعر مليار سنتيم", 10_000_000), ("الثمن: مليار ونصف سنتيم", 15_000_000),
    ("السعر 12 مليون دج (1 مليار و 200 مليون سنتيم)", 12_000_000),
    ("مليار و 200 مليون سنتيم", 12_000_000),
    ("200 م2 25000000 دج", 25_000_000),
    ("الهاتف 0661 23 45 67 السعر 9000000 دج", 9_000_000),
])
def test_price_with_its_unit_is_read_in_dinars(words, dinars):
    p = _found(words)["PRICE"]
    assert (p.value, p.candidates) == ({"amount_dzd": dinars}, [])
    assert p.confidence == Decimal("0.9")


@pytest.mark.parametrize("words, centimes, dinars", [
    ("السعر 3 مليار", 30_000_000, 3_000_000_000),
    ("300 مليون للتفاوض", 3_000_000, 300_000_000),
    ("prix 2 milliards", 20_000_000, 2_000_000_000),
    ("مليار و 200 مليون", 12_000_000, 1_200_000_000),
])
def test_price_without_its_unit_is_ambiguous(words, centimes, dinars):
    """§9.4: a person confirms the value when it is ambiguous."""
    p = _found(words)["PRICE"]
    assert p.value is None and p.confidence == Decimal("0.3")
    assert p.candidates == [{"amount_dzd": centimes}, {"amount_dzd": dinars}]


def test_price_an_explicit_mention_settles_a_unitless_one():
    p = _found("السعر 3 مليار، يعني 3 مليار سنتيم")["PRICE"]
    assert p.value == {"amount_dzd": 30_000_000}


def test_price_two_different_prices_are_one_ambiguous_proposal():
    p = _found("كان 4 مليار سنتيم والآن 3 مليار سنتيم")["PRICE"]
    assert p.value is None
    assert p.candidates == [{"amount_dzd": 40_000_000}, {"amount_dzd": 30_000_000}]


def test_price_digits_that_may_belong_to_the_words_before_are_ambiguous():
    p = _found("غرف 4 200 مليون سنتيم")["PRICE"]
    assert p.value is None
    assert p.candidates == [{"amount_dzd": 42_000_000}, {"amount_dzd": 2_000_000}]


@pytest.mark.parametrize("words, readings", [
    ("2 مليار و500 سنتيم", [25_000_000, 20_000_000]),
    ("2 مليار و 500 سنتيم", [25_000_000, 20_000_000]),
    ("1.200 مليون سنتيم", [12_000_000, 12_000]),
])
def test_price_a_number_that_reads_two_ways_is_ambiguous(words, readings):
    """«2 مليار و500»: five hundred of what is not said."""
    p = _found(words)["PRICE"]
    assert (p.value, p.candidates) == (None, [{"amount_dzd": r} for r in readings])


PHONES = ["0661234567", "0661 23 45 67", "0661.23.45.67", "06-61-23-45-67", "+213661234567",
          "00213 661 23 45 67", "+213 (0)661 23 45 67", "049 96 12 34", "049961234", "٠٦٦١٢٣٤٥٦٧"]


@pytest.mark.parametrize("phone", PHONES)
@pytest.mark.parametrize("after", [" دج", " DA", " سنتيم", " مليون سنتيم", " م2", " غرف", " هكتار",
                                   " طوابق", ""])
def test_a_phone_number_is_never_a_value_whatever_follows_it(phone, after):
    assert _found(phone + after) == {}


@pytest.mark.parametrize("words", [
    "سعر المتر 25000 دج", "المتر المربع ب 25000 دج", "prix du m2: 25 000 DA",
    "ثمن المتر: 5 مليون سنتيم", "0500 DA",
    # A number in words the rules do not know is not "one".
    "خمسين مليون سنتيم", "trois milliards de centimes", "السعر الأخير عشرين مليون سنتيم",
    "مئة و خمسة ملايين سنتيم", "3 ونصف مليار سنتيم", "ملايين سنتيم", "الهاتف 0661 23 45 67", "0661234567", "tel 0550.12.34.56",
    "البيت رقم 12", "سنة 2015",
    "للكراء 3 مليون سنتيم", "à louer 40 000 DA", "شقة للإيجار 4 مليون سنتيم",
    "25000 DA/m2", "5 مليون سنتيم للمتر", "30 000 DA le m²",
    "0.00001 مليون سنتيم", "السعر على حسب الطلب", "9" * 30 + " DA",
])
def test_price_nothing_is_proposed(words):
    """A phone number, a rent (SALE only), a price per metre, an amount that
    is no whole number of dinars or that no column holds."""
    assert "PRICE" not in _found(words)


# ======================================================================================
# Areas
# ======================================================================================

@pytest.mark.parametrize("words, kind, area", [
    ("المساحة 200 متر مربع", "AREA", "200"),
    ("200 م2", "AREA", "200"), ("200 م²", "AREA", "200"), ("200m²", "AREA", "200"),
    ("surface 120,5 m2", "AREA", "120.5"),
    ("قطعة أرض 300 م2", "LAND_AREA", "300"),
    ("terrain de 300 m²", "LAND_AREA", "300"),
    ("2 هكتار", "LAND_AREA", "20000"), ("1,5 ha", "LAND_AREA", "15000"),
    ("المساحة المبنية 150 م2", "BUILT_AREA", "150"),
    ("150 m² bâtis", "BUILT_AREA", "150"),
    ("200م مربع", "AREA", "200"), ("200 م مربع", "AREA", "200"),
    ("300m2 terrain", "LAND_AREA", "300"), ("300 m² de terrain", "LAND_AREA", "300"),
    ("1.200 م2", "AREA", "1200"), ("1,200 m²", "AREA", "1200"),
])
def test_area_is_read_with_its_unit_and_its_basis(words, kind, area):
    found = _found(words)
    assert [k for k in found if k.endswith("AREA")] == [kind]
    assert found[kind].value == {"area_m2": Decimal(area)}


@pytest.mark.parametrize("words", ["أرض 300 م2، المساحة المبنية 150 م2",
                                   "المساحة المبنية 150 م2، أرض 300 م2"])
def test_area_land_and_built_are_two_fields_not_a_contradiction(words):
    found = _found(words)
    assert found["LAND_AREA"].value == {"area_m2": Decimal(300)}
    assert found["BUILT_AREA"].value == {"area_m2": Decimal(150)}


@pytest.mark.parametrize("words", ["على بعد 200 متر من الطريق", "200", "0 م2",
                                   "99999999999 م2", "999999999 هكتار", "الهاتف 0661234567"])
def test_area_nothing_is_proposed(words):
    assert not [k for k in _found(words) if k.endswith("AREA")]


def test_area_digits_that_may_belong_to_the_words_before_are_ambiguous():
    p = _found("غرف 4 200 م2")["AREA"]
    assert (p.value, p.candidates) == (None, [{"area_m2": Decimal(4200)}, {"area_m2": Decimal(200)}])


def test_area_a_bare_metre_after_the_word_area_is_the_weaker_form():
    p = _found("المساحة 200 متر")["AREA"]
    assert (p.value, p.confidence) == ({"area_m2": Decimal(200)}, Decimal("0.6"))


# ======================================================================================
# Attributes, documents, rights (§9.2, §9.3)
# ======================================================================================

@pytest.mark.parametrize("words, code, value", [
    ("شقة F4 للبيع", "ROOMS", 4), ("appartement F3", "ROOMS", 3), ("T2", "ROOMS", 2),
    ("4 pièces", "ROOMS", 4), ("فيها 5 غرف", "ROOMS", 5), ("ثلاث غرف", "ROOMS", 3),
    ("3 غرف نوم", "BEDROOMS", 3), ("غرفتين نوم", "BEDROOMS", 2), ("3 chambres", "BEDROOMS", 3),
    ("دار R+2", "FLOORS", 3), ("3 طوابق", "FLOORS", 3), ("طابقين", "FLOORS", 2),
    ("الطابق الثالث", "FLOOR_NUMBER", 3), ("الطابق 4", "FLOOR_NUMBER", 4),
    ("au 2ème étage", "FLOOR_NUMBER", 2), ("1er étage", "FLOOR_NUMBER", 1),
    ("الطابق الأرضي", "FLOOR_NUMBER", 0), ("rez-de-chaussée", "FLOOR_NUMBER", 0),
    ("دفتر عقاري", "DOCUMENT_TYPE", "LAND_BOOK"),
    ("بالدفتر العقاري", "DOCUMENT_TYPE", "LAND_BOOK"),
    ("livret foncier", "DOCUMENT_TYPE", "LAND_BOOK"),
    ("عقد ملكية مشهر", "DOCUMENT_TYPE", "PUBLISHED_TITLE_DEED"),
    ("acte publié", "DOCUMENT_TYPE", "PUBLISHED_TITLE_DEED"),
    ("عقد إداري", "DOCUMENT_TYPE", "ADMINISTRATIVE_DEED"),
    ("شهادة حيازة", "DOCUMENT_TYPE", "POSSESSION_CERTIFICATE"),
    ("عقد امتياز فلاحي", "DOCUMENT_TYPE", "AGRICULTURAL_CONCESSION_DEED"),
    ("دار بوثائق", "DOCUMENT_TYPE", "UNSPECIFIED_DOCUMENT"),
    ("avec papiers", "DOCUMENT_TYPE", "UNSPECIFIED_DOCUMENT"),
    ("امتياز فلاحي", "RIGHT_TYPE", "AGRICULTURAL_CONCESSION"),
    ("ملكية خاصة", "RIGHT_TYPE", "PRIVATE_OWNERSHIP"),
    ("على الشيوع", "RIGHT_TYPE", "CO_OWNERSHIP"),
    ("ملك للورثة", "RIGHT_TYPE", "INHERITED_ESTATE"),
])
def test_attribute_is_read(words, code, value):
    found = _found(words)
    p = found[code]
    assert (p.kind, p.value, p.candidates) == ("ATTRIBUTE", value, [])
    assert set(found) == {code}, "and nothing else"


def test_f3_is_three_rooms_and_says_nothing_of_bedrooms():
    assert set(_found("F3")) == {"ROOMS"}


def test_documents_alone_is_never_the_land_book():
    """§9.3: «إذا قال المصدر "بوثائق" فقط، لا تستنتج Land Book»."""
    p = _found("دار بالوثائق")["DOCUMENT_TYPE"]
    assert p.value == "UNSPECIFIED_DOCUMENT" and p.candidates == []


def test_a_named_document_is_not_blurred_by_the_word_documents():
    assert _found("بالوثائق، دفتر عقاري")["DOCUMENT_TYPE"].value == "LAND_BOOK"


@pytest.mark.parametrize("words", [
    "بدون دفتر عقاري", "بلا وثائق", "sans livret foncier", "pas de livret foncier",
    "الدفتر العقاري غير متوفر", "livret foncier non disponible", "ما عندوش دفتر عقاري",
])
def test_a_negated_document_proposes_nothing(words):
    found = _found(words)
    assert "DOCUMENT_TYPE" not in found and "DOCUMENT_STATUS" not in found


@pytest.mark.parametrize("words", ["الدفتر العقاري قيد الإنجاز", "livret foncier en cours"])
def test_a_document_in_process_proposes_its_status_not_the_document(words):
    found = _found(words)
    assert found["DOCUMENT_STATUS"].value == "IN_PROCESS" and "DOCUMENT_TYPE" not in found


@pytest.mark.parametrize("words", ["عقد امتياز فلاحي", "شهادة حيازة", "دفتر عقاري"])
def test_a_document_says_nothing_of_the_right(words):
    """§9.3: «الحق والوثيقة منفصلان»."""
    assert "RIGHT_TYPE" not in _found(words)


@pytest.mark.parametrize("words", ["كركاسة", "الهيكل الخرساني", "carcasse"])
def test_a_shell_is_a_state_and_not_a_property_type(words):
    """§9.2: «كركاسة» is not a type of property (step 5 gave the state its options)."""
    assert set(_found(words)) == {"CONSTRUCTION_STATE"}


def test_two_documents_named_are_one_ambiguous_proposal():
    p = _found("عقد إداري ودفتر عقاري")["DOCUMENT_TYPE"]
    assert p.value is None and p.confidence == Decimal("0.3")
    assert p.candidates == ["ADMINISTRATIVE_DEED", "LAND_BOOK"]


def test_french_storeys_are_not_counted():
    """"3 étages" may or may not count the ground floor: nothing is proposed."""
    assert _found("maison 3 étages") == {}


# ======================================================================================
# Locations (§9, §9.1)
# ======================================================================================

@pytest.mark.parametrize("words, where", [
    ("في المدينة الجديدة تيليلان", NEW_TIL), ("بقصر تيليلان", KSAR_TIL),
    ("Ksar Tililane", KSAR_TIL), ("nouvelle ville Tililane", NEW_TIL),
    ("تيليلان الجديدة", NEW_TIL), ("بمراقن", MERAGUEN),
    ("طريق المطار أدرار", AIRPORT), ("قصر تيليلان، ولاية أدرار", KSAR_TIL),
    ("ولاية أدرار", W), ("قصور أدرار", KSOUR),
])
def test_location_is_mapped_to_one_existing_place(words, where):
    p = _found(words, _locations())["LOCATION"]
    assert (p.value, p.candidates) == ({"location_id": where}, [])


def test_location_the_bare_name_tililane_is_never_settled_by_the_parser():
    """§9.1: «قصر تيليلان ليس هو المدينة الجديدة تيليلان»."""
    p = _found("دار في تيليلان", _locations())["LOCATION"]
    assert p.value is None
    assert p.candidates == [{"location_id": NEW_TIL}, {"location_id": KSAR_TIL}]


def test_location_adrar_alone_is_the_commune_or_the_wilaya():
    p = _found("بأدرار", _locations())["LOCATION"]
    assert p.value is None
    assert p.candidates == [{"location_id": W}, {"location_id": C}]


def test_location_a_bare_commune_name_is_the_weaker_form():
    p = _found("في السبع", _locations())["LOCATION"]
    assert (p.value, p.confidence) == ({"location_id": SEBAA}, Decimal("0.6"))


def test_location_a_name_inside_a_longer_one_is_not_a_mention():
    places = [*_locations(), X.LocationName("hay", C, "حي السبع")]
    assert _found("في حي السبع", places)["LOCATION"].value == {"location_id": "hay"}


@pytest.mark.parametrize("words", ["في حي النور", "المدينة الجديدة", "سبعة"])
def test_location_an_unknown_place_proposes_nothing(words):
    assert "LOCATION" not in _found(words, _locations())


# ======================================================================================
# The extractor as a whole
# ======================================================================================

AD = ("شقة F4 في المدينة الجديدة تيليلان، الطابق الثاني، 110 م2، دفتر عقاري، "
      "السعر 1.2 مليار سنتيم، الهاتف 0661234567 السيد أحمد")


def test_the_span_points_at_the_words_in_the_original_text():
    ad = "شَقَّة  F4 — ســـعر ٣ مليار سنتيم، دفتر عقاري"
    found = _found(ad)
    assert _found("دفـتر عقـاري")["DOCUMENT_TYPE"].value == "LAND_BOOK"
    cut = {k: ad[p.span_start:p.span_end] for k, p in found.items()}
    assert cut == {"ROOMS": "F4", "PRICE": "٣ مليار سنتيم", "DOCUMENT_TYPE": "دفتر عقاري"}


def test_a_whole_advertisement():
    found = _found(AD, _locations())
    assert {k: p.value for k, p in found.items()} == {
        "ROOMS": 4, "LOCATION": {"location_id": NEW_TIL}, "FLOOR_NUMBER": 2,
        "AREA": {"area_m2": Decimal(110)}, "DOCUMENT_TYPE": "LAND_BOOK",
        "PRICE": {"amount_dzd": 12_000_000}}


def test_no_proposal_and_no_span_reaches_a_name_or_a_phone_number():
    for p in X.extract(AD, _locations()):
        words = AD[p.span_start:p.span_end]
        for private in ("0661234567", "أحمد", "الهاتف"):
            assert private not in words and private not in repr(p)


def test_the_same_text_gives_the_same_proposals():
    assert X.extract(AD, _locations()) == X.extract(AD, list(reversed(_locations())))


@pytest.mark.parametrize("words", ["", "   ", "\n", "🙂", "١٢٣", "و" * 20_000, "3 " * 10_000,
                                   "مليار " * 3_000, "1." * 10_000])
def test_odd_texts_are_read_quickly_and_without_error(words):
    started = time.monotonic()
    X.extract(words, _locations())
    assert time.monotonic() - started < 2


def test_the_module_opens_nothing():
    """No network, no database, no file, no clock (plan §5.2). The provider
    layer (§11.4) reads JSON and one variable, and is given its transport."""
    import ast
    import pathlib
    root = pathlib.Path(__file__).resolve().parents[1] / "src" / "turab" / "assistance"
    files = sorted(root.glob("*.py"))
    assert files, "turab/assistance does not exist"
    allowed = {"__future__", "re", "unicodedata", "dataclasses", "decimal", "typing",
               "collections.abc", "turab.assistance", "", "extract"}
    more = {"provider.py": {"json", "math", "os", "types"}}
    for f in files:
        for node in ast.walk(ast.parse(f.read_text(encoding="utf-8"))):
            names = ([a.name for a in node.names] if isinstance(node, ast.Import)
                     else [node.module or ""] if isinstance(node, ast.ImportFrom) else [])
            assert set(names) <= allowed | more.get(f.name, set()), (f.name, names)


# ======================================================================================
# The service
# ======================================================================================

def _observe(session, words=AD, kind="TEXT", source=None):
    return session.execute(
        text("""INSERT INTO turab.observations (kind, raw_text, source_id, observed_at)
                VALUES (CAST(:k AS turab.observation_kind), :t, :s, now() - interval '1 day')
             RETURNING observation_id"""), {"k": kind, "t": words, "s": source}).scalar_one()


def _property(session, kind="APARTMENT"):
    return session.execute(
        text("""INSERT INTO turab.properties (property_type, management_mode, claim_status)
                VALUES (CAST(:k AS turab.property_type), 'ASSISTED', 'UNCLAIMED')
             RETURNING property_id"""), {"k": kind}).scalar_one()


def _by_field(rows):
    return {r["attribute_code"] or r["kind"]: r for r in rows}


_NEW = {"ai_proposals", "ai_proposal_decisions", "audit_log"}


def _others(session):
    """A digest of every other table of the schema, row by row."""
    tables = session.execute(text(
        "SELECT table_name FROM information_schema.tables WHERE table_schema = 'turab' "
        "AND table_type = 'BASE TABLE' ORDER BY 1")).scalars().all()
    return {t: session.execute(text(
        f"SELECT count(*), md5(coalesce(string_agg(md5(r::text), '' ORDER BY md5(r::text)), '')) "
        f"FROM turab.{t} r")).one() for t in tables if t not in _NEW}


def _changed(before, after):
    return {t for t in before if before[t] != after[t]}


def test_propose_stores_the_trace_of_the_frozen_list(session, ids):
    observation, prop = _observe(session), _property(session)
    before = _others(session)
    rows = P.propose(session, observation_id=observation, property_id=prop,
                     created_by_account_id=ids.ACC_OPERATOR)
    assert _changed(before, _others(session)) == set(), "a proposal changes nothing else"
    found = _by_field(rows)
    assert set(found) == {"ROOMS", "LOCATION", "FLOOR_NUMBER", "AREA", "DOCUMENT_TYPE", "PRICE"}
    row = found["PRICE"]
    assert (row["provider"], row["model"], row["model_version"], row["parser_version"]) == (
        "turab-rules", "deterministic-extractor", "0.1.0", "extract-0.2.0")
    assert (row["observation_id"], row["property_id"]) == (observation, prop)
    assert row["value"] == {"amount_dzd": 12_000_000}
    assert row["extraction_confidence"] == Decimal("0.9000")
    assert row["created_at"] is not None and row["decision"] is None


def test_propose_maps_to_the_seeded_location(session, ids):
    rows = P.propose(session, observation_id=_observe(session), property_id=_property(session),
                     created_by_account_id=ids.ACC_OPERATOR)
    where = session.execute(text("SELECT location_id FROM turab.locations "
                                 "WHERE code = 'ADR-NEW-TIL'")).scalar_one()
    assert _by_field(rows)["LOCATION"]["value"] == {"location_id": str(where)}


def test_propose_leaves_out_an_inactive_location_and_an_unconfirmed_alias(session, ids):
    session.execute(text("UPDATE turab.locations SET active_for_selection = false "
                         "WHERE code = 'ADR-NEW-TIL'"))
    session.execute(text("""INSERT INTO turab.location_aliases (location_id, alias_text, is_confirmed)
                            SELECT location_id, 'حي النور', false FROM turab.locations
                             WHERE code = 'ADR-AIRPORT'"""))
    rows = P.propose(session, observation_id=_observe(session, "حي النور، المدينة الجديدة تيليلان"),
                     property_id=_property(session), created_by_account_id=ids.ACC_OPERATOR)
    where = session.execute(text("SELECT location_id FROM turab.locations "
                                 "WHERE code = 'ADR-KSAR-TILILANE'")).scalar_one()
    assert [r["value"] for r in rows] == [{"location_id": str(where)}], (
        "only the active place the words can name")


def test_propose_leaves_out_an_attribute_that_does_not_apply(session, ids):
    rows = P.propose(session, observation_id=_observe(session),
                     property_id=_property(session, "LAND"),
                     created_by_account_id=ids.ACC_OPERATOR)
    assert not {"ROOMS", "FLOOR_NUMBER"} & set(_by_field(rows))


def test_propose_again_writes_no_second_row(session, ids):
    observation, prop = _observe(session), _property(session)
    ask = lambda: P.propose(session, observation_id=observation, property_id=prop,
                            created_by_account_id=ids.ACC_OPERATOR)
    first, second = ask(), ask()
    assert [r["proposal_id"] for r in first] == [r["proposal_id"] for r in second]
    assert session.execute(text("SELECT count(*) FROM turab.ai_proposals WHERE observation_id = :o"),
                           {"o": observation}).scalar_one() == len(first)


@pytest.mark.parametrize("words", [None, "", "  \n "])
def test_propose_on_an_observation_without_text(session, ids, words):
    with pytest.raises(P.AssistanceError) as e:
        P.propose(session, observation_id=_observe(session, words), property_id=_property(session),
                  created_by_account_id=ids.ACC_OPERATOR)
    assert e.value.code == "OBSERVATION_HAS_NO_TEXT"


def test_propose_reads_20000_characters_and_no_more(session, ids):
    prop = _property(session)
    P.propose(session, observation_id=_observe(session, "x" * 20_000), property_id=prop,
              created_by_account_id=ids.ACC_OPERATOR)
    with pytest.raises(P.AssistanceError) as e:
        P.propose(session, observation_id=_observe(session, "x" * 20_001), property_id=prop,
                  created_by_account_id=ids.ACC_OPERATOR)
    assert e.value.code == "VALIDATION_FAILED"


def test_propose_on_an_alias_is_refused(session, ids):
    a, b = _property(session), _property(session)
    session.execute(text("SET LOCAL session_replication_role = replica"))
    session.execute(text("""INSERT INTO turab.property_identity_aliases
                                   (alias_property_id, canonical_property_id,
                                    source_identity_candidate_id, resolved_by_account_id)
                            VALUES (:a, :b, gen_random_uuid(), :r)"""),
                    {"a": a, "b": b, "r": ids.ACC_REVIEWER})
    session.execute(text("SET LOCAL session_replication_role = origin"))
    with pytest.raises(P.AssistanceError) as e:
        P.propose(session, observation_id=_observe(session), property_id=a,
                  created_by_account_id=ids.ACC_OPERATOR)
    assert e.value.code == "IDENTITY_ALIAS_NOT_CANONICAL"


def _proposed(session, ids, words=AD, kind="APARTMENT"):
    observation, prop = _observe(session, words), _property(session, kind)
    return observation, prop, _by_field(P.propose(
        session, observation_id=observation, property_id=prop,
        created_by_account_id=ids.ACC_OPERATOR))


def _decide(session, ids, proposal, decision="APPROVED", **over):
    return P.decide(session, proposal_id=proposal["proposal_id"], decision=decision,
                    decided_by_account_id=ids.ACC_OPERATOR, **over)


def test_approving_an_attribute_writes_one_declared_claim_with_its_trace(session, ids):
    observation, prop, found = _proposed(session, ids)
    before = _others(session)
    done = _decide(session, ids, found["DOCUMENT_TYPE"])
    assert _changed(before, _others(session)) == {"claims"}
    claim = session.execute(text(
        "SELECT *, effective_verification_level::text AS level FROM turab.claims "
        "WHERE property_id = :p"), {"p": prop}).mappings().one()
    assert claim["claim_id"] == done["claim_id"]
    assert (claim["attribute_code"], claim["claimed_value"]) == ("DOCUMENT_TYPE", "LAND_BOOK")
    assert claim["level"] == "DECLARED", "an extraction never raises a level (§23, 9)"
    assert (claim["observation_id"], claim["asserted_by_party_id"]) == (observation, None)
    assert (claim["extracted_by"], claim["extraction_model_version"],
            claim["extraction_confidence"]) == (
        "turab-rules/deterministic-extractor", "0.1.0+extract-0.2.0", Decimal("0.9000"))
    assert claim["recorded_by_account_id"] == ids.ACC_OPERATOR
    assert claim["observed_at"] == session.execute(text(
        "SELECT observed_at FROM turab.observations WHERE observation_id = :o"),
        {"o": observation}).scalar_one()


def test_the_claim_keeps_the_observations_source(session, ids):
    source = session.execute(text("INSERT INTO turab.sources (kind) VALUES ('OTHER') "
                                  "RETURNING source_id")).scalar_one()
    observation, prop = _observe(session, "دفتر عقاري", source=source), _property(session)
    rows = P.propose(session, observation_id=observation, property_id=prop,
                     created_by_account_id=ids.ACC_OPERATOR)
    done = _decide(session, ids, rows[0])
    assert session.execute(text("SELECT source_id FROM turab.claims WHERE claim_id = :c"),
                           {"c": done["claim_id"]}).scalar_one() == source


@pytest.mark.parametrize("field", ["PRICE", "AREA", "LOCATION"])
def test_approving_anything_else_changes_nothing_but_the_record(session, ids, field):
    _, _, found = _proposed(session, ids)
    before = _others(session)
    assert _decide(session, ids, found[field])["claim_id"] is None
    assert _changed(before, _others(session)) == set()


def test_a_corrected_attribute_is_the_persons_claim_not_the_extractors(session, ids):
    _, prop, found = _proposed(session, ids)
    done = _decide(session, ids, found["ROOMS"], "CORRECTED", corrected_value=3,
                   reason_code="AI_VALUE_WRONG")
    claim = session.execute(text("SELECT * FROM turab.claims WHERE claim_id = :c"),
                            {"c": done["claim_id"]}).mappings().one()
    assert claim["claimed_value"] == 3
    assert (claim["extracted_by"], claim["extraction_model_version"],
            claim["extraction_confidence"]) == (None, None, None)
    row = session.execute(text("SELECT * FROM turab.ai_proposal_decisions WHERE proposal_id = :p"),
                          {"p": found["ROOMS"]["proposal_id"]}).mappings().one()
    assert (row["decision"], row["corrected_value"], row["reason_code"], row["claim_id"],
            row["decided_by_account_id"]) == (
        "CORRECTED", 3, "AI_VALUE_WRONG", done["claim_id"], ids.ACC_OPERATOR)


def test_a_rejection_writes_no_claim(session, ids):
    _, _, found = _proposed(session, ids)
    before = _others(session)
    assert _decide(session, ids, found["ROOMS"], "REJECTED",
                   reason_code="AI_NOT_IN_SOURCE")["claim_id"] is None
    assert _changed(before, _others(session)) == set()


def test_an_ambiguous_proposal_cannot_be_approved_and_can_be_corrected(session, ids):
    _, _, found = _proposed(session, ids, "السعر 3 مليار")
    with pytest.raises(P.AssistanceError) as e:
        _decide(session, ids, found["PRICE"])
    assert e.value.code == "AI_PROPOSAL_AMBIGUOUS"
    _decide(session, ids, found["PRICE"], "CORRECTED", corrected_value={"amount_dzd": 30_000_000},
            reason_code="AI_AMBIGUOUS_SOURCE")


def test_a_decision_is_final(session, ids):
    _, _, found = _proposed(session, ids)
    _decide(session, ids, found["ROOMS"])
    before = _others(session)
    with pytest.raises(P.AssistanceError) as e:
        _decide(session, ids, found["ROOMS"], "REJECTED", reason_code="AI_VALUE_WRONG")
    assert e.value.code == "AI_PROPOSAL_DECIDED"
    assert _changed(before, _others(session)) == set()


@pytest.mark.parametrize("over", [
    dict(decision="APPROVED", reason_code="AI_VALUE_WRONG"),
    dict(decision="APPROVED", corrected_value=3),
    dict(decision="REJECTED"),
    dict(decision="REJECTED", reason_code="OTHER"),
    dict(decision="REJECTED", reason_code="AI_NOPE"),
    dict(decision="REJECTED", reason_code="AI_VALUE_WRONG", corrected_value=3),
    dict(decision="CORRECTED", reason_code="AI_VALUE_WRONG"),
    dict(decision="CORRECTED", corrected_value=3),
    dict(decision="MAYBE"),
])
def test_a_decision_out_of_shape_is_refused(session, ids, over):
    _, _, found = _proposed(session, ids)
    before = _others(session)
    with pytest.raises(P.AssistanceError) as e:
        _decide(session, ids, found["ROOMS"], **over)
    assert e.value.code == "VALIDATION_FAILED"
    assert _changed(before, _others(session)) == set()


@pytest.mark.parametrize("field, value", [
    ("ROOMS", "three"), ("ROOMS", None), ("DOCUMENT_TYPE", "NOT_AN_OPTION"),
    ("PRICE", 12), ("PRICE", {"amount_dzd": -1}), ("PRICE", {"amount_dzd": 1.5}),
    ("PRICE", {"amount_dzd": True}), ("PRICE", {"amount_dzd": 2**63}),
    ("PRICE", {"amount_dzd": 1, "note": "x"}),
    ("AREA", {"area_m2": 0}), ("AREA", {"area_m2": "200"}), ("AREA", {"area_m2": 10**10}),
    ("LOCATION", {"location_id": "x"}), ("LOCATION", {"location_id": str(uuid.uuid4())}),
])
def test_a_corrected_value_its_kind_does_not_admit_is_refused(session, ids, field, value):
    _, _, found = _proposed(session, ids)
    before = _others(session)
    with pytest.raises(Exception) as e:
        _decide(session, ids, found[field], "CORRECTED", corrected_value=value,
                reason_code="AI_VALUE_WRONG")
    assert getattr(e.value, "code", None) == "VALIDATION_FAILED", repr(e.value)
    assert _changed(before, _others(session)) == set()


def test_a_corrected_location_may_not_be_inactive(session, ids):
    _, _, found = _proposed(session, ids)
    where = session.execute(text("UPDATE turab.locations SET active_for_selection = false "
                                 "WHERE code = 'ADR-CENTER' RETURNING location_id")).scalar_one()
    with pytest.raises(P.AssistanceError):
        _decide(session, ids, found["LOCATION"], "CORRECTED", reason_code="AI_VALUE_WRONG",
                corrected_value={"location_id": str(where)})


def test_a_decision_on_no_proposal(session, ids):
    with pytest.raises(P.ProposalNotFound):
        _decide(session, ids, {"proposal_id": uuid.uuid4()})


def test_the_list_cuts_the_words_and_compares_with_the_present(session, ids):
    observation, prop, found = _proposed(session, ids)
    session.execute(text("UPDATE turab.properties SET canonical_location_id = :l, "
                         "built_area_m2 = 90 WHERE property_id = :p"),
                    {"p": prop, "l": uuid.UUID(found["LOCATION"]["value"]["location_id"])})
    session.execute(text("""INSERT INTO turab.resolved_values (property_id, attribute_code, resolved_value)
                            VALUES (:p, 'ROOMS', '4'), (:p, 'FLOOR_NUMBER', '5')"""), {"p": prop})
    _decide(session, ids, found["ROOMS"])
    rows = _by_field(P.listed(session, observation))
    assert {k: r["matched_text"] for k, r in rows.items()} == {
        "ROOMS": "F4", "LOCATION": "المدينة الجديدة تيليلان", "FLOOR_NUMBER": "الطابق الثاني",
        "AREA": "110 م2", "DOCUMENT_TYPE": "دفتر عقاري", "PRICE": "1.2 مليار سنتيم"}
    assert {k: r["comparison"] for k, r in rows.items()} == {
        "ROOMS": "SAME", "LOCATION": "SAME", "FLOOR_NUMBER": "DIFFERENT", "AREA": "DIFFERENT",
        "DOCUMENT_TYPE": "NO_CURRENT_VALUE", "PRICE": None}
    assert rows["ROOMS"]["decision"]["decision"] == "APPROVED"
    assert rows["PRICE"]["decision"] is None


def test_the_list_gives_no_words_when_the_text_is_gone(session, ids):
    observation, _, _ = _proposed(session, ids)
    session.execute(text("UPDATE turab.observations SET raw_text = 'x' WHERE observation_id = :o"),
                    {"o": observation})
    assert {r["matched_text"] for r in P.listed(session, observation)} == {None}


def test_no_stored_row_copies_the_text(session, ids):
    observation, _, found = _proposed(session, ids)
    for p in found.values():
        _decide(session, ids, p)
    stored = session.execute(text(
        "SELECT string_agg(to_jsonb(r)::text, ' ') FROM turab.ai_proposals r "
        "WHERE observation_id = :o"), {"o": observation}).scalar_one()
    stored += session.execute(text(
        "SELECT coalesce(string_agg(new_row::text, ' '), '') FROM turab.audit_log "
        "WHERE entity_table LIKE 'ai_proposal%'")).scalar_one()
    for words in ("0661234567", "أحمد", "مليار", "سنتيم", "دفتر", "تيليلان", "F4"):
        assert words not in stored


def test_two_people_deciding_at_once_leave_one_decision_and_one_claim(engine, ids):
    """The second waits on the proposal's row until the first commits, then
    reads its decision: a typed answer, not a key collision."""
    with Session(engine) as s, s.begin():
        observation, prop = _observe(s, "دفتر عقاري"), _property(s)
        proposal = P.propose(s, observation_id=observation, property_id=prop,
                             created_by_account_id=ids.ACC_OPERATOR)[0]["proposal_id"]
    outcome = []

    def second():
        with Session(engine) as s:
            try:
                with s.begin():
                    P.decide(s, proposal_id=proposal, decision="APPROVED",
                             decided_by_account_id=ids.ACC_OPERATOR)
                outcome.append("written")
            except Exception as exc:
                outcome.append(getattr(exc, "code", None) or type(exc).__name__)

    with Session(engine) as first:
        with first.begin():
            P.decide(first, proposal_id=proposal, decision="APPROVED",
                     decided_by_account_id=ids.ACC_OPERATOR)
            thread = threading.Thread(target=second)
            thread.start()
            assert wait_for_blocked_backend(engine)
        thread.join(30)
    assert outcome == ["AI_PROPOSAL_DECIDED"]
    with Session(engine) as s:
        assert s.execute(text("SELECT count(*) FROM turab.claims WHERE property_id = :p"),
                         {"p": prop}).scalar_one() == 1


def test_two_people_proposing_at_once_leave_one_row_each_field(engine, ids):
    with Session(engine) as s, s.begin():
        observation, prop = _observe(s), _property(s)
    seen, barrier = [], threading.Barrier(2)

    def one():
        with Session(engine) as s:
            barrier.wait()
            with s.begin():
                seen.append([r["proposal_id"] for r in P.propose(
                    s, observation_id=observation, property_id=prop,
                    created_by_account_id=ids.ACC_OPERATOR)])

    threads = [threading.Thread(target=one) for _ in range(2)]
    [t.start() for t in threads]
    [t.join(30) for t in threads]
    assert len(seen) == 2 and seen[0] == seen[1] and len(seen[0]) == 6
