"""What people's words mean, for discovery: a closed list of concepts.

Ref: `docs/gate/SLICE_9_PLAN.md` §11.4; Developer Reference Spec v0.1 §12.3
("rules constrain; semantics discover"), §26 (I).

**Pure**, and folded as `extract` folds. `read` gives the concepts a text
names, in Arabic, dialect or French: «بجانب المسجد» and "près de la mosquée"
are the same one. `alike` says whether two place details are written alike.

A concept is a pointer for a person, never a fact: nothing here is stored,
claimed or matched on. A change to any rule below is a new `VERSION`.
"""
from __future__ import annotations

import re

from .extract import _CLAUSE, _p, fold

VERSION = "concepts-1.0.0"

_NEAR = (r"(?<!\w)و?(?:غير بعيد[ةا]? عن|(?:pas|non) loin|(?:ال)?قريب[ةا]?|(?:ب)?(?:ال)?قرب|بجانب|بجوار|بمحاذاة|جنب|حدا|قدام|أمام|مقابل|قبالة"
         r"|pres|proche|a proximite|a cote|en face|a deux pas)(?!\w)")
#: The little words between «قريب» and the place.
_LINK = (r"(?:(?:من|لـ?|إلى|كل|جميع|كافة|عدة|de|du|des|la|le|les|un|une|toute?s?|tous)\s+"
         r"|(?:d|l)'\s?)")
#: A denial, or a distance: the concept named right after it is not there.
_NO = (r"(?<!\w)(?:و)?(?:بدون|بلا|من دون|دون|ليس(?:ت)?(?: فيه| فيها| به| بها)?|لا يوجد(?: فيه| به)?"
       r"|لا توجد(?: فيه| به)?|غير(?! (?:موجود|متوفر|واصل|موصول))|ما ?عندوش|ما ?عندهاش|ما ?فيهاش|ما ?فيهش|ما ?كاش|ماكانش|نصف"
       r"|(?:ال)?بعيد[ةا]? عن|sans|pas|aucune?|non|loin|semi)(?!\w)[\s-]*")
_NOT_THERE = _p(r"\s{0,3}(?:غير (?:موجود|متوفر|واصل|موصول)|مقطوع|ماكانش|ما ?كاش|non disponible"
                r"|indisponible)")

#: Named only when something is near them.
_PLACES: dict[str, str] = {
    "NEAR_MOSQUE": r"مسجد|جامع|mosquees?",
    "NEAR_SCHOOL": r"مدرسة|مدارس|ابتدائية|متوسطة|ثانوية|إكمالية|جامعة|روضة|ecoles?|lycee|college"
                   r"|cem|universite|creche",
    "NEAR_MARKET": r"سوق|أسواق|سوبيرات|سوبر ?ماركت|مركز (?:ال)?تجاري|marche|superette|supermarche"
                   r"|centre commercial",
    "NEAR_HOSPITAL": r"مستشفى|عيادة|مصحة|مستوصف|hopital|clinique|polyclinique|dispensaire",
    "NEAR_TRANSPORT": r"محطة (?:ال)?(?:حافلات|نقل|مسافرين|قطار|طاكسي)|موقف (?:ال)?حافلات"
                      r"|gare(?: routiere)?|arret (?:de |du )?bus|station (?:de )?(?:bus|taxis?)",
    "NEAR_SERVICES": r"مرافق|خدمات|commodites|services",
}
#: Named of the property itself, or of where it stands.
_FEATURES: dict[str, str] = {
    "MAIN_ROAD": r"(?:طريق|شارع) (?:ال)?(?:رئيسي|وطني)|(?:route|rue) (?:principale|nationale)"
                 r"|boulevard",
    #: «حي الهادي» is a name; «الحي الهادئ» is not.
    "QUIET": r"(?:حي|مكان|منطقة|موقع|شارع|جوار|محيط|إقامة) هادئة?"
             r"|(?<=ال)(?:حي|مكان|منطقة|موقع|شارع|جوار|محيط|إقامة) الهادئة?|(?:quartier |endroit |zone |rue |coin )?calme",
    "TWO_FACADES": r"واجهتين|واجهتان|2 واجهات|زوج واجهات|(?:double|deux|2) facades?",
    "GARAGE": r"قراج|ڨراج|كراج|كاراج|جراج|garages?",
    "GARDEN": r"حديقة(?! (?:ال)?(?:عمومية|عامة|حيوانات|تسلية))|jardins?(?! (?:public|d'))",
    "COURTYARD": r"وسط (?:ال)?دار|فناء|cour(?! (?:d'|supreme))|patio",
    "TERRACE": r"سطح|terrasses?",
    "ELEVATOR": r"مصعد|أسانسور|ascenseurs?",
    "WELL": r"بئر(?: (?:ال)?(?:ماء|ارتوازي|تقليدي|خاص)|(?=\s*(?:$|[،,;؛.\n]|و)))|puits",
    "WATER": r"(?<!بئر )ماء|eau",
    "ELECTRICITY": r"كهرباء|electricite",
    "GAS": r"غاز|gaz",
    "SEPARATE_ENTRANCE": r"مدخل(?:ه|ها)? (?:ال)?(?:مستقل|منفصل|خاص|فردي)"
                         r"|entree (?:independante|individuelle|privee|separee)",
    "AIR_CONDITIONING": r"مكيف(?:ة|ات)?|تكييف|climatise[es]{0,2}|climatisations?|climatiseurs?|clim",
    "FURNISHED": r"مفروش[ةا]?|مؤثث[ةا]?|meublee?",
    "GATED": r"إقامة (?:ال)?(?:محروسة|مغلقة|مسيجة)"
             r"|residence (?:gardee|fermee|securisee|cloturee)",
    "PARKING": r"موقف (?:ال)?سيارات|باركينغ|باركينج|parkings?",
}
CODES = sorted({**_PLACES, **_FEATURES})


def _named(pattern: str) -> re.Pattern:
    # "chauffe-eau" and "château d'eau" are no water in the house.
    return _p(rf"(?<!\w)(?<!\w-)(?<!d')(?P<and>و)?(?:ب|ل|ف)?(?:ال|لل)?(?:{pattern})(?!\w)")


_READ = {code: _named(pattern) for code, pattern in {**_PLACES, **_FEATURES}.items()}
_AND = _p(rf"(?:^|\s)(?:و|et|ni)\s+{_LINK}{{0,3}}$")
_JOINT = _p(r"\s+(?:و\s*|et\s+|ni\s+)")
_LINKS = _p(rf"(?:^|(?<=\s)){_LINK}")
_NEAR_WORD, _NO_WORD = (_p(rf"{word}\s*{_LINK}{{0,3}}") for word in (_NEAR, _NO))


def _reached(word: re.Pattern, before: str, joined: bool, longest: int) -> re.Match | None:
    """The word that `before` ends with, or that begins a list the concept ends:
    «بدون ماء وكهرباء وغاز» denies the three. An item of the list is `longest`
    words at most, so «بدون وسيط فيها ماء وغاز» denies neither."""
    last = _AND.sub("", before)
    for m in word.finditer(before):
        if not before[m.end():].strip():
            if joined:
                continue  # «الغاز ماكانش والماء موجود»: the denial was of what came before
            return m
        items = _JOINT.split(last[m.end():].strip()) if joined else []
        if items and all(1 <= len(_LINKS.sub("", i).split()) <= longest for i in items):
            return m
    return None


def _mentions(folded: str) -> list[tuple[str, int, int]]:
    found = []
    for code, pattern in _READ.items():
        for m in pattern.finditer(folded):
            before = _CLAUSE.split(folded[max(0, m.start() - 80):m.start()])[-1]
            joined = bool(m["and"] or _AND.search(before))
            near = _reached(_NEAR_WORD, before, joined, 2)
            if (near is None) == (code in _PLACES):
                continue  # a place with nothing near it, or a garden across the street
            start = m.start()
            if near is not None:
                start -= len(before) - near.start()
                before = before[:near.start()]
                joined = False
            if _reached(_NO_WORD, before, joined, 1) or _NOT_THERE.match(folded, m.end()):
                continue
            found.append((code, start, m.end()))
    return found


def read(text: str) -> list[str]:
    """The concepts the text names, by code."""
    return sorted({code for code, _, _ in _mentions(fold(text)[0])})


# --- place details ----------------------------------------------------------------

#: Words any place detail may hold: they tell no two places apart.
_COMMON = {fold(w)[0] for w in (
    "حي", "شارع", "ولاية", "بلدية", "دائرة", "مدينة", "منطقة", "رقم", "في", "من", "على", "مع",
    "فيها", "فيه", "بها", "به", "بدون", "cite", "quartier", "rue", "wilaya", "commune", "ville",
    "lot", "de", "du", "des", "la", "le", "les", "d", "l", "a", "avec", "sans", "et", "n")}


def _clauses(detail: str) -> list[frozenset[str]]:
    folded = fold(detail)[0]
    for _, start, end in _mentions(folded):
        folded = folded[:start] + "،" * (end - start) + folded[end:]
    out = []
    for clause in _CLAUSE.split(folded):
        words = (w.removeprefix("ال") if len(w) > 4 else w for w in re.findall(r"\w+", clause))
        out.append(frozenset(w for w in words if w not in _COMMON))
    return [c for c in out if c]


def alike(a: str | None, b: str | None) -> bool:
    """The two details name the same words, or one names, in one breath, two
    words or more that the other names in one breath. One common word is not
    enough: «المطار» is no «طريق المطار أدرار»."""
    one, other = _clauses(a or ""), _clauses(b or "")
    if not one or not other:
        return False
    if frozenset().union(*one) == frozenset().union(*other):
        return True
    return any(len(x & y) >= 2 and (x <= y or y <= x) for x in one for y in other)
