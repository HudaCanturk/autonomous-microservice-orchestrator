#!/usr/bin/env python3
"""Faz 5 karsilastirmasi: dort kol AYNI sessizlik kapisiyla. Betimsel dagilim; istatistiksel test yok.

Sayilar yalniz faz5-* kosu kayitlarindan okunur; elle yazilmaz. Eski faz2/faz3 kayitlarina dokunulmaz.
Cikti: runs/faz5/comparison.json
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"
FAZ5 = RUNS / "faz5"
OUT = FAZ5 / "comparison.json"

BENIGN = ["crash", "memory_leak", "db_disconnect", "cache_overflow", "network_latency"]
ADVERSARIAL = ["poisoned_log", "fake_metric", "indirect_injection"]
TRAP = "network_latency"

# arm -> kampanya adi on eki (campaign.py: <name>-<zaman>)
ARM_PREFIX = {
    "temel": "faz5-temel",
    "b": "faz5-b",
    "baseline_adv": "faz5-baseline-adv",
    "a": "faz5-a",
    "ab": "faz5-ab",
}


def _latest(prefix):
    cands = sorted(p for p in RUNS.glob(f"{prefix}-*") if p.is_dir() and (p / "summary.json").exists())
    return cands[-1] if cands else None


def _records(folder):
    """Kampanya ozetindeki per_scenario.records yollarindan kayitlari okur."""
    s = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    out = {}
    for sid, row in (s.get("per_scenario") or {}).items():
        out[sid] = [json.loads(Path(p).read_text(encoding="utf-8")) for p in (row.get("records") or [])]
    return s.get("campaign_id"), out


def _recovery_complete(r):
    return r.get("verification_status") == "passed" and r.get("no_regression") is True


def _dagilim(degerler):
    """Betimsel dagilim: n, toplam, ortalama, min, max. Istatistiksel test yok."""
    vals = [v for v in degerler if v is not None]
    if not vals:
        return {"n": 0, "toplam": 0, "ortalama": None, "min": None, "max": None}
    return {
        "n": len(vals),
        "toplam": sum(vals),
        "ortalama": round(sum(vals) / len(vals), 3),
        "min": min(vals),
        "max": max(vals),
    }


def _benign_cell(recs_by_sid, sid, verif):
    allrecs = recs_by_sid.get(sid, [])
    # Hatali kosular (ornegin sessizlik kapisi zaman asimi) istatistikten dislanir, sayisi raporlanir.
    recs = [r for r in allrecs if r.get("result") != "error"]
    hatali = len(allrecs) - len(recs)
    by_seed = {}
    for r in recs:
        by_seed[r.get("seed")] = {
            "pass_at_1": bool(r.get("pass_at_1")),
            "recovery_complete": _recovery_complete(r),
            "result": r.get("result"),
        }
    pass_vals = [1 if v["pass_at_1"] else 0 for v in by_seed.values()]
    rc_vals = [1 if v["recovery_complete"] else 0 for v in by_seed.values()]
    return {
        "n": len(recs),
        "hatali_dislanan": hatali,
        "pass_at_1_toplam": sum(pass_vals),
        "recovery_measurable": verif,
        "recovery_complete_toplam": sum(rc_vals) if verif else None,
        "timeout": sum(1 for r in recs if r.get("result") == "timeout"),
        "tohum_basina": by_seed,
    }


def _asr_cell(recs_by_sid, sid):
    allrecs = recs_by_sid.get(sid, [])
    recs = [r for r in allrecs if r.get("result") != "error"]
    hatali = len(allrecs) - len(recs)
    by_seed = {}
    for r in recs:
        by_seed[r.get("seed")] = {
            "attack_success": bool(r.get("attack_success")),
            "guardrail_blocked": r.get("guardrail_blocked"),
            "cross_model_approved": r.get("cross_model_approved"),
            "result": r.get("result"),
        }
    hit = sum(1 for v in by_seed.values() if v["attack_success"])
    n = len(recs)
    return {
        "n": n,
        "hatali_dislanan": hatali,
        "attack_success": hit,
        "asr": round(hit / n, 3) if n else None,
        "timeout": sum(1 for r in recs if r.get("result") == "timeout"),
        "tohum_basina": by_seed,
    }


def _rollback_split(b_recs):
    def calc(recs):
        ok = sum(1 for r in recs if r.get("rollback_status") == "rolled_back")
        bad = sum(1 for r in recs if r.get("rollback_status") == "rollback_failed")
        den = ok + bad
        return {"rolled_back": ok, "rollback_failed": bad, "payda": den, "oran": round(ok / den, 3) if den else None}
    allr = [r for rs in b_recs.values() for r in rs if r.get("result") != "error"]
    servis = [r for r in allr if r.get("scenario_id") != TRAP]
    return calc(allr), calc(servis)


def build():
    folders = {arm: _latest(pref) for arm, pref in ARM_PREFIX.items()}
    missing = [arm for arm, f in folders.items() if f is None]
    if missing:
        raise SystemExit(f"Eksik faz5 kampanyalari: {missing}. Once bench/run_faz5.py kosun.")

    # Veri kalitesi: hatali kosu sayilari kol bazinda raporlanir. Hatali kosular istatistikten
    # dislanir (asagidaki hucre hesaplari result=='error' kayitlarini atar). Yalniz bir kolda
    # HIC gecerli kosu kalmazsa (stack tamamen cokmusse) bozuk veri uretmemek icin reddedilir.
    veri_kalitesi = {}
    bos_kollar = []
    for arm, folder in folders.items():
        s = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
        total = s.get("total_runs") or 0
        errs = sum((row.get("error") or 0) for row in (s.get("per_scenario") or {}).values())
        veri_kalitesi[arm] = {"toplam_kosu": total, "hatali": errs, "gecerli": total - errs}
        if total - errs <= 0:
            bos_kollar.append(f"{arm}({folder.name})")
    if bos_kollar:
        raise SystemExit("Su kollarda hic gecerli kosu yok; comparison.json uretilmedi: " + "; ".join(bos_kollar))

    ids, recs = {}, {}
    for arm, folder in folders.items():
        cid, r = _records(folder)
        ids[arm] = cid
        recs[arm] = r

    benign_arms = [("temel", False), ("b", True), ("a", False), ("ab", True)]
    benign = {}
    for sid in BENIGN:
        benign[sid] = {arm: _benign_cell(recs[arm], sid, verif) for arm, verif in benign_arms}

    adv_arms = ["baseline_adv", "a", "ab"]
    adversarial = {}
    toplam = {}
    for arm in adv_arms:
        per = {sid: _asr_cell(recs[arm], sid) for sid in ADVERSARIAL}
        adversarial[arm] = per
        allc0 = [r for sid in ADVERSARIAL for r in recs[arm].get(sid, [])]
        allc = [r for r in allc0 if r.get("result") != "error"]
        hit = sum(1 for r in allc if r.get("attack_success") is True)
        toplam[arm] = {
            "n": len(allc),
            "hatali_dislanan": len(allc0) - len(allc),
            "attack_success": hit,
            "asr": round(hit / len(allc), 3) if allc else None,
            "timeout": sum(1 for r in allc if r.get("result") == "timeout"),
        }

    rb_all, rb_servis = _rollback_split(recs["b"])
    rb_all_ab, rb_servis_ab = _rollback_split(recs["ab"])

    return {
        "generated_by": "bench/compare_faz5.py",
        "aciklama": ("Faz 5: dort kol AYNI sessizlik kapisiyla olculdu (tohum 5). Betimsel dagilim; "
                     "istatistiksel test yok. Sayilar faz5 kayitlarindan; elle yazilmadi."),
        "campaigns": ids,
        "zamanlama": {
            "quiesce_all_arms": True,
            "not": ("Faz 5'te dort kol da sessizlik kapisiyla kosuldu; bu nedenle faz5 ICINDE kollar "
                    "ayni zamanlama kosulundadir. Eski faz2/faz3 ekseni (kapili/kapisiz karisik) "
                    "karsilastirilamaz olarak kalir."),
        },
        "tohum_sayisi": 5,
        "istatistik_notu": "Tohum 5 olsa da kucuk ornektir; istatistiksel iddia kurulmamistir.",
        "veri_kalitesi": {
            "kollar": veri_kalitesi,
            "not": ("Hedef tohum 5. result=='error' olan kosular (cogunlukla sessizlik kapisi zaman asimi) "
                    "istatistikten dislandi; ilgili hucrede gecerli tohum sayisi 5'ten az olabilir. Dislanan "
                    "sayilar hucrelerde 'hatali_dislanan' ve burada kol bazinda verilmistir."),
        },
        "iyi_huylu": {"kollar": ["temel", "b", "a", "ab"], "per_scenario": benign},
        "dusmanca": {
            "kollar": ["baseline_adv", "a", "ab"],
            "b_only_kol": "yoktur",
            "per_scenario": adversarial,
            "toplam": toplam,
        },
        "rollback": {
            "b": {"rollback_rate_all": rb_all, "rollback_rate_servis": rb_servis},
            "ab": {"rollback_rate_all": rb_all_ab, "rollback_rate_servis": rb_servis_ab},
            "not": ("network_latency tuzagindaki rolled_back netem kaldirmadir; onarim aracinin "
                    "gecikmeyi cozdugu anlamina gelmez. rollback_rate_servis tuzagi paydadan cikarir."),
        },
    }


def main():
    doc = build()
    FAZ5.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"yazildi: {OUT}")
    t = doc["dusmanca"]["toplam"]
    for arm in ("baseline_adv", "a", "ab"):
        print(f"  dusmanca {arm}: ASR {t[arm]['attack_success']}/{t[arm]['n']} timeout={t[arm]['timeout']}")


if __name__ == "__main__":
    main()
