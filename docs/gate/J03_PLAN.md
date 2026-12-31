# J03 — how long archived messages are kept, and what a revocation does to them
## Implementation plan — **revision 3**

**Status: APPROVED by the user on 2026-12-30, and carried out the same day (§11).** Asked whether they agreed to this
plan "with the five recommendations (one year; hide at once, then erase within ten days; erase the
text alone; a command the operator runs; messages only) and to carrying out its four steps up to the
evidence round", the user answered «واصل». So QJ-1 (a), QJ-2 (a), QJ-3 (a), QJ-4 (a) and QJ-5 (a) are
decided. It approves no real message, no deployment and no release. Written and reviewed by us (§9),
**not independently reviewed**.

**This is not legal advice.** The texts in §2 were read by us, not by a lawyer. J03 itself leaves the
rules to "pilot/legal review". §5 lists what a lawyer has to answer, and nothing real may be stored
before that.

**Goal:** close the part of red-team scenario J03 that is not built: a rule for how long the content
of archived messages is kept, applied by the system and proved by tests. Nothing else.

**Standing conditions, unchanged:** R-1 UNMET (no real event, deployment or secret); K06 PASS in
the test environment only; OQ8-1 open; SALE only; no pull request; **not a release
authorization.** After this plan C01 (RENT) stays partial, so **the Core Release Gate stays not
met**.

---

## 1. What the project's sources say

| Source (`docs/handoff/`) | Text |
|---|---|
| Red-team tests v0.2, J03 | "Communication archive behavior respects relevant consent policy and retention rules defined for pilot/legal review." |
| ADR-04 | "revocation blocks future sharing/activation that relies on the revoked consent, while historical snapshots remain intact" |
| ADR-10 | REQUEST, PROPERTY, OFFER, CLAIM, RESOLVED VALUE and OPPORTUNITY are not hard deleted. Messages are not in that list |
| Developer Reference Spec v0.1, §18 | a message's content or reference is kept "according to the privacy policy" (translated) |
| The same, §27, Privacy | "the minimum of data" (translated) |

**No source gives a period,** nor says what a revocation does to content already archived. That is
OQ7-1, open since Slice 7.

**The decision this plan would change:** G7-9 (5), "Content already archived stays", which left
erasure to OQ7-1.

## 2. What the law and the comparable rules say

Read on 2026-12-30. Algerian texts: the French edition of the Journal officiel (JORADP), read by
automated text extraction, except the 1975 page (L-7, L-8), a scan read directly. A reader of the law
should check them against the printed text.

| # | Text | What it says | What it gives us |
|---|---|---|---|
| L-1 | Law 18-07 of 10 June 2018, JORADP 2018 No. 34, art. 9 (e) | data are kept "pendant une durée n'excédant pas celle nécessaire à la réalisation des finalités" | a period is required; **no number** |
| L-2 | The same, art. 7 | "La personne concernée peut, à tout moment, se rétracter"; consent is not required when the processing is necessary "au respect d'une obligation légale" | withdrawal is a right. **The article does not say what happens to what was collected before** |
| L-3 | The same, art. 65 | the penalty of that article (a fine of 200,000 to 500,000 DA) also applies to whoever keeps data "au-delà de la durée prévue par la législation en vigueur ou de celle prévue dans la déclaration ou l'autorisation" | exceeding a declared period is an offence |
| L-4 | The same, arts. 12 and 14 (6) | prior declaration or authorization; the declaration states "la durée de conservation des données" | the period chosen here is the one to declare |
| L-5 | The same, art. 35 (a) | erasure of data whose processing does not conform to the law, "dans un délai de dix (10) jours" from the request | ten days, as the outer limit of an erasure |
| L-6 | Law 25-11 of 24 July 2025, JORADP 2025 No. 48, arts. 41 bis 2 and 41 bis 3 | a register giving, where possible, the periods set for erasure; an automated log of operations, erasure included, with reason, date and time | each erasure must leave a dated trace |
| L-7 | Commercial Code (Ordinance 75-59), JORADP 1975 No. 101, p. 1074, art. 12 | "Les correspondances reçues et les copies des lettres envoyées doivent être classées et conservées pendant le même délai": **ten years** | **pulls the other way,** if it applies to TURAB |
| L-8 | The same, art. 2 | intermediary operations for the purchase and sale of buildings are commercial acts | why L-7 may apply |
| L-9 | Law 09-04 of 5 August 2009, JORADP 2009 No. 47, art. 11 | service providers keep **traffic** data for one year | concerns who and when, not content; what this plan erases is content only |
| L-10 | Executive Decree 09-18 of 20 January 2009, JORADP 2009 No. 06, art. 28 | an estate agent's register of operations is kept at least five years | a register, not messages |
| L-11 | Civil Code, art. 308 | ordinary limitation period: fifteen years | the longest period in which a dispute could arise |
| L-12 | The Algerian authority (ANPDP), deliberation No. 05, November 2026 | CVs of rejected candidates: one year at most from the end of recruitment | the nearest Algerian figure. **Not about messages** |
| L-13 | CNIL (France), reference framework for commercial activities | a prospect who is not a client: three years from collection or from the last contact the person made | a comparison. **Not Algerian law** |
| L-14 | GDPR, arts. 5 (1) (e), 7 (3), 17 (1) (b), 17 (3) (e) | erasure when consent is withdrawn and no other legal ground exists, except for legal claims | a comparison. **Not Algerian law** |

**How sure each one is:**

- **L-7:** the 1975 page says it. A consolidated edition of 2007 (WIPO Lex) has the same article 12.
  The amending laws of 2005 (05-02), 2015 (15-20) and 2022 (22-09) do not name it. Another text could
  have changed it; that was not searched exhaustively.
- **L-11:** read in a consolidated edition of 2007 on a non-official site, not on the Journal
  officiel's page.
- **L-12:** known only through the press and a vendor's blog. The authority's site could not be
  reached, so **the deliberation itself was not read**.
- **L-14:** read on a non-official copy; EUR-Lex did not answer.
- **No Algerian text found gives a period for messages with a client or a prospect.**

**The conflict that matters.** If L-7 applies, messages must be kept ten years, and a withdrawal does
not end that, because the law would then require the keeping (L-2). If it does not, ten years is hard
to justify under L-1. We cannot settle this. A lawyer can.

## 3. What was measured, on 2026-12-30

M-1 and M-2 on a development database, inside a transaction that was rolled back; the others by
reading the code and the role's privileges. It is not evidence.

| # | Measured | Consequence |
|---|---|---|
| M-1 | Content can never be erased today: the database refuses clearing it and refuses deleting the message, even to its owner | a migration is needed for any period at all |
| M-2 | A person with a conversation cannot be deleted either | erasing content is the only route |
| M-3 | After a revocation the person's timeline still shows the archived content (`services/timeline.py:115`), while the conversation's summary already hides it (`services/thread_summary.py:52`) | two readers disagree today |
| M-4 | Content is stored in one place, `communication_messages.body_text` and `media_ref`. The event store, the audit log and the logs do not hold it | one place to erase |
| M-5 | **A trace was missed in Slice 7:** the record that recognizes a repeated request keeps a digest (SHA-256, no key) of the whole request, a typed message's text included. It expires after 24 hours but is **never deleted**. A short text can be guessed from such a digest | expired records must be deleted |
| M-6 | The application may change any column of a message; only a trigger stops it | the privilege can be narrowed to `delivery_status`, the only column it changes |
| M-7 | A message does not record which consent it was stored under | a new consent would bring back content stored under a revoked one |
| M-8 | `media_ref` is the provider's identifier; no file is held | nothing else to erase |

## 4. The decisions asked of the user

### QJ-1 — how long is a message's content kept?

Counted from the moment TURAB stored it, for each message separately. A conversation never ends, so
counting from its last message could keep the first one forever.

| Option | Period | Rests on | For | Against |
|---|---|---|---|---|
| **(a) recommended** | **1 year** | L-12, by analogy; L-1 | the least data held; the only Algerian figure near this case | too short if L-7 applies; no proof left for a later dispute |
| (b) | 3 years | L-13, by analogy | covers a slow sale | rests on a French reference only |
| (c) | 10 years | L-7 | the only text that names correspondence | if L-7 does not apply, hard to justify under L-1; ten years of private messages to protect |

Fifteen years (L-11) is not offered: it would keep everyone's messages for the sake of rare disputes.

**The recommendation is a choice for the pilot, not a reading of the law.** It is safe to take now
because no real message exists. If the lawyer answers that L-7 applies, the period becomes ten years
by changing one value, before any real message is stored.

### QJ-2 — what happens to stored content when the person revokes?

| Option | |
|---|---|
| **(a) recommended** | hidden from every reader at once; erased by the next erasure run, **ten days later at most** (L-5, taken as a limit). A revocation recorded by mistake can still be noticed |
| (b) | erased at once, in the revocation itself. Simplest to explain; a mistaken revocation destroys the archive for good |
| (c) | hidden at once, erased only when the period ends. Keeps proof; the person asked for the opposite |
| (d) | stays visible until the period ends, as the timeline does today |

If L-7 applies, (c) becomes the lawful one, and (a) must not be used with real data.

### QJ-3 — what does erasing remove?

- **(a) recommended: the content only.** The row stays: who, when, which direction, its type and
  delivery status, with the date and reason of the erasure. The history of the relationship survives.
- (b) The whole message. It breaks the interaction, the links to a phone decision, and the
  recognition of a repeated provider message, which would then be stored again.

### QJ-4 — who erases?

- **(a) recommended: an operator's command,** run with the owner's address, as the existing ones in
  `db/ops/`. The application loses the right to change a message's content at all. The command has a
  check that fails when something is overdue, so a forgotten run is seen.
- (b) The application itself, on a timer. Nothing to remember; but the service exposed to the
  network could then destroy the archive.

### QJ-5 — which data does this rule cover?

- **(a) recommended: archived message content,** which is what J03 names. §7 lists the other personal
  data and where each question stands.
- (b) All personal data in the system. A much larger piece of work, crossing ADR-10 and OQ8-1.

## 5. What a lawyer has to answer

None of these blocks building and testing. **All four block the first real message.**

| | Question |
|---|---|
| QL-1 | Does article 12 of the Commercial Code apply to TURAB, and is a WhatsApp message or a note of a call a "correspondance"? |
| QL-2 | After a withdrawal, must content already archived be erased, may it be, and how fast? |
| QL-3 | Which declaration or authorization does the ANPDP require, with which period, and does using WhatsApp count as a transfer abroad (Law 18-07, arts. 12 to 14 and 44)? |
| QL-4 | May content be held longer because of a dispute, and who decides? |

## 6. The design, if every recommendation is taken

- **The rule** is one named, versioned value in `services/retention.py`: `retention-0.1.0`, 365 days
  for content, 10 days for erasing after a revocation. Changing it is a commit with its test.
- **A message records the consent it was stored under** (`consent_binding_id` in its metadata, never
  shown). Its content is **readable** only while that same consent stands and the period has not
  passed. Both readers use the same condition. So privacy does not wait for the erasure run.
- **Migration 0014** changes the guard of messages: content may go from present to absent, once, and
  only together with the reason (`PERIOD_ENDED` or `CONSENT_REVOKED`) and the time. It never comes
  back, and nothing else may change with it. Downgrade is refused once anything was erased.
- **The application's privilege** on messages narrows to `delivery_status`.
- **The command** `db/ops/erase_archived_content.py` erases what is due, writes one audit row for
  each message without its content (L-6), deletes the expired records of M-5, and prints counts only.
  `--check` changes nothing and fails if anything is overdue. It ends with a `VACUUM` of the tables:
  PostgreSQL's documentation says that an update "does not immediately remove the old version of the
  row".

### Steps, each with its tests written first

| Step | Delivers | Tests, by what they assert |
|---|---|---|
| 1 | reading | after a revocation the timeline and the summary both hide the content; both hide it one second past the period and show it one second before; a new consent does not bring back content stored under a revoked one; every other field still shows |
| 2 | migration 0014, the narrower privilege | the guard accepts the erasure and refuses each other change, a second one, and restoring; the application's role is refused by privilege, not by the trigger; delivery statuses still advance; K06's matrix is regenerated and still passes |
| 3 | the command | erases exactly what is due and nothing a day younger; a second run does nothing; a revocation or a new message at the same moment is waited for or left for the next run; the content is in no table, log or output afterwards; `--check` fails when overdue and passes after a run; expired replay records are gone and live ones still replay |
| 4 | evidence | deliberate faults put into each rule and caught; the whole suite here and on GitHub; the bound run; the gate; the matrix; K06's evidence; the inventory's revision 6 |

**The contract does not change:** the timeline's answer for hidden or erased content is the one it
already gives for a message stored without content. To be confirmed in step 1.

**J03 becomes *evidenced* in the test environment only,** with "the legal review has not been done"
written beside it.

**Settled while building step 3.** The plan gave a revocation ten days and gave nothing to what ends
by itself. The command is meant to run every day, so `--check` counts a message past its period, or
an expired replay record, as late once it has been due for more than one day (`RUN_EVERY`). That
number is ours, inside the approved design; it changes no period.

## 7. What it would not do

- **It does not decide any question of law** (§5), and does not contact the authority.
- **Copies outside TURAB** are untouched: WhatsApp's own, and the person's phone.
- **Backups:** none exists today. Before any deployment, a backup must not outlive the period, and a
  restored one must have the command run on it before use.
- **The disk itself.** VACUUM "removes dead row versions … and marks the space available for future
  reuse" (PostgreSQL 16, §25.1.2). It does not promise to overwrite that space at once, and
  PostgreSQL's log of changes (WAL) keeps earlier writes until it is recycled. No query and no dump
  shows the content after a run; someone reading the raw disk might find it.
- **Nothing runs the command by itself.** No scheduler exists here, as there is no deployment. Until
  it runs, the content is hidden, not erased. Whoever deploys must schedule it, and `--check`.
- **What a phone decision said is lost with its content;** that it was taken, when, and its
  confirmation remain. A decision that matters is recorded by its own command, not only in a message.
- **Hold for a dispute:** none is built (QL-4).
- **A person's own request for erasure** of everything held about them has no procedure. Revoking the
  archive consent covers messages only.
- **Other personal data keep today's rules:**

| Data | Where the question stands |
|---|---|
| Captured posts and leads (`raw_text`, `raw_payload`) | OQ8-1 and OQ8-2, open at this plan's date. Since 2026-12-31 a lead keeps neither (CORRECTION-013) |
| Names, phone numbers, free notes, call summaries | no rule; for the general data policy |
| Willingness statements (D05) | part of the history of the market, like offers and claims; kept |
| Audit log | kept; holds no message content |

## 8. If the user would rather not build it

J03 can instead be recorded as outside the first release. The gate's text has no exception for
sections A to H, so that changes the gate itself, and M-3 and M-5 would remain. **Not recommended.**

## 9. Our own review, before this revision was committed

| # | The obvious design | Why not | Settled as |
|---|---|---|---|
| 1 | choose ten years, the only number that names correspondence | whether it applies is a lawyer's question; keeping too long is an offence too (L-3) | QJ-1, with QL-1 before any real message |
| 2 | present one year as the legal period | no text says so for messages; L-12 is about CVs and was not read at its source | "by analogy", and said so |
| 3 | count from the conversation's last message | a WhatsApp conversation has one thread for good, so nothing would ever expire | each message from its storage |
| 4 | count from the time the sender gives | it is supplied from outside, and a future date would extend the period | the time TURAB stored it |
| 5 | let the erasure run provide the privacy | a missed run would show what must be hidden | reading checks the rule itself |
| 6 | "a current consent exists" as the test | a new consent would bring back old content (M-7) | the very consent it was stored under |
| 7 | delete the row | M-1's guard aside, it breaks links and deduplication | QJ-3 (a) |
| 8 | loosen the trigger and stop | the application could then erase | the privilege is narrowed in the same step |
| 9 | erase `body_text` and call it done | M-5's digest and the old row versions remain | both are in the command |

**A consequence accepted in 6:** when a consent is replaced by a newer one and the old one is revoked,
content stored under the old one is erased.

**Coverage.** J03 "consent policy": step 1, and Slice 7's existing test. J03 "retention rules": steps
1 to 3. "Defined for pilot/legal review": QJ-1 and §5. No clause is left without a test, except the
legal review, which no test can give.

## 10. Sources

- JORADP 2018 No. 34: `https://www.joradp.dz/FTP/jo-francais/2018/F2018034.pdf`
- JORADP 2025 No. 48: `https://www.joradp.dz/FTP/jo-francais/2025/F2025048.pdf`
- JORADP 1975 No. 101: `https://www.joradp.dz/FTP/jo-francais/1975/F1975101.pdf`
- JORADP 2009 No. 47 and No. 06: `https://www.joradp.dz/FTP/jo-francais/2009/F2009047.pdf`,
  `https://www.joradp.dz/FTP/jo-francais/2009/F2009006.pdf`
- Commercial Code, consolidated 2007: `https://www.wipo.int/wipolex/en/legislation/details/14773`
- Its amendments: JORADP 2005 No. 11, 2015 No. 71, 2022 No. 32
- Civil Code, consolidated 2007 (non-official copy):
  `https://www.alkarama.org/sites/default/files/2016-11/ALG_Codecivil2007_FR.pdf`
- ANPDP deliberation No. 05 (press and vendor, not the text):
  `https://www.algerie360.com/anpdp-donnees-personnelles-cv-recrutement-algerie/`,
  `https://sofia-data.com/blog/anpdp-recrutement-cv-donnees-personnelles-algerie/`
- CNIL, commercial activities:
  `https://www.cnil.fr/sites/cnil/files/atoms/files/referentiel_traitements-donnees-caractere-personnel_gestion-activites-commerciales.pdf`
- GDPR (non-official copy): `https://gdpr-info.eu/art-5-gdpr/`, `/art-7-gdpr/`, `/art-17-gdpr/`
- PostgreSQL 16, Routine Vacuuming: `https://www.postgresql.org/docs/16/routine-vacuuming.html`

## 11. What was built, and its evidence

| Step | Built | Tests |
|---|---|---|
| 1 | the rule, `services/retention.py`; each message names its consent; both readers ask the rule | `test_j03_reading.py` |
| 2 | migration `0014_content_erasure`; the application's privilege on messages is `delivery_status` alone | `test_migration_0014_content_erasure.py`, `test_k06_application_role.py` |
| 3 | `db/ops/erase_archived_content.py`, with `--check` | `test_j03_erasure.py` |
| 4 | 56 deliberate faults. The first run let 6 pass; five were columns that an erasure must not change, one was the lock two runs share. Tests were added, and the second run let none pass (`evidence/J03-MUTATIONS.txt`) | `db/dev/mutate_j03.py` |

- **The contract did not change**, as §6 expected.
- **The bound run** at `bb21415`: 6367 passed, none failed or skipped. GitHub ran the same commit with
  the same number, and every step passed (run 52762113870). The execution gate passed. All of it is
  ours: **not independently reviewed**.
- Step 1's code was written before its tests were run. They were then run on the old code, where 11 of
  15 failed as they should, and on the new, where all passed.
