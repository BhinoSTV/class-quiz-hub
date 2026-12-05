"""Figures for the manuscript: four diagrams (Chapters I-III) and five result charts (Chapter IV).
Reads ../01_results_real_data/responses_anonymized.csv and results.json."""
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
from scipy import stats

HERE = Path(__file__).resolve().parent
DATA = HERE.parent / "01_results_real_data"
OUT = HERE / "figures"
OUT.mkdir(exist_ok=True)
plt.rcParams.update({"font.family": "DejaVu Serif", "font.size": 8})

NAVY, TEAL, GREEN, AMBER, ROSE, GREY = "#1f4e79", "#2a7f8f", "#5b8c5a", "#c98b2b", "#b24a5a", "#6b6b6b"
PALE = {"blue": "#e4eef7", "teal": "#e0f0f2", "green": "#e6f0e4", "amber": "#faf0dc", "rose": "#f5e3e6", "grey": "#efefef"}

df = pd.read_csv(DATA / "responses_anonymized.csv")
R = json.load(open(DATA / "results.json"))
BLOCKS = {"Marketing strategies": ("M", 10), "Trainings attended": ("T", 10), "Professional experience": ("E", 8),
          "Communication skills": ("C", 7), "Level of performance": ("P", 10)}
for nm, (p, k) in BLOCKS.items():
    df[nm] = df[[f"{p}{i:02d}" for i in range(1, k + 1)]].mean(axis=1)
items = [f"{p}{i:02d}" for p, k in BLOCKS.values() for i in range(1, k + 1)]


def canvas(w, h):
    fig, ax = plt.subplots(figsize=(w, h))
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 100 * h / w)
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, fc, ec=NAVY, fs=7.5, bold=False, align="center"):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=fc, ec=ec, lw=1.0))
    ax.text(x + (w / 2 if align == "center" else 1.5), y + h / 2, text, ha="center" if align == "center" else "left",
            va="center", fontsize=fs, fontweight="bold" if bold else "normal", color="#111111", linespacing=1.25)


def arrow(ax, p1, p2, color=GREY, lw=1.2, style="-|>", rad=0.0):
    ax.add_patch(FancyArrowPatch(p1, p2, arrowstyle=style, mutation_scale=9, color=color, lw=lw,
                                 connectionstyle=f"arc3,rad={rad}", shrinkA=0, shrinkB=0))


def save(fig, name):
    fig.savefig(OUT / name, dpi=220, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ---------------------------------------------------------------- top-down helpers
def tbox(ax, H, x, top, w, h, text, fc, ec=NAVY, fs=7.5, bold=False):
    box(ax, x, H - top - h, w, h, text, fc, ec, fs=fs, bold=bold)


def tarrow(ax, H, p1, p2, **kw):
    arrow(ax, (p1[0], H - p1[1]), (p2[0], H - p2[1]), **kw)


def tline(ax, H, p1, p2, color=GREY, lw=1.0):
    ax.plot([p1[0], p2[0]], [H - p1[1], H - p2[1]], color=color, lw=lw, solid_capstyle="round")


def ttext(ax, H, x, y, s, **kw):
    ax.text(x, H - y, s, **kw)


# ---------------------------------------------------------------- Figure A: conceptual framework
W_, Hh = 6.0, 5.4
fig, ax = canvas(W_, Hh)
H = 100 * Hh / W_
ttext(ax, H, 50, 3, "CONCEPTUAL FRAMEWORK (INPUT-PROCESS-OUTPUT)", ha="center", va="center", fontsize=8.5, fontweight="bold", color=NAVY)
for x, lab in ((20, "INPUT"), (52, "PERFORMANCE"), (86.5, "OUTPUT")):
    ttext(ax, H, x, 10, lab, ha="center", va="center", fontsize=7.5, fontweight="bold", color=GREY)
tbox(ax, H, 3, 14, 35, 21, "A. Demographic profile\n\nAge group\nGender\nCredential (broker or\nsalesperson / agent)", PALE["amber"], AMBER)
tbox(ax, H, 3, 40, 35, 27, "B. Factors affecting\nperformance\n\nMarketing strategies\nTrainings attended\nProfessional experience\nCommunication skills", PALE["blue"], NAVY)
tbox(ax, H, 43, 30, 19, 24, "Level of\nperformance\n\n(self-rated\ntarget\nattainment)", PALE["green"], GREEN, bold=True)
tbox(ax, H, 74, 27, 23, 30, "Findings\n\nConclusions\n\nRecommendations", PALE["teal"], TEAL, bold=True)
tarrow(ax, H, (38.4, 26), (42.6, 36), color=AMBER, lw=1.6)
tarrow(ax, H, (38.4, 52), (42.6, 46), color=NAVY, lw=1.6)
tarrow(ax, H, (62.4, 42), (73.6, 42), color=GREEN, lw=1.6)
ttext(ax, H, 4, 71, "H$_{01}$  Factors (B) and performance: no significant relationship.", fontsize=7, va="center", color="#222222")
ttext(ax, H, 4, 75, "H$_{02}$  Demographic profile (A) and performance: no significant relationship.", fontsize=7, va="center", color="#222222")
tbox(ax, H, 3, 78, 94, 11, "PROCESS\nQuestionnaire survey → encoding and checking → descriptive statistics →\n"
                           "correlation, group tests, regression → interpretation", PALE["grey"], GREY, fs=6.6)
save(fig, "fig_framework.png")

# ---------------------------------------------------------------- Figure B: literature synthesis
W_, Hh = 6.0, 6.1
fig, ax = canvas(W_, Hh)
H = 100 * Hh / W_
ttext(ax, H, 50, 3, "SYNTHESIS OF THE LITERATURE AND RESEARCH GAP", ha="center", va="center", fontsize=8.5, fontweight="bold", color=NAVY)
for x, lab in ((17, "Literature streams"), (60, "Study variables"), (89, "Outcome")):
    ttext(ax, H, x, 10, lab, ha="center", va="center", fontsize=7.5, fontweight="bold", color=GREY)
streams = [("Determinants of\nsalesperson performance\n(Churchill et al., 1985;\nVerbeke et al., 2011)", "blue", NAVY, 14, 17),
           ("Human capital theory\n(Becker, 1964)", "amber", AMBER, 34, 10),
           ("Relationship marketing\n(Morgan & Hunt, 1994)", "green", GREEN, 47, 10),
           ("Studies of real estate agents\n(Bagares & Pilar, 2024;\nRosman et al., 2025;\nLee et al., 2023;\nSambrana, 2024)", "rose", ROSE, 60, 20)]
for txt, c, ec, top, h_ in streams:
    tbox(ax, H, 2, top, 32, h_, txt, PALE[c], ec, fs=6.4)
    tarrow(ax, H, (34.6, top + h_ / 2), (39.4, top + h_ / 2), color=ec, lw=1.2)
tline(ax, H, (40, 14), (40, 80), color=GREY, lw=1.4)
vars_ = ["Marketing strategies", "Trainings attended", "Professional experience", "Communication skills", "Demographic profile"]
tops = [14, 26.5, 39, 51.5, 64]
for txt, top in zip(vars_, tops):
    tbox(ax, H, 46, top, 27, 10, txt, "white", GREY, fs=7)
    tarrow(ax, H, (40.2, top + 5), (45.4, top + 5), color=GREY, lw=1.0)
tbox(ax, H, 79, 36, 19, 15, "Self-rated\nperformance", PALE["green"], GREEN, bold=True, fs=7.5)
tline(ax, H, (79, 43.5), (76, 43.5), color=NAVY, lw=1.2)
tline(ax, H, (76, 19), (76, 69), color=NAVY, lw=1.2)
for top in tops:
    tline(ax, H, (73.6, top + 5), (76, top + 5), color=NAVY, lw=1.0)
tarrow(ax, H, (76, 43.5), (78.6, 43.5), color=NAVY, lw=1.2)
tbox(ax, H, 2, 85, 96, 12, "Gap: no study located that examines marketing, training, experience,\n"
                           "communication and demographic characteristics together against the performance\n"
                           "of licensed brokers and accredited salespersons in Ilocos Norte.",
     PALE["grey"], ROSE, fs=6.6)
save(fig, "fig_literature_map.png")

# ---------------------------------------------------------------- Figure C: procedure flow
W_, Hh = 6.0, 3.6
fig, ax = canvas(W_, Hh)
H = 100 * Hh / W_
ttext(ax, H, 50, 3, "RESEARCH PROCEDURE", ha="center", va="center", fontsize=8.5, fontweight="bold", color=NAVY)
steps = ["1  Instrument\npreparation\n(profile + 45\nrated items)", "2  Face and content\nvalidation by a\npsychometrician\n(3 Oct 2026)",
         "3  Letter of request\nand informed\nconsent", "4  Administration\nof the survey\nquestionnaire\n(Oct-Nov 2026)",
         "5  Retrieval and\nencoding in a\nvalidated workbook", "6  Anonymization\nand data\nchecking",
         "7  Statistical\nanalysis", "8  Interpretation,\nconclusions,\nrecommendations"]
colors = ["blue", "blue", "amber", "amber", "green", "green", "teal", "teal"]
ecs = {"blue": NAVY, "amber": AMBER, "green": GREEN, "teal": TEAL}
xs = [2, 27, 52, 77]
for i, (t, c) in enumerate(zip(steps, colors)):
    row, colx = divmod(i, 4)
    top = 12 if row == 0 else 40
    tbox(ax, H, xs[colx], top, 21, 17, t, PALE[c], ecs[c], fs=6.5)
    if colx < 3:
        tarrow(ax, H, (xs[colx] + 21.8, top + 8.5), (xs[colx + 1] - 0.8, top + 8.5), color=GREY)
tline(ax, H, (87.5, 29.5), (87.5, 35))
tline(ax, H, (87.5, 35), (12.5, 35))
tarrow(ax, H, (12.5, 35), (12.5, 39.4), color=GREY)
save(fig, "fig_procedure.png")

# ---------------------------------------------------------------- Figure D: statistical decision flow
W_, Hh = 6.0, 5.2
fig, ax = canvas(W_, Hh)
H = 100 * Hh / W_
ttext(ax, H, 50, 3, "STATISTICAL TREATMENT BY STATEMENT OF THE PROBLEM", ha="center", va="center", fontsize=8.5, fontweight="bold", color=NAVY)
ttext(ax, H, 16, 10, "Statement of the problem / data", ha="center", va="center", fontsize=7.5, fontweight="bold", color=GREY)
ttext(ax, H, 66, 10, "Statistics applied", ha="center", va="center", fontsize=7.5, fontweight="bold", color=GREY)
rows_ = [("SOP 1:\ncategorical profile", "Frequency and percentage", "amber"),
         ("SOP 2-3:\nscale scores", "Weighted mean, SD, interpretation scale,\nCronbach's α", "blue"),
         ("SOP 4:\nscale vs. performance", "Spearman ρ with Holm correction, Pearson r with 95% CI,\nmultiple regression (HC3 standard errors)", "green"),
         ("SOP 5:\ngroup vs. performance", "2 groups: Mann-Whitney U, r$_{rb}$\n≥ 3 groups: Kruskal-Wallis H, ε²\n(Holm-corrected across the three comparisons)", "teal")]
for i, (a_, b_, c) in enumerate(rows_):
    top = 14 + i * 15
    tbox(ax, H, 2, top, 28, 12, a_, PALE[c], ecs[c], fs=6.8)
    tbox(ax, H, 36, top, 62, 12, b_, "white", ecs[c], fs=6.6)
    tarrow(ax, H, (30.6, top + 6), (35.4, top + 6), color=ecs[c])
tbox(ax, H, 2, 75, 96, 10, "Holm correction is applied within each family of tests;\nα = .05 throughout.",
     PALE["grey"], GREY, fs=6.6)
save(fig, "fig_analysis_flow.png")

# ---------------------------------------------------------------- Figure 5: means with CI and bands
fig, ax = plt.subplots(figsize=(6.0, 2.9))
names = list(BLOCKS)
means = [df[n].mean() for n in names]
cis = [stats.t.ppf(0.975, len(df) - 1) * df[n].std(ddof=1) / np.sqrt(len(df)) for n in names]
bands = [(1, 1.8, "Very low"), (1.8, 2.6, "Low"), (2.6, 3.4, "Moderate"), (3.4, 4.2, "High"), (4.2, 5.0, "Very high")]
shades = ["#f3f3f3", "#e9e9e9", "#dedede", "#d3d3d3", "#c8c8c8"]
for (lo, hi, lab), sh in zip(bands, shades):
    ax.axvspan(lo, hi, color=sh, zorder=0)
    ax.text((lo + hi) / 2, len(names) - 0.35, lab, ha="center", fontsize=6.5, color="#444444")
ypos = np.arange(len(names))[::-1]
cols = [NAVY] * 4 + [GREEN]
ax.errorbar(means, ypos, xerr=cis, fmt="o", color="none", ecolor="#333333", capsize=3, zorder=3)
ax.scatter(means, ypos, c=cols, s=38, zorder=4)
for m, y in zip(means, ypos):
    ax.text(m, y + 0.22, f"{m:.2f}", ha="center", fontsize=7)
ax.set_yticks(ypos)
ax.set_yticklabels(names)
ax.set_xlim(1, 5)
ax.set_xlabel("Mean score (1-5)")
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig_means.png")

# ---------------------------------------------------------------- Figure 6: screening
Q = R["quality"]
labs = ["All 45 items"] + list(BLOCKS)
vals = [100 * Q["n_uniform"] / len(df)] + [100 * Q["block_uniform"][n] for n in BLOCKS]
fig, ax = plt.subplots(figsize=(6.0, 2.7))
ypos = np.arange(len(labs))[::-1]
ax.barh(ypos, vals, color=[ROSE] + [TEAL] * 5, height=0.6)
for v, y in zip(vals, ypos):
    ax.text(v + 1.2, y, f"{v:.0f}%", va="center", fontsize=7.5)
ax.set_yticks(ypos)
ax.set_yticklabels(labs)
ax.set_xlim(0, 112)
ax.set_xlabel("Respondents giving one identical answer to every item (%)")
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig_screening.png")

# ---------------------------------------------------------------- Figure 7: performance distribution
dist = R["perf_dist"]
labs = ["1\nVery poor", "2\nPoor", "3\nSatisfactory", "4\nVery\nsatisfactory", "5\nExcellent"]
vals = [dist.get(str(k), dist.get(k, 0)) for k in range(1, 6)]
fig, ax = plt.subplots(figsize=(4.6, 2.8))
ax.bar(range(5), vals, color=GREEN, width=0.62)
for i, v in enumerate(vals):
    ax.text(i, v + 0.4, f"{v}\n({100 * v / len(df):.0f}%)", ha="center", fontsize=7)
ax.set_xticks(range(5))
ax.set_xticklabels(labs, fontsize=7)
ax.set_ylabel("Respondents")
ax.set_ylim(0, max(vals) * 1.3)
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig_perfdist.png")

# ---------------------------------------------------------------- Figure 8: heatmap
corr = df[names].corr(method="spearman")
short = ["Marketing", "Training", "Experience", "Communication", "Performance"]
fig, ax = plt.subplots(figsize=(4.8, 4.0))
im = ax.imshow(corr.values, cmap="Blues", vmin=0, vmax=1)
ax.set_xticks(range(5))
ax.set_yticks(range(5))
ax.set_xticklabels(short, rotation=35, ha="right")
ax.set_yticklabels(short)
for i in range(5):
    for j in range(5):
        v = corr.values[i, j]
        ax.text(j, i, f"{v:.2f}", ha="center", va="center", fontsize=8, color="white" if v > 0.6 else "#111111")
fig.colorbar(im, ax=ax, fraction=0.046, pad=0.04, label="Spearman ρ")
save(fig, "fig_heatmap.png")

# ---------------------------------------------------------------- Figure 9: forest (full vs excluding)
SE = R["sens_excl"]
uni = df[items].nunique(axis=1) == 1
S = df.loc[~uni]
facs = names[:4]
fig, ax = plt.subplots(figsize=(6.0, 3.0))
ypos = np.arange(len(facs))[::-1]


def rho_ci(x, y):
    rho, _ = stats.spearmanr(x, y)
    z, se = np.arctanh(rho), 1.06 / np.sqrt(len(x) - 3)  # Bonett-Wright SE for Spearman
    return rho, np.tanh(z - 1.96 * se), np.tanh(z + 1.96 * se)


for k, f in enumerate(facs):
    for off, data, col, lab in ((0.14, df, NAVY, f"All respondents (N = {len(df)})"),
                                (-0.14, S, AMBER, f"Excluding uniform responders (N = {len(S)})")):
        r_, lo, hi = rho_ci(data[f], data["Level of performance"])
        ax.plot([lo, hi], [ypos[k] + off] * 2, color=col, lw=1.6)
        ax.scatter([r_], [ypos[k] + off], color=col, s=30, zorder=3, label=lab if k == 0 else None)
ax.axvline(0, color="#888888", lw=0.8)
ax.set_yticks(ypos)
ax.set_yticklabels(facs)
ax.set_xlim(-0.3, 1.0)
ax.set_xlabel("Spearman ρ with performance (95% CI)")
ax.legend(frameon=False, fontsize=7, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=2)
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig_forest.png")
# ---------------------------------------------------------------- Figure: category distribution
cd = R["cat_dist"]
cats = ["Very high", "High", "Moderate", "Low", "Very low"]
ccol = ["#1f4e79", "#5b8fb9", "#c9d8e6", "#e0b27a", "#b24a5a"]
fig, ax = plt.subplots(figsize=(6.0, 2.9))
ypos = np.arange(len(names))[::-1]
left = np.zeros(len(names))
for j, c in enumerate(cats):
    vals = np.array([cd[nm][j][2] for nm in names])
    ax.barh(ypos, vals, left=left, color=ccol[j], label=c, height=0.62, edgecolor="white")
    for y, l, v in zip(ypos, left, vals):
        if v >= 7:
            ax.text(l + v / 2, y, f"{v:.0f}%", ha="center", va="center", fontsize=7, color="white" if j in (0, 1, 4) else "#222222")
    left += vals
ax.set_yticks(ypos)
ax.set_yticklabels(names)
ax.set_xlim(0, 100)
ax.set_xlabel("Respondents (%)")
ax.legend(frameon=False, fontsize=7, ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.22))
ax.spines[["top", "right"]].set_visible(False)
save(fig, "fig_catdist.png")

# ---------------------------------------------------------------- Figure: means by group
gm = R["group_means"]
fig, axes = plt.subplots(1, 3, figsize=(6.4, 3.5), sharey=True)
short = ["Mktg", "Trng", "Expr", "Comm", "Perf"]
palette = [NAVY, AMBER, GREEN]
titles = {"gender": "Gender", "credential": "Credential", "age_group": "Age group"}
for ax, var in zip(axes, ("gender", "credential", "age_group")):
    groups = gm[var]
    w_ = 0.8 / len(groups)
    for k, g in enumerate(groups):
        lab = g["group"].replace("Salesperson/Agent (PRC accredited)", "Salesperson/agent").replace("Broker (BS REM)", "Broker")
        ax.bar(np.arange(5) + (k - (len(groups) - 1) / 2) * w_, [g["means"][nm] for nm in names], width=w_ * 0.95,
               color=palette[k % 3], label=f"{lab} (n={g['n']})")
    ax.set_xticks(range(5))
    ax.set_xticklabels(short, fontsize=6.5)
    ax.set_title(titles[var], fontsize=8)
    ax.set_ylim(1, 5)
    ax.legend(frameon=False, fontsize=6, loc="upper center", bbox_to_anchor=(0.5, -0.16), ncol=1)
    ax.spines[["top", "right"]].set_visible(False)
axes[0].set_ylabel("Mean score (1-5)", fontsize=7.5)
plt.tight_layout()
save(fig, "fig_groups.png")
print("figures written:", sorted(p.name for p in OUT.glob("*.png")))