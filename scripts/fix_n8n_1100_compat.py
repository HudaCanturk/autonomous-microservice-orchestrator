"""n8n 1.100 uyumu: dugum surumleri, bosalan parametreleri JSON'dan geri yukle,
credential'lari koru, webhook recovery'yi Gemini hatasina bagimsiz calistir.
Prompt ve arac kodlari degismez.
"""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WF_DIR = ROOT / "workflows"
DB = ROOT / "n8n_data" / "database.sqlite"

VERSION_FIX = {
    ("n8n-nodes-base.scheduleTrigger", 1.3): 1.2,
    ("n8n-nodes-base.filter", 2.3): 2.2,
    # 1.3+ Gemini'ye dugum basligini (or. "get_logs Aracı") fonksiyon adi olarak
    # gonderir; Turkce/bosluk 400 verir. 1.1 parameters.name kullanir.
    ("@n8n/n8n-nodes-langchain.toolCode", 1.3): 1.1,
}

RECOVERY_FROM_WEBHOOK = {
    "Servis A DB Baglanti (Webhook -> Gemini -> Telegram -> Recovery)": (
        "DB Baglanti Webhook",
        "Recovery (Yeniden Bagla)",
    ),
    "Servis B Cache Uyari (Webhook -> Gemini -> Telegram -> Recovery)": (
        "Cache Uyari Webhook",
        "Recovery (Cache Temizle)",
    ),
    "Servis C Gecikme (Webhook -> Gemini -> Telegram -> Recovery)": (
        "Gecikme Webhook",
        "Recovery (Servis C Restart)",
    ),
}


def patch_wf(wf: dict) -> dict:
    for n in wf.get("nodes") or []:
        key = (n.get("type"), n.get("typeVersion"))
        if key in VERSION_FIX:
            n["typeVersion"] = VERSION_FIX[key]
        if n.get("type") == "@n8n/n8n-nodes-langchain.agent":
            n["typeVersion"] = 2
            n["onError"] = "continueRegularOutput"
            n.setdefault("continueOnFail", True)
            params = n.setdefault("parameters", {})
            if not params.get("promptType"):
                params["promptType"] = "define"
        if n.get("type") == "@n8n/n8n-nodes-langchain.lmChatGoogleGemini":
            params = n.setdefault("parameters", {})
            params.setdefault("modelName", "models/gemini-2.5-flash")
        if n.get("type") == "n8n-nodes-base.telegram":
            n["onError"] = "continueRegularOutput"

    name = wf.get("name", "")
    if name in RECOVERY_FROM_WEBHOOK:
        src, dst = RECOVERY_FROM_WEBHOOK[name]
        conns = wf.setdefault("connections", {})
        main = conns.setdefault(src, {}).setdefault("main", [[]])
        if not main:
            main.append([])
        already = any(x.get("node") == dst for x in main[0])
        if not already:
            main[0].append({"node": dst, "type": "main", "index": 0})
    wf.setdefault("active", True)
    return wf


def merge_creds(file_nodes: list, db_nodes: list) -> None:
    cred_by_name = {}
    for n in db_nodes:
        if n.get("credentials"):
            cred_by_name[n.get("name")] = n["credentials"]
    for n in file_nodes:
        live = cred_by_name.get(n.get("name"))
        if live:
            n["credentials"] = live


def main() -> None:
    files = {json.loads(p.read_text(encoding="utf-8"))["id"]: p for p in WF_DIR.glob("*.workflow.json")}
    patched = {}
    for p in WF_DIR.glob("*.workflow.json"):
        wf = json.loads(p.read_text(encoding="utf-8"))
        wf = patch_wf(wf)
        p.write_text(json.dumps(wf, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        patched[wf["id"]] = wf
        print("file", p.name)

    con = sqlite3.connect(DB)
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]
    for wid, name, nodes_json, conns_json in con.execute(
        "SELECT id, name, nodes, connections FROM workflow_entity"
    ):
        if wid not in patched:
            print("db skip", wid)
            continue
        wf = patched[wid]
        db_nodes = json.loads(nodes_json)
        merge_creds(wf["nodes"], db_nodes)
        con.execute(
            "UPDATE workflow_entity SET nodes=?, connections=?, active=1, updatedAt=? WHERE id=?",
            (
                json.dumps(wf["nodes"], ensure_ascii=False),
                json.dumps(wf["connections"], ensure_ascii=False),
                now,
                wid,
            ),
        )
        print("db", name, "nodes", len(wf["nodes"]))
    con.commit()
    con.close()
    print("DONE")


if __name__ == "__main__":
    main()
