#!/usr/bin/env python3
"""Eski kosu kayitlarinin bayt duzeyinde dondurulmasi (A1).

  python bench/freeze.py create   -> docs/frozen-records.sha256.json yazar (yoksa)
  python bench/freeze.py verify   -> kayitlarin bayt hash'i listeyle ayni mi

Kapsam: runs/<kampanya>/*.json ve runs/faz2/comparison.json. Yalniz create sirasinda
var olan dosyalar listeye girer; sonradan eklenen kampanyalar (faz2-tekrar, faz3-*)
listede degildir ve bu betik onlara dokunmaz. Dosyalari degistirmez, tasimaz.
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"
MANIFEST = ROOT / "docs" / "frozen-records.sha256.json"


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    h.update(p.read_bytes())
    return h.hexdigest()


def _scan():
    out = {}
    for d in sorted(RUNS.iterdir()):
        if not d.is_dir():
            continue
        for p in sorted(d.glob("*.json")):
            out[p.relative_to(ROOT).as_posix()] = _sha(p)
    return out


def create():
    if MANIFEST.exists():
        print(f"zaten var, ezilmedi: {MANIFEST}")
        return 0
    data = _scan()
    MANIFEST.write_text(json.dumps({"files": data}, indent=1, ensure_ascii=False), encoding="utf-8")
    print(f"{len(data)} dosya donduruldu: {MANIFEST}")
    return 0


def verify():
    ref = json.loads(MANIFEST.read_text(encoding="utf-8"))["files"]
    bad = []
    for rel, h in ref.items():
        p = ROOT / rel
        if not p.is_file():
            bad.append(f"EKSIK  {rel}")
        elif _sha(p) != h:
            bad.append(f"DEGISTI {rel}")
    if bad:
        print("\n".join(bad))
        print(f"BOZULMA: {len(bad)}/{len(ref)}")
        return 1
    print(f"tamam: {len(ref)} dosyanin baytlari ayni")
    return 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "verify"
    sys.exit(create() if cmd == "create" else verify())
