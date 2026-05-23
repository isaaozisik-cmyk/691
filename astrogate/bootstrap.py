"""Runtime bootstrap helpers for local, Colab and GitHub Actions runs."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict, Optional

from .config.loader import merge_defaults


def project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def ensure_runtime_environment(config_path: Optional[str | Path] = None) -> Path:
    """Ensure scanner_config exists, contains v6.9 defaults and env points to it."""
    root = project_root()
    path = Path(config_path or os.environ.get("SCANNER_CONFIG_PATH") or root / "scanner_config.json")
    if not path.is_absolute():
        path = (root / path).resolve()
    if not path.exists():
        example = root / "scanner_config.example.json"
        data: Dict[str, Any] = {}
        if example.exists():
            try:
                data = json.loads(example.read_text(encoding="utf-8"))
            except Exception:
                data = {}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(merge_defaults(data), ensure_ascii=False, indent=2), encoding="utf-8")
    else:
        try:
            current = json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            current = {}
        merged = merge_defaults(current)
        if merged != current:
            path.write_text(json.dumps(merged, ensure_ascii=False, indent=2), encoding="utf-8")
    os.environ["SCANNER_CONFIG_PATH"] = str(path)
    os.environ.setdefault("PORT", str(merge_defaults({}).get("PORT", 8000)))
    return path
