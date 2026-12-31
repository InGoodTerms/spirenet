"""Fail-closed local validation-seed loading. Never returns raw seeds in errors."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

_ALPHABET = frozenset("0123456789ABCDEFGHJKLMNPQRSTUVWXYZ")


def _unique_object(pairs):
    obj = {}
    for key, value in pairs:
        if key in obj:
            raise ValueError("ambiguous duplicate JSON object key")
        obj[key] = value
    return obj


def read_panel_seeds(path: Path) -> frozenset[str]:
    """Read nonempty, unique, canonical 12-character game seeds or raise."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"), object_pairs_hook=_unique_object)
    except (OSError, UnicodeError, ValueError):
        raise ValueError(f"cannot read evaluation panel: {path.name}") from None
    if not isinstance(data, dict) or not isinstance(data.get("seeds"), list) or not data["seeds"]:
        raise ValueError(f"evaluation panel has no nonempty seed list: {path.name}")
    out: set[str] = set()
    for raw in data["seeds"]:
        if not isinstance(raw, str):
            raise ValueError(f"invalid seed in evaluation panel: {path.name}")
        seed = raw.upper().replace("O", "0").replace("I", "1").strip()
        if len(seed) != 12 or not set(seed) <= _ALPHABET:
            raise ValueError(f"invalid seed in evaluation panel: {path.name}")
        if seed in out:
            raise ValueError(f"duplicate canonical seed in evaluation panel: {path.name}")
        out.add(seed)
    return frozenset(out)


def registered_panel_seeds(directory: Path, required: Iterable[str] = ()) -> frozenset[str]:
    """Union local panels; refuse absent explicitly registered names or invalid JSON."""
    required = tuple(required)
    for name in required:
        if (not isinstance(name, str) or not name.endswith(".json")
                or name in (".json", "..json") or Path(name).name != name
                or "\\" in name):
            raise ValueError("required evaluation panel must be a JSON filename")
    if len(set(required)) != len(required):
        raise ValueError("duplicate required evaluation panel filename")
    if not directory.is_dir():
        if required or directory.exists() or directory.is_symlink():
            raise ValueError("registered evaluation panel directory missing or invalid")
        return frozenset()
    # Directory enumeration errors must propagate (never become an empty exclusion).
    files = {p.name: p for p in directory.iterdir() if p.name.endswith(".json")}
    missing = set(required) - files.keys()
    if missing:
        raise ValueError("required evaluation panels missing: " + ", ".join(sorted(missing)))
    out: set[str] = set()
    for name in sorted(files):
        out.update(read_panel_seeds(files[name]))
    return frozenset(out)
