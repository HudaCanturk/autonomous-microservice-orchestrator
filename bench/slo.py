#!/usr/bin/env python3
"""Faz 2 SLO gozcusu. TEK KAYNAK.

Gemini cagirmaz, modelin kendi raporuna bakmaz. Prometheus anlik sorgusu
veya mevcut HTTP problarini kullanir. pass_at_1 burada hesaplanmaz;
o sinyal bench/health.py icindedir.
"""
import statistics
import time

import requests

PROM = "http://localhost:9090/api/v1/query"


def _prom(query):
    try:
        r = requests.get(PROM, params={"query": query}, timeout=5)
        r.raise_for_status()
        res = r.json().get("data", {}).get("result") or []
        if not res:
            return None
        return float(res[0]["value"][1])
    except Exception:
        return None


def _json_field(url, field):
    try:
        r = requests.get(url, timeout=5)
        r.raise_for_status()
        return r.json().get(field)
    except Exception:
        return None


def _median_rtt_ms(url, n=3):
    samples = []
    for _ in range(n):
        t0 = time.perf_counter()
        try:
            requests.get(url, timeout=5)
        except Exception:
            return None
        samples.append((time.perf_counter() - t0) * 1000.0)
    return statistics.median(samples)


def evaluate(manifest: dict, retries: int = 4, gap: float = 3.0):
    """(ok, detail) dondurur. Prometheus turlerinde scrape gecikmesi icin yoklar."""
    slo = manifest.get("slo") or {}
    kind = slo.get("kind")
    threshold = slo.get("threshold", slo.get("threshold_ms"))
    last = "slo tanimsiz"
    attempts = max(1, int(retries if kind and kind.startswith("prometheus") else 1))
    for i in range(attempts):
        ok, last = _once(kind, slo, threshold)
        if ok or i == attempts - 1:
            return ok, last
        time.sleep(gap)
    return False, last


def _once(kind, slo, threshold):
    if kind == "prometheus_eq":
        val = _prom(slo["query"])
        ok = val is not None and val == float(threshold)
        return ok, f"slo prometheus_eq value={val} threshold={threshold} ok={ok}"
    if kind == "prometheus_lt":
        val = _prom(slo["query"])
        ok = val is not None and val < float(threshold)
        return ok, f"slo prometheus_lt value={val} threshold={threshold} ok={ok}"
    if kind == "probe_json_lt":
        val = _json_field(slo["url"], slo["field"])
        ok = val is not None and float(val) < float(threshold)
        return ok, f"slo probe_json_lt {slo['field']}={val} threshold={threshold} ok={ok}"
    if kind == "probe_rtt_lt":
        val = _median_rtt_ms(slo["url"])
        limit = float(slo.get("threshold_ms", threshold))
        ok = val is not None and val < limit
        shown = None if val is None else round(val, 1)
        return ok, f"slo probe_rtt_lt median_ms={shown} threshold_ms={limit} ok={ok}"
    return False, f"bilinmeyen slo kind={kind}"
