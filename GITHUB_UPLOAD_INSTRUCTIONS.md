# GitHub yükleme talimatı — AstroGate v6.9.2

Hedef repo:

```text
https://github.com/isaaozisik-cmyk/691.git
```

Bu ZIP açıldığında içindeki dosyalar GitHub repo köküne yüklenmelidir. Repo kökünde `portal_app.py`, `astrogate/`, `notebooks/`, `scripts/` doğrudan görünmelidir.

## Önerilen yöntem: Git ile push

```bash
git clone https://github.com/isaaozisik-cmyk/691.git
cd 691
# Bu ZIP içeriğini bu klasörün içine kopyala; eski dosyaların üzerine yaz.
git add .
git commit -m "Upgrade AstroGate to v6.9.2 GitHub Colab proxy ready"
git push origin main
```

## Colab'dan push etmek istersen

```python
from pathlib import Path
import subprocess, os

PROJECT_DIR = Path('/content/astrogate_v6_9_2_github_colab_ready')
os.chdir(PROJECT_DIR)
subprocess.run(['git', 'init'], check=True)
subprocess.run(['git', 'branch', '-M', 'main'], check=True)
subprocess.run(['git', 'remote', 'remove', 'origin'], stderr=subprocess.DEVNULL)
subprocess.run(['git', 'remote', 'add', 'origin', 'https://github.com/isaaozisik-cmyk/691.git'], check=True)
subprocess.run(['git', 'add', '.'], check=True)
subprocess.run(['git', 'commit', '-m', 'Upgrade AstroGate to v6.9.2 GitHub Colab proxy ready'], check=True)
subprocess.run(['git', 'push', '-u', 'origin', 'main', '--force'], check=True)
```

GitHub şifre yerine Personal Access Token ister. Token'ı terminalde password olarak kullan.

## Web arayüzü ile yükleme

GitHub web arayüzü klasör yapısında sorun çıkarabiliyorsa dosyaları tek tek değil, bilgisayarda ZIP'i açıp repo köküne tüm içerikleri sürükle. Doğru görünüm:

```text
691/
├── portal_app.py
├── gate_scanner_app.py
├── astrogate_quant_v6.py
├── requirements.txt
├── scanner_config.json
├── astrogate/
├── notebooks/
├── scripts/
├── tests/
└── docs/
```

Yanlış görünüm:

```text
691/
└── astrogate_v6_9_2_github_colab_ready/
    ├── portal_app.py
    └── astrogate/
```

## Kontrol listesi

```bash
python scripts/smoke_test.py
python tests/test_analyst_strategist.py
python colab_self_test.py
python scripts/verify_no_external_tunnel.py
```

Beklenen özet:

```text
routes: 50
v69_modular_ready: true
v69_routes_ready: true
access_mode: colab_proxy
external_tunnel: false
```
