"""Verify that the Colab notebook path does not depend on external tunnel tools."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def main() -> int:
    cfg = json.loads((ROOT / "scanner_config.json").read_text(encoding="utf-8"))
    bad_prefixes = ("TUNNEL_", "CLOUD" + "FLARE", "PING" + "GY_", "LOCAL" + "HOSTRUN_")
    bad_keys = [k for k in cfg if k.startswith(bad_prefixes)]
    assert not bad_keys, f"external tunnel keys remain: {bad_keys}"
    assert cfg.get("COLAB_PUBLIC_ACCESS_MODE") == "colab_proxy"
    assert cfg.get("COLAB_DISABLE_EXTERNAL_TUNNELS") is True
    nb = ROOT / "notebooks" / "AstroGate_v6_9_2_GitHub_ColabProxy.ipynb"
    if nb.exists():
        txt = nb.read_text(encoding="utf-8").lower()
        forbidden = ["cloud" + "flared", "try" + "cloud" + "flare", "local" + "tunnel", "ping" + "gy", "local" + "host.run"]
        hits = [x for x in forbidden if x in txt]
        assert not hits, f"notebook contains external tunnel references: {hits}"
    print({"ok": True, "access_mode": cfg.get("COLAB_PUBLIC_ACCESS_MODE"), "external_tunnel": False})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
