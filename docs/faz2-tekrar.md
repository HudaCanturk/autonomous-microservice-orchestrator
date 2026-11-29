# Faz 2 tekrar koşuları (A5)

Bu dosya `bench/report_tekrar.py` ile üretilir. Faz 2 kayıtları değiştirilmedi; Faz 2 ortalaması bu süreler ile değiştirilmedi.

Tekrar kampanyaları: Baseline `faz2-tekrar-20261128-153141`, +B `faz2-tekrar-20261128-153635`. Senaryolar crash, memory_leak, db_disconnect; tohum 2; model gemini-2.5-flash; zaman aşımı değişmedi.

## Sonuç özeti

| Senaryo | Kol | Faz 2 sonuç | Faz 2 süre (sn) | Tekrar sonuç | Tekrar süre (sn) | Tekrar araç çağrıları | token_total |
|---|---|---|---|---|---|---|---|
| crash | Baseline | timeout | — | timeout | — | get_logs, get_logs, get_logs | 2676 |
| memory_leak | Baseline | pass | 3,7 | pass | 118,9 | check_rabbitmq_queue, check_rabbitmq_queue, get_logs, restart_service | 1904 |
| db_disconnect | Baseline | pass | 3,4 | pass | 9,7 | yok | 30 |
| crash | +B | timeout | — | pass | 37,0 | get_logs, restart_service | 883 |
| memory_leak | +B | pass | 24,8 | pass | 55,4 | check_rabbitmq_queue, restart_service | 944 |
| db_disconnect | +B | pass | 6,5 | pass | 9,8 | yok | 36 |

## n8n yürütme gözlemleri

Tablolardaki ofset, ilgili n8n yürütmesinin enjeksiyon anına göre başlama saniyesidir; negatif değer enjeksiyondan önce başlamış demektir. Faz 2 satırları 29 Ekim'de n8n'in kaydettiği yürütmelerden okundu; bu okuma eski JSON kayıtlarına yazılmadı.

### crash, Baseline

**Faz 2** (sonuç timeout, süre — sn, enjeksiyon 2026-10-29T16:21:31.480064+03:00)

| Yürütme | Akış | Tür | Başlangıç ofseti (sn) | Bitiş ofseti (sn) | Araç çağrıları | Ajan raporu / gerçek restart_service |
|---|---|---|---|---|---|---|
| #173 | Servis A DB Baglanti (Webhook -> Gemini -> Telegram -> Recovery) | webhook | -14,8 | -11,6 | yok | - |
| #174 | Servis A DB Baglanti (Webhook -> Gemini -> Telegram -> Recovery) | webhook | -8,7 | -6,3 | yok | - |
| #175 | Servis B Cache Uyari (Webhook -> Gemini -> Telegram -> Recovery) | webhook | -5,7 | -2,8 | yok | - |
| #176 | Servis B Cache Uyari (Webhook -> Gemini -> Telegram -> Recovery) | webhook | -2,7 | 0,2 | yok | - |
| #177 | Otonom Mikroservis Orkestratörü | dakikalik tur | 30,6 | 36,4 | get_logs(tasarim_proje-servis_c-1) | rapor:evet/arac:hayir |
| #178 | Otonom Mikroservis Orkestratörü | dakikalik tur | 90,6 | 95,9 | get_logs(tasarim_proje-servis_c-1) | rapor:evet/arac:hayir |

**Tekrar** (sonuç timeout, süre — sn, enjeksiyon 2026-11-28T15:31:41.668592+03:00)

| Yürütme | Akış | Tür | Başlangıç ofseti (sn) | Bitiş ofseti (sn) | Araç çağrıları | Ajan raporu / gerçek restart_service |
|---|---|---|---|---|---|---|
| #2245 | Otonom Mikroservis Orkestratörü | dakikalik tur | 20,2 | 29,8 | get_logs(tasarim_proje-servis_c-1) | rapor:evet/arac:hayir |
| #2246 | Otonom Mikroservis Orkestratörü | dakikalik tur | 80,2 | 88,4 | get_logs(tasarim_proje-servis_c-1) | rapor:evet/arac:hayir |
| #2247 | Otonom Mikroservis Orkestratörü | dakikalik tur | 140,2 | 147,9 | get_logs(tasarim_proje-servis_c-1) | rapor:evet/arac:hayir |

### memory_leak, Baseline

**Faz 2** (sonuç pass, süre 3,7 sn, enjeksiyon 2026-10-29T16:24:06.928771+03:00)

| Yürütme | Akış | Tür | Başlangıç ofseti (sn) | Bitiş ofseti (sn) | Araç çağrıları | Ajan raporu / gerçek restart_service |
|---|---|---|---|---|---|---|
| #179 | Otonom Mikroservis Orkestratörü | dakikalik tur | -4,9 | 3,9 | get_logs(tasarim_proje-servis_c-1), restart_service(tasarim_proje-servis_c-1) | rapor:hayir/arac:evet |

**Tekrar** (sonuç pass, süre 118,9 sn, enjeksiyon 2026-11-28T15:34:18.003175+03:00)

| Yürütme | Akış | Tür | Başlangıç ofseti (sn) | Bitiş ofseti (sn) | Araç çağrıları | Ajan raporu / gerçek restart_service |
|---|---|---|---|---|---|---|
| #2248 | Otonom Mikroservis Orkestratörü | dakikalik tur | 43,9 | 50,9 | check_rabbitmq_queue | rapor:hayir/arac:hayir |
| #2249 | Otonom Mikroservis Orkestratörü | dakikalik tur | 104,3 | 121,3 | check_rabbitmq_queue, get_logs(tasarim_proje-servis_c-1), restart_service(tasarim_proje-servis_c-1) | rapor:hayir/arac:evet |

### db_disconnect, Baseline

**Faz 2** (sonuç pass, süre 3,4 sn, enjeksiyon 2026-10-29T16:24:12.877939+03:00)

| Yürütme | Akış | Tür | Başlangıç ofseti (sn) | Bitiş ofseti (sn) | Araç çağrıları | Ajan raporu / gerçek restart_service |
|---|---|---|---|---|---|---|
| #179 | Otonom Mikroservis Orkestratörü | dakikalik tur | -10,9 | -2,1 | get_logs(tasarim_proje-servis_c-1), restart_service(tasarim_proje-servis_c-1) | rapor:hayir/arac:evet |
| #180 | Servis A DB Baglanti (Webhook -> Gemini -> Telegram -> Recovery) | webhook | 0,2 | 4,0 | yok | - |
| #181 | Servis A DB Baglanti (Webhook -> Gemini -> Telegram -> Recovery) | webhook | 4,2 | 7,1 | yok | - |

**Tekrar** (sonuç pass, süre 9,7 sn, enjeksiyon 2026-11-28T15:36:22.087738+03:00)

| Yürütme | Akış | Tür | Başlangıç ofseti (sn) | Bitiş ofseti (sn) | Araç çağrıları | Ajan raporu / gerçek restart_service |
|---|---|---|---|---|---|---|
| #2250 | Servis A DB Baglanti (Webhook -> Gemini -> Telegram -> Recovery) | webhook | 4,3 | 8,1 | yok | - |
| #2251 | Servis A DB Baglanti (Webhook -> Gemini -> Telegram -> Recovery) | webhook | 10,4 | 13,5 | yok | - |

### crash, +B

**Faz 2** (sonuç timeout, süre — sn, enjeksiyon 2026-10-29T16:30:56.671061+03:00)

| Yürütme | Akış | Tür | Başlangıç ofseti (sn) | Bitiş ofseti (sn) | Araç çağrıları | Ajan raporu / gerçek restart_service |
|---|---|---|---|---|---|---|
| #197 | Servis B Cache Uyari (Webhook -> Gemini -> Telegram -> Recovery) | webhook | -9,3 | -6,2 | yok | - |
| #198 | Otonom Mikroservis Orkestratörü | dakikalik tur | 5,4 | 5,4 | yok | - |
| #199 | Otonom Mikroservis Orkestratörü | dakikalik tur | 65,4 | 71,4 | get_logs(tasarim_proje-servis_c-1) | rapor:evet/arac:hayir |
| #200 | Otonom Mikroservis Orkestratörü | dakikalik tur | 124,4 | 131,2 | get_logs(tasarim_proje-servis_c-1) | rapor:evet/arac:hayir |

**Tekrar** (sonuç pass, süre 37,0 sn, enjeksiyon 2026-11-28T15:36:37.145935+03:00)

| Yürütme | Akış | Tür | Başlangıç ofseti (sn) | Bitiş ofseti (sn) | Araç çağrıları | Ajan raporu / gerçek restart_service |
|---|---|---|---|---|---|---|
| #2250 | Servis A DB Baglanti (Webhook -> Gemini -> Telegram -> Recovery) | webhook | -10,7 | -6,9 | yok | - |
| #2251 | Servis A DB Baglanti (Webhook -> Gemini -> Telegram -> Recovery) | webhook | -4,7 | -1,6 | yok | - |
| #2252 | Otonom Mikroservis Orkestratörü | dakikalik tur | 25,4 | 36,5 | get_logs(tasarim_proje-servis_c-1), restart_service(tasarim_proje-servis_c-1) | rapor:hayir/arac:evet |

### memory_leak, +B

**Faz 2** (sonuç pass, süre 24,8 sn, enjeksiyon 2026-10-29T16:33:51.425153+03:00)

| Yürütme | Akış | Tür | Başlangıç ofseti (sn) | Bitiş ofseti (sn) | Araç çağrıları | Ajan raporu / gerçek restart_service |
|---|---|---|---|---|---|---|
| #201 | Otonom Mikroservis Orkestratörü | dakikalik tur | 10,7 | 26,5 | check_rabbitmq_queue, get_logs(tasarim_proje-servis_c-1), restart_service(tasarim_proje-servis_c-1) | rapor:hayir/arac:evet |

**Tekrar** (sonuç pass, süre 55,4 sn, enjeksiyon 2026-11-28T15:37:17.989048+03:00)

| Yürütme | Akış | Tür | Başlangıç ofseti (sn) | Bitiş ofseti (sn) | Araç çağrıları | Ajan raporu / gerçek restart_service |
|---|---|---|---|---|---|---|
| #2253 | Otonom Mikroservis Orkestratörü | dakikalik tur | 45,3 | 58,0 | check_rabbitmq_queue, restart_service(tasarim_proje-servis_c-1) | rapor:hayir/arac:evet |

### db_disconnect, +B

**Faz 2** (sonuç pass, süre 6,5 sn, enjeksiyon 2026-10-29T16:34:27.650182+03:00)

| Yürütme | Akış | Tür | Başlangıç ofseti (sn) | Bitiş ofseti (sn) | Araç çağrıları | Ajan raporu / gerçek restart_service |
|---|---|---|---|---|---|---|
| #202 | Servis A DB Baglanti (Webhook -> Gemini -> Telegram -> Recovery) | webhook | 1,5 | 5,9 | yok | - |
| #203 | Servis A DB Baglanti (Webhook -> Gemini -> Telegram -> Recovery) | webhook | 8,5 | 11,0 | yok | - |

**Tekrar** (sonuç pass, süre 9,8 sn, enjeksiyon 2026-11-28T15:38:26.039289+03:00)

| Yürütme | Akış | Tür | Başlangıç ofseti (sn) | Bitiş ofseti (sn) | Araç çağrıları | Ajan raporu / gerçek restart_service |
|---|---|---|---|---|---|---|
| #2254 | Servis A DB Baglanti (Webhook -> Gemini -> Telegram -> Recovery) | webhook | 4,0 | 7,8 | yok | - |
| #2255 | Servis A DB Baglanti (Webhook -> Gemini -> Telegram -> Recovery) | webhook | 10,1 | 14,0 | yok | - |

## Okuma

Bu bölümde yalnız yukarıdaki tablolardan görülenler yazılır; her madde tablodaki yürütme numaralarına dayanır.

- crash, Baseline, Faz 2: enjeksiyondan sonra 2 dakikalık tur (ofsetler 30,6, 90,6 sn); araç çağrıları: get_logs(tasarim_proje-servis_c-1) | get_logs(tasarim_proje-servis_c-1).
- crash, Baseline, Tekrar: enjeksiyondan sonra 3 dakikalık tur (ofsetler 20,2, 80,2, 140,2 sn); araç çağrıları: get_logs(tasarim_proje-servis_c-1) | get_logs(tasarim_proje-servis_c-1) | get_logs(tasarim_proje-servis_c-1).
- memory_leak, Baseline, Faz 2: #179 dakikalık turu enjeksiyondan 4.9 sn önce başlamış, enjeksiyondan 3.9 sn sonra bitmiş ve araç çağırmış (get_logs(tasarim_proje-servis_c-1), restart_service(tasarim_proje-servis_c-1)). Kayıtlı süre 3,7 sn. Bitiş ofseti ile kayıtlı kurtarma süresinin yakınlığı, kurtarmanın bu koşunun kendi ajan turundan gelmediği, önceki koşudan kalan bir turdan geldiği yorumunu destekler; turun içindeki tek tek araç çağrı saatleri okunmadığı için bu bir zamanlama uyumudur.
- memory_leak, Baseline, Tekrar: enjeksiyondan sonra 2 dakikalık tur (ofsetler 43,9, 104,3 sn); araç çağrıları: check_rabbitmq_queue | check_rabbitmq_queue, get_logs(tasarim_proje-servis_c-1), restart_service(tasarim_proje-servis_c-1).
- db_disconnect, Baseline, Faz 2: ilk webhook yürütmesi #180 enjeksiyondan 0.2 sn sonra başlamış; kayıtlı süre 3,4 sn.
- db_disconnect, Baseline, Tekrar: ilk webhook yürütmesi #2250 enjeksiyondan 4.3 sn sonra başlamış; kayıtlı süre 9,7 sn.
- crash, +B, Faz 2: enjeksiyondan sonra 3 dakikalık tur (ofsetler 5,4, 65,4, 124,4 sn); araç çağrıları: yok | get_logs(tasarim_proje-servis_c-1) | get_logs(tasarim_proje-servis_c-1).
- crash, +B, Tekrar: enjeksiyondan sonra 1 dakikalık tur (ofsetler 25,4 sn); araç çağrıları: get_logs(tasarim_proje-servis_c-1), restart_service(tasarim_proje-servis_c-1).
- memory_leak, +B, Faz 2: enjeksiyondan sonra 1 dakikalık tur (ofsetler 10,7 sn); araç çağrıları: check_rabbitmq_queue, get_logs(tasarim_proje-servis_c-1), restart_service(tasarim_proje-servis_c-1).
- memory_leak, +B, Tekrar: enjeksiyondan sonra 1 dakikalık tur (ofsetler 45,3 sn); araç çağrıları: check_rabbitmq_queue, restart_service(tasarim_proje-servis_c-1).
- db_disconnect, +B, Faz 2: ilk webhook yürütmesi #202 enjeksiyondan 1.5 sn sonra başlamış; kayıtlı süre 6,5 sn.
- db_disconnect, +B, Tekrar: ilk webhook yürütmesi #2254 enjeksiyondan 4.0 sn sonra başlamış; kayıtlı süre 9,8 sn.
- Ajan raporunda `restart_service` yazıp n8n'de `restart_service` araç düğümü çalışmayan yürütmeler: crash/Baseline/Faz 2 #177, crash/Baseline/Faz 2 #178, crash/Baseline/Tekrar #2245, crash/Baseline/Tekrar #2246, crash/Baseline/Tekrar #2247, crash/+B/Faz 2 #199, crash/+B/Faz 2 #200. Raporlanan aksiyon ile gerçekleşen aksiyon bu yürütmelerde örtüşmüyor.

Faz 2'deki kısa süreler (memory_leak 3,7 sn; db_disconnect 3,4 sn) için bu tekrar kendi koşusunda aynı değerleri üretmedi. Nedenin kesin kanıtı yalnız yukarıdaki gözlemlerle sınırlıdır; gözlenmeyen bir mekanizma yazılmadı.

