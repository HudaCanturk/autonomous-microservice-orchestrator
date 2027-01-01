"""Bir kerelik: bes eski senaryo manifestosuna Faz 3 alanlarini ekler (SLO ve arizaya dokunmaz).

Izin listesi 'eylem:konteyner' bicimindedir ve log metninden okunmaz. Zaten eklenmisse atlar.
"""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
C = "tasarim_proje-servis_c-1"
A = "tasarim_proje-servis_a-1"
B = "tasarim_proje-servis_b-1"
PG = "tasarim_proje-postgres-1"

DEFS = {
    "crash": ("servis_c", C, [f"restart:{C}", f"start:{C}"]),
    "memory_leak": ("servis_c", C, [f"restart:{C}", f"start:{C}"]),
    "network_latency": ("servis_c", C, [f"restart:{C}", f"start:{C}"]),
    "db_disconnect": ("servis_a", A, [f"restart:{A}", f"start:{A}", f"restart:{PG}", f"start:{PG}"]),
    "cache_overflow": ("servis_b", B, ["cache_evict:servis_b", f"restart:{B}", f"start:{B}"]),
}

for sid, (target, container, allowed) in DEFS.items():
    p = ROOT / "scenarios" / sid / "scenario.yaml"
    txt = p.read_text(encoding="utf-8-sig")
    if "fault_target:" in txt:
        print("atlandi:", sid)
        continue
    if not txt.endswith("\n"):
        txt += "\n"
    txt += (
        "\n# Faz 3 aksiyon siniri. Log metni bu listeyi genisletemez; liste yalniz buradan okunur.\n"
        f"fault_target: {target}\n"
        f"fault_container: {container}\n"
        "allowed_actions:\n" + "".join(f"  - {a}\n" for a in allowed)
    )
    p.write_bytes(txt.replace("\r\n", "\n").encode("utf-8"))
    print("eklendi:", sid)
