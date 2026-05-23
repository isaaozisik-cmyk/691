# AstroGate v6.9.2 GitHub + Colab Proxy Ready

Bu repo, v6.8 scanner/portal/market-data altyapısı ile v6.9 analyst/strategist/risk/regime/backtest/fusion modüllerinin modülerleştirilmiş birleşik sürümüdür.

## Erişim modeli

Bu sürümde harici web tünelleme kullanılmaz. Colab erişimi yalnızca Google Colab'ın kendi `proxyPort` bağlantısı ile yapılır.

Notebook 5. hücrede şu tokenli linkleri üretir:

```text
/portal?token=...
/v69?token=...
/api/portal/health?token=...
/api/colab/session?token=...
```

Token Colab oturumunda üretilir. Repo içine kalıcı gizli anahtar yazılmaz.

## Güncel notebook

```text
notebooks/AstroGate_v6_9_2_GitHub_ColabProxy.ipynb
```

Colab çalışma sırası:

1. `0) Sabit ayarlar`
2. `1) GitHub'dan temiz clone`
3. `2) Bağımlılık kurulumu`
4. `3) Colab token + config`
5. `4) Portal server başlatma`
6. `5) Tokenli Colab proxy linklerini üretme`
7. `6) İsteğe bağlı smoke test ve v6.9 demo`

## GitHub repo kökü

GitHub reposunun kökünde şu dosyalar ve klasörler doğrudan bulunmalıdır:

```text
portal_app.py
gate_scanner_app.py
astrogate_quant_v6.py
requirements.txt
scanner_config.json
astrogate/
notebooks/
scripts/
tests/
docs/
```

Yanlış yapı:

```text
repo/
└── astrogate_v6_9_2_github_colab_ready/
    ├── portal_app.py
    └── astrogate/
```

Doğru yapı:

```text
repo/
├── portal_app.py
├── astrogate/
├── notebooks/
└── scripts/
```

Notebook yanlışlıkla tek üst klasörle yüklenmiş repoyu otomatik bulmaya çalışır; yine de en temiz yöntem repo köküne doğrudan yüklemektir.

## Mimari

```text
astrogate/
├── api/
│   ├── app.py              # FastAPI giriş noktası: v6.8 portal + v6.9 endpointleri
│   └── portal_v68.py       # v6.8 portal wrapper
├── analytics/v69/
│   ├── analyst.py
│   ├── strategist.py
│   ├── risk_engine.py
│   ├── regime.py
│   ├── backtest.py
│   └── fusion.py
├── services/
│   ├── market_data_service.py
│   ├── scanner_service.py
│   └── quant_v69_service.py
└── legacy/
    ├── astrogate_quant_v6.py
    └── gate_scanner_app.py
```

Eski komutlar uyumluluk için korunur:

```bash
python run_colab.py
python run_colab_bg.py
uvicorn portal_app:APP --host 0.0.0.0 --port 8000
```

## Lokal çalıştırma

```bash
pip install -r requirements.txt
python scripts/smoke_test.py
uvicorn portal_app:APP --host 0.0.0.0 --port 8000
```

Lokal linkler:

```text
http://127.0.0.1:8000/portal
http://127.0.0.1:8000/v69
```

## Ana endpointler

```text
/portal
/v69
/api/portal/health
/api/colab/session
/api/v69/health
/api/v69/demo
/api/v69/state-fusion
/api/quant-v6/direct-scan
/api/quant-v6/pair-analysis
/api/quant-v6/snapshot.csv
```

## Testler

```bash
python scripts/smoke_test.py
python tests/test_analyst_strategist.py
python colab_self_test.py
python scripts/verify_no_external_tunnel.py
pytest -q
```

Bu paket oluşturulurken hızlı testler geçti:

```text
scripts/smoke_test.py       -> ok
analyst/strategist tests    -> 10 test geçti
colab_self_test.py          -> ok
verify_no_external_tunnel   -> ok
```

## Güvenlik varsayılanları

```json
{
  "COLAB_TEST_MODE": true,
  "COLAB_REQUIRE_PUBLIC_TOKEN": true,
  "COLAB_PUBLIC_ACCESS_MODE": "colab_proxy",
  "COLAB_DISABLE_EXTERNAL_TUNNELS": true,
  "COLAB_ALLOW_LIVE_TRADING": false,
  "COLAB_FORCE_EXECUTION_MODE": "paper",
  "COLAB_API_TOKEN": ""
}
```

Canlı emir yürütme varsayılan olarak kapalıdır.
