# Faz 0 — Envanter (Mevcut Durumun Fotoğrafı)

Bu belge, 2025'teki **Otonom Mikroservis Orkestratörü ve Kendi Kendini İyileştiren
Sistem Ağı** prototipinin mevcut halini *olduğu gibi* çıkarır. Amaç yeni yetenek
eklemek değil; sistemi tek komutla ayağa kalkacak ve tekrar ölçülebilir hale
getirmeden önce davranışın referansını kayda geçirmektir.

> Not: Onarım kararı, Gemini prompt'u ve araç seti bu fazda **değiştirilmedi**.
> Burada yalnızca belgelenmiştir.

---

## 1. Servisler, Portlar, İmajlar

Compose projesi 9 konteynerden oluşur. Üç mikroservis (A/B/C) **tek bir `app.py`**
kod tabanından türer; kimlik `SERVICE_NAME` ortam değişkeniyle seçilir.

| Servis adı (compose) | Rol | İç port | Host port | İmaj / Build |
|---|---|---|---|---|
| `servis_a` | PostgreSQL + Redis veritabanı servisi (ayrıca `/islem` YEDEK) | 5000 | 5001 | `build: .` (kök Dockerfile) |
| `servis_b` | Redis önbellek (cache) servisi | 5000 | 5002 | `build: .` |
| `servis_c` | Dayanıklılık / çökert-düzelt servisi (`/islem` PRIMARY) | 5000 | 5003 | `build: .` |
| `servis_d_gateway` | Nginx API gateway (yönlendirme, rate limit, failover) | 80 | 8080 | `nginx:alpine` |
| `postgres` | Servis A kalıcı veritabanı | 5432 | 5432 | `postgres:16-alpine` |
| `redis` | Önbellek deposu | 6379 | 6379 | `redis:7-alpine` |
| `prometheus` | Metrik toplama (pull, 5 sn scrape) | 9090 | 9090 | `prom/prometheus` (etiketsiz = latest) |
| `n8n` | Otonom karar motoru (LangChain + Gemini) | 5678 | 5678 | `n8nio/n8n:latest` |
| `dashboard` | Statik kontrol paneli (Nginx) | 3000 | 3000 | `build: ./dashboard` (`nginx:alpine`) |

**Volume'lar:** `n8n_data`, `postgres_data`, `redis_data`.

**Servis adları sabittir** (`servis_a`, `servis_b`, `servis_c`, `servis_d_gateway`,
`postgres`, `redis`, `prometheus`, `n8n`, `dashboard`). İleride snapshot/senaryo
betikleri bu adlara bakacağı için kısaltılmadı/değiştirilmedi.

### 1.1. Konteyner adı bağımlılığı (kritik)

n8n araçları ve webhook recovery kodları konteyner adlarını **`tasarim_proje-`
öneki** ile sabit yazmıştır (ör. `tasarim_proje-servis_c-1`,
`tasarim_proje-postgres-1`, `tasarim_proje-servis_d_gateway-1`). Compose proje adı
`tasarim_proje` olmazsa bu docker komutları ölü konteyner adına gider ve otonom
onarım kırılır. Dolayısıyla davranışın korunması için compose proje adı
`tasarim_proje` olmalıdır (Faz 0'da `docker-compose.yml` üstüne `name: tasarim_proje`
eklendi; prompt/araç değişmedi).

---

## 2. Servis Uçları (Endpoint) ve Kaos Enjeksiyon Noktaları

Ortak uçlar (tüm servisler): `/`, `/api/status`, `/health`, `/metrics`, `/islem`,
`/durum`, `/leak`, `/cpu-stres`, `/latency-stres`, `/boz`.

| Uç | Servis | Etki |
|---|---|---|
| `/leak?mb=100` | C | RAM'i +MB şişirir (bellek sızıntısı) |
| `/cpu-stres` | C | Her çağrıda +30 sn CPU stresi (100 sn üstü → Telegram) |
| `/latency-stres` | C | Her çağrıda +100 ms gecikme (300 ms uyarı, 600 ms restart) |
| `/boz` | C | `os._exit(1)` ile süreci öldürür (`up=0`) |
| `/db/disconnect` | A | PostgreSQL bağlantısını manuel koparır (`db_blocked=True`) |
| `/db/reconnect` | A | Bağlantıyı geri açar (n8n recovery çağırır) |
| `/cache/flood` | B | Redis'e binlerce anahtar yazar (eşik 500) |
| `/cache/evict` | B | `flushdb()` ile önbelleği temizler |
| `/db/add`, `/db/list`, `/db/health` | A | Manuel kayıt ekleme/listeleme, retention (10 uyarı / 20 limit) |

**Failover:** Nginx `/islem` isteğini PRIMARY `servis_c`'ye yollar; hata olursa
`@islem_yedek` ile YEDEK `servis_a`'ya geçer (`proxy_next_upstream`).

---

## 3. Prometheus Yapılandırması

`prometheus.yml`: 5 sn scrape; tek job `mikroservisler`, hedefler
`servis_a:5000`, `servis_b:5000`, `servis_c:5000`.

İzlenen anahtar metrikler (app.py üretir):
- `up` — servis erişilebilirliği (1/0)
- `process_resident_memory_bytes` — RAM
- `servis_a_db_up` — yalnız Servis A PostgreSQL bağlantı durumu (1/0)
- `servis_avg_latency_ms` — son isteklerin ortalama gecikmesi
- `servis_cpu_stress_seconds` — aktif CPU stresi kalan saniye
- `servis_ram_tahmin_mb`, `servis_ram_egim_mb_dk`, `servis_ram_trend_guven`
  — OLS RAM trend/tahmin katmanı (eğim, 2 dk öngörü, R² güven)

### 3.1. OLS RAM Trend Katmanı (yerinde kalır)

`app.py` içindeki `_ram_trend_analiz()` son ~3 dakikanın RAM örneklerine en küçük
kareler (OLS) doğrusal regresyonu uygular: eğim (MB/dk), 2 dk tahmini, R² güven,
250 MB eşiğine ETA ve anomali bayrağı. Bu katman Faz 0'da **değiştirilmedi**.

---

## 4. n8n Akışı

> **Önemli — iki katmanlı gerçek:** Repoda commit'lenmiş JSON'lar akışın
> *başlangıç* (migrasyon öncesi) halidir. Çalışan sistemin gerçek hali
> `scripts/*.py` migrasyon betikleri uygulandıktan sonra oluşur ve runtime
> `n8n_data/database.sqlite` (git-ignore'lu) içinde yaşar. 24,6 sn referans ölçümü
> bu *migrasyon sonrası* halden alınmıştır. Aşağıda her iki durum da belgelidir.

### 4.1. İş akışları

| # | Akış | Dosya (repo) | Tetikleyici | Sorumluluk |
|---|---|---|---|---|
| 1 | Otonom Orkestratör | `workflow_yeni.json` | Schedule (`* * * * *`, 1 dk) | Genel sağlık taraması + Gemini araçlı onarım |
| 2 | Servis A DB Uyarı | `scripts/db_uyari_workflow.json` | Webhook `/webhook/db-uyari` | Kayıt/kapasite eşiği → Gemini rapor |
| 3 | Servis A DB Bağlantı | `scripts/db_baglanti_workflow.json` | Webhook `/webhook/db-baglanti` | Kopma tespiti + otomatik yeniden bağlanma |
| 4 | Servis B Önbellek Uyarı | `scripts/cache_uyari_workflow.json` | Webhook `/webhook/cache-uyari` | Önbellek şişmesi + otomatik eviction |
| 5 | Servis C Gecikme | `scripts/latency_uyari_workflow.json` | Webhook `/webhook/latency-uyari` | Yüksek gecikme + restart |

Orkestratör akışı (işlem sırası): **Schedule → Prometheus sorgu → Metrikleri
Ayrıştır (Code) → Split Out → Konteyner Adı Türet (Code) → Bağışıklık Ajanı
(Gemini agent) → Otonom Rapor Oluştur (Code) → SISTEM-OK Filtresi → Telegram**.

Webhook akışları (sağlamlaştırılmış hal): **Webhook → Gemini agent → Mesaj Hazırla
(fallback) → Telegram → Recovery (Code)**. Gemini rate-limit/hata verse bile
`Mesaj Hazırla` ham mesajdan Türkçe bildirim üretir ve recovery yine çalışır
(`onError: continueRegularOutput`).

### 4.2. LLM modeli

- Model: **Google Gemini 2.5 Flash** — `modelName: models/gemini-2.5-flash`
- Node: `@n8n/n8n-nodes-langchain.lmChatGoogleGemini` (typeVersion 1)
- Parametreler: `temperature: 0.2`, `maxOutputTokens: 1024`
- Credential: `Google Gemini(PaLM) Api account` (id `BAcNUipRMfkaFtgV`) — anahtar
  repoda yok, n8n credential deposunda.
- `pin_gemini_model.py` tüm Gemini node'larında modeli açıkça sabitler (boş
  bırakılıp sessizce değişmesini önlemek için).

### 4.3. Telegram

- Node: `n8n-nodes-base.telegram`, credential `Telegram account` (id `FjNGOZjUqJf9d1Vu`)
- `chatId` alanları repoda `YOUR_TELEGRAM_CHAT_ID` yer tutucusu ile; gerçek chat ID
  ve bot token kullanıcıya ait, repoda yok.

---

## 5. Gemini Prompt'u (olduğu gibi)

### 5.1. Orkestratör — repoda commit'li hal (`workflow_yeni.json`)

System message (özet başlık): *"Sen tam otonom DevOps süper ajanısın..."* ve
**beş araç** tanımlar: `get_logs`, `restart_service`, `cache_evict_servis_b`,
`check_rabbitmq_queue`, `ban_gateway_ip`. User prompt:

```
=OTONOM MÜDAHALE GÖREVİ
Servis: {{ $json.servis }}
Konteyner: {{ $json.containerName }}
RAM: {{ $json.ram_mb }} MB
Durum: {{ $json.up === 0 ? 'DOWN' : 'RUNNING' }}
Risk: {{ $json.predictive_risk }}

Metrikleri analiz et, gerekirse log oku, karar ver ve araçları çalıştır.
```

### 5.2. Orkestratör — çalışan (migrasyon sonrası) hal

`scripts/update_workflow_postgres.py`, orkestratörü **üç araca** indirir
(`check_rabbitmq_queue` ve `ban_gateway_ip` kaldırılır) ve DB-tespit yeteneğiyle
genişletilmiş system message'ı yazar (`servis_a_db_up=0` → `postgres` konteynerini
restart; CPU/latency/RAM-trend/primary-failover karar rehberleri). Zorunlu rapor
formatı:

```
SERVIS: <servis_adı> | KONTEYNER: <konteyner_adı>

🔍 Kök Neden: ...
⚙️ Yapılan Aksiyonlar: (hangi araçlar çalıştı)
✅ Sonuç: ...
```

Sorun yoksa çıktı sonuna `SISTEM-OK` eklenir; `SISTEM-OK Filtresi` bu durumda
Telegram'a bildirim göndermez (gürültü kontrolü).

### 5.3. Webhook akışlarının prompt'ları

Her webhook akışının kendi kısa system message'ı vardır (araç yok, yalnız rapor
üretimi): DB uyarı, DB bağlantı (`koptu`/`baglandi`), önbellek (`sisti`/`temizlendi`),
gecikme (`uyari`/`aksiyon`). Hepsi Türkçe, zorunlu formatlı Telegram bildirimi üretir.

---

## 6. Araç Seti (olduğu gibi)

### 6.1. Çalışan orkestratörün üç aracı (migrasyon sonrası — referans ölçümün kullandığı set)

| Araç | Parametre | İşlev |
|---|---|---|
| `get_logs` | konteyner adı | `docker logs --tail 80 <ad>` (adli analiz) |
| `restart_service` | konteyner adı | `docker restart <ad>` + durum doğrulama |
| `cache_evict_servis_b` | yok | HTTP GET `http://servis_b:5000/cache/evict` |

### 6.2. Commit'li JSON'da ek bulunan iki araç (migrasyonla kaldırılır)

| Araç | Not |
|---|---|
| `check_rabbitmq_queue` | `http://servis_c:5000/queue/stats` okur; bu uç app.py'de **yok** (RabbitMQ yok). Migrasyonda kaldırılır. |
| `ban_gateway_ip` | nginx `blocked_ips.conf`'a `deny` ekler; `blocked_ips.conf` mevcut nginx.conf'ta tanımlı değil. Migrasyonda kaldırılır. |

### 6.3. Webhook recovery aksiyonları (akış içindeki Code node'ları)

| Akış | Olay koşulu | Aksiyon |
|---|---|---|
| DB Bağlantı | `event=koptu` | `docker start tasarim_proje-postgres-1` + GET `/db/reconnect` |
| Önbellek | `event=sisti` | GET `http://servis_b:5000/cache/evict` |
| Gecikme | `event=aksiyon` | `docker restart tasarim_proje-servis_c-1` |
| DB Uyarı | — | recovery yok (yalnız rapor) |

---

## 7. Ajan Döngüsü

Gözlemle (Prometheus, 5 sn) → Analiz (Gemini log/metrik okur) → Karar (Gemini araç
seçer) → Uygula (docker komutu + Telegram raporu). İki zamanlama yolu:
- **Anlık (webhook):** DB kopması, önbellek şişmesi, gecikme — saniyeler içinde.
- **Periyodik (orkestratör):** RAM, CPU, çökme (`up=0`) — dakikada bir tarama.

---

## 8. `chaos_test.py` Senaryoları (olduğu gibi)

Dört senaryo; her biri kasıtlı arıza üretir, otonom kurtarmayı bekler, süreyi ölçer.
**Başarı tanımı: ilgili sağlık kontrolünün tekrar geçmesi (servisin ayağa kalkması).**

| # | Senaryo | Tetikleyici | Kurtarma kontrolü | Timeout |
|---|---|---|---|---|
| 1 | Servis C ani çökme | `GET C/boz` | `C/health` 200 döner | 150 sn |
| 2 | Servis C RAM sızıntısı (+400MB) | `GET C/leak?mb=200` ×2 | `C/api/status.ram_simulasyon_yuku_mb == 0` | 150 sn |
| 3 | Servis A DB bağlantı kopması | `GET A/db/disconnect` | `A/db/health.db == "bagli"` | 45 sn |
| 4 | Servis B önbellek şişmesi | `GET B/cache/flood` | `B/cache/stats.dbsize < 500` | 45 sn |

Senaryolar arası 10 sn dinlenme. Çıktı: konsol tablosu + `scripts/chaos_test_sonuc.md`.
Adresler: A=`http://localhost:5001`, B=`:5002`, C=`:5003`.

### 8.1. Referans ölçüm (2026-06-17 kayıtlı)

`scripts/chaos_test_sonuc.md`: **4/4 başarı (%100)**, ortalama kurtarma **24,6 sn**.

| Senaryo | Sonuç | Süre (sn) |
|---|---|---|
| Servis C ani çökme | ✅ | 31,8 |
| Servis C RAM sızıntısı | ✅ | 54,5 |
| Servis A DB bağlantı kopması | ✅ | 6,0 |
| Servis B önbellek şişmesi | ✅ | 6,0 |

---

## 9. Gizli Değerler

- **Gemini API anahtarı** ve **Telegram bot token + chat ID** repoda yok; n8n
  credential deposunda (runtime `n8n_data`, git-ignore'lu) tutulur.
- PostgreSQL parolası (`servis_a_pass`) şu an compose'da sabittir; Faz 0'da `.env`
  üzerinden override edilebilir hale getirildi (varsayılan korunarak).
- `.gitignore`: `n8n_data/`, `.env`, `*.env`, export dosyaları (`all_workflows.json`,
  `otonom_*.json` vb.) dışlanır.

---

## 10. Yardımcı Betikler (repo)

| Betik | İşlev |
|---|---|
| `scripts/build_otonom_workflow.py` | Orkestratör (+güvenlik) workflow'unu üretir ve n8n SQLite'a yazar |
| `scripts/update_workflow_postgres.py` | Orkestratörü 3 araca indirir + DB-tespit prompt'u (çalışan hal) |
| `scripts/fix_webhook_resilient.py` | 4 webhook akışını Gemini hatasına dayanıklı yapar |
| `scripts/pin_gemini_model.py` | Gemini node'larında modeli `models/gemini-2.5-flash` olarak sabitler |

> `build_otonom_workflow.py` ayrıca `workflow_security.json` referans eder; bu dosya
> repoda yok ve güvenlik/IP-ban akışı sonraki fazların konusudur (Faz 0 kapsamı dışı).

### 10.1. Kullanılmayan dosyalar (not)

`servis_a/`, `servis_b/`, `servis_c/` altındaki `Dockerfile` ve `requirements.txt`
kullanılmıyor: compose üç servisi de kök `.` bağlamından (`build: .`, kök Dockerfile
ve kök `requirements.txt`) kurar. Alt klasör `requirements.txt`'leri eksiktir
(`redis`, `requests`, `psycopg2-binary` yok); referans olarak bırakıldı.
