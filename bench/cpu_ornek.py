#!/usr/bin/env python3
"""Bir tek kosu boyunca konteyner CPU suresi. Joule yazmaz. Eski runs/ kayitlarina dokunmaz."""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "docs" / "cpu-ornek.json"
NAMES = [
    "tasarim_proje-servis_a-1", "tasarim_proje-servis_b-1", "tasarim_proje-servis_c-1",
    "tasarim_proje-n8n-1", "tasarim_proje-prometheus-1", "tasarim_proje-postgres-1",
    "tasarim_proje-redis-1", "tasarim_proje-servis_d_gateway-1", "tasarim_proje-dashboard-1",
    "tasarim_proje-ollama-1",
]


def usage_usec(name):
    p = subprocess.run(
        ["docker", "exec", name, "sh", "-c", "awk '/^usage_usec /{print $2}' /sys/fs/cgroup/cpu.stat"],
        capture_output=True, text=True, timeout=20,
    )
    text = (p.stdout or "").strip()
    return int(text) if text.isdigit() else None


def snapshot():
    return {n: usage_usec(n) for n in NAMES}


def main():
    campaign = "sunum-cpu-" + time.strftime("%Y%m%d-%H%M%S")
    before = snapshot()
    t0 = time.time()
    cmd = [
        sys.executable, str(ROOT / "bench" / "run.py"),
        "--scenario", "db_disconnect", "--seed", "1",
        "--campaign-id", campaign,
    ]
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    elapsed = time.time() - t0
    after = snapshot()
    delta = {}
    total = 0
    ok = True
    for n in NAMES:
        if before[n] is None or after[n] is None:
            delta[n] = None
            ok = False
        else:
            d = after[n] - before[n]
            delta[n] = d
            total += d
    doc = {
        "kampanya": campaign,
        "senaryo": "db_disconnect",
        "tohum": 1,
        "duvar_saati_s": round(elapsed, 1),
        "cpu_usage_usec_fark": delta,
        "cpu_suresi_s": round(total / 1_000_000, 3) if ok else None,
        "run_stdout": proc.stdout,
        "run_stderr": proc.stderr[-2000:],
        "run_rc": proc.returncode,
        "not": "Bu tek kosu tez tablosunun yerine gecmez. Enerji (joule) olculmedi.",
    }
    OUT.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: doc[k] for k in ("kampanya", "duvar_saati_s", "cpu_suresi_s", "run_rc")}, ensure_ascii=False))
    print(proc.stdout)


if __name__ == "__main__":
    main()
