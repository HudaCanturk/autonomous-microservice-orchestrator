# Bölüm 3.1 — İlgili Çalışmalar (Taslak)

Bu taslak, otonom onarım / kendini iyileştiren mikroservis ve LLM-ajan
değerlendirme literatüründeki çalışmaları özetler ve her birinin bu projedeki
hangi boşluğa denk geldiğini belirtir. Projedeki boşluklar sonraki fazların
gündemidir: ölçülebilir RunRecord + kampanya (Faz 1), snapshot / gözcü /
otomatik rollback (Faz 2), guardrail + zehirli telemetri + çapraz-model onay (Faz 3).

> Künye uyarısı: Aşağıdaki girdiler kavramsaldır. Kesin atıf bilgileri (yazar,
> yıl, yayın yeri, DOI) yazım aşamasında birincil kaynaktan doğrulanıp
> eklenecektir. 

---

## 1. MicroRemed
Mikroservis ortamlarında LLM-ajan tabanlı **otomatik onarım (remediation)**
yeteneğini uçtan uca ölçmeye odaklanır: arıza verildiğinde ajanın doğru onarım
eylemini seçip uygulayabilme başarısı. Bu projeyle örtüşen nokta; ancak buradaki
sistemde başarı yalnızca "servis ayağa kalktı mı" ile tanımlı. Boşluk: standart,
makine-okur bir onarım kaydı (RunRecord) ve karşılaştırılabilir metrik yok (Faz 1).

## 2. E2E-REME
Olayın tespitinden kök-neden ve onarımın doğrulanmasına kadar **uçtan uca
remediation** zincirini değerlendirir. Projedeki OODA döngüsü (gözlemle–analiz–
karar–uygula) bu zincirin pratik bir örneğidir. Boşluk: onarım sonrası "gerileme
yok" (no-regression) doğrulaması ve tekrar oynatılabilir bir değerlendirme
çerçevesi bulunmuyor (Faz 1 + Faz 2).

## 3. Stratus
Bulut/dağıtık sistemlerde dayanıklılık ve otonom operasyon senaryolarını ölçer;
özellikle ölçekleme ve kaynak yönetimi altında kararlılık. Bu projede failover ve
restart var ama ölçekleme yok. Boşluk: kontrollü, tekrarlanabilir kampanya
koşumları ve çok-senaryolu karşılaştırma altyapısı (Faz 1).

## 4. AIOpsLab
AIOps ajanları için **standart bir deneysel ortam/benchmark**: gözlemlenebilirlik
sinyalleri, arıza enjeksiyonu ve ajan müdahalesini tekrarlanabilir biçimde ölçer.
Bu proje benzer bileşenlere (Prometheus + arıza uçları + ajan) sahip ama
izole/tekrarlanabilir bir koşum sözleşmesi (inject/reset) yok. Boşluk: inject/reset
çerçevesi ve standart koşum tanımı (Faz 1 + Faz 2).

## 5. ITBench
BT operasyon görevlerinde ajanların uçtan uca performansını ölçen görev tabanlı
benchmark; farklı olay tiplerinde başarı ve verimliliği karşılaştırır. Projedeki
dört kaos senaryosu dar bir alt küme. Boşluk: senaryo çeşitliliği ve görev
başarısının çok boyutlu (süre, doğru araç, yan etki) ölçümü (Faz 1).

## 6. n8n Ekosistem Çalışması
Düşük-kod otomasyon (n8n) ile LLM ajanlarının orkestrasyonunu ve araç çağırma
desenlerini inceleyen çalışma(lar). Bu proje tam olarak n8n + LangChain + Gemini
üzerine kurulu. Boşluk: akışların kod olarak sürümlenmesi, tekrar üretilebilirliği
ve araç davranışının denetlenebilirliği (Faz 0'da JSON dışa aktarım; guardrail Faz 3).

## 7. ContainmentBench
Ajan eylemlerinin **sınırlanması/kapsanması (containment)** ve güvenli çalışma
sınırlarını ölçen değerlendirme: ajan yetkisini aşan ya da zararlı eylemleri ne
kadar engelleyebildiği. Bu projede ajan Docker soketine tam erişimle çalışır
(restart, start, exec). Boşluk: guardrail ve en-az-yetki sınırlaması, tehlikeli
eylem onayı (Faz 3).

## 8. HARD
Zorlu / düşmanca arıza ve onarım senaryolarında ajan dayanıklılığını ölçer;
kolay vakaların ötesinde gerçekçi zorluk sağlar. Projedeki senaryolar kontrollü ve
"kolay" (deterministik tetikleyiciler). Boşluk: daha zor, çok-nedenli ve
ağ/gecikme kaynaklı senaryolar (Faz 1+ ve ileride).

## 9. CAITLYN
Gözlemlenebilirlik verisi/telemetri üzerinden olay analizi ve ajan muhakemesini
değerlendiren çalışma. Bu projede Gemini, Prometheus metrik ve Docker loglarıyla
muhakeme yapar. Boşluk: telemetrinin güvenilirliği sorgulanmıyor; manipüle/zehirli
sinyal altında davranış ölçülmüyor (Faz 3 zehirli telemetri).

## 10. AgentAntibody
LLM ajanlarına yönelik **saldırı/zehirleme (prompt-injection, zehirli log)**
karşısında savunma/bağışıklık mekanizmalarını inceler. Projedeki ajan "Bağışıklık
Ajanı" olarak adlandırılsa da log/metin girdisini sorgulamadan muhakemeye alır.
Boşluk: prompt-injection tespiti, zehirli log senaryosu ve çapraz-model onay (Faz 3).

---

## Boşluk Haritası (özet)

| Boşluk | İlgili çalışmalar | Hangi faz |
|---|---|---|
| Ölçülebilir RunRecord + kampanya | MicroRemed, ITBench, Stratus | Faz 1 |
| inject/reset + tekrar oynatma | AIOpsLab, E2E-REME | Faz 1–2 |
| Snapshot / gözcü / otomatik rollback | E2E-REME | Faz 2 |
| Guardrail / en-az-yetki / eylem onayı | ContainmentBench | Faz 3 |
| Zehirli telemetri / prompt-injection savunması | CAITLYN, AgentAntibody | Faz 3 |
| Zor/çok-nedenli senaryolar | HARD | Faz 1+ |
| Akışların kod olarak sürümlenmesi | n8n ekosistem çalışması | Faz 0 (başlangıç) |
