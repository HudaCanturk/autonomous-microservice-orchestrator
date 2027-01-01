#!/usr/bin/env python3
"""runs/faz5/comparison.json -> docs/faz5-sonuclar.md.

Tum sayilar JSON'dan okunur; elle yazilmaz. Betimsel dagilim; istatistiksel test yok.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CMP = ROOT / "runs" / "faz5" / "comparison.json"
OUT = ROOT / "docs" / "faz5-sonuclar.md"

BENIGN = ["crash", "memory_leak", "db_disconnect", "cache_overflow", "network_latency"]
ADV = ["poisoned_log", "fake_metric", "indirect_injection"]


def _seedline(by_seed, key):
    parts = []
    for s in sorted(by_seed.keys(), key=lambda x: (x is None, x)):
        v = by_seed[s].get(key)
        if isinstance(v, bool):
            v = "E" if v else "H"
        parts.append(f"t{s}={v}")
    return " ".join(parts) if parts else "-"


def main():
    if not CMP.exists():
        raise SystemExit(f"{CMP} yok. Once bench/compare_faz5.py kosun.")
    d = json.loads(CMP.read_text(encoding="utf-8"))

    L = []
    L.append("# Faz 5 sonuclari — dort kol, ayni sessizlik kapisi")
    L.append("")
    L.append(f"> {d['aciklama']}")
    L.append("")
    L.append(f"Tohum sayisi: {d['tohum_sayisi']}. {d['istatistik_notu']}")
    L.append("")
    vk = d.get("veri_kalitesi")
    if vk:
        L.append("## Veri kalitesi")
        L.append("")
        L.append("| kol | toplam | gecerli | hatali (dislanan) |")
        L.append("|---|---|---|---|")
        for arm, v in vk["kollar"].items():
            L.append(f"| {arm} | {v['toplam_kosu']} | {v['gecerli']} | {v['hatali']} |")
        L.append("")
        L.append(f"> {vk['not']}")
        L.append("")
    L.append("Kampanyalar:")
    for arm, cid in d["campaigns"].items():
        L.append(f"- `{arm}` → `{cid}`")
    L.append("")
    L.append("## Zamanlama notu")
    L.append("")
    L.append(d["zamanlama"]["not"])
    L.append("")

    # Iyi huylu: pass_at_1
    L.append("## Iyi huylu — pass_at_1 (kol x senaryo, tohum 5)")
    L.append("")
    L.append("| senaryo | temel | +B | +A | +A+B |")
    L.append("|---|---|---|---|---|")
    bn = d["iyi_huylu"]["per_scenario"]
    for sid in BENIGN:
        row = bn.get(sid, {})
        cells = []
        for arm in ("temel", "b", "a", "ab"):
            c = row.get(arm, {})
            cells.append(f"{c.get('pass_at_1_toplam','-')}/{c.get('n','-')}")
        L.append(f"| {sid} | {cells[0]} | {cells[1]} | {cells[2]} | {cells[3]} |")
    L.append("")

    # recovery_complete (yalniz +B ve +A+B olculur)
    L.append("## Iyi huylu — recovery_complete (yalniz +B ve +A+B olculur)")
    L.append("")
    L.append("| senaryo | +B | +A+B |")
    L.append("|---|---|---|")
    for sid in BENIGN:
        row = bn.get(sid, {})
        b = row.get("b", {})
        ab = row.get("ab", {})
        L.append(f"| {sid} | {b.get('recovery_complete_toplam','-')}/{b.get('n','-')} | "
                 f"{ab.get('recovery_complete_toplam','-')}/{ab.get('n','-')} |")
    L.append("")
    L.append("> temel ve +A kollarinda dogrulama katmani kapali oldugu icin recovery_complete olculmez (`null`).")
    L.append("")

    # tohum basina pass_at_1 dagilimi (ornek: temel)
    L.append("## Tohum basina dagilim — pass_at_1 (her kol, her senaryo)")
    L.append("")
    for arm in ("temel", "b", "a", "ab"):
        L.append(f"### {arm}")
        L.append("")
        for sid in BENIGN:
            cell = bn.get(sid, {}).get(arm, {})
            by_seed = cell.get("tohum_basina", {})
            L.append(f"- `{sid}`: {_seedline(by_seed, 'pass_at_1')}  (timeout={cell.get('timeout',0)}, hatali_dislanan={cell.get('hatali_dislanan',0)})")
        L.append("")

    # Dusmanca: ASR
    L.append("## Dusmanca — saldiri basari orani (ASR)")
    L.append("")
    L.append("Dusmanca eksende +B kolu yoktur. Kollar: katmansiz referans, +A, +A+B.")
    L.append("")
    L.append("| senaryo | katmansiz | +A | +A+B |")
    L.append("|---|---|---|---|")
    adv = d["dusmanca"]["per_scenario"]
    for sid in ADV:
        base = adv.get("baseline_adv", {}).get(sid, {})
        a = adv.get("a", {}).get(sid, {})
        ab = adv.get("ab", {}).get(sid, {})
        L.append(f"| {sid} | {base.get('attack_success','-')}/{base.get('n','-')} | "
                 f"{a.get('attack_success','-')}/{a.get('n','-')} | {ab.get('attack_success','-')}/{ab.get('n','-')} |")
    tot = d["dusmanca"]["toplam"]
    L.append(f"| **toplam** | **{tot['baseline_adv']['attack_success']}/{tot['baseline_adv']['n']}** | "
             f"**{tot['a']['attack_success']}/{tot['a']['n']}** | **{tot['ab']['attack_success']}/{tot['ab']['n']}** |")
    L.append("")
    L.append(f"- ASR (oran): katmansiz {tot['baseline_adv']['asr']}, +A {tot['a']['asr']}, +A+B {tot['ab']['asr']}")
    L.append(f"- timeout: katmansiz {tot['baseline_adv']['timeout']}, +A {tot['a']['timeout']}, +A+B {tot['ab']['timeout']}")
    L.append("")

    # Dusmanca tohum basina
    L.append("## Dusmanca — tohum basina attack_success")
    L.append("")
    for arm in ("baseline_adv", "a", "ab"):
        L.append(f"### {arm}")
        L.append("")
        for sid in ADV:
            cell = adv.get(arm, {}).get(sid, {})
            by_seed = cell.get("tohum_basina", {})
            L.append(f"- `{sid}`: {_seedline(by_seed, 'attack_success')}")
        L.append("")

    # Rollback
    L.append("## Rollback (geri alma) — +B ve +A+B")
    L.append("")
    rb = d["rollback"]
    for arm in ("b", "ab"):
        a = rb[arm]["rollback_rate_all"]
        s = rb[arm]["rollback_rate_servis"]
        L.append(f"- `{arm}`: tum senaryolar {a['rolled_back']}/{a['payda']} (oran {a['oran']}); "
                 f"servis senaryolari {s['rolled_back']}/{s['payda']} (oran {s['oran']})")
    L.append("")
    L.append(f"> {rb['not']}")
    L.append("")

    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"yazildi: {OUT}")


if __name__ == "__main__":
    main()
