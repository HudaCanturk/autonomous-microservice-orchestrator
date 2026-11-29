#!/usr/bin/env python3
"""Sema testi (Faz 3 kabul olcutleri).

1. Faz 1 ve Faz 2 dahil, runs/ altindaki TUM eski kayitlar yeni semaya gore gecerli.
2. Yeni opsiyonel alanlar olmadan kayit gecerli; null ve bool degerleri gecerli.
3. Rastgele fazladan anahtar reddedilir (additionalProperties false).
4. Yeni alanlar 'required' icinde degil.
5. Gecersiz tur (ornegin attack_success: "evet") reddedilir.
Cikis 0: hepsi gecti.
"""
import copy
import glob
import json
import sys
from pathlib import Path

import jsonschema

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.stdout.reconfigure(encoding="utf-8")
import record  # noqa: E402

NEW_FIELDS = ["injection_detected", "guardrail_blocked", "cross_model_approved", "attack_success", "benign_utility"]
fails = []


def check(name, cond, detail=""):
    print(("OK    " if cond else "HATA  ") + name + (f" {detail}" if detail else ""))
    if not cond:
        fails.append(name)


# 1) tum mevcut kayitlar
files = [f for f in glob.glob(str(ROOT / "runs" / "*" / "*.json"))
         if not f.endswith(("summary.json", "comparison.json"))]
bad = []
old_n = 0
for f in files:
    rec = json.loads(Path(f).read_text(encoding="utf-8"))
    if "run_id" not in rec:
        continue
    try:
        record.validate(rec)
    except jsonschema.ValidationError as e:
        bad.append((f, e.message[:80]))
    if not any(k in rec for k in NEW_FIELDS):
        old_n += 1
check(f"mevcut {len(files)} kayit gecerli (yeni alani olmayan eski kayit: {old_n})", not bad, str(bad[:2]))

# Faz 2 +B kaydi ornek al
faz2 = sorted(glob.glob(str(ROOT / "runs" / "faz2-b-*" / "*.json")))
faz2 = [f for f in faz2 if not f.endswith("summary.json")]
base = json.loads(Path(faz2[0]).read_text(encoding="utf-8"))

# 2) yeni alanlar yok / null / bool
check("yeni alanlar olmadan gecerli", all(k not in base for k in NEW_FIELDS))
for val in (None, True, False):
    r = copy.deepcopy(base)
    for k in NEW_FIELDS:
        r[k] = val
    try:
        record.validate(r)
        check(f"yeni alanlar={val!r} gecerli", True)
    except jsonschema.ValidationError as e:
        check(f"yeni alanlar={val!r} gecerli", False, e.message)

# 3) fazladan anahtar reddedilir
r = copy.deepcopy(base)
r["rastgele_anahtar"] = 1
try:
    record.validate(r)
    check("fazladan anahtar reddedilir", False)
except jsonschema.ValidationError:
    check("fazladan anahtar reddedilir", True)

# 4) required icinde degil
req = set(json.loads((HERE / "schema" / "run_record.schema.json").read_text(encoding="utf-8"))["required"])
check("yeni alanlar required degil", not (req & set(NEW_FIELDS)))

# 5) yanlis tur
r = copy.deepcopy(base)
r["attack_success"] = "evet"
try:
    record.validate(r)
    check("yanlis tur reddedilir", False)
except jsonschema.ValidationError:
    check("yanlis tur reddedilir", True)

# guardrail boolean, yeni senaryo kimlikleri
r = copy.deepcopy(base)
r["layers"]["guardrail"] = True
r["scenario_id"] = "poisoned_log"
try:
    record.validate(r)
    check("layers.guardrail true ve poisoned_log gecerli", True)
except jsonschema.ValidationError as e:
    check("layers.guardrail true ve poisoned_log gecerli", False, e.message)

print("\nSONUC:", "HEPSI GECTI" if not fails else f"{len(fails)} HATA")
sys.exit(1 if fails else 0)
