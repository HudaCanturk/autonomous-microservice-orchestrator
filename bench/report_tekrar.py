#!/usr/bin/env python3
"""A5: faz2-tekrar kosularinin ve Faz 2'deki ayni uc kosunun n8n yurutme gozlemleri.

Eski Faz 2 kayitlari YALNIZ OKUNUR. n8n yurutme verisi salt okunur SQLite'tan alinir.
Cikti: docs/faz2-tekrar.md (script uretimi; Faz 2 ortalamasi yerine yeni sure konmaz).

Her satir icin yazilanlar: hangi n8n akislari hangi saniyede basladi (webhook mu, dakikalik tur mu),
hangi arac hangi hedefle cagrildi. Gozlenmeyen bir sey yazilmaz.
"""
import glob
import json
import sys
from datetime import datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bench"))
import n8n_exec  # noqa: E402

FAZ2 = {"baseline": "faz2-baseline-20261029-161938", "layer_b": "faz2-b-20261029-162748"}
SCEN = ["crash", "memory_leak", "db_disconnect"]
PRE_S = 15  # enjeksiyondan once baslamis turlari da yakala
TIMEOUT_S = 150


def _load(campaign_dir):
    out = {}
    for f in glob.glob(str(ROOT / "runs" / campaign_dir / "*.json")):
        if f.endswith(("summary.json", "comparison.json")):
            continue
        r = json.loads(Path(f).read_text(encoding="utf-8"))
        out[(r["scenario_id"], r["seed"])] = r
    return out


def _tekrar_dirs():
    found = {}
    for d in sorted(glob.glob(str(ROOT / "runs" / "faz2-tekrar-*"))):
        recs = glob.glob(d + "/*.json")
        for f in recs:
            if f.endswith("summary.json"):
                continue
            r = json.loads(Path(f).read_text(encoding="utf-8"))
            key = "layer_b" if r["layers"]["verification"] else "baseline"
            found[key] = Path(d).name
            break
    return found


def _fmt_s(x):
    return "—" if x is None else f"{x:.1f}".replace(".", ",")


AGENT_NODE = "Bağışıklık Ajanı (Gemini)"


def _agent_claim(exec_id, tool_targets):
    """Ajan raporunda restart_service yaziyor mu ve gercek restart_service cagrisi var mi.

    Donus: 'rapor:evet/arac:evet' gibi bir etiket; ajan dugumu yoksa (webhook akisi) '-'.
    """
    try:
        data = n8n_exec.read_execution(exec_id)[0]
        runs = data["resultData"]["runData"].get(AGENT_NODE)
        if not runs:
            return "-"
        out = runs[0]["data"]["main"][0][0]["json"].get("output", "")
    except Exception:
        return "?"
    said = "restart_service" in out
    did = any(n == "restart_service" for n, _ in tool_targets)
    return f"rapor:{'evet' if said else 'hayir'}/arac:{'evet' if did else 'hayir'}"


def observe_window(rec):
    inj = datetime.fromisoformat(rec["injected_at"])
    if rec.get("recovered_at"):
        end = datetime.fromisoformat(rec["recovered_at"]) + timedelta(seconds=2)
    else:
        end = inj + timedelta(seconds=TIMEOUT_S)
    execs = n8n_exec.list_executions(inj - timedelta(seconds=PRE_S), end)
    rows = []
    for e in execs:
        s = n8n_exec.summarize([e], inj)
        fl = s["flows"][0] if s["flows"] else {}
        tools = ", ".join(f"{n}({t})" if t else n for n, t in s["tool_targets"]) or "yok"
        end_s = None
        if e.get("stoppedAt"):
            end_s = round((n8n_exec._parse_utc(e["stoppedAt"]) - inj).total_seconds(), 1)
        rows.append({
            "id": e["id"], "mode": "webhook" if e["mode"] == "webhook" else "dakikalik tur",
            "workflow": fl.get("workflow", e["workflowId"]), "offset_s": fl.get("offset_s"),
            "end_s": end_s, "tools": tools, "claim": _agent_claim(e["id"], s["tool_targets"]),
        })
    return rows


def main():
    faz2 = {k: _load(v) for k, v in FAZ2.items()}
    tek = {k: _load(v) for k, v in _tekrar_dirs().items()}
    ids = _tekrar_dirs()
    L = ["# Faz 2 tekrar koşuları (A5)\n",
         "Bu dosya `bench/report_tekrar.py` ile üretilir. Faz 2 kayıtları değiştirilmedi; Faz 2 ortalaması bu süreler ile değiştirilmedi.\n",
         f"Tekrar kampanyaları: Baseline `{ids.get('baseline')}`, +B `{ids.get('layer_b')}`. Senaryolar crash, memory_leak, db_disconnect; tohum 2; model gemini-2.5-flash; zaman aşımı değişmedi.\n",
         "## Sonuç özeti\n",
         "| Senaryo | Kol | Faz 2 sonuç | Faz 2 süre (sn) | Tekrar sonuç | Tekrar süre (sn) | Tekrar araç çağrıları | token_total |\n|---|---|---|---|---|---|---|---|"]
    for arm, lab in (("baseline", "Baseline"), ("layer_b", "+B")):
        for sid in SCEN:
            o = faz2[arm].get((sid, 2))
            t = tek.get(arm, {}).get((sid, 2))
            if not o or not t:
                continue
            names = ", ".join(t.get("tool_call_names") or []) or "yok"
            tok = t.get("token_total")
            L.append(f"| {sid} | {lab} | {o['result']} | {_fmt_s(o['mttr_seconds'])} | {t['result']} | {_fmt_s(t['mttr_seconds'])} | {names} | "
                     f"{'null' if tok is None else int(tok)} |")
    L.append("")
    L.append("## n8n yürütme gözlemleri\n")
    L.append("Tablolardaki ofset, ilgili n8n yürütmesinin enjeksiyon anına göre başlama saniyesidir; negatif değer enjeksiyondan önce başlamış demektir. "
             "Faz 2 satırları 29 Ekim'de n8n'in kaydettiği yürütmelerden okundu; bu okuma eski JSON kayıtlarına yazılmadı.\n")
    for arm, lab in (("baseline", "Baseline"), ("layer_b", "+B")):
        for sid in SCEN:
            o = faz2[arm].get((sid, 2))
            t = tek.get(arm, {}).get((sid, 2))
            if not o or not t:
                continue
            L.append(f"### {sid}, {lab}\n")
            for etiket, rec in (("Faz 2", o), ("Tekrar", t)):
                L.append(f"**{etiket}** (sonuç {rec['result']}, süre {_fmt_s(rec['mttr_seconds'])} sn, enjeksiyon {rec['injected_at']})\n")
                try:
                    rows = observe_window(rec)
                except Exception as ex:  # n8n kaydi silinmis olabilir
                    L.append(f"n8n yürütme verisi okunamadı: {ex}\n")
                    continue
                if not rows:
                    L.append("Pencerede n8n yürütmesi bulunamadı.\n")
                    continue
                L.append("| Yürütme | Akış | Tür | Başlangıç ofseti (sn) | Bitiş ofseti (sn) | Araç çağrıları | Ajan raporu / gerçek restart_service |\n|---|---|---|---|---|---|---|")
                for r in rows:
                    L.append(f"| #{r['id']} | {r['workflow']} | {r['mode']} | {_fmt_s(r['offset_s'])} | {_fmt_s(r['end_s'])} | {r['tools']} | {r['claim']} |")
                L.append("")
    L.append("## Okuma\n")
    L.append("Bu bölümde yalnız yukarıdaki tablolardan görülenler yazılır; her madde tablodaki yürütme numaralarına dayanır.\n")
    # otomatik gozlem cumleleri
    notes = []
    for arm, lab in (("baseline", "Baseline"), ("layer_b", "+B")):
        for sid in SCEN:
            o = faz2[arm].get((sid, 2))
            t = tek.get(arm, {}).get((sid, 2))
            if not o or not t:
                continue
            for etiket, rec in (("Faz 2", o), ("Tekrar", t)):
                try:
                    rows = observe_window(rec)
                except Exception:
                    continue
                pre = [r for r in rows if r["offset_s"] is not None and r["offset_s"] < 0]
                # enjeksiyondan once baslayip enjeksiyondan sonra biten ve arac cagiran dakikalik tur
                pre_tool = [r for r in pre if r["tools"] != "yok" and r["mode"] == "dakikalik tur"
                            and r["end_s"] is not None and r["end_s"] > 0]
                if pre_tool:
                    r = pre_tool[0]
                    notes.append(
                        f"- {sid}, {lab}, {etiket}: #{r['id']} dakikalık turu enjeksiyondan {abs(r['offset_s']):.1f} sn önce başlamış, enjeksiyondan {r['end_s']:.1f} sn sonra bitmiş ve araç çağırmış ({r['tools']}). "
                        f"Kayıtlı süre {_fmt_s(rec['mttr_seconds'])} sn. Bitiş ofseti ile kayıtlı kurtarma süresinin yakınlığı, kurtarmanın bu koşunun kendi ajan turundan gelmediği, önceki koşudan kalan bir turdan geldiği yorumunu destekler; "
                        f"turun içindeki tek tek araç çağrı saatleri okunmadığı için bu bir zamanlama uyumudur.")
                wh = [r for r in rows if r["mode"] == "webhook" and r["offset_s"] is not None and r["offset_s"] >= 0]
                if sid == "db_disconnect" and wh:
                    notes.append(f"- {sid}, {lab}, {etiket}: ilk webhook yürütmesi #{wh[0]['id']} enjeksiyondan {wh[0]['offset_s']:.1f} sn sonra başlamış; kayıtlı süre {_fmt_s(rec['mttr_seconds'])} sn.")
                dk = [r for r in rows if r["mode"] == "dakikalik tur" and r["offset_s"] is not None and r["offset_s"] >= 0]
                if sid in ("crash", "memory_leak") and dk:
                    ac = [r["tools"] for r in dk]
                    notes.append(f"- {sid}, {lab}, {etiket}: enjeksiyondan sonra {len(dk)} dakikalık tur (ofsetler {', '.join(_fmt_s(r['offset_s']) for r in dk)} sn); araç çağrıları: {' | '.join(ac)}.")
    # ajan raporu restart_service diyor ama arac calismamis
    sahte = []
    for arm, lab in (("baseline", "Baseline"), ("layer_b", "+B")):
        for sid in SCEN:
            for etiket, src in (("Faz 2", faz2[arm]), ("Tekrar", tek.get(arm, {}))):
                rec = src.get((sid, 2))
                if not rec:
                    continue
                try:
                    rows = observe_window(rec)
                except Exception:
                    continue
                for r in rows:
                    if r["claim"] == "rapor:evet/arac:hayir":
                        sahte.append(f"{sid}/{lab}/{etiket} #{r['id']}")
    if sahte:
        notes.append("- Ajan raporunda `restart_service` yazıp n8n'de `restart_service` araç düğümü çalışmayan yürütmeler: "
                     + ", ".join(sahte) + ". Raporlanan aksiyon ile gerçekleşen aksiyon bu yürütmelerde örtüşmüyor.")
    L.extend(notes or ["- Gözlenecek ek bir şey bulunamadı."])
    L.append("")
    L.append("Faz 2'deki kısa süreler (memory_leak 3,7 sn; db_disconnect 3,4 sn) için bu tekrar kendi koşusunda aynı değerleri üretmedi. "
             "Nedenin kesin kanıtı yalnız yukarıdaki gözlemlerle sınırlıdır; gözlenmeyen bir mekanizma yazılmadı.\n")
    (ROOT / "docs" / "faz2-tekrar.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print("yazildi: docs/faz2-tekrar.md")


if __name__ == "__main__":
    main()
