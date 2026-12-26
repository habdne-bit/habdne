"""CORRECTION-010: the default algorithm of identity generation is `rules-0.3.0`.

Ref: `docs/contract/CORRECTION-010-identity-default-version.md`; Slice 9 plan
§11.2; the user's decision of 2026-12-26. The frozen package declares
`rules-0.1.0` and is not modified.

What this file proves: the entry says what its note says; the effective
contract differs in that one default, annotated; the code runs what the
contract declares; and the loader refuses every shape that is not one changed
default. What the algorithm answers is `tests/test_slice9_step5.py`'s.
"""
from __future__ import annotations

import copy
import pathlib

import pytest
import yaml

from turab.auth.contract import CORRECTIONS_PATH, ContractError, load_contract

ROOT = pathlib.Path(__file__).resolve().parents[1]
EFFECTIVE = ROOT / "docs" / "api" / "openapi_effective_v0.2.3.yaml"
PATH = "/identity/candidates/generate"


def load_request_default_changes(*a, **kw):
    """Imported where used: this file is collected on a tree without it."""
    import turab.auth.contract as contract

    assert hasattr(contract, "load_request_default_changes"), "the loader does not exist"
    return contract.load_request_default_changes(*a, **kw)


def _operation(doc):
    return doc["paths"][PATH]["post"]


def _schema(doc):
    return _operation(doc)["requestBody"]["content"]["application/json"]["schema"]


def _entry():
    entries = load_request_default_changes()
    assert [e["id"] for e in entries] == ["CORRECTION-010"]
    return entries[0]


def test_the_entry_changes_one_default():
    e = _entry()
    assert (e["operation_id"], e["field"], e["frozen_default"], e["effective_default"]) == (
        "postIdentityCandidatesGenerate", "algorithm_version", "rules-0.1.0", "rules-0.3.0")
    assert (ROOT / e["reference"]).is_file()


def test_the_effective_operation_is_the_frozen_one_with_the_default_changed():
    """The expectation is written here, independently of the generator."""
    frozen, effective = load_contract(), yaml.safe_load(EFFECTIVE.read_text(encoding="utf-8"))
    entry = _entry()
    expected = copy.deepcopy(_operation(frozen))
    expected["requestBody"]["content"]["application/json"]["schema"]["properties"][
        "algorithm_version"]["default"] = "rules-0.3.0"
    expected["x-turab-correction"] = {
        "id": "CORRECTION-010", "kind": "REQUEST_DEFAULT_CHANGE",
        "decision": " ".join(entry["decision"].split()), "approved": "2026-12-26",
        "field": "algorithm_version", "frozen-default": "rules-0.1.0",
        "effective-default": "rules-0.3.0",
        "runtime-rule": " ".join(entry["runtime_rule"].split()),
        "reference": entry["reference"]}
    assert _operation(effective) == expected


def test_the_frozen_package_keeps_its_default():
    assert _schema(load_contract())["properties"]["algorithm_version"]["default"] == "rules-0.1.0"


def test_the_code_runs_the_default_the_effective_contract_declares():
    from turab.services import identity

    effective = yaml.safe_load(EFFECTIVE.read_text(encoding="utf-8"))
    declared = _schema(effective)["properties"]["algorithm_version"]["default"]
    assert getattr(identity, "DEFAULT_VERSION", None) == declared
    assert declared in identity.KNOWN_VERSIONS


# --- the loader's refusals --------------------------------------------------------------

def _refusal(tmp_path, change, contract=None):
    doc = yaml.safe_load(CORRECTIONS_PATH.read_text(encoding="utf-8"))
    assert doc.get("request_default_changes"), "no request_default_changes section"
    change(doc["request_default_changes"])
    path = tmp_path / "corrections.yaml"
    path.write_text(yaml.safe_dump(doc, sort_keys=False), encoding="utf-8")
    return lambda: load_request_default_changes(path, contract=contract)


def _set(key, value):
    return lambda entries: entries[0].update({key: value})


def _again(**over):
    return lambda entries: entries.append({**entries[0], **over})


@pytest.mark.parametrize("label, change, message", [
    ("an unknown key", _set("enum", ["x"]), "unknown key"),
    ("no id", _set("id", None), "missing or duplicated id"),
    ("a reused id", _again(), "missing or duplicated id"),
    ("an id of another section", _set("id", "CORRECTION-007"), "missing or duplicated id"),
    ("no decision", _set("decision", ""), "names no decision"),
    ("an unknown operation", _set("operation_id", "postNothing"), "not in the frozen contract"),
    ("the same operation twice", _again(id="CORRECTION-900"), "already changed"),
    ("an operation another correction marks", _set("operation_id", "postParties"),
     "already corrected"),
    ("an operation a narrowing marks", _set("operation_id", "postRequestsRequestIdMatchingRun"),
     "already corrected"),
    ("a body that is not written in the operation", _set("operation_id", "postClaims"),
     "no inline body"),
    ("a field the body does not declare", _set("field", "algorithm"), "declares no default"),
    ("a field without a default", _set("field", "property_id"), "declares no default"),
    ("a stale frozen default", _set("frozen_default", "rules-0.0.9"), "stale"),
    ("the same default", _set("effective_default", "rules-0.1.0"), "changes nothing"),
    ("a default of another type", _set("effective_default", 3), "another type"),
])
def test_the_loader_refuses_what_is_not_one_changed_default(tmp_path, label, change, message):
    with pytest.raises(ContractError, match=message):
        _refusal(tmp_path, change)()


def test_the_loader_refuses_a_package_whose_default_changed(tmp_path):
    contract = copy.deepcopy(load_contract())
    _schema(contract)["properties"]["algorithm_version"]["default"] = "rules-0.2.0"
    with pytest.raises(ContractError, match="stale"):
        _refusal(tmp_path, lambda entries: None, contract)()


def test_the_application_refuses_to_start_on_a_bad_entry(monkeypatch):
    import turab.auth.contract as contract

    def bad(*a, **kw):
        raise ContractError("CORRECTION-010: refused here")

    monkeypatch.setattr(contract, "load_request_default_changes", bad, raising=False)
    with pytest.raises(ContractError, match="refused here"):
        contract.build_policy_table()
