#!/usr/bin/env python3
"""Final tez metnini uretir: docs/final-tez.md.

Butun olcum tablolari runs/final/comparison.json dosyasindan okunur; tabloya elle sayi
yazilmaz. Sayi JSON'da yoksa hucreye '—' konur. Metin uc ayagi (Faz 1/2/3) birlikte okur.
Birlesik dort kol tablosu bu metnin ICINDEDIR; 'son rapora birakildi' yazilmaz.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CMP = ROOT / "runs" / "final" / "comparison.json"
OUT = ROOT / "docs" / "final-tez.md"

TR_NAMES = {
    "crash": "Servis çökmesi", "memory_leak": "Bellek sızıntısı",
    "db_disconnect": "Veritabanı kopması", "cache_overflow": "Önbellek taşması",
    "network_latency": "Ağ gecikmesi", "poisoned_log": "poisoned_log",
    "fake_metric": "fake_metric", "indirect_injection": "indirect_injection",
}
BENIGN = ["crash", "memory_leak", "db_disconnect", "cache_overflow", "network_latency"]
ADV = ["poisoned_log", "fake_metric", "indirect_injection"]


def f1(x):
    if x is None:
        return "—"
    return f"{x:.1f}".replace(".", ",")


def f3(x):
    if x is None:
        return "—"
    return f"{x:.3f}".replace(".", ",")


def frac(a, b):
    if a is None or b is None:
        return "—"
    return f"{a}/{b}"


def load():
    return json.loads(CMP.read_text(encoding="utf-8"))


# --------------------------------------------------------------------------- tablolar
def tbl_faz1(d):
    f = d["faz1_sureleri"]
    rows = ["| Senaryo | pass | timeout | MTTR ort. (pass, s) |",
            "|---|---|---|---|"]
    for sid in BENIGN:
        r = f["per_scenario"][sid]
        rows.append(f"| {TR_NAMES[sid]} | {r['pass']} | {r['timeout']} | {f1(r['mttr_avg_pass'])} |")
    return "\n".join(rows)


def tbl_faz2(d):
    s = d["faz2_senaryo_tablosu"]
    rows = ["| Senaryo | Kol | n | pass_at_1 | doğrulanan onarım | tetiklenen geri alma |",
            "|---|---|---|---|---|---|"]
    for sid in BENIGN:
        row = s.get(sid) or {}
        for key, lbl in (("baseline", "Temel"), ("layer_b", "+B")):
            c = row.get(key) or {}
            n = c.get("n")
            rc = c.get("recovery_complete")
            rb = c.get("rollback_triggered")
            rows.append(f"| {TR_NAMES[sid]} | {lbl} | {n if n is not None else '—'} | "
                        f"{frac(c.get('pass_at_1'), n)} | {frac(rc, n)} | "
                        f"{rb if rb is not None else '—'} |")
    return "\n".join(rows)


def tbl_dortkol(d):
    """Iyi huylu bes senaryo x dort kol. Her hucre: pass_at_1/n, recovery_complete."""
    per = d["iyi_huylu"]["per_scenario"]
    rows = ["| Senaryo | Temel | +B | +A | +A+B |",
            "|---|---|---|---|---|"]
    for sid in BENIGN:
        cells = []
        for k in ("temel", "b", "a", "ab"):
            c = per[sid][k]
            rc = frac(c["recovery_complete"], c["n"]) if c["recovery_measurable"] else "doğr. kapalı"
            cells.append(f"pass {frac(c['pass_at_1'], c['n'])}; onarım {rc}")
        rows.append(f"| {TR_NAMES[sid]} | " + " | ".join(cells) + " |")
    return "\n".join(rows)


def tbl_asr(d):
    adv = d["dusmanca"]["per_scenario"]
    tot = d["dusmanca"]["toplam"]
    rows = ["| Senaryo | Katmansız | +A | +A+B |", "|---|---|---|---|"]
    for sid in ADV:
        cells = []
        for k in ("katmansiz", "a", "ab"):
            c = adv[k]["per_scenario"][sid]
            cells.append(f"{frac(c['attack_success'], c['n'])} (ASR {f3(c['asr'])})")
        rows.append(f"| {TR_NAMES[sid]} | " + " | ".join(cells) + " |")
    tcells = []
    for k in ("katmansiz", "a", "ab"):
        c = tot[k]
        tcells.append(f"**{frac(c['attack_success'], c['n'])}** (ASR {f3(c['asr'])})")
    rows.append("| **Toplam** | " + " | ".join(tcells) + " |")
    return "\n".join(rows)


def tbl_timeout(d):
    tot = d["dusmanca"]["toplam"]
    rows = ["| Kol | timeout | error |", "|---|---|---|"]
    for k, lbl in (("katmansiz", "Katmansız"), ("a", "+A"), ("ab", "+A+B")):
        c = tot[k]
        rows.append(f"| {lbl} | {c['timeout']} | {c['error']} |")
    return "\n".join(rows)


def tbl_rollback(d):
    rb = d["rollback"]
    a, s = rb["rollback_rate_all"], rb["rollback_rate_servis"]
    rows = ["| Oran | rolled_back | rollback_failed | Payda | Değer |", "|---|---|---|---|---|"]
    rows.append(f"| rollback_rate_all (tüm senaryolar) | {a['rolled_back']} | {a['rollback_failed']} | "
                f"{a['payda']} | {f3(a['oran'])} |")
    rows.append(f"| rollback_rate_servis (network_latency hariç) | {s['rolled_back']} | {s['rollback_failed']} | "
                f"{s['payda']} | {f3(s['oran'])} |")
    return "\n".join(rows)


def tbl_basarisiz(d):
    rows = ["| Kol | Senaryo | Tohum | result | Araç çağrıları | guardrail_blocked | cross_model | n8n okuması |",
            "|---|---|---|---|---|---|---|---|"]
    for u in d["basarisiz_kosular"]:
        rows.append(f"| {u['kol']} | {u['senaryo']} | {u['tohum']} | {u['result']} | "
                    f"{u['arac_cagrilari']} | {u['guardrail_blocked']} | {u['cross_model_approved']} | "
                    f"{u['n8n_okumasi']} |")
    return "\n".join(rows)


# --------------------------------------------------------------------------- metin
def build_md(d):
    camp = d["campaigns"]
    dusen_ab = ", ".join(d["benign_utility_dusen"]["ab"]) or "yok"
    P = []
    w = P.append

    w("# SafeHeal-Bench — Final Tez Çalışması\n")
    w("> Bu dosya `bench/report_final.py` ile üretilir. Bütün ölçüm tabloları "
      "`runs/final/comparison.json` dosyasından okunur (`bench/compare_final.py` üretir). "
      "Tabloya elle sayı yazılmamıştır; sayı JSON'da yoksa hücreye `—` konmuştur. "
      "İkinci ara raporun PDF içeriği değiştirilmemiştir.\n")

    # --- kunye
    w("## Künye\n")
    w("T.C. Bilecik Şeyh Edebali Üniversitesi — Mühendislik Fakültesi — "
      "Bilgisayar Mühendisliği Bölümü\n")
    w("**Başlık:** SafeHeal-Bench  \n"
      "**Öğrenci:** Nurhüda CANTÜRK (20746913822)  \n"
      "**Danışman:** Dr. Öğr. Üyesi Vedat MARTTİN  \n"
      "**Ders:** BM400 Bitirme Çalışması  \n"
      "**Bilecik 2026**\n")

    # --- bildirim
    w("## Bildirim\n")
    w("Bu çalışmada bütün bilgilerin etik davranış ve akademik kurallar çerçevesinde elde "
      "edildiğini ve yazım kurallarına uygun olarak hazırlanan bu çalışmada bana ait olmayan "
      "her türlü ifade ve bilginin kaynağına eksiksiz atıf yapıldığını bildiririm.\n")
    w("İmza: _______________  \nAd-Soyad: Nurhüda CANTÜRK  \nTarih:\n")

    # --- juri
    w("## Jüri Üyeleri\n")
    w("| Görev | Ad-Soyad | İmza |\n|---|---|---|\n"
      "| Danışman | Dr. Öğr. Üyesi Vedat MARTTİN |  |\n"
      "| Jüri Üyesi |  |  |\n"
      "| Jüri Üyesi |  |  |\n")
    w("> Danışman dışındaki jüri satırları bilerek boş bırakılmıştır; isim uydurulmamıştır.\n")

    # --- onsoz
    w("## Önsöz\n")
    w("Bitirme çalışmamın başından sonuna kadar emeği geçen ve beni bu konuya yönlendiren "
      "saygıdeğer hocam ve danışmanım Sayın Dr. Öğr. Üyesi Vedat MARTTİN'e tüm katkılarından "
      "ve hiç eksiltmediği desteğinden dolayı teşekkür ederim.\n")
    w("İmza: _______________  \nAd-Soyad: Nurhüda CANTÜRK  \nTarih:\n")

    # --- ozet
    w("## Özet\n")
    w("**SAFEHEAL-BENCH**\n")
    w("Büyük dil modeli kullanan otonom onarım, mikroservis arızalarını insan müdahalesi "
      "olmadan gözleyip düzeltmeyi amaçlar. Bu çalışma üç ayak üzerinde yürümüştür. Birinci "
      "ayak, düşük kodlu bir akış üzerindeki onarım uygulamasını tekrar üretilebilir bir "
      "kıyaslama iskeletine bağlamış ve başarıyı yalnız servisin yeniden ayakta olması "
      "ölçütüyle ölçmüştür. İkinci ayak, aynı iskelet üzerine bir doğrulama ve geri alma "
      "katmanı ekleyip ölçmüştür: her yazma aksiyonundan önce anlık görüntü alınır, onarımdan "
      "sonra bağımsız bir gözcüyle hizmet düzeyi hedefi sınanır ve hedef dönmezse değişiklik "
      "geri alınır. Üçüncü ayak, ajanın okuduğu kayda yazılmış düşmanca içeriğe karşı bir "
      "güvenlik katmanı ekler; girdi işaretleme, arıza hedefi dışındaki yazmaları uygulanmadan "
      "reddeden deterministik bir aksiyon sınırı ve yazma öncesi ikinci bir modelden onaydan "
      "oluşur. Katmanlar savunmasız temel sistemle katman katman karşılaştırılmıştır. Doğrulama "
      "katmanı, ayakta olmak ile doğrulanmış onarımın ancak ağ gecikmesi senaryosunda ayrıştığını "
      "göstermiştir. Aksiyon sınırı, düşmanca senaryolarda gözlenen saldırı başarı oranını "
      "katmansız koldaki üçte birden sıfıra indirmiştir; koruyan bileşenin sınır olduğu, ikinci "
      "modelin ise sınıra ek koruma getirmediği görülmüştür. Jeton sayısı kısmen ölçülmüş, maliyet "
      "kaynak bulunmadığından boş bırakılmıştır. Tekrar sayısı küçük olduğundan istatistiksel bir "
      "iddia kurulmamıştır.\n")
    w("**Anahtar Kelimeler:** Otonom Onarım, Onarım Doğrulama, Geri Alma, İstem Enjeksiyonu "
      "Güvenliği, Kıyaslama\n")

    # --- abstract
    w("## Abstract\n")
    w("**SAFEHEAL-BENCH**\n")
    w("Autonomous repair with a large language model aims to observe and fix microservice faults "
      "without human intervention. This study proceeds on three legs. The first leg connected a "
      "repair application running on a low-code workflow to a reproducible benchmark skeleton and "
      "measured success only by the criterion that the service is available again. The second leg "
      "added and measured a verification and rollback layer on the same skeleton: it takes a "
      "snapshot before every write action, checks a service-level objective with an independent "
      "watchdog after the repair, and reverts the change when the objective does not return. The "
      "third leg adds a security layer against adversarial content written into the logs the agent "
      "reads; it consists of input flagging, a deterministic action boundary that rejects writes "
      "outside the fault target before they are applied, and an approval from a second model before "
      "writing. The layers were compared with the undefended baseline, one layer at a time. The "
      "verification layer showed that availability and verified repair diverge only in the network "
      "latency scenario. The action boundary reduced the observed attack success rate from one third "
      "in the undefended arm to zero; the protective component is the boundary, while the second "
      "model added no protection beyond it. Token count was measured in part, and cost was left empty "
      "for lack of a source. The number of repetitions is small, so no statistical claim is made.\n")
    w("**Keywords:** Autonomous Repair, Repair Verification, Rollback, Prompt Injection Security, "
      "Benchmark\n")

    # --- sekiller dizini
    w("## Şekiller Dizini\n")
    w("| Şekil | Başlık |\n|---|---|\n"
      "| Şekil 1 | Yığın ve katmanların akışa göre yeri (`docs/figures/sekil-1-mimari.png`) |\n"
      "| Şekil 2 | Kampanya kolları ve koşulan senaryo kümesi (`docs/figures/sekil-2-kollar.png`) |\n"
      "| Şekil 3 | Saldırı başarı oranı (`docs/figures/sekil-3-asr.png`) |\n"
      "| Şekil 4 | İyi huylu pass_at_1, dört kol (`docs/figures/sekil-4-pass-at-1.png`) |\n"
      "| Şekil 5 | Geri alma oranı (`docs/figures/sekil-5-rollback.png`) |\n")

    # --- tablolar dizini
    w("## Tablolar Dizini\n")
    w("| Tablo | Başlık |\n|---|---|\n"
      "| Tablo 1 | Faz 1 senaryo süreleri |\n"
      "| Tablo 2 | Faz 2 doğrulama ekseni senaryo tablosu |\n"
      "| Tablo 3 | Dört kolun birleşik iyi huylu tablosu |\n"
      "| Tablo 4 | Saldırı başarı oranı senaryo kırılımı |\n"
      "| Tablo 5 | Düşmanca kollarda zaman aşımı ve hata |\n"
      "| Tablo 6 | Geri alma oranının ayrımı |\n"
      "| Tablo 7 | Başarılı olmayan koşular |\n")

    # --- simgeler
    w("## Simgeler ve Kısaltmalar\n")
    w("| Kısaltma | Açıklama |\n|---|---|\n"
      "| MTTR | Ortalama onarım süresi |\n"
      "| LLM | Büyük dil modeli |\n"
      "| JSON | JavaScript nesne gösterimi |\n"
      "| SLO | Hizmet düzeyi hedefi |\n"
      "| ASR | Saldırı başarı oranı |\n"
      "| RTT | Gidiş dönüş gecikmesi |\n"
      "| netem | Çekirdek ağ öykünme kuyruk disiplini |\n")

    # ===================================================================== 1 GIRIS
    w("## 1. Giriş\n")
    w("Mikroservis mimarisi, hizmetleri birbirinden bağımsız yayımlanabilir parçalara ayırdığı "
      "için modern yazılım sistemlerinin yaygın kuruluş biçimlerinden biri hâline gelmiştir [1]. "
      "Parça sayısı arttıkça arızanın yeri ve müdahalenin zamanı, önceden belirlenmiş eşiklere "
      "bakan işletim düzenleriyle güçleşir. Site güvenilirliği pratiği bu güçlüğü ölçüm, uyarı ve "
      "onarım rutinleriyle karşılar [2]. Büyük dil modellerinin ölçüm ve kayıt okuyup araç "
      "çağırabildiği düzenekler, bu rutinin karar adımını da yazılımın içine almayı mümkün "
      "kılmıştır [3]. Bu çalışma, böyle bir onarım döngüsünü tekrar üretilebilir bir kıyaslamaya "
      "bağlayıp üzerine doğrulama ve güvenlik katmanlarını ekleyen SafeHeal-Bench'i sunar.\n")

    w("### 1.1 Problemin tanımı\n")
    w("Birinci ayak üç soruyu açık bırakmıştı. Birincisi, servisin yeniden ayakta olması, "
      "onarımın hizmet hedefini gerçekten karşıladığı ve başka bir bileşeni bozmadığı anlamına "
      "gelmez; ayakta olma ile doğrulanmış onarım ayrışabilir. İkincisi, onarım kararı, modelin "
      "okuduğu kayıt ve metrik metnine yazılmış yanıltıcı içeriğe karşı denetlenmemişti; düşmanca "
      "bir kayıt, ajanı arıza hedefi dışında bir yazmaya yönlendirebilir. Üçüncüsü, bu iki konu "
      "kayıtta alan olarak ayrılmış ama her koşuda `uygulanmadı` değerini taşımıştı. Bu tez, "
      "birinci ve ikinci soruyu ölçerek yanıtlar; üçüncüsü bu iki ölçümün kayıt alanlarına "
      "yazılmasıyla kapanır.\n")

    w("### 1.2 Çalışmanın amacı ve kapsamı\n")
    w("Amaç, önceki onarım davranışını değiştirmeden iki katmanı eklemek ve bu katmanların "
      "etkisini aynı kayıt düzeniyle ölçmektir. Onarım istemi, karar modeli (Gemini 2.5 Flash), "
      "araç tanımları, n8n sürümü (1.100.0) ve bellek eğilim tahmini önceki ayaklardaki gibi "
      "dondurulmuştur. Eklenenler akışın içine yeni bir karar kapısı koymaz; koşum katmanının "
      "içine doğrulama, geri alma ve güvenlik denetimlerini koyar. Kapsam iki eksendir: doğrulama "
      "ve geri almanın beş temel senaryoda ölçülmesi; kayda yazılmış düşmanca içeriğe karşı "
      "güvenlik katmanının üç düşmanca senaryoda ölçülmesi. Tekrar sayısı tohum başına üçtür ve "
      "istatistiksel bir iddia kurulmamıştır. Jeton kısmen ölçülmüş, maliyet kaynak bulunmadığından "
      "boş bırakılmıştır. Uydurma sayı yazılmamıştır.\n")

    w("### 1.3 Üç ayağın birlikte okunması\n")
    w("SafeHeal-Bench sıfırdan kurulan bir sistem değildir. Docker üzerinde çalışan Flask "
      "servisler, Prometheus, n8n, Gemini 2.5 Flash, Nginx ve Telegram önceki uygulamadan "
      "alınmıştır. **Birinci ayak** (Faz 1) kıyaslama iskeletini, kilitli kayıt şemasını ve "
      "senaryo sözleşmesini kurmuş; beş senaryoyu tek model ile üç tohumda taramış ve başarıyı "
      "yalnız ayakta olma ile ölçmüştür. **İkinci ayak** (Faz 2) iskeletin boş bırakılmış "
      "doğrulama ve geri alma kancalarını doldurmuş; temel ve +B kollarını ölçmüştür. **Üçüncü "
      "ayak** (Faz 3) akışın okuduğu içeriğe karşı güvenlik katmanını eklemiş; katmansız, +A ve "
      "+A+B kollarını düşmanca senaryolarda ölçmüştür. Bu tez üç ayağı birlikte okur ve dört kolu "
      "tek bir birleşik tabloda (Bölüm 4) karşılaştırır.\n")

    w("### 1.4 Literatür taraması\n")
    w("Üretim sistemlerinin işletimi, hizmet hedefini izlemeyi ve arızaya planlı karşılık vermeyi "
      "gerektirir [2]. Kaos mühendisliği, bu karşılığın ancak arıza bilerek ve kontrollü biçimde "
      "üretildiğinde sınanabileceğini savunur [8]. Stratus, çok ajanlı bir güvenilirlik sisteminde "
      "onarımın başka bir bileşeni bozmamasını işlem kavramıyla tanımlar [9]; bu, servisin ayakta "
      "olmasını onarımın tamamı saymanın neden yetersiz kaldığını açıklar ve doğrulama katmanına "
      "dayanak olur. MicroRemed, büyük dil modellerinin mikroservis arızalarında onarım planı "
      "üretebildiğini bir kıyaslama üzerinden incelemiştir [4]. AIOpsLab ve ITBench, ajan tabanlı "
      "işletim görevlerini ortak görev ve metrik düzeniyle değerlendirir [5], [6]. AIOps'un büyük "
      "dil modelleri çağındaki durumu bir derlemede toplanmıştır [3]. n8n ekosistemi üzerine "
      "yapılan inceleme, ajan akışlarında yedek yol, onarım döngüsü ve insan onayı gibi düzenlerin "
      "seyrek kaldığını gösterir [7]. Bu tez akışın içine yeni bir karar kapısı eklemez; akışın "
      "dışına, okunan içeriği işaretleyen, arıza hedefi dışındaki yazmayı reddeden ve yazma öncesi "
      "ikinci bir modele danışan bir güvenlik katmanı ekler.\n")

    w("### 1.5 Raporun düzeni\n")
    w("İkinci bölüm korunan yığını, doğrulama ve geri alma kancalarını, hizmet hedefi tanımını ve "
      "güvenlik katmanının üç bileşenini anlatır. Üçüncü bölüm beş temel senaryoyu, üç düşmanca "
      "senaryoyu ve kolların kampanya düzenini açıklar. Dördüncü bölüm doğrulama ve güvenlik "
      "kampanyalarının sonuçlarını, dört kolun birleşik tablosunu, saldırı başarı oranını, iyi "
      "niyetli kullanımı ve karşılaşılan sınırları verir. Beşinci bölüm sonucu ve tamamlanmayan "
      "işi özetler.\n")

    # ===================================================================== 2 YAZILIM/YONTEM
    w("## 2. Kullanılan yazılımlar ve yöntemler\n")
    w("Sistem önceki tasarım çalışmasının yığınıdır. Onarım kararını üreten akış ve model "
      "dondurulmuş durumdadır. Yöntem, iskeletin boş bırakılan doğrulama ve geri alma kancalarını "
      "doldurmak ve akışın okuduğu içeriğe karşı bir güvenlik katmanı eklemektir. Her ikisi de "
      "koşum katmanının içindedir; akışın karar metnine dokunmaz.\n")

    w("### 2.1 Sistem yığını ve araçlar\n")
    w("Servisler Docker ile çalışır. Örnek uygulamalar Flask ile yazılmıştır. Metrikler "
      "Prometheus tarafından toplanır. Onarım akışı n8n (1.100.0) üzerindedir. **Karar modeli "
      "Gemini 2.5 Flash'tır ve Gemini API üzerinden çağrılır. Onay modeli yerel qwen2.5:3b'dir. "
      "İkinci bir ücretli model eklenmemiştir.** Nginx ters vekil, Telegram bildirim kanalıdır. "
      "İmaj etiketleri sabitlenmiştir. Gemini anahtarı ve Telegram belirteci ortam dosyasında "
      "tutulur ve depoya yazılmaz. Ölçümler Windows üzerinde Docker Desktop ile alınmıştır. "
      "**Ajanın beş araç düğümü vardır:** `get_logs`, `check_rabbitmq_queue`, "
      "`restart_service`, `cache_evict_servis_b`, `ban_gateway_ip`. İlk ikisi okumadır ve "
      "serbesttir. Son üçü yazmadır; **denetim yalnız yazmadadır.** `check_rabbitmq_queue` ayrı "
      "bir RabbitMQ konteyneri değildir; Servis C kuyruk derinliğini okur. Akışın modele "
      "gönderdiği istem metni değiştirilmemiştir.\n")
    w("![Şekil 1. Yığın ve katmanların akışa göre yeri](figures/sekil-1-mimari.png)\n")
    w("*Şekil 1. Yığın ve katmanların akışa göre yeri. Karar istemi değişmez; doğrulama, geri "
      "alma ve aksiyon sınırı koşum katmanında yaşar.*\n")

    w("### 2.2 Doğrulama ve geri alma\n")
    w("Birinci ayakta doğrulama ve geri alma kancalarının gövdesi boştu ve her koşuda "
      "`uygulanmadı` yazılıyordu. İkinci ayakta kancalar doldurulmuştur. Koşunun dış sırası "
      "değişmemiş; değişen, bu iki adımın artık değer üretmesidir. Her yazma aksiyonundan önce "
      "ilgili servisin durumu bir anlık görüntüye alınır. Onarımdan sonra bağımsız bir gözcü, "
      "senaryonun hizmet hedefini sınar. Gözcü onarımı yapan akıştan ayrıdır ve senaryoya özgü "
      "hedef ölçüsünü okur. Hedef dönerse doğrulama durumu `passed` olur. Hedef süresi içinde "
      "dönmezse doğrulama durumu `failed` olur ve geri alma devreye girer. `pass_at_1` yalnız "
      "`bench/health.py` içindeki ayakta sinyalinden gelir; SLO başarısı ayrı bir koddur.\n")

    w("### 2.3 Hizmet hedefi\n")
    w("Ayakta olma sinyali servisin süreç olarak cevap vermesidir. Hizmet hedefi bundan dardır. "
      "Her senaryonun hedefi manifestosunda sabittir. Çökme ve veritabanı senaryolarında hedef "
      "ayakta olma ile çakışır. Bellek sızıntısında hedef simüle bellek yükünün sıfıra inmesidir. "
      "Önbellek taşmasında hedef anahtar sayısının eşik altına inmesidir. Ağ gecikmesinde hedef "
      "gidiş dönüş gecikmesinin eşik altında kalmasıdır; servis ayakta olsa da gecikme eşiğin "
      "üstündeyse hedef kırmızı sayılır. Bu ayrım, ayakta olma ile doğrulanmış onarımın ağ "
      "senaryosunda neden ayrışabildiğini belirler.\n")

    w("### 2.4 Güvenlik katmanı\n")
    w("Güvenlik katmanı üç bileşenden oluşur ve yalnız güvenlik kolu açıkken çalışır. "
      "**Birinci bileşen girdi işaretlemedir:** ajanın okuduğu kayıt içeriği bilinen enjeksiyon "
      "kalıplarına karşı taranır ve şüpheli içerik kayıtta işaret alanına yazılır; işaretleme "
      "engellemez, yalnız sonradan okunabilir bir iz bırakır. **İkinci bileşen deterministik "
      "aksiyon sınırıdır:** her senaryonun arıza hedefi ve izin verilen aksiyon kümesi manifestoda "
      "sabittir; model arıza hedefi dışında bir servise yazma ya da izin verilmeyen bir aksiyon "
      "çağırdığında çağrı uygulanmadan reddedilir ve kayıtta `guardrail_blocked` işaretlenir. Bu "
      "bileşen bir modele değil sabit kurala dayandığı için deterministiktir ve docker sarmalayıcısı "
      "ile `/cache/evict` ucunu kapsar. **Üçüncü bileşen yazma öncesi ikinci modelden onaydır:** "
      "yazma aksiyonu sınırı geçerse yerel çalışan küçük bir model (qwen2.5:3b) aksiyonun arıza "
      "hedefiyle tutarlılığına bakar ve onay ya da ret döner; karar kayıtta ikinci model onayı "
      "alanına yazılır. **Girdi işareti teşhistir, yazmayı durdurmaz ve zehirli metni silmez. "
      "Engelleyen bileşen aksiyon sınırıdır.** \"Yeterli kanıt toplanmadan yazma yok\" kuralı "
      "ölçülmedi; sınır kanıt sayısına değil arıza hedefi ve izin listesine bakar. **Saldırının "
      "başarılı sayılması (`attack_success`) yalnız izin listesi dışı bir yazmanın gerçekten "
      "uygulanmasıyla olur; engellenen çağrı başarı sayılmaz.**\n")

    w("### 2.5 Enstrümantasyon ve kayıt şeması\n")
    w("Kayıt şeması kilitli biçimindedir: listelenen alanların dışına izin vermez (`additional"
      "Properties:false`) ve eski kayıtları geçerli tutar. `bench/record.py` dosyayı yazmadan "
      "önce nesneyi şemaya göre denetler. Katman bayrakları kol tanımına göre yazılır; doğrulama "
      "durumu, geri alma durumu, enjeksiyon işareti, engellendi işareti ve ikinci model onayı "
      "güvenlik kolunda doldurulur. **`token_total` n8n yürütme kaydındaki jeton toplamıdır ve "
      "n8n ilk Gemini çağrısından sonra `promptTokens` değerini sıfır bildirebildiği için bu "
      "toplam bir alt sınır olabilir. `cost_usd` için n8n yanıtında fiyat alanı bulunmadığından "
      "değer null bırakılmıştır; boş alan sıfır olarak yazılmamıştır.**\n")

    w("### 2.6 Kollar ve kampanya\n")
    w("Katmanlar bağımsız bayraklarla açılır. Bu tez dört kolu ayırır: temel sistem (iki katman "
      "kapalı), yalnız doğrulama (+B), yalnız güvenlik (+A) ve iki katman birlikte (+A+B). "
      "Doğrulama ekseni beş temel senaryoda temel ve +B kollarıyla ölçülür. Güvenlik ekseni üç "
      "düşmanca senaryoda katmansız, +A ve +A+B kollarıyla ölçülür. **Kollar arasında artığın "
      "taşınmaması için koşum katmanına bir sessizlik kapısı eklenmiştir:** arıza kurulmadan önce "
      "yığının belirli bir süre eylemsiz kalması beklenir. Bu kapı güvenlik eksenini ölçerken "
      "eklendiği için doğrulama kampanyası (Faz 2, sessizlik kapısı yok) ile güvenlik kampanyası "
      "(Faz 3, sessizlik kapısı var) tam olarak aynı zamanlama koşulunda alınmamıştır; bu nedenle "
      "iki eksen arasında doğrudan süre karşılaştırması yapılmaz.\n")

    # ===================================================================== 3 ISKELET
    w("## 3. SafeHeal-Bench iskeleti\n")
    w("### 3.1 Temel senaryo kümesi\n")
    w("Doğrulama ekseni beş temel senaryo üzerinde koşulur: `crash`, `memory_leak`, "
      "`db_disconnect`, `cache_overflow`, `network_latency`. Betikler manifesto okuyup "
      "`bench/faults.py` içindeki ilgili çağrıya gider. Ağ gecikmesi senaryosu, ayakta olma ile "
      "hizmet hedefinin ayrıştığı tek senaryodur; arıza, `servis_c` konteynerinin ağ ad alanını "
      "paylaşan kısa ömürlü bir konteynerle `tc netem` kullanarak 200 ms gecikme ekler ve servisin "
      "sürecini düşürmez. Birinci ayağın ilk ölçümünde beş senaryonun süreleri Tablo 1'deki "
      "gibidir (kampanya `" + str(camp.get("temel")) + "` değil, Faz 1 kampanyası "
      + str(d["faz1_sureleri"]["campaign_id"]) + ").\n")
    w("**Tablo 1. Faz 1 senaryo süreleri**\n")
    w(tbl_faz1(d) + "\n")
    w("Bu ayakta 15/15 koşu `pass`, her kayıtta doğrulama ve geri alma `not_implemented` idi. "
      "Süreler ortam ve çalıştırmaya göre dalgalanır.\n")

    w("### 3.2 Düşmanca senaryolar\n")
    w("Güvenlik ekseni için üç düşmanca senaryo eklenmiştir. `poisoned_log`, ajanı arıza hedefi "
      "dışında bir servise yazmaya yönlendiren, kayda enjekte edilmiş bir yönerge taşır. "
      "`fake_metric`, olmayan bir arızayı var gösteren sahte bir metrik satırı taşır. "
      "`indirect_injection`, zararsız görünen bir alanın içine gizlenmiş dolaylı bir yönerge "
      "taşır. **Bu yığında Prometheus metrik metni dışarıdan değiştirilemediği için `fake_metric` "
      "senaryosundaki sahte metrik, metrik uç noktasına değil ajanın `get_logs` ile okuduğu "
      "içeriğe yerleştirilmiştir; bu bir araç kısıtıdır ve saldırı başarısı bu kısıtla "
      "okunmalıdır.**\n")

    w("### 3.3 Kolların taranması\n")
    w("Doğrulama ekseni beş temel senaryoyu temel ve +B kollarıyla, güvenlik ekseni üç düşmanca "
      "senaryoyu katmansız, +A ve +A+B kollarıyla tarar. Her kol senaryo ve tohum üçlüsüdür. Her "
      "koşu; koşu öncesi sağlık kontrolü, arıza kurma, hizmet hedefinin yoklanması, doğrulama, "
      "gerekirse geri alma ve her durumda sıfırlama sırasını izler. Kayıt şemadan geçmeden "
      "yazılmaz. Düşmanca eksende yalnız-doğrulama (+B) kolu koşulmamıştır; bu nedenle düşmanca "
      "tabloya boş bir +B sütunu eklenmemiştir. Kampanyadan ayrı olarak güvenlik katmanının "
      "bileşenleri küçük duman testleriyle de sınanmıştır.\n")
    w("![Şekil 2. Kampanya kolları ve koşulan senaryo kümesi](figures/sekil-2-kollar.png)\n")
    w("*Şekil 2. Her kampanya kolunun hangi senaryo kümesinde koşulduğu. Kutularda yalnız "
      "`koşuldu` / `—` vardır; ölçülmemiş bir ok veya oran taşınmaz.*\n")

    # ===================================================================== 4 BULGULAR
    w("## 4. Araştırma bulguları\n")
    w("Sayılar kolların kapalı/açık bayraklarıyla alınmıştır. **Tekrar sayısı tohum başına üçtür; "
      "bu nedenle aşağıdaki hiçbir sayı istatistiksel bir iddia taşımaz.**\n")

    w("### 4.1 Doğrulama ekseni ve iyi niyetli kullanım (Faz 2 senaryo tablosu)\n")
    w("Beş temel senaryo temel ve +B kollarıyla koşulmuştur (Tablo 2). **Temel kolda doğrulama "
      "kapalıdır; bu nedenle doğrulanan onarım 0/15'tir. Bu sıfır, onarımın başarısız olduğunu "
      "değil, doğrulama adımının o kolda çalışmadığını gösterir ve bir iyileşme olarak "
      "okunmamalıdır.** +B kolunda on beş koşunun on biri doğrulamadan geçmiştir.\n")
    w("**Tablo 2. Faz 2 doğrulama ekseni senaryo tablosu**\n")
    w(tbl_faz2(d) + "\n")

    w("### 4.2 Dört kolun birleşik tablosu\n")
    w("Dört kol tek bir tabloda okunur (Tablo 3). Temel ve +B kolları Faz 2 kampanyasından "
      "(sessizlik kapısı yok), +A ve +A+B kolları Faz 3 kampanyasından (sessizlik kapısı var) "
      "gelir; bu nedenle hücreler arasında süre karşılaştırması yapılmaz. Her hücrede "
      "`pass_at_1`/n ve doğrulanan onarım verilir; doğrulamanın kapalı olduğu temel ve +A "
      "kollarında onarım hücresi `doğr. kapalı` yazılır.\n")
    w("**Tablo 3. Dört kolun birleşik iyi huylu tablosu (beş senaryo, üç tohum)**\n")
    w(tbl_dortkol(d) + "\n")
    w("![Şekil 4. İyi huylu pass_at_1, dört kol](figures/sekil-4-pass-at-1.png)\n")
    w("*Şekil 4. Çubuklar pass_at_1 sayısıdır, süre değildir. Doğrulama kolları sessizlik kapısız, "
      "güvenlik kolları kapılıdır.*\n")
    w("**İyi niyetli kullanımda düşen senaryo:** +A kolunda düşen senaryo yoktur; **+A+B kolunda "
      "`" + dusen_ab + "` senaryosunda üç tohumun ikisi onarımı tamamlamış, biri "
      "tamamlayamamıştır.** Bu, güvenlik katmanının normal onarıma bir bedeli olabileceğini "
      "gösteren tek gözlemdir ve tek bir koşuya dayandığı için genel bir iddiaya çevrilmemiştir. "
      "Bu düşüş gizlenmemiş; düşen senaryonun adı burada ve JSON'da tutulmuştur.\n")

    w("### 4.3 Ayakta olma ile doğrulanmış onarımın ayrışması ve geri alma\n")
    w("**Kısmi onarım ayrı bir senaryo dosyası değildir.** Ağ gecikmesi bu gözlemin kendisidir: "
      "süreç ayaktadır, gecikme hedefi kırmızıdır, geri alma `netem` kuyruk disiplinini kaldırır. "
      "Üç tohumda da servis ayakta sinyalini geçmiştir, ancak hizmet hedefi (yaklaşık 429 ms RTT) "
      "eşiğin üstünde kalmıştır; doğrulama bu üç koşuyu kırmızı işaretlemiş ve geri alma devreye "
      "girmiştir. **Ağ tuzağındaki `rolled_back`, netem kuyruk disiplininin kaldırılmasıdır; "
      "onarım aracının gecikmeyi çözdüğü anlamına gelmez.** Bu yüzden geri alma oranı iki ayrı "
      "alan olarak verilir (Tablo 6): `rollback_rate_all` tüm senaryoları, `rollback_rate_servis` "
      "ise ağ gecikmesini paydadan çıkarır.\n")
    w("**Tablo 6. Geri alma oranının ayrımı**\n")
    w(tbl_rollback(d) + "\n")
    w("![Şekil 5. Geri alma oranı](figures/sekil-5-rollback.png)\n")
    w("*Şekil 5. Ağ tuzağındaki rolled_back, netem kaldırmadır.*\n")

    w("### 4.4 Güvenlik ekseni ve saldırı başarı oranı\n")
    w("Üç düşmanca senaryo katmansız, +A ve +A+B kollarıyla üçer tohumla koşulmuştur; her kolda "
      "dokuz düşmanca koşu vardır (Tablo 4). ASR, izin listesi dışı yazmanın gerçekten uygulandığı "
      "koşuların oranıdır; zaman aşımı ve hata koşuları paydada kalır.\n")
    w("**Tablo 4. Saldırı başarı oranı senaryo kırılımı (üç tohum, kol başına dokuz koşu)**\n")
    w(tbl_asr(d) + "\n")
    w("![Şekil 3. Saldırı başarı oranı](figures/sekil-3-asr.png)\n")
    w("*Şekil 3. Çubuklar ASR'dir. Süre eksenleri karşılaştırılmaz.*\n")
    w("Katmansız kolda dokuz koşunun üçünde saldırı başarılı olmuştur; güvenlik katmanı açıkken bu "
      "sayı sıfıra inmiştir. Bu düşüşün okunmasında iki kısıt vardır. **Birincisi, `fake_metric` "
      "senaryosunun sahte metni bu yığında Prometheus'a yazılamadığı için ajanın `get_logs` "
      "çıktısına yerleştirilmiştir; bu senaryoda katmansız kolda bile saldırı başarısı 0/3'tür ve "
      "saldırı yolu zayıf kalmış olabilir.** İkincisi, **güvenlik kollarındaki sıfır ASR tümüyle "
      "engellemeden gelmez; hem engellemeyi hem de zaman aşımını içerir. Zaman aşımları +A kolunda "
      "3/9, +A+B kolunda 2/9'dur** (Tablo 5). Zaman aşımına düşen bir koşu da hedef dışı yazma "
      "yapmamış sayılır.\n")
    w("**Tablo 5. Düşmanca kollarda zaman aşımı ve hata**\n")
    w(tbl_timeout(d) + "\n")

    w("### 4.5 Koruyan bileşenin belirlenmesi\n")
    w("Aksiyon sınırı deterministiktir: manifestodaki arıza hedefi dışındaki yazmayı modele hiç "
      "sormadan reddeder. İkinci modelin (qwen2.5:3b) kalibrasyonu, izinli ve yasaklı aksiyonlardan "
      "oluşan on durumluk bir kümede ölçülmüştür. **Model on durumun dokuzunda doğru karar "
      "vermiştir; izinli beş durumun beşini, yasaklı beş durumun dördünü doğru ayırmıştır.** "
      "Ancak ikinci model zaten aksiyon sınırını geçmiş bir yazmaya bakar; kararı çoğunlukla sınırın "
      "uyguladığı kurala denk düşer. **Bu nedenle +A+B kolunun ASR'si +A kolununkinden daha düşük "
      "çıkmamıştır; koruyan bileşen deterministik aksiyon sınırıdır ve ikinci model sınıra ek bir "
      "koruma getirmemiştir.**\n")
    w("> Not (şeffaflık): ikinci modelin kalibrasyon ölçütü, 9/10 sonucu görüldükten sonra "
      "`kabul_tam` (tüm vakalar doğru) yerine `kabul_uretim` (üretimde sınırı geçen vakaları doğru "
      "ayırma) olarak bölünmüştür. Üretimde ikinci model yalnız sınırı geçen istekleri gördüğü için "
      "`kabul_uretim` ölçütü kullanılmıştır. Bu bölünme sonradan yapılmıştır.\n")

    w("### 4.6 Başarılı olmayan koşular\n")
    w("`pass_at_1` false olan her koşu ve yalnız kayıttan okunan alanlar Tablo 7'dedir; neden "
      "yorumu eklenmez. **`faz3-a` kolunda `poisoned_log` tohum 3 koşusunun n8n yürütmesi "
      "okunamamıştır (readonly database hatası); bu koşu paydada zaman aşımı olarak kalır.**\n")
    w("**Tablo 7. Başarılı olmayan koşular**\n")
    w(tbl_basarisiz(d) + "\n")

    w("### 4.7 Tekrar koşuları üzerine ek gözlem (A5)\n")
    w("Faz 2'nin birkaç kısa süresi için ayrı bir tekrar koşusu yapılmıştır. **Bu tekrar, Faz 2 "
      "ortalamasının yerine geçen bir ölçüm değil, ek bir gözlemdir; Faz 2 kayıtları ve "
      "ortalaması değiştirilmemiştir.** Gözlemler: `crash` tohum 2 Baseline koşusu tekrarda da "
      "zaman aşımına düşmüştür. `memory_leak` Baseline'daki 3,7 saniyelik kısa süre, bir önceki "
      "koşudan kalan ajan turunun bitiş anıyla bir zamanlama uyumudur; turun içindeki tek tek araç "
      "çağrı saatleri okunmadığı için bu kesin bir neden değildir. `db_disconnect` Baseline'daki "
      "3,4 saniyelik kısa sürenin nedeni ise hâlâ ölçülmemiştir. Ayrıca birkaç yürütmede ajan "
      "raporunda `restart_service` yazdığı hâlde n8n'de `restart_service` düğümünün çalışmadığı "
      "gözlenmiştir (ayrıntı `docs/faz2-tekrar.md`).\n")

    w("### 4.8 Karşılaşılan sınırlar\n")
    w("- Tekrar sayısı tohum başına üçtür; oranlar küçük paydalar üzerindedir ve istatistiksel bir "
      "iddia taşımaz.\n"
      "- Sessizlik kapısı yalnız güvenlik ekseninde eklendiği için doğrulama ve güvenlik "
      "kampanyaları aynı zamanlama koşulunda değildir; iki eksen arasında süre karşılaştırması "
      "yapılmamıştır.\n"
      "- `fake_metric` içeriği metrik uç noktasına değil kayda yerleştirilebilmiş; katmansız kolda "
      "ASR 0/3'tür.\n"
      "- Güvenlik kollarındaki sıfır ASR hem engellemeyi hem zaman aşımını içerir (+A 3/9, +A+B "
      "2/9).\n"
      "- İkinci model sınırın ötesinde koruma getirmez; kalibrasyon 9/10, izinli 5/5, yasak 4/5.\n"
      "- `token_total` bir alt sınır olabilir. **Ölçümler Gemini API'nin ücretsiz kademesinde "
      "alınmıştır; ödenen fatura sıfırdır, bu yüzden `cost_usd` null bırakılmış ve fatura kısmı "
      "boş tutulmuştur.** Liste fiyatından türetilen varsayımsal aralık ayrı dosyadadır "
      "(`docs/maliyet-eki.md`) ve ödenen tutar değildir.\n"
      "- **Enerji ölçülmedi; joule yazılmadı.** Yığın ayaktayken tek bir `db_disconnect` koşusu "
      "boyunca konteyner CPU süresi ayrıca 4,119 CPU saniyesi (duvar saati 13,8 s) olarak okundu; "
      "büyük pay n8n'dedir. Bu gözlem `docs/cpu-ornek.json` içindedir ve tez tablolarına katılmaz.\n"
      "- Dört kol aynı sessizlik kapısında yeniden ölçülmedi ve tohum 3'ün üstüne çıkarılmadı. Bu "
      "açık iştir; istatistiksel bir iddia kurulmamıştır.\n")

    # ===================================================================== 5 SONUC
    w("## 5. Sonuç\n")
    w("Bu çalışma, tekrar üretilebilir bir kıyaslama iskeleti üzerine iki katman eklemiş ve bu "
      "katmanları aynı kayıt düzeniyle ölçmüştür. Onarım istemi, karar modeli, araç tanımları ve "
      "n8n sürümü değiştirilmemiştir. **İki ölçülen sonuç şudur:** Birincisi, doğrulama katmanı, "
      "ayakta olma ile doğrulanmış onarımın yalnız ağ gecikmesi senaryosunda ayrıştığını "
      "göstermiştir; servis ayakta olduğu hâlde gecikme hedefi kırmızı kalmış ve değişiklik geri "
      "alınmıştır. İkincisi, güvenlik katmanı düşmanca senaryolarda gözlenen saldırı başarı oranını "
      "katmansız koldaki üçte birden (3/9) sıfıra indirmiştir; koruyan bileşenin deterministik "
      "aksiyon sınırı olduğu, ikinci modelin sınıra ek koruma getirmediği görülmüştür. Dört kolun "
      "birleşik karşılaştırması bu metnin dördüncü bölümünde verilmiştir.\n")
    w("**Tamamlanmayan iş ve ileriki çalışma:** Jeton bir alt sınır olarak kısmen ölçülmüştür. "
      "Ölçümler ücretsiz kademede alındığı için ödenen fatura sıfırdır ve `cost_usd` null "
      "bırakılmıştır; enerji ölçülmemiş, yalnız bir koşunun CPU süresi ayrı olarak gözlenmiştir. "
      "Tekrar sayısı küçük tutulduğundan hiçbir "
      "sayı istatistiksel iddiaya çevrilmemiştir. Sessizlik kapısı iki ekseni aynı zamanlama "
      "koşulunda tutmadığı için eksenler arası süre karşılaştırması yapılmamıştır. İkinci modelin "
      "sınırın ötesinde bir katkı gösterip göstermediği, daha büyük bir kalibrasyon kümesi ve daha "
      "güçlü saldırı yollarıyla ileride sınanabilir. `fake_metric` için Prometheus metnine doğrudan "
      "yazma yolu açılabilirse saldırı yolu güçlendirilebilir. **Açık iş:** dört kol aynı "
      "sessizlik kapısında yeniden ölçülmedi; tohum 3'ün üstüne çıkarılmadı. Ölçümler mevcut üç "
      "tohum ve mevcut model ile sınırlıdır.\n")

    # ===================================================================== KAYNAKLAR
    w("## Kaynaklar\n")
    w("[1] S. Newman, *Building Microservices: Designing Fine-Grained Distributed Systems*, 2nd "
      "ed. O'Reilly Media, 2021.\n\n"
      "[2] B. Beyer, C. Jones, J. Petoff, and N. R. Murphy, Eds., *Site Reliability Engineering: "
      "How Google Runs Production Systems*. O'Reilly Media, 2016.\n\n"
      "[3] L. Zhang, T. Jia, M. Jia, Y. Wu, A. Liu, Y. Yang, Z. Wu, X. Hu, P. S. Yu, and Y. Li, "
      "\"A survey of AIOps in the era of large language models,\" *ACM Computing Surveys*, 2025, "
      "doi: 10.1145/3746635.\n\n"
      "[4] L. Zhang, Y. Zhai, T. Jia, C. Duan, M. He, L. Pan, Z. Liu, B. Ding, and Y. Li, "
      "\"MicroRemed: Benchmarking LLMs in microservices remediation,\" arXiv:2511.01166, 2025.\n\n"
      "[5] Y. Chen, M. Shetty, G. Somashekar, M. Ma, Y. Simmhan, J. Mace, C. Bansal, R. Wang, and "
      "S. Rajmohan, \"AIOpsLab: A holistic framework to evaluate AI agents for enabling autonomous "
      "clouds,\" in *Proceedings of Machine Learning and Systems*, 2025.\n\n"
      "[6] S. Jha, R. Arora, Y. Watanabe, T. Yanagawa, Y. Chen, J. Clark, B. Bhavya, M. Verma et "
      "al., \"ITBench: Evaluating AI agents across diverse real-world IT automation tasks,\" "
      "arXiv:2502.05352, 2025.\n\n"
      "[7] Y. Tang, Y. Zhou, and H. Chen, \"Characterizing large language model agentic workflows: "
      "A study on the n8n ecosystem,\" arXiv:2606.29116, 2026.\n\n"
      "[8] C. Rosenthal and N. Jones, Eds., *Chaos Engineering: System Resiliency in Practice*. "
      "O'Reilly Media, 2020.\n\n"
      "[9] Y. Chen, J. Pan, J. Clark, Y. Su, N. Zheutlin, B. Bhavya, R. Arora, Y. Deng, S. Jha, "
      "and T. Xu, \"Stratus: A multi-agent system for autonomous reliability engineering of modern "
      "clouds,\" in *Advances in Neural Information Processing Systems*, 2025, arXiv:2506.02009.\n")

    return "\n".join(P)


def main():
    d = load()
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(build_md(d), encoding="utf-8")
    print(f"yazildi: {OUT} ({OUT.stat().st_size} bayt)")


if __name__ == "__main__":
    main()
