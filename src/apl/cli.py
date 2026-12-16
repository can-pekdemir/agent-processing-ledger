# Copyright 2026 Pekventures B.V.
# SPDX-License-Identifier: Apache-2.0
"""Command-line interface: python -m apl <command>."""

from __future__ import annotations

import argparse
import hashlib
import hmac
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import __version__, ledger, report
from .settings import install_salt, load_settings


def _dir(args) -> Path:
    return Path(args.ledger_dir) if args.ledger_dir else load_settings().ledger_dir


def _anchors(path: str | None) -> list[dict]:
    if not path:
        return []
    out = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.strip():
            out.append(json.loads(line))
    return out


def cmd_verify(args) -> int:
    ok, msg = ledger.verify(_dir(args), _anchors(args.anchors))
    print(msg)
    return 0 if ok else 1


def cmd_anchor(args) -> int:
    d = _dir(args)
    seq, h = ledger.head(d)
    entry = {"seq": seq, "hash": h, "anchored_at": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}
    line = json.dumps(entry)
    if args.to:
        with open(args.to, "a", encoding="utf-8") as f:
            f.write(line + "\n")
        print(f"anchored record {seq} to {args.to}")
    else:
        print(line)
    return 0


def cmd_report(args) -> int:
    recs = list(ledger.read_all(_dir(args)))
    fn = {"art30": report.art30, "dpia": report.dpia_screening}[args.kind]
    out = fn(recs, args.since, args.until)
    if args.output:
        Path(args.output).write_text(out, encoding="utf-8")
        print(f"wrote {args.output}")
    else:
        print(out)
    return 0


def cmd_tail(args) -> int:
    recs = list(ledger.read_all(_dir(args)))
    for r in recs[-args.n:]:
        print(json.dumps(r, ensure_ascii=False))
    return 0


def cmd_digest(args) -> int:
    salt = install_salt(_dir(args))
    print("unregistered:" + hmac.new(salt, args.name.encode("utf-8"), hashlib.sha256).hexdigest()[:16])
    return 0


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="apl", description="Agent Processing Ledger (experimental prototype)")
    p.add_argument("--version", action="version", version=f"apl {__version__}")
    p.add_argument("--ledger-dir", help="ledger directory (default: <project>/.mcp-privacy/ledger)")
    sub = p.add_subparsers(dest="cmd", required=True)

    v = sub.add_parser("verify", help="recompute the hash chain and check anchors")
    v.add_argument("--anchors", help="file with anchor lines written by 'apl anchor --to'")
    v.set_defaults(fn=cmd_verify)

    a = sub.add_parser("anchor", help="print or store the current chain head")
    a.add_argument("--to", help="append the anchor to this file (keep it somewhere the agent user cannot change)")
    a.set_defaults(fn=cmd_anchor)

    r = sub.add_parser("report", help="generate a draft report")
    r.add_argument("kind", choices=["art30", "dpia"])
    r.add_argument("--since", help="ISO timestamp, e.g. 2026-12-01T00:00:00Z")
    r.add_argument("--until")
    r.add_argument("-o", "--output")
    r.set_defaults(fn=cmd_report)

    t = sub.add_parser("tail", help="show the last records")
    t.add_argument("-n", type=int, default=10)
    t.set_defaults(fn=cmd_tail)

    d = sub.add_parser("digest", help="show the digest under which an unregistered server or tool name is recorded")
    d.add_argument("name")
    d.set_defaults(fn=cmd_digest)

    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
