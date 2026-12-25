"""Slice 8 step 6 (Q-C3), exact parsing on the four `JsonInteger` routes:
which test refuses which weakening.

    .venv/bin/python db/dev/mutate_slice8_step6.py [X1 X2 ...] > /outside/the/tree.txt

Against `tests/test_slice8_step6.py`. Each mutation weakens ONE rule step 6
adds, in the file that carries it:
- X1-X4: one route parsed as FastAPI parsed it, its numbers through floats
  (`POST /requests`, `PATCH /requests/{id}`, `POST /properties/{id}/offers`,
  `PATCH /offers/{id}`);
- X5-X6: the body model applied later than FastAPI applied it: after the
  role (`POST /properties/{id}/offers`), after the version (`PATCH
  /requests/{id}`);
- X7: `POST /requests`'s fingerprint dumped in JSON mode, a criterion's
  number made a string;
- X8-X11: FastAPI's rule for the body (`exact_json`): any `Content-Type`
  parsed; a body not declared JSON handed on to the route unparsed;
  `application/*+json` not parsed; any `application/*` parsed;
- X12-X14: the numbers no column holds: an exponent `Decimal` cannot build
  escaping as an exception; the bound before the decimal point; the bound
  after it.

**Before record:** `evidence/SLICE8-STEP6-BEFORE.txt`, the same test file at
the base, twice: the pinned tests pass, the Q-C3 tests fail by an
assertion.

**Not mutated, with the reason:**
- `parse_exact` and `validated` themselves: P2's, mutated there
  (`evidence/PREP-NUMBERS-MUTATIONS*.txt`);
- the exact jsonb writer of a criterion: step 3's
  (`evidence/SLICE8-STEP3-MUTATIONS*.txt`).

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

REQUESTS = "src/turab/api/routes/requests.py"
OFFERS = "src/turab/api/routes/offers.py"
EXACT = "src/turab/api/exact_json.py"
TYPES = "src/turab/api/json_types.py"
TESTS = "tests/test_slice8_step6.py"

FLOATS = '__import__("json").loads(__import__("json").dumps(raw, default=float))'

MUTATIONS = [
 # --- X1-X4: one route through floats ---------------------------------------------------
 ("X1 POST /requests through floats", REQUESTS,
  "    body = validated(RequestCreate, raw)\n",
  f"    body = validated(RequestCreate, {FLOATS})\n"),
 ("X2 PATCH /requests through floats", REQUESTS,
  "    body = validated(RequestPatch, raw)\n",
  f"    body = validated(RequestPatch, {FLOATS})\n"),
 ("X3 POST offers through floats", OFFERS,
  "    body = validated(OfferCreate, raw)\n",
  f"    body = validated(OfferCreate, {FLOATS})\n"),
 ("X4 PATCH offers through floats", OFFERS,
  "    body = validated(OfferPatch, raw)\n",
  f"    body = validated(OfferPatch, {FLOATS})\n"),
 # --- X5-X6: the model applied later than FastAPI did -----------------------------------
 ("X5 the offer's model after the role", OFFERS,
  '    body = validated(OfferCreate, raw)\n'
  '    decision = command.authorize("postPropertiesPropertyIdOffers")\n'
  '    if not decision.allowed:\n'
  '        return for_denial(decision.reason, trace_id_of(request),\n'
  '                          customer_scoped=False, detail=decision.detail)\n',
  '    decision = command.authorize("postPropertiesPropertyIdOffers")\n'
  '    if not decision.allowed:\n'
  '        return for_denial(decision.reason, trace_id_of(request),\n'
  '                          customer_scoped=False, detail=decision.detail)\n'
  '    body = validated(OfferCreate, raw)\n'),
 ("X6 the request patch's model after the version", REQUESTS,
  '    body = validated(RequestPatch, raw)\n    decision = command.authorize("patchRequestsRequestId")\n    if not decision.allowed:\n        return for_denial(decision.reason, trace_id_of(request),\n                          customer_scoped=False, detail=decision.detail)\n    scope = command.authorize_request_scope(request_id)\n    if not scope.allowed:\n        return for_denial(scope.reason, trace_id_of(request),\n                          customer_scoped=False, detail=scope.detail)\n    try:\n        expected = parse_if_match(if_match_version)\n    except IfMatchRequired:\n        return coded(ProblemCode.IF_MATCH_REQUIRED, trace_id_of(request))\n    except Exception:\n        return coded(ProblemCode.VALIDATION_FAILED, trace_id_of(request),\n                     f"{HEADER} must be the integer version last read.")\n\n',
  '    decision = command.authorize("patchRequestsRequestId")\n    if not decision.allowed:\n        return for_denial(decision.reason, trace_id_of(request),\n                          customer_scoped=False, detail=decision.detail)\n    scope = command.authorize_request_scope(request_id)\n    if not scope.allowed:\n        return for_denial(scope.reason, trace_id_of(request),\n                          customer_scoped=False, detail=scope.detail)\n    try:\n        expected = parse_if_match(if_match_version)\n    except IfMatchRequired:\n        return coded(ProblemCode.IF_MATCH_REQUIRED, trace_id_of(request))\n    except Exception:\n        return coded(ProblemCode.VALIDATION_FAILED, trace_id_of(request),\n                     f"{HEADER} must be the integer version last read.")\n    body = validated(RequestPatch, raw)\n\n'),
 # --- X7: the fingerprint -------------------------------------------------------------
 ("X7 POST /requests fingerprinted in JSON mode", REQUESTS,
  '"postRequests", "POST /requests",\n                body.model_dump(), handler, 201,\n',
  '"postRequests", "POST /requests",\n                body.model_dump(mode="json"), handler, 201,\n'),
 # --- X8-X11: FastAPI's rule for the body ---------------------------------------------
 ("X8 any Content-Type parsed", EXACT,
  '        if not declared_json(request.headers.get("content-type")):\n', "        if False:\n"),
 ("X9 a body not declared JSON handed on unparsed", EXACT,
  '            raise BodyNotParsed(422, "the body is not declared JSON")\n',
  "            return raw\n"),
 ("X10 application/*+json not parsed", EXACT,
  '    return subtype == "json" or subtype.endswith("+json")\n',
  '    return subtype == "json"\n'),
 ("X11 any application/* parsed", EXACT,
  '    return subtype == "json" or subtype.endswith("+json")\n', "    return True\n"),
 # --- X12-X14: the numbers no column holds ----------------------------------------------
 ("X12 an exponent no Decimal holds unclassified", EXACT,
  "    except decimal.InvalidOperation:\n", "    except ZeroDivisionError:\n"),
 ("X13 no bound before the decimal point", TYPES,
  "if (math.isinf(float(item))\n", "if (False\n"),
 ("X14 no bound after the decimal point", TYPES,
  "or item.as_tuple().exponent < -NUMERIC_MAX_SCALE):", "or False):"),
]


def _check_anchors() -> None:
    """Each anchor must name ONE site in its file: the runner replaces every
    occurrence, and a second site would weaken two rules under one name. Each
    mutation has its own label. Run before a run, never on import."""
    for name, rel, old, new in MUTATIONS:
        source = (ROOT / rel).read_text()
        assert source.count(old) == 1, (name, source.count(old))
        assert old != new, name
    labels = [m[0].split()[0] for m in MUTATIONS]
    assert len(set(labels)) == len(labels)


if __name__ == "__main__":
    _check_anchors()
    run("TURAB — Slice 8 step 6 (Q-C3): exact parsing on the JsonInteger routes",
        TESTS, MUTATIONS, sys.argv[1:])
