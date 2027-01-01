#!/usr/bin/env python3
"""Faz 5 surucusu: bes kampanyayi SIRAYLA kosar. Dort kolun hepsi ayni sessizlik kapisiyla.

Eski runs/ klasorlerine dokunmaz; her kampanya kendi faz5-*-<zaman> klasorune yazar.
Bir kampanya reset basarisizligiyla erken durursa (stopped_early) zincir durur.
Ilerleme runs/faz5/driver.log dosyasina ve ekrana yazilir.
"""
import datetime
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"
FAZ5 = RUNS / "faz5"
CONFIGS = [
    ("temel", "campaigns/faz5-temel.yaml"),
    ("b", "campaigns/faz5-b.yaml"),
    ("baseline_adv", "campaigns/faz5-baseline-adv.yaml"),
    ("a", "campaigns/faz5-a.yaml"),
    ("ab", "campaigns/faz5-ab.yaml"),
]


def log(line):
    FAZ5.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%H:%M:%S")
    msg = f"[{stamp}] {line}"
    print(msg, flush=True)
    with (FAZ5 / "driver.log").open("a", encoding="utf-8") as f:
        f.write(msg + "\n")


def latest_campaign(name):
    cands = sorted(RUNS.glob(f"{name}-*"))
    cands = [c for c in cands if c.is_dir() and (c / "summary.json").exists()]
    return cands[-1] if cands else None


def expected_runs(cfg_path):
    import yaml
    cfg = yaml.safe_load(Path(cfg_path).read_text(encoding="utf-8"))
    return len(cfg["scenarios"]) * len(cfg.get("models", ["gemini-2.5-flash"])) * len(cfg["seeds"])


def already_complete(cfg_name, cfg_path):
    """Bu kol icin TAM (stopped_early False ve beklenen kosu sayisi) bir ozet varsa devam icin atla."""
    folder = latest_campaign(cfg_name)
    if not folder:
        return None
    s = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    if s.get("stopped_early"):
        return None
    if s.get("total_runs") != expected_runs(cfg_path):
        return None
    # Hatali kosu varsa (ornegin stack coktugu icin) kol tam sayilmaz; tekrar kosulur.
    errs = sum((row.get("error") or 0) for row in (s.get("per_scenario") or {}).values())
    if errs:
        return None
    return folder


def main():
    env = dict(os.environ)
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"

    manifest = {"started": datetime.datetime.now().isoformat(), "arms": {}}
    log("Faz 5 surucusu basladi. Bes kampanya, dort kol, sessizlik kapisi hepsinde acik.")

    for arm, cfg in CONFIGS:
        cfg_name = Path(cfg).stem
        done = already_complete(cfg_name, ROOT / cfg)
        if done:
            summary = json.loads((done / "summary.json").read_text(encoding="utf-8"))
            manifest["arms"][arm] = {
                "config": cfg_name,
                "campaign_dir": done.name,
                "campaign_id": summary.get("campaign_id"),
                "stopped_early": False,
                "rc": 0,
                "resumed_skip": True,
            }
            log(f"{arm} zaten tam ({done.name}); atlandi (devam).")
            continue
        log(f"--- {arm} ({cfg_name}) baslıyor ---")
        proc = subprocess.run(
            [sys.executable, str(ROOT / "bench" / "campaign.py"), "--config", str(ROOT / cfg)],
            cwd=str(ROOT), env=env, capture_output=True, text=True,
        )
        tail = "\n".join((proc.stdout or "").splitlines()[-12:])
        log(f"{arm} cikti (son satirlar):\n{tail}")
        if proc.returncode != 0:
            log(f"{arm} HATA rc={proc.returncode}. stderr son:\n" + "\n".join((proc.stderr or '').splitlines()[-10:]))
            manifest["arms"][arm] = {"config": cfg_name, "campaign_dir": None, "stopped_early": None, "rc": proc.returncode}
            log("Zincir durduruldu (kampanya hatasi).")
            break
        folder = latest_campaign(cfg_name)
        stopped = None
        if folder:
            summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
            stopped = summary.get("stopped_early")
        manifest["arms"][arm] = {
            "config": cfg_name,
            "campaign_dir": folder.name if folder else None,
            "campaign_id": (json.loads((folder / "summary.json").read_text(encoding="utf-8")).get("campaign_id") if folder else None),
            "stopped_early": stopped,
            "rc": 0,
        }
        log(f"{arm} bitti. klasor={folder.name if folder else None} stopped_early={stopped}")
        if stopped:
            log("Zincir durduruldu (reset basarisiz: stopped_early=true).")
            break

    manifest["finished"] = datetime.datetime.now().isoformat()
    FAZ5.mkdir(parents=True, exist_ok=True)
    (FAZ5 / "driver-manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    log("Faz 5 surucusu bitti. Manifest: runs/faz5/driver-manifest.json")


if __name__ == "__main__":
    main()
