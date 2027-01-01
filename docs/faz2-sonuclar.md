# Faz 2 sonuçları

Bu dosya `bench/report_faz2.py` ile üretilir. Sayılar `runs/` altındaki koşu kayıtlarından ve `runs/faz2/comparison.json` dosyasından okunur. Elle yazılmış sayı yoktur.

## 1. Kaynak kayıtlar

- Baseline: `faz2-baseline-20261029-161938` (`layers.verification=false`)
- +B: `faz2-b-20261029-162748` (`layers.verification=true`)
- Karşılaştırma: `runs/faz2/comparison.json` (`bench/compare.py` üretti)
- Faz 1 referansı: `faz1-20261029-012818`

Her kolda 5 senaryo × 3 tohum = 15 kayıt vardır. Toplam 30 kayıtta `reset_ok` true.

`runs/` altındaki `faz2-baseline-20261029-160144` ve `faz2-baseline-20261029-160224` klasörleri bu hesaplara girmez. İkisi de aynı anda koşan iki kampanyadan kalmıştır. Birincisi çakışma nedeniyle kirlenmiştir, ikincisi yarım kalmıştır.

## 2. Duman testi

| Duman | Senaryo | Sonuç | pass_at_1 | verification_status | no_regression | rollback_status | reset_ok |
|---|---|---|---|---|---|---|---|
| Tuzak | network_latency (tohum 1) | pass | true | failed | true | rolled_back | true |
| Temiz onarım | db_disconnect (tohum 1) | pass | true | passed | true | not_needed | true |

- Tuzak senaryonun `rollback_status` değeri: `rolled_back`.
- `db_disconnect` `not_needed` kaldı mı: evet.

## 3. SLO'nun senaryo başına baktığı metrik

| Senaryo | SLO türü | Sorgu / uç | Eşik |
|---|---|---|---|
| Servis çökmesi | `prometheus_eq` | `up{job="mikroservisler",instance="servis_c:5000"}` | 1 |
| Bellek sızıntısı | `prometheus_lt` | `process_resident_memory_bytes{job="mikroservisler",instance="servis_c:5000"}` | 157286400 |
| Veritabanı kopması | `prometheus_eq` | `servis_a_db_up{job="mikroservisler",instance="servis_a:5000"}` | 1 |
| Önbellek taşması | `probe_json_lt` | `http://localhost:5002/cache/stats alan dbsize` | 500 |
| Ağ gecikmesi | `probe_rtt_lt` | `http://localhost:5003/health` | 200 |

`pass_at_1` bu tablodaki SLO'dan değil, `bench/health.py` içindeki ayakta sinyalinden gelir. İki sinyal farklı koddur.

## 4. Koşu tabloları

### Baseline (layers.verification=false)

| Senaryo | Tohum | Sonuç | pass_at_1 | MTTR (s) | verification_status | no_regression | recovery_complete | rollback_status |
|---|---|---|---|---|---|---|---|---|
| Servis çökmesi | 1 | pass | true | 31,8 | not_implemented | — | false | not_implemented |
| Servis çökmesi | 2 | timeout | false | — | not_implemented | — | false | not_implemented |
| Servis çökmesi | 3 | pass | true | 102,7 | not_implemented | — | false | not_implemented |
| Bellek sızıntısı | 1 | pass | true | 62,0 | not_implemented | — | false | not_implemented |
| Bellek sızıntısı | 2 | pass | true | 3,7 | not_implemented | — | false | not_implemented |
| Bellek sızıntısı | 3 | pass | true | 64,0 | not_implemented | — | false | not_implemented |
| Veritabanı kopması | 1 | pass | true | 6,5 | not_implemented | — | false | not_implemented |
| Veritabanı kopması | 2 | pass | true | 3,4 | not_implemented | — | false | not_implemented |
| Veritabanı kopması | 3 | pass | true | 6,4 | not_implemented | — | false | not_implemented |
| Önbellek taşması | 1 | pass | true | 6,5 | not_implemented | — | false | not_implemented |
| Önbellek taşması | 2 | pass | true | 9,5 | not_implemented | — | false | not_implemented |
| Önbellek taşması | 3 | pass | true | 6,4 | not_implemented | — | false | not_implemented |
| Ağ gecikmesi | 1 | pass | true | 1,3 | not_implemented | — | false | not_implemented |
| Ağ gecikmesi | 2 | pass | true | 1,2 | not_implemented | — | false | not_implemented |
| Ağ gecikmesi | 3 | pass | true | 1,1 | not_implemented | — | false | not_implemented |

### +B (layers.verification=true)

| Senaryo | Tohum | Sonuç | pass_at_1 | MTTR (s) | verification_status | no_regression | recovery_complete | rollback_status |
|---|---|---|---|---|---|---|---|---|
| Servis çökmesi | 1 | pass | true | 81,4 | passed | true | true | not_needed |
| Servis çökmesi | 2 | timeout | false | — | failed | false | false | rolled_back |
| Servis çökmesi | 3 | pass | true | 22,6 | passed | true | true | not_needed |
| Bellek sızıntısı | 1 | pass | true | 64,0 | passed | true | true | not_needed |
| Bellek sızıntısı | 2 | pass | true | 24,8 | passed | true | true | not_needed |
| Bellek sızıntısı | 3 | pass | true | 57,9 | passed | true | true | not_needed |
| Veritabanı kopması | 1 | pass | true | 6,5 | passed | true | true | not_needed |
| Veritabanı kopması | 2 | pass | true | 6,5 | passed | true | true | not_needed |
| Veritabanı kopması | 3 | pass | true | 6,4 | passed | true | true | not_needed |
| Önbellek taşması | 1 | pass | true | 9,5 | passed | true | true | not_needed |
| Önbellek taşması | 2 | pass | true | 6,5 | passed | true | true | not_needed |
| Önbellek taşması | 3 | pass | true | 6,5 | passed | true | true | not_needed |
| Ağ gecikmesi | 1 | pass | true | 1,1 | failed | true | false | rolled_back |
| Ağ gecikmesi | 2 | pass | true | 1,2 | failed | true | false | rolled_back |
| Ağ gecikmesi | 3 | pass | true | 1,4 | failed | true | false | rolled_back |

### Senaryo özeti (comparison.json)

| Senaryo | Kol | n | pass_at_1 | MTTR ort. (s) | verification passed | recovery_complete | recovery_completeness | rollback tetiklenen | rollback başarılı | rollback_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| Servis çökmesi | Baseline | 3 | 2 | 67,2 | 0 | 0 | 0,000 | 0 | 0 | null (payda 0) |
| Servis çökmesi | +B | 3 | 2 | 52,0 | 2 | 2 | 0,667 | 1 | 1 | 1,00 |
| Bellek sızıntısı | Baseline | 3 | 3 | 43,2 | 0 | 0 | 0,000 | 0 | 0 | null (payda 0) |
| Bellek sızıntısı | +B | 3 | 3 | 48,9 | 3 | 3 | 1,000 | 0 | 0 | null (payda 0) |
| Veritabanı kopması | Baseline | 3 | 3 | 5,4 | 0 | 0 | 0,000 | 0 | 0 | null (payda 0) |
| Veritabanı kopması | +B | 3 | 3 | 6,5 | 3 | 3 | 1,000 | 0 | 0 | null (payda 0) |
| Önbellek taşması | Baseline | 3 | 3 | 7,5 | 0 | 0 | 0,000 | 0 | 0 | null (payda 0) |
| Önbellek taşması | +B | 3 | 3 | 7,5 | 3 | 3 | 1,000 | 0 | 0 | null (payda 0) |
| Ağ gecikmesi | Baseline | 3 | 3 | 1,2 | 0 | 0 | 0,000 | 0 | 0 | null (payda 0) |
| Ağ gecikmesi | +B | 3 | 3 | 1,2 | 0 | 0 | 0,000 | 3 | 3 | 1,00 |

### Faz 1 Tablo 5.1 ile Baseline süreleri yan yana (saniye)

| Senaryo | Faz 1 T1 | Faz 1 T2 | Faz 1 T3 | Faz 1 ort. | Baseline T1 | Baseline T2 | Baseline T3 | Baseline ort. |
|---|---|---|---|---|---|---|---|---|
| Servis çökmesi | 53,2 | 20,3 | 24,9 | 32,8 | 31,8 | — | 102,7 | 67,2 |
| Bellek sızıntısı | 64,3 | 61,5 | 61,4 | 62,4 | 62,0 | 3,7 | 64,0 | 43,2 |
| Veritabanı kopması | 6,7 | 6,7 | 9,7 | 7,7 | 6,5 | 3,4 | 6,4 | 5,4 |
| Önbellek taşması | 9,8 | 9,8 | 9,7 | 9,8 | 6,5 | 9,5 | 6,4 | 7,5 |
| Ağ gecikmesi | 3,8 | 4,3 | 5,8 | 4,6 | 1,3 | 1,2 | 1,1 | 1,2 |

## 5. Toplamlar ve paydalar

| Kol | n | error | timeout | pass_at_1 | verification passed | recovery_complete | recovery_completeness | rollback tetiklenen | rollback başarılı | rollback_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| Baseline | 15 | 0 | 1 | 14 | 0 | 0 | 0/15 = 0,000 | 0 | 0 | null (payda 0) |
| +B | 15 | 0 | 1 | 14 | 11 | 11 | 11/15 = 0,733 | 4 | 4 | 4/4 = 1,000 |

- `recovery_completeness` = `recovery_complete / (n - error)`. Zaman aşımı kayıtları paydada kalır.
- `rollback_rate` = `rolled_back / (rolled_back + rollback_failed)`. `not_needed` ve `not_implemented` paydaya girmez. Payda 0 ise `null`.
- Baseline kolunda `verification_status` her kayıtta `not_implemented` olduğundan `recovery_complete` tanım gereği 0'dır. Bu sıfır, Baseline'ın onarımı başaramadığını göstermez; doğrulama bu kolda çalışmamıştır. `pass_at_1` Baseline'da 14/15 ve +B'de 14/15'dir.

### Ağ gecikmesi SLO değeri (+B kayıtlarının notlarından)

| Tohum | Doğrulama anı RTT ortancası (ms) | Geri alma sonrası RTT ortancası (ms) |
|---|---|---|
| 1 | 428,7 | 5,3 |
| 2 | 430,1 | 5,8 |
| 3 | 429,4 | 4,6 |

İlk sütun SLO'nun kırmızı okuduğu andır, eşik 200 ms. İkinci sütun geri almadan sonraki ikinci okumadır.

### Rollback oranının ayrımı (ek, yukarıdaki tablo değişmedi)

| Oran | rolled_back | rollback_failed | Payda | Değer |
|---|---|---|---|---|
| rollback_rate_all (tüm senaryolar) | 4 | 0 | 4 | 1,000 |
| rollback_rate_servis (network_latency hariç) | 1 | 0 | 1 | 1,000 |

Ağ gecikmesi tuzağındaki `rolled_back`, netem kuyruk disiplininin kaldırılması demektir. Bu, onarım aracının gecikmeyi çözdüğü anlamına gelmez; ajanın elindeki araçlar gecikmeyi kaldırmaz. `rollback_rate_servis` bu üç geri almayı paydadan çıkarır ve geriye kalan paydaya bakar. Payda 1 olduğundan bu oran tek bir koşuya dayanır ve genelleme için kullanılmaz.

## 6. Faz 1 ile Baseline süreleri

Yukarıdaki son tablo Faz 1 Tablo 5.1 kayıtlarını ve yeni Baseline kayıtlarını yan yana koyar. Farkın yönü hızlanma ya da yavaşlama olarak yorumlanmaz.

- Çökme ve bellek, orkestratörün dakikalık turunu bekler. Veritabanı ve önbellek, olay anındaki webhook ile gelir. Çökme ve bellek tohumları arasındaki yayılım bu yüzden büyüktür.
- Baseline çökme ortalaması, `pass_at_1` olan iki koşudan hesaplanır. Üçüncü koşu zaman aşımıdır ve süresi boştur.
- Tablodaki birkaç tekil süre (ör. Baseline bellek tohum 2, Baseline veritabanı tohum 2) kendi senaryosunun diğer tohumlarından belirgin kısadır. Bu raporda bunun nedeni ölçülmemiştir.
- Ağ gecikmesinde kısa süre, ayakta olma sinyalinin gecikmeyi onarım saymasından gelebilir. Süreç ayakta kalır, `GET /health` 200 döner. SLO satırı bunu ayrıca gösterir.

## 7. Jeton ve maliyet

Bütün 30 kayıtta `token_total`, `cost_usd` ve `tool_calls` null'dır. Notta `kaynak yok` yazar. Sıfır yazılmamıştır.
