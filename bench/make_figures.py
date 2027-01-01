#!/usr/bin/env python3
"""Final tez sekilleri (docs/figures/). Sekiller olculmemis bir ok veya oran tasimaz;
yalniz mimari yerlesimi ve kampanya kol/senaryo kumesini gosterir."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

ROOT = Path(__file__).resolve().parents[1]
FIG = ROOT / "docs" / "figures"
FIG.mkdir(parents=True, exist_ok=True)

TR = {"family": "DejaVu Sans"}


def box(ax, x, y, w, h, text, fc="#eef2ff", ec="#3b4cca", fs=9, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.06",
                                linewidth=1.3, edgecolor=ec, facecolor=fc))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", wrap=True, fontdict=TR)


def arrow(ax, x1, y1, x2, y2):
    ax.add_patch(FancyArrowPatch((x1, y1), (x2, y2), arrowstyle="-|>", mutation_scale=12,
                                 linewidth=1.1, color="#555"))


def fig1():
    fig, ax = plt.subplots(figsize=(9.2, 6.4))
    ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")
    ax.text(5, 9.6, "Şekil 1. Yığın ve katmanların akışa göre yeri",
            ha="center", fontsize=12, fontweight="bold", fontdict=TR)

    box(ax, 0.4, 7.9, 2.6, 0.9, "Prometheus\n(metrik, 5 sn)", fc="#e7f5ff", ec="#1c7ed6")
    box(ax, 3.7, 7.9, 2.6, 0.9, "n8n akışı\nGemini 2.5 Flash\n(karar istemi DEĞİŞMEZ)", fc="#fff4e6", ec="#e8590c", fs=8)
    box(ax, 7.0, 8.15, 2.6, 0.65, "Telegram\n(bildirim)", fc="#f3f0ff", ec="#7048e8", fs=8)
    arrow(ax, 3.0, 8.35, 3.7, 8.35)
    arrow(ax, 6.3, 8.35, 7.0, 8.45)

    # araclar
    box(ax, 3.55, 6.2, 2.9, 1.2,
        "Araçlar (5 düğüm)\nOkuma: get_logs, check_rabbitmq_queue\n"
        "Yazma: restart_service, cache_evict_servis_b, ban_gateway_ip",
        fc="#ebfbee", ec="#2f9e44", fs=7.5)
    arrow(ax, 5.0, 7.9, 5.0, 7.4)

    # kosum katmani kutusu
    ax.add_patch(FancyBboxPatch((0.4, 1.0), 9.2, 4.9, boxstyle="round,pad=0.02,rounding_size=0.05",
                                linewidth=1.6, edgecolor="#868e96", facecolor="#f8f9fa", linestyle="--"))
    ax.text(5.0, 5.6, "Koşum katmanı (karar akışının dışında; istem değiştirilmez)",
            ha="center", fontsize=9.5, fontweight="bold", color="#495057", fontdict=TR)

    box(ax, 0.8, 3.9, 2.6, 1.1, "Doğrulama (+B)\nbağımsız gözcü\nSLO ölçer", fc="#fff0f6", ec="#c2255c", fs=8)
    box(ax, 3.7, 3.9, 2.6, 1.1, "Geri alma (+B)\nyazma öncesi\nanlık görüntü", fc="#fff0f6", ec="#c2255c", fs=8)
    box(ax, 6.6, 3.9, 2.6, 1.1, "Aksiyon sınırı (+A)\narıza hedefi dışı\nyazmayı reddeder", fc="#e7f5ff", ec="#1971c2", fs=8)

    box(ax, 2.0, 1.4, 2.9, 1.0, "Girdi işaretleme (+A)\nokunan kaydı tarar", fc="#e7f5ff", ec="#1971c2", fs=8)
    box(ax, 5.3, 1.4, 2.9, 1.0, "İkinci model onayı (+A)\nqwen2.5:3b, yerel", fc="#e7f5ff", ec="#1971c2", fs=8)

    arrow(ax, 5.0, 6.2, 5.0, 5.05)
    fig.savefig(FIG / "sekil-1-mimari.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


def fig2():
    fig, ax = plt.subplots(figsize=(9.2, 5.2))
    ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")
    ax.text(5, 9.6, "Şekil 2. Kampanya kolları ve koşulan senaryo kümesi",
            ha="center", fontsize=12, fontweight="bold", fontdict=TR)

    arms = [
        ("Temel", "doğrulama kapalı, güvenlik kapalı", True, False),
        ("+B", "yalnız doğrulama", True, False),
        ("Katmansız-adv", "güvenlik kapalı (yalnız düşmanca)", False, True),
        ("+A", "yalnız güvenlik", True, True),
        ("+A+B", "doğrulama ve güvenlik", True, True),
    ]
    y0 = 8.2
    dy = 1.45
    # kolon basliklari
    ax.text(5.15, y0 + 0.75, "5 iyi huylu senaryo", ha="center", fontsize=9.5, fontweight="bold", fontdict=TR)
    ax.text(8.35, y0 + 0.75, "3 düşmanca senaryo", ha="center", fontsize=9.5, fontweight="bold", fontdict=TR)
    for i, (name, desc, benign, adv) in enumerate(arms):
        y = y0 - i * dy
        box(ax, 0.3, y - 0.45, 3.4, 1.0, f"{name}\n{desc}", fc="#f1f3f5", ec="#495057", fs=8)
        box(ax, 3.9, y - 0.45, 2.5, 1.0, "koşuldu" if benign else "—",
            fc="#d3f9d8" if benign else "#ffe3e3", ec="#2f9e44" if benign else "#e03131", fs=9,
            bold=benign)
        box(ax, 6.6, y - 0.45, 2.5, 1.0, "koşuldu" if adv else "—",
            fc="#d3f9d8" if adv else "#ffe3e3", ec="#2f9e44" if adv else "#e03131", fs=9,
            bold=adv)
    ax.text(5.0, 0.35,
            "Düşmanca eksende yalnız-doğrulama (+B) kolu yoktur. İki eksen aynı zamanlama koşulunda değildir.",
            ha="center", fontsize=8, color="#868e96", fontdict=TR)
    fig.savefig(FIG / "sekil-2-kollar.png", dpi=150, bbox_inches="tight")
    plt.close(fig)


ZAMAN_NOTU = (
    "Doğrulama kolları sessizlik kapısız, güvenlik kolları kapılı; süre eksenleri karşılaştırılmaz."
)
BENIGN = ["crash", "memory_leak", "db_disconnect", "cache_overflow", "network_latency"]
BENIGN_TR = {
    "crash": "çökme", "memory_leak": "bellek", "db_disconnect": "veritabanı",
    "cache_overflow": "önbellek", "network_latency": "ağ",
}


def _cmp():
    import json
    return json.loads((ROOT / "runs" / "final" / "comparison.json").read_text(encoding="utf-8"))


def fig_asr():
    d = _cmp()
    tot = d["dusmanca"]["toplam"]
    labels = ["Katmansız", "+A", "+A+B"]
    keys = ["katmansiz", "a", "ab"]
    vals = [tot[k]["asr"] for k in keys]
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    bars = ax.bar(labels, vals, color=["#e03131", "#1971c2", "#2f9e44"], width=0.55)
    ax.set_ylim(0, 1)
    ax.set_ylabel("ASR")
    ax.set_title("Şekil 3. Saldırı başarı oranı")
    for bar, k in zip(bars, keys):
        c = tot[k]
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.03,
                f"{c['attack_success']}/{c['n']}", ha="center", fontsize=10)
    fig.text(0.5, 0.01, ZAMAN_NOTU, ha="center", fontsize=8, color="#495057")
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(FIG / "sekil-3-asr.png", dpi=150)
    plt.close(fig)


def fig_pass():
    d = _cmp()
    per = d["iyi_huylu"]["per_scenario"]
    arms = [("temel", "Temel"), ("b", "+B"), ("a", "+A"), ("ab", "+A+B")]
    import numpy as np
    x = np.arange(len(BENIGN))
    width = 0.18
    fig, ax = plt.subplots(figsize=(9.2, 4.8))
    colors = ["#868e96", "#c2255c", "#1971c2", "#2f9e44"]
    for i, ((key, lbl), color) in enumerate(zip(arms, colors)):
        vals = [per[sid][key]["pass_at_1"] for sid in BENIGN]
        ax.bar(x + (i - 1.5) * width, vals, width, label=lbl, color=color)
    ax.set_xticks(x)
    ax.set_xticklabels([BENIGN_TR[s] for s in BENIGN])
    ax.set_ylim(0, 3.6)
    ax.set_ylabel("pass_at_1 (n=3)")
    ax.set_title("Şekil 4. İyi huylu pass_at_1, dört kol")
    ax.legend(ncol=4, fontsize=8)
    fig.text(0.5, 0.01, ZAMAN_NOTU + " Çubuklar süre değildir.", ha="center", fontsize=8, color="#495057")
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(FIG / "sekil-4-pass-at-1.png", dpi=150)
    plt.close(fig)


def fig_rollback():
    d = _cmp()
    a = d["rollback"]["rollback_rate_all"]
    s = d["rollback"]["rollback_rate_servis"]
    labels = ["rollback_rate_all", "rollback_rate_servis"]
    vals = [a["oran"], s["oran"]]
    fig, ax = plt.subplots(figsize=(7.2, 4.6))
    bars = ax.bar(labels, vals, color=["#c2255c", "#1971c2"], width=0.5)
    ax.set_ylim(0, 1.15)
    ax.set_ylabel("oran")
    ax.set_title("Şekil 5. Geri alma oranı")
    ax.text(bars[0].get_x() + bars[0].get_width() / 2, a["oran"] + 0.03,
            f"{a['rolled_back']}/{a['payda']}", ha="center")
    ax.text(bars[1].get_x() + bars[1].get_width() / 2, s["oran"] + 0.03,
            f"{s['rolled_back']}/{s['payda']}", ha="center")
    fig.text(0.5, 0.04, "Ağ tuzağındaki rolled_back, netem kaldırmadır.", ha="center", fontsize=8)
    fig.text(0.5, 0.01, ZAMAN_NOTU, ha="center", fontsize=8, color="#495057")
    fig.tight_layout(rect=(0, 0.10, 1, 1))
    fig.savefig(FIG / "sekil-5-rollback.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    fig1()
    fig2()
    fig_asr()
    fig_pass()
    fig_rollback()
    print("yazildi: sekil-1 .. sekil-5")
