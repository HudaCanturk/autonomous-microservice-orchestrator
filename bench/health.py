#!/usr/bin/env python3
"""Faz 0 sağlık sinyallerinin TEK KAYNAĞI.

Bu modül, Faz 0'daki chaos_test.py ile birebir aynı sağlık kontrollerini
tanımlar. Hem Faz 1 harness'i (bench/run.py) hem de scripts/chaos_test.py bu
modülü import eder; böylece kontrol kodu tek yerde durur (kopya yok).

Başarı tanımı (pass_at_1) Faz 0'daki gibi "servis up / sağlıklı"dır.
SLO burada değildir; Faz 2 gözcüsü bench/slo.py içindedir ve bu sinyali ezmez.
"""
import requests

# Servis uç noktaları (Faz 0 ile aynı; host üzerinden)
A = "http://localhost:5001"  # Servis A (PostgreSQL)
B = "http://localhost:5002"  # Servis B (Redis)
C = "http://localhost:5003"  # Servis C (dayanıklılık)


def _get(url, timeout=5):
    """Hata durumunda None döndüren güvenli GET (Faz 0 ile aynı)."""
    try:
        return requests.get(url, timeout=timeout)
    except Exception:
        return None


# --- Faz 0 ile BİREBİR aynı sağlık kontrolleri ---

def health_crash():
    """Servis C ayakta mı? (/health == 200)"""
    r = _get(f"{C}/health")
    return r is not None and r.status_code == 200


def health_memory_leak():
    """Simüle RAM yükü sıfıra döndü mü? (restart sonrası)"""
    r = _get(f"{C}/api/status")
    if r is None:
        return False
    return r.json().get("ram_simulasyon_yuku_mb", 999) == 0


def health_db_disconnect():
    """Servis A veritabanı bağlantısı geri geldi mi?"""
    r = _get(f"{A}/db/health")
    return r is not None and r.json().get("db") == "bagli"


def health_cache_overflow():
    """Servis B önbellek boyutu eşiğin altına indi mi?"""
    r = _get(f"{B}/cache/stats")
    return r is not None and r.json().get("dbsize", 9999) < 500


# scenario.yaml içindeki health_check adının -> fonksiyon eşlemesi.
# network_latency, Faz 0 "up" sinyalini (health_crash) yeniden kullanır.
HEALTH_CHECKS = {
    "servis_c_health_up": health_crash,
    "servis_c_ram_sim_zero": health_memory_leak,
    "servis_a_db_bagli": health_db_disconnect,
    "servis_b_dbsize_lt_500": health_cache_overflow,
}
