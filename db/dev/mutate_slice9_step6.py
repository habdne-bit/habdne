"""Slice 9 step 6: which test refuses which weakening of discovery, of a
thread's summary and of the provider layer.

    .venv/bin/python db/dev/mutate_slice9_step6.py [D1 P3 ...] > /outside/the/tree.txt

- V*: `assistance/concepts.py`, the vocabulary;
- D*: `services/discovery.py`;
- T*: `services/thread_summary.py`, and T1 and T2 `services/retention.py` (J03);
- R*: the two routes and their access;
- P*: `assistance/provider.py` and its place in `services/ai_proposals.py`.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

VOC = "src/turab/assistance/concepts.py"
DIS = "src/turab/services/discovery.py"
SUM = "src/turab/services/thread_summary.py"
RET = "src/turab/services/retention.py"
ACC = "src/turab/services/access.py"
ROUTE = "src/turab/api/routes/ai_assistance.py"
PRO = "src/turab/assistance/provider.py"
SVC = "src/turab/services/ai_proposals.py"
ADD = "docs/contract/addenda/ADD-SLICE9-B_deferred_rows.yaml"
TESTS = "tests/test_slice9_step6.py"

MUTATIONS = [
 # --- V: the vocabulary -------------------------------------------------------------------
 ("V1 a place named with nothing near it", VOC,
  "if (near is None) == (code in _PLACES):", "if near is not None and code not in _PLACES:"),
 ("V2 a garden across the street is the property's", VOC,
  "if (near is None) == (code in _PLACES):", "if near is None and code in _PLACES:"),
 ("V3 a denial not seen", VOC, "if _reached(_NO_WORD, before, joined, 1) or", "if"),
 ("V4 a denial after the word not seen", VOC, " or _NOT_THERE.match(folded, m.end()):", ":"),
 ("V5 a denial reaches the whole clause", VOC,
  "for i in items):\n            return m", "for i in items) or joined:\n            return m"),
 ("V6 a list ends at its first word", VOC,
  "if joined else []", "if False else []"),
 ("V7 what came before a denial denies what follows", VOC,
  "            if joined:\n                continue", "            if False:\n                continue"),
 ("V8 one common word is enough for a place", VOC, "len(x & y) >= 2 and", "x & y and"),
 ("V9 common words tell places apart", VOC, "if w not in _COMMON", "if w"),
 ("V10 a concept in common makes places alike", VOC,
  "        folded = folded[:start] + \"،\" * (end - start) + folded[end:]\n", "        pass\n"),
 ("V11 «حي الهادي» is quiet", VOC, "|إقامة) هادئة?\"", "|إقامة) (?:ال)?هادئة?\""),
 # --- D: discovery --------------------------------------------------------------------------
 ("D1 a property that fails a REQUIRED criterion shown", DIS,
  'if gate.hard_gate_status != "FAIL":', "if True:"),
 ("D2 only those that pass every criterion", DIS,
  'if gate.hard_gate_status != "FAIL":', 'if gate.hard_gate_status == "PASS":'),
 ("D3 more than twenty", DIS, "LIMIT = 20", "LIMIT = 21"),
 ("D4 a failing property takes a place", DIS,
  "    for candidate, shared, similar in alike:", "    for candidate, shared, similar in alike[:LIMIT]:"),
 ("D5 any claim, whatever its status", DIS, "AND c.status = 'ACTIVE'", ""),
 ("D6 a claim whose time ended", DIS,
  "AND (c.valid_to IS NULL OR c.valid_to > now())", ""),
 ("D7 a claim whose time has not come", DIS,
  "AND (c.valid_from IS NULL OR c.valid_from <= now())", ""),
 ("D8 the text of a proposal speaks for the property", DIS,
  "SELECT c.observation_id FROM turab.claims c",
  "SELECT q.observation_id FROM turab.ai_proposals q WHERE q.property_id = p.property_id\n"
  "                              UNION SELECT c.observation_id FROM turab.claims c"),
 ("D9 the free criteria not read", DIS, 'return "\\n".join([place or "", *free])',
  'return place or ""'),
 ("D10 every criterion read as words", DIS,
  '            if c["criterion_code"] == "CUSTOM_ATTRIBUTE" or c["operator"] == "TEXT_SEMANTIC"\n',
  ""),
 ("D11 what it has and nobody asked for", DIS,
  "sorted(set(wanted) & set(concepts.read(", "sorted(set(concepts.CODES) & set(concepts.read("),
 ("D12 the least in common first", DIS, "key=lambda a: (-len(a[1])", "key=lambda a: (len(a[1])"),
 ("D13 a property with nothing in common shown", DIS, "if shared or similar:", "if True:"),
 ("D14 a similar place alone not shown", DIS, "if shared or similar:", "if shared:"),
 # --- T: the summary -------------------------------------------------------------------------
 ("T1 a body read without a consent", RET, "AND {COVERED})", ")"),
 ("T2 a body not marked archived read", RET,
  "COALESCE((m.metadata->>'content_archived')::boolean, false)", "true"),
 ("T3 no consent answered as nothing said", SUM, '"NO_CONSENT" if consent is None else ', ""),
 ("T4 the opportunity's records left out", SUM,
  "WHERE thread_id = :t OR (thread_id IS NULL AND opportunity_id = :o\n"
  "                                          AND party_id = :party)",
  "WHERE thread_id = :t OR (false AND opportunity_id = :o\n"
  "                                          AND party_id = :party)"),
 ("T5 the buyer's records on the seller's thread", SUM, "AND party_id = :party)",
  "AND (party_id = :party OR true))"),
 ("T6 an internal note awaits a reply", SUM, 'if m["direction"] != "INTERNAL"]', "]"),
 ("T7 the first outcome instead of the last", SUM, "outcomes[-1] if", "outcomes[0] if"),
 ("T8 any record is a call", SUM, 'if r["type"] == "CALL"]', "]"),
 ("T9 said twice, given twice", SUM, "            key = _json(said)\n",
  "            key = _json({**said, 'at': str(origin_id)})\n"),
 ("T10 given from where it was said first", SUM, "            facts.pop(key, None)\n",
  "            if key in facts:\n                continue\n"),
 ("T11 notes before messages, whatever the time", SUM,
  "sorted([*bodies, *notes], key=lambda t: t[0])", "[*notes, *bodies]"),
 # --- R: the routes ---------------------------------------------------------------------------
 ("R1 discovery while switched off", ROUTE,
  "access.authorize_operation(DISCOVERY))\n               or _switched_off(request))",
  "access.authorize_operation(DISCOVERY)))"),
 ("R2 a summary while switched off", ROUTE,
  "access.authorize_operation(SUMMARY))\n               or _switched_off(request))",
  "access.authorize_operation(SUMMARY)))"),
 ("R3 the read of a thread not recorded", ACC,
  "        return self._recorded(said is not None, THREAD_KIND, thread_id, operation_id,\n"
  "                              \"not an available thread\") or said",
  "        return said or AccessDenied(DenyReason.OBJECT_NOT_AUTHORIZED, "
  "\"not an available thread\")"),
 ("R4 a REVIEWER reads a thread's facts", ADD,
  "      x-roles: [ADMIN, OPERATOR]\n      x-authorization: >-\n        Staff-only, REVIEWER",
  "      x-roles: [ADMIN, OPERATOR, REVIEWER]\n      x-authorization: >-\n        Staff-only, REVIEWER"),
 # --- P: the provider layer ----------------------------------------------------------------------
 ("P1 an unknown name read by the rules", PRO, "        raise NotConnected()", "        return None"),
 ("P2 an empty name is the rules", PRO, "if name is None or name == RULES:",
  "if not name or name == RULES:"),
 ("P3 the text handed over as it is", PRO, "masked(text), timeout", "text, timeout"),
 ("P4 an address not masked", PRO,
  "    hidden += [m.span() for m in _EMAIL.finditer(text)]\n", ""),
 ("P5 a number abroad not masked", PRO, "(rules._PHONE, _ABROAD)", "(rules._PHONE,)"),
 ("P6 a quote that is not there", PRO, "if not quote or start < 0 or", "if not quote or"),
 ("P7 an empty quote", PRO, "if not quote or start < 0 or", "if start < 0 or"),
 ("P8 a rent is a price", PRO, ' or (item["kind"] == "PRICE" and rent)', ""),
 ("P9 a model overrules the rules on what they read", PRO,
  "if field in ours(quote) or (known is not None and known.value is None):",
  "if known is not None and known.value is None:"),
 ("P10 a model settles what the rules find ambiguous", PRO,
  "if field in ours(quote) or (known is not None and known.value is None):",
  "if field in ours(quote):"),
 ("P11 a denial outside the quote forgotten", PRO,
  "            if known is not None:\n                settled[field] = known\n",
  "            settled[field] = known or ours(quote)[field]\n"),
 ("P12 the rules' other reading forgotten", PRO,
  "        if known is not None:\n            said[field].append", "        if False:\n            said[field].append"),
 ("P13 an option outside the registry", PRO,
  "isinstance(value, str) and value in options)", "isinstance(value, str))"),
 ("P14 a number of any size or sign", PRO, "and 0 <= value <= rules.AREA_MAX", ""),
 ("P15 another key passed over", PRO, 'or set(body) != {"items"}:', 'or "items" not in body:'),
 ("P16 an item's other key passed over", PRO,
  '                <= {"kind", "attribute_code", "value", "quote", "confidence"}\n', "\n"),
 ("P17 an answer of any length", PRO, " or len(answer) > MAX_ANSWER:", ":"),
 ("P18 any number of items", PRO, " or len(items) > MAX_ITEMS:", ":"),
 ("P19 not JSON, taken", PRO, ", parse_constant=_constant)", ")"),
 ("P20 a nest too deep is a 500", PRO, "except (ValueError, RecursionError):", "except ValueError:"),
 ("P21 the transport's error let out", PRO,
  "    except Exception:  # whatever a transport raises, its message may hold a secret\n"
  "        raise Failed() from None\n",
  "    except TimeoutError:\n        raise Failed() from None\n"),
 ("P22 the model's version not in the trace's key", PRO,
  "self.provider, self.model,\n                         self.version))", "self.provider, self.model))"),
 ("P23 the rules in the place of a model that fails", SVC,
  "    except providers.Failed:\n        raise AssistanceError(\"AI_PROVIDER_FAILED\",\n"
  "                              \"the provider gave no answer that can be used\") from None\n",
  "    except providers.Failed:\n        return rules.extract(words, _locations(session)), {\n"
  "            \"provider\": rules.PROVIDER, \"model\": rules.MODEL,\n"
  "            \"model_version\": rules.MODEL_VERSION, \"parser\": rules.PARSER_VERSION}\n"),
 ("P24 an attribute that could hold words", SVC,
  "d.value_type IN ('ENUM', 'NUMBER', 'BOOLEAN')", "d.value_type <> 'JSON'"),
 ("P25 a price beyond the column", PRO, "0 < value <= AMOUNT_MAX", "0 < value"),
]


def _check_anchors() -> None:
    """Each anchor names ONE site and each mutation has its own label."""
    for name, rel, old, _new in MUTATIONS:
        assert (ROOT / rel).read_text().count(old) == 1, (name, (ROOT / rel).read_text().count(old))
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB — Slice 9 step 6: which test refuses which weakening of discovery, a thread's "
        "summary and the provider layer",
        TESTS, MUTATIONS, sys.argv[1:])
