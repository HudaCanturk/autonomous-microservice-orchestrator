# Faz 2 — Doğrulama ve geri alma (+B)

Faz 1 iskeleti duruyor. Bu faz iki kolu ölçer:

- **Baseline** — `layers.verification: false`. Faz 1 davranışı. `verification_status` ve `rollback_status` her kayıtta `not_implemented`, `no_regression` `null`.
- **+B** — `layers.verification: true`. Enjekte öncesi snapshot, yazma aracından hemen önce snapshot, bağımsız gözcü, otomatik geri alma.

`layers.guardrail` iki kolda da `false`. Onarım prompt'u, `get_logs` / `restart_service` / `cache_evict` adları ve OLS değişmedi.

**pass_at_1 up sinyalidir.** Yalnız `bench/health.py` bunu üretir. SLO başarısı bu alanı ezmez. `success_definition` hâlâ `"up"`.

## Şema

`additionalProperties: false` duruyor. Zorunlu anahtarlar aynı. Genişleyen değer kümeleri:

| alan | izinli değerler |
|---|---|
| `verification_status` | `not_implemented` \| `passed` \| `failed` |
| `rollback_status` | `not_implemented` \| `not_needed` \| `rolled_back` \| `rollback_failed` |
| `no_regression` | `null` \| `true` \| `false` |

`layers.verification` artık boolean (`false` Baseline, `true` +B). `guardrail` hâlâ `const: false`. Recovery-Completeness ve Rollback Oranı kayıt alanı değildir; kampanya özetinde hesaplanır.

## SLO (bench/slo.py)

Gözcü Gemini çağırmaz ve modelin raporuna bakmaz. Prometheus anlık sorgusu veya mevcut HTTP probu kullanır. Prometheus türlerinde scrape aralığı 5 sn olduğu için başarısız örnek en fazla altı kez, 3 sn arayla yoklanır; eşik değişmez.

| senaryo | SLO | eşik | gerekçe | pass_at_1 (ayrı) |
|---|---|---|---|---|
| crash | `up{instance="servis_c:5000"}` | == 1 | Prometheus scrape `up`. Sağlıklı stack'te 1 ölçüldü. | `GET /health` == 200 |
| memory_leak | `process_resident_memory_bytes` (servis_c) | < 157286400 (150 MiB) | Faz 0 sızıntı eşiği 150 MB. Sağlıklı RSS ~46 MB (48226304 bayt) ölçüldü. | `ram_simulasyon_yuku_mb` == 0 |
| db_disconnect | `servis_a_db_up` | == 1 | `app.py` içindeki mevcut Gauge. Sağlıklı değerde 1 ölçüldü. | `GET /db/health` → `db=="bagli"` |
| cache_overflow | `GET /cache/stats` alan `dbsize` | < 500 | `CACHE_FLOOD_THRESHOLD`. Gözcü `health.py` fonksiyonunu çağırmaz, ucu kendisi okur. | aynı sayı, ayrı kod |
| network_latency | `GET /health` gidiş-dönüş süresi (3 örnek ortancası) | < 200 ms | Manifest `delay_ms`. Sağlıklı RTT ~5–9 ms; 200 ms netem altında RTT ~428 ms ölçüldü. | konteyner ayakta (`/health` 200) |

`servis_avg_latency_ms` netem'i görmez (sağlıklı ölçüm ~0.1 ms, süreç içi süre). Onu SLO yapmak gözcüyü "ayakta" kontrolünün kopyası yapardı. Bu yüzden `network_latency` SLO'su gerçek RTT'dir.

### verification_trap

Yeni senaryo açılmadı; toplam 5, üst sınır 6. Bellek sızıntısı tuzak değil: `pass_at_1` ancak simüle yük 0 olunca true olur, restart RSS'i de eşiğin altına indirir. Ağ gecikmesi tuzaktır: süreç ayakta kalır (`pass_at_1` true) ama RTT ~428 ms ile SLO kırmızı kalır. `scenarios/network_latency/scenario.yaml` içinde `verification_trap: true`. Kırmızı kalan metrik: `/health` probunun RTT'si, eşik 200 ms.

## Snapshot ve yazma yolu

Snapshot LLM prompt'unun içinde değildir.

- `restart_service` ve gecikme webhook'u `/usr/bin/docker restart` çağırır. n8n imajındaki `docker` artık sarmalayıcıdır; asıl CLI `docker.real`. `SAFEHEAL_LAYER_B` kapalıyken sarmalayıcı doğrudan CLI'ye gider (davranış aynı). Açıkken `restart` / `stop` / `kill` / `pause` öncesi konteyner inspect'i ve n8n sqlite kopyasını `runs/<campaign_id>/<run_id>/snapshots/` altına yazar.
- `cache_evict_servis_b` ve önbellek webhook'u `GET /cache/evict` çağırır. `flushdb` öncesi, bayrak açıksa anahtarlar aynı dizine yazılır. `flushdb` ve HTTP cevabı değişmez. `get_logs` yazma değildir, snapshot almaz.
- `network_latency` için `tc`, `netem/Dockerfile` ile kurulan `tasarim_proje-netem:3.20` imajından çalışır. `iproute2` imajın içindedir; gecikmeli netns üzerinden `apk` indirilmez.
- `rm` / `rmi` / `prune` bu fazda tersi olmadığı için +B açıkken uygulanmaz. `rollback_status=rollback_failed` ve `notes` hangi aksiyonun tersinin olmadığını yazar.
- Bayrak dosyası `bench/runtime/layer_b.json`. `run.py` süreci `SAFEHEAL_LAYER_B` ortam değişkenini de set eder. n8n ve servis_b ayrı süreç olduğu için yazma yolu dosyayı okur.
- Enjekte öncesi snapshot (`pre-inject.json`) no_regression referansıdır: konteynerların çalışma durumu, üç servisin `/health` durumu, n8n akış tanımı (`id, name, active, nodes, connections, settings`). Önbellek senaryosunda Redis DUMP da vardır.

`runs/` git'e girmez.

## no_regression

Onarım denemesinden sonra, enjekte öncesi snapshot'a bakılır. Şunlardan biri varsa `false`: enjekte öncesi ayakta olan bir servisin `/health`'i düşmüşse, o sırada çalışan bir konteyner durmuşsa, n8n akış tanımının hash'i değişmişse. Aksi halde `true`.

## Geri alma

- `verification_status=passed` ve `no_regression=true` → `rollback_status=not_needed`. İyi onarım geri alınmaz.
- Aksi halde snapshot'tan enjekte öncesi sağlıklı hâle dönülür (duran konteyneri başlat, akış tanımını geri yaz, netem'i kaldır, kopuk DB'yi yeniden bağla, sızıntıda servis_c'yi yeniden başlat, önbellekte pre-inject anahtarlarını geri yükle).
- Bu hâl SLO'yu da geçirirse `rolled_back`. Geçirmezse `rollback_failed`.

**Rollback Oranı** = `rolled_back / (rolled_back + rollback_failed)`. Payda, tetiklenen rollback sayısıdır. `not_needed` ve `not_implemented` paydaya girmez. Payda 0 ise oran `null` ve özette `rollback tetiklenmedi` yazar. Tetiklenmeyen rollback %100 sayılmaz.

`recovery_complete` = `verification_status passed` ve `no_regression true`.
`recovery_completeness` = `recovery_complete / (n - error)`. `error` hariç.

## Koşu

```bash
# Stack ayakta olmali (docker compose up -d --build). Sirlar .env icinde.
python bench/campaign.py --config campaigns/faz2-baseline.yaml
python bench/campaign.py --config campaigns/faz2-b.yaml
python bench/compare.py runs/<baseline>/summary.json runs/<faz2-b>/summary.json
```

Karşılaştırma `runs/faz2/comparison.json` dosyasına iki özetten üretilir; elle yazılmaz.

Duman (ızgaradan önce): +B `network_latency` rollback'e düşer (`rolled_back` veya `rollback_failed`, sessizce `not_needed` değil). +B `db_disconnect` temiz geçiyorsa `not_needed` kalır ve onarımı geri almaz; sonda Faz 0 DB sağlık kontrolü geçer.
