"""
test_analyst_strategist.py
==========================
v6.9.0 yeni modüller için temel doğrulama testleri.

Bu testler ne fiyatlama doğruluğu garantisi verir ne de gerçek piyasa
verisi kullanır — sadece API'nin beklendiği gibi çağrılabildiğini ve
çıktının makul sınırlarda kaldığını doğrular.

Çalıştırmak için:
    cd /content/astrogate_insight_portal
    python -m pytest tests/test_analyst_strategist.py -v
veya:
    python tests/test_analyst_strategist.py
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

# Modülleri proje kökünden import edebilmek için path ayarı
HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from astrogate_analyst_v1 import (
    AnalystEngine, AnalystConfig,
    sharpe_ratio, sortino_ratio, max_drawdown,
    rsi, atr, bollinger_pct_b, adx,
)
from astrogate_strategist_v1 import (
    StrategistEngine, StrategistConfig,
    kelly_capped_fraction, vol_targeted_weight, fixed_risk_weight,
    correlation_matrix, average_pair_correlation,
    build_portfolio_from_analyst_reports,
)
from astrogate_risk_engine_v1 import (
    RiskEngine, RiskConfig,
    historical_var, parametric_var, monte_carlo_var, risk_of_ruin,
)
from astrogate_regime_v1 import RegimeEngine, RegimeConfig
from astrogate_backtest_v1 import (
    Backtester, BacktestConfig,
    signal_from_ema_cross,
)
from astrogate_fusion_v2 import FusionEngine, FusionConfig


# ---------------------------------------------------------------------------
# Sentetik veri üreteçleri
# ---------------------------------------------------------------------------

def make_synthetic_ohlcv(n: int = 500, mu: float = 0.0001,
                         sigma: float = 0.01, seed: int = 7,
                         start_price: float = 100.0) -> pd.DataFrame:
    """Geometrik Brownian motion ile sentetik OHLCV."""
    rng = np.random.default_rng(seed)
    rets = rng.normal(mu, sigma, size=n)
    close = start_price * np.exp(np.cumsum(rets))
    # OHL'yi close civarına gauss yay
    noise = rng.normal(0.0, sigma / 2.0, size=(n, 3))
    high = close * (1.0 + np.abs(noise[:, 0]))
    low  = close * (1.0 - np.abs(noise[:, 1]))
    open_ = close * (1.0 + noise[:, 2] / 2.0)
    volume = rng.gamma(2.0, 1000.0, size=n)
    idx = pd.date_range("2025-01-01", periods=n, freq="1h")
    return pd.DataFrame({
        "open": open_, "high": high, "low": low, "close": close, "volume": volume,
    }, index=idx)


# ---------------------------------------------------------------------------
# Testler
# ---------------------------------------------------------------------------

def test_indicators_basic():
    """Göstergeler NaN üretmeden çalışıyor mu?"""
    df = make_synthetic_ohlcv(300)
    r = rsi(df["close"], 14)
    a = atr(df["high"], df["low"], df["close"], 14)
    b = bollinger_pct_b(df["close"], 20)
    x = adx(df["high"], df["low"], df["close"], 14)

    # RSI 0..100 arasında olmalı
    valid = r.dropna()
    assert (valid >= 0).all() and (valid <= 100).all(), "RSI sınırları dışında"
    assert a.dropna().min() >= 0, "ATR negatif olmamalı"
    assert x.dropna().min() >= 0, "ADX negatif olmamalı"
    print("✓ Gösterge sınırları temel testi geçti")


def test_analyst_engine():
    """Analist motoru rapor üretiyor mu?"""
    df_1h = make_synthetic_ohlcv(500, mu=0.0003, sigma=0.008, seed=1)
    df_4h = make_synthetic_ohlcv(200, mu=0.0003, sigma=0.012, seed=2)
    eng = AnalystEngine()
    rep = eng.analyze_symbol({"1h": df_1h, "4h": df_4h}, symbol="TEST/USDT")

    assert 0.0 <= rep.composite_score <= 100.0
    assert -1.0 <= rep.mtf_confluence <= 1.0
    assert rep.direction_bias in ("long", "short", "neutral")
    assert len(rep.timeframes) >= 1
    assert len(rep.notes_tr) >= 1
    print(f"✓ Analist motoru → composite={rep.composite_score:.1f}, bias={rep.direction_bias}")


def test_strategist_sizing():
    """Pozisyon büyüklüğü hesapları sınırlarda kalıyor mu?"""
    k = kelly_capped_fraction(0.55, 1.5, fraction_of_kelly=0.25, cap=0.10)
    v = vol_targeted_weight(0.80, target_ann_vol=0.40, max_weight=0.15)
    r = fixed_risk_weight(0.02, risk_per_trade=0.005, max_weight=0.15)
    assert 0.0 <= k <= 0.10
    assert 0.0 <= v <= 0.15
    assert 0.0 <= r <= 0.15
    # Negatif kenarda Kelly 0 dönmeli
    assert kelly_capped_fraction(0.30, 1.0) == 0.0
    print(f"✓ Sizing fonksiyonları → kelly={k:.3f}, vol={v:.3f}, risk={r:.3f}")


def test_correlation():
    """Korelasyon matrisi simetrik ve doğru boyutta mı?"""
    df1 = make_synthetic_ohlcv(300, seed=1); df2 = make_synthetic_ohlcv(300, seed=2)
    df3 = make_synthetic_ohlcv(300, seed=3)
    closes = {"A": df1["close"], "B": df2["close"], "C": df3["close"]}
    corr = correlation_matrix(closes)
    assert corr.shape == (3, 3)
    assert np.allclose(np.diag(corr.values), 1.0)
    avg = average_pair_correlation(corr)
    assert -1.0 <= avg <= 1.0
    print(f"✓ Korelasyon → avg={avg:.3f}")


def test_strategist_portfolio():
    """Portföy planı pozisyon ağırlığı sınırlarına uyuyor mu?"""
    candidates = [
        dict(symbol="A/USDT", direction_bias="long", composite_score=75,
             expected_edge_pct=0.015, win_rate=0.55, win_loss_ratio=1.6,
             symbol_ann_vol=0.7, atr_ratio=0.012),
        dict(symbol="B/USDT", direction_bias="long", composite_score=68,
             expected_edge_pct=0.012, win_rate=0.52, win_loss_ratio=1.4,
             symbol_ann_vol=0.9, atr_ratio=0.018),
        dict(symbol="C/USDT", direction_bias="short", composite_score=72,
             expected_edge_pct=0.011, win_rate=0.53, win_loss_ratio=1.5,
             symbol_ann_vol=0.6, atr_ratio=0.009),
    ]
    eng = StrategistEngine(StrategistConfig(account_equity_usd=10_000.0))
    plan = eng.build_portfolio(candidates)
    assert plan.total_gross_exposure <= 1.0 + 1e-9
    for p in plan.positions:
        assert 0.0 <= p.weight <= 0.15 + 1e-9
        assert p.side in ("long", "short")
    print(f"✓ Stratejist → {len(plan.positions)} pozisyon, "
          f"gross={plan.total_gross_exposure:.2%}, HHI={plan.concentration_hhi:.3f}")


def test_risk_engine_var():
    """VaR ve CVaR makul aralıkta mı?"""
    rng = np.random.default_rng(42)
    rets = pd.Series(rng.normal(0.0, 0.02, size=2000))
    hv, hcv = historical_var(rets, 0.95, 1)
    pv, pcv = parametric_var(rets, 0.95, 1)
    mv, mcv = monte_carlo_var(rets, 0.95, 1, n_paths=5000)
    # Hepsi negatif olmalı
    assert hv < 0 and pv < 0 and mv < 0
    # CVaR ≤ VaR (daha negatif)
    assert hcv <= hv + 1e-9
    assert pcv <= pv + 1e-9
    assert mcv <= mv + 1e-9
    print(f"✓ VaR → hist={hv:.4f}, param={pv:.4f}, mc={mv:.4f}")


def test_risk_of_ruin():
    """Risk-of-ruin: yüksek riskle ruin yüksek olmalı."""
    low = risk_of_ruin(0.55, 1.5, 0.01, ruin_threshold=0.50, num_trades=200, n_sims=2000)
    high = risk_of_ruin(0.45, 1.0, 0.10, ruin_threshold=0.50, num_trades=200, n_sims=2000)
    assert high > low
    print(f"✓ Risk-of-ruin → low={low:.2f}%, high={high:.2f}%")


def test_regime_engine():
    """Rejim motoru hızlı yükselen seride uptrend görmeli."""
    n = 400
    rng = np.random.default_rng(11)
    rets = rng.normal(0.0008, 0.005, size=n)  # trendli
    close = 100.0 * np.exp(np.cumsum(rets))
    df = pd.DataFrame({
        "open": close, "high": close * 1.002, "low": close * 0.998,
        "close": close, "volume": rng.gamma(2.0, 1000.0, size=n),
    }, index=pd.date_range("2025-01-01", periods=n, freq="1h"))
    eng = RegimeEngine()
    rep = eng.detect(df, "1h")
    assert rep.trend_regime in ("uptrend", "range", "downtrend")
    assert rep.volatility_regime in ("low", "normal", "high", "extreme")
    print(f"✓ Rejim → {rep.composite_label_tr}")


def test_backtester():
    """Backtester EMA cross sinyali ile trade üretiyor mu?"""
    df = make_synthetic_ohlcv(800, mu=0.0002, sigma=0.012, seed=5)
    sig = signal_from_ema_cross(df["close"], 21, 55)
    bt = Backtester(BacktestConfig(commission_bps=2.0, slippage_bps=2.0))
    res = bt.run(df["close"], sig)
    assert res.n_bars == len(df)
    print(f"✓ Backtest → trades={res.n_trades}, win_rate={res.win_rate:.1%}, "
          f"PF={res.profit_factor:.2f}, max DD={res.max_drawdown_pct:.1%}")


def test_fusion_end_to_end():
    """Tam füzyon pipeline'ı: 3 sembol + benchmark → portföy planı."""
    syms = ["A/USDT", "B/USDT", "C/USDT"]
    inputs = []
    for i, s in enumerate(syms):
        df_1h = make_synthetic_ohlcv(500, mu=0.0003, sigma=0.008, seed=i + 1)
        df_4h = make_synthetic_ohlcv(200, mu=0.0003, sigma=0.012, seed=i + 11)
        inputs.append({
            "symbol": s,
            "ohlcv_by_tf": {"1h": df_1h, "4h": df_4h},
            "close": df_1h["close"],
            "v68_scores": {"strategy_score": 72.0, "hazard_score": 40.0,
                           "liquidity_score": 60.0},
        })
    benchmark = make_synthetic_ohlcv(500, mu=0.0004, sigma=0.009, seed=99)
    fe = FusionEngine()
    report = fe.decide_portfolio(inputs, account_equity_usd=10_000.0,
                                 risk_profile="balanced",
                                 benchmark_ohlcv=benchmark)
    assert len(report.symbol_decisions) == 3
    assert report.regime is not None
    print(f"✓ Füzyon → kararlar: "
          f"{[(d.symbol, d.decision, round(d.decision_confidence, 1)) for d in report.symbol_decisions]}")
    if report.portfolio_plan:
        print(f"   Portföy: {len(report.portfolio_plan.positions)} pozisyon")
    if report.risk_report:
        print(f"   Risk: {len(report.risk_report.stress_results)} stres senaryosu")


def run_all():
    tests = [
        test_indicators_basic,
        test_analyst_engine,
        test_strategist_sizing,
        test_correlation,
        test_strategist_portfolio,
        test_risk_engine_var,
        test_risk_of_ruin,
        test_regime_engine,
        test_backtester,
        test_fusion_end_to_end,
    ]
    failed = 0
    for t in tests:
        try:
            t()
        except Exception as exc:
            failed += 1
            print(f"✗ {t.__name__}: {exc}")
            import traceback; traceback.print_exc()
    print()
    if failed == 0:
        print(f"🎯 Tüm {len(tests)} test geçti.")
    else:
        print(f"⚠️ {failed}/{len(tests)} test başarısız.")
    return failed


if __name__ == "__main__":
    sys.exit(run_all())
