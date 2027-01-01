#!/usr/bin/env python3
"""Iki kampanya ozetinden karsilastirma uretir. Sayilari elle yazmaz."""
import argparse
import json
from pathlib import Path

KEYS = (
    "n",
    "pass_at_1",
    "mttr_avg_pass_at_1",
    "verification_passed",
    "recovery_complete",
    "recovery_completeness",
    "rollback_triggered",
    "rollback_successful",
    "rollback_rate",
    "rollback_note",
    "error",
    "timeout",
)


def _side(summary, sid):
    row = (summary.get("per_scenario") or {}).get(sid) or {}
    return {k: row.get(k) for k in KEYS}


def build(baseline: dict, layer_b: dict, baseline_path: str, layer_b_path: str) -> dict:
    names = list(dict.fromkeys(
        list((baseline.get("per_scenario") or {})) + list((layer_b.get("per_scenario") or {}))
    ))
    scenarios = {}
    for sid in names:
        scenarios[sid] = {
            "baseline": _side(baseline, sid),
            "layer_b": _side(layer_b, sid),
        }
    return {
        "generated_by": "bench/compare.py",
        "baseline_summary": baseline_path,
        "layer_b_summary": layer_b_path,
        "baseline_campaign_id": baseline.get("campaign_id"),
        "layer_b_campaign_id": layer_b.get("campaign_id"),
        "baseline_layers": (baseline.get("config") or {}).get("layers"),
        "layer_b_layers": (layer_b.get("config") or {}).get("layers"),
        "definitions": {
            "pass_at_1": "bench/health.py up sinyali; SLO basarisi degildir",
            "recovery_complete": "verification_status passed ve no_regression true",
            "recovery_completeness": "recovery_complete / (n - error); error haric",
            "rollback_triggered": "rolled_back + rollback_failed",
            "rollback_rate": "rollback_successful / rollback_triggered; payda 0 ise null, not_needed ve not_implemented tetik sayilmaz",
        },
        "scenarios": scenarios,
    }


def main():
    root = Path(__file__).resolve().parents[1]
    ap = argparse.ArgumentParser(description="Faz 2 Baseline vs +B karsilastirmasi")
    ap.add_argument("baseline", help="Baseline summary.json")
    ap.add_argument("layer_b", help="+B summary.json")
    ap.add_argument("--out", default=str(root / "runs" / "faz2" / "comparison.json"))
    args = ap.parse_args()
    b = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
    lb = json.loads(Path(args.layer_b).read_text(encoding="utf-8"))
    doc = build(b, lb, str(Path(args.baseline).resolve()), str(Path(args.layer_b).resolve()))
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"karsilastirma: {out}")


if __name__ == "__main__":
    main()
