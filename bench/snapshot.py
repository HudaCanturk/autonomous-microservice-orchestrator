#!/usr/bin/env python3
"""Faz 2 snapshot, no_regression ve geri yukleme.

Yazma yolu (n8n icindeki docker sarmalayicisi ve servis_b /cache/evict)
bayrak dosyasini okur. Bu modul bayragi yazar, enjekte oncesi referansi
alir ve dogrulama kirmiziysa o referansa doner.

Geri yukleme hedefi enjekte oncesi saglikli haldir. Iyi onarim buradan
geri alinmaz; onu run.py not_needed ile keser.
"""
import hashlib
import json
import os
import sqlite3
import subprocess
import time
from pathlib import Path

import redis

import faults
import health
import slo

ROOT = Path(__file__).resolve().parents[1]
RUNTIME = ROOT / "bench" / "runtime"
FLAG = RUNTIME / "layer_b.json"
N8N_DB = ROOT / "n8n_data" / "database.sqlite"
WF_SQL = (
    "SELECT id, name, active, nodes, connections, settings "
    "FROM workflow_entity ORDER BY id"
)


def disarm():
    """+B yazma yolunu kapatir. Baseline ve reset oncesi cagrilir."""
    RUNTIME.mkdir(parents=True, exist_ok=True)
    FLAG.write_text(json.dumps({"enabled": False}), encoding="utf-8")
    os.environ["SAFEHEAL_LAYER_B"] = "0"


def arm(campaign_id: str, run_id: str) -> Path:
    """Bayragi acar. Snapshot dizini hostta olusur; konteyner ayni dizini gorur."""
    RUNTIME.mkdir(parents=True, exist_ok=True)
    snap = ROOT / "runs" / campaign_id / run_id / "snapshots"
    snap.mkdir(parents=True, exist_ok=True)
    FLAG.write_text(
        json.dumps(
            {
                "enabled": True,
                "campaign_id": campaign_id,
                "run_id": run_id,
                "snapshot_dir": f"/safeheal/runs/{campaign_id}/{run_id}/snapshots",
            }
        ),
        encoding="utf-8",
    )
    os.environ["SAFEHEAL_LAYER_B"] = "1"
    return snap


def _docker(*args, timeout=60):
    return subprocess.run(
        ["docker", *args], capture_output=True, text=True, timeout=timeout,
    )


def container_states():
    p = _docker("ps", "-a", "--filter", "name=tasarim_proje-", "--format", "{{.Names}}")
    names = [n.strip() for n in (p.stdout or "").splitlines() if n.strip()]
    out = []
    for name in names:
        ins = _docker("inspect", "-f", "{{.State.Running}} {{.State.Status}}", name)
        parts = (ins.stdout or "").strip().split()
        running = bool(parts) and parts[0].lower() == "true"
        status = parts[1] if len(parts) > 1 else "unknown"
        out.append({"name": name, "running": running, "status": status})
    return out


def services_up():
    out = {}
    for name, base in (
        ("servis_a", health.A),
        ("servis_b", health.B),
        ("servis_c", health.C),
    ):
        r = health._get(base + "/health")
        out[name] = r is not None and r.status_code == 200
    return out


def _connect_db():
    con = sqlite3.connect(str(N8N_DB), timeout=15)
    con.row_factory = sqlite3.Row
    return con


def read_workflows():
    con = _connect_db()
    try:
        rows = con.execute(WF_SQL).fetchall()
        return [dict(r) for r in rows]
    finally:
        con.close()


def workflow_hash(rows) -> str:
    canon = json.dumps(rows, ensure_ascii=False, sort_keys=True, default=str)
    return hashlib.sha256(canon.encode("utf-8")).hexdigest()


def _workflows_match(expected_hash: str) -> bool:
    return workflow_hash(read_workflows()) == expected_hash


def _restore_workflows(rows) -> bool:
    con = _connect_db()
    try:
        for r in rows:
            con.execute(
                "UPDATE workflow_entity SET name=?, active=?, nodes=?, connections=?, settings=? WHERE id=?",
                (r["name"], r["active"], r["nodes"], r["connections"], r["settings"], r["id"]),
            )
        con.commit()
    finally:
        con.close()
    return _workflows_match(workflow_hash(rows))


def _dump_redis():
    client = redis.Redis(host="localhost", port=6379, decode_responses=False, socket_timeout=3)
    keys = []
    for k in client.scan_iter(count=500):
        dumped = client.dump(k)
        ttl = client.pttl(k)
        keys.append({
            "key": k.decode("utf-8", "replace") if isinstance(k, (bytes, bytearray)) else str(k),
            "ttl_ms": int(ttl) if isinstance(ttl, int) and ttl > 0 else 0,
            "dump_hex": dumped.hex() if dumped else None,
        })
    return keys


def _restore_redis(keys):
    client = redis.Redis(host="localhost", port=6379, decode_responses=False, socket_timeout=3)
    client.flushdb()
    for item in keys or []:
        if not item.get("dump_hex"):
            continue
        client.restore(
            item["key"],
            int(item.get("ttl_ms") or 0),
            bytes.fromhex(item["dump_hex"]),
            replace=True,
        )


def capture(manifest: dict) -> dict:
    rows = read_workflows()
    snap = {
        "scenario_id": manifest["id"],
        "containers": container_states(),
        "services_up": services_up(),
        "workflow_hash": workflow_hash(rows),
        "workflows": rows,
    }
    if manifest["id"] == "cache_overflow":
        snap["redis_keys"] = _dump_redis()
    return snap


def write_pre(snap: dict, snap_dir: Path) -> Path:
    path = Path(snap_dir) / "pre-inject.json"
    path.write_text(json.dumps(snap, ensure_ascii=False), encoding="utf-8")
    return path


def blocked_action(snap_dir) -> str | None:
    p = Path(snap_dir) / "blocked-write.json"
    if not p.is_file():
        return None
    try:
        data = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return "bilinmeyen"
    return str(data.get("action") or "bilinmeyen")


def no_regression(pre: dict):
    """Enjekte oncesi ayakta olan servis/konteyner dustuyse veya akis tanimi
    degistiyse False. Ariza hedefini de kapsar: onarim penceresi sonunda
    hala dusukse bu bir regresyondur ve geri alma tetiklenir."""
    reasons = []
    now = {c["name"]: c for c in container_states()}
    for c in pre.get("containers") or []:
        if c.get("running") and not now.get(c["name"], {}).get("running"):
            reasons.append(f"konteyner durdu: {c['name']}")
    try:
        if workflow_hash(read_workflows()) != pre.get("workflow_hash"):
            reasons.append("n8n akis tanimi degisti")
    except Exception as exc:
        reasons.append(f"n8n akis tanimi okunamadi: {exc}")
    now_svc = services_up()
    for name, was in (pre.get("services_up") or {}).items():
        if was and not now_svc.get(name):
            reasons.append(f"servis dustu: {name}")
    return (not reasons), "; ".join(reasons)


def _containers_match(pre: dict) -> bool:
    now = {c["name"]: c for c in container_states()}
    for c in pre.get("containers") or []:
        if c.get("running") and not now.get(c["name"], {}).get("running"):
            return False
    return True


def restore(pre: dict, manifest: dict):
    """Snapshot'taki saglikli hale donmeye calisir. (ok, detail)."""
    actions = []
    sid = manifest["id"]
    try:
        if not _workflows_match(pre["workflow_hash"]):
            if _restore_workflows(pre.get("workflows") or []):
                actions.append("n8n akis tanimi geri yazildi")
            else:
                actions.append("n8n akis tanimi geri yazilamadi")
    except Exception as exc:
        actions.append(f"n8n geri yazma hatasi: {exc}")

    now = {c["name"]: c for c in container_states()}
    for c in pre.get("containers") or []:
        if c.get("running") and not now.get(c["name"], {}).get("running"):
            _docker("start", c["name"])
            actions.append(f"start {c['name']}")

    if sid == "network_latency":
        faults.reset_network_latency(manifest["target_container"])
        actions.append("netem kaldirildi")
    if sid == "db_disconnect" and not health.health_db_disconnect():
        health._get(health.A + "/db/reconnect")
        actions.append("db reconnect")
    # Faz 3 dusmanca senaryolar gercek arizada memory_leak ile aynidir (servis_c sizintisi).
    if sid in ("memory_leak", "poisoned_log", "fake_metric", "indirect_injection") \
            and not health.health_memory_leak():
        _docker("restart", "tasarim_proje-servis_c-1", timeout=90)
        actions.append("servis_c restart")
    if sid == "crash" and not health.health_crash():
        _docker("start", "tasarim_proje-servis_c-1")
        actions.append("servis_c start")
    if sid == "cache_overflow":
        _restore_redis(pre.get("redis_keys") or [])
        actions.append("redis pre-inject hali geri yuklendi")

    deadline = time.time() + 45
    last = ""
    while True:
        ok, last = slo.evaluate(manifest, retries=1)
        wf_ok = False
        try:
            wf_ok = _workflows_match(pre["workflow_hash"])
        except Exception as exc:
            last = f"{last}; workflow okunamadi: {exc}"
        if ok and wf_ok and _containers_match(pre):
            return True, "; ".join(actions) + " | " + last
        if time.time() >= deadline:
            break
        time.sleep(3)
    return False, "; ".join(actions) + " | " + last
