"""Draw every figure of the paper from the result files. No number is typed by hand.

Run from the project root:  .venv/bin/python paper/make_figures.py

Writes the vector charts used by paper/main.tex to paper/figures/. The study-pipeline and
architecture diagrams are drawn in TikZ inside main.tex, so they are not produced here.
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "paper" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
R = json.loads((ROOT / "reports" / "classification_results.json").read_text())
N = json.loads((ROOT / "reports" / "cls_novelty_results.json").read_text())
I = json.loads((ROOT / "reports" / "cls_improvement.json").read_text())
J2 = json.loads((ROOT / "reports" / "cls_improvement2.json").read_text())
A = pd.read_parquet(ROOT / "data" / "processed" / "bdg2_cls_buildings.parquet")

from matplotlib import font_manager as _fm

for _f in Path("/usr/share/fonts/truetype/liberation").glob("LiberationSerif-*.ttf"):
    _fm.fontManager.addfont(str(_f))

INK, TEAL, SLATE = "#12262B", "#0F7C78", "#5B6B76"
LOW, MED, HIGH = "#2F7DE1", "#E2A200", "#D4452B"
BLUE = "#2B6CB0"
GRID = "#D3DCDB"
# Figures are drawn at their FINAL printed width (single column 3.45 in, two columns 7.1 in) so that
# the font sizes below are the printed sizes: ticks 7.5 pt, axis labels 8 pt, legends/annotations 7 pt.
W1, W2 = 3.45, 7.1
FS_TICK, FS_LABEL, FS_SMALL = 7.5, 8, 7
plt.rcParams.update({
    "font.family": "Liberation Serif", "mathtext.fontset": "stix", "pdf.fonttype": 42,
    "font.size": FS_TICK, "axes.titlesize": FS_LABEL, "axes.labelsize": FS_LABEL,
    "xtick.labelsize": FS_TICK, "ytick.labelsize": FS_TICK, "legend.fontsize": FS_SMALL,
    "axes.edgecolor": INK, "axes.labelcolor": INK, "text.color": INK,
    "xtick.color": INK, "ytick.color": INK, "axes.spines.top": False, "axes.spines.right": False,
    "axes.linewidth": 0.8, "xtick.major.width": 0.8, "ytick.major.width": 0.8,
    "xtick.major.size": 3, "ytick.major.size": 3, "lines.linewidth": 1.0, "lines.markersize": 4.5,
    "axes.titlepad": 3, "legend.frameon": False, "legend.handlelength": 1.4, "legend.borderaxespad": 0.3,
    "figure.dpi": 100, "figure.constrained_layout.use": True,
    "figure.constrained_layout.w_pad": 0.03, "figure.constrained_layout.h_pad": 0.03,
})
EUI_UNIT = "kWh m$^{-2}$ yr$^{-1}$"
NAMES = {"random_forest": "Random Forest", "gradient_boosting": "Gradient Boosting",
         "lightgbm": "LightGBM", "xgboost": "XGBoost"}
PAPER_RF_TEST, PAPER_BEST = 0.604, 0.622
PAPER_CV = R["paper"]["fig6a_f1_performance_class"]


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf")
    plt.close(fig)
    print("wrote", name)


# ---- Fig 2: label distribution (single column) -----------------------------------------------
def eui():
    fig, ax = plt.subplots(figsize=(W1, 2.45))
    cuts = [A.loc[A.performance_class == "Low", "eui_kwh_m2_yr"].max(),
            A.loc[A.performance_class == "Medium", "eui_kwh_m2_yr"].max()]
    bins = np.logspace(np.log10(A.eui_kwh_m2_yr.min()), np.log10(A.eui_kwh_m2_yr.max()), 55)
    for cls, col in (("Low", LOW), ("Medium", MED), ("High", HIGH)):
        ax.hist(A.loc[A.performance_class == cls, "eui_kwh_m2_yr"], bins=bins, color=col, alpha=0.9, label=cls)
    top = ax.get_ylim()[1]
    for c, side, label in zip(cuts, ("right", "left"), (f"{cuts[0]:.0f} ", f" {cuts[1]:.0f}")):
        ax.axvline(c, color=INK, ls="--", lw=0.8)
        ax.text(c, top * 0.97, label, ha=side, va="top", fontsize=FS_SMALL)
    ax.set_xscale("log"); ax.set_xlabel(f"Electricity use intensity ({EUI_UNIT}, log scale)")
    ax.set_ylabel("Buildings")
    fig.legend(*ax.get_legend_handles_labels(), loc="outside upper center", ncol=3, handlelength=1.0)
    save(fig, "fig2_label_distribution")


# ---- Fig 3: reproduction against the paper (two columns) --------------------------------------
def reproduction():
    rows = {r["model"]: r for r in R["paper_protocol"]}
    order = ["random_forest", "gradient_boosting", "lightgbm", "xgboost"]
    fig, axes = plt.subplots(1, 2, figsize=(W2, 2.5), sharey=True)
    y = np.arange(len(order))[::-1]
    ax = axes[0]
    for yi, m in zip(y, order):
        r = rows[m]; col = TEAL if r["in_paper"] else INK
        ax.errorbar(r["f1_weighted"], yi, xerr=r["f1_weighted_std"], fmt="o", color=col, capsize=2.5, ms=5, lw=1.0)
    ax.axvline(PAPER_RF_TEST, color=SLATE, ls="--", lw=0.9); ax.axvline(PAPER_BEST, color=SLATE, lw=1.2)
    ax.set_yticks(y); ax.set_yticklabels([NAMES[m] + ("" if rows[m]["in_paper"] else " *") for m in order])
    ax.set_xlim(0.55, 0.66); ax.set_ylim(-0.6, len(order) + 0.35)
    ax.set_xlabel("Test weighted F1 (mean $\\pm$ sd, 5 splits)")
    ax.set_title("(a) Test set", loc="left")
    ax.text(PAPER_RF_TEST - 0.001, len(order) - 0.45, "paper RF\n0.604", ha="right", va="center", fontsize=FS_SMALL, color=SLATE)
    ax.text(PAPER_BEST + 0.001, len(order) - 0.45, "paper best\n0.622", ha="left", va="center", fontsize=FS_SMALL, color=SLATE)
    ax = axes[1]
    for yi, m in zip(y, order):
        ax.plot(rows[m]["f1_val"], yi, "o", color=TEAL if rows[m]["in_paper"] else INK, ms=5)
        if m in PAPER_CV:
            ax.plot(PAPER_CV[m], yi, "D", mfc="white", mec=SLATE, ms=5, mew=1.0)
    ax.set_xlim(0.55, 0.66); ax.set_xlabel("5-fold cross-validated weighted F1"); ax.set_title("(b) Cross-validation", loc="left")
    ax.plot([], [], "o", color=TEAL, label="ours"); ax.plot([], [], "D", mfc="white", mec=SLATE, label="paper (Fig. 6a)")
    ax.plot([], [], " ", label="* model not in the paper")
    ax.legend(loc="lower right", handletextpad=0.4)
    save(fig, "fig3_reproduction")


# ---- Fig 4: two splits on the 100k table (single column) --------------------------------------
def two_splits():
    rr = {r["model"]: r["f1_weighted"] for r in R["scale_protocol"]["random_rows"]}
    wb = {r["model"]: r["f1_weighted"] for r in R["scale_protocol"]["whole_buildings"]}
    order = list(NAMES); x = np.arange(len(order)); w = 0.38
    wrap = {"random_forest": "Random\nForest", "gradient_boosting": "Gradient\nBoosting",
            "lightgbm": "LightGBM", "xgboost": "XGBoost"}
    fig, ax = plt.subplots(figsize=(W1, 2.4))
    b1 = ax.bar(x - w / 2, [rr[m] for m in order], w, color=SLATE, label="Random rows")
    b2 = ax.bar(x + w / 2, [wb[m] for m in order], w, color=TEAL, label="Whole buildings held out")
    for b in list(b1) + list(b2):
        ax.text(b.get_x() + b.get_width() / 2, b.get_height() + 0.01, f"{b.get_height():.2f}", ha="center", fontsize=FS_SMALL)
    ax.set_xticks(x); ax.set_xticklabels([wrap[m] for m in order]); ax.set_ylim(0, 1.0)
    ax.set_ylabel("Row-level weighted F1"); ax.legend(loc="upper center", ncol=2, columnspacing=0.8, handlelength=1.0)
    save(fig, "fig4_two_splits")


# ---- Fig 5: protocol ladder with intervals (single column) ------------------------------------
def ladder():
    prot = N["protocols"]
    wrap = {"P1": "P1\nRandom\nrows", "P1b": "P1b\nLater weeks,\nsame\nbuildings", "P2": "P2\nWhole\nbuildings", "P3": "P3\nWhole\nsites"}
    fig, ax = plt.subplots(figsize=(W1, 2.9)); x = np.arange(len(prot))
    series = [("random_forest", "Random Forest", TEAL, "o", "-"), ("lightgbm", "LightGBM", BLUE, "s", "-"),
              ("xgboost", "XGBoost", INK, "^", "-"), ("baseline_use_type", "Use type only", MED, "D", "--"),
              ("baseline_prior", "Majority class", SLATE, "x", "--")]
    off = np.linspace(-0.2, 0.2, len(series))
    for (key, name, col, mk, ls), o in zip(series, off):
        pts = [next(m for m in p["models"] if m["model"] == key) for p in prot]
        v = np.array([m["building_f1_weighted"] for m in pts])
        lo = v - np.array([m["ci_low"] for m in pts]); hi = np.array([m["ci_high"] for m in pts]) - v
        ax.errorbar(x + o, v, yerr=[lo, hi], color=col, marker=mk, ls=ls, lw=0.9, ms=3.6, capsize=1.8, elinewidth=0.8, label=name)
    ax.set_xticks(x); ax.set_xticklabels([wrap.get(p["protocol"], f"{p['protocol']}\n{p['label']}") for p in prot])
    ax.set_ylabel("Building-level weighted F1"); ax.set_ylim(0, 0.85); ax.grid(axis="y", color=GRID, lw=0.5)
    ax.set_xlim(-0.5, len(prot) - 0.5)
    fig.legend(*ax.get_legend_handles_labels(), loc="outside upper center", ncol=3, columnspacing=0.9, handletextpad=0.4)
    save(fig, "fig5_protocol_ladder")


# ---- Fig 6: per-site (single column, tall) ----------------------------------------------------
def per_site():
    ps = sorted(N["per_site"], key=lambda r: r["f1_weighted"])
    fig, ax = plt.subplots(figsize=(W1, 4.1)); y = np.arange(len(ps)); h = 0.4
    ax.barh(y + h / 2, [r["f1_weighted"] for r in ps], h, color=TEAL, label="LightGBM")
    ax.barh(y - h / 2, [r["use_type_f1_weighted"] for r in ps], h, color=MED, label="Use type only")
    ax.set_yticks(y); ax.set_yticklabels([f"{r['site']} ($n$={r['buildings']})" for r in ps])
    ax.set_ylim(-0.7, len(ps) - 0.3)
    ax.set_xlabel("Building-level weighted F1, site held out"); ax.legend(loc="lower right")
    ax.grid(axis="x", color=GRID, lw=0.5); ax.set_xlim(0, 1.0)
    save(fig, "fig6_per_site")


# ---- Fig 7: confusion matrix (single column) --------------------------------------------------
def confusion():
    best = R["best_model_whole_buildings"]
    row = next(r for r in R["scale_protocol"]["whole_buildings"] if r["model"] == best)
    cm = np.array(row["confusion"], dtype=float); cmn = cm / cm.sum(axis=1, keepdims=True)
    fig, ax = plt.subplots(figsize=(W1, 2.9))
    ax.imshow(cmn, cmap="BuGn", vmin=0, vmax=0.8)
    for i in range(3):
        for j in range(3):
            ax.text(j, i, f"{cmn[i, j]*100:.0f}%", ha="center", va="center", fontsize=8.5, color="white" if cmn[i, j] > 0.45 else INK)
    ax.set_xticks(range(3)); ax.set_yticks(range(3)); ax.set_xticklabels(["Low", "Medium", "High"])
    ax.set_yticklabels(["Low", "Medium", "High"], rotation=90, va="center"); ax.set_xlabel("Predicted"); ax.set_ylabel("True")
    for s in ax.spines.values(): s.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title(f"{NAMES[best]}, whole buildings held out", fontsize=FS_LABEL)
    save(fig, "fig7_confusion")


# ---- Fig 8: feature importance (single column) ------------------------------------------------
# Readable labels derived from backend/cls/features.py. "r" is the load divided by the building's own mean.
FEATURE_LABELS = {
    "acf_lag1": "lag-1 autocorrelation",
    "acf_lag24": "lag-24 autocorrelation",
    "q05": "5th percentile of relative load",
    "min_max_ratio": "min/max ratio of relative load",
}


def feature_label(code: str) -> str:
    if code in FEATURE_LABELS:
        return FEATURE_LABELS[code]
    if code.startswith("hour_") and code[5:].isdigit():
        return f"relative load at {int(code[5:]):02d}:00"
    return code.replace("_", " ")  # unknown code: keep the raw name rather than guess


def importance():
    top = R["feature_importance_top15"]; names = [feature_label(t[0]) for t in top][::-1]
    vals = np.array([t[1] for t in top])[::-1]; vals = vals / vals.max()
    fig, ax = plt.subplots(figsize=(W1, 3.1)); ax.barh(range(len(top)), vals, color=TEAL, height=0.72)
    ax.set_yticks(range(len(top))); ax.set_yticklabels(names)
    ax.set_ylim(-0.6, len(top) - 0.4)
    ax.set_xlabel("Relative split importance\n(LightGBM, served model)")
    save(fig, "fig8_importance")


# ---- Fig 9: improvement attempts (single column) ----------------------------------------------
def improvement():
    v = I["variants"]; fig, ax = plt.subplots(figsize=(W1, 2.2)); y = np.arange(len(v))[::-1]
    for yi, r in zip(y, v):
        ax.errorbar(r["f1_mean"], yi, xerr=r["f1_sd"], fmt="o", color=TEAL, capsize=2.5, ms=4.5, lw=1.0)
        ax.plot(r["per_seed_f1"], [yi] * len(r["per_seed_f1"]), ".", color=SLATE, alpha=0.6, ms=4)
    ax.axvline(PAPER_BEST, color=SLATE, lw=1.2)
    ax.text(PAPER_BEST + 0.002, len(v) - 0.45, "paper best 0.622", fontsize=FS_SMALL, color=SLATE, va="center")
    short = {"V0": "V0  Random Forest,\n66 features", "V1": "V1  V0 + use type",
             "V2": "V2  V1, forest\ntuned in CV", "V3": "V3  ordinal\nregression"}
    ax.set_yticks(y); ax.set_yticklabels([short.get(r["variant"], r["variant"]) for r in v])
    ax.set_xlim(0.52, 0.70); ax.set_ylim(-0.6, len(v) - 0.1)
    ax.set_xlabel("Test weighted F1\n(mean $\\pm$ sd; small dots: single seeds)")
    save(fig, "fig9_improvement")


# ---- Round two: pooled statistics and Fig 10 ---------------------------------------------------
R2_VARIANTS = ["V0", "V4", "V5", "V6", "V7", "V8", "V9"]
R2_LABELS = {"V0": "V0  Random Forest, 66 features", "V4": "V4  Random Forest, + A1 (215)",
             "V5": "V5  V4 + feature selection", "V6": "V6  soft vote of five models",
             "V7": "V7  stacking of the five models", "V8": "V8  best of V4 to V7,\n+ site climate (219)",
             "V9": "V9  best of V4 to V7,\n+ metadata (240)"}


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


def round2():
    pooled = round2_pooled()
    for v in R2_VARIANTS:
        p = pooled[v]
        print(f"{v}: pooled {p['mean']:.3f} sd {p['sd']:.3f} CI {p['mean_ci95'][0]:.3f}-{p['mean_ci95'][1]:.3f} "
              f"above {p['above_paper']}/15; gain {p['paired_gain']:+.3f} CI {p['paired_ci95'][0]:.3f}-{p['paired_ci95'][1]:.3f} "
              f"better {p['better_than_V0']}/15")
    paper = J2["paper_reference"]["best_pipeline_f1"]
    fig, axes = plt.subplots(1, 2, figsize=(W2, 3.0), sharey=True)
    y = np.arange(len(R2_VARIANTS))[::-1]
    for ax, key, title in ((axes[0], "primary", "(a) Primary splits, seeds 0 to 4"),
                           (axes[1], "confirmation", "(b) Confirmation splits, seeds 100 to 109")):
        summ = J2[key]["summary"]
        for yi, v in zip(y, R2_VARIANTS):
            r = summ[v]
            col = {"V0": INK, "V8": BLUE, "V9": MED}.get(v, TEAL)
            ax.errorbar(r["f1_mean"], yi, xerr=r["f1_sd"], fmt="o", color=col, capsize=2.5, ms=5, lw=1.0, zorder=3)
            ax.plot(r["per_seed_f1"], [yi] * len(r["per_seed_f1"]), ".", color=SLATE, alpha=0.55, ms=4, zorder=2)
        ax.axvline(paper, color=SLATE, lw=1.2)
        ax.set_title(title, loc="left")
        ax.set_xlim(0.55, 0.70); ax.set_ylim(-0.6, len(R2_VARIANTS) - 0.1)
        ax.set_xlabel("Test weighted F1 (mean $\\pm$ sd; dots: splits)")
        ax.grid(axis="x", color=GRID, lw=0.5)
    axes[0].text(paper + 0.002, len(R2_VARIANTS) - 0.55, f"paper best {paper:.3f}", fontsize=FS_SMALL, color=SLATE, va="center")
    axes[0].set_yticks(y); axes[0].set_yticklabels([R2_LABELS[v] for v in R2_VARIANTS])
    save(fig, "fig10_round2")


if __name__ == "__main__":
    for f in (eui, reproduction, two_splits, ladder, per_site, confusion, importance, improvement, round2):
        f()
