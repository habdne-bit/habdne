"""Slice 10 step 1: a database error puts no statement value in the log.

    .venv/bin/python db/dev/mutate_error_log.py [L1 L2] > /outside/the/tree.txt

See `mutation_runner.py`.
"""
import sys

from mutation_runner import run

MUTATIONS = [
 ("L1 a database error's own text in the log", "src/turab/observability.py",
  "if isinstance(exc, DBAPIError):", "if False:"),
 ("L2 the engine's errors carry the parameters", "src/turab/db/session.py",
  "future=True, hide_parameters=True, **kwargs", "future=True, **kwargs"),
]

if __name__ == "__main__":
    run("TURAB — a database error puts no statement value in the log",
        "tests/test_observability.py", MUTATIONS, sys.argv[1:])
