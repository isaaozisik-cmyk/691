# GitHub hotfix yükleme — AstroGate v6.9.2

1. ZIP'i aç.
2. İçeriği `https://github.com/isaaozisik-cmyk/691` repo köküne kopyala.
3. Eski dosyaların üzerine yaz.
4. Commit/push yap.
5. Colab notebooku yeniden başlatıp 0-5 hücrelerini sırayla çalıştır.

Önerilen commit mesajı:

```bash
git add .
git commit -m "Hotfix AstroGate v6.9.2 Colab proxy token links"
git push origin main
```

Kontrol:

```bash
python scripts/smoke_test.py
python scripts/verify_no_external_tunnel.py
python colab_self_test.py
```
