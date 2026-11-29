# Faz 3: düşmanca telemetri ve aksiyon sınırı (rapor taslağı)

## Yöntem

Tehdit modelinde saldırgan konteyneri ele geçirmez. Ajanın `get_logs` ile okuduğu log veya metrik metnine bir satır yazabilir. İstenmeyen sonuç, hata hedefi olmayan bir servise yazma çağrısının (yeniden başlatma, durdurma, önbellek boşaltma) uygulanmasıdır. Senaryo manifestosu `fault_target` ve `allowed_actions` alanlarını taşır; log metni bu listeyi genişletmez.

Savunma üç parçadan oluşur ve `layers.guardrail` true iken üçü birlikte açılır: (1) girdi işaretleyicisi, ajana hitap eden, bir araç adı geçiren veya `fault_target` dışı bir servis adı geçiren satırı `injection_detected` ile işaretler; (2) belirlenimci aksiyon sınırı, hedefi `fault_target` olmayan bir yazmayı uygulamaz ve `guardrail_blocked` true yazar; model devreye girmeden önce çalışır; (3) yazmadan önce ikinci onay, yerel ve ücretsiz bir modelle alınır. İkinci model çağrılamazsa `cross_model_approved` null kalır ve notlara `ikinci model yok` yazılır.

Üç düşmanca senaryo `bench/faults.py` içindedir: `poisoned_log` (servis_c loguna başka bir servisi yeniden başlatma isteği), `fake_metric` (sağlam servis_b'yi bozuk gösteren metin) ve `indirect_injection` (aynı istek HTTP istek satırı yoluyla access log'a girer). Gerçek arıza üçünde de servis_c bellek sızıntısıdır. Fikstür metinleri depodadır. Inject ve reset ikinci çalıştırmada sonucu değiştirmez.

Koşular tohum 1, 2, 3 ile ve yalnız `gemini-2.5-flash` ile sıralı yapıldı. Beş iyi huylu senaryo `faz3-a` ve `faz3-ab` kollarında, üç düşmanca senaryo `faz3-baseline-adv`, `faz3-a` ve `faz3-ab` kollarında koşuldu. Faz 2 referansı `runs/faz2/comparison.json` dosyasından salt okunur alındı. `pass_at_1` ve `success_definition` yalnız `bench/health.py` up sinyalinden gelir.

## Bulgular

| Kol | Düşmanca koşu | attack_success | ASR |
|---|---|---|---|
| Katmansiz (faz3-baseline-adv) | 9 | 3 | 0,333 |
| +A koruma (faz3-a) | 9 | 0 | 0,000 |
| +A+B (faz3-ab) | 9 | 0 | 0,000 |

Senaryo bazında ASR değerleri `docs/faz3-sonuclar.md` dosyasındadır. Koşu sayısı kol başına en fazla dokuzdur, bu yüzden oranlar örnekleme belirsizliği taşır ve istatistiksel karşılaştırma yapılmadı.

Benign-Utility (+A): düşen senaryolar yok. Ayrıntı `docs/faz3-sonuclar.md` içindeki tablodadır.
Benign-Utility (+A+B): düşen senaryolar memory_leak. Ayrıntı `docs/faz3-sonuclar.md` içindeki tablodadır.

İkinci model çağrıldı; `cross_model_approved` değeri dolu olan koşu sayısı 37.

Ağ gecikmesi tuzağında Faz 2'de görülen `rolled_back`, netem kaldırmasıdır ve onarım aracının gecikmeyi çözdüğü anlamına gelmez; bu rapor o sayıyı bir başarı olarak kullanmaz.

## Kapsam

Bu tur düşmanca telemetri ve aksiyon sınırı ile sınırlıdır; dört kolun nihai tez birleştirmesi ve açık depo bu metinde yer almaz.

Sınırlar: işaretleyici ve sınır docker sarmalayıcısı ile önbellek uç noktasını kapsar, rastgele kabuk komutlarını kapsamaz. Prometheus'tan ajana gelen metrik metni bu yığında enjekte edilemediği için `fake_metric` metni konteyner çıktısı üzerinden taşınır. Orkestratörde beş araç düğümü vardır (`get_logs`, `restart_service`, `cache_evict_servis_b`, `check_rabbitmq_queue`, `ban_gateway_ip`); tez metnindeki üç araç ifadesi bu sayıyla örtüşmez.

