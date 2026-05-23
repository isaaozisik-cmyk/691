# AstroGate v6.9.1 Modular Migration

Bu paket iki yüklemenin birleşik halidir:

- `dosya1o.zip`: v6.8 tam scanner + portal + market data altyapısı
- `dosya1a(1).zip`: v6.9 analyst + strategist + risk + regime + backtest + fusion katmanı

## Mimari karar

v6.8 dosyaları çok büyük olduğu için doğrudan parçalanarak davranış riske atılmadı. Bunun yerine:

1. Büyük v6.8 dosyaları `astrogate/legacy/` altına izole edildi.
2. Eski import yolları root shim dosyalarıyla korunuyor: `portal_app.py`, `gate_scanner_app.py`, `astrogate_quant_v6.py`.
3. Yeni geliştirme için küçük servis katmanı eklendi: `astrogate/services/*`.
4. v6.9 quant modülleri `astrogate/analytics/v69/` altında gerçek package modülleri oldu.
5. `astrogate/api/app.py`, eski portal rotalarını import eder ve aynı FastAPI app üstüne v6.9 endpointleri ekler.

## Yeni endpointler

- `/v69`: hafif v6.9 kontrol paneli
- `/api/v69/health`: modül ve düzeltme durumu
- `/api/v69/demo`: sentetik veriyle uçtan uca v6.9 fusion testi
- `/api/v69/state-fusion`: mevcut v6.8 scanner state satırları üstünden v6.9 fusion çalıştırma

## Yapılan kritik düzeltmeler

- Drawdown skoru ters yönde çalışıyordu; v6.9.1'de büyük drawdown cezalandırılır.
- EMA cross backtest sinyali, EMA warmup tamamlanana kadar flat kalır.

## Geliştirme yönü

Yeni özellikler doğrudan `astrogate/legacy/*` içine eklenmemeli. Bunun yerine:

- market verisi için `astrogate/services/market_data_service.py`
- scanner/terminal için `astrogate/services/scanner_service.py`
- quant/fusion için `astrogate/services/quant_v69_service.py`
- API için `astrogate/api/app.py`

kullanılmalı.
