"""The deterministic extractor: structured proposals from a stored text.

Ref: `docs/gate/SLICE_9_PLAN.md` §5.2; Developer Reference Spec v0.1 §9
(locations), §9.2, §9.3 (documents and rights), §9.4 (prices), §17.

**Pure.** A text and the list of place names in; proposals out. The caller
stores them, and a person decides on each.

How a proposal is made:
- the text is FOLDED for matching only (`fold`): Arabic-Indic digits, the
  alef, ya and ta-marbuta forms, diacritics, tatweel, French accents, case.
  Every folded character remembers where it came from, so a span points into
  the ORIGINAL text;
- each rule yields MENTIONS: a field, the readings the words admit (one, or
  several when they do not settle it), a confidence, a span;
- the mentions of one field are SETTLED into one proposal: a single value, or
  no value and every reading listed. The parser never chooses between two.

A number counts only beside its unit or its word, and phone numbers are blanked
before any rule runs, so «0661234567 دج» is no price. Confidence is a class, not a probability: it says how explicit the
words are.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Iterable, Iterator, Sequence

PROVIDER = "turab-rules"
MODEL = "deterministic-extractor"
MODEL_VERSION = "0.1.0"
#: A change to any rule below is a new parser version: a stored proposal names
#: the rules that made it.
PARSER_VERSION = "extract-0.2.0"

EXPLICIT, WEAKER, AMBIGUOUS = Decimal("0.9"), Decimal("0.6"), Decimal("0.3")

#: The columns' own bound, `numeric(12,2)`.
AREA_MAX = Decimal("9999999999.99")


@dataclass(frozen=True, slots=True)
class LocationName:
    """One name (canonical or alias) of one existing, active place."""

    location_id: str
    parent_id: str | None
    name: str


@dataclass(frozen=True, slots=True)
class Proposal:
    kind: str
    attribute_code: str | None
    value: Any
    candidates: list
    confidence: Decimal
    span_start: int
    span_end: int


@dataclass(frozen=True, slots=True)
class _Mention:
    kind: str
    attribute_code: str | None
    readings: tuple
    confidence: Decimal
    start: int
    end: int


# --- folding ----------------------------------------------------------------

_TATWEEL = "\u0640"
_SAME = {"ى": "ي", "ة": "ه", "٫": ".", "٬": ",", "’": "'", "ٱ": "ا"}


def fold(text: str) -> tuple[str, list[int]]:
    """The folded text, and for each of its characters the index of the
    original character it came from."""
    out: list[str] = []
    origin: list[int] = []
    for i, char in enumerate(text):
        for c in unicodedata.normalize("NFKD", char):
            if unicodedata.category(c) in ("Mn", "Cf") or c == _TATWEEL:
                continue
            c = _SAME.get(c, c)
            if c.isdecimal():
                c = str(unicodedata.decimal(c))
            for f in c.casefold():
                out.append(f)
                origin.append(i)
    return "".join(out), origin


def _p(pattern: str) -> re.Pattern:
    """A pattern written in ordinary spelling. Only its Arabic and accented
    letters are folded; its syntax is left alone."""
    folded = "".join(c if c.isascii() else fold(c)[0] for c in pattern)
    return re.compile(folded)


# --- numbers -----------------------------------------------------------------

#: An Algerian phone number, mobile or landline, however it is spaced.
_PHONE = re.compile(
    r"(?:(?:\+|(?<!\d)00) ?213[ .\-/]?(?:\(0\) ?|0)?|(?<![\w.,])0)"
    r"(?:[5-7](?:[ .\-/]?\d){8}|[2-4](?:[ .\-/]?\d){7})(?!\d)")
#: Not inside a word or a longer number ("F4", "0661.23").
_B = r"(?<![\w.,+])"
_DECIMAL = r"\d{1,9}(?:[.,]\d{1,5})?"

_WORDS = {"واحد": 1, "واحدة": 1, "ثلاث": 3, "ثلاثة": 3, "أربع": 4, "أربعة": 4, "خمس": 5,
          "خمسة": 5, "ست": 6, "ستة": 6, "سبع": 7, "سبعة": 7, "ثمان": 8, "ثماني": 8,
          "ثمانية": 8, "تسع": 9, "تسعة": 9, "عشر": 10, "عشرة": 10}
_COUNT = {fold(w)[0]: n for w, n in _WORDS.items()}
_COUNT_WORDS = "(?:" + "|".join(sorted(_COUNT, key=len, reverse=True)) + ")"
_COUNT_RE = rf"(?:\d{{1,2}}|{_COUNT_WORDS})"


def _count(text: str) -> int:
    return int(text) if text.isdecimal() else _COUNT[text]


def _decimal(text: str) -> Decimal:
    return Decimal(text.replace(",", "."))


def _thousands(text: str) -> Decimal | None:
    """"1.200" and "1,200" as twelve hundred, or None for any other shape."""
    return Decimal(re.sub(r"\D", "", text)) if re.fullmatch(r"[1-9]\d{0,2}[.,]\d{3}", text) else None


# --- prices (§9.4) -------------------------------------------------------------

_MILLIARD = r"(?:مليار|ملاير|ملايير|milliards?)"
_MILLION = r"(?:مليون|ملاين|ملايين|millions?)"
_THOUSAND = r"(?:ألف|آلاف|mille)"
_CENTIMES = r"(?:سنتيم(?:ات)?|(?:de )?centimes?|cts?(?!\w))"
_DINARS = r"(?:(?:دينار|دج|دنانير)(?: جزائري)?|(?:da|dzd|dinars?)(?!\w))"
_UNIT = rf"(?:\s{{0,3}}(?:(?P<c>{_CENTIMES})|(?P<d>{_DINARS})))"

#: "3 مليار و 200 مليون سنتيم", "مليار ونصف", "مليارين", "1,5 milliard".
_SCALED = _p(
    rf"{_B}(?:(?:(?P<lead>\d{{1,3}}) )?(?P<n>{_DECIMAL})\s{{0,3}}|(?P<word>{_COUNT_WORDS})\s)?"
    rf"(?:(?P<two9>مليارين)|(?P<two6>مليونين)|(?P<e9>{_MILLIARD})|(?P<e6>{_MILLION})"
    rf"|(?P<e3>{_THOUSAND}))(?!\w)"
    rf"(?:\s{{0,3}}و\s{{0,3}}(?:(?P<half>نصف|نص)(?!\w)"
    rf"|(?P<m>{_DECIMAL})\s{{0,3}}(?:(?P<f6>{_MILLION})|(?P<f3>{_THOUSAND}))(?!\w)"
    rf"|(?P<tail>\d{{3}})(?![\w.,])(?!\s?(?:م|m))))?"
    rf"{_UNIT}?")
#: "12 000 000 DA", "12.000.000 DZD", "8500000 دج", "3000000 سنتيم".
_PLAIN = _p(rf"{_B}(?P<n>\d{{1,3}}(?:([ .,])\d{{3}})(?:\2\d{{3}}){{0,4}}|\d{{1,15}}){_UNIT}")
_METRE_BEFORE = _p(r"(?:(?:سعر|ثمن|prix)\D{0,12}|(?<!\w)ال)(?:متر|م2|m2|metre)\D{0,10}$")
#: What may stand before a scale with no number: «السعر مليار», ": مليار".
_ONE = _p(r"(?:^|[(:=]|(?<!\w)(?:ال)?(?:سعر|ثمن|مبلغ)|prix)\s*$")
_PER_METRE = _p(r"\s{0,3}(?:/|لل|ل|le |par |au )?\s?(?:ال)?(?:متر|م2|م(?!\w)|m2|metre)")
_RENT = _p(r"كراء|للكرا(?!\w)|ايجار|a louer|location|loyer|louer")


def _dinars(amount: Decimal, unit: int) -> int | None:
    """Whole dinars, `unit` centimes or dinars to one: 100, or 1."""
    whole = amount / unit
    return int(whole) if whole > 0 and whole == whole.to_integral_value() else None


def _price(amounts: Sequence[Decimal], m: re.Match) -> _Mention | None:
    units = (100,) if m["c"] else (1,) if m["d"] else (100, 1)
    readings = [v for a in amounts for u in units if (v := _dinars(a, u)) is not None]
    if not readings:
        return None
    return _Mention("PRICE", None, tuple({"amount_dzd": v} for v in dict.fromkeys(readings)),
                    EXPLICIT, m.start(), m.end())


def _per_metre(folded: str, m: re.Match) -> bool:
    before = _CLAUSE.split(folded[max(0, m.start() - 30):m.start()])[-1]
    return bool(_PER_METRE.match(folded, m.end()) or _METRE_BEFORE.search(before))


def _prices(folded: str) -> Iterator[_Mention]:
    if _RENT.search(folded):
        return  # SALE only: a rent is not a price
    taken: list[tuple[int, int]] = []
    for m in _SCALED.finditer(folded):
        scale = Decimal(10**9 if m["e9"] or m["two9"] else 10**6 if m["e6"] or m["two6"]
                        else 10**3)
        before = _CLAUSE.split(folded[max(0, m.start() - 30):m.start()])[-1]
        if m["word"]:
            if re.search(r"و\s*$", before):
                continue  # «مئة و خمسة ملايين»: the number began before these words
            count = Decimal(_COUNT[m["word"]])
        elif m["n"]:
            count = _decimal(m["n"])
        elif m["two9"] or m["two6"]:
            count = Decimal(2)
        elif (m["c"] or m["d"] or m["half"] or m["m"]) and _ONE.search(before) and not m[0].startswith(
                ("ملا", "millions", "milliards")):
            count = Decimal(1)
        else:
            continue  # «خمسين مليون»: a number the rules do not know, never "one"
        rest = (scale / 2 if m["half"] else
                _decimal(m["m"]) * (10**6 if m["f6"] else 10**3) if m["m"] else Decimal(0))
        amounts = [count * scale + rest]
        if m["tail"] and m["e9"]:
            # «2 مليار و500»: five hundred million, most likely; it is not said.
            amounts.insert(0, amounts[0] + int(m["tail"]) * 10**6)
        if m["e6"] and m["n"] and (whole := _thousands(m["n"])) is not None:
            amounts.insert(0, whole * scale + rest)  # "1.200 مليون"
        if m["lead"]:
            # "4 200 مليون": 4,200, or 200 after a number that ends the words before.
            joined = Decimal(m["lead"] + m["n"]) if re.fullmatch(r"\d{3}", m["n"] or "") else None
            if joined is not None:
                amounts.insert(0, joined * scale + rest)
        taken.append(m.span())
        if not _per_metre(folded, m) and (found := _price(amounts, m)):
            yield found
    for m in _PLAIN.finditer(folded):
        if m["n"].startswith("0") or any(
                m.start() < end and start < m.end() for start, end in taken):
            continue
        if not _per_metre(folded, m) and (
                found := _price([Decimal(re.sub(r"\D", "", m["n"]))], m)):
            yield found


# --- areas ----------------------------------------------------------------------

#: Where the words of one mention end.
_CLAUSE = re.compile(r"[،,;؛\n]|\.(?!\d)")
_AREA = _p(rf"{_B}(?:(?P<lead>\d{{1,3}}) )?(?P<n>{_DECIMAL})\s{{0,3}}(?:(?P<sq>متر مربع|م مربع|م2|m2|metres? carres?)"
           rf"|(?P<ha>هكتار|ha(?!\w)|hectares?)|(?P<bare>متر|مترا))(?!\w)")
_LAND_BEFORE = _p(r"(?:أرض|terrain|parcelle|lot)")
_BUILT_BEFORE = _p(r"(?:مبني|بناء|batie|habitable|construite)")
_BUILT_AFTER = _p(r"\s{0,3}(?:مبني|bati|habitable|construit)")
_LAND_AFTER = _p(r"\s{0,3}(?:de )?terrain(?!\w)")
_AREA_WORD = _p(r"(?:مساح|surface|superficie|أرض|terrain)")
_DISTANCE = _p(r"\s{0,3}(?:من|عن|de|du|عرض|واجهة)(?!\w)")


def _area(area: Decimal) -> Decimal | None:
    """The area as its column holds it, or None if the column cannot."""
    if not 0 < area <= AREA_MAX or area != round(area, 2):
        return None
    return Decimal(int(area)) if area == area.to_integral_value() else area.normalize()


def _areas(folded: str) -> Iterator[_Mention]:
    for m in _AREA.finditer(folded):
        before = _CLAUSE.split(folded[max(0, m.start() - 25):m.start()])[-1]
        confidence = EXPLICIT
        if m["bare"]:
            if not _AREA_WORD.search(before) or _DISTANCE.match(folded, m.end()):
                continue
            confidence = WEAKER
        # No area has three decimals: "1.200 م2" is twelve hundred.
        whole = _thousands(m["n"])
        amounts = [whole if whole is not None else _decimal(m["n"])]
        if m["lead"] and re.fullmatch(r"\d{3}", m["n"]):
            amounts.insert(0, Decimal(m["lead"] + m["n"]))  # "4 200 م2", as for prices
        readings = tuple({"area_m2": a} for n in amounts
                         if (a := _area(n * (10_000 if m["ha"] else 1))) is not None)
        if not readings:
            continue
        built = _BUILT_BEFORE.search(before) or _BUILT_AFTER.match(folded, m.end())
        kind = ("BUILT_AREA" if built else
                "LAND_AREA" if (m["ha"] or _LAND_BEFORE.search(before)
                                or _LAND_AFTER.match(folded, m.end())) else "AREA")
        start = m.start() if len(readings) > 1 else m.start("n")
        yield _Mention(kind, None, readings, confidence, start, m.end())


# --- counts and floors (§9.2) ------------------------------------------------------

_ORDINALS = ("الأول", "الثاني", "الثالث", "الرابع", "الخامس", "السادس", "السابع", "الثامن",
             "التاسع", "العاشر")
_ORDINAL = {fold(w)[0]: n for n, w in enumerate(_ORDINALS, 1)}

_COUNTS: tuple[tuple[str, re.Pattern, Decimal], ...] = (
    ("ROOMS", _p(rf"{_B}[ft]\s?(?P<n>[1-9])(?!\w)"), EXPLICIT),
    ("ROOMS", _p(rf"{_B}(?P<n>\d{{1,2}}) pieces?(?!\w)"), EXPLICIT),
    ("ROOMS", _p(rf"{_B}(?P<n>{_COUNT_RE}) غرف(?!\w)(?! نوم| للنوم)"), WEAKER),
    ("ROOMS", _p(r"(?<!\w)(?P<two>غرفتين|غرفتان)(?!\w)(?! نوم| للنوم)"), WEAKER),
    ("BEDROOMS", _p(rf"{_B}(?P<n>{_COUNT_RE}) غرف (?:نوم|للنوم)(?!\w)"), EXPLICIT),
    ("BEDROOMS", _p(r"(?<!\w)(?P<two>غرفتين|غرفتان|غرفتي) (?:نوم|للنوم)(?!\w)"), EXPLICIT),
    ("BEDROOMS", _p(rf"{_B}(?P<n>\d{{1,2}}) chambres?(?!\w)"), EXPLICIT),
    ("FLOORS", _p(rf"{_B}(?P<n>{_COUNT_RE}) (?:طوابق|طابق)(?!\w)"), EXPLICIT),
    ("FLOORS", _p(r"(?<!\w)(?P<two>طابقين|طابقان)(?!\w)"), EXPLICIT),
    #: R+2 is the ground floor and two above it.
    ("FLOORS", _p(rf"{_B}r\s?\+\s?(?P<above>\d{{1,2}})(?!\w)"), EXPLICIT),
    ("FLOOR_NUMBER", _p(r"(?<!\w)ب?الطابق (?:رقم )?(?P<n>\d{1,2})(?!\w)"), EXPLICIT),
    ("FLOOR_NUMBER", _p(rf"(?<!\w)ب?الطابق (?P<nth>{'|'.join(_ORDINALS)})(?!\w)"), EXPLICIT),
    ("FLOOR_NUMBER", _p(rf"{_B}(?P<n>\d{{1,2}})\s?(?:er|e|eme|ieme)? etage(?!\w)"), EXPLICIT),
    ("FLOOR_NUMBER", _p(r"(?<!\w)(?P<ground>ب?الطابق الأرضي|rez[- ]de[- ]chaussee|rdc)(?!\w)"),
     EXPLICIT),
)


def _counts(folded: str) -> Iterator[_Mention]:
    for code, pattern, confidence in _COUNTS:
        for m in pattern.finditer(folded):
            g = m.groupdict()
            value = (_count(g["n"]) if g.get("n") else 2 if g.get("two") else
                     int(g["above"]) + 1 if g.get("above") else
                     _ORDINAL[g["nth"]] if g.get("nth") else 0)
            if value == 0 and not (g.get("ground") or code == "FLOOR_NUMBER"):
                continue
            yield _Mention("ATTRIBUTE", code, (value,), confidence, m.start(), m.end())


# --- documents and rights (§9.3) ------------------------------------------------------

_AL = r"(?<!\w)(?:و|ب|ل|ف|وب)?(?:ال|لل)?"
_DOCUMENTS: tuple[tuple[str, re.Pattern], ...] = (
    ("LAND_BOOK", _p(rf"{_AL}دفتر (?:ال)?عقاري(?!\w)|livrets? fonciers?(?!\w)")),
    ("PUBLISHED_TITLE_DEED",
     _p(rf"{_AL}عقد (?:(?:ال)?ملكية )?(?:ال)?مشهر(?!\w)|acte (?:de propriete )?publie(?!\w)")),
    ("ADMINISTRATIVE_DEED", _p(rf"{_AL}عقد (?:ال)?[اإ]داري(?!\w)|acte administratif(?!\w)")),
    ("POSSESSION_CERTIFICATE", _p(rf"{_AL}شهادة (?:ال)?حيازة(?!\w)|certificat de possession(?!\w)")),
    ("AGRICULTURAL_CONCESSION_DEED",
     _p(rf"{_AL}عقد (?:ال)?امتياز(?: (?:ال)?فلاحي)?(?!\w)|acte de concession(?: agricole)?(?!\w)")),
)
#: «بوثائق» alone: a document, and not which one (§9.3).
_PAPERS = _p(rf"{_AL}وثائق(?:ه|ها)?(?!\w)|(?<!\w)(?:papiers|documents)(?!\w)")
_RIGHTS: tuple[tuple[str, re.Pattern, Decimal], ...] = (
    ("AGRICULTURAL_CONCESSION",
     _p(rf"(?<!عقد )(?<!عقد ال){_AL}امتياز (?:ال)?فلاحي(?!\w)|(?<!acte de )concession agricole(?!\w)"),
     EXPLICIT),
    ("PRIVATE_OWNERSHIP", _p(rf"{_AL}ملكية (?:ال)?خاصة(?!\w)|propriete privee(?!\w)"), EXPLICIT),
    ("CO_OWNERSHIP", _p(r"(?<!\w)(?:على|في) الشيوع(?!\w)|(?<!\w)indivision(?!\w)"), EXPLICIT),
    ("INHERITED_ESTATE",
     _p(rf"{_AL}(?:ورثة|تركة|ميراث)(?!\w)|(?<!\w)(?:heritage|succession|heritiers)(?!\w)"), EXPLICIT),
    ("POSSESSION", _p(rf"(?<!شهادة )(?<!شهادة ال){_AL}حيازة(?!\w)"), WEAKER),
)
_NOT_BEFORE = _p(r"(?:بدون|بلا|دون|ليس|ليست|لا يوجد|لا توجد|ما ?عندوش|ما ?عندهاش|ما ?فيهاش|"
                 r"ما ?فيهش|ما ?كاش|ماكانش|sans|pas de|pas d'|aucun|aucune)"
                 r"(?: (?:أي|le|la|les|un|une|de))?\s{0,3}$")
_NOT_AFTER = _p(r"\s{0,3}(?:غير|ليس|مفقود|ضائع|ماكانش|ما ?كاش|non disponible|manquant|indisponible)")
_IN_PROCESS_AFTER = _p(r"\s{0,3}(?:في |راه |est )?(?:قيد|طور|طريق|en cours)")
_IN_PROCESS_BEFORE = _p(r"(?:قيد|في طور|في انتظار|en cours de|en attente du?)(?: \w{1,12})?\s{0,3}$")


def _negated(folded: str, m: re.Match) -> bool:
    return bool(_NOT_BEFORE.search(folded[max(0, m.start() - 25):m.start()])
                or _NOT_AFTER.match(folded, m.end()))


def _papers(folded: str) -> Iterator[_Mention]:
    named = False
    for code, pattern in _DOCUMENTS:
        for m in pattern.finditer(folded):
            named = True
            if _negated(folded, m):
                continue
            if (_IN_PROCESS_AFTER.match(folded, m.end())
                    or _IN_PROCESS_BEFORE.search(folded[max(0, m.start() - 30):m.start()])):
                # Not the document: the hard gate reads DOCUMENT_TYPE, and this
                # one does not exist yet.
                yield _Mention("ATTRIBUTE", "DOCUMENT_STATUS", ("IN_PROCESS",), EXPLICIT, *m.span())
            else:
                yield _Mention("ATTRIBUTE", "DOCUMENT_TYPE", (code,), EXPLICIT, *m.span())
    if not named:
        for m in _PAPERS.finditer(folded):
            if not _negated(folded, m):
                yield _Mention("ATTRIBUTE", "DOCUMENT_TYPE", ("UNSPECIFIED_DOCUMENT",), EXPLICIT,
                               *m.span())
    for code, pattern, confidence in _RIGHTS:
        for m in pattern.finditer(folded):
            if not _negated(folded, m):
                yield _Mention("ATTRIBUTE", "RIGHT_TYPE", (code,), confidence, *m.span())


# --- the state of construction (§9.2) ---------------------------------------------------

_BUILDING = (r"(?:(?<!\w)(?:ال|لل)?(?:فيلا|منزل|دار|بيت|مسكن|سكن|شقة|عمارة|بناية|بناء|محل)"
             r"|(?<!\w)(?:villa|maison|appartement|immeuble|logement|duplex|construction|batiment))")
#: What may stand between the building and its state: a word that describes the
#: building, never another noun, so «فيلا بوثائق مكتملة» says nothing of the villa.
_DESCRIBED = (r"(?:\s(?:ال)?(?:جديد|كبير|جميل|عائلي|فردي|فاخر|واسع|تجاري)[هة]?|\s(?:neuve?|grande?|belle?"
              r"|individuelle?|familiale?)|\s[ft]\d|\sr\s?\+\s?\d{1,2}){0,3}")
#: "70%" finished is not finished.
_PARTLY = (r"(?!\s{0,3}(?:بنسبة\s|ب|a\s)?\s?(?!100(?!\d))\d{1,3}\s?"
           r"(?:%|بالمئة|بالمائة|في المئة|في المائة|pour cent))")
_ENDED = r"(?:ال)?(?:مكتمل|منتهي)[هة]?(?!\w)"
_ENDED_FR = r"(?:finie?|terminee?|achevee?)(?!\w)"
_STATES: tuple[tuple[str, re.Pattern, Decimal], ...] = (
    ("SHELL", _p(rf"{_AL}كا?ركاس(?:ة|ات)?(?!\w)|{_AL}هيكل (?:ال)?خرساني(?!\w)"
                 r"|(?<!\w)carcasses?(?!\w)(?! metalli)|(?<!\w)gros (?:œ|oe)uvres?(?!\w)"), EXPLICIT),
    ("SEMI_FINISHED", _p(rf"(?<!\w)(?:ال)?نصف {_ENDED}|(?<!\w)semi[- ]?{_ENDED_FR}"), EXPLICIT),
    ("FINISHED", _p(rf"{_BUILDING}{_DESCRIBED}\s(?:{_ENDED}|{_ENDED_FR}){_PARTLY}"
                    rf"|(?<!نصف )(?<!غير )(?<!\w){_ENDED} (?:ال)?بناء(?!\w){_PARTLY}"), EXPLICIT),
    ("UNDER_CONSTRUCTION",
     _p(rf"{_BUILDING}{_DESCRIBED}\s(?:(?:قيد|في طور) (?:ال)?(?:إنجاز|بناء)(?!\w)"
        r"|en cours de (?:construction|realisation)(?!\w))"), EXPLICIT),
    #: Said of no building beside it: it may be the mosque's across the street.
    ("UNDER_CONSTRUCTION",
     _p(r"(?<!\w)(?:قيد|في طور) (?:ال)?بناء(?!\w)|(?<!\w)en cours de construction(?!\w)"), WEAKER),
)


def _states(folded: str) -> Iterator[_Mention]:
    for state, pattern, confidence in _STATES:
        for m in pattern.finditer(folded):
            if not _negated(folded, m):
                yield _Mention("ATTRIBUTE", "CONSTRUCTION_STATE", (state,), confidence, *m.span())


# --- places (§9, §9.1) ------------------------------------------------------------------

#: Words that say what kind of place a name is. Without them two places can
#: share a name: «قصر تيليلان» and «المدينة الجديدة تيليلان».
_PLACE_KIND = _p(r"^(?:قصر|ولاية|بلدية|المدينة الجديدة|ksar|commune de|nouvelle ville|"
                 r"wilaya de|wilaya d')\s*")


def _places(folded: str, locations: Iterable[LocationName]) -> Iterator[_Mention]:
    parent: dict[str, str | None] = {}
    named: dict[str, list[str]] = {}
    for place in sorted(locations, key=lambda p: (p.location_id, p.name)):
        parent[place.location_id] = place.parent_id
        whole = re.sub(r"\s+", " ", fold(place.name)[0]).strip()
        for name in {whole, _PLACE_KIND.sub("", whole)} - {""}:
            ids = named.setdefault(name, [])
            if place.location_id not in ids:
                ids.append(place.location_id)

    hits: list[tuple[int, int, str]] = []
    for name in named:
        # A name of one letter, or a particle of the language, is no place.
        spelled = re.escape(name).replace(r"\ ", r"\s+")
        lam = "|لل" + spelled[2:] if name.startswith("ال") else ""
        for m in re.finditer(rf"(?<!\w)[وفبل]?(?P<name>{spelled}{lam})(?!\w)", folded):
            hits.append((*m.span("name"), name))
    # A name inside a longer one is not a mention of its own.
    hits = [h for h in hits if not any(
        o[0] <= h[0] and h[1] <= o[1] and o[1] - o[0] > h[1] - h[0] for o in hits)]

    def above(place: str) -> set[str]:
        seen: set[str] = set()
        while (place := parent.get(place)) and place not in seen:  # type: ignore[assignment]
            seen.add(place)
        return seen

    # "طريق المطار، أدرار": the wider place a mention lies in adds nothing.
    certain = {named[h[2]][0] for h in hits if len(named[h[2]]) == 1}
    wider = {a for c in certain for a in above(c)}
    for start, end, name in sorted(hits):
        ids = named[name]
        if wider & set(ids):
            continue
        yield _Mention("LOCATION", None, tuple({"location_id": i} for i in ids),
                       EXPLICIT if " " in name else WEAKER, start, end)


# --- settling -------------------------------------------------------------------------------

def _settle(mentions: list[_Mention], origin: list[int], order: dict) -> Proposal:
    """One proposal for one field: the value every mention admits, or none and
    every reading."""
    plain = next((m for m in mentions if len(m.readings) == 1), None)
    value, candidates, shown = None, [], mentions[0]
    if plain is not None and all(plain.readings[0] in m.readings for m in mentions):
        value, shown = plain.readings[0], plain
    else:
        candidates = list({repr(r): r for m in mentions for r in m.readings}.values())
        if shown.kind == "LOCATION":
            candidates.sort(key=lambda r: order[r["location_id"]])
    confidence = AMBIGUOUS if value is None else max(
        m.confidence for m in mentions if len(m.readings) == 1)
    return Proposal(shown.kind, shown.attribute_code, value, candidates, confidence,
                    origin[shown.start], origin[shown.end - 1] + 1)


def extract(text: str, locations: Iterable[LocationName] = ()) -> list[Proposal]:
    """At most one proposal for each field, in the order of the text."""
    folded, origin = fold(text)
    folded = _PHONE.sub(lambda m: "#" * len(m[0]), folded)
    locations = list(locations)
    # Candidates are listed from the wider place to the narrower.
    parent = {p.location_id: p.parent_id for p in locations}

    def depth(place: str) -> int:
        d, seen = 0, set()
        while (place := parent.get(place)) and place not in seen:  # type: ignore[assignment]
            seen.add(place)
            d += 1
        return d

    order = {i: (depth(i), i) for i in parent}
    fields: dict[tuple, list[_Mention]] = {}
    for rule in (_prices(folded), _areas(folded), _counts(folded), _papers(folded),
                 _states(folded), _places(folded, locations)):
        for m in rule:
            fields.setdefault((m.kind, m.attribute_code), []).append(m)
    found = [_settle(sorted(ms, key=lambda m: (m.start, m.end)), origin, order)
             for ms in fields.values()]
    return sorted(found, key=lambda p: (p.span_start, p.span_end, p.kind, p.attribute_code or ""))
