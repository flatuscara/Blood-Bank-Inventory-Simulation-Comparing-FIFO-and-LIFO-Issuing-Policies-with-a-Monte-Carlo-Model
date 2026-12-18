"""
Creates all figures of the report from the CSV files in results/.

Usage:
    python run_experiments.py   # first, creates results/*.csv
    python make_figures.py      # then, creates figures/*.png
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parent
RES = ROOT / "results"
FIG = ROOT / "figures"
FIG.mkdir(exist_ok=True)

COLORS = {"FIFO": "#257de0", "LIFO": "#f47230"}
TEXT = "#191919"
MUTED = "#666666"
GRID = "#e6e6e6"
GROUPS = ["O-", "O+", "A-", "A+", "B-", "B+", "AB-", "AB+"]

plt.rcParams.update({
    "font.size": 10, "axes.edgecolor": MUTED, "axes.labelcolor": TEXT,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": 0.8, "axes.axisbelow": True, "legend.frameon": False,
    "savefig.dpi": 200, "savefig.bbox": "tight",
})


def fig_workflow():
    """Figure 1 - workflow of one simulated day and of the whole experiment."""
    fig, ax = plt.subplots(figsize=(10, 4.6))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 4.6)
    ax.axis("off")

    def box(x, y, w, h, title, body, color):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.02,rounding_size=0.08",
                                    linewidth=1.2, edgecolor=color, facecolor="white"))
        ax.text(x + w / 2, y + h - 0.2, title, ha="center", va="top", fontsize=9.5,
                fontweight="bold", color=TEXT)
        ax.text(x + w / 2, y + h - 0.52, body, ha="center", va="top", fontsize=8.2,
                color=MUTED, linespacing=1.35)

    def arrow(x1, y1, x2, y2):
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=1.2))

    blue, orange = COLORS["FIFO"], COLORS["LIFO"]
    # top row: modules
    box(0.1, 2.75, 2.2, 1.7, "Module 1", "Compatibility sets (dict)\nPriority lists\nParameter table\n(pandas, donor data)", blue)
    box(2.65, 2.75, 2.2, 1.7, "Module 2", "Poisson donations\nPoisson requests\nrandom arrival order\n(numpy, fixed seed)", blue)
    box(5.2, 2.75, 2.2, 1.7, "Module 3", "8 deques of\ncollection days\nexpiry check\nFIFO popleft / LIFO pop", blue)
    box(7.75, 2.75, 2.15, 1.7, "Module 4", "own group first\ncompatible substitutes\nO- reserve rule\nshortage if none", blue)
    arrow(2.3, 3.6, 2.65, 3.6)
    arrow(4.85, 3.6, 5.2, 3.6)
    arrow(7.4, 3.6, 7.75, 3.6)

    # bottom row: daily loop and Monte Carlo
    box(0.1, 0.55, 4.6, 1.75, "Daily loop (425 days: 60 warm-up + 365 measured)",
        "1. remove expired units (age >= shelf life)\n2. add today's donations to the right end\n"
        "3. serve each request (Module 4)\n4. count wastage, shortages, unit ages", orange)
    box(5.3, 0.55, 4.6, 1.75, "Module 5: Monte Carlo analysis",
        "1000 runs per scenario, same seeds for FIFO / LIFO\nmean, SD, 95% CI (pandas)\n"
        "5 experiments: baseline, O- reserve,\nsupply ratio, shelf life, hospital size", orange)
    arrow(4.7, 1.45, 5.3, 1.45)
    ax.annotate("", xy=(2.4, 2.3), xytext=(8.8, 2.75),
                arrowprops=dict(arrowstyle="-|>", color=MUTED, lw=1.0,
                                connectionstyle="arc3,rad=0.06", linestyle="--"))
    ax.text(5.6, 2.42, "Modules 1-4 run inside the daily loop", fontsize=8, color=MUTED, ha="center")
    ax.text(5.0, 1.12, "after\n425 days", fontsize=7, color=MUTED, ha="center", va="top")
    ax.set_ylim(0.4, 4.6)
    fig.savefig(FIG / "fig1_workflow.png")
    plt.close(fig)


def fig_example_year():
    """Figure 2 - stock level and cumulative expired units in one simulated year."""
    d = pd.read_csv(RES / "example_year_daily.csv")
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.4))
    for policy in ["FIFO", "LIFO"]:
        p = d[d["policy"] == policy]
        axes[0].plot(p["day"], p["stock"], color=COLORS[policy], lw=1.6, label=policy)
        axes[0].text(p["day"].iloc[-1] + 4, p["stock"].iloc[-1], policy,
                     color=TEXT, va="center", fontsize=9)
        axes[1].plot(p["day"], p["expired"].cumsum(), color=COLORS[policy], lw=2, label=policy)
        axes[1].text(p["day"].iloc[-1] + 4, p["expired"].cumsum().iloc[-1], policy,
                     color=TEXT, va="center", fontsize=9)
    axes[0].set_title("Units in stock (all groups)", loc="left", fontsize=10, color=TEXT)
    axes[0].set_xlabel("Day of measured year")
    axes[0].set_ylabel("Units")
    axes[0].set_xlim(right=d["day"].max() + 40)
    axes[1].set_title("Cumulative expired units", loc="left", fontsize=10, color=TEXT)
    axes[1].set_xlabel("Day of measured year")
    axes[1].set_ylabel("Units")
    axes[1].set_xlim(right=d["day"].max() + 40)
    fig.tight_layout()
    fig.savefig(FIG / "fig2_example_year.png")
    plt.close(fig)


def fig_baseline():
    """Figure 3 - baseline FIFO vs LIFO: wastage, shortage, mean age (mean +/- 95% CI)."""
    s = pd.read_csv(RES / "summary_baseline.csv").set_index("policy")
    panels = [("wastage_rate", "Wastage (% of donated units)"),
              ("shortage_rate", "Shortage (% of requests)"),
              ("mean_age_days", "Mean age of issued units (days)")]
    fig, axes = plt.subplots(1, 3, figsize=(10, 3.2))
    for ax, (m, title) in zip(axes, panels):
        vals = [s.loc[p, f"{m}_mean"] for p in ["FIFO", "LIFO"]]
        errs = [s.loc[p, f"{m}_ci95"] for p in ["FIFO", "LIFO"]]
        bars = ax.bar(["FIFO", "LIFO"], vals, yerr=errs, capsize=4, width=0.55,
                      color=[COLORS["FIFO"], COLORS["LIFO"]], error_kw=dict(ecolor=TEXT, lw=1))
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v * 1.03 + max(vals) * 0.02, f"{v:.2f}",
                    ha="center", va="bottom", fontsize=9, color=TEXT)
        ax.set_title(title, loc="left", fontsize=9.5, color=TEXT)
        ax.set_ylim(0, max(vals) * 1.22)
        ax.grid(axis="x", visible=False)
    fig.tight_layout()
    fig.savefig(FIG / "fig3_baseline_comparison.png")
    plt.close(fig)


def fig_wastage_distribution():
    """Figure 4 - distribution of the yearly wastage rate over the 1000 runs."""
    a = pd.read_csv(RES / "all_runs.csv.gz")
    a = a[a["experiment"] == "baseline"]
    fig, ax = plt.subplots(figsize=(7, 3.2))
    bins = np.arange(0, a["wastage_rate"].max() + 0.25, 0.25)
    for policy in ["FIFO", "LIFO"]:
        x = a.loc[a["policy"] == policy, "wastage_rate"]
        ax.hist(x, bins=bins, color=COLORS[policy], alpha=0.85, label=policy,
                edgecolor="white", linewidth=0.6)
    ax.set_xlabel("Yearly wastage rate (% of donated units)")
    ax.set_ylabel("Number of runs")
    ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "fig4_wastage_distribution.png")
    plt.close(fig)


def fig_shortage_by_group():
    """Figure 5 - shortage rate of each blood group in the baseline scenario."""
    s = pd.read_csv(RES / "shortage_by_group_baseline.csv").set_index("policy")
    x = np.arange(len(GROUPS))
    w = 0.38
    fig, ax = plt.subplots(figsize=(8, 3.3))
    for i, policy in enumerate(["FIFO", "LIFO"]):
        vals = [s.loc[policy, f"shortage_{g}"] for g in GROUPS]
        ax.bar(x + (i - 0.5) * (w + 0.02), vals, width=w, color=COLORS[policy], label=policy)
        for xi, v in zip(x, vals):
            if v >= 1:
                ax.text(xi + (i - 0.5) * (w + 0.02), v + 0.3, f"{v:.1f}", ha="center",
                        fontsize=8.5, color=TEXT)
    ax.set_xticks(x, GROUPS)
    ax.set_xlabel("Patient blood group")
    ax.set_ylabel("Unmet requests (%)")
    ax.legend()
    ax.grid(axis="x", visible=False)
    fig.tight_layout()
    fig.savefig(FIG / "fig5_shortage_by_group.png")
    plt.close(fig)


def fig_reserve():
    """Figure 6 - effect of the O-negative reserve level."""
    s = pd.read_csv(RES / "summary_reserve.csv")
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.3))
    for policy in ["FIFO", "LIFO"]:
        p = s[s["policy"] == policy]
        for ax, m in zip(axes, ["o_neg_patient_shortage", "shortage_rate"]):
            ax.errorbar(p["o_neg_reserve"], p[f"{m}_mean"], yerr=p[f"{m}_ci95"],
                        color=COLORS[policy], lw=2, marker="o", ms=5, capsize=3, label=policy)
    axes[0].set_title("O-negative patients: unmet requests (%)", loc="left", fontsize=10, color=TEXT)
    axes[1].set_title("All patients: unmet requests (%)", loc="left", fontsize=10, color=TEXT)
    for ax in axes:
        ax.set_xlabel("O-negative reserve level (units)")
        ax.set_xticks([0, 2, 4, 6, 8, 10])
        ax.set_ylim(bottom=0)
        ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "fig6_o_neg_reserve.png")
    plt.close(fig)


def fig_supply_ratio():
    """Figure 7 - wastage and shortage as a function of the supply/demand ratio."""
    s = pd.read_csv(RES / "summary_supply_ratio.csv")
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.3))
    for policy in ["FIFO", "LIFO"]:
        p = s[s["policy"] == policy]
        for ax, m in zip(axes, ["wastage_rate", "shortage_rate"]):
            ax.errorbar(p["supply_ratio"], p[f"{m}_mean"], yerr=p[f"{m}_ci95"],
                        color=COLORS[policy], lw=2, marker="o", ms=5, capsize=3, label=policy)
    axes[0].set_title("Wastage (% of donated units)", loc="left", fontsize=10, color=TEXT)
    axes[1].set_title("Shortage (% of requests)", loc="left", fontsize=10, color=TEXT)
    for ax in axes:
        ax.set_xlabel("Supply / demand ratio")
        ax.set_xticks([0.95, 1.0, 1.05, 1.1, 1.2])
        ax.set_ylim(bottom=0)
        ax.axvline(1.05, color=MUTED, lw=0.8, ls=":")
        ax.legend()
    fig.tight_layout()
    fig.savefig(FIG / "fig7_supply_ratio.png")
    plt.close(fig)


if __name__ == "__main__":
    fig_workflow()
    fig_example_year()
    fig_baseline()
    fig_wastage_distribution()
    fig_shortage_by_group()
    fig_reserve()
    fig_supply_ratio()
    print("figures saved to", FIG)
