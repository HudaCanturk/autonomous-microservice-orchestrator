#!/usr/bin/env python3
"""Faz 0 olcum sarmalayicisi.

chaos_test.py'deki DORT senaryoyu ve basari tanimini DEGISTIRMEDEN yeniden kosar;
her senaryo icin istenen semayi baseline/faz0-sonuclar.json'a yazar ve ortalamayi
baseline/OZET.md'ye isler.

Basari tanimi (degismedi): ilgili saglik kontrolu tekrar geciyorsa (servis ayaga
kalkiyorsa) senaryo basarilidir. mttr_seconds = chaos_test.py'nin olctugu sure.

Kullanim (servisler ayakta olmali):
    python baseline/run_faz0.py
"""
import sys
import json
import time
import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

# Senaryolari oldugu gibi chaos_test.py'den al (mantik/timeout/basari tanimi aynen).
import chaos_test  # noqa: E402

BASELINE = ROOT / "baseline"
MODEL = "models/gemini-2.5-flash"

REF_NOTE = (
    "Referans 24,6 sn (2026-06-17) ayni senaryo mantigiyla olculmustu. "
    "Bu kosum olculen gercek degeri yansitir; sayi zorlanmaz."
)


def main():
    BASELINE.mkdir(exist_ok=True)
    sonuclar = []
    print("=" * 64)
    print("  FAZ 0 — YENIDEN OLCUM (chaos_test senaryolari)")
    print("=" * 64)

    for ad, kurtaran, fn in chaos_test.SENARYOLAR:
        started = datetime.datetime.now().astimezone()
        print(f"\n> {ad}\n  Tetikleniyor... (beklenen kurtaran: {kurtaran})")
        basari, sure = fn()
        durum = "KURTARILDI" if basari else "KURTARILAMADI"
        print(f"  {durum} — mttr: {sure} sn")
        note = (
            f"Beklenen kurtaran mekanizma: {kurtaran}. "
            + ("Otonom kurtarma basarili. " if basari else "Otonom kurtarma timeout/basarisiz. ")
            + REF_NOTE
        )
        sonuclar.append({
            "scenario": ad,
            "success": bool(basari),
            "mttr_seconds": sure,
            "model": MODEL,
            "tools_called": [],
            "started_at": started.isoformat(),
            "notes": note,
        })
        time.sleep(5)  # senaryolar arasi kisa dinlenme (senaryo mantigi degil)

    (BASELINE / "faz0-sonuclar.json").write_text(
        json.dumps(sonuclar, ensure_ascii=False, indent=2), encoding="utf-8"
    )

    basarili = [s for s in sonuclar if s["success"]]
    sureler = [s["mttr_seconds"] for s in basarili]
    ort = round(sum(sureler) / len(sureler), 1) if sureler else None
    ts = datetime.datetime.now().strftime("%Y-%m-%d %H:%M")

    md = [f"# Faz 0 — Yeniden Olcum Ozeti ({ts})", ""]
    md.append(f"- **Basari:** {len(basarili)}/{len(sonuclar)} senaryo")
    md.append(
        f"- **Olculen ortalama kurtarma suresi (MTTR):** "
        + (f"{ort} sn" if ort is not None else "— (basarili senaryo yok)")
    )
    md.append("- **Referans (2026-06-17):** 24,6 sn")
    md.append("")
    md.append("| Senaryo | success | mttr_seconds |")
    md.append("|---|---|---|")
    for s in sonuclar:
        md.append(f"| {s['scenario']} | {s['success']} | {s['mttr_seconds']} |")
    md.append("")
    md.append("## 24,6 sn'den sapma ve nedeni")
    md.append("")
    md.append(REF_NOTE)
    if ort is None:
        md.append("")
        md.append(
            "Basarili senaryo yok. Olası nedenler: n8n akisi aktif degil, "
            "Gemini/Telegram credential eksik, docker CLI n8n icinde yok, "
            "veya ajan prompt parametreleri bos."
        )
    (BASELINE / "OZET.md").write_text("\n".join(md), encoding="utf-8")

    print("\n" + "=" * 64)
    print(f"  Yazildi: baseline/faz0-sonuclar.json, baseline/OZET.md")
    print(f"  Basari: {len(basarili)}/{len(sonuclar)} | Ort MTTR: {ort} sn")
    print("=" * 64)


if __name__ == "__main__":
    main()
