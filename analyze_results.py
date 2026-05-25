#!/usr/bin/env python3

import json
import os
import sys

try:
    import matplotlib.patches as mpatches
    import matplotlib.pyplot as plt
    import numpy as np
except ImportError:
    print("Установите: pip install matplotlib numpy")
    sys.exit(1)

RESULTS_DIR = "./results"
OUTPUT_DIR = "./results/charts"
os.makedirs(OUTPUT_DIR, exist_ok=True)

STAGES = [
    ("baseline", "Baseline\n(без защиты)"),
    ("waf_detection", "WAF Detection\n(CRS L1)"),
    ("waf_blocking", "WAF Blocking\n(CRS L3)"),
    ("full_protection", "WAF L3 +\nVal + RL"),
]
COLORS = {
    "baseline": "#1D9E75",
    "waf_detection": "#EF9F27",
    "waf_blocking": "#D85A30",
    "full_protection": "#993C1D",
}
DEMO = {
    "baseline": {
        "p50_latency_ms": 12,
        "p95_latency_ms": 31,
        "p99_latency_ms": 47,
        "rps": 1847,
        "error_rate_pct": 0.0,
    },
    "waf_detection": {
        "p50_latency_ms": 18,
        "p95_latency_ms": 48,
        "p99_latency_ms": 73,
        "rps": 1542,
        "error_rate_pct": 0.0,
    },
    "waf_blocking": {
        "p50_latency_ms": 29,
        "p95_latency_ms": 78,
        "p99_latency_ms": 118,
        "rps": 1203,
        "error_rate_pct": 0.8,
    },
    "full_protection": {
        "p50_latency_ms": 41,
        "p95_latency_ms": 109,
        "p99_latency_ms": 167,
        "rps": 987,
        "error_rate_pct": 1.2,
    },
}

plt.rcParams["axes.spines.top"] = False
plt.rcParams["axes.spines.right"] = False


def load_results():
    data, is_demo = {}, {}
    for key, _ in STAGES:
        path = os.path.join(RESULTS_DIR, f"summary_{key}.json")
        if os.path.exists(path):
            with open(path) as f:
                d = json.load(f)
            # если P50 или P99 = 0 — подставляем из avg как fallback
            if d.get("p50_latency_ms", 0) == 0:
                d["p50_latency_ms"] = d.get("avg_latency_ms", 1)
            if d.get("p99_latency_ms", 0) == 0:
                d["p99_latency_ms"] = d.get(
                    "max_latency_ms", d.get("p95_latency_ms", 1)
                )
            data[key] = d
            is_demo[key] = False
            print(
                f"  ✓ {key}  (P50={d['p50_latency_ms']}мс  P99={d['p99_latency_ms']}мс  RPS={d['rps']})"
            )
        else:
            data[key] = DEMO[key].copy()
            is_demo[key] = True
            print(f"  ○ {key}  — нет файла, используются демо-данные")
    return data, is_demo


def plot_latency(data, is_demo):
    fig, ax = plt.subplots(figsize=(10, 5))
    fig.suptitle(
        "Рисунок 4.1 — Время ответа сервера по конфигурациям (P50 / P95 / P99, мс)",
        fontsize=12,
        fontweight="bold",
    )
    keys = [k for k, _ in STAGES]
    labels = [l for _, l in STAGES]
    x, w = np.arange(len(keys)), 0.25

    p50 = [data[k]["p50_latency_ms"] for k in keys]
    p95 = [data[k]["p95_latency_ms"] for k in keys]
    p99 = [data[k]["p99_latency_ms"] for k in keys]

    b1 = ax.bar(x - w, p50, w, label="P50 (медиана)", color="#185FA5", alpha=0.9)
    b2 = ax.bar(x, p95, w, label="P95", color="#378ADD", alpha=0.9)
    b3 = ax.bar(
        x + w,
        p99,
        w,
        label="P99",
        color="#B5D4F4",
        alpha=0.9,
        edgecolor="#185FA5",
        linewidth=0.8,
    )

    for bars in [b1, b2, b3]:
        for bar in bars:
            h = bar.get_height()
            ax.annotate(
                f"{int(h)}",
                xy=(bar.get_x() + bar.get_width() / 2, h),
                xytext=(0, 3),
                textcoords="offset points",
                ha="center",
                va="bottom",
                fontsize=9,
            )

    # пометить демо-данные звёздочкой
    for i, k in enumerate(keys):
        if is_demo[k]:
            ax.text(
                x[i],
                max(p99[i], p95[i], p50[i]) + 5,
                "*демо",
                ha="center",
                fontsize=8,
                color="gray",
            )

    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=10)
    ax.set_ylabel("Задержка (мс)")
    ax.set_ylim(0, max(p99) * 1.35)
    ax.legend(loc="upper left", framealpha=0.7)
    ax.yaxis.grid(True, linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)
    plt.tight_layout()
    path = f"{OUTPUT_DIR}/fig4_1_latency.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  → {path}")


def plot_rps(data, is_demo):
    fig, ax = plt.subplots(figsize=(9, 5))
    fig.suptitle(
        "Рисунок 4.2 — Пропускная способность (RPS) по конфигурациям",
        fontsize=12,
        fontweight="bold",
    )
    keys = [k for k, _ in STAGES]
    labels = [l for _, l in STAGES]
    rps = [data[k]["rps"] for k in keys]
    colors = [COLORS[k] for k in keys]
    base = rps[0]

    bars = ax.bar(labels, rps, color=colors, alpha=0.9, width=0.5)
    for bar, val, key in zip(bars, rps, keys):
        pct = (val - base) / base * 100 if base else 0
        lbl = f"{val:.0f} rps" + (f"\n({pct:+.1f}%)" if key != "baseline" else "")
        ax.annotate(
            lbl,
            xy=(bar.get_x() + bar.get_width() / 2, val),
            xytext=(0, 5),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=9,
        )

    ax.axhline(
        y=base,
        color="gray",
        linestyle="--",
        linewidth=1,
        alpha=0.6,
        label=f"Baseline: {base:.0f} rps",
    )
    ax.set_ylabel("Запросов в секунду (RPS)")
    ax.set_ylim(0, base * 1.4)
    ax.legend(loc="upper right", framealpha=0.7)
    ax.yaxis.grid(True, linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)
    plt.tight_layout()
    path = f"{OUTPUT_DIR}/fig4_2_rps.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  → {path}")


def plot_errors(data, is_demo):
    fig, ax = plt.subplots(figsize=(8, 4))
    fig.suptitle(
        "Рисунок 4.3 — Процент ошибок по конфигурациям (%)",
        fontsize=12,
        fontweight="bold",
    )
    keys = [k for k, _ in STAGES]
    labels = [l for _, l in STAGES]
    errors = [data[k]["error_rate_pct"] for k in keys]
    colors = ["#1D9E75" if e == 0 else "#D85A30" for e in errors]

    bars = ax.bar(labels, errors, color=colors, alpha=0.9, width=0.5)
    for bar, val in zip(bars, errors):
        ax.annotate(
            f"{val:.2f}%",
            xy=(bar.get_x() + bar.get_width() / 2, max(val, 0.005)),
            xytext=(0, 4),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=10,
            fontweight="bold",
        )

    top = max(errors) if max(errors) > 0 else 1
    ax.set_ylim(0, top * 2.8)
    ax.set_ylabel("Процент ошибок (%)")
    ax.yaxis.grid(True, linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)
    ok_p = mpatches.Patch(color="#1D9E75", label="Нет ошибок")
    err_p = mpatches.Patch(color="#D85A30", label="Ложные срабатывания WAF")
    ax.legend(handles=[ok_p, err_p], loc="upper left", framealpha=0.7)
    plt.tight_layout()
    path = f"{OUTPUT_DIR}/fig4_3_errors.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  → {path}")


def plot_normalized(data, is_demo):
    fig, ax = plt.subplots(figsize=(9, 5))
    fig.suptitle(
        "Рисунок 4.4 — Нормализованное сравнение: P99 Latency и RPS\n(Baseline = 100%)",
        fontsize=12,
        fontweight="bold",
    )
    keys = [k for k, _ in STAGES]
    labels = [l for _, l in STAGES]
    x = np.arange(len(keys))

    base_p99 = data["baseline"]["p99_latency_ms"] or 1
    base_rps = data["baseline"]["rps"] or 1

    norm_p99 = [data[k]["p99_latency_ms"] / base_p99 * 100 for k in keys]
    norm_rps = [data[k]["rps"] / base_rps * 100 for k in keys]

    ax.plot(
        x,
        norm_p99,
        "o-",
        color="#185FA5",
        linewidth=2.5,
        markersize=8,
        label="P99 latency (% от Baseline)",
        zorder=3,
    )
    ax.plot(
        x,
        norm_rps,
        "s--",
        color="#0F6E56",
        linewidth=2.5,
        markersize=8,
        label="RPS (% от Baseline)",
        zorder=3,
    )
    ax.fill_between(x, norm_p99, 100, alpha=0.07, color="#185FA5")
    ax.fill_between(x, norm_rps, 100, alpha=0.07, color="#0F6E56")

    for i, (p, r) in enumerate(zip(norm_p99, norm_rps)):
        ax.annotate(
            f"{p:.0f}%",
            (x[i], p),
            xytext=(6, 4),
            textcoords="offset points",
            fontsize=9,
            color="#185FA5",
        )
        ax.annotate(
            f"{r:.0f}%",
            (x[i], r),
            xytext=(6, -14),
            textcoords="offset points",
            fontsize=9,
            color="#0F6E56",
        )

    ax.axhline(y=100, color="gray", linestyle=":", linewidth=1, alpha=0.5)
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=10)
    ax.set_ylabel("% от базового показателя")
    ax.set_ylim(40, max(norm_p99) * 1.25)
    ax.legend(loc="upper left", framealpha=0.7)
    ax.yaxis.grid(True, linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)
    plt.tight_layout()
    path = f"{OUTPUT_DIR}/fig4_4_normalized.png"
    plt.savefig(path, dpi=150, bbox_inches="tight")
    plt.close()
    print(f"  → {path}")


def print_table(data, is_demo):
    print("\n" + "═" * 72)
    print("  СВОДНАЯ ТАБЛИЦА РЕЗУЛЬТАТОВ ЭКСПЕРИМЕНТА")
    print("═" * 72)
    print(
        f"{'Конфигурация':<26} {'P50':>8} {'P95':>8} {'P99':>8} {'RPS':>8} {'Ошибки':>8}  Источник"
    )
    print("─" * 72)
    base = data["baseline"]
    for key, name in STAGES:
        d = data[key]
        p50 = d["p50_latency_ms"]
        p95 = d["p95_latency_ms"]
        p99 = d["p99_latency_ms"]
        rps = d["rps"]
        err = d["error_rate_pct"]
        base_p99 = base["p99_latency_ms"] or 1
        base_rps = base["rps"] or 1
        if key == "baseline":
            delta = "— эталон"
        else:
            delta = f"RPS {(rps-base_rps)/base_rps*100:+.0f}%  P99 {(p99-base_p99)/base_p99*100:+.0f}%"
        src = "демо*" if is_demo[key] else "реал"
        label = name.replace("\n", " ")
        print(
            f"{label:<26} {p50:>5}мс  {p95:>5}мс  {p99:>5}мс  {rps:>7.0f}  {err:>5.2f}%  [{src}]  {delta}"
        )
    print("═" * 72)
    if any(is_demo.values()):
        print("  * демо-данные используются для этапов, которые ещё не запускались")


if __name__ == "__main__":
    print("\nЗагрузка результатов...")
    data, is_demo = load_results()
    print_table(data, is_demo)
    print("\nПостроение графиков...")
    plot_latency(data, is_demo)
    plot_rps(data, is_demo)
    plot_errors(data, is_demo)
    plot_normalized(data, is_demo)
    print(f"\nГотово! Графики: {OUTPUT_DIR}/")
