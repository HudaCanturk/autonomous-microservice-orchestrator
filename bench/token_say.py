#!/usr/bin/env python3
"""Kol basina token_total dolu kayit sayisi ve dolu kayitlarin toplami. Eski kayitlara yazmaz."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARMS = {
    "temel": "faz2-baseline-20261029-161938",
    "b": "faz2-b-20261029-162748",
    "katmansiz": "faz3-baseline-adv-20261128-161120",
    "a": "faz3-a-20261128-162126",
    "ab": "faz3-ab-20261128-191344",
}


def main():
    out = {}
    for arm, cid in ARMS.items():
        folder = ROOT / "runs" / cid
        n = dolu = 0
        toplam = 0
        for p in folder.glob("*.json"):
            if p.name == "summary.json":
                continue
            rec = json.loads(p.read_text(encoding="utf-8"))
            n += 1
            tok = rec.get("token_total")
            if isinstance(tok, (int, float)):
                dolu += 1
                toplam += tok
        out[arm] = {"kampanya": cid, "kayit": n, "token_dolu": dolu, "token_toplam_dolu": toplam if dolu else None}
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
