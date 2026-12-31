"""The pilot report (Slice 10, step 3): the eleven frozen metrics, read from the
records that already exist.

Ref: `docs/gate/drafts/CONTRACT_DELTA_SLICE10_pilot_report.md`, which defines
every number; changing what one counts is a new `DEFINITIONS_VERSION` and a new
Delta. IMPLEMENTATION_SLICES v0.2, Slice 10: "No vanity metric should replace
Opportunity quality", so quality is first and volume near the end.

- **One statement, one snapshot** (PostgreSQL 16, §13.2.1). `as_of` is its time.
- **Reads only.** No table, no cache, no job.
- **No one is named:** no id, name, free text or price is in the answer.
- **The engine's rules are repeated here in SQL and compared by test**
  (`freshness.state@1`, `candidates.candidate_set`), not copied on trust.
- Thresholds are the policy's or the approved match's, never a number here.
"""
from __future__ import annotations

from datetime import UTC, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Mapping

from sqlalchemy import text
from sqlalchemy.orm import Session

from .. import exact_json
from . import freshness

#: 0.2.0: `stale` counts an owner's statement where an offer's terms would
#: stand (`CONTRACT_DELTA_D05_willingness.md` §4). 0.3.0: `market` is added
#: (`CONTRACT_DELTA_Q10-5_market_statement.md` §3); all else as 0.1.0.
DEFINITIONS_VERSION = "pilot-0.3.0"

#: Delta §3.4: the group of each source kind; any other kind is OTHER.
_GROUP_OF = {"FACEBOOK_POST": "FACEBOOK", "WHATSAPP": "WHATSAPP", "BROKER": "BROKER",
             "USER_FORM": "SELF_SERVICE"}
_GROUPS = (*dict.fromkeys(_GROUP_OF.values()), "OTHER")


_SINCE = "LESS_THAN_1_MONTH 1_TO_3_MONTHS 3_TO_12_MONTHS MORE_THAN_12_MONTHS NOT_SAID"


class WindowRefused(ValueError):
    """The window is empty, reversed, or ends in the future."""


def _counts(column: str, values: str) -> str:
    """A closed vocabulary's counts, a 0 included, over the FROM that follows."""
    return "jsonb_build_object(" + ", ".join(
        f"'{v}', count(*) FILTER (WHERE {column} = '{v}')" for v in values.split()) + ")"


def _duration(cte: str) -> str:
    """Delta §2.4, over rows of `started_at, reached_at, ended`."""
    due = "x.started_at <= w.as_of - w.horizon"
    return f"""(SELECT jsonb_build_object(
        'started', count(x.started_at), 'reached', count(x.reached_at),
        'ended_without', count(*) FILTER (WHERE x.reached_at IS NULL AND x.ended),
        'median_seconds', percentile_cont(0.5) WITHIN GROUP (
            ORDER BY extract(epoch FROM x.reached_at - x.started_at)),
        'due', count(*) FILTER (WHERE {due}),
        'within', count(*) FILTER (WHERE {due} AND x.reached_at - x.started_at <= w.horizon)
        ) FROM w LEFT JOIN {cte} x ON true)"""


def _origin(records: str, subject: str) -> str:
    """Delta §3.4, over rows of `record, subject_id`: a record is counted once
    in each group one of its sources is in."""
    groups = ", ".join(f"'{g}', count(*) FILTER (WHERE '{g}' = ANY(x.groups))" for g in _GROUPS)
    return f"""(WITH x AS (
        SELECT coalesce(array_agg(s.grp) FILTER (WHERE s.grp IS NOT NULL), '{{}}') AS groups,
               array_agg(s.kind) FILTER (WHERE s.grp = 'OTHER') AS others
          FROM {records} r LEFT JOIN {subject}_sources s USING (subject_id) GROUP BY r.record)
      SELECT jsonb_build_object('total', count(*),
        'groups', jsonb_build_object({groups},
            'NOT_RECORDED', count(*) FILTER (WHERE cardinality(x.groups) = 0)),
        'other_kinds', (SELECT coalesce(jsonb_object_agg(k.kind, k.n), '{{}}') FROM (
            SELECT kind, count(*) AS n FROM x, unnest(x.others) AS kind GROUP BY 1) k))
      FROM x)"""


_CASE = "CASE k.kind " + " ".join(f"WHEN '{k}' THEN '{g}'" for k, g in _GROUP_OF.items()) + (
    " ELSE 'OTHER' END")


def _sources(subject: str, column: str, key: str, joins: str, others: str) -> str:
    """`<subject>_sources (subject_id, kind, grp)`: the sources named by
    `others`, and by the observation(s) that created the record, the earliest
    behind its claims; a SELF_SERVICE channel is a group of its own."""
    return f"""
    {subject}_created AS (
        SELECT * FROM (
            SELECT {key} AS subject_id, o.source_id, o.payload->>'channel' AS channel,
                   o.recorded_at = min(o.recorded_at) OVER (PARTITION BY c.{column}) AS first
              FROM turab.claims c JOIN turab.observations o ON o.observation_id = c.observation_id
              {joins}
             WHERE c.{column} IS NOT NULL) x WHERE x.first),
    {subject}_sources AS (
        SELECT DISTINCT k.subject_id, k.kind, {_CASE} AS grp FROM (
            {others}
            UNION ALL SELECT x.subject_id, s.kind::text FROM {subject}_created x
                        JOIN turab.sources s ON s.source_id = x.source_id) k
        UNION SELECT subject_id, NULL, 'SELF_SERVICE' FROM {subject}_created
               WHERE channel = 'SELF_SERVICE')"""


def _fresh(confirmed: str, key: str) -> str:
    """`freshness.state@1` = FRESH, at `as_of`, by the threshold the approved
    match recorded. Exact days of 24 hours, as the engine's `timedelta`. A
    subject never confirmed, or a match without a threshold, is not FRESH."""
    return (f"coalesce(w.as_of - {confirmed} <= make_interval(hours => 24 * "
            f"(m.freshness_snapshot->'threshold_days'->>'{key}')::int), false)")


SQL = f"""
WITH clock AS (SELECT statement_timestamp() AS as_of),
w AS MATERIALIZED (
    SELECT c.as_of, CAST(:start AS timestamptz) AS start,
           coalesce(CAST(:stop AS timestamptz), c.as_of) AS stop, p.days,
           make_interval(hours => 24 * p.days) AS horizon
      FROM clock c CROSS JOIN (
        SELECT (rules #>> '{{freshness_threshold_days,request}}')::int AS days
          FROM turab.matching_policies WHERE active) p),
canonical AS (
    SELECT p.property_id, coalesce(a.canonical_property_id, p.property_id) AS canonical_id
      FROM turab.properties p
      LEFT JOIN turab.property_identity_aliases a ON a.alias_property_id = p.property_id),
buy AS (SELECT * FROM turab.requests WHERE transaction_intent = 'BUY'),
opp AS (SELECT o.* FROM turab.opportunities o JOIN buy USING (request_id)),

created AS (SELECT o.*, o.close_reason_code IS NOT DISTINCT FROM
                        'DUPLICATE_OPPORTUNITY_CONSOLIDATED' AS duplicate
              FROM opp o, w WHERE o.created_at >= w.start AND o.created_at < w.stop),
started AS (
    SELECT b.request_id, f.started_at, b.status = 'CLOSED' AS ended, g.reached_at
      FROM w, buy b JOIN (
        SELECT entity_id, min(occurred_at) AS started_at FROM turab.audit_log
         WHERE entity_table = 'requests' AND new_row->>'status' = 'ACTIVE'
         GROUP BY entity_id) f ON f.entity_id = b.request_id
      LEFT JOIN (SELECT request_id, min(created_at) AS reached_at FROM opp
                  GROUP BY request_id) g ON g.request_id = b.request_id
     WHERE f.started_at >= w.start AND f.started_at < w.stop),
asked AS (
    SELECT DISTINCT ON (request_id) m.searching_since AS since, m.suitable_found_30_days AS found
      FROM started JOIN turab.request_market_statements m USING (request_id)
     ORDER BY request_id, m.stated_at DESC, m.recorded_at DESC, m.market_statement_id DESC),
shared AS (
    SELECT o.opportunity_id, r.response, r.reason_code
      FROM w, opp o LEFT JOIN LATERAL (
        SELECT x.response::text AS response, x.reason_code FROM turab.opportunity_responses x
         WHERE x.opportunity_id = o.opportunity_id
         ORDER BY x.responded_at DESC, x.opportunity_response_id DESC LIMIT 1) r ON true
     WHERE o.shared_at >= w.start AND o.shared_at < w.stop),
open AS (
    SELECT o.validity_status::text AS validity,
           NOT {_fresh('r.last_confirmed_at', 'request')} AS request,
           NOT {_fresh('p.availability_last_confirmed_at', 'property')} AS property,
           CASE WHEN o.current_offer_id IS NOT NULL
                THEN NOT {_fresh('f.commercial_terms_last_confirmed_at', 'offer_terms')}
                WHEN m.commercial_context_snapshot->>'kind' = 'POTENTIAL'
                THEN NOT {_fresh('said.stated_at', 'offer_terms')}
                ELSE false END AS offer
      FROM w, opp o JOIN buy r USING (request_id)
      JOIN turab.properties p ON p.property_id = o.property_id
      JOIN turab.match_candidates m ON m.match_id = o.approved_match_id
      LEFT JOIN turab.property_offers f ON f.offer_id = o.current_offer_id
      LEFT JOIN LATERAL (
        SELECT max(s.stated_at) AS stated_at FROM turab.property_willingness_statements s
         WHERE s.property_id = o.property_id
           AND s.party_id = (m.commercial_context_snapshot->>'party_id')::uuid) said ON true
     WHERE o.status <> 'CLOSED'),

reviews AS (
    SELECT m.generated_by, v.decision::text AS decision
      FROM w, turab.match_reviews v JOIN turab.match_candidates m USING (match_id)
      JOIN buy USING (request_id)
     WHERE v.reviewed_at >= w.start AND v.reviewed_at < w.stop),
unknowns AS (
    SELECT t.created_at AS started_at, e.task_id IS NOT NULL AS completed, e.outcome_code,
           CASE WHEN e.outcome_code = 'TASK_INFORMATION_OBTAINED' THEN e.completed_at END
               AS reached_at,
           t.status IN ('DONE', 'CANCELLED') AS ended
      FROM w, turab.tasks t LEFT JOIN turab.requests r ON r.request_id = t.request_id
      LEFT JOIN LATERAL (SELECT * FROM turab.task_completion_events x WHERE x.task_id = t.task_id
                          ORDER BY x.completed_at, x.task_completion_event_id LIMIT 1) e ON true
     WHERE t.created_at >= w.start AND t.created_at < w.stop
       AND (t.payload->>'source' = 'DIAGNOSTIC' OR t.payload ? 'match_review_id')
       AND coalesce(r.transaction_intent::text, 'BUY') = 'BUY'),

evaluated AS (
    SELECT m.eligibility::text AS eligibility, row_number() OVER (
               PARTITION BY m.request_id, c.canonical_id
               ORDER BY m.evaluated_at DESC, m.created_at DESC, m.match_id DESC) AS nth
      FROM w, turab.match_candidates m JOIN buy USING (request_id)
      JOIN canonical c ON c.property_id = m.property_id
     WHERE m.evaluated_at >= w.start AND m.evaluated_at < w.stop),
market AS (
    SELECT p.*, EXISTS (SELECT 1 FROM turab.property_offers o WHERE o.property_id = p.property_id
                           AND o.status = 'ACTIVE' AND o.transaction_type = 'SALE') AS on_sale,
           EXISTS (SELECT 1 FROM turab.property_offers o
                    WHERE o.property_id = p.property_id) AS offered
      FROM turab.properties p JOIN canonical c ON c.property_id = c.canonical_id
                                              AND c.property_id = p.property_id),
{_sources('request', 'request_id', 'c.request_id', '',
          '''SELECT l.converted_request_id AS subject_id, s.kind::text AS kind
               FROM turab.external_leads l JOIN turab.sources s ON s.source_id = l.source_id
              WHERE l.converted_request_id IS NOT NULL''')},
{_sources('property', 'property_id', 'n.canonical_id',
          'JOIN canonical n ON n.property_id = c.property_id AND n.canonical_id = n.property_id',
          '''SELECT n.canonical_id AS subject_id, s.kind::text AS kind
               FROM turab.property_offers o JOIN canonical n ON n.property_id = o.property_id
               JOIN turab.property_offer_sources l ON l.offer_id = o.offer_id
               JOIN turab.sources s ON s.source_id = l.source_id''')},
traded AS (
    SELECT c.canonical_id, bool_or(o.transaction_type = 'SALE') AS sale
      FROM canonical c JOIN turab.property_offers o USING (property_id) GROUP BY 1),
of_requests AS (SELECT request_id AS record, request_id AS subject_id FROM started),
of_properties AS (
    SELECT p.property_id AS record, p.property_id AS subject_id FROM w, market p
      LEFT JOIN traded t ON t.canonical_id = p.property_id
     WHERE p.created_at >= w.start AND p.created_at < w.stop AND coalesce(t.sale, true)),
opp_requests AS (SELECT opportunity_id AS record, request_id AS subject_id FROM created
                  WHERE NOT duplicate),
opp_properties AS (SELECT o.opportunity_id AS record, c.canonical_id AS subject_id
                     FROM created o JOIN canonical c USING (property_id) WHERE NOT o.duplicate)

SELECT w.as_of, w.days,
 (SELECT jsonb_build_object('total', count(*), 'by_status',
         {_counts('status', 'NEW SHARED ENGAGED CLOSED')}) FROM created WHERE NOT duplicate
 )::text AS created,
 (SELECT count(*) FROM created WHERE duplicate) AS duplicates,
 {_duration('started')}::text AS first_opportunity,
 (SELECT jsonb_build_object('shared', count(*),
         'no_response', count(*) FILTER (WHERE response IS NULL), 'latest',
         {_counts('response', 'INTERESTED NEED_MORE_INFORMATION NOT_SUITABLE')}) FROM shared
 )::text AS responses,
 (SELECT coalesce(jsonb_agg(jsonb_build_object('response', response, 'reason_code', reason_code,
         'count', n) ORDER BY response COLLATE "C", reason_code COLLATE "C" NULLS FIRST), '[]')
    FROM (SELECT response, reason_code, count(*) AS n FROM shared WHERE response IS NOT NULL
           GROUP BY 1, 2) x)::text AS reasons,
 (SELECT coalesce(jsonb_agg(jsonb_build_object('reason_code', reason_code, 'count', n)
         ORDER BY reason_code COLLATE "C" NULLS FIRST), '[]')
    FROM (SELECT o.close_reason_code AS reason_code, count(*) AS n FROM opp o
           WHERE o.closed_at >= w.start AND o.closed_at < w.stop GROUP BY 1) x)::text AS closures,
 (SELECT jsonb_build_object('open', count(*),
         'stale', count(*) FILTER (WHERE request OR property OR offer),
         'request', count(*) FILTER (WHERE request),
         'property', count(*) FILTER (WHERE property), 'offer', count(*) FILTER (WHERE offer),
         'stored_validity', {_counts('validity', 'VALID NEEDS_CONFIRMATION INVALID')}) FROM open
 )::text AS stale,
 (SELECT coalesce(jsonb_agg(jsonb_build_object('generated_by', generated_by, 'approved', a,
         'final', f, 'need_more_information', n) ORDER BY generated_by COLLATE "C"), '[]')
    FROM (SELECT generated_by, count(*) FILTER (WHERE decision = 'APPROVED') AS a,
                 count(*) FILTER (WHERE decision IN ('APPROVED', 'REJECTED')) AS f,
                 count(*) FILTER (WHERE decision = 'NEED_MORE_INFORMATION') AS n
            FROM reviews GROUP BY 1) x)::text AS approval,
 {_duration('unknowns')}::text AS unknowns,
 (SELECT coalesce(jsonb_agg(jsonb_build_object('outcome_code', outcome_code, 'count', n)
         ORDER BY outcome_code COLLATE "C" NULLS FIRST), '[]')
    FROM (SELECT outcome_code, count(*) AS n FROM unknowns WHERE completed GROUP BY 1) x
 )::text AS outcomes,
 (SELECT coalesce(jsonb_agg(jsonb_build_object('algorithm_version', v, 'review_status', s,
         'count', n) ORDER BY v COLLATE "C", s COLLATE "C"), '[]')
    FROM (SELECT algorithm_version AS v, review_status::text AS s, count(*) AS n
            FROM turab.property_identity_candidates
           WHERE reviewed_at >= w.start AND reviewed_at < w.stop
             AND review_status <> 'PENDING_REVIEW' GROUP BY 1, 2) x)::text AS identity_reviews,
 (SELECT count(*) FROM turab.property_identity_candidates
   WHERE review_status = 'PENDING_REVIEW') AS identity_pending,
 (SELECT jsonb_build_object(
         'total', count(*) FILTER (WHERE last_confirmed_at >= w.as_of - w.horizon),
         'stale', count(*) FILTER (WHERE last_confirmed_at < w.as_of - w.horizon),
         'never_confirmed', count(*) FILTER (WHERE last_confirmed_at IS NULL))
    FROM buy WHERE status = 'ACTIVE')::text AS active_requests,
 (SELECT count(*) FROM market WHERE current_availability <> 'UNAVAILABLE' AND on_sale
 ) AS active_properties,
 (SELECT count(*) FROM market WHERE current_availability <> 'UNAVAILABLE'
                                AND supply_mode = 'POTENTIAL' AND NOT offered
 ) AS potential_properties,
 (SELECT jsonb_build_object('pairs', count(*) FILTER (WHERE nth = 1), 'evaluations', count(*))
    FROM evaluated)::text AS candidate_matches,
 (SELECT {_counts('eligibility', 'ELIGIBLE REJECTED NEED_MORE_INFORMATION NEEDS_CONFIRMATION')}
    FROM evaluated WHERE nth = 1)::text AS by_eligibility,
 {_origin('of_requests', 'request')}::text AS source_requests,
 {_origin('of_properties', 'property')}::text AS source_properties,
 {_origin('opp_requests', 'request')}::text AS source_opp_requests,
 {_origin('opp_properties', 'property')}::text AS source_opp_properties,
 (SELECT jsonb_build_object('asked', count(*), 'searching_since', {_counts('since', _SINCE)},
         'found', count(*) FILTER (WHERE found > 0), 'numbers', count(found)) FROM asked
 )::text AS market
  FROM w
"""


def report(session: Session, *, start: datetime, end: datetime | None) -> dict[str, Any]:
    """The answer of `getBackofficePilotReport`. `end` None is the instant of
    the read. Raises `WindowRefused`, or `NoActiveFreshnessPolicy`."""
    freshness.request_threshold_days(session)  # refuses a missing or unusable threshold
    row = session.execute(text(SQL), {"start": start, "stop": end}).mappings().one()
    stop = end or row["as_of"]
    if stop > row["as_of"]:
        raise WindowRefused("`to` is in the future")
    if start >= stop:
        raise WindowRefused("`from` must be before `to`, and in the past")
    return shape({**row, "start": start, "stop": stop})


def shape(row: Mapping[str, Any]) -> dict[str, Any]:
    """The statement's one row as the contract's answer, quality first. Pure."""
    def part(name):
        return exact_json.loads(row[name])

    responses, stale, market = part("responses"), part("stale"), part("market")
    stored, opened = stale.pop("stored_validity"), stale.pop("open")
    return {
        "definitions_version": DEFINITIONS_VERSION,
        "as_of": _instant(row["as_of"]),
        "window": {"from": _instant(row["start"]), "to": _instant(row["stop"])},
        "horizon_days": row["days"],
        "scope": "SALE",
        "quality": {
            "opportunities_created": {**part("created"),
                                      "duplicates_consolidated": row["duplicates"]},
            "time_to_first_opportunity": _spell(part("first_opportunity")),
            "responses": {**responses, "reasons": part("reasons"), "acceptance": _rate(
                responses["latest"]["INTERESTED"], responses["shared"])},
            "closures": part("closures"),
            "stale": {"rate": _rate(stale.pop("stale"), opened), **stale,
                      "stored_validity": stored},
        },
        "work": {
            "candidate_approval": [
                {"generated_by": g["generated_by"], "approval": _rate(g["approved"], g["final"]),
                 "need_more_information": g["need_more_information"]} for g in part("approval")],
            "actionable_unknowns": {**_spell(part("unknowns")), "outcomes": part("outcomes")},
            "identity_reviews": {"reviewed": part("identity_reviews"),
                                 "pending": row["identity_pending"]},
        },
        "volume": {
            "active_qualified_requests": part("active_requests"),
            "active_properties": row["active_properties"],
            "potential_properties": row["potential_properties"],
            "candidate_matches": {**part("candidate_matches"),
                                  "by_eligibility": part("by_eligibility")},
        },
        "sources": {
            "requests": part("source_requests"), "properties": part("source_properties"),
            "opportunities": {"by_request": part("source_opp_requests"),
                              "by_property": part("source_opp_properties")},
        },
        "market": {"asked": market["asked"], "searching_since": market["searching_since"],
                   "found_suitable": _rate(market["found"], market["numbers"])},
    }


def _instant(value: datetime) -> str:
    return value.astimezone(UTC).isoformat()


def _rate(numerator: int, denominator: int) -> dict[str, Any]:
    """`null` over nothing, never 0."""
    rate = None if denominator == 0 else (Decimal(numerator) / denominator).quantize(
        Decimal("0.0001"), ROUND_HALF_UP)
    return {"numerator": numerator, "denominator": denominator, "rate": rate}


def _spell(d: Mapping[str, Any]) -> dict[str, Any]:
    median = d["median_seconds"]
    return {
        "started": d["started"], "reached": d["reached"],
        "waiting": d["started"] - d["reached"] - d["ended_without"],
        "ended_without": d["ended_without"],
        "median_hours": None if median is None else (Decimal(median) / 3600).quantize(
            Decimal("0.01"), ROUND_HALF_UP),
        "within_horizon": _rate(d["within"], d["due"]),
    }
