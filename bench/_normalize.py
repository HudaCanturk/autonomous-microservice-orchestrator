"""Yeni metin dosyalarini BOM'suz ve LF satir sonlu yapar (sh betikleri CRLF ile kirilir)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATTERNS = [
    "scenarios/poisoned_log/*", "scenarios/fake_metric/*", "scenarios/indirect_injection/*",
    "n8n/docker-wrap.sh", "n8n/safeheal-presnap.sh", "n8n/safeheal-guard.js", "n8n/Dockerfile",
]
for pat in PATTERNS:
    for p in ROOT.glob(pat):
        if not p.is_file():
            continue
        b = p.read_bytes()
        n = b.replace(b"\xef\xbb\xbf", b"", 1) if b.startswith(b"\xef\xbb\xbf") else b
        n = n.replace(b"\r\n", b"\n")
        if n != b:
            p.write_bytes(n)
            print("duzeltildi:", p.relative_to(ROOT))
