# Copyright 2026 Pekventures B.V.
# SPDX-License-Identifier: Apache-2.0
"""Tests run the real hook script as a subprocess, fed with the JSON that
Claude Code documents for each hook event."""

import json
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
HOOK = ROOT / "hooks" / "apl_hook.py"
sys.path.insert(0, str(ROOT / "src"))

from apl import ledger, report  # noqa: E402
from apl.cli import main as cli_main  # noqa: E402

REGISTRY = json.loads((ROOT / "examples" / "registry.example.json").read_text())

# Canary values: each is valid for its detector and unique, so any copy on
# disk can be found with a plain substring search.
CANARIES = {
    "email": "canary.person.7731@example.org",
    "iban": "NL91ABNA0417164300",
    "phone": "+31 6 98765432",
    "bsn": "111222333",
    "card": "4111111111111111",
}


@pytest.fixture
def project(tmp_path):
    cfg = tmp_path / ".mcp-privacy"
    cfg.mkdir()
    (cfg / "registry.json").write_text(json.dumps(REGISTRY))
    (cfg / "apl.json").write_text(json.dumps({"purpose": "client-audit"}))
    return tmp_path


def run_hook(project, event: dict) -> subprocess.CompletedProcess:
    env = {**os.environ, "CLAUDE_PROJECT_DIR": str(project)}
    env.pop("APL_LEDGER_DIR", None)
    return subprocess.run([sys.executable, str(HOOK)], input=json.dumps(event), text=True,
                          capture_output=True, env=env, timeout=30)


def pre(tool, tool_input, session="sess-1"):
    return {"session_id": session, "hook_event_name": "PreToolUse", "tool_name": tool,
            "tool_input": tool_input, "tool_use_id": "toolu_1", "cwd": "/tmp", "permission_mode": "default"}


def post(tool, tool_input, response, session="sess-1"):
    return {**pre(tool, tool_input, session), "hook_event_name": "PostToolUse", "tool_response": response}


def ledger_dir(project):
    return project / ".mcp-privacy" / "ledger"


def mail_response():
    text = (f"From: Jan <{CANARIES['email']}>\nPhone {CANARIES['phone']}\n"
            f"Please pay to {CANARIES['iban']}. My bsn is {CANARIES['bsn']}. Card {CANARIES['card']}.")
    return {"content": [{"type": "text", "text": text}]}


def test_records_pre_and_post(project):
    t = "mcp__Microsoft_365__outlook_email_search"
    r1 = run_hook(project, pre(t, {"query": "invoice"}))
    r2 = run_hook(project, post(t, {"query": "invoice"}, mail_response()))
    assert r1.returncode == 0 and r2.returncode == 0
    assert r1.stdout == "" and r2.stdout == ""  # the ledger never answers the host
    recs = list(ledger.read_all(ledger_dir(project)))
    assert [r["event"] for r in recs] == ["pre_tool", "post_tool"]
    rec = recs[1]
    assert rec["server"] == "Microsoft_365" and rec["tool"] == "outlook_email_search"
    assert rec["direction"] == "in" and rec["purpose"] == "client-audit"
    assert rec["recipients"] == ["Anthropic"]
    assert rec["kinds"] == {"bsn": 1, "card": 1, "email": 1, "iban": 1, "phone": 1}
    assert rec["categories"] == {"contact": 2, "financial": 2, "identity": 1}
    assert rec["subjects_estimate"] == 5


def test_no_canary_reaches_disk(project):
    """Evaluation item E2 in miniature: no personal-data value is written anywhere."""
    t = "mcp__Microsoft_365__outlook_email_search"
    for i in range(5):
        run_hook(project, post(t, {"q": CANARIES["email"]}, mail_response(), session=f"s{i}"))
        run_hook(project, {**post(t, {}, None), "hook_event_name": "PostToolUseFailure",
                           "error": f"lookup failed for {CANARIES['email']}"})
    blob = b"".join(p.read_bytes() for p in ledger_dir(project).rglob("*") if p.is_file())
    for kind, value in CANARIES.items():
        for variant in {value, value.replace(" ", ""), value.lower()}:
            assert variant.encode() not in blob, f"{kind} canary found on disk"


def test_unregistered_names_are_digested(project):
    run_hook(project, post("mcp__Jan_Jansen_private__get_notes", {}, {"content": []}))
    rec = list(ledger.read_all(ledger_dir(project)))[-1]
    assert rec["server"].startswith("unregistered:") and "Jansen" not in json.dumps(rec)
    assert rec["processor"] == "unregistered"


def test_chain_verifies_and_detects_tampering(project):
    t = "mcp__Microsoft_365__sharepoint_search"
    for i in range(6):
        run_hook(project, post(t, {"q": i}, {"content": [{"type": "text", "text": "a@b.com"}]}))
    d = ledger_dir(project)
    ok, msg = ledger.verify(d)
    assert ok, msg
    path = d / ledger.LEDGER_FILE
    original = path.read_text().splitlines()

    def write(lines):
        path.write_text("\n".join(lines) + "\n")

    # modification
    tampered = original.copy()
    rec = json.loads(tampered[2]); rec["categories"] = {"contact": 99}
    tampered[2] = json.dumps(rec); write(tampered)
    assert not ledger.verify(d)[0]
    # deletion
    write(original[:2] + original[3:]); assert not ledger.verify(d)[0]
    # reordering
    write([original[1], original[0]] + original[2:]); assert not ledger.verify(d)[0]
    # truncation is only detectable with an anchor
    write(original); anchors = [{"seq": 6, "hash": json.loads(original[5])["hash"]}]
    assert ledger.verify(d, anchors)[0]
    write(original[:4]); assert ledger.verify(d)[0]
    assert not ledger.verify(d, anchors)[0]


def test_concurrent_hooks_keep_chain_intact(project):
    t = "mcp__Microsoft_365__sharepoint_search"
    with ThreadPoolExecutor(8) as ex:
        list(ex.map(lambda i: run_hook(project, post(t, {"q": i}, {"content": []}, session=f"s{i}")), range(24)))
    ok, msg = ledger.verify(ledger_dir(project))
    assert ok, msg
    assert len(list(ledger.read_all(ledger_dir(project)))) == 24


def test_schema_rejects_values():
    base = {"v": 1, "seq": 1, "ts": "2026-12-15T20:00:00Z", "event": "post_tool", "purpose": "x",
            "direction": "in", "prev": ledger.GENESIS}
    ledger.validate_record(base)
    for bad in ({"tool": "send to jan@example.com"}, {"note": "anything"}, {"categories": {"jan": 1}},
                {"purpose": "Jan Jansen"}, {"special_categories": ["diabetes"]}):
        with pytest.raises(ledger.SchemaError):
            ledger.validate_record({**base, **bad})


def test_unspecified_purpose_and_reports(project):
    (project / ".mcp-privacy" / "apl.json").write_text(json.dumps({}))
    run_hook(project, post("mcp__Microsoft_365__outlook_read", {}, mail_response()))
    recs = list(ledger.read_all(ledger_dir(project)))
    assert recs[-1]["purpose"] == "unspecified"
    md = report.art30(recs)
    assert "without a declared purpose" in md and "financial (2 detections)" in md
    assert "To be completed by the controller" in md
    assert "| Microsoft_365 |" in report.dpia_screening(recs)


def test_session_events_and_garbage_input(project):
    run_hook(project, {"session_id": "s", "hook_event_name": "SessionStart", "source": "startup"})
    r = subprocess.run([sys.executable, str(HOOK)], input="not json", text=True, capture_output=True,
                       env={**os.environ, "CLAUDE_PROJECT_DIR": str(project)})
    assert r.returncode == 0  # never breaks the agent
    events = [x["event"] for x in ledger.read_all(ledger_dir(project))]
    assert events == ["session_start", "hook_error"]
    assert ledger.verify(ledger_dir(project))[0]


def test_cli(project, capsys):
    run_hook(project, post("mcp__Microsoft_365__outlook_read", {}, mail_response()))
    d = str(ledger_dir(project))
    assert cli_main(["--ledger-dir", d, "verify"]) == 0
    anchors = project / "anchors.jsonl"
    assert cli_main(["--ledger-dir", d, "anchor", "--to", str(anchors)]) == 0
    assert cli_main(["--ledger-dir", d, "verify", "--anchors", str(anchors)]) == 0
    assert cli_main(["--ledger-dir", d, "report", "art30"]) == 0
    assert "Article 30" in capsys.readouterr().out


def test_gitignore_written(project):
    run_hook(project, {"session_id": "s", "hook_event_name": "SessionStart"})
    assert (ledger_dir(project) / ".gitignore").read_text().strip().endswith("*")
