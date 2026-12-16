# Copyright 2026 Pekventures B.V.
# SPDX-License-Identifier: Apache-2.0
"""Claude Code hook entry point.

Reads the hook event from stdin, classifies the tool payload in memory,
and appends a value-free record. It never prints to stdout, never blocks
a tool call, and always exits 0: the ledger observes, it does not decide.
"""

from __future__ import annotations

import hashlib
import hmac
import re
import sys
from datetime import datetime, timezone

from mcp_privacy_core import __version__ as CORE_VERSION
from mcp_privacy_core.detect import classify
from mcp_privacy_core.hookio import read_input
from mcp_privacy_core.registry import split_tool_name

from . import ledger
from .settings import ensure_ledger_dir, install_salt, load_settings

_SAFE = re.compile(r"[A-Za-z0-9_.:-]{1,128}")
_EVENT_MAP = {
    "PreToolUse": ("pre_tool", "out", "tool_input"),
    "PostToolUse": ("post_tool", "in", "tool_response"),
    "PostToolUseFailure": ("tool_failure", "in", "error"),
    "SessionStart": ("session_start", "none", None),
    "SessionEnd": ("session_end", "none", None),
}


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _digest(salt: bytes, name: str) -> str:
    return "unregistered:" + hmac.new(salt, name.encode("utf-8"), hashlib.sha256).hexdigest()[:16]


def _safe(value, salt: bytes) -> str | None:
    if value is None:
        return None
    s = str(value)
    return s if _SAFE.fullmatch(s) else _digest(salt, s)


def build_record(data: dict, settings, salt: bytes) -> dict:
    event, direction, payload_key = _EVENT_MAP[data.get("hook_event_name", "")]
    rec: dict = {
        "ts": _now(),
        "event": event,
        "session": _safe(data.get("session_id"), salt),
        "purpose": settings.purpose,
        "direction": direction,
    }
    if payload_key is None:
        return rec

    tool_name = str(data.get("tool_name", ""))
    info = settings.registry.lookup(tool_name)
    server, tool = split_tool_name(tool_name)
    if info.known:
        rec["server"] = _safe(server, salt) if server is not None else None
        rec["tool"] = _safe(tool, salt)
    else:
        # Names chosen by an unregistered server could carry anything; digest them.
        rec["server"] = _digest(salt, server) if server is not None else None
        rec["tool"] = _digest(salt, tool) if server is not None else _safe(tool, salt)
    rec["processor"] = info.processor if info.known else "unregistered"
    rec["region"] = info.region
    model = settings.registry.model_provider.get("processor")
    if direction == "in":
        rec["recipients"] = [model] if model else []
    else:
        rec["recipients"] = [rec["processor"]] if rec["processor"] else []

    payload = data.get(payload_key)
    c = classify(payload, settings.detection)
    rec["categories"] = c.counts
    rec["kinds"] = c.kinds
    rec["special_categories"] = c.special_categories
    rec["subjects_estimate"] = c.distinct_values() if settings.subject_estimate else None
    rec["payload_chars"] = c.text_chars
    rec["unclassified_bytes"] = c.unclassified_bytes
    rec["classifier"] = {"version": CORE_VERSION, "detectors": list(c.detectors), "ner": c.ner}
    return rec


def main(stdin=None) -> int:
    settings = None
    try:
        data = read_input(stdin)
        if data.get("hook_event_name") not in _EVENT_MAP:
            return 0
        settings = load_settings()
        ensure_ledger_dir(settings.ledger_dir)
        salt = install_salt(settings.ledger_dir)
        ledger.append(settings.ledger_dir, build_record(data, settings, salt))
    except Exception as e:  # never break the agent; record that something failed
        try:
            if settings is None:
                settings = load_settings()
            ensure_ledger_dir(settings.ledger_dir)
            name = type(e).__name__
            ledger.append(settings.ledger_dir, {
                "ts": _now(), "event": "hook_error", "purpose": settings.purpose,
                "direction": "none", "error": name if re.fullmatch(r"[A-Za-z_]\w{0,63}", name) else "Exception",
            })
        except Exception:
            pass
        sys.stderr.write(f"apl: hook error ({type(e).__name__}); a hook_error record was written if possible\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
