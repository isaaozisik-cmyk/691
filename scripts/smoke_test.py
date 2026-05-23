"""Fast smoke test for the merged modular repository."""
from __future__ import annotations

import json
import os
import py_compile
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.chdir(ROOT)
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))


def compile_all() -> None:
    for path in ROOT.rglob("*.py"):
        if "__pycache__" in path.parts:
            continue
        py_compile.compile(str(path), doraise=True)


def main() -> int:
    compile_all()
    import portal_app
    import astrogate_quant_v6 as qv6
    from astrogate.services.quant_v69_service import run_v69_demo, v69_health

    demo = run_v69_demo(symbol_count=2)
    result = {
        "ok": bool(demo.get("ok")),
        "routes": len(portal_app.APP.routes),
        "v69_health": v69_health(),
        "has_v69_health_route": any(getattr(r, "path", "") == "/api/v69/health" for r in portal_app.APP.routes),
        "has_v69_dashboard": any(getattr(r, "path", "") == "/v69" for r in portal_app.APP.routes),
        "legacy_quant_ready": hasattr(qv6, "run_direct_quant_scan"),
        "demo_decisions": (demo.get("report") or {}).get("symbol_decisions", [])[:2],
    }
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] and result["has_v69_health_route"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
