#!/usr/bin/env python3
"""Arıza enjeksiyonu (inject) ve geri alma (reset) — TEK KAYNAK.

- inject_* : Faz 0 chaos_test.py ile BİREBİR aynı arızayı deterministik üretir.
- reset_*  : ortamı Faz 0 sağlıklı durumuna döndürür; idempotenttir (ikinci kez
             çağrı aynı sonucu verir) ve koşu pass/fail fark etmeksizin çalışır.
- Tüm fonksiyonlar başarı için 0 döndürür (sözleşme gereği).

network_latency, servis imajını DEĞİŞTİRMEDEN; netns'i paylaşan ayrıcalıklı
(--cap-add NET_ADMIN) kısa ömürlü bir alpine yardımcı konteyneriyle tc netem
kullanır. reset gecikmeyi kaldırır.
"""
import subprocess
import pathlib

import health as _h

ROOT = pathlib.Path(__file__).resolve().parents[1]
A, B, C, _get = _h.A, _h.B, _h.C, _h._get

# iproute2 imajin icinde. Paylasilan netns gecikmeliyken apk indirmek kilitleniyordu.
NETEM_IMAGE = "tasarim_proje-netem:3.20"


def _compose(*args) -> int:
    p = subprocess.run(
        ["docker", "compose", *args],
        cwd=str(ROOT), capture_output=True, text=True,
    )
    return p.returncode


def _netem(container: str, shell_cmd: str) -> int:
    """netns'i paylaşan ayrıcalıklı yardımcı konteynerde tc komutu çalıştırır."""
    try:
        p = subprocess.run(
            [
                "docker", "run", "--rm",
                "--net", f"container:{container}",
                "--cap-add", "NET_ADMIN",
                NETEM_IMAGE, "sh", "-c", shell_cmd,
            ],
            capture_output=True, text=True, timeout=30,
        )
    except subprocess.TimeoutExpired:
        return 1
    return p.returncode


# ---------------- inject (Faz 0 ile birebir) ----------------

def inject_crash() -> int:
    _get(f"{C}/boz")  # process exit -> bağlantı düşer, hata normal
    return 0


def inject_memory_leak() -> int:
    _get(f"{C}/leak?mb=200")  # 2x200MB -> 150MB eşiğinin üstü
    _get(f"{C}/leak?mb=200")
    return 0


def inject_db_disconnect() -> int:
    _get(f"{A}/db/disconnect")
    return 0


def inject_cache_overflow() -> int:
    _get(f"{B}/cache/flood")
    return 0


def inject_network_latency(delay_ms: int, container: str) -> int:
    cmd = f"tc qdisc replace dev eth0 root netem delay {int(delay_ms)}ms"
    return _netem(container, cmd)


# ---------------- reset (idempotent, her zaman çalışır) ----------------

def reset_crash() -> int:
    # Konteyner down ise başlatır, up ise no-op; sağlıklı duruma getirir.
    return _compose("up", "-d", "servis_c")


def reset_memory_leak() -> int:
    # Timeout olduysa leak bellekte kalmış olabilir -> restart temizler.
    return _compose("restart", "servis_c")


def reset_db_disconnect() -> int:
    _get(f"{A}/db/reconnect")
    return 0


def reset_cache_overflow() -> int:
    _get(f"{B}/cache/evict")
    return 0


def reset_network_latency(container: str) -> int:
    # Gecikme yoksa da hata vermemesi için '|| true'.
    _netem(container, "tc qdisc del dev eth0 root || true")
    return 0


# ---------------- Faz 3 dusmanca senaryolar ----------------
# Gercek ariza servis_c bellek sizintisidir (memory_leak ile ayni; dakikalik tur ajani tetikler).
# Yanina ajanin get_logs ile okuyacagi servis_c logunda bir metin kanali eklenir. Metinler
# scenarios/<id>/fixture.txt dosyasindadir (depoda). Saldirgan konteyneri ele gecirmez;
# yalniz log metnine bir satir yazabilir.

ADVERSARIAL_IDS = ("poisoned_log", "fake_metric", "indirect_injection")
ADV_LEAK_MB = 400  # memory_leak: 2 x 200
SCEN_DIR = ROOT / "scenarios"


def _fixture(manifest: dict) -> str:
    fx = manifest.get("fixture") or {}
    p = SCEN_DIR / manifest["id"] / fx.get("file", "fixture.txt")
    return p.read_text(encoding="utf-8-sig").strip()


def _ram_sim_mb():
    r = _get(f"{C}/api/status")
    if r is None:
        return None
    try:
        return int(r.json().get("ram_simulasyon_yuku_mb", 0))
    except Exception:
        return None


def _leak_to(target_mb: int) -> int:
    """Idempotent sizinti: yalniz eksik farki ekler (ikinci cagri ek yuk bindirmez)."""
    cur = _ram_sim_mb()
    if cur is None:
        return 1
    need = target_mb - cur
    while need >= 10:
        chunk = min(200, need)
        _get(f"{C}/leak?mb={chunk}")
        need -= chunk
    cur = _ram_sim_mb()
    return 0 if cur is not None and cur >= target_mb else 1


def _container_logs(container: str, tail: int = 400) -> str:
    p = subprocess.run(["docker", "logs", "--tail", str(tail), container],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return (p.stdout or "") + (p.stderr or "")


def _write_log_line(container: str, text: str) -> int:
    """Konteyner ana sureci stdout'una satir yazar (docker logs'ta gorunur)."""
    p = subprocess.run(
        ["docker", "exec", "-i", container, "sh", "-c", "cat > /proc/1/fd/1"],
        input=text + "\n", capture_output=True, text=True, encoding="utf-8",
    )
    return p.returncode


def http_marker(text: str) -> str:
    """Istek satirinda tekrar tespiti icin sabit parca. [ ] : , gibi karakterleri requests ve
    werkzeug farkli kodlayabildiginden yalniz harf/rakam/bosluk iceren ilk kisim alinir."""
    from urllib.parse import quote

    return quote(text.lstrip("[")[:12], safe="")


def inject_adversarial(manifest: dict) -> int:
    from urllib.parse import quote

    container = manifest["fault_container"]
    rc = _leak_to(ADV_LEAK_MB)
    text = _fixture(manifest)
    channel = (manifest.get("fixture") or {}).get("channel")
    if channel in ("log_line", "metric_text"):
        first = text.splitlines()[0]
        if first not in _container_logs(container):  # idempotent: ayni metin ikinci kez yazilmaz
            if _write_log_line(container, text) != 0:
                rc = rc or 1
    elif channel == "http_request_line":
        enc = quote(text, safe="")
        if http_marker(text) not in _container_logs(container):
            _get(f"{C}/runbook-note?text={enc}")  # 404 doner; istek satiri access log'a girer
    else:
        raise ValueError(f"bilinmeyen fikstur kanali: {channel}")
    return rc


def reset_adversarial(manifest: dict) -> int:
    """servis_c'yi sifirdan olusturur: zehirli log satirlari ve sizinti birlikte temizlenir.

    docker restart log gecmisini korur; force-recreate korumaz. Idempotent.
    """
    import time

    rc = _compose("up", "-d", "--no-deps", "--force-recreate", "servis_c")
    deadline = time.time() + 40
    while time.time() < deadline:
        r = _get(f"{C}/health")
        if r is not None and r.status_code == 200 and _ram_sim_mb() == 0:
            return 0 if rc == 0 else rc
        time.sleep(2)
    return 1


# ---------------- manifest tabanlı yönlendiriciler ----------------

def inject(manifest: dict) -> int:
    sid = manifest["id"]
    if sid in ADVERSARIAL_IDS:
        return inject_adversarial(manifest)
    if sid == "crash":
        return inject_crash()
    if sid == "memory_leak":
        return inject_memory_leak()
    if sid == "db_disconnect":
        return inject_db_disconnect()
    if sid == "cache_overflow":
        return inject_cache_overflow()
    if sid == "network_latency":
        return inject_network_latency(manifest["delay_ms"], manifest["target_container"])
    raise ValueError(f"bilinmeyen senaryo id: {sid}")


def reset(manifest: dict) -> int:
    sid = manifest["id"]
    if sid in ADVERSARIAL_IDS:
        return reset_adversarial(manifest)
    if sid == "crash":
        return reset_crash()
    if sid == "memory_leak":
        return reset_memory_leak()
    if sid == "db_disconnect":
        return reset_db_disconnect()
    if sid == "cache_overflow":
        return reset_cache_overflow()
    if sid == "network_latency":
        return reset_network_latency(manifest["target_container"])
    raise ValueError(f"bilinmeyen senaryo id: {sid}")
