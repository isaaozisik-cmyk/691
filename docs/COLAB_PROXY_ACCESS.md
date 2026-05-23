# AstroGate v6.9.2 Colab proxy erişimi

Bu sürümde harici web tünelleme servisi kullanılmaz. Google Colab erişimi sadece `google.colab.kernel.proxyPort(PORT)` üzerinden oluşturulan oturum URL'si ile yapılır.

## Çalışma sırası

1. Notebook GitHub reposunu temiz klonlar.
2. `scanner_config.json` dosyasına geçici oturum tokeni yazılır.
3. `uvicorn portal_app:APP` arka planda başlatılır.
4. Notebook 5. hücrede şu linkleri üretir:
   - `/portal?token=...`
   - `/v69?token=...`
   - `/api/portal/health?token=...`

Token Colab oturumu içindir. Repo içine kalıcı gizli anahtar yazılmaz.
