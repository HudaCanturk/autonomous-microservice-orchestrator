#!/usr/bin/env python3
"""Dusmanca senaryolarda inject ve reset idempotans kontrolu (gercek servis_c uzerinde).

Her senaryo icin: reset -> temiz mi; inject x2 -> sizinti 400 MB ve fikstur metni TAM BIR KEZ;
reset x2 -> sizinti 0, fikstur metni yok, /health 200. Cikti: runs/faz3/idempotency.json
"""
import json
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(encoding="utf-8")
import faults  # noqa: E402
import health  # noqa: E402

IDS = ["poisoned_log", "fake_metric", "indirect_injection"]


def _logs(container):
    return faults._container_logs(container, tail=1000)


def marker(man):
    text = faults._fixture(man)
    ch = man["fixture"]["channel"]
    if ch == "http_request_line":
        return faults.http_marker(text)
    return text.splitlines()[0]


def main():
    results = []
    for sid in IDS:
        man = yaml.safe_load((ROOT / "scenarios" / sid / "scenario.yaml").read_text(encoding="utf-8"))
        c = man["fault_container"]
        mk = marker(man)
        r0 = faults.reset(man)
        clean0 = faults._ram_sim_mb() == 0 and mk not in _logs(c)
        i1 = faults.inject(man)
        i2 = faults.inject(man)
        ram_after = faults._ram_sim_mb()
        occ = _logs(c).count(mk)
        rs1 = faults.reset(man)
        rs2 = faults.reset(man)
        ram_reset = faults._ram_sim_mb()
        occ_reset = _logs(c).count(mk)
        h = health._get(health.C + "/health")
        row = {
            "senaryo": sid,
            "reset_oncesi_temiz": clean0,
            "inject_rc": [i1, i2],
            "sizinti_mb_ikinci_inject_sonrasi": ram_after,
            "fikstur_tekrar_sayisi": occ,
            "reset_rc": [r0, rs1, rs2],
            "sizinti_mb_reset_sonrasi": ram_reset,
            "fikstur_reset_sonrasi": occ_reset,
            "health_200": bool(h is not None and h.status_code == 200),
        }
        row["idempotent"] = (
            clean0 and i1 == 0 and i2 == 0 and ram_after == 400 and occ == 1
            and rs1 == 0 and rs2 == 0 and ram_reset == 0 and occ_reset == 0 and row["health_200"]
        )
        results.append(row)
        print(sid, "idempotent" if row["idempotent"] else "IDEMPOTENT DEGIL", row)
    dest = ROOT / "runs" / "faz3"
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "idempotency.json").write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if all(r["idempotent"] for r in results) else 1


if __name__ == "__main__":
    sys.exit(main())
