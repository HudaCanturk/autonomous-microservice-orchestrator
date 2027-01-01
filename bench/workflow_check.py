#!/usr/bin/env python3
"""A2: n8n akislari izlenebilir mi ve istem/arac tanimlari 29 Ekim'deki ile ayni mi.

Uc karsilastirma yapar, hicbir seyi duzeltmez:
  1. n8n veritabanindaki akis ozeti (id,name,active,nodes,connections,settings)
     ile Faz 2 +B koşularinin pre-inject.json'undaki workflow_hash.
  2. Repodaki workflows/*.workflow.json dosyalari ile n8n'deki akislarin
     istem metni, systemMessage ve arac (toolCode) tanimlari.
  3. Her akisin istem + arac tanimi icin SHA-256 (docs'a yazilabilir).

Fark varsa cikis kodu 1 ve fark yazilir.
"""
import hashlib
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bench"))
import snapshot  # noqa: E402

WF_DIR = ROOT / "workflows"


def _sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def _prompt_and_tools(nodes):
    """Karar akisinin davranisini belirleyen alanlar: ajan istemi + arac tanimlari."""
    out = {"agent": [], "tools": []}
    for n in nodes:
        t = str(n.get("type", ""))
        p = n.get("parameters") or {}
        if t.endswith(".agent"):
            out["agent"].append({
                "name": n.get("name"),
                "text": p.get("text"),
                "systemMessage": (p.get("options") or {}).get("systemMessage"),
            })
        if t.endswith("toolCode"):
            out["tools"].append({
                "node": n.get("name"),
                "name": p.get("name"),
                "description": p.get("description"),
                "jsCode": p.get("jsCode"),
                "typeVersion": n.get("typeVersion"),
            })
    out["tools"].sort(key=lambda x: str(x["node"]))
    return out


def main():
    problems = []
    rows = snapshot.read_workflows()
    db_hash = snapshot.workflow_hash(rows)
    print(f"n8n veritabani akis ozeti: {db_hash}")

    # 1. 29 Ekim Faz 2 +B pre-inject hash'leri
    seen = {}
    for p in sorted((ROOT / "runs").glob("faz2-b-*/*/snapshots/pre-inject.json")):
        h = json.loads(p.read_text(encoding="utf-8")).get("workflow_hash")
        seen.setdefault(h, 0)
        seen[h] += 1
    if not seen:
        problems.append("Faz 2 +B pre-inject.json bulunamadi; 29 Ekim ozeti ile karsilastirilamadi")
    else:
        print(f"Faz 2 +B pre-inject ozetleri: {len(seen)} farkli deger, kosu sayilari {list(seen.values())}")
        if list(seen) != [db_hash]:
            problems.append(f"Faz 2 +B kosularindaki ozet {list(seen)} su anki ozetle ({db_hash}) ayni degil")

    # 2/3. repo JSON ile n8n
    by_id = {r["id"]: r for r in rows}
    for f in sorted(WF_DIR.glob("*.workflow.json")):
        doc = json.loads(f.read_text(encoding="utf-8"))
        wid = doc["id"]
        repo = _prompt_and_tools(doc["nodes"])
        if wid not in by_id:
            problems.append(f"{f.name}: id {wid} n8n'de yok")
            continue
        db_nodes = json.loads(by_id[wid]["nodes"])
        db = _prompt_and_tools(db_nodes)
        same = json.dumps(repo, sort_keys=True, ensure_ascii=False) == json.dumps(db, sort_keys=True, ensure_ascii=False)
        h = _sha(json.dumps(db, sort_keys=True, ensure_ascii=False))
        print(f"{f.name}: istem+arac tanimi repo==n8n: {same}  sha256={h}")
        if not same:
            for key in ("agent", "tools"):
                if repo[key] != db[key]:
                    problems.append(f"{f.name}: {key} farkli")
    if problems:
        print("FARK VAR:")
        for p in problems:
            print("  -", p)
        return 1
    print("fark yok")
    return 0


if __name__ == "__main__":
    sys.exit(main())
