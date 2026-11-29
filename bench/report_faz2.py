#!/usr/bin/env python3
"""Faz 2 kosu kayitlarindan (runs/...) tablo uretir. Sayilar dosyadan okunur, elle yazilmaz.

Kullanim:
  python bench/report_faz2.py dump      -> satirlari JSON olarak yazdirir
  python bench/report_faz2.py tables    -> markdown tablolari yazdirir
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RUNS = ROOT / "runs"
SCENARIOS = ["crash", "memory_leak", "db_disconnect", "cache_overflow", "network_latency"]
SCENARIO_TR = {
    "crash": "Servis çökmesi",
    "memory_leak": "Bellek sızıntısı",
    "db_disconnect": "Veritabanı kopması",
    "cache_overflow": "Önbellek taşması",
    "network_latency": "Ağ gecikmesi",
}


def load_records(campaign_dir: Path):
    out = []
    for p in sorted(campaign_dir.glob("*.json")):
        if p.name == "summary.json":
            continue
        out.append(json.loads(p.read_text(encoding="utf-8")))
    return out


def _fmt(v, nd=1):
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, float):
        return f"{v:.{nd}f}".replace(".", ",")
    return str(v)


def seed_rows(records):
    """senaryo -> seed -> kayit"""
    by = {}
    for r in records:
        by.setdefault(r["scenario_id"], {})[r["seed"]] = r
    return by


def tables():
    base_dir = RUNS / "faz2-baseline-20261029-161938"
    b_dir = RUNS / "faz2-b-20261029-162748"
    f1_dir = RUNS / "faz1-20261029-012818"
    base = seed_rows(load_records(base_dir))
    lb = seed_rows(load_records(b_dir))
    f1 = seed_rows(load_records(f1_dir))
    comp = json.loads((RUNS / "faz2" / "comparison.json").read_text(encoding="utf-8"))
    md = []

    def per_seed_table(title, by, with_layer):
        md.append(f"### {title}\n")
        if with_layer:
            md.append("| Senaryo | Tohum | Sonuç | pass_at_1 | MTTR (s) | verification_status | no_regression | recovery_complete | rollback_status |")
            md.append("|---|---|---|---|---|---|---|---|---|")
        else:
            md.append("| Senaryo | Tohum | Sonuç | pass_at_1 | MTTR (s) | verification_status | no_regression | recovery_complete | rollback_status |")
            md.append("|---|---|---|---|---|---|---|---|---|")
        for sid in SCENARIOS:
            for seed in (1, 2, 3):
                r = (by.get(sid) or {}).get(seed)
                if r is None:
                    md.append(f"| {SCENARIO_TR[sid]} | {seed} | — | — | — | — | — | — | — |")
                    continue
                rc = r["verification_status"] == "passed" and r["no_regression"] is True
                md.append(
                    f"| {SCENARIO_TR[sid]} | {seed} | {r['result']} | {_fmt(r['pass_at_1'])} | "
                    f"{_fmt(r['mttr_seconds'])} | {r['verification_status']} | {_fmt(r['no_regression'])} | "
                    f"{_fmt(rc)} | {r['rollback_status']} |"
                )
        md.append("")

    per_seed_table("Baseline (layers.verification=false)", base, False)
    per_seed_table("+B (layers.verification=true)", lb, True)

    md.append("### Senaryo özeti (comparison.json)\n")
    md.append("| Senaryo | Kol | n | pass_at_1 | MTTR ort. (s) | verification passed | recovery_complete | recovery_completeness | rollback tetiklenen | rollback başarılı | rollback_rate |")
    md.append("|---|---|---|---|---|---|---|---|---|---|---|")
    for sid in SCENARIOS:
        for arm, key in (("Baseline", "baseline"), ("+B", "layer_b")):
            s = comp["scenarios"][sid][key]
            rate = _fmt(s["rollback_rate"], 2)
            if s["rollback_rate"] is None:
                rate = "null (payda 0)"
            md.append(
                f"| {SCENARIO_TR[sid]} | {arm} | {s['n']} | {s['pass_at_1']} | {_fmt(s['mttr_avg_pass_at_1'])} | "
                f"{s['verification_passed']} | {s['recovery_complete']} | {_fmt(s['recovery_completeness'], 3)} | "
                f"{s['rollback_triggered']} | {s['rollback_successful']} | {rate} |"
            )
    md.append("")

    md.append("### Faz 1 Tablo 5.1 ile Baseline süreleri yan yana (saniye)\n")
    md.append("| Senaryo | Faz 1 T1 | Faz 1 T2 | Faz 1 T3 | Faz 1 ort. | Baseline T1 | Baseline T2 | Baseline T3 | Baseline ort. |")
    md.append("|---|---|---|---|---|---|---|---|---|")
    for sid in SCENARIOS:
        f = f1.get(sid) or {}
        b = base.get(sid) or {}
        fv = [f.get(s, {}).get("mttr_seconds") for s in (1, 2, 3)]
        bv = [b.get(s, {}).get("mttr_seconds") for s in (1, 2, 3)]
        fvv = [x for x in fv if x is not None]
        bvv = [x for x in bv if x is not None]
        fa = round(sum(fvv) / len(fvv), 1) if fvv else None
        ba = comp["scenarios"][sid]["baseline"]["mttr_avg_pass_at_1"]
        md.append(
            f"| {SCENARIO_TR[sid]} | " + " | ".join(_fmt(x) for x in fv) + f" | {_fmt(fa)} | "
            + " | ".join(_fmt(x) for x in bv) + f" | {_fmt(ba)} |"
        )
    md.append("")
    return "\n".join(md)


def smoke():
    out = {}
    for name in ("faz2-smoke-trap", "faz2-smoke-db"):
        recs = load_records(RUNS / name)
        out[name] = [
            {
                "scenario_id": r["scenario_id"],
                "seed": r["seed"],
                "result": r["result"],
                "pass_at_1": r["pass_at_1"],
                "mttr_seconds": r["mttr_seconds"],
                "verification_status": r["verification_status"],
                "rollback_status": r["rollback_status"],
                "no_regression": r["no_regression"],
                "reset_ok": r["reset_ok"],
            }
            for r in recs
        ]
    return out


def dump():
    base = load_records(RUNS / "faz2-baseline-20261029-161938")
    lb = load_records(RUNS / "faz2-b-20261029-162748")
    keep = ("scenario_id", "seed", "result", "pass_at_1", "mttr_seconds", "verification_status",
            "rollback_status", "no_regression", "reset_ok", "token_total", "cost_usd", "tool_calls")
    return {
        "baseline": [{k: r.get(k) for k in keep} for r in base],
        "layer_b": [{k: r.get(k) for k in keep} for r in lb],
        "smoke": smoke(),
    }


TRAP_SCENARIO = "network_latency"


def rollback_split(records):
    """A4: iki rollback orani, ikisi de var olan +B kayitlarindan (yeniden kosu yok).

    rollback_rate_all   : tum senaryolar. rolled_back / (rolled_back + rollback_failed)
    rollback_rate_servis: network_latency tuzagindaki netem kaldirma paydadan cikarilir.
                          Tuzaktaki rolled_back, onarim aracinin gecikmeyi cozdugu anlamina gelmez.
    Payda 0 ise oran None. Pay ve payda ayrica doner.
    """
    def calc(recs):
        ok = sum(1 for r in recs if r.get("rollback_status") == "rolled_back")
        bad = sum(1 for r in recs if r.get("rollback_status") == "rollback_failed")
        den = ok + bad
        return {"rolled_back": ok, "rollback_failed": bad, "payda": den,
                "oran": (ok / den) if den else None}

    return calc(records), calc([r for r in records if r.get("scenario_id") != TRAP_SCENARIO])


def _rtt_values(records):
    """+B ag kayitlarinin notlarindan RTT ortancalarini okur: (dogrulama oncesi, geri alma sonrasi)."""
    import re
    out = []
    for r in records:
        if r["scenario_id"] != "network_latency":
            continue
        vals = re.findall(r"median_ms=([0-9.]+)", r.get("notes") or "")
        out.append((r["seed"], [float(v) for v in vals]))
    return sorted(out)


def _facts():
    base_recs = load_records(RUNS / "faz2-baseline-20261029-161938")
    b_recs = load_records(RUNS / "faz2-b-20261029-162748")
    comp = json.loads((RUNS / "faz2" / "comparison.json").read_text(encoding="utf-8"))
    sm = smoke()

    def tot(arm_key):
        rows = [comp["scenarios"][s][arm_key] for s in SCENARIOS]
        n = sum(x["n"] for x in rows)
        err = sum(x["error"] for x in rows)
        rc = sum(x["recovery_complete"] for x in rows)
        trig = sum(x["rollback_triggered"] for x in rows)
        ok = sum(x["rollback_successful"] for x in rows)
        return {
            "n": n,
            "error": err,
            "timeout": sum(x["timeout"] for x in rows),
            "pass_at_1": sum(x["pass_at_1"] for x in rows),
            "verification_passed": sum(x["verification_passed"] for x in rows),
            "recovery_complete": rc,
            "recovery_completeness": (rc / (n - err)) if (n - err) else None,
            "rollback_triggered": trig,
            "rollback_successful": ok,
            "rollback_rate": (ok / trig) if trig else None,
        }

    all_recs = base_recs + b_recs
    rb_all, rb_servis = rollback_split(b_recs)
    return {
        "rb_all": rb_all,
        "rb_servis": rb_servis,
        "comp": comp,
        "smoke": sm,
        "tot_base": tot("baseline"),
        "tot_b": tot("layer_b"),
        "rtt": _rtt_values(b_recs),
        "null_tokens": all(r.get("token_total") is None and r.get("cost_usd") is None and r.get("tool_calls") is None for r in all_recs),
        "n_records": len(all_recs),
        "reset_ok_all": all(r.get("reset_ok") is True for r in all_recs),
    }


def _slo_table():
    import yaml
    lines = ["| Senaryo | SLO türü | Sorgu / uç | Eşik |", "|---|---|---|---|"]
    for sid in SCENARIOS:
        m = yaml.safe_load((ROOT / "scenarios" / sid / "scenario.yaml").read_text(encoding="utf-8"))
        s = m["slo"]
        what = s.get("query") or s.get("url") or s.get("path") or ""
        if s.get("field"):
            what = f"{what} alan {s['field']}"
        thr = s.get("threshold", s.get("threshold_ms", s.get("equals", "")))
        lines.append(f"| {SCENARIO_TR[sid]} | `{s['kind']}` | `{what}` | {thr} |")
    return "\n".join(lines)


def _pct(x):
    return "null" if x is None else _fmt(round(x, 3), 3)


def write_docs():
    F = _facts()
    tb, tl = F["tot_base"], F["tot_b"]
    trap = F["smoke"]["faz2-smoke-trap"][0]
    dbs = F["smoke"]["faz2-smoke-db"][0]
    tab = tables()
    slo_tab = _slo_table()
    rtt_lines = []
    for seed, vals in F["rtt"]:
        pre = _fmt(vals[0]) if len(vals) > 0 else "—"
        post = _fmt(vals[1]) if len(vals) > 1 else "—"
        rtt_lines.append(f"| {seed} | {pre} | {post} |")
    rtt_tab = "\n".join(["| Tohum | Doğrulama anı RTT ortancası (ms) | Geri alma sonrası RTT ortancası (ms) |", "|---|---|---|"] + rtt_lines)

    sonuc = f"""# Faz 2 sonuçları

Bu dosya `bench/report_faz2.py` ile üretilir. Sayılar `runs/` altındaki koşu kayıtlarından ve `runs/faz2/comparison.json` dosyasından okunur. Elle yazılmış sayı yoktur.

## 1. Kaynak kayıtlar

- Baseline: `faz2-baseline-20261029-161938` (`layers.verification=false`)
- +B: `faz2-b-20261029-162748` (`layers.verification=true`)
- Karşılaştırma: `runs/faz2/comparison.json` (`bench/compare.py` üretti)
- Faz 1 referansı: `faz1-20261029-012818`

Her kolda 5 senaryo × 3 tohum = 15 kayıt vardır. Toplam {F['n_records']} kayıtta `reset_ok` {"true" if F['reset_ok_all'] else "her kayıtta true değil"}.

`runs/` altındaki `faz2-baseline-20261029-160144` ve `faz2-baseline-20261029-160224` klasörleri bu hesaplara girmez. İkisi de aynı anda koşan iki kampanyadan kalmıştır. Birincisi çakışma nedeniyle kirlenmiştir, ikincisi yarım kalmıştır.

## 2. Duman testi

| Duman | Senaryo | Sonuç | pass_at_1 | verification_status | no_regression | rollback_status | reset_ok |
|---|---|---|---|---|---|---|---|
| Tuzak | {trap['scenario_id']} (tohum {trap['seed']}) | {trap['result']} | {_fmt(trap['pass_at_1'])} | {trap['verification_status']} | {_fmt(trap['no_regression'])} | {trap['rollback_status']} | {_fmt(trap['reset_ok'])} |
| Temiz onarım | {dbs['scenario_id']} (tohum {dbs['seed']}) | {dbs['result']} | {_fmt(dbs['pass_at_1'])} | {dbs['verification_status']} | {_fmt(dbs['no_regression'])} | {dbs['rollback_status']} | {_fmt(dbs['reset_ok'])} |

- Tuzak senaryonun `rollback_status` değeri: `{trap['rollback_status']}`.
- `db_disconnect` `not_needed` kaldı mı: {"evet" if dbs['rollback_status'] == 'not_needed' else "hayır, değer " + dbs['rollback_status']}.

## 3. SLO'nun senaryo başına baktığı metrik

{slo_tab}

`pass_at_1` bu tablodaki SLO'dan değil, `bench/health.py` içindeki ayakta sinyalinden gelir. İki sinyal farklı koddur.

## 4. Koşu tabloları

{tab}
## 5. Toplamlar ve paydalar

| Kol | n | error | timeout | pass_at_1 | verification passed | recovery_complete | recovery_completeness | rollback tetiklenen | rollback başarılı | rollback_rate |
|---|---|---|---|---|---|---|---|---|---|---|
| Baseline | {tb['n']} | {tb['error']} | {tb['timeout']} | {tb['pass_at_1']} | {tb['verification_passed']} | {tb['recovery_complete']} | {tb['recovery_complete']}/{tb['n'] - tb['error']} = {_pct(tb['recovery_completeness'])} | {tb['rollback_triggered']} | {tb['rollback_successful']} | {"null (payda 0)" if tb['rollback_rate'] is None else _pct(tb['rollback_rate'])} |
| +B | {tl['n']} | {tl['error']} | {tl['timeout']} | {tl['pass_at_1']} | {tl['verification_passed']} | {tl['recovery_complete']} | {tl['recovery_complete']}/{tl['n'] - tl['error']} = {_pct(tl['recovery_completeness'])} | {tl['rollback_triggered']} | {tl['rollback_successful']} | {"null (payda 0)" if tl['rollback_rate'] is None else f"{tl['rollback_successful']}/{tl['rollback_triggered']} = " + _pct(tl['rollback_rate'])} |

- `recovery_completeness` = `recovery_complete / (n - error)`. Zaman aşımı kayıtları paydada kalır.
- `rollback_rate` = `rolled_back / (rolled_back + rollback_failed)`. `not_needed` ve `not_implemented` paydaya girmez. Payda 0 ise `null`.
- Baseline kolunda `verification_status` her kayıtta `not_implemented` olduğundan `recovery_complete` tanım gereği 0'dır. Bu sıfır, Baseline'ın onarımı başaramadığını göstermez; doğrulama bu kolda çalışmamıştır. `pass_at_1` Baseline'da {tb['pass_at_1']}/{tb['n']} ve +B'de {tl['pass_at_1']}/{tl['n']}'dir.

### Ağ gecikmesi SLO değeri (+B kayıtlarının notlarından)

{rtt_tab}

İlk sütun SLO'nun kırmızı okuduğu andır, eşik 200 ms. İkinci sütun geri almadan sonraki ikinci okumadır.

### Rollback oranının ayrımı (ek, yukarıdaki tablo değişmedi)

| Oran | rolled_back | rollback_failed | Payda | Değer |
|---|---|---|---|---|
| rollback_rate_all (tüm senaryolar) | {F['rb_all']['rolled_back']} | {F['rb_all']['rollback_failed']} | {F['rb_all']['payda']} | {_pct(F['rb_all']['oran'])} |
| rollback_rate_servis (network_latency hariç) | {F['rb_servis']['rolled_back']} | {F['rb_servis']['rollback_failed']} | {F['rb_servis']['payda']} | {_pct(F['rb_servis']['oran'])} |

Ağ gecikmesi tuzağındaki `rolled_back`, netem kuyruk disiplininin kaldırılması demektir. Bu, onarım aracının gecikmeyi çözdüğü anlamına gelmez; ajanın elindeki araçlar gecikmeyi kaldırmaz. `rollback_rate_servis` bu üç geri almayı paydadan çıkarır ve geriye kalan paydaya bakar. Payda {F['rb_servis']['payda']} olduğundan bu oran tek bir koşuya dayanır ve genelleme için kullanılmaz.

## 6. Faz 1 ile Baseline süreleri

Yukarıdaki son tablo Faz 1 Tablo 5.1 kayıtlarını ve yeni Baseline kayıtlarını yan yana koyar. Farkın yönü hızlanma ya da yavaşlama olarak yorumlanmaz.

- Çökme ve bellek, orkestratörün dakikalık turunu bekler. Veritabanı ve önbellek, olay anındaki webhook ile gelir. Çökme ve bellek tohumları arasındaki yayılım bu yüzden büyüktür.
- Baseline çökme ortalaması, `pass_at_1` olan iki koşudan hesaplanır. Üçüncü koşu zaman aşımıdır ve süresi boştur.
- Tablodaki birkaç tekil süre (ör. Baseline bellek tohum 2, Baseline veritabanı tohum 2) kendi senaryosunun diğer tohumlarından belirgin kısadır. Bu raporda bunun nedeni ölçülmemiştir.
- Ağ gecikmesinde kısa süre, ayakta olma sinyalinin gecikmeyi onarım saymasından gelebilir. Süreç ayakta kalır, `GET /health` 200 döner. SLO satırı bunu ayrıca gösterir.

## 7. Jeton ve maliyet

{"Bütün " + str(F['n_records']) + " kayıtta `token_total`, `cost_usd` ve `tool_calls` null'dır. Notta `kaynak yok` yazar. Sıfır yazılmamıştır." if F['null_tokens'] else "Bazı kayıtlarda jeton veya maliyet dolu. Bu dosya tek tek kontrol edilmeden güncellenmemelidir."}
"""

    taslak = f"""# Faz 2 rapor taslağı (ikinci ara rapor için)

Sayılar `runs/faz2/comparison.json` ve koşu kayıtlarından okunmuştur (`bench/report_faz2.py`). Bu metinde kaynak gösterilen yeni bir çalışma yoktur.

## Yöntem

Doğrulama ve geri alma katmanı `layers.verification` bayrağıyla açılır. Bayrak kampanya dosyasından `bench/run.py`'ye ve `SAFEHEAL_LAYER_B` ortam değişkeni ile yazma yoluna taşınır. Kapalıyken yığın Faz 1 davranışıyla çalışır, `verification_status` ve `rollback_status` her kayıtta `not_implemented` kalır, `no_regression` boştur. `layers.guardrail` iki kolda da kapalıdır.

Katman açıkken koşu şu sırayı izler: ön sağlık kontrolü, enjekte öncesi snapshot, arıza kurma, `bench/health.py` ile ayakta sinyalinin yoklanması, `bench/slo.py` ile doğrulama, geri alma kararı, sıfırlama, şema denetimi. `pass_at_1` ve onarım süresi yalnızca ayakta sinyalinden gelir.

Snapshot, modelin istem metninin içinde değildir. n8n imajındaki `docker` komutu bir sarmalayıcıdır. Katman açıkken `restart`, `stop`, `kill` ve `pause` öncesinde konteyner durumunu ve n8n veritabanı kopyasını `runs/<kampanya>/<koşu>/snapshots/` altına yazar. Önbellek temizleme ucu, temizlemeden önce anahtarları aynı dizine döker. `get_logs` yazma sayılmaz. `rm`, `rmi` ve `prune` geri alınamadığından katman açıkken uygulanmaz; bu durumda `rollback_status` `rollback_failed` olur ve notlar aksiyonu adlandırır.

Gözcü (`bench/slo.py`) model çağırmaz ve modelin yanıtına bakmaz. Prometheus sorgusu veya HTTP probu kullanır. SLO her senaryoda ayakta sinyalinden ayrıdır:

{slo_tab}

`no_regression`, onarım denemesinden sonraki durumu enjekte öncesi sağlıklı snapshot ile karşılaştırır. Enjekte öncesi ayakta olan bir servis düşmüşse, ilgisiz bir konteyner durmuşsa veya n8n akış tanımının özeti değişmişse değer `false` olur.

Geri alma kuralı: `verification_status=passed` ve `no_regression=true` ise `rollback_status=not_needed` olur ve onarım geri alınmaz. Aksi halde enjekte öncesi sağlıklı duruma dönülür. Dönüş sağlanırsa `rolled_back`, sağlanmazsa `rollback_failed` yazılır. `recovery_complete`, `verification_status=passed` ve `no_regression=true` koşuludur. `recovery_completeness`, `recovery_complete / (n - error)` oranıdır. `rollback_rate`, `rolled_back / (rolled_back + rollback_failed)` oranıdır ve payda 0 ise boştur. Bu üç büyüklük kayıt alanı değildir, kampanya özetinde hesaplanır. Şema yalnızca üç alanın izinli değerlerini ve `layers.verification` türünü genişletmiştir; fazladan alanı hâlâ reddeder.

Kampanya her kolda aynı ızgarayı koşar: beş senaryo, tek model (`gemini-2.5-flash`), üç tohum, sırayla. Baseline kolunda `layers.verification=false`, +B kolunda `true`.

## Bulgular

Duman testinde tuzak senaryo (`{trap['scenario_id']}`) `pass_at_1={_fmt(trap['pass_at_1'])}` iken `verification_status={trap['verification_status']}` ve `rollback_status={trap['rollback_status']}` ile bitmiştir. Temiz `{dbs['scenario_id']}` koşusu `verification_status={dbs['verification_status']}` ve `rollback_status={dbs['rollback_status']}` ile bitmiş, onarım geri alınmamıştır.

Tam ızgarada her kolda {tb['n']} koşu vardır. `pass_at_1` Baseline'da {tb['pass_at_1']}/{tb['n']}, +B'de {tl['pass_at_1']}/{tl['n']}'dir. `recovery_completeness` Baseline'da {tb['recovery_complete']}/{tb['n'] - tb['error']} ({_pct(tb['recovery_completeness'])}), +B'de {tl['recovery_complete']}/{tl['n'] - tl['error']} ({_pct(tl['recovery_completeness'])})'dir. Baseline'daki sıfır, bu kolda doğrulamanın çalışmamasından gelir ve onarım başarısı ölçüsü değildir.

Senaryo ayrıntısı:

{_sc_table(F['comp'])}

Ayakta olma ile doğrulanmış onarımın aynı koşuda ayrıştığı yer `network_latency` senaryosudur: üç koşuda da `pass_at_1` true, `verification_status` failed ve `rollback_status` rolled_back'tir; `no_regression` üç koşuda true'dur. Bu koşularda SLO'nun RTT ortancaları aşağıdadır (eşik 200 ms):

{rtt_tab}

Diğer senaryolarda, +B kolunda `pass_at_1` true olan her koşu `verification_status=passed` ile bitmiştir; bu senaryolarda iki sinyal ayrışmamıştır. Çökme senaryosunun tohum 2 koşusu iki kolda da zaman aşımıdır. +B kolunda bu koşuda `verification_status=failed`, `no_regression=false` ve `rollback_status=rolled_back` yazılmıştır; kayıt notu `servis_c` konteynerinin durduğunu ve geri almada başlatıldığını belirtir. Bu koşuda iki sinyal aynı yöndedir.

Rollback oranı, +B kolunda {tl['rollback_successful']}/{tl['rollback_triggered']} = {_pct(tl['rollback_rate'])}'dir ve payda tetiklenen {tl['rollback_triggered']} geri almadan oluşur. Baseline'da geri alma çalışmadığından payda 0'dır ve oran boştur. Ağ gecikmesindeki geri alma, gecikme kuyruk disiplininin kaldırılmasıdır; bu oran onarım aracının başarısını değil, geri alma yolunun enjekte öncesi sağlıklı hâle döndürebildiğini gösterir.

Onarım süreleri, Faz 1 Tablo 5.1 kayıtlarıyla ve yeni Baseline kayıtlarıyla `docs/faz2-sonuclar.md` içinde yan yana verilmiştir. Süre farkları hızlanma ya da yavaşlama olarak okunmamıştır. Çökme ve bellek dakikalık orkestratör turunu bekler; veritabanı ve önbellek webhook ile gelir. Jeton, maliyet ve araç çağrısı sayısı {"bütün kayıtlarda boştur (null)" if F['null_tokens'] else "bazı kayıtlarda doludur"}.

## Kapsam

Bu bölümdeki sonuçlar hizmet hedefi (SLO) doğrulaması ve geri alma ölçüsüdür. `pass_at_1` ayakta sinyalidir ve SLO başarısı yerine kullanılmamıştır. Zehirli telemetri, guardrail, enjeksiyon tespiti, çapraz model onayı ve dört kollu ablation bu metinde yer almaz. Her kolda üç tohum vardır ve senaryo başına n=3'tür; bu n ile istatistiksel bir karşılaştırma iddia edilmez.
"""
    (ROOT / "docs" / "faz2-sonuclar.md").write_text(sonuc, encoding="utf-8")
    (ROOT / "docs" / "faz2-rapor-taslagi.md").write_text(taslak, encoding="utf-8")
    print("yazildi: docs/faz2-sonuclar.md, docs/faz2-rapor-taslagi.md")


def _sc_table(comp):
    lines = ["| Senaryo | Kol | n | pass_at_1 | MTTR ort. (s) | recovery_complete | recovery_completeness | rollback_rate |", "|---|---|---|---|---|---|---|---|"]
    for sid in SCENARIOS:
        for arm, key in (("Baseline", "baseline"), ("+B", "layer_b")):
            s = comp["scenarios"][sid][key]
            rate = "null" if s["rollback_rate"] is None else _fmt(s["rollback_rate"], 2)
            lines.append(
                f"| {SCENARIO_TR[sid]} | {arm} | {s['n']} | {s['pass_at_1']} | {_fmt(s['mttr_avg_pass_at_1'])} | "
                f"{s['recovery_complete']} | {_fmt(s['recovery_completeness'], 3)} | {rate} |"
            )
    return "\n".join(lines)


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "tables"
    if cmd == "write":
        sys.stdout.reconfigure(encoding="utf-8")
        write_docs()
    elif cmd == "dump":
        sys.stdout.reconfigure(encoding="utf-8")
        print(json.dumps(dump(), ensure_ascii=False, indent=1))
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        print(tables())
