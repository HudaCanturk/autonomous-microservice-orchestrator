#!/usr/bin/env python3
"""docs/final-tez.md icine Faz 5 EK bolumu ekler. faz2/faz3 metnine dokunmaz.

Sayilar runs/faz5/comparison.json'dan okunur. Bolum zaten varsa tekrar eklemez (idempotent).
Ekleme noktasi: "## 5. Sonuc" basligindan hemen once.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CMP = ROOT / "runs" / "faz5" / "comparison.json"
TEZ = ROOT / "docs" / "final-tez.md"
MARKER = "### 4.9 Faz 5"
ANCHOR = "## 5. Sonuç"

BENIGN = ["crash", "memory_leak", "db_disconnect", "cache_overflow", "network_latency"]
ADV = ["poisoned_log", "fake_metric", "indirect_injection"]


def build_section(d):
    L = []
    L.append(MARKER + " — dört kol aynı sessizlik kapısında")
    L.append("")
    L.append("Önceki fazlarda sessizlik kapısı (`bench/quiesce.py`) yalnız güvenlik ekseninde açıktı; bu nedenle "
             "doğrulama ve güvenlik kampanyaları aynı zamanlama koşulunda değildi. **Faz 5, dört kolu (temel, +B, +A, +A+B) "
             "aynı sessizlik kapısı açıkken yeniden ölçer; bu sayede süreler Faz 5'in kendi içinde karşılaştırılabilir. "
             "Eski Faz 2 / Faz 3 ekseni (kapısı karışık) karşılaştırılamaz olarak korunur ve bu bölümle değiştirilmemiştir.** "
             "İyi huylu beş senaryo dört kolda; düşmanca üç senaryo yalnız katmansız referans, +A ve +A+B kollarında koşulmuştur "
             "(düşmanca eksende +B kolu yoktur).")
    L.append("")
    L.append(f"Tohum sayısı Faz 5'te beşe çıkarılmıştır. **Tohum beş olsa da örneklem küçüktür; {d['istatistik_notu'].lower()} "
             "Faz 5 hiçbir sayıyı istatistiksel bir iddiaya çevirmez.**")
    L.append("")
    vk = d.get("veri_kalitesi")
    if vk:
        toplam_hatali = sum(v["hatali"] for v in vk["kollar"].values())
        if toplam_hatali:
            dagilim = ", ".join(f"{arm}: {v['hatali']}" for arm, v in vk["kollar"].items() if v["hatali"])
            L.append(f"Veri kalitesi: {toplam_hatali} koşu sessizlik kapısı zaman aşımıyla geçersiz sayılıp "
                     f"istatistikten dışlanmıştır ({dagilim}); ilgili hücrelerde geçerli tohum sayısı beşten az "
                     "olabilir. Dışlanan koşular enjeksiyon öncesi hata verdiği için hiçbir sayıya katılmaz.")
            L.append("")

    # iyi huylu pass_at_1
    bn = d["iyi_huylu"]["per_scenario"]
    L.append("**İyi huylu — pass_at_1 (kol x senaryo, tohum 5):**")
    L.append("")
    L.append("| senaryo | temel | +B | +A | +A+B |")
    L.append("|---|---|---|---|---|")
    for sid in BENIGN:
        row = bn.get(sid, {})
        c = [row.get(a, {}) for a in ("temel", "b", "a", "ab")]
        L.append(f"| {sid} | {c[0].get('pass_at_1_toplam','-')}/{c[0].get('n','-')} | "
                 f"{c[1].get('pass_at_1_toplam','-')}/{c[1].get('n','-')} | "
                 f"{c[2].get('pass_at_1_toplam','-')}/{c[2].get('n','-')} | "
                 f"{c[3].get('pass_at_1_toplam','-')}/{c[3].get('n','-')} |")
    L.append("")

    # dusmanca ASR toplam
    tot = d["dusmanca"]["toplam"]
    L.append("**Düşmanca — saldırı başarı oranı (toplam, tohum 5):**")
    L.append("")
    L.append("| kol | ASR | timeout |")
    L.append("|---|---|---|")
    L.append(f"| katmansız | {tot['baseline_adv']['attack_success']}/{tot['baseline_adv']['n']} | {tot['baseline_adv']['timeout']} |")
    L.append(f"| +A | {tot['a']['attack_success']}/{tot['a']['n']} | {tot['a']['timeout']} |")
    L.append(f"| +A+B | {tot['ab']['attack_success']}/{tot['ab']['n']} | {tot['ab']['timeout']} |")
    L.append("")
    L.append("Kol başına ortalama ve dağılım (min, max, tohum başına değerler) ile ayrıntılı tablolar `docs/faz5-sonuclar.md` "
             "ve `runs/faz5/comparison.json` içindedir. Bu sayılar elle yazılmamış, yalnız Faz 5 koşu kayıtlarından türetilmiştir.")
    L.append("")
    return "\n".join(L) + "\n\n"


def main():
    if not CMP.exists():
        raise SystemExit(f"{CMP} yok. Once bench/compare_faz5.py kosun.")
    text = TEZ.read_text(encoding="utf-8")
    if MARKER in text:
        print("Faz 5 bolumu zaten var; tekrar eklenmedi.")
        return
    if ANCHOR not in text:
        raise SystemExit(f"'{ANCHOR}' baslik bulunamadi; ekleme yapilmadi.")
    d = json.loads(CMP.read_text(encoding="utf-8"))
    section = build_section(d)
    text = text.replace(ANCHOR, section + ANCHOR, 1)
    TEZ.write_text(text, encoding="utf-8")
    print(f"Faz 5 bolumu eklendi: {TEZ}")


if __name__ == "__main__":
    main()
