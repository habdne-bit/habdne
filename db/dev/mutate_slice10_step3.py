"""Slice 10 step 3, the pilot report: which test refuses which weakened definition.

    .venv/bin/python db/dev/mutate_slice10_step3.py [C1 Q3 ...] > /outside/the/tree.txt

- C*: the common rules; Q*: quality; W*: work; V*: volume; O*: sources;
  A*: the operation.

See `mutation_runner.py`.
"""
import sys

from mutation_runner import ROOT, run

SVC = "src/turab/services/pilot_report.py"
API = "src/turab/api/routes/pilot.py"
ACC = "src/turab/services/access.py"
ADD = "docs/contract/addenda/ADD-SLICE10_pilot_report.yaml"
TESTS = "tests/test_slice10_step3.py"

MUTATIONS = [
 ("C1 a rate over nothing is 0", SVC, "rate = None if denominator == 0", "rate = Decimal(0) if denominator == 0"),
 ("C2 a median of nothing is 0", SVC, '"median_hours": None if median is None', '"median_hours": Decimal(0) if median is None'),
 ("C3 a rate cut, not rounded", SVC, 'Decimal("0.0001"), ROUND_HALF_UP)', 'Decimal("0.0001"), "ROUND_DOWN")'),
 ("C4 a row at `to` counts", SVC, "o.created_at >= w.start AND o.created_at < w.stop", "o.created_at >= w.start AND o.created_at <= w.stop"),
 ("C5 a row at `from` does not", SVC, "o.created_at >= w.start AND o.created_at < w.stop", "o.created_at > w.start AND o.created_at < w.stop"),
 ("C6 rent requests too", SVC, "SELECT * FROM turab.requests WHERE transaction_intent = 'BUY'", "SELECT * FROM turab.requests"),
 ("C7 a window in the future", SVC, 'if stop > row["as_of"]:', "if False:"),
 ("C8 an empty window", SVC, "if start >= stop:", "if start > stop:"),
 ("C9 volume first", SVC, '        "quality": {\n', '        "volume": None,\n        "quality": {\n'),
 ("C10 the horizon's rate over every start", SVC, 'due = "x.started_at <= w.as_of - w.horizon"', 'due = "x.started_at IS NOT NULL"'),
 ("C11 reached whenever is within the horizon", SVC, "{due} AND x.reached_at - x.started_at <= w.horizon", "{due} AND x.reached_at IS NOT NULL"),
 ("C12 waiting counted as ended", SVC, "WHERE x.reached_at IS NULL AND x.ended)", "WHERE x.reached_at IS NULL)"),
 ("C13 the mean for the median", SVC, "percentile_cont(0.5) WITHIN GROUP (\n            ORDER BY extract(epoch FROM x.reached_at - x.started_at))", "avg(\n            extract(epoch FROM x.reached_at - x.started_at))"),
 ("C14 waiting until now moves the median", SVC, "ORDER BY extract(epoch FROM x.reached_at - x.started_at))", "ORDER BY extract(epoch FROM coalesce(x.reached_at, w.as_of) - x.started_at))"),

 ("Q1 a consolidated duplicate counts", SVC, "FROM created WHERE NOT duplicate\n )::text AS created", "FROM created\n )::text AS created"),
 ("Q2 the last activation starts the clock", SVC, "min(occurred_at) AS started_at", "max(occurred_at) AS started_at"),
 ("Q3 the last opportunity reaches it", SVC, "min(created_at) AS reached_at", "max(created_at) AS reached_at"),
 ("Q4 any state change starts the clock", SVC, " AND new_row->>'status' = 'ACTIVE'\n", "\n"),
 ("Q5 the first answer counts", SVC, "ORDER BY x.responded_at DESC,", "ORDER BY x.responded_at,"),
 ("Q6 acceptance over the answered", SVC, 'responses["latest"]["INTERESTED"], responses["shared"])', 'responses["latest"]["INTERESTED"], responses["shared"] - responses["no_response"])'),
 ("Q7 every opportunity is shared", SVC, "WHERE o.shared_at >= w.start AND o.shared_at < w.stop", "WHERE coalesce(o.shared_at, o.created_at) >= w.start"),
 ("Q8 stale by the stored column", SVC, "WHERE request OR property OR offer)", "WHERE validity <> 'VALID')"),
 ("Q9 today's policy for the match's threshold", SVC, "(m.freshness_snapshot->'threshold_days'->>'{key}')::int)", "w.days)"),
 ("Q10 never confirmed is fresh", SVC, '::int), false)")', '::int), true)")'),
 ("Q11 closed ones may be stale", SVC, "     WHERE o.status <> 'CLOSED'),\n", "),\n"),
 ("Q12 the offer's terms are not read", SVC, "CASE WHEN o.current_offer_id IS NOT NULL\n", "CASE WHEN false\n"),
 ("Q13 days of the calendar and a day more", SVC, "make_interval(hours => 24 * \"\n", "make_interval(hours => 1 + 24 * \"\n"),

 ("W1 approval over every review", SVC, "decision IN ('APPROVED', 'REJECTED')", "decision IS NOT NULL"),
 ("W2 every generator together", SVC, "SELECT m.generated_by, v.decision", "SELECT 'ALL'::text AS generated_by, v.decision"),
 ("W3 any completion resolves", SVC, "CASE WHEN e.outcome_code = 'TASK_INFORMATION_OBTAINED' THEN e.completed_at END", "e.completed_at"),
 ("W4 every task is an unknown", SVC, "       AND (t.payload->>'source' = 'DIAGNOSTIC' OR t.payload ? 'match_review_id')\n", ""),
 ("W5 a cancelled task still waits", SVC, "t.status IN ('DONE', 'CANCELLED')", "t.status = 'DONE'"),
 ("W6 a rent request's task", SVC, "       AND coalesce(r.transaction_intent::text, 'BUY') = 'BUY'),", "),"),
 ("W7 a pending pair is reviewed", SVC, "WHERE review_status = 'PENDING_REVIEW') AS identity_pending", "WHERE review_status = 'UNSURE') AS identity_pending"),
 ("W8 one version", SVC, "SELECT algorithm_version AS v,", "SELECT 'rules'::text AS v,"),

 ("V1 a stale request is qualified", SVC, "'total', count(*) FILTER (WHERE last_confirmed_at >= w.as_of - w.horizon)", "'total', count(*)"),
 ("V2 any state is active", SVC, "FROM buy WHERE status = 'ACTIVE')", "FROM buy)"),
 ("V3 an alias is a property", SVC, " ON c.property_id = c.canonical_id\n                                              AND c.property_id = p.property_id)", " ON c.property_id = p.property_id)"),
 ("V4 an unavailable one is active", SVC, "WHERE current_availability <> 'UNAVAILABLE' AND on_sale", "WHERE on_sale"),
 ("V5 a paused offer will do", SVC, "AND o.status = 'ACTIVE' AND o.transaction_type = 'SALE') AS on_sale", "AND o.transaction_type = 'SALE') AS on_sale"),
 ("V6 a rent offer will do", SVC, "AND o.status = 'ACTIVE' AND o.transaction_type = 'SALE') AS on_sale", "AND o.status = 'ACTIVE') AS on_sale"),
 ("V7 potential with a draft offer", SVC, "supply_mode = 'POTENTIAL' AND NOT offered", "supply_mode = 'POTENTIAL' AND NOT on_sale"),
 ("V8 public without an offer is potential", SVC, "AND supply_mode = 'POTENTIAL' AND NOT offered", "AND NOT offered"),
 ("V9 an evaluation is a pair", SVC, "'pairs', count(*) FILTER (WHERE nth = 1)", "'pairs', count(*)"),
 ("V10 by the first evaluation", SVC, "ORDER BY m.evaluated_at DESC, m.created_at DESC", "ORDER BY m.evaluated_at, m.created_at DESC"),
 ("V11 an alias's pair apart", SVC, "PARTITION BY m.request_id, c.canonical_id", "PARTITION BY m.request_id, m.property_id"),

 ("O1 a record in one group only", SVC, "coalesce(array_agg(s.grp) FILTER (WHERE s.grp IS NOT NULL), '{{}}') AS groups", "coalesce((array_agg(s.grp) FILTER (WHERE s.grp IS NOT NULL))[1:1], '{{}}') AS groups"),
 ("O2 not recorded is hidden", SVC, "FILTER (WHERE cardinality(x.groups) = 0)", "FILTER (WHERE false)"),
 ("O3 an alias's offers are lost", SVC, "SELECT n.canonical_id AS subject_id, s.kind::text AS kind", "SELECT o.property_id AS subject_id, s.kind::text AS kind"),
 ("O4 every update is a creation", SVC, "x WHERE x.first),", "x),"),
 ("O5 the lead is not read", SVC, "WHERE l.converted_request_id IS NOT NULL", "WHERE false"),
 ("O6 self-service by its channel is not read", SVC, "WHERE channel = 'SELF_SERVICE')", "WHERE false)"),
 ("O7 the creating observation's source is not read", SVC, "JOIN turab.sources s ON s.source_id = x.source_id) k", "JOIN turab.sources s ON s.source_id = x.source_id AND false) k"),
 ("O8 a broker is another kind", SVC, '"BROKER": "BROKER",\n', '"BROKER": "OTHER",\n'),
 ("O9 a property only for rent", SVC, " AND coalesce(t.sale, true)),", "),"),
 ("O10 a duplicate's origin counts", SVC, "FROM created\n                  WHERE NOT duplicate)", "FROM created)"),

 ("A1 an operator reads it", ADD, "x-roles: [ADMIN]", "x-roles: [ADMIN, OPERATOR]"),
 ("A2 no authorization", API, "    if not decision.allowed:", "    if False:"),
 ("A3 a number of seconds is an instant", API, "or not _INSTANT.fullmatch(value)", "or False"),
 ("A4 an unknown parameter is ignored", API, 'extra="forbid"', 'extra="ignore"'),
 ("A5 the edge of time is a 500", API, "        except OverflowError:\n            raise ValueError(\"is outside the years 1 to 9999 in UTC\") from None", "        except OverflowError:\n            return value"),
 ("A6 the read is not recorded", ACC, '            operation_id=operation_id, resource_kind="PILOT_REPORT", result_count=1,\n', '            operation_id="getReasonCodes", resource_kind="PILOT_REPORT", result_count=1,\n'),
 ("A7 a refused window is a 500", API, "    except WindowRefused as refused:", "    except ZeroDivisionError as refused:"),
 ("A8 no policy is an untyped 500", API, "    except NoActiveFreshnessPolicy:", "    except ZeroDivisionError:"),
]


def _check_anchors() -> None:
    """Each anchor names ONE site and each mutation has its own label."""
    for name, rel, old, _new in MUTATIONS:
        count = (ROOT / rel).read_text().count(old)
        assert count == 1, (name, count)
    assert len({m[0].split()[0] for m in MUTATIONS}) == len(MUTATIONS)


if __name__ == "__main__":
    _check_anchors()
    run("Slice 10 step 3 mutations: the pilot report", TESTS, MUTATIONS, sys.argv[1:])
