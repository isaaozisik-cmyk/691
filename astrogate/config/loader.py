"""JSON config loader used by new modular services."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, Mapping, MutableMapping, Optional

from .defaults import DEFAULTS


def merge_defaults(data: Optional[MutableMapping[str, Any]] = None, defaults: Mapping[str, Any] = DEFAULTS) -> Dict[str, Any]:
    merged = dict(data or {})
    for key, value in defaults.items():
        merged.setdefault(key, value)
    return merged


def load_config(path: str | Path = "scanner_config.json", with_defaults: bool = True) -> Dict[str, Any]:
    p = Path(path)
    try:
        data = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except Exception:
        data = {}
    return merge_defaults(data) if with_defaults else dict(data)


def save_config(data: Mapping[str, Any], path: str | Path = "scanner_config.json") -> None:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(dict(data), ensure_ascii=False, indent=2), encoding="utf-8")
