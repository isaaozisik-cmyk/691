from __future__ import annotations


def test_v69_health_and_demo():
    from astrogate.services.quant_v69_service import run_v69_demo, v69_health
    health = v69_health()
    assert health["ok"] is True
    demo = run_v69_demo(symbol_count=2)
    assert demo["ok"] is True
    assert demo["report"]["symbol_decisions"]


def test_compatibility_shims():
    import astrogate_quant_v6 as qv6
    import astrogate_analyst_v1 as analyst
    assert hasattr(qv6, "run_direct_quant_scan")
    assert hasattr(analyst, "AnalystEngine")
