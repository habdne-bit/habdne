"""CORRECTION-013 (OQ8-1): which test sees which weakened refusal.

    .venv/bin/python db/dev/mutate_correction_013.py [B1 S1 ...] > /outside/the/tree.txt

B: the body's fields; U: the link; S: the service, the second lock; C: the
entry. Each runs `tests/test_correction_013.py`. See `mutation_runner.py`.
"""
import sys

from mutation_runner import run

ROUTE = "src/turab/api/routes/external_leads.py"
SERVICE = "src/turab/services/external_leads.py"
ENTRY = "docs/contract/CONTRACT_CORRECTIONS.yaml"
FIELD = "    captured_at: datetime = None  # type: ignore[assignment]\n"
BODY = "    source: SourceInput\n"
CHECK = "if not _WEB_LINK.fullmatch(value):"
INSERT = """(kind, external_url, captured_at, created_by_account_id)
               VALUES (CAST(:kind AS turab.source_kind), :url, :captured, :account)
            RETURNING source_id\"""
        ),
        {
"""


def _field(name, kind):
    return FIELD, f"{FIELD}    {name}: {kind} = None  # type: ignore[assignment]\n"


def _column(name, value, cast=":extra"):
    """The service writes one more column of `sources`, from the caller's own mapping."""
    return INSERT, (INSERT.replace("captured_at,", f"captured_at, {name},")
                    .replace(":captured,", f":captured, {cast},")
                    + f'            "extra": {value},\n')


MUTATIONS = [
 ("B1 raw_text taken", ROUTE, *_field("raw_text", "str")),
 ("B2 title taken", ROUTE, *_field("title", "str")),
 ("B3 external_ref taken", ROUTE, *_field("external_ref", "str")),
 ("B4 metadata taken", ROUTE, *_field("metadata", "FiniteJsonObject")),
 ("B5 raw_payload taken", ROUTE, BODY,
  BODY + "    raw_payload: FiniteJsonObject = None  # type: ignore[assignment]\n"),

 ("U1 any scheme", ROUTE, 're.compile(r"https?://', 're.compile(r"[a-z][a-z0-9+.\\-]*:'),
 ("U2 https alone", ROUTE, "https?://", "https://"),
 ("U3 the scheme in lower case only", ROUTE, ", re.IGNORECASE)", ")"),
 ("U4 a trailing newline or text", ROUTE, CHECK, CHECK.replace("fullmatch", "match")),
 ("U5 a scheme and no host", ROUTE, r"https?://\S+", r"https?://\S*"),
 ("U6 unchecked", ROUTE, CHECK, "if False:"),

 ("S1 the text written", SERVICE, *_column("raw_text", 'source.get("raw_text")')),
 ("S2 the title written", SERVICE, *_column("title", 'source.get("title")')),
 ("S3 the reference written", SERVICE, *_column("external_ref", 'source.get("external_ref")')),
 ("S4 the metadata written", SERVICE, *_column(
     "metadata", '__import__("json").dumps(source.get("metadata") or {})',
     "CAST(:extra AS jsonb)")),
 ("S5 the link dropped", SERVICE, '"url": source.get("external_url")', '"url": None'),
 ("S6 the date dropped", SERVICE, '"captured": source.get("captured_at")', '"captured": None'),

 ("C1 the entry admits the text", ENTRY,
  "            captured_at:\n              type: string\n    frozen_defaults",
  "            captured_at:\n              type: string\n            raw_text:\n"
  "              type: string\n    frozen_defaults"),
 ("C2 the entry leaves the source open", ENTRY,
  "        source:\n          type: object\n          additionalProperties: false\n",
  "        source:\n          type: object\n"),
]

if __name__ == "__main__":
    run("TURAB — CORRECTION-013: which test sees which weakened refusal of a post's content",
        "tests/test_correction_013.py", MUTATIONS, sys.argv[1:])
