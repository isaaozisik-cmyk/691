"""Central defaults for the modular v6.9.1 layer."""
from __future__ import annotations

DEFAULTS = {
    "ASTROGATE_ARCHITECTURE": "modular_v6_9_1",
    "ASTROGATE_V69_ENABLED": True,
    "ASTROGATE_V69_DEFAULT_ACCOUNT_EQUITY_USD": 10000.0,
    "ASTROGATE_V69_GO_THRESHOLD": 72.0,
    "ASTROGATE_V69_WAIT_THRESHOLD": 55.0,
    "ASTROGATE_V69_MIN_ANALYST_COMPOSITE": 60.0,
    "ASTROGATE_V69_MIN_ANALYST_CONFIDENCE": 0.40,
    "ASTROGATE_V69_STATE_FUSION_LIMIT": 8,
    "ASTROGATE_V69_PROXY_OHLCV_POLICY": "use_chart_tail_when_available_else_marked_synthetic_proxy",
}
