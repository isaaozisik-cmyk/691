"""v6.9 analyst/strategist/risk/regime/fusion orchestration service."""
from __future__ import annotations

import hashlib
import math
from dataclasses import asdict, is_dataclass
from typing import Any, Dict, Iterable, List, Mapping, Optional, Sequence

import numpy as np
import pandas as pd

from astrogate import __version__
from astrogate.analytics.v69 import (
    AnalystConfig,
    FusionConfig,
    FusionEngine,
    RegimeConfig,
    RiskConfig,
    StrategistConfig,
)
from astrogate.config.loader import load_config


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None:
            return default
        out = float(value)
        if math.isnan(out) or math.isinf(out):
            return default
        return out
    except Exception:
        return default


def to_jsonable(value: Any) -> Any:
    if hasattr(value, "to_dict") and callable(value.to_dict):
        return to_jsonable(value.to_dict())
    if is_dataclass(value):
        return to_jsonable(asdict(value))
    if isinstance(value, dict):
        return {str(k): to_jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [to_jsonable(v) for v in value]
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        f = float(value)
        return None if math.isnan(f) or math.isinf(f) else f
    if isinstance(value, (np.ndarray,)):
        return to_jsonable(value.tolist())
    if isinstance(value, (pd.Timestamp,)):
        return value.isoformat()
    if isinstance(value, (pd.Series, pd.DataFrame)):
        return to_jsonable(value.tail(50).to_dict())
    if isinstance(value, float) and (math.isnan(value) or math.isinf(value)):
        return None
    return value


def stable_seed(text: str, extra: int = 0) -> int:
    h = hashlib.sha256(str(text).encode("utf-8")).hexdigest()
    return (int(h[:12], 16) + int(extra)) % (2**32 - 1)


def make_synthetic_ohlcv(
    n: int = 500,
    mu: float = 0.00015,
    sigma: float = 0.010,
    seed: int = 7,
    start_price: float = 100.0,
    freq: str = "1h",
) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rets = rng.normal(mu, max(1e-6, sigma), size=n)
    close = max(1e-8, start_price) * np.exp(np.cumsum(rets))
    noise = rng.normal(0.0, max(1e-6, sigma) / 2.0, size=(n, 3))
    high = close * (1.0 + np.abs(noise[:, 0]))
    low = close * (1.0 - np.abs(noise[:, 1]))
    open_ = close * (1.0 + noise[:, 2] / 2.0)
    volume = rng.gamma(2.0, 1000.0, size=n)
    idx = pd.date_range("2025-01-01", periods=n, freq=freq)
    return pd.DataFrame({"open": open_, "high": high, "low": low, "close": close, "volume": volume}, index=idx)


def chart_tail_to_ohlcv(chart_tail: Any, min_rows: int = 80) -> Optional[pd.DataFrame]:
    if not isinstance(chart_tail, list) or len(chart_tail) < min_rows:
        return None
    rows: List[Dict[str, float]] = []
    for item in chart_tail:
        if not isinstance(item, Mapping):
            continue
        c = _safe_float(item.get("close", item.get("c", item.get("price"))), 0.0)
        if c <= 0:
            continue
        o = _safe_float(item.get("open", item.get("o")), c)
        h = _safe_float(item.get("high", item.get("h")), max(o, c))
        l = _safe_float(item.get("low", item.get("l")), min(o, c))
        v = _safe_float(item.get("volume", item.get("v")), 1000.0)
        rows.append({"open": o, "high": max(h, o, c), "low": min(l, o, c), "close": c, "volume": max(0.0, v)})
    if len(rows) < min_rows:
        return None
    return pd.DataFrame(rows, index=pd.date_range("2025-01-01", periods=len(rows), freq="1h"))


def row_to_symbol_input(row: Mapping[str, Any], idx: int = 0) -> Dict[str, Any]:
    symbol = str(row.get("symbol") or row.get("pair") or row.get("currency_pair") or f"ROW_{idx}")
    price = _safe_float(row.get("last", row.get("price", row.get("close"))), 100.0)
    score = _safe_float(row.get("strategy_score", row.get("final_score", row.get("opportunity_score", row.get("signal_score")))), 55.0)
    hazard = _safe_float(row.get("hazard_score"), 50.0)
    trend_mu = (score - 50.0) / 100000.0
    sigma = 0.006 + min(0.040, max(0.0, hazard) / 100.0 * 0.025)
    chart_df = chart_tail_to_ohlcv(row.get("chart_tail"), min_rows=80)
    source = "chart_tail" if chart_df is not None else "synthetic_proxy_from_legacy_scores"
    if chart_df is None:
        base_seed = stable_seed(symbol, idx)
        df_1h = make_synthetic_ohlcv(500, mu=trend_mu, sigma=sigma, seed=base_seed, start_price=price or 100.0, freq="1h")
        df_4h = make_synthetic_ohlcv(220, mu=trend_mu * 4.0, sigma=sigma * 1.15, seed=base_seed + 11, start_price=price or 100.0, freq="4h")
    else:
        df_1h = chart_df
        df_4h = chart_df.resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()
    return {
        "symbol": symbol,
        "ohlcv_by_tf": {"1h": df_1h, "4h": df_4h},
        "close": df_1h["close"],
        "v68_scores": {
            "strategy_score": score,
            "hazard_score": hazard,
            "liquidity_score": _safe_float(row.get("liquidity_score"), 50.0),
        },
        "data_source": source,
    }


def make_fusion_engine(config_path: str = "scanner_config.json") -> FusionEngine:
    cfg = load_config(config_path)
    fusion_cfg = FusionConfig(
        min_analyst_composite=_safe_float(cfg.get("ASTROGATE_V69_MIN_ANALYST_COMPOSITE"), 60.0),
        min_analyst_confidence=_safe_float(cfg.get("ASTROGATE_V69_MIN_ANALYST_CONFIDENCE"), 0.40),
        go_threshold=_safe_float(cfg.get("ASTROGATE_V69_GO_THRESHOLD"), 72.0),
        wait_threshold=_safe_float(cfg.get("ASTROGATE_V69_WAIT_THRESHOLD"), 55.0),
    )
    strategist_cfg = StrategistConfig(
        account_equity_usd=_safe_float(cfg.get("ASTROGATE_V69_DEFAULT_ACCOUNT_EQUITY_USD"), 10000.0)
    )
    return FusionEngine(
        fusion_cfg=fusion_cfg,
        analyst_cfg=AnalystConfig(),
        strategist_cfg=strategist_cfg,
        risk_cfg=RiskConfig(),
        regime_cfg=RegimeConfig(),
    )


def run_v69_demo(symbol_count: int = 3, account_equity_usd: float = 10000.0) -> Dict[str, Any]:
    symbols = ["BTC_USDT", "ETH_USDT", "SOL_USDT", "LINK_USDT", "AVAX_USDT"][: max(1, int(symbol_count))]
    inputs: List[Dict[str, Any]] = []
    for i, symbol in enumerate(symbols):
        df_1h = make_synthetic_ohlcv(520, mu=0.00025 + i * 0.00003, sigma=0.008 + i * 0.001, seed=10 + i, start_price=100 + i * 20)
        df_4h = make_synthetic_ohlcv(240, mu=0.0008 + i * 0.00005, sigma=0.012 + i * 0.001, seed=110 + i, start_price=100 + i * 20, freq="4h")
        inputs.append({
            "symbol": symbol,
            "ohlcv_by_tf": {"1h": df_1h, "4h": df_4h},
            "close": df_1h["close"],
            "v68_scores": {"strategy_score": 72.0 - i, "hazard_score": 40.0 + i * 3, "liquidity_score": 60.0 + i * 2},
            "data_source": "synthetic_demo",
        })
    benchmark = make_synthetic_ohlcv(520, mu=0.0002, sigma=0.009, seed=99, start_price=50000)
    engine = make_fusion_engine()
    report = engine.decide_portfolio(inputs, account_equity_usd=account_equity_usd, benchmark_ohlcv=benchmark)
    return {
        "ok": True,
        "version": __version__,
        "source": "synthetic_demo",
        "report": to_jsonable(report),
        "quality_notes_tr": [
            "Bu endpoint entegrasyon/duman testi için sentetik veri kullanır.",
            "Gerçek piyasa kararı için v6.8 scanner çıktısı ve/veya gerçek OHLCV bağlanmalıdır.",
        ],
    }


def run_v69_from_rows(rows: Sequence[Mapping[str, Any]], limit: int = 8, account_equity_usd: float = 10000.0) -> Dict[str, Any]:
    selected = list(rows or [])[: max(1, int(limit))]
    inputs = [row_to_symbol_input(row, i) for i, row in enumerate(selected)]
    if not inputs:
        return {"ok": False, "version": __version__, "error": "legacy row bulunamadı", "report": None}
    benchmark = inputs[0]["ohlcv_by_tf"].get("1h")
    engine = make_fusion_engine()
    report = engine.decide_portfolio(inputs, account_equity_usd=account_equity_usd, benchmark_ohlcv=benchmark)
    return {
        "ok": True,
        "version": __version__,
        "source": "legacy_state_rows",
        "symbols": [item["symbol"] for item in inputs],
        "data_sources": {item["symbol"]: item.get("data_source") for item in inputs},
        "report": to_jsonable(report),
        "quality_notes_tr": [
            "chart_tail yeterliyse OHLCV olarak kullanılır; yetersizse skor tabanlı sentetik proxy üretilir.",
            "Proxy OHLCV karar doğruluğu kanıtı değildir; amaç v6.9 karar zincirini mevcut v6.8 state ile çalıştırmaktır.",
        ],
    }


def run_v69_from_legacy_state(limit: int = 8) -> Dict[str, Any]:
    try:
        from astrogate.services.scanner_service import read_legacy_state
        state = read_legacy_state()
    except Exception:
        state = {}
    rows = state.get("consensus") or []
    if not rows:
        # Fallback: try rows from timeframes.
        tf = state.get("timeframes") or {}
        for _, tf_rows in tf.items():
            if tf_rows:
                rows = tf_rows
                break
    return run_v69_from_rows(rows, limit=limit)


def v69_health() -> Dict[str, Any]:
    return {
        "ok": True,
        "version": __version__,
        "modules": ["analyst", "strategist", "risk_engine", "regime", "backtest", "fusion"],
        "architecture": "v6.8 legacy scanner/portal isolated under astrogate.legacy; v6.9 quant layer exposed through astrogate.services",
        "fixes": {
            "drawdown_scoring": "large drawdown is penalized",
            "ema_cross_warmup": "flat until fast and slow EMA are available",
        },
    }
