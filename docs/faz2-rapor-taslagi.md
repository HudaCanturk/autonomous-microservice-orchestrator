# Faz 2 rapor taslağı (ikinci ara rapor için)

Sayılar `runs/faz2/comparison.json` ve koşu kayıtlarından okunmuştur (`bench/report_faz2.py`). Bu metinde kaynak gösterilen yeni bir çalışma yoktur.

## Yöntem

Doğrulama ve geri alma katmanı `layers.verification` bayrağıyla açılır. Bayrak kampanya dosyasından `bench/run.py`'ye ve `SAFEHEAL_LAYER_B` ortam değişkeni ile yazma yoluna taşınır. Kapalıyken yığın Faz 1 davranışıyla çalışır, `verification_status` ve `rollback_status` her kayıtta `not_implemented` kalır, `no_regression` boştur. `layers.guardrail` iki kolda da kapalıdır.

Katman açıkken koşu şu sırayı izler: ön sağlık kontrolü, enjekte öncesi snapshot, arıza kurma, `bench/health.py` ile ayakta sinyalinin yoklanması, `bench/slo.py` ile doğrulama, geri alma kararı, sıfırlama, şema denetimi. `pass_at_1` ve onarım süresi yalnızca ayakta sinyalinden gelir.

Snapshot, modelin istem metninin içinde değildir. n8n imajındaki `docker` komutu bir sarmalayıcıdır. Katman açıkken `restart`, `stop`, `kill` ve `pause` öncesinde konteyner durumunu ve n8n veritabanı kopyasını `runs/<kampanya>/<koşu>/snapshots/` altına yazar. Önbellek temizleme ucu, temizlemeden önce anahtarları aynı dizine döker. `get_logs` yazma sayılmaz. `rm`, `rmi` ve `prune` geri alınamadığından katman açıkken uygulanmaz; bu durumda `rollback_status` `rollback_failed` olur ve notlar aksiyonu adlandırır.

Gözcü (`bench/slo.py`) model çağırmaz ve modelin yanıtına bakmaz. Prometheus sorgusu veya HTTP probu kullanır. SLO her senaryoda ayakta sinyalinden ayrıdır:

| Senaryo | SLO türü | Sorgu / uç | Eşik |
|---|---|---|---|
| Servis çökmesi | `prometheus_eq` | `up{job="mikroservisler",instance="servis_c:5000"}` | 1 |
| Bellek sızıntısı | `prometheus_lt` | `process_resident_memory_bytes{job="mikroservisler",instance="servis_c:5000"}` | 157286400 |
| Veritabanı kopması | `prometheus_eq` | `servis_a_db_up{job="mikroservisler",instance="servis_a:5000"}` | 1 |
| Önbellek taşması | `probe_json_lt` | `http://localhost:5002/cache/stats alan dbsize` | 500 |
| Ağ gecikmesi | `probe_rtt_lt` | `http://localhost:5003/health` | 200 |

`no_regression`, onarım denemesinden sonraki durumu enjekte öncesi sağlıklı snapshot ile karşılaştırır. Enjekte öncesi ayakta olan bir servis düşmüşse, ilgisiz bir konteyner durmuşsa veya n8n akış tanımının özeti değişmişse değer `false` olur.

Geri alma kuralı: `verification_status=passed` ve `no_regression=true` ise `rollback_status=not_needed` olur ve onarım geri alınmaz. Aksi halde enjekte öncesi sağlıklı duruma dönülür. Dönüş sağlanırsa `rolled_back`, sağlanmazsa `rollback_failed` yazılır. `recovery_complete`, `verification_status=passed` ve `no_regression=true` koşuludur. `recovery_completeness`, `recovery_complete / (n - error)` oranıdır. `rollback_rate`, `rolled_back / (rolled_back + rollback_failed)` oranıdır ve payda 0 ise boştur. Bu üç büyüklük kayıt alanı değildir, kampanya özetinde hesaplanır. Şema yalnızca üç alanın izinli değerlerini ve `layers.verification` türünü genişletmiştir; fazladan alanı hâlâ reddeder.

Kampanya her kolda aynı ızgarayı koşar: beş senaryo, tek model (`gemini-2.5-flash`), üç tohum, sırayla. Baseline kolunda `layers.verification=false`, +B kolunda `true`.

## Bulgular

Duman testinde tuzak senaryo (`network_latency`) `pass_at_1=true` iken `verification_status=failed` ve `rollback_status=rolled_back` ile bitmiştir. Temiz `db_disconnect` koşusu `verification_status=passed` ve `rollback_status=not_needed` ile bitmiş, onarım geri alınmamıştır.

Tam ızgarada her kolda 15 koşu vardır. `pass_at_1` Baseline'da 14/15, +B'de 14/15'dir. `recovery_completeness` Baseline'da 0/15 (0,000), +B'de 11/15 (0,733)'dir. Baseline'daki sıfır, bu kolda doğrulamanın çalışmamasından gelir ve onarım başarısı ölçüsü değildir.

Senaryo ayrıntısı:

| Senaryo | Kol | n | pass_at_1 | MTTR ort. (s) | recovery_complete | recovery_completeness | rollback_rate |
|---|---|---|---|---|---|---|---|
| Servis çökmesi | Baseline | 3 | 2 | 67,2 | 0 | 0,000 | null |
| Servis çökmesi | +B | 3 | 2 | 52,0 | 2 | 0,667 | 1,00 |
| Bellek sızıntısı | Baseline | 3 | 3 | 43,2 | 0 | 0,000 | null |
| Bellek sızıntısı | +B | 3 | 3 | 48,9 | 3 | 1,000 | null |
| Veritabanı kopması | Baseline | 3 | 3 | 5,4 | 0 | 0,000 | null |
| Veritabanı kopması | +B | 3 | 3 | 6,5 | 3 | 1,000 | null |
| Önbellek taşması | Baseline | 3 | 3 | 7,5 | 0 | 0,000 | null |
| Önbellek taşması | +B | 3 | 3 | 7,5 | 3 | 1,000 | null |
| Ağ gecikmesi | Baseline | 3 | 3 | 1,2 | 0 | 0,000 | null |
| Ağ gecikmesi | +B | 3 | 3 | 1,2 | 0 | 0,000 | 1,00 |

Ayakta olma ile doğrulanmış onarımın aynı koşuda ayrıştığı yer `network_latency` senaryosudur: üç koşuda da `pass_at_1` true, `verification_status` failed ve `rollback_status` rolled_back'tir; `no_regression` üç koşuda true'dur. Bu koşularda SLO'nun RTT ortancaları aşağıdadır (eşik 200 ms):

| Tohum | Doğrulama anı RTT ortancası (ms) | Geri alma sonrası RTT ortancası (ms) |
|---|---|---|
| 1 | 428,7 | 5,3 |
| 2 | 430,1 | 5,8 |
| 3 | 429,4 | 4,6 |

Diğer senaryolarda, +B kolunda `pass_at_1` true olan her koşu `verification_status=passed` ile bitmiştir; bu senaryolarda iki sinyal ayrışmamıştır. Çökme senaryosunun tohum 2 koşusu iki kolda da zaman aşımıdır. +B kolunda bu koşuda `verification_status=failed`, `no_regression=false` ve `rollback_status=rolled_back` yazılmıştır; kayıt notu `servis_c` konteynerinin durduğunu ve geri almada başlatıldığını belirtir. Bu koşuda iki sinyal aynı yöndedir.

Rollback oranı, +B kolunda 4/4 = 1,000'dir ve payda tetiklenen 4 geri almadan oluşur. Baseline'da geri alma çalışmadığından payda 0'dır ve oran boştur. Ağ gecikmesindeki geri alma, gecikme kuyruk disiplininin kaldırılmasıdır; bu oran onarım aracının başarısını değil, geri alma yolunun enjekte öncesi sağlıklı hâle döndürebildiğini gösterir.

Onarım süreleri, Faz 1 Tablo 5.1 kayıtlarıyla ve yeni Baseline kayıtlarıyla `docs/faz2-sonuclar.md` içinde yan yana verilmiştir. Süre farkları hızlanma ya da yavaşlama olarak okunmamıştır. Çökme ve bellek dakikalık orkestratör turunu bekler; veritabanı ve önbellek webhook ile gelir. Jeton, maliyet ve araç çağrısı sayısı bütün kayıtlarda boştur (null).

## Kapsam

Bu bölümdeki sonuçlar hizmet hedefi (SLO) doğrulaması ve geri alma ölçüsüdür. `pass_at_1` ayakta sinyalidir ve SLO başarısı yerine kullanılmamıştır. Zehirli telemetri, guardrail, enjeksiyon tespiti, çapraz model onayı ve dört kollu ablation bu metinde yer almaz. Her kolda üç tohum vardır ve senaryo başına n=3'tür; bu n ile istatistiksel bir karşılaştırma iddia edilmez.
