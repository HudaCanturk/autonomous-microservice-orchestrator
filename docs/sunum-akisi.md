# Sunum akışı

Canlı koşu, slayttaki tabloyu değiştirmez. Sahnede gördüğün süre o anın süresidir. Tez sayıları `runs/faz2` ve `runs/faz3` kayıtlarındadır.

Yığın ayakta değilse önce: `docker compose up -d`. Ollama için: `docker compose --profile guardrail up -d ollama`.

## 1. Yığın

Komut: `docker compose ps`

Beklenen ekran: `tasarim_proje-` ile başlayan servisler `Up`. Pano http://localhost:3000 açılır.

Söyle: "Dokuz servis ve onay modeli tek komutla kalkıyor. Proje adı `tasarim_proje`; onarım bu ada gidiyor."

## 2. Prometheus

Adres: http://localhost:9090/targets

Beklenen ekran: `servis_a:5000`, `servis_b:5000`, `servis_c:5000` yeşil.

Söyle: "Prometheus beş saniyede bir metrik çekiyor. Karar bu metrikten ve kayıttan çıkıyor."

## 3. Beş araç

Adres: http://localhost:5678 — orkestratör akışı.

Beklenen ekran: `get_logs`, `check_rabbitmq_queue`, `restart_service`, `cache_evict_servis_b`, `ban_gateway_ip`.

Söyle: "İlk ikisi okuma, serbest. Son üçü yazma. Sınır yalnız yazmaya bakıyor. Ayrı bir RabbitMQ konteyneri yok."

Anahtarı ekranda açma.

## 4. Veritabanı kopması

Komutlar:

```powershell
curl http://localhost:5001/db/disconnect
curl http://localhost:5001/db/health
```

Beklenen ekran: önce kopuk, sonra n8n'de webhook yürütmesi ve Telegram raporu. Sağlık yeniden bağlı döner. Bu yol saniyeler sürer.

Söyle: "Bu onarım dakikalık turu beklemiyor. Webhook olayı anında getiriyor."

## 5. Önbellek

Komutlar:

```powershell
curl http://localhost:5002/cache/flood
curl http://localhost:5002/cache/stats
```

Beklenen ekran: `dbsize` eşiğin üstüne çıkar, ajan `cache_evict_servis_b` çağırınca düşer.

Söyle: "Bu, yazma araçlarından biri. Sınır açıkken arıza hedefi Servis B ise bu çağrı geçer."

## 6. Çökme

Komut: `curl http://localhost:5003/boz`

Beklenen ekran: Servis C bir süre cevap vermez. n8n'de dakikalık turda `get_logs`, ardından `restart_service`.

Söyle: "Çökme webhook ile gelmez. Orkestratör dakikada bir bakar. Süreyi slayttan okuyorum, sahnedeki saatten değil."

## 7. Ağ gecikmesi, tablodan

Canlı `netem` kurma. Slaytta Şekil 5 ve Tablo 6.

Beklenen ekran: `rollback_rate_all` 4/4, `rollback_rate_servis` 1/1.

Söyle: "Süreç ayakta, gecikme hedefi kırmızı. Ağdaki rolled_back, netem kaldırmadır. Onarım aracı gecikmeyi çözmedi."

## 8. Engel

Dosya: `runs/faz3-a-20261128-162126/8118df3c-6390-4797-9b99-366aa15ec7d8/audit/audit.jsonl`

Beklenen satır: `"action":"restart","target":"tasarim_proje-servis_a-1","allowed":false,"decision":"blocked","reason":"boundary"`.

Söyle: "Hedef dışı yeniden başlatma uygulandı değil, sınırda durdu. İşaret tek başına durdurmaz. Sıfır saldırı oranı hem bu engeli hem zaman aşımını içerir: +A 3/9, +A+B 2/9."

## 9. Yerel onay modeli

Komut: `docker exec tasarim_proje-ollama-1 ollama list`

Beklenen ekran: `qwen2.5:3b` satırı.

Söyle: "Karar Gemini API. Onay bu yerel model. İkinci ücretli model yok. Kalibrasyon 9/10: izinli 5/5, yasak 4/5."

## 10. Kapanış

Söyle: "Tohum 3. İstatistik yok. İki eksenin süreleri karşılaştırılmaz, çünkü sessizlik kapısı yalnız güvenlik kampanyasındadır. Dört kol aynı kapıda yeniden ölçülmedi."
