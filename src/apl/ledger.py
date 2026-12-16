# Copyright 2026 Pekventures B.V.
# SPDX-License-Identifier: Apache-2.0
"""The append-only, hash-chained ledger file and its value-freedom schema.

Chain rule (as in the accompanying paper):

    h_0 = SHA-256("apl-genesis-v1")
    h_i = SHA-256( h_{i-1} || canonical_json(r_i without "hash") )

where r_i contains h_{i-1} in its "prev" field and canonical_json is
RFC 8785-compatible for the value types allowed in a record.
"""

from __future__ import annotations

import json
import os
import re
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from mcp_privacy_core.canon import canonical_json, sha256_hex
from mcp_privacy_core.detect import ALL_DETECTORS, CATEGORIES, SPECIAL_CATEGORIES

try:
    import fcntl  # POSIX only
except ImportError:  # pragma: no cover - Windows
    fcntl = None  # type: ignore

GENESIS = sha256_hex(b"apl-genesis-v1")
LEDGER_FILE = "ledger.jsonl"

EVENTS = {"pre_tool", "post_tool", "tool_failure", "session_start", "session_end", "hook_error"}
DIRECTIONS = {"in", "out", "none"}

_HEX64 = re.compile(r"[0-9a-f]{64}")
_TS = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
_SAFE_ID = re.compile(r"[A-Za-z0-9_.:-]{1,128}")
_PURPOSE = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
_REGISTRY_TEXT = re.compile(r"[^\x00-\x1f]{1,200}")  # controller-authored registry values
_KINDS = set(ALL_DETECTORS) | {"person", "place"}


class SchemaError(ValueError):
    pass


def _require(cond: bool, msg: str) -> None:
    if not cond:
        raise SchemaError(msg)


def _opt_str(rec: dict, key: str, pattern: re.Pattern) -> None:
    v = rec.get(key)
    _require(v is None or (isinstance(v, str) and pattern.fullmatch(v) is not None), f"bad {key}")


def _counts(d: Any, allowed: set) -> bool:
    return isinstance(d, dict) and all(k in allowed and isinstance(v, int) and not isinstance(v, bool) and v >= 0 for k, v in d.items())


ALLOWED_KEYS = {
    "v", "seq", "ts", "event", "session", "purpose", "server", "tool", "direction",
    "processor", "region", "recipients", "categories", "kinds", "special_categories",
    "subjects_estimate", "payload_chars", "unclassified_bytes", "classifier",
    "error", "prev", "hash",
}


def validate_record(rec: dict) -> None:
    """Reject any record that could carry a personal-data value.

    Every string field must come from a fixed vocabulary, match a narrow
    identifier pattern, or come from the controller-authored registry.
    """
    _require(isinstance(rec, dict), "record is not an object")
    extra = set(rec) - ALLOWED_KEYS
    _require(not extra, f"unexpected fields: {sorted(extra)}")
    _require(rec.get("v") == 1, "bad v")
    _require(isinstance(rec.get("seq"), int) and rec["seq"] >= 1, "bad seq")
    _require(isinstance(rec.get("ts"), str) and bool(_TS.fullmatch(rec["ts"])), "bad ts")
    _require(rec.get("event") in EVENTS, "bad event")
    _opt_str(rec, "session", _SAFE_ID)
    _require(isinstance(rec.get("purpose"), str) and bool(_PURPOSE.fullmatch(rec["purpose"])), "bad purpose")
    _opt_str(rec, "server", _SAFE_ID)
    _opt_str(rec, "tool", _SAFE_ID)
    _require(rec.get("direction") in DIRECTIONS, "bad direction")
    for k in ("processor", "region"):
        _opt_str(rec, k, _REGISTRY_TEXT)
    r = rec.get("recipients", [])
    _require(isinstance(r, list) and all(isinstance(x, str) and _REGISTRY_TEXT.fullmatch(x) for x in r), "bad recipients")
    _require(_counts(rec.get("categories", {}), set(CATEGORIES)), "bad categories")
    _require(_counts(rec.get("kinds", {}), _KINDS), "bad kinds")
    sc = rec.get("special_categories", [])
    _require(isinstance(sc, list) and all(x in SPECIAL_CATEGORIES for x in sc), "bad special_categories")
    for k in ("subjects_estimate", "payload_chars", "unclassified_bytes"):
        v = rec.get(k)
        _require(v is None or (isinstance(v, int) and not isinstance(v, bool) and v >= 0), f"bad {k}")
    c = rec.get("classifier")
    if c is not None:
        _require(isinstance(c, dict) and set(c) <= {"version", "detectors", "ner"}, "bad classifier")
        _require(isinstance(c.get("version"), str) and bool(_SAFE_ID.fullmatch(c["version"])), "bad classifier.version")
        _require(isinstance(c.get("detectors"), list) and all(d in _KINDS for d in c["detectors"]), "bad classifier.detectors")
        _require(isinstance(c.get("ner"), bool), "bad classifier.ner")
    _opt_str(rec, "error", re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}"))
    _require(isinstance(rec.get("prev"), str) and bool(_HEX64.fullmatch(rec["prev"])), "bad prev")
    if "hash" in rec:
        _require(isinstance(rec["hash"], str) and bool(_HEX64.fullmatch(rec["hash"])), "bad hash")


def record_hash(rec: dict) -> str:
    body = {k: v for k, v in rec.items() if k != "hash"}
    return sha256_hex(rec["prev"].encode("ascii") + canonical_json(body))


@contextmanager
def _locked(path: Path) -> Iterator[None]:
    lock = path / "ledger.lock"
    fd = os.open(lock, os.O_RDWR | os.O_CREAT, 0o600)
    try:
        if fcntl is not None:
            fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        if fcntl is not None:
            fcntl.flock(fd, fcntl.LOCK_UN)
        os.close(fd)


def _last_line(path: Path) -> str | None:
    if not path.exists() or path.stat().st_size == 0:
        return None
    with open(path, "rb") as f:
        f.seek(0, os.SEEK_END)
        pos = f.tell()
        buf = b""
        while pos > 0:
            step = min(4096, pos)
            pos -= step
            f.seek(pos)
            buf = f.read(step) + buf
            lines = buf.rstrip(b"\n").split(b"\n")
            if len(lines) > 1 or pos == 0:
                return lines[-1].decode("utf-8")
    return None


def head(ledger_dir: Path) -> tuple[int, str]:
    line = _last_line(ledger_dir / LEDGER_FILE)
    if line is None:
        return 0, GENESIS
    last = json.loads(line)
    return int(last["seq"]), str(last["hash"])


def append(ledger_dir: Path, fields: dict) -> dict:
    """Validate, chain and append one record. Returns the stored record."""
    path = ledger_dir / LEDGER_FILE
    with _locked(ledger_dir):
        seq, prev = head(ledger_dir)
        rec = {"v": 1, "seq": seq + 1, **fields, "prev": prev}
        validate_record(rec)
        rec["hash"] = record_hash(rec)
        line = json.dumps(rec, ensure_ascii=False, separators=(",", ":"), sort_keys=True)
        fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, 0o600)
        with os.fdopen(fd, "a", encoding="utf-8") as f:
            f.write(line + "\n")
            f.flush()
            os.fsync(f.fileno())
    return rec


def read_all(ledger_dir: Path) -> Iterator[dict]:
    path = ledger_dir / LEDGER_FILE
    if not path.exists():
        return
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            line = line.strip()
            if line:
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    yield {"__unparseable_line__": n}


def verify(ledger_dir: Path, anchors: list[dict] | None = None) -> tuple[bool, str]:
    """Recompute the chain. Returns (ok, message)."""
    prev = GENESIS
    expected_seq = 1
    by_seq: dict[int, str] = {}
    for rec in read_all(ledger_dir):
        if "__unparseable_line__" in rec:
            return False, f"line {rec['__unparseable_line__']} is not valid JSON"
        s = rec.get("seq")
        if s != expected_seq:
            return False, f"sequence break: expected {expected_seq}, found {s}"
        if rec.get("prev") != prev:
            return False, f"record {s}: prev does not match the hash of record {s - 1}"
        try:
            validate_record(rec)
        except SchemaError as e:
            return False, f"record {s}: schema violation ({e})"
        if record_hash(rec) != rec.get("hash"):
            return False, f"record {s}: hash mismatch (record was modified)"
        by_seq[s] = rec["hash"]
        prev = rec["hash"]
        expected_seq += 1
    for a in anchors or []:
        s, h = a.get("seq"), a.get("hash")
        if s not in by_seq:
            return False, f"anchor for record {s} exists but the ledger has only {expected_seq - 1} records (truncated?)"
        if by_seq[s] != h:
            return False, f"anchor for record {s} does not match the ledger (rewritten?)"
    n = expected_seq - 1
    return True, f"OK: {n} records, chain intact" + (f", {len(anchors)} anchors match" if anchors else "")
