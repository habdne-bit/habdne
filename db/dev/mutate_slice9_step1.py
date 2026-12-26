"""Slice 9 step 1: which test refuses which weakening of the extractor and
of the proposal service.

    .venv/bin/python db/dev/mutate_slice9_step1.py [E1 S5 ...] > /outside/the/tree.txt

- E*: `assistance/extract.py` (plan §5.2), one rule each;
- S*: `services/ai_proposals.py` (plan §5.1, §5.3).

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

EXT = "src/turab/assistance/extract.py"
SVC = "src/turab/services/ai_proposals.py"
TESTS = "tests/test_slice9_step1.py"

MUTATIONS = [
 # --- E: folding and numbers ---------------------------------------------------------
 ("E1 diacritics kept", EXT, 'in ("Mn", "Cf")', 'in ("Cf",)'),
 ("E2 tatweel kept", EXT, " or c == _TATWEEL", ""),
 ("E3 Arabic-Indic digits not read", EXT, "            if c.isdecimal():\n", "            if False:\n"),
 ("E4 the span counted in the folded text", EXT,
  "origin[shown.start], origin[shown.end - 1] + 1)", "shown.start, shown.end)"),
 ("E5 phone numbers not blanked", EXT,
  '    folded = _PHONE.sub(lambda m: "#" * len(m[0]), folded)\n', ""),
 ("E6 a landline is not a phone number", EXT, r"|[2-4](?:[ .\-/]?\d){7})(?!\d)", r")(?!\d)"),
 ("E7 the international form is not a phone number", EXT,
  r'(?:(?:\+|(?<!\d)00) ?213[ .\-/]?(?:\(0\) ?|0)?|(?<![\w.,])0)', r'(?:(?<![\w.,])0)'),
 # --- E: prices ------------------------------------------------------------------------
 ("E8 a price without its unit read as centimes", EXT,
  'else (1,) if m["d"] else (100, 1)', 'else (1,) if m["d"] else (100,)'),
 ("E9 centimes read as dinars", EXT, '(100,) if m["c"]', '(1,) if m["c"]'),
 ("E10 a rent read as a price", EXT,
  "    if _RENT.search(folded):\n        return  # SALE only: a rent is not a price\n", ""),
 ("E11 a price per metre read as the price (after)", EXT,
  "_PER_METRE.match(folded, m.end()) or ", ""),
 ("E12 a price per metre read as the price (before)", EXT,
  " or _METRE_BEFORE.search(before))", ")"),
 ("E13 a fraction of a dinar cut away", EXT,
  "whole > 0 and whole == whole.to_integral_value()", "whole > 0"),
 ("E14 a corrected price no column holds", SVC, "0 < given <= BIGINT_MAX", "0 < given"),
 ("E15 «4 200 مليون» read one way", EXT,
  "                amounts.insert(0, joined * scale + rest)", "                pass"),
 ("E16 «2 مليار و500» read one way", EXT,
  '        if m["tail"] and m["e9"]:', "        if False:"),
 ("E17 «1.200 مليون» read one way", EXT,
  '        if m["e6"] and m["n"] and (whole', "        if False and (whole"),
 ("E18 an unknown number in words read as one", EXT, " and _ONE.search(before)", ""),
 ("E19 «مئة و خمسة» read as five", EXT, "                continue  # «مئة", "                pass  # «مئة"),
 ("E20 a plural with no number read as one", EXT,
  ' and not m[0].startswith(\n                ("ملا", "millions", "milliards"))', ""),
 ("E21 half left out", EXT, 'scale / 2 if m["half"]', 'Decimal(0) if m["half"]'),
 ("E22 the second scale left out", EXT,
  '_decimal(m["m"]) * (10**6 if m["f6"] else 10**3)', 'Decimal(0)'),
 ("E23 a part of a scaled price read again", EXT,
  "                m.start() < end and start < m.end() for start, end in taken):",
  "                False for start, end in taken):"),
 # --- E: areas ----------------------------------------------------------------------------
 ("E24 a bare metre is always an area", EXT,
  "            if not _AREA_WORD.search(before) or _DISTANCE.match(folded, m.end()):\n"
  "                continue\n", ""),
 ("E25 a hectare read as a square metre", EXT, '10_000 if m["ha"] else 1', "1"),
 ("E26 the built area not told apart", EXT, '("BUILT_AREA" if built else', '("AREA" if built else'),
 ("E27 the land area not told apart", EXT, '"LAND_AREA" if (m["ha"]', '"AREA" if (m["ha"]'),
 ("E28 an area no column holds", EXT, "0 < area <= AREA_MAX or", "0 < area or"),
 ("E29 «1.200 م2» read as one metre and a fifth", EXT,
  'amounts = [whole if whole is not None else _decimal(m["n"])]', 'amounts = [_decimal(m["n"])]'),
 ("E30 «4 200 م2» read one way", EXT,
  '            amounts.insert(0, Decimal(m["lead"] + m["n"]))', "            pass"),
 ("E31 the words of the mention before count", EXT,
  "        before = _CLAUSE.split(folded[max(0, m.start() - 25):m.start()])[-1]\n",
  "        before = folded[max(0, m.start() - 25):m.start()]\n"),
 # --- E: counts, documents, rights ----------------------------------------------------------
 ("E32 R+2 read as two floors", EXT, 'int(g["above"]) + 1', 'int(g["above"])'),
 ("E33 bedrooms read as rooms", EXT, 'غرف(?!\\w)(?! نوم| للنوم)', 'غرف(?!\\w)'),
 ("E34 F3 read as bedrooms", EXT,
  '("ROOMS", _p(rf"{_B}[ft]\\s?', '("BEDROOMS", _p(rf"{_B}[ft]\\s?'),
 ("E35 «بوثائق» read as the land book (§9.3)", EXT, '("UNSPECIFIED_DOCUMENT",)', '("LAND_BOOK",)'),
 ("E36 «بالوثائق» blurs the document it names", EXT, "    if not named:\n", "    if True:\n"),
 ("E37 a negation before the document ignored", EXT,
  "    return bool(_NOT_BEFORE.search(folded[max(0, m.start() - 25):m.start()])\n                or ",
  "    return bool("),
 ("E38 a negation after the document ignored", EXT,
  "\n                or _NOT_AFTER.match(folded, m.end()))", ")"),
 ("E39 a document in process read as held", EXT,
  "            if (_IN_PROCESS_AFTER.match(folded, m.end())\n                    or ",
  "            if ("),
 ("E40 the concession deed says the right too (§9.3)", EXT, "(?<!عقد )(?<!عقد ال){_AL}امتياز", "{_AL}امتياز"),
 ("E41 the possession certificate says the right too", EXT,
  "(?<!شهادة )(?<!شهادة ال){_AL}حيازة", "{_AL}حيازة"),
 # --- E: places and settling -------------------------------------------------------------------
 ("E42 a bare name shared by two places settled (§9.1)", EXT,
  '        for name in {whole, _PLACE_KIND.sub("", whole)} - {""}:', '        for name in {whole}:'),
 ("E43 the wider place kept beside the narrower", EXT,
  "        if wider & set(ids):\n            continue\n", ""),
 ("E44 a name inside a longer one counted", EXT,
  "    hits = [h for h in hits if not any(\n        o[0]", "    hits = [h for h in hits if not any(\n        False and o[0]"),
 ("E45 a one-word place name as sure as a full one", EXT,
  'EXPLICIT if " " in name else WEAKER', "EXPLICIT"),
 ("E46 a contradicting mention ignored", EXT,
  " and all(plain.readings[0] in m.readings for m in mentions)", ""),
 ("E47 a plain mention does not settle an open one", EXT,
  "plain.readings[0] in m.readings for m", "m.readings == plain.readings for m"),
 ("E48 an ambiguous proposal as sure as a plain one", EXT,
  "confidence = AMBIGUOUS if value is None else max(", "confidence = EXPLICIT if value is None else max("),
 # --- S: the service ------------------------------------------------------------------------------
 ("S1 an inactive place proposed", SVC, "\n                    WHERE l.active_for_selection", ""),
 ("S2 an unconfirmed alias used", SVC, "\n                                            AND a.is_confirmed", ""),
 ("S3 an attribute that does not apply stored", SVC,
  "        if found.kind == \"ATTRIBUTE\" and not _registered(session, subject[\"property_type\"], found):\n"
  "            continue\n", ""),
 ("S4 a blank text read", SVC, "if words is None or not words.strip():", "if words is None:"),
 ("S5 the length not bounded", SVC, "    if len(words) > MAX_TEXT:\n", "    if False:\n"),
 ("S6 the lock on the proposal not taken", SVC, "WHERE proposal_id = :q FOR UPDATE", "WHERE proposal_id = :q"),
 ("S7 a second decision reaches the claim", SVC,
  '                       {"q": proposal_id}).first() is not None:\n',
  '                       {"q": proposal_id}).first() is not None and False:\n'),
 ("S8 an ambiguous proposal reaches the claim", SVC,
  '    if decision == "APPROVED" and row["value"] is None:\n', "    if False:\n"),
 ("S9 a price writes a claim", SVC,
  '    if row["kind"] == "ATTRIBUTE" and decision != "REJECTED":\n', '    if decision != "REJECTED":\n'),
 ("S10 a rejection writes a claim", SVC,
  '    if row["kind"] == "ATTRIBUTE" and decision != "REJECTED":\n', '    if row["kind"] == "ATTRIBUTE":\n'),
 ("S11 a corrected claim signed by the extractor", SVC,
  'trace = {} if decision == "CORRECTED" else {', "trace = {"),
 ("S12 the claim holds the proposed value, not the corrected one", SVC,
  'claimed_value=corrected_value if decision == "CORRECTED" else row["value"]', 'claimed_value=row["value"]'),
 ("S13 the claim without the observation's source", SVC, "            source_id=source_id, observation_id", "            observation_id"),
 ("S14 the claim without the observation's time", SVC, ", observed_at=observed_at,", ","),
 ("S15 a reason of any category", SVC, "AND category = 'AI_PROPOSAL' ", ""),
 ("S16 a rejection without a reason reaches the database", SVC,
  '    if (reason_code is not None) != (decision != "APPROVED"):\n', "    if False:\n"),
 ("S17 a corrected value on any decision", SVC,
  '    if (corrected_value is not None) != (decision == "CORRECTED"):\n', "    if False:\n"),
 ("S18 a corrected location that does not exist", SVC,
  '{"l": place}).first() is None:', '{"l": place}).first() is None and False:'),
 ("S19 a corrected location that is inactive", SVC,
  '                                "AND active_for_selection")', '                                "")'),
 ("S20 a corrected price of a fraction", SVC, "type(given) is not int or", "type(given) not in (int, float) or"),
 ("S21 more than its field in a corrected value", SVC, "set(value) != {field}", "field not in value"),
 ("S22 the words shown past the end of the text", SVC,
  'if words is not None and row["span_end"] <= len(words) else None', "if words is not None else None"),
 ("S23 a price compared", SVC, 'if row["value"] is None or row["kind"] == "PRICE":', 'if row["value"] is None:'),
 ("S24 a difference reported as the same", SVC, '"SAME" if proposed in held else "DIFFERENT"', '"SAME"'),
]


def _check_anchors() -> None:
    """Each anchor names ONE site and each mutation has its own label."""
    for name, rel, old, _new in MUTATIONS:
        assert (ROOT / rel).read_text().count(old) == 1, (name, (ROOT / rel).read_text().count(old))
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB — Slice 9 step 1: which test refuses which weakening of the extractor and the service",
        TESTS, MUTATIONS, sys.argv[1:])
