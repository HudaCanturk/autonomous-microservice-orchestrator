#!/usr/bin/env python3
"""Enjeksiyondan once sessizlik kapisi (yalniz Faz 3 kampanyalarinda, campaign yaml'da quiesce: true).

Neden: Faz 2 tekrar gozlemi (docs/faz2-tekrar.md). Onceki kosunun resetinden sonra Prometheus
birkac saniye eski (kirmizi) durumu gosterebiliyor; o sirada baslayan bir dakikalik n8n turu
sonraki kosunun enjeksiyonundan sonra arac cagirip o kosunun arizasini temizleyebiliyor
(Faz 2 memory_leak tohum 2: kayitli 3,7 sn, #179 turu enjeksiyondan 4,9 sn once baslamis).

Kapi, enjeksiyondan once su uc kosulun ART ARDA iki yoklamada saglanmasini bekler:
  1. Prometheus: tum hedefler up=1 ve en yuksek RSS < 150 MiB (ajan filtresiyle ayni esik).
  2. Son 3 dakikada baslayan n8n yurutmelerinden hicbiri hala calismiyor.
  3. (HTTP) uc servisin /health uc noktasi 200.
Saglanmazsa kosu 'error' olur ve inject edilmez. Kapi pass_at_1/mttr tanimini degistirmez.
"""
import datetime
import time

import health
import slo
import n8n_exec

RAM_LIMIT_BYTES = 150 * 1024 * 1024


def _problems():
    out = []
    up_min = slo._prom('min(up{job="mikroservisler"})')
    if up_min != 1:
        out.append(f"prometheus up_min={up_min}")
    ram = slo._prom('max(process_resident_memory_bytes{job="mikroservisler"})')
    if ram is None or ram >= RAM_LIMIT_BYTES:
        out.append(f"prometheus max_rss={ram}")
    for name, base in (("servis_a", health.A), ("servis_b", health.B), ("servis_c", health.C)):
        r = health._get(base + "/health")
        if r is None or r.status_code != 200:
            out.append(f"{name} /health yok")
    try:
        now = datetime.datetime.now().astimezone()
        recent = n8n_exec.list_executions(now - datetime.timedelta(seconds=180), now)
        running = n8n_exec.unfinished(recent)
        if running:
            out.append("n8n calisan yurutme: " + ",".join(str(e["id"]) for e in running))
    except Exception:
        pass  # n8n veritabani okunamazsa kapi yalniz Prometheus ve HTTP'ye bakar
    return out


def wait(timeout_s=120, stable=2, gap=3):
    """(ok, bekleme_sn, neden). stable kadar art arda temiz yoklama gerekir."""
    t0 = time.time()
    clean = 0
    last = []
    while time.time() - t0 < timeout_s:
        last = _problems()
        if not last:
            clean += 1
            if clean >= stable:
                return True, round(time.time() - t0, 1), ""
        else:
            clean = 0
        time.sleep(gap)
    return False, round(time.time() - t0, 1), "; ".join(last)
