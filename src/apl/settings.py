# Copyright 2026 Pekventures B.V.
# SPDX-License-Identifier: Apache-2.0
"""Where the ledger lives and how it is configured.

Per project, both privacy tools share the directory ``<project>/.mcp-privacy``:

    .mcp-privacy/registry.json   connector registry (shared with the enforcer)
    .mcp-privacy/apl.json        ledger settings (purpose, detection options)
    .mcp-privacy/ledger/         the ledger itself (git-ignored automatically)
"""

from __future__ import annotations

import os
import re
import secrets
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from mcp_privacy_core.config import find_first, find_registry, load_structured, project_config_dir
from mcp_privacy_core.registry import Registry

PURPOSE_RE = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")
UNSPECIFIED = "unspecified"

PLUGIN_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_REGISTRY = PLUGIN_ROOT / "config" / "registry.default.json"


@dataclass
class Settings:
    ledger_dir: Path
    purpose: str = UNSPECIFIED
    detection: dict = field(default_factory=dict)
    subject_estimate: bool = True
    registry: Registry = field(default_factory=Registry)


def _valid_purpose(value: Any, allowed: list | None) -> str:
    if not isinstance(value, str) or not PURPOSE_RE.fullmatch(value):
        return UNSPECIFIED
    if allowed is not None and value not in allowed:
        return UNSPECIFIED
    return value


def load_settings() -> Settings:
    cfg_dir = project_config_dir()
    cfg_path = find_first(cfg_dir / "apl.json", cfg_dir / "apl.yaml", cfg_dir / "apl.yml")
    cfg: dict = dict(load_structured(cfg_path) or {}) if cfg_path else {}
    unknown = set(cfg) - {"purpose", "purposes", "ledger_dir", "detection", "subject_estimate", "$comment"}
    if unknown:
        raise ValueError(f"apl config: unknown keys {sorted(unknown)}")

    ledger_dir = Path(os.environ.get("APL_LEDGER_DIR") or cfg.get("ledger_dir") or (cfg_dir / "ledger"))
    allowed = cfg.get("purposes")
    purpose = _valid_purpose(os.environ.get("APL_PURPOSE") or cfg.get("purpose"), allowed)

    reg_path = find_registry(DEFAULT_REGISTRY if DEFAULT_REGISTRY.is_file() else None)
    registry = Registry.load(reg_path) if reg_path else Registry()

    return Settings(
        ledger_dir=ledger_dir,
        purpose=purpose,
        detection=dict(cfg.get("detection") or {}),
        subject_estimate=bool(cfg.get("subject_estimate", True)),
        registry=registry,
    )


def ensure_ledger_dir(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    try:
        os.chmod(path, 0o700)
    except OSError:
        pass
    gi = path / ".gitignore"
    if not gi.exists():
        gi.write_text("# The ledger is a record about the people using the agent.\n# Keep it out of version control.\n*\n")
    return path


def install_salt(ledger_dir: Path) -> bytes:
    """Per-installation random salt used to digest unregistered server and tool names."""
    p = ledger_dir / "salt"
    if not p.exists():
        fd = os.open(p, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w") as f:
            f.write(secrets.token_hex(32))
    return bytes.fromhex(p.read_text().strip())
