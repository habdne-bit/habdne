# The pilot's rule — when the hypothesis is judged, and how

**Status: the user's decisions of 2026-12-31** (Q10-5, option (b); then §5). Written by us, **not
independently reviewed.**
**Not a release authorization:** R-1 is UNMET, and no pilot may start on this document.

## 1. The question

`TURAB_Project_Instructions_v1.0.md` and the Developer Reference Spec v0.1 state the hypothesis:
can TURAB turn a real request and an available or latent supply into a meaningful opportunity
"بصورة أفضل وأكثر تنظيمًا من السوق المجزأ" ("better and more organized than the fragmented
market")?

The Foundation Baseline v1.0 names the measure, REQUEST → OPPORTUNITY (§15, §20), a sample of
50 to 100 qualified requests, "a practical learning range" and not a scientific standard, and a
decision after it: continue, adjust, or narrow the sector (§16). **It gives no target.**

## 2. The rule

1. **Start:** the first real request after every condition of a deployment is met, in a database of
   its own.
2. **The sample:** the first 100 purchase requests to become `ACTIVE`, each counted once, whatever
   happens to it afterwards.
3. **The measure:** how many of them reached an opportunity within 30 days of becoming `ACTIVE`.
4. **Two readings.** At 50 requests, a first review: it corrects how the work is done and judges
   nothing. At 100, **each at least 30 days old**, the judgement:

| Of 100 | Judgement |
|---|---|
| 30 or more | continue |
| 11 to 29 | adjust the work, or narrow the sector |
| 10 or fewer | stop, and review the model |

5. **Read beside it, with no threshold:** the customers who answered `INTERESTED`, over the
   opportunities shared; and how many of the 100 had an opportunity that was never shared. Staff
   create opportunities, so their number alone could rise with no benefit to anyone.
6. **The comparison with the market** is indicative (§5).

**30 and 10 were proposed by us and approved by the user. No source gives them.**

**Ours, to keep the rule honest:** it may be changed, by a recorded decision of the user, before the
first real request, and not between that request and the judgement.

## 3. How to read it from the report

`GET /backoffice/pilot-report`, with `from` the start and `to` the instant after the 100th request
became `ACTIVE`, read 30 days after `to`:

- `quality.time_to_first_opportunity.started` is 100;
- `within_horizon.denominator` is 100, and `within_horizon.numerator` is the measure.

`horizon_days` must be 30. It is the request's freshness threshold in the active matching policy, so
a new policy with another threshold would change the measure: **check it at every reading.**

## 4. What the rule can and cannot show

- **It cannot prove "better than the market".** It judges TURAB against a number, not against a
  control group.
- **100 requests are few.** 95% interval of the true rate (E. B. Wilson, "Probable Inference, the Law
  of Succession, and Statistical Inference", *JASA* 22(158), 1927, pp. 209–212):

| Observed of 100 | 10 | 11 | 29 | 30 |
|---|---|---|---|---|
| True rate, 95% | 6–17% | 6–19% | 21–38% | 22–40% |

- **How often each judgement comes out,** by the true rate (binomial, the requests independent):

| True rate | Stop | Adjust | Continue |
|---|---|---|---|
| 10% | 58% | 42% | under 1% |
| 15% | 10% | 90% | under 1% |
| 20% | 1% | 98% | 1% |
| 25% | under 1% | 85% | 15% |
| 30% | under 1% | 46% | 54% |
| 35% | under 1% | 12% | 88% |
| 40% | under 1% | 2% | 98% |

  So "continue" is seldom wrong, while a true rate of 30% is sent to "adjust" almost half the time:
  29 and 30 are not different results.
- Requests of one person, or helped by one broker, are not independent; the real uncertainty is larger.

## 5. The comparison's two questions

**Approved by the user on 2026-12-31,** QP-1 (a), QP-2 (a) and QP-3 (a) below, **and built** (migration
`0015`; `drafts/CONTRACT_DELTA_Q10-5_market_statement.md`).

When a purchase request is registered, staff ask how long the customer has been searching, and how many
suitable properties they found in the last 30 days. `POST /requests/{request_id}/market-statement` keeps
the answers in `request_market_statements`:

| Field | Values |
|---|---|
| `searching_since` | `LESS_THAN_1_MONTH`, `1_TO_3_MONTHS`, `3_TO_12_MONTHS`, `MORE_THAN_12_MONTHS`, `NOT_SAID` |
| `suitable_found_30_days` | a whole number from 0, or empty: not said |
| `stated_at`, who recorded it | when it was said; the staff account |

Ranges, because nobody remembers an exact date. No free text. A correction is a new statement: the one
said last counts. The report's last part, `market`, says of the requests that started in the window how
many were asked, how long they had been searching, and the share who had found at least one.

| | Question | Decided | Not taken |
|---|---|---|---|
| **QP-1** | Where are the answers kept? | the operation above | the general observations, which check nothing and which the report cannot read; a sheet outside the system |
| **QP-2** | Who records them? | staff only, in the call that registers the request | the customer too |
| **QP-3** | May a request become `ACTIVE` without them? | yes: a research question must not block a customer | no |

**Ours, while building:** a rent request is refused, since rent is outside the pilot and its answer would
never be read.

**For staff:** ask in the registration call. Asked weeks later, "the last 30 days" would include TURAB's
own work. The customer may decline; that is `NOT_SAID`. The system checks neither.

**What the comparison is worth.** Few people come to TURAB after finding what they wanted elsewhere, so
the answers will make the market look worse than it is, **in TURAB's favour**. They are also from memory,
and "suitable" is each person's own word. They are read beside the measure and decide nothing.

**The evidence:** the bound run at `b04a935`, 6454 passed, none failed or skipped. 28 deliberate faults,
each refused by a test (`evidence/Q10-5-MUTATIONS.txt`); in the first run one was seen by no test, a
silence stored as a 0, and the test now reads the stored row.
