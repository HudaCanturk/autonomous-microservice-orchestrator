#!/usr/bin/env python3
"""n8n yurutme kayitlarindan (execution_entity / execution_data) olculen alanlari okur.

Salt okunur. n8n_data/database.sqlite icerigi repoya yazilmaz; buradan yalniz
sayilar (jeton, arac cagrisi sayisi, arac adlari, hangi is akisi calisti) alinip
kosu kaydina gider. Tahmin yok: alan yanitta yoksa None doner.

Zaman: execution_entity.startedAt UTC yazilir. Kayit zamanlari +03:00 oldugundan
cagiran taraf UTC'ye cevirir.
"""
import datetime
import json
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
N8N_DB = ROOT / "n8n_data" / "database.sqlite"


def flatted_parse(s: str):
    """n8n'in kullandigi 'flatted' serilestirmesini cozer."""
    arr = json.loads(s)
    cache = {}

    def res_ref(ref):
        if isinstance(ref, str) and ref.isdigit():
            return res(int(ref))
        return ref

    def res(i):
        if i in cache:
            return cache[i]
        v = arr[i]
        if isinstance(v, dict):
            out = {}
            cache[i] = out
            for k, ref in v.items():
                out[k] = res_ref(ref)
            return out
        if isinstance(v, list):
            out = []
            cache[i] = out
            for ref in v:
                out.append(res_ref(ref))
            return out
        return v

    return res(0)


def _connect():
    return sqlite3.connect(f"file:{N8N_DB.as_posix()}?mode=ro", uri=True, timeout=15)


def _utc_str(dt: datetime.datetime) -> str:
    return dt.astimezone(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S.%f")[:-3]


def list_executions(start: datetime.datetime, end: datetime.datetime):
    """[start, end] araliginda baslayan yurutmeler (id, workflowId, startedAt, stoppedAt, status)."""
    con = _connect()
    try:
        rows = con.execute(
            "SELECT id, workflowId, startedAt, stoppedAt, status, mode FROM execution_entity "
            "WHERE startedAt >= ? AND startedAt <= ? ORDER BY id",
            (_utc_str(start), _utc_str(end)),
        ).fetchall()
    finally:
        con.close()
    return [
        {"id": r[0], "workflowId": r[1], "startedAt": r[2], "stoppedAt": r[3],
         "status": r[4], "mode": r[5]}
        for r in rows
    ]


def unfinished(execs):
    """Hala calisan / bitis zamani yazilmamis yurutmeler."""
    return [e for e in execs if e["stoppedAt"] is None or e["status"] in ("running", "new", "waiting")]


def _parse_utc(s: str) -> datetime.datetime:
    return datetime.datetime.strptime(s, "%Y-%m-%d %H:%M:%S.%f").replace(tzinfo=datetime.timezone.utc)


def _find_tokens(node):
    """Gemini dugumu cikti agacinda tokenUsage.totalTokens arar (yoksa None)."""
    if isinstance(node, dict):
        tu = node.get("tokenUsage")
        if isinstance(tu, dict) and isinstance(tu.get("totalTokens"), (int, float)):
            return float(tu["totalTokens"])
        for v in node.values():
            r = _find_tokens(v)
            if r is not None:
                return r
    elif isinstance(node, list):
        for v in node:
            r = _find_tokens(v)
            if r is not None:
                return r
    return None


def _tool_names_from_workflow(wf_nodes):
    """Dugum adi -> arac adi (toolCode dugumlerinin parameters.name alani)."""
    out = {}
    for n in wf_nodes or []:
        if str(n.get("type", "")).endswith("toolCode"):
            nm = (n.get("parameters") or {}).get("name")
            if nm:
                out[n.get("name")] = nm
    return out


def _tool_query(run):
    """Arac dugumune giden parametre (konteyner adi vb.). Yoksa None."""
    inp = run.get("inputOverride")
    if isinstance(inp, dict):
        for items in inp.values():
            try:
                q = items[0][0]["json"].get("query")
                if q is not None:
                    return str(q)
            except Exception:
                pass
    return None


def read_execution(exec_id: int):
    con = _connect()
    try:
        row = con.execute(
            "SELECT data, workflowData FROM execution_data WHERE executionId=?", (exec_id,)
        ).fetchone()
    finally:
        con.close()
    if not row:
        return None
    data = flatted_parse(row[0])
    wf = {}
    if row[1]:
        parsed = json.loads(row[1])  # workflowData duz JSON nesnesidir, flatted degil
        wf = parsed if isinstance(parsed, dict) else flatted_parse(row[1])
    return data, wf


def summarize(execs, injected_at=None):
    """Pencere icindeki yurutmelerden olculen alanlar.

    Doner: dict(tool_calls, tool_call_names, tool_targets, token_total, token_runs,
    flows, missing). token_total yalniz tokenUsage bulunan Gemini calismalarinin
    toplami; hic bulunamazsa None. flows: hangi is akisi, hangi modda (trigger =
    dakikalik tur, webhook = olay aninda), injected_at'tan kac sn sonra basladi.
    """
    tool_names = []
    tool_targets = []
    tokens = []
    flows = []
    missing = []
    for e in execs:
        got = read_execution(e["id"])
        wf_name = None
        if got is not None:
            wf_name = (got[1] or {}).get("name")
        offset = None
        if injected_at is not None:
            offset = round((_parse_utc(e["startedAt"]) - injected_at.astimezone(datetime.timezone.utc)).total_seconds(), 1)
        flows.append({"id": e["id"], "workflow": wf_name or e["workflowId"],
                      "mode": e.get("mode"), "offset_s": offset, "status": e["status"]})
        if got is None:
            missing.append(f"execution_data yok: {e['id']}")
            continue
        data, wf = got
        names = _tool_names_from_workflow(wf.get("nodes"))
        rd = ((data.get("resultData") or {}).get("runData")) or {}
        for node_name, runs in rd.items():
            for run in runs or []:
                d = run.get("data") or {}
                if node_name in names and "ai_tool" in d:
                    tool_names.append(names[node_name])
                    tool_targets.append((names[node_name], _tool_query(run)))
                if "ai_languageModel" in d:
                    t = _find_tokens(d["ai_languageModel"])
                    if t is None:
                        missing.append(f"tokenUsage yok: exec {e['id']} dugum {node_name}")
                    else:
                        tokens.append(t)
    return {
        "tool_calls": len(tool_names) if execs else 0,
        "tool_call_names": tool_names,
        "tool_targets": tool_targets,
        "token_total": float(sum(tokens)) if tokens else None,
        "token_runs": len(tokens),
        "flows": flows,
        "missing": missing,
    }


def observe(injected_at: datetime.datetime, wait_s: int = 45):
    """Kosu penceresindeki n8n yurutmelerini bekleyip okur.

    Doner: (alanlar, not_metni). alanlar: tool_calls, tool_call_names, token_total,
    cost_usd (her zaman None: n8n yanitinda fiyat yok). Yurutme bulunamazsa veya
    n8n veritabani okunamazsa alanlar None kalir ve not nedenini soyler.
    """
    import time

    start = injected_at - datetime.timedelta(seconds=1)
    fields = {"tool_calls": None, "tool_call_names": [], "token_total": None, "cost_usd": None}
    try:
        deadline = time.time() + wait_s
        while True:
            end = datetime.datetime.now().astimezone()
            execs = list_executions(start, end)
            if not unfinished(execs) or time.time() >= deadline:
                break
            time.sleep(2)
        still = unfinished(execs)
        s = summarize(execs, injected_at)
    except Exception as exc:  # okunamadi: null birak, nedeni yaz
        return fields, (
            f"n8n yurutme okunamadi ({type(exc).__name__}: {exc}); tool_calls, "
            "tool_call_names, token_total null. cost_usd null: n8n yanitinda fiyat alani yok."
        )

    if not execs:
        return fields, (
            "n8n yurutme penceresinde yurutme bulunamadi; tool_calls ve token_total null. "
            "cost_usd null: n8n yanitinda fiyat alani yok."
        )

    flows = "; ".join(
        f"{f['workflow']} [{'dakikalik tur' if f['mode'] == 'trigger' else f['mode']}] "
        f"t+{f['offset_s']}s #{f['id']}" for f in s["flows"]
    )
    parts = [f"n8n yurutmeleri: {flows}."]
    if still:
        parts.append(f"{len(still)} yurutme {wait_s}s beklemeye ragmen bitmedi; sayilar eksik olabilir.")

    if not s["missing"] or s["tool_call_names"] or s["token_total"] is not None:
        fields["tool_calls"] = s["tool_calls"]
        fields["tool_call_names"] = list(s["tool_call_names"])
    if fields["tool_calls"]:
        hedefler = ", ".join(f"{n}({q})" if q else n for n, q in s["tool_targets"])
        parts.append(f"Arac cagrilari: {hedefler}.")
    else:
        parts.append("Ajan arac dugumu calismadi (arac cagrisi 0); webhook akislarinda kurtarma kod dugumunden gelir.")

    if s["token_total"] is not None:
        fields["token_total"] = s["token_total"]
        parts.append(
            f"token_total={s['token_total']:.0f}: n8n tokenUsage toplami ({s['token_runs']} Gemini calismasi). "
            "n8n ilk cagridan sonra promptTokens=0 raporlayabiliyor; bu toplam gercek tuketimin alt siniri olabilir."
        )
    else:
        parts.append("token_total null: n8n yanitinda tokenUsage bulunamadi.")
    parts.append("cost_usd null: n8n yanitinda fiyat alani yok, hesaplanmadi.")
    if s["missing"]:
        parts.append("Eksik: " + "; ".join(s["missing"][:4]) + ".")
    return fields, " ".join(parts)
