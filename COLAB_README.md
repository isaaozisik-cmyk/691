# AstroGate v6.9.2 Colab kullanımı

Bu paket GitHub reposundan çalışan, harici bağlantı servisi gerektirmeyen Colab akışı için hazırlandı.

## Kullanım

1. `notebooks/AstroGate_v6_9_2_GitHub_ColabProxy.ipynb` dosyasını Colab'da aç.
2. 0-5 arası hücreleri sırayla çalıştır.
3. 5. hücredeki `TOKENLI PORTAL URL` bağlantısını aç.

Erişim yöntemi:

```text
Google Colab proxyPort + /portal?token=...
```

Harici tünelleme araçları bu akışta kurulmaz ve çalıştırılmaz. Repo güncellendiğinde notebook `FORCE_RECLONE=True` ile GitHub'dan temiz sürümü tekrar çeker.
