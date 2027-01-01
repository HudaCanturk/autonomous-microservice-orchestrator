# n8n İş Akışları

Bu klasör n8n otonom karar akışlarını **JSON olarak** tutar (arayüzde bırakılmaz).

| Dosya | Akış | Tetikleyici |
|---|---|---|
| `otonom-orkestrator.workflow.json` | Otonom Orkestratör | Schedule (1 dk) |
| `servis_a-db-uyari.workflow.json` | Servis A DB Uyarı | Webhook `/webhook/db-uyari` |
| `servis_a-db-baglanti.workflow.json` | Servis A DB Bağlantı | Webhook `/webhook/db-baglanti` |
| `servis_b-cache-uyari.workflow.json` | Servis B Önbellek Uyarı | Webhook `/webhook/cache-uyari` |
| `servis_c-latency-uyari.workflow.json` | Servis C Gecikme | Webhook `/webhook/latency-uyari` |

## İçe aktarma (import)

n8n editörü (http://localhost:5678) → sağ üst menü → **Import from File** → bu
klasördeki JSON'u seç. Ardından her akışta Gemini ve Telegram credential'larını bağla
ve Telegram node'larındaki `YOUR_TELEGRAM_CHAT_ID` değerini kendi chat ID'nle değiştir.

CLI ile toplu import (stack ayakta iken). Yalnız `*.workflow.json` kopyalanır
(README dışarıda kalır), her dosya tek bir workflow objesi olmalı ve `active` alanı
içermelidir (aksi halde `NOT NULL constraint failed: workflow_entity.active` hatası olur).
n8n 1.100.0 ajan düğümü en fazla `typeVersion: 2` destekler; 3.1 bırakılırsa
aktivasyon `Cannot read properties of undefined (reading 'execute')` ile patlar.

```powershell
docker compose exec n8n sh -c "rm -rf /tmp/wf && mkdir -p /tmp/wf"
foreach ($f in Get-ChildItem workflows\*.workflow.json) { docker compose cp $f.FullName ("n8n:/tmp/wf/"+$f.Name) }
docker compose exec n8n n8n import:workflow --separate --input=/tmp/wf
```

Linux/macOS karşılığı:

```bash
docker compose exec n8n sh -c "rm -rf /tmp/wf && mkdir -p /tmp/wf"
docker compose cp workflows/. n8n:/tmp/wf/ && docker compose exec n8n sh -c "rm -f /tmp/wf/README.md"
docker compose exec n8n n8n import:workflow --separate --input=/tmp/wf
```

## Dışa aktarma (export) — kaynak güncelleme

Çalışan n8n'deki akışları JSON'a geri yazmak için:

```bash
# Tüm akışları tek dosyaya
docker compose exec n8n n8n export:workflow --all --output=/tmp/workflows.json
docker compose cp n8n:/tmp/workflows.json ./workflows/_export-all.json

# Veya tek tek (her akış ayrı dosya)
docker compose exec n8n n8n export:workflow --all --separate --output=/tmp/wf
docker compose cp n8n:/tmp/wf/. ./workflows/
```

## ⚠️ Migrasyon notu (davranış referansı)

Buradaki JSON'lar akışın **başlangıç** halidir. Referans ölçümü (ort. 24,6 sn) üreten
**çalışan hal**, bu JSON'lar import edildikten sonra `scripts/` altındaki migrasyon
betikleri uygulanınca oluşur (n8n **durdurulmuş** iken):

```bash
docker compose stop n8n
python scripts/update_workflow_postgres.py   # orkestratör: 3 araç + DB tespiti
python scripts/fix_webhook_resilient.py      # webhook'lar: Gemini hatasına dayanıklı
python scripts/pin_gemini_model.py           # Gemini modelini sabitle
docker compose start n8n
```

Bu betikler `n8n_data/database.sqlite` üzerinde çalışır (git-ignore'lu runtime).
Çalışan akışları bu klasöre geri yansıtmak için yukarıdaki export komutunu kullan.
