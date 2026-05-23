"""Scanner service facade around the legacy v6.8 scanner/terminal functions."""
from __future__ import annotations

from typing import Any, Dict, Optional, Sequence

from astrogate.legacy import astrogate_quant_v6 as qv6


def run_direct_scan(
    exchange: str = "okx",
    max_pairs: int = 6000,
    include_orderbook: bool = True,
    intervals: Sequence[str] = ("15m", "1h", "4h", "1d"),
    **kwargs: Any,
) -> Dict[str, Any]:
    return qv6.run_direct_quant_scan(
        exchange=exchange,
        max_pairs=max_pairs,
        include_orderbook=include_orderbook,
        intervals=tuple(intervals),
        **kwargs,
    )


def build_quant_terminal(**kwargs: Any) -> Dict[str, Any]:
    return qv6.build_quant_terminal(**kwargs)


def candidates_to_csv(payload: Dict[str, Any]) -> str:
    return qv6.candidates_to_csv(payload)


def read_legacy_state() -> Dict[str, Any]:
    try:
        from astrogate.legacy import gate_scanner_app as gate
        return gate.STATE.read()
    except Exception:
        return {}
