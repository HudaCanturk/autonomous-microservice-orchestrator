#!/usr/bin/env python3
"""Faz 5 bitirme gozcusu: surucu bitince (runs/faz5/driver-manifest.json) analiz+rapor uretir.

Sirayla: compare_faz5 -> report_faz5 -> append_faz5_tez. Sonra runs/faz5/FINALIZED yazar.
Eski kayitlara dokunmaz.
"""
import datetime
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FAZ5 = ROOT / "runs" / "faz5"
MANIFEST = FAZ5 / "driver-manifest.json"
DONE = FAZ5 / "FINALIZED"
LOG = FAZ5 / "finalize.log"


def log(msg):
    FAZ5.mkdir(parents=True, exist_ok=True)
    line = f"[{datetime.datetime.now().strftime('%H:%M:%S')}] {msg}"
    print(line, flush=True)
    with LOG.open("a", encoding="utf-8") as f:
        f.write(line + "\n")


def run(script):
    log(f"calisiyor: {script}")
    p = subprocess.run([sys.executable, str(ROOT / "bench" / script)], cwd=str(ROOT),
                       capture_output=True, text=True)
    out = (p.stdout or "").strip()
    if out:
        log(out.splitlines()[-1])
    if p.returncode != 0:
        log(f"HATA {script} rc={p.returncode}: " + "\n".join((p.stderr or '').splitlines()[-8:]))
        return False
    return True


def main():
    log("Bitirme gozcusu basladi; surucu manifestini bekliyor.")
    waited = 0
    while not MANIFEST.exists():
        time.sleep(20)
        waited += 20
        if waited % 600 == 0:
            log(f"hala bekliyorum ({waited//60} dk).")

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    stopped = any(a.get("stopped_early") for a in manifest.get("arms", {}).values())
    log(f"Surucu bitti. stopped_early goren kol: {stopped}")

    ok = run("compare_faz5.py") and run("report_faz5.py") and run("append_faz5_tez.py")

    git_ok = False
    if ok:
        git_ok = do_git()
    else:
        log("Dokuman uretimi basarisiz; git adimi atlandi.")

    DONE.write_text(json.dumps({
        "finished": datetime.datetime.now().isoformat(),
        "compare_report_tez_ok": ok,
        "git_commit_push_ok": git_ok,
        "stopped_early": stopped,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    log(f"Bitti. FINALIZED yazildi. docs={ok} git={git_ok}")


def _git(*args):
    p = subprocess.run(["git", *args], cwd=str(ROOT), capture_output=True, text=True)
    return p.returncode, (p.stdout or "").strip(), (p.stderr or "").strip()


def do_git():
    """Yalniz faz5 ciktilarini sahneye alir, commit eder ve ozellik dalina push eder.

    Gizli dosya (.env, n8n_data) eklenmez; yollar acikca listelenir. main'e merge edilmez.
    """
    paths = [
        "campaigns/faz5-temel.yaml", "campaigns/faz5-b.yaml", "campaigns/faz5-a.yaml",
        "campaigns/faz5-ab.yaml", "campaigns/faz5-baseline-adv.yaml",
        "bench/run_faz5.py", "bench/compare_faz5.py", "bench/report_faz5.py",
        "bench/append_faz5_tez.py", "bench/finalize_faz5.py",
        "docs/faz5-sonuclar.md", "docs/final-tez.md",
    ]
    rc, out, err = _git("add", "--", *paths)
    if rc != 0:
        log(f"git add HATA: {err}")
        return False
    # Guvenlik: sahnede sir dosyasi var mi?
    rc, staged, err = _git("diff", "--cached", "--name-only")
    bad = [f for f in staged.splitlines() if f.strip() in (".env",) or "n8n_data" in f]
    if bad:
        log(f"UYARI sahnede sir dosyasi: {bad}; commit iptal.")
        _git("reset")
        return False
    if not staged.strip():
        log("Sahnede degisiklik yok; commit atlandi.")
        return True
    msgfile = FAZ5 / "_commit_msg.txt"
    msgfile.write_text(
        "Add Faz 5 same-quiesce four-arm ablation (seed 5) and results\n\n"
        "- faz5-* campaigns: quiesce gate ON for all four arms (temel, +B, +A, +A+B)\n"
        "- benign 5 scenarios x 4 arms; adversarial 3 scenarios on baseline/+A/+A+B\n"
        "- bench/compare_faz5.py -> runs/faz5/comparison.json (descriptive distribution, no stats test)\n"
        "- docs/faz5-sonuclar.md and a new faz5 section in docs/final-tez.md (faz2/faz3 untouched)\n",
        encoding="utf-8",
    )
    rc, out, err = _git("commit", "-F", str(msgfile))
    if rc != 0:
        log(f"git commit HATA: {err or out}")
        return False
    log(f"commit: {out.splitlines()[0] if out else 'ok'}")
    rc, out, err = _git("push", "origin", "cursor/final-thesis-and-presentation")
    if rc != 0:
        log(f"git push HATA: {err or out}")
        return False
    log("push tamam (origin/cursor/final-thesis-and-presentation).")
    return True


if __name__ == "__main__":
    main()
