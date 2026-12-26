"""Draw the result charts of the paper (version 2.0) from the result files. No number is typed by hand.

Run from the repository root:  .venv/bin/python paper/make_figures.py
The diagrams (overview, detailed methodology, delivery pipeline) are TikZ code inside main.tex.
Every score axis runs from 0 to 1, the range of the weighted F1, and every legend is inside the axes.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib import font_manager as _fm

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "paper" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
N = json.loads((ROOT / "reports" / "cls_novelty_results.json").read_text())
J2 = json.loads((ROOT / "reports" / "cls_improvement2.json").read_text())

for _f in Path("/usr/share/fonts/truetype/liberation").glob("LiberationSerif-*.ttf"):
    _fm.fontManager.addfont(str(_f))

INK, TEAL, SLATE, BLUE, GOLD, GRID, PLUM = "#12262B", "#0F7C78", "#8A99A3", "#2B6CB0", "#E2A200", "#D3DCDB", "#8E4585"
plt.rcParams.update({
    "font.family": "Liberation Serif", "mathtext.fontset": "stix", "pdf.fonttype": 42, "font.size": 7.5,
    "axes.labelsize": 8, "xtick.labelsize": 7.5, "ytick.labelsize": 7.5, "legend.fontsize": 7,
    "axes.edgecolor": INK, "axes.labelcolor": INK, "text.color": INK, "xtick.color": INK, "ytick.color": INK,
    "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.8, "legend.frameon": False,
    "figure.constrained_layout.use": True,
})
PAPER_BEST = J2["paper_reference"]["best_pipeline_f1"]
R2_VARIANTS = ["V0", "V4", "V5", "V6", "V7", "V8", "V9"]


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf")
    plt.close(fig)
    print("wrote", name)


def ladder():
    """Best and second-best model of each protocol next to the two baselines."""
    ticks = {"P1": "P1\nrandom rows", "P1b": "P1b\nlater weeks", "P2": "P2\nunseen\nbuildings", "P3": "P3\nunseen\nsites"}
    models = ("random_forest", "lightgbm", "xgboost")
    fig, ax = plt.subplots(figsize=(3.45, 2.55))
    w, seen = 0.2, set()
    for i, p in enumerate(N["protocols"]):
        by = {m["model"]: m for m in p["models"]}
        best = sorted((by[k] for k in models), key=lambda m: -m["building_f1_weighted"])[:2]
        hue = {"random_forest": (TEAL, "Random Forest"), "xgboost": (BLUE, "XGBoost"), "lightgbm": (PLUM, "LightGBM")}
        bars = [(best[0], *hue[best[0]["model"]]), (best[1], *hue[best[1]["model"]]),
                (by["baseline_use_type"], GOLD, "Use type only"), (by["baseline_prior"], SLATE, "Majority class")]
        for k, (m, col, lab) in enumerate(bars):
            v, x = m["building_f1_weighted"], i + (k - 1.5) * w
            ax.bar(x, v, w * 0.94, color=col, label=None if lab in seen else lab,
                   yerr=[[v - m["ci_low"]], [m["ci_high"] - v]], error_kw={"lw": 0.7, "capsize": 1.5, "ecolor": INK})
            seen.add(lab)
    ax.set_xticks(range(4)); ax.set_xticklabels([ticks[p["protocol"]] for p in N["protocols"]])
    ax.set_ylim(0, 1); ax.set_yticks(np.arange(0, 1.01, 0.2)); ax.set_ylabel("Building-level weighted F1")
    ax.set_axisbelow(True); ax.grid(axis="y", color=GRID, lw=0.5)
    ax.legend(loc="upper right", ncol=3, columnspacing=0.9, handlelength=1.0, handletextpad=0.4, borderaxespad=0.1)
    save(fig, "fig_ladder")


def per_site():
    ps = sorted(N["per_site"], key=lambda r: -r["f1_weighted"])
    fig, ax = plt.subplots(figsize=(7.1, 1.5)); x = np.arange(len(ps)); h = 0.4
    ax.bar(x - h / 2, [r["f1_weighted"] for r in ps], h, color=TEAL, label="LightGBM")
    ax.bar(x + h / 2, [r["use_type_f1_weighted"] for r in ps], h, color=GOLD, label="Use type only")
    ax.set_xticks(x); ax.set_xticklabels([f"{r['site']}\n({r['buildings']})" for r in ps], fontsize=7)
    ax.set_xlim(-0.6, len(ps) - 0.4); ax.set_ylim(0, 1); ax.set_yticks(np.arange(0, 1.01, 0.2))
    ax.set_ylabel("Building-level\nweighted F1"); ax.set_axisbelow(True); ax.grid(axis="y", color=GRID, lw=0.5)
    ax.legend(loc="upper right", ncol=2)
    save(fig, "fig_per_site")


def round2_pooled(resamples: int = 10000) -> dict:
    """Pooled statistics over the 15 splits (primary seeds 0-4 and confirmation seeds 100-109).

    Percentile bootstrap over the 15 splits: the mean, and the paired difference to V0.
    """
    per = {v: np.array(J2["primary"]["summary"][v]["per_seed_f1"] + J2["confirmation"]["summary"][v]["per_seed_f1"])
           for v in R2_VARIANTS}
    rng = np.random.default_rng(1)
    idx = rng.integers(0, 15, size=(resamples, 15))
    out = {}
    for v in R2_VARIANTS:
        a, diff = per[v], per[v] - per["V0"]
        bm, bd = a[idx].mean(axis=1), diff[idx].mean(axis=1)
        out[v] = {"mean": float(a.mean()), "sd": float(a.std()), "above_paper": int((a > PAPER_BEST).sum()),
                  "mean_ci95": [float(x) for x in np.percentile(bm, [2.5, 97.5])],
                  "paired_gain": float(diff.mean()), "paired_ci95": [float(x) for x in np.percentile(bd, [2.5, 97.5])],
                  "better_than_V0": int((diff > 0).sum()), "min": float(a.min()), "max": float(a.max())}
    out["_method"] = f"percentile bootstrap, {resamples} resamples over the 15 splits, numpy default_rng(1)"
    (OUT / "round2_pooled.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    round2_pooled()
    ladder()
    per_site()
