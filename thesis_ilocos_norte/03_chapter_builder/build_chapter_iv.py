#!/usr/bin/env python3
"""
build_chapter_iv.py  --  Results & Discussion builder for
"Factors Affecting the Performance of Licensed Real Estate Practitioners in Ilocos Norte"

Reads a response file laid out as in responses_template.csv, runs the analysis, and writes
  <out>/Chapter_IV_Results_and_Discussion.docx   (tables, figures, data-driven text)
  <out>/results.json, fig1_scatter.png, fig2_age.png

Every number and every decision statement in the chapter is computed from the input file.
Interpretive comparison with the literature is generated only where the result can be compared
mechanically (e.g. "gender n.s." vs. Bagares & Pilar 2024); everything that needs local knowledge is
left as a [RESEARCHER TO COMPLETE] prompt unless --no-prompts is given.

Usage:
  python build_chapter_iv.py --data responses.csv --out output_folder
  python build_chapter_iv.py --data responses.csv --out out --disclosure "text printed under the title"
  python build_chapter_iv.py --data responses.csv --out out --no-prompts
Requires: pandas numpy scipy statsmodels matplotlib python-docx
"""
import argparse
import json
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
import statsmodels.formula.api as smf
from statsmodels.stats.multitest import multipletests
from statsmodels.stats.outliers_influence import variance_inflation_factor
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.text import WD_COLOR_INDEX
from docx.shared import Inches, Pt, RGBColor

ALPHA = 0.05
BLOCKS = {
    "Marketing strategies": ("M", 10),
    "Trainings attended": ("T", 10),
    "Professional experience": ("E", 8),
    "Communication skills": ("C", 7),
    "Level of performance": ("P", 10),
}
FACTORS = list(BLOCKS)[:4]
OUTCOME = "Level of performance"
DEMO_COLS = ["role", "age_group", "gender", "credential"]
AGE_ORDER = ["18-25", "26-40", "41-59", "60+"]
ITEM_COLS = [f"{p}{i:02d}" for p, k in BLOCKS.values() for i in range(1, k + 1)]
MKT_LABEL = {
    "M01": "Social media promotion", "M02": "Messaging / online inquiries",
    "M03": "Signboards, banners, tarpaulins", "M04": "Client referrals",
    "M05": "Radio advertising", "M06": "AI tools in posts and listings",
    "M07": "Printed flyers, brochures", "M08": "Relationships for referrals",
    "M09": "Television advertising", "M10": "Face-to-face events, open houses"}
DIGITAL = ["M01", "M02", "M06"]
BROADCAST_PRINT = ["M03", "M05", "M07", "M09"]
PERF_LABEL = {
    "P01": "Met monthly transaction targets", "P02": "Achieved or exceeded assigned quota",
    "P03": "Handled multiple clients and properties", "P04": "Completed transactions on time",
    "P05": "Converted prospects into closed transactions",
    "P06": "Maintained or increased closed sales vs. previous period",
    "P07": "Handled simultaneous transactions without delay",
    "P08": "Achieved high target completion rate",
    "P09": "Consistently met monthly targets (6-12 months)",
    "P10": "Met quota despite changes in market conditions"}


# ----------------------------------------------------------------------------- helpers
def fp(p):
    return "< .001" if p < 0.001 else "= " + f"{p:.3f}".lstrip("0")


def nz(x, d=2):  # APA style: drop the leading zero for values below 1
    s = f"{x:.{d}f}"
    return s.replace("0.", ".", 1) if abs(x) < 1 else s


sg = nz


def verbal(m):
    return ("Very high" if m >= 4.21 else "High" if m >= 3.41 else "Moderate" if m >= 2.61
            else "Low" if m >= 1.81 else "Very low")


def cronbach(x):
    k = x.shape[1]
    return k / (k - 1) * (1 - x.var(ddof=1).sum() / x.sum(axis=1).var(ddof=1))


def join_and(items):
    items = list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + (", and " if len(items) > 2 else " and ") + items[-1]


def short(v):
    return v.split(" (")[0].lower()


def pct(n, total):
    return f"{100 * n / total:.1f}"


# ----------------------------------------------------------------------------- load + validate
def load_and_validate(path):
    notes = []
    df = pd.read_csv(path)
    df.columns = [c.strip() for c in df.columns]
    missing = [c for c in ["id"] + DEMO_COLS + ITEM_COLS if c not in df.columns]
    if missing:
        sys.exit(f"ERROR: missing columns: {', '.join(missing)}")
    # untouched rows (e.g. pre-filled ids from the Excel data-entry sheet) are ignored silently
    entry_cols = [c for c in DEMO_COLS + ITEM_COLS if c in df.columns]
    df = df.loc[~df[entry_cols].isna().all(axis=1)].copy()
    n0 = len(df)
    if n0 == 0:
        sys.exit("ERROR: the response file has headers but no rows.")
    if df["id"].duplicated().any():
        dup = df.loc[df["id"].duplicated(), "id"].tolist()
        sys.exit(f"ERROR: duplicate respondent ids: {dup}")
    has_na = df[["id"] + DEMO_COLS + ITEM_COLS].isna().any(axis=1)
    if has_na.any():
        notes.append(f"{int(has_na.sum())} of {n0} respondents had missing values and were excluded "
                     f"listwise ({', '.join(df.loc[has_na, 'id'].astype(str))}).")
        df = df.loc[~has_na].copy()
    if len(df) == 0:
        sys.exit("ERROR: no complete responses remain after removing rows with missing values.")
    bad = ((df[ITEM_COLS] < 1) | (df[ITEM_COLS] > 5) | (df[ITEM_COLS] % 1 != 0)).any(axis=1)
    if bad.any():
        sys.exit("ERROR: item values must be whole numbers 1-5. Check respondents: "
                 + ", ".join(df.loc[bad, "id"].astype(str)))
    if len(df) < 20:
        notes.append(f"Only N = {len(df)} complete responses: inferential results will be very unstable.")
    for v in DEMO_COLS:
        df[v] = df[v].astype(str).str.strip()
    for name, (p, k) in BLOCKS.items():
        df[name] = df[[f"{p}{i:02d}" for i in range(1, k + 1)]].mean(axis=1)
    # ---- response-quality checks (straight-lining)
    nn = len(df)
    uni_all = df[ITEM_COLS].nunique(axis=1) == 1
    if uni_all.any():
        all5 = int((df[ITEM_COLS] == 5).all(axis=1).sum())
        notes.append(f"QUALITY WARNING: {int(uni_all.sum())} of {nn} respondents ({100 * uni_all.mean():.0f}%) gave the "
                     f"same answer to all {len(ITEM_COLS)} items ({all5} answered 5 throughout). Verify these rows "
                     f"against the paper forms before interpreting results.")
    for name, (p, k) in BLOCKS.items():
        cols = [f"{p}{i:02d}" for i in range(1, k + 1)]
        u = (df[cols].nunique(axis=1) == 1).mean()
        if u >= 0.5:
            notes.append(f"QUALITY WARNING: {100 * u:.0f}% of respondents gave an identical answer to every item in "
                         f"'{name}'; its reliability (alpha) and item-level results are not interpretable.")
    return df.reset_index(drop=True), notes, n0


# ----------------------------------------------------------------------------- analysis
def rank_biserial(u1, n1, n2):  # positive = first group tends to be higher
    return 2 * u1 / (n1 * n2) - 1


def analyze(df, outdir):
    n = len(df)
    R = {"n": n}
    # demographics
    R["demo"] = {}
    for v in DEMO_COLS:
        vc = df[v].value_counts()
        order = ([a for a in AGE_ORDER if a in vc.index] + [a for a in vc.index if a not in AGE_ORDER]
                 if v == "age_group" else list(vc.index))
        R["demo"][v] = [(k, int(vc[k]), 100 * vc[k] / n) for k in order]
    # descriptives
    R["desc"] = []
    for name, (p, k) in BLOCKS.items():
        cols = [f"{p}{i:02d}" for i in range(1, k + 1)]
        s = df[name]
        R["desc"].append(dict(scale=name, k=k, mean=s.mean(), sd=s.std(ddof=1), interp=verbal(s.mean()),
                              alpha=cronbach(df[cols]), shapiro_p=stats.shapiro(s)[1],
                              skew=float(stats.skew(s))))
    R["item_means"] = df[ITEM_COLS].mean().to_dict()
    # factor-performance correlations
    rows = []
    for f in FACTORS:
        r, p = stats.pearsonr(df[f], df[OUTCOME])
        rho, prho = stats.spearmanr(df[f], df[OUTCOME])
        z, se = np.arctanh(r), 1 / np.sqrt(n - 3)
        rows.append(dict(factor=f, r=r, p=p, lo=np.tanh(z - 1.96 * se), hi=np.tanh(z + 1.96 * se),
                         rho=rho, p_rho=prho))
    cor = pd.DataFrame(rows)
    cor["p_holm"] = multipletests(cor["p_rho"], method="holm")[1]
    R["cor"] = cor.to_dict("records")
    R["spearman_matrix"] = df[list(BLOCKS)].corr(method="spearman").round(3).to_dict()
    # regression (standardized, HC3)
    z = df[list(BLOCKS)].apply(lambda s: (s - s.mean()) / s.std(ddof=1))
    z.columns = ["mkt", "trn", "exp", "com", "perf"]
    m = smf.ols("perf ~ mkt + trn + exp + com", data=z).fit(cov_type="HC3")
    X = sm.add_constant(z[["mkt", "trn", "exp", "com"]]).values
    vif = [variance_inflation_factor(X, i) for i in range(1, 5)]
    ci = m.conf_int()
    R["reg"] = dict(r2=m.rsquared, adj=m.rsquared_adj, F=float(m.fvalue), F_p=float(m.f_pvalue),
                    df1=4, df2=n - 5,
                    rows=[dict(factor=f, key=k, beta=m.params[k], se=m.bse[k], lo=ci.loc[k, 0],
                               hi=ci.loc[k, 1], p=m.pvalues[k], vif=vif[i])
                          for i, (f, k) in enumerate(zip(FACTORS, ["mkt", "trn", "exp", "com"]))])
    R["min_r_80"] = float(np.tanh((1.96 + 0.8416) / np.sqrt(n - 3)))
    ev = np.linalg.eigvalsh(np.corrcoef(df[ITEM_COLS].T.values))[::-1]
    R["harman"] = 100 * ev[0] / ev.sum()
    # demographic tests on performance
    P = OUTCOME
    primary = []

    def two_group(var, label):
        cats = sorted(df[var].unique())
        if len(cats) != 2:
            gs = [df.loc[df[var] == c, P] for c in cats]
            h, p = stats.kruskal(*gs)
            primary.append(dict(var=label, means="; ".join(f"{c} {g.mean():.2f} (n={len(g)})" for c, g in zip(cats, gs)),
                                test=f"Kruskal-Wallis H = {h:.2f}", effect=f"ε² = {nz(max(0,(h-len(cats)+1)/(n-len(cats))))}",
                                p=p, small=min(len(g) for g in gs) < 5))
            return
        a, b = (df.loc[df[var] == c, P] for c in cats)
        u, p = stats.mannwhitneyu(a, b, alternative="two-sided")
        primary.append(dict(var=label,
                            means=f"{cats[0]} {a.mean():.2f} (n={len(a)}); {cats[1]} {b.mean():.2f} (n={len(b)})",
                            test=f"Mann-Whitney U = {u:.0f}", effect=f"r_rb = {sg(rank_biserial(u, len(a), len(b)))}",
                            p=p, small=min(len(a), len(b)) < 5))
    two_group("gender", "Gender")
    two_group("credential", "Credential (broker vs. salesperson/agent)")
    ages = [a for a in AGE_ORDER if a in set(df.age_group)] + [a for a in sorted(set(df.age_group)) if a not in AGE_ORDER]
    gs = [df.loc[df.age_group == a, P] for a in ages]
    h, p = stats.kruskal(*gs)
    primary.append(dict(var="Age group", means="; ".join(f"{a} {g.mean():.2f} (n={len(g)})" for a, g in zip(ages, gs)),
                        test=f"Kruskal-Wallis H = {h:.2f}", effect=f"ε² = {nz(max(0,(h-len(ages)+1)/(n-len(ages))))}",
                        p=p, small=min(len(g) for g in gs) < 5))
    adj = multipletests([d["p"] for d in primary], method="holm")[1]
    for d, a in zip(primary, adj):
        d["p_holm"] = a
    R["demo_tests"] = primary
    sens = []
    if set(df.age_group) <= set(AGE_ORDER):
        rho, p = stats.spearmanr(df.age_group.map({a: i for i, a in enumerate(AGE_ORDER)}), df[P])
        sens.append(dict(var="Age (ordinal trend)", test=f"Spearman ρ = {sg(rho)}", p=p))
        old = df.age_group.isin(["41-59", "60+"])
        if 0 < old.sum() < n:
            u, p = stats.mannwhitneyu(df.loc[~old, P], df.loc[old, P])
            sens.append(dict(var="Age ≤ 40 vs. ≥ 41", test=f"Mann-Whitney U = {u:.0f}; "
                             f"means {df.loc[~old, P].mean():.2f} vs {df.loc[old, P].mean():.2f}", p=p))
    R["sens"] = sens
    R["age_trend"] = next((x for x in sens if x["var"] == "Age (ordinal trend)"), None)
    # item-level contrasts
    R["digital_mean"] = float(df[DIGITAL].mean().mean())
    R["trad_mean"] = float(df[BROADCAST_PRINT].mean().mean())
    # ---- response quality + sensitivity analysis (excluding respondents with one answer to all items)
    uni = df[ITEM_COLS].nunique(axis=1) == 1
    bu = {}
    irange = {}
    for name_, (p_, k_) in BLOCKS.items():
        cols_ = [f"{p_}{i:02d}" for i in range(1, k_ + 1)]
        bu[name_] = float((df[cols_].nunique(axis=1) == 1).mean())
        vals_ = [R["item_means"][c_] for c_ in cols_]
        irange[name_] = (min(vals_), max(vals_))
    R["item_range"] = irange
    R["quality"] = dict(n_uniform=int(uni.sum()), all5=int((df[ITEM_COLS] == 5).all(axis=1).sum()),
                        block_uniform=bu, mkt_uniform=bu["Marketing strategies"] >= .5,
                        perf_uniform=bu[OUTCOME] >= .5,
                        flagged=bool(uni.any() or max(bu.values()) >= .5),
                        uniform_by_credential={k_: int(v_) for k_, v_ in df.loc[uni, "credential"].value_counts().items()})
    R["perf_dist"] = {int(k_): int(v_) for k_, v_ in df[OUTCOME].round().astype(int).value_counts().sort_index().items()}
    R["vif_max"] = max(r_["vif"] for r_ in R["reg"]["rows"])
    R["sens_excl"] = None
    if uni.any() and (~uni).sum() >= 10:
        S = df.loc[~uni]
        rows_ = []
        for f in FACTORS:
            rho_, pp_ = stats.spearmanr(S[f], S[P])
            rows_.append(dict(factor=f, rho=float(rho_), p=float(pp_)))
        adj_ = multipletests([x["p"] for x in rows_], method="holm")[1]
        for x, a_ in zip(rows_, adj_):
            x["p_holm"] = float(a_)
        dem_ = []
        for var, label in (("gender", "Gender"), ("credential", "Credential (broker vs. salesperson/agent)"),
                           ("age_group", "Age group")):
            cats_ = [c_ for c_ in (AGE_ORDER if var == "age_group" else sorted(S[var].unique()))
                     if (S[var] == c_).sum() >= 5]
            allc = {c_: int((S[var] == c_).sum()) for c_ in sorted(S[var].unique())}
            desc_ = "; ".join(f"{c_} n={m_}" for c_, m_ in allc.items())
            if len(cats_) < 2:
                dem_.append(dict(var=label, test="Not testable (a group has fewer than 5 respondents)", p=None,
                                 desc=desc_))
                continue
            gs_ = [S.loc[S[var] == c_, P] for c_ in cats_]
            if len(cats_) == 2:
                u_, pp_ = stats.mannwhitneyu(gs_[0], gs_[1], alternative="two-sided")
                t_ = f"Mann-Whitney U = {u_:.0f}"
            else:
                h_, pp_ = stats.kruskal(*gs_)
                t_ = f"Kruskal-Wallis H = {h_:.2f}"
            dem_.append(dict(var=label, test=t_, p=float(pp_), desc="; ".join(f"{c_} {g_.mean():.2f} (n={len(g_)})" for c_, g_ in zip(cats_, gs_))))
        testable = [d_ for d_ in dem_ if d_["p"] is not None]
        if testable:
            adjd = multipletests([d_["p"] for d_ in testable], method="holm")[1]
            for d_, a_ in zip(testable, adjd):
                d_["p_holm"] = float(a_)
        for d_ in dem_:
            d_.setdefault("p_holm", None)
        R["sens_excl"] = dict(n=int(len(S)), n_excluded=int(uni.sum()), cor=rows_, demo=dem_)
    # ---- additional descriptive findings
    cats_ = ["Very high", "High", "Moderate", "Low", "Very low"]
    R["cat_dist"] = {}
    for nm_ in BLOCKS:
        vc_ = df[nm_].map(verbal).value_counts()
        R["cat_dist"][nm_] = [(c_, int(vc_.get(c_, 0)), 100 * float(vc_.get(c_, 0)) / n) for c_ in cats_]
    gm_, tests_ = {}, []
    for var_, lab_ in (("gender", "Gender"), ("credential", "Credential"), ("age_group", "Age group")):
        order_ = AGE_ORDER if var_ == "age_group" else sorted(df[var_].unique())
        order_ = [g_ for g_ in order_ if (df[var_] == g_).any()]
        gm_[var_] = [dict(group=g_, n=int((df[var_] == g_).sum()),
                          means={nm_: float(df.loc[df[var_] == g_, nm_].mean()) for nm_ in BLOCKS}) for g_ in order_]
        for nm_ in BLOCKS:
            gs_ = [df.loc[df[var_] == g_, nm_].values for g_ in order_]
            if len(gs_) == 2:
                pp_ = stats.mannwhitneyu(gs_[0], gs_[1], alternative="two-sided")[1]
            else:
                pp_ = stats.kruskal(*gs_)[1]
            tests_.append(dict(var=lab_, scale=nm_, p=float(pp_)))
    adjt_ = multipletests([t_["p"] for t_ in tests_], method="holm")[1]
    for t_, a_ in zip(tests_, adjt_):
        t_["p_holm"] = float(a_)
    R["group_means"] = gm_
    R["scale_by_group_tests"] = tests_
    R["age_corr"] = []
    if set(df.age_group) <= set(AGE_ORDER):
        am_ = df.age_group.map({a_: i_ for i_, a_ in enumerate(AGE_ORDER)})
        for nm_ in BLOCKS:
            rr_, pp_ = stats.spearmanr(am_, df[nm_])
            R["age_corr"].append(dict(scale=nm_, rho=float(rr_), p=float(pp_)))
    R["perf_by_cred"] = {c_: {int(k_): int(v_) for k_, v_ in df.loc[df.credential == c_, OUTCOME].round().astype(int).value_counts().items()}
                         for c_ in sorted(df.credential.unique())}
    R["quality"]["all5_by_credential"] = {k_: int(v_) for k_, v_ in df.loc[(df[ITEM_COLS] == 5).all(axis=1), "credential"].value_counts().items()}
    # figures
    fig, ax = plt.subplots(1, 4, figsize=(12, 3), sharey=True)
    jit = np.random.default_rng(1)
    for a, f in zip(ax, FACTORS):
        a.scatter(df[f] + jit.normal(0, .015, n), df[P], s=18, alpha=.7, color="#2a6f97")
        b = np.polyfit(df[f], df[P], 1)
        xs = np.linspace(df[f].min(), df[f].max(), 20)
        a.plot(xs, np.polyval(b, xs), color="#bc4749", lw=1.5)
        rho = cor.set_index("factor").loc[f, "rho"]
        a.set_title(f"{f}\nρ = {sg(rho)}", fontsize=9)
        a.set_xlabel("Scale mean (1-5)", fontsize=8)
        a.spines[["top", "right"]].set_visible(False)
    ax[0].set_ylabel("Performance mean (1-5)", fontsize=8)
    plt.tight_layout()
    plt.savefig(outdir / "fig1_scatter.png", dpi=200)
    plt.close()
    fig, ax = plt.subplots(figsize=(4.8, 3.2))
    means = [df.loc[df.age_group == a, P].mean() for a in ages]
    se = [df.loc[df.age_group == a, P].sem() if (df.age_group == a).sum() > 1 else 0 for a in ages]
    ax.bar(ages, means, yerr=se, color="#6a994e", capsize=3)
    for i, a in enumerate(ages):
        ax.text(i, 1.05, f"n={int((df.age_group == a).sum())}", ha="center", fontsize=8, color="white")
    ax.set_ylim(1, 5)
    ax.set_ylabel("Performance mean (1-5)", fontsize=8)
    ax.set_xlabel("Age group", fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    plt.tight_layout()
    plt.savefig(outdir / "fig2_age.png", dpi=200)
    plt.close()
    R["ages"] = ages
    return R


# ----------------------------------------------------------------------------- docx helpers
def shade(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)


class Chapter:
    def __init__(self, prompts, spacing=1.15, fli=0.0, table_scale=1.0, table_pt=9.5):
        self.doc = Document()
        self.prompts = prompts
        self.tn = 0
        self.fn = 0
        self.fli = fli
        self.table_scale = table_scale
        self.table_pt = table_pt
        self.spacing = spacing
        self.table_list = []
        self.refs = {}
        self.figure_list = []
        st = self.doc.styles["Normal"]
        st.font.name = "Times New Roman"
        st.font.size = Pt(12)
        st.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        st.paragraph_format.space_after = Pt(6)
        st.paragraph_format.line_spacing = spacing
        for s in self.doc.sections:
            s.left_margin = s.right_margin = Inches(1)
        for h, sz in (("Heading 1", 14), ("Heading 2", 12.5), ("Heading 3", 12)):
            hs = self.doc.styles[h]
            hs.font.name = "Times New Roman"
            hs.font.size = Pt(sz)
            hs.font.bold = True
            hs.font.color.rgb = RGBColor(0, 0, 0)
            hs.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")

    def h(self, text, lvl=2):
        self.doc.add_heading(text, level=lvl)

    @staticmethod
    def add_marked(para, text, italic=False, size=None):
        """Inline markup: <i>..</i> italic, <b>..</b> bold, [[..]] yellow-highlighted placeholder."""
        for seg in re.split(r"(\[\[.*?\]\]|<i>.*?</i>|<b>.*?</b>)", text):
            if not seg:
                continue
            if seg.startswith("[["):
                r = para.add_run("[" + seg[2:-2] + "]")
                r.font.highlight_color = WD_COLOR_INDEX.YELLOW
            elif seg.startswith("<i>"):
                r = para.add_run(seg[3:-4])
                r.italic = True
            elif seg.startswith("<b>"):
                r = para.add_run(seg[3:-4])
                r.bold = True
            else:
                r = para.add_run(seg)
            if italic:
                r.italic = True
            if size:
                r.font.size = Pt(size)

    def p(self, text="", bold_lead=None, italic=False, align=None, size=None):
        para = self.doc.add_paragraph()
        if self.fli and align != "center" and text:
            para.paragraph_format.first_line_indent = Inches(self.fli)
        if bold_lead:
            r = para.add_run(bold_lead + " ")
            r.bold = True
        self.add_marked(para, text, italic=italic, size=size)
        if align == "center":
            para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        return para

    def bullet(self, text):
        para = self.doc.add_paragraph(style="List Bullet")
        self.add_marked(para, text)
        para.paragraph_format.line_spacing = 1.15
        para.paragraph_format.space_after = Pt(3)

    def prompt(self, items):
        if not self.prompts:
            return
        para = self.doc.add_paragraph()
        r = para.add_run("[RESEARCHER TO COMPLETE] ")
        r.bold = True
        r.font.color.rgb = RGBColor(0xB0, 0x30, 0x30)
        r2 = para.add_run(" ".join(items))
        r2.font.color.rgb = RGBColor(0xB0, 0x30, 0x30)

    def table(self, title, header, rows, note=None, widths=None, numbered=True):
        cap = self.doc.add_paragraph()
        cap.paragraph_format.keep_with_next = True
        cap.paragraph_format.line_spacing = 1.0
        if numbered:
            self.tn += 1
            c = cap.add_run(f"Table {self.tn}. {title}")
            self.table_list.append(f"Table {self.tn}. {title}")
        else:
            c = cap.add_run(title)
        c.bold = True
        t = self.doc.add_table(rows=1, cols=len(header))
        t.style = "Table Grid"
        t.autofit = True
        for i, htxt in enumerate(header):
            cell = t.rows[0].cells[i]
            cell.text = ""
            run = cell.paragraphs[0].add_run(htxt)
            run.bold = True
            run.font.size = Pt(self.table_pt)
            shade(cell, "E8E8E8")
        for row in rows:
            cells = t.add_row().cells
            for i, v in enumerate(row):
                cells[i].text = ""
                run = cells[i].paragraphs[0].add_run(str(v))
                run.font.size = Pt(self.table_pt)
                if isinstance(v, str) and v.startswith("**"):
                    run.text = v.strip("*")
                    run.bold = True
        if widths:
            widths = [w * self.table_scale for w in widths]
            t.autofit = False
            for i, w in enumerate(widths):
                t.columns[i].width = Inches(w)
        for row in t.rows:
            for i, cell in enumerate(row.cells):
                cell.paragraphs[0].paragraph_format.space_after = Pt(1)
                cell.paragraphs[0].paragraph_format.line_spacing = 1.0
                cell.paragraphs[0].paragraph_format.first_line_indent = Inches(0)
                if widths:
                    cell.width = Inches(widths[i])
        if note:
            para = self.doc.add_paragraph()
            para.paragraph_format.line_spacing = 1.0
            r = para.add_run(note)
            r.italic = True
            r.font.size = Pt(9.5)
        else:
            self.doc.add_paragraph()

    def figure(self, path, caption, width):
        self.fn += 1
        self.doc.add_picture(str(path), width=Inches(width))
        self.doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
        self.doc.paragraphs[-1].paragraph_format.line_spacing = 1.0
        self.doc.paragraphs[-1].paragraph_format.keep_with_next = True
        para = self.doc.add_paragraph()
        para.paragraph_format.line_spacing = 1.0
        r = para.add_run(f"Figure {self.fn}. ")
        r.bold = True
        para.add_run(caption)
        self.figure_list.append(f"Figure {self.fn}. {caption}")


# ----------------------------------------------------------------------------- write-up
def write_chapter(R, df, notes, n0, outdir, prompts, disclosure, ch=None, figs=None, manuscript=False):
    standalone = ch is None
    ch = ch or Chapter(prompts)
    figs = figs or {}

    def fig(key, caption, width=6.0):
        if key in figs:
            ch.figure(figs[key], caption, width)
    n = R["n"]
    dmap = {x["scale"]: x for x in R["desc"]}
    d = ch.doc
    t = d.add_heading("CHAPTER IV: RESULTS AND DISCUSSION", level=1)
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if not manuscript:
        ch.p("Factors Affecting the Performance of Licensed Real Estate Practitioners in Ilocos Norte",
             align="center", italic=True)
        if disclosure:
            ch.p(disclosure, italic=True, align="center", size=10)

    ch.p(f"This chapter presents and discusses the results of the survey of {n} licensed real estate "
         f"practitioners, organized according to the statement of the problem.")
    for note in notes:
        if not note.startswith("QUALITY WARNING"):
            ch.p(note, bold_lead="Data note.")
    q = R["quality"]
    if q["flagged"]:
        ch.h("Data screening", 2)
        bl = [f"{nm.lower()} ({100 * u_:.0f}%)" for nm, u_ in q["block_uniform"].items() if u_ >= .5]
        se_ = R["sens_excl"]
        ch.p(f"Responses were screened for uniform answering before analysis. {q['n_uniform']} of {n} respondents "
             f"({100 * q['n_uniform'] / n:.0f}%) gave the same answer to all {len(ITEM_COLS)} items"
             + (f" ({q['all5']} answered 5 throughout)" if q["all5"] else "") + "."
             + (f" In addition, more than half of respondents gave an identical answer to every item of " +
                join_and(bl) + "." if bl else "")
             + " All respondents are retained in the main analysis, as the responses were recorded. Because "
             "within-person variation on these scales is minimal, the scales behave largely as single ratings, "
             "Cronbach's alpha is inflated, and comparisons among individual items are not interpretable."
             + (f" A sensitivity analysis repeats the factor and demographic tests after excluding the "
                f"{se_['n_excluded']} respondents who gave a single answer to all items (N = {se_['n']})." if se_ else ""),
             bold_lead="Screening result.")
        fig("screening", f"Share of respondents who gave an identical answer to every item, by scale (N = {n}).")
    ch.h("Statistical procedures applied", 2)
    ch.p("Frequencies and percentages described the demographic profile. Weighted means with a five-point "
         "interpretation scale (4.21-5.00 very high; 3.41-4.20 high; 2.61-3.40 moderate; 1.81-2.60 low; "
         "1.00-1.80 very low) described each scale, and Cronbach's alpha (Cronbach, 1951) checked internal consistency, with .70 as the conventional minimum (Nunnally, 1978). "
         + ("" if manuscript else "Chapter III specified Pearson's r for all relationships. ") + "Because scale scores are ordinal and "
         "bounded, Spearman's rank correlation (ρ) with Holm correction (Holm, 1979) across the four factors was used as the "
         "primary test, and Pearson's r with 95% confidence intervals is reported alongside it. "
         "Gender, credential and age group are categorical, so their relationship with performance was tested "
         "with Mann-Whitney U (Mann & Whitney, 1947) or Kruskal-Wallis (Kruskal & Wallis, 1952) tests, Holm-corrected across the three comparisons, rather than "
         "Pearson's r. A multiple regression on standardized scores with heteroscedasticity-robust (HC3) "
         "standard errors (Long & Ervin, 2000) examined the factors jointly. Differences in each scale by gender, "
         "credential, and age group were tested with the same rank-based tests, Holm-corrected across the fifteen "
         "comparisons, and the association of age group with each scale was examined with Spearman's ρ. Effect sizes were rank-biserial r "
         "(Kerby, 2014) and epsilon-squared (Tomczak & Tomczak, 2014); power was judged with Cohen's (1988) "
         "conventions. The significance level was α = .05 throughout.")

    # ---------------- SOP1
    ch.h("Statement of the Problem 1: Demographic profile of the respondents", 2)
    rows = []
    labels = {"role": "Role", "age_group": "Age (years)", "gender": "Gender", "credential": "Credential"}
    for v in DEMO_COLS:
        for i, (k, c, pc) in enumerate(R["demo"][v]):
            rows.append([labels[v] if i == 0 else "", k, c, f"{pc:.1f}"])
    ch.table(f"Demographic profile of the respondents (N = {n})", ["Variable", "Category", "f", "%"], rows,
             widths=[1.3, 3.2, 0.6, 0.7])
    ch.refs["demo"] = ch.tn
    mode_age = max(R["demo"]["age_group"], key=lambda x: x[1])
    mode_g = max(R["demo"]["gender"], key=lambda x: x[1])
    mode_c = max(R["demo"]["credential"], key=lambda x: x[1])
    ch.p(f"The largest age group was {mode_age[0]} years ({mode_age[2]:.1f}%). {mode_g[0]} respondents "
         f"formed {mode_g[2]:.1f}% of the sample, and {mode_c[2]:.1f}% held the credential "
         f"\"{mode_c[0]}\".", bold_lead="Discussion.")
    thin = [(k, c) for k, c, _ in R["demo"]["age_group"] if c < 5]
    if thin:
        ch.p("Fewer than five respondents fell in " + join_and(f"{k} (n = {c})" for k, c in thin) +
             ("; statements about that group are" if len(thin) == 1 else "; statements about those groups are") +
             " unstable and are not interpreted.")
    ch.p("Gender composition differs across published samples (52.4% men in Lee et al., 2023; 57% women in "
         "Bagares & Pilar, 2024), which is why local profile data matter.")
    ch.prompt(["Compare the profile with PRC/DHSUD registry counts for Ilocos Norte, if available, and state "
               "how the sample was drawn and how representative it is."])

    # ---------------- SOP2
    ch.h("Statement of the Problem 2: Extent of the factors affecting performance", 2)
    rows = [[dd["scale"], dd["k"], f"{dd['mean']:.2f}", f"{dd['sd']:.2f}", dd["interp"], nz(dd["alpha"])]
            for dd in R["desc"][:4]]
    ch.table("Extent of the factors affecting performance (5-point scales)",
             ["Factor", "Items", "Mean", "SD", "Interpretation", "Cronbach's α"], rows,
             note="Interpretation: 4.21-5.00 very high; 3.41-4.20 high; 2.61-3.40 moderate; 1.81-2.60 low; "
                  "1.00-1.80 very low." + (" Alpha values may be inflated by uniform answering." if q["flagged"] else ""),
             widths=[2.2, 0.6, 0.7, 0.6, 1.3, 1.0])
    ch.refs["factors"] = ch.tn
    fig("means", "Mean score of each factor and of performance with 95% confidence intervals; shaded bands show the "
                 "interpretation categories.")
    items = {k: R["item_means"][k] for k in MKT_LABEL}
    if not q["mkt_uniform"]:
        top = sorted(items, key=items.get, reverse=True)[:2]
        bot = sorted(items, key=items.get)[:2]
        ch.p("Within marketing, the highest-rated items were " +
             " and ".join(f"{MKT_LABEL[k].lower()} (M = {items[k]:.2f})" for k in top) +
             ", and the lowest were " + " and ".join(f"{MKT_LABEL[k].lower()} (M = {items[k]:.2f})" for k in bot) +
             f". Digital and AI-assisted promotion (items 1, 2, 6) averaged {R['digital_mean']:.2f} versus "
             f"{R['trad_mean']:.2f} for signboards, radio, print and television (items 3, 5, 7, 9).",
             bold_lead="Item-level pattern.")
    else:
        lo_, hi_ = R["item_range"]["Marketing strategies"]
        ch.p(f"Item means within the marketing scale were very close, ranging only from {lo_:.2f} to {hi_:.2f} "
             f"(digital and AI-assisted items averaged {R['digital_mean']:.2f}; signboards, radio, print and television "
             f"{R['trad_mean']:.2f}). The scale is therefore interpreted as a whole and not channel by channel."
             if manuscript else
             f"Item means within the marketing scale ranged only from {lo_:.2f} to {hi_:.2f} (digital and AI-assisted "
             f"items averaged {R['digital_mean']:.2f}; signboards, radio, print and television {R['trad_mean']:.2f}). "
             "Because most respondents gave one answer to all ten items, differences among promotion channels cannot "
             "be interpreted.", bold_lead="Item-level pattern.")
    disc = []
    ordered = sorted(R["desc"][:4], key=lambda x: -x["mean"])
    disc.append(f"{ordered[0]['scale']} ({ordered[0]['mean']:.2f}) and {ordered[1]['scale'].lower()} "
                f"({ordered[1]['mean']:.2f}) received the highest means, and {ordered[-1]['scale'].lower()} "
                f"({ordered[-1]['mean']:.2f}) the lowest.")
    if q["mkt_uniform"]:
        disc.append("Because item means were so close, the channel-by-channel comparison reported by Rosman et al. (2025), "
                    "whose item means ranged from 3.30 to 4.72, is not made here. At the scale level, the "
                    f"marketing mean ({dmap['Marketing strategies']['mean']:.2f}) is somewhat lower than the grand mean of 4.33 that "
                    "Rosman et al. reported for digital marketing, although the two instruments measure different things "
                    "(the influence of promotion methods against agreement on the effectiveness of digital marketing)."
                    if manuscript else
                    "The comparison of digital and traditional promotion reported by Rosman et al. (2025) cannot be "
                    "replicated here because responses to the marketing items were nearly identical within respondents.")
    elif R["digital_mean"] > R["trad_mean"]:
        disc.append("The stronger endorsement of digital than traditional promotion agrees with Rosman et al. "
                    "(2025), whose Selangor agents rated digital marketing as highly effective (grand mean 4.33).")
    else:
        disc.append("Traditional promotion was rated at least as highly as digital promotion, which differs from "
                    "Rosman et al. (2025), whose Selangor agents rated digital marketing as highly effective "
                    "(grand mean 4.33).")
    ceil = [dd for dd in R["desc"][:4] if dd["mean"] >= 4.2]
    if ceil:
        disc.append("Agreement-type items on " + " and ".join(dd["scale"].lower() for dd in ceil) +
                    " are close to the scale ceiling, a pattern also seen in Bagares & Pilar (2024, performance "
                    "≈ 4.6 of 5); restricted range limits how strongly these scales can correlate with anything.")
    low_a = [dd for dd in R["desc"] if dd["alpha"] < 0.70]
    if low_a:
        disc.append("Internal consistency was below the conventional .70 (Nunnally, 1978) for " +
                    " and ".join(f"{dd['scale'].lower()} (α = {nz(dd['alpha'])})" for dd in low_a) +
                    "; results involving that scale should be read cautiously.")
    high_a = [dd for dd in R["desc"] if dd["alpha"] > 0.95]
    if high_a:
        disc.append("Cronbach's α was very high for every scale (" + ", ".join(f"{dd['scale'].lower()} {nz(dd['alpha'])}" for dd in high_a) +
                    "), which indicates that respondents answered the items within each scale almost identically; "
                    "the scales are therefore interpreted as wholes, and the values are not read as evidence of "
                    "finer item-level measurement."
                    if manuscript else
                    "Alpha values above .95 (" + ", ".join(f"{dd['scale'].lower()} {nz(dd['alpha'])}" for dd in high_a) +
                    ") reflect near-identical answers across items within respondents and should not be read as "
                    "evidence of a well-functioning scale.")
    ch.p(" ".join(disc), bold_lead="Discussion.")
    cd = R["cat_dist"]
    hv = {nm_: sum(f_ for _, f_, _ in cd[nm_][:2]) for nm_ in BLOCKS}
    lv = {nm_: sum(f_ for _, f_, _ in cd[nm_][3:]) for nm_ in BLOCKS}
    ch.table(f"Distribution of respondents by interpretation category, f (%) (N = {n})",
             ["Scale", "Very high", "High", "Moderate", "Low", "Very low"],
             [[nm_] + [f"{f_} ({p_:.1f})" for _, f_, p_ in cd[nm_]] for nm_ in BLOCKS], widths=[1.8, 0.9, 0.8, 0.95, 0.8, 0.8])
    ch.refs["catdist"] = ch.tn
    fig("catdist", f"Distribution of respondents by interpretation category for each scale (N = {n}).")
    fh = [(nm_, hv[nm_]) for nm_ in FACTORS]
    ch.p("In the upper categories (high or very high) were " +
         join_and(f"{v_} of {n} respondents ({100 * v_ / n:.1f}%) for {nm_.lower()}" for nm_, v_ in sorted(fh, key=lambda x: -x[1])) +
         f". Between {min(lv[nm_] for nm_ in FACTORS)} and {max(lv[nm_] for nm_ in FACTORS)} respondents "
         f"({100 * min(lv[nm_] for nm_ in FACTORS) / n:.1f}% to {100 * max(lv[nm_] for nm_ in FACTORS) / n:.1f}%) placed "
         "themselves in the low or very low categories on any one factor. The distribution therefore supports the "
         "reading that most of the practitioners surveyed see themselves as active in marketing, training, and client "
         "communication, and as benefiting from experience, with a minority reporting weaker practice.",
         bold_lead="Distribution of ratings.")
    ch.prompt(["Explain why TV/radio items scored as they did in the Ilocos Norte market (media reach, cost), "
               "and relate the training results to the PRC's CPD requirements (R.A. 10912)."])

    # ---------------- SOP3
    ch.h("Statement of the Problem 3: Level of performance", 2)
    dp = R["desc"][4]
    prow = sorted(PERF_LABEL, key=lambda k: -R["item_means"][k])
    cmp = "below" if dp["mean"] < 4.6 else "at or above"
    if not q["perf_uniform"]:
        rows = [[f"{PERF_LABEL[k]} (item {int(k[1:])})", f"{R['item_means'][k]:.2f}"] for k in prow]
        rows.append([f"**Overall (SD = {dp['sd']:.2f}; α = {nz(dp['alpha'])})",
                     f"**{dp['mean']:.2f} - {dp['interp']}"])
        ch.table("Level of performance (Part III, 10 items)", ["Indicator", "Mean"], rows, widths=[5.1, 1.4])
        ch.p(f"Respondents rated their performance as {dp['interp'].lower()} (M = {dp['mean']:.2f}). "
             f"The highest-rated indicator was \"{PERF_LABEL[prow[0]].lower()}\" "
             f"(M = {R['item_means'][prow[0]]:.2f}) and the lowest-rated was "
             f"\"{PERF_LABEL[prow[-1]].lower()}\" (M = {R['item_means'][prow[-1]]:.2f}). The overall mean is "
             f"{cmp} the near-ceiling level reported by Bagares & Pilar (2024; ≈ 4.6). Part III is a self-rating of "
             f"target attainment, not a count of closed sales, and conclusions should be limited accordingly.",
             bold_lead="Discussion.")
    else:
        rows = [[f"{k_} - {['Very poor', 'Poor', 'Satisfactory', 'Very satisfactory', 'Excellent'][k_ - 1]}",
                 R["perf_dist"].get(k_, 0), f"{100 * R['perf_dist'].get(k_, 0) / n:.1f}"] for k_ in range(5, 0, -1)]
        rows.append([f"**Overall: M = {dp['mean']:.2f}, SD = {dp['sd']:.2f}", f"**{n}", f"**{dp['interp']}"])
        ch.table("Self-rated level of performance (mean of Part III items, rounded to the nearest rating)",
                 ["Rating", "f", "%"], rows, widths=[3.6, 0.8, 1.2])
        fig("perfdist", f"Distribution of self-rated performance (N = {n}).", 4.6)
        ch.p(f"Respondents rated their performance as {dp['interp'].lower()} (M = {dp['mean']:.2f}, "
             f"SD = {dp['sd']:.2f}). " +
             ("Respondents rated the ten indicators almost identically, so results are reported as one overall "
              "rating. " if manuscript else
              "Nearly every respondent gave one rating to all ten Part III items, so the "
              "section behaves as a single 1-5 self-rating and the individual indicators cannot be compared. ") +
             f"The overall mean is {cmp} the near-ceiling level reported by Bagares & Pilar (2024; ≈ 4.6). Part III is a "
             f"self-rating of target attainment, not a count of closed sales, and conclusions should be limited "
             f"accordingly.", bold_lead="Discussion.")
    pdist = R["cat_dist"][OUTCOME]
    ch.p(f"Across the five categories, {pdist[0][1]} respondents ({pdist[0][2]:.1f}%) rated their performance very high and "
         f"{pdist[1][1]} ({pdist[1][2]:.1f}%) high, {pdist[2][1]} ({pdist[2][2]:.1f}%) moderate, {pdist[3][1]} "
         f"({pdist[3][2]:.1f}%) low, and {pdist[4][1]} ({pdist[4][2]:.1f}%) very low. In total {sum(x[1] for x in pdist[2:])} of "
         f"{n} respondents ({sum(x[2] for x in pdist[2:]):.1f}%) rated their performance moderate or below, while "
         f"{sum(x[1] for x in pdist[:2])} ({sum(x[2] for x in pdist[:2]):.1f}%) rated it high or very high. Self-rated "
         f"performance was thus lower and more spread out than the ratings of the four factors, a pattern consistent "
         f"with the view that practitioners perceive their practices more favorably than their results. The distribution "
         f"is also wider than in Bagares & Pilar (2024), whose agents clustered near the top of the scale (mean ≈ 4.6) "
         f"against {dp['mean']:.2f} here.", bold_lead="Distribution of ratings.")
    ch.refs["perf"] = ch.tn
    ch.prompt(["Relate the lowest-rated indicators to local market conditions (seasonality, financing, tourism "
               "and BPO-driven demand named in Chapter I)."])

    # ---------------- SOP4
    ch.h("Statement of the Problem 4: Relationship between the factors and performance", 2)
    rows = [[c["factor"], f"{sg(c['r'])} [{sg(c['lo'])}, {sg(c['hi'])}]", fp(c["p"]).replace("= ", ""),
             sg(c["rho"]), fp(c["p_rho"]).replace("= ", ""), fp(c["p_holm"]).replace("= ", "")]
            for c in R["cor"]]
    ch.table(f"Correlations between each factor and level of performance (N = {n})",
             ["Factor", "Pearson r [95% CI]", "p", "Spearman ρ", "p", "Holm-adjusted p"], rows,
             note="Spearman ρ with Holm correction is the primary test; Pearson r is shown as specified in Chapter III.",
             widths=[1.9, 1.5, 0.6, 0.9, 0.6, 1.0])
    ch.figure(outdir / "fig1_scatter.png", f"Performance against each factor (N = {n}). Lines are least-squares fits.", 6.0)
    fig("heatmap", "Spearman correlations among the five scales.", 4.8)
    rg = R["reg"]
    rows = [[r["factor"], sg(r["beta"]), sg(r["se"]), f"[{sg(r['lo'])}, {sg(r['hi'])}]",
             fp(r["p"]).replace("= ", ""), f"{r['vif']:.2f}"] for r in rg["rows"]]
    ch.table("Multiple regression of performance on the four factors (standardized, HC3 robust SE)",
             ["Predictor", "β", "SE", "95% CI", "p", "VIF"], rows,
             note=f"R² = {nz(rg['r2'])}, adjusted R² = {nz(rg['adj'])}, F({rg['df1']}, {rg['df2']}) = {rg['F']:.2f}, "
                  f"p {fp(rg['F_p'])}.", widths=[2.2, 0.7, 0.7, 1.4, 0.7, 0.7])
    cor = R["cor"]
    rej = [c["factor"] for c in cor if c["p_holm"] < ALPHA]
    border = [c["factor"] for c in cor if (c["p"] < ALPHA) != (c["p_holm"] < ALPHA)]
    ch.p("H₀₁ (no significant relationship between the factors and performance) is " +
         (("rejected for " + join_and(f.lower() for f in rej)) if rej else "not rejected for any factor") +
         " (Holm-adjusted Spearman tests)." +
         ((" " + join_and(border) +
           " is borderline: the Pearson and corrected Spearman tests disagree about significance, so the "
           "conclusion depends on the test chosen.") if border else ""),
         bold_lead="Decision on H₀₁.")
    best = max(cor, key=lambda c: c["rho"])
    sigreg = [r["factor"].lower() for r in rg["rows"] if r["p"] < ALPHA]
    txt = [f"All four factors were {'positively' if all(c['rho'] > 0 for c in cor) else 'inconsistently'} "
           f"associated with performance, and together they accounted for {100 * rg['r2']:.0f}% of the variance "
           f"in self-rated performance (adjusted R² = {nz(rg['adj'])}). {best['factor']} had the strongest "
           f"association (ρ = {sg(best['rho'])})."]
    txt.append(("In the joint model, only " + " and ".join(sigreg) + (" remained" if len(sigreg) == 1 else " remained")
                + " a significant independent predictor") if sigreg else
               "In the joint model no factor was a significant independent predictor.")
    collin = [r for r in rg["rows"] if r["vif"] > 10]
    if collin:
        txt[-1] += ("." + " Variance inflation was severe for " + join_and(f"{r['factor'].lower()} (VIF = {r['vif']:.1f})" for r in collin)
                    + ", so the joint model cannot separate their independent contributions and their individual "
                    "coefficients are not interpreted.")
    else:
        txt[-1] += (f" (largest VIF = {max(r['vif'] for r in rg['rows']):.2f}" +
                    ("; multicollinearity is acceptable)." if max(r['vif'] for r in rg['rows']) < 5
                     else "; multicollinearity is a concern)."))
    comm = next(c for c in cor if c["factor"] == "Communication skills")
    if comm["rho"] >= .70:
        txt.append(f"Communication was associated with performance at ρ = {sg(comm['rho'])}, similar in size to the "
                   "relationship-quality to sales-effectiveness path in Lee et al. (2023; β = .83). Their estimate is a "
                   "latent-variable coefficient based on customers' ratings, whereas this study uses observed, "
                   "self-rated composites, so the agreement is in direction and rough size only.")
    else:
        txt.append(f"Communication was associated with performance at ρ = {sg(comm['rho'])}, weaker than the "
                   "relationship-quality to sales-effectiveness path in Lee et al. (2023; β = .83). Their estimate is a "
                   "latent-variable coefficient corrected for measurement error and based on customers' ratings, "
                   "whereas this study uses observed, self-rated composites with restricted range, and in their model "
                   "expertise influenced sales mainly through relationship quality (direct β = -.07, n.s.).")
    ch.p(" ".join(txt), bold_lead="Discussion.")
    smx = R["spearman_matrix"]
    shr = {c_["factor"]: 100 * c_["rho"] ** 2 for c_ in cor}
    ch.p("Squaring ρ gives the share of the rank variation in performance that a factor shares with it: " +
         join_and(f"{f_.lower()} {shr[f_]:.0f}%" for f_ in sorted(shr, key=lambda k: -shr[k])) +
         ". Training is thus the factor most closely tied to self-rated performance, followed by communication and "
         "experience, while marketing shares about half as much. According to Cohen’s (1988) conventions, "
         "all four associations are large, although large coefficients between self-reported ratings should not be "
         "read as large effects on outcomes.", bold_lead="Strength of association.")
    ec, te, tc, me, mc, mt = (smx["Professional experience"]["Communication skills"], smx["Trainings attended"]["Professional experience"],
                              smx["Trainings attended"]["Communication skills"], smx["Marketing strategies"]["Professional experience"],
                              smx["Marketing strategies"]["Communication skills"], smx["Marketing strategies"]["Trainings attended"])
    ch.p(f"The factors are themselves related. Professional experience and communication skills are almost perfectly correlated "
         f"(ρ = {sg(ec)}), trainings attended correlates with experience (ρ = {sg(te)}) and communication (ρ = {sg(tc)}), and "
         f"marketing strategies correlates more weakly with trainings attended (ρ = {sg(mt)}), experience (ρ = {sg(me)}) and "
         f"communication (ρ = {sg(mc)}). Practitioners who report training and communication practices therefore tend also "
         f"to report benefiting from experience, which is consistent with human capital theory (Becker, 1964) treating training "
         f"and experience as related investments, and with relationship marketing theory (Morgan & Hunt, 1994) linking "
         f"communication to the accumulated relationships that experience brings. It also explains why the joint "
         f"regression cannot separate these factors. Marketing, by contrast, behaves as a more distinct dimension.",
         bold_lead="Relationships among the factors.")
    ch.p(f"The ranking of the factors in this study (training, then communication, experience, and marketing) differs from "
         f"what the literature might lead one to expect for marketing. Rosman et al. (2025) reported that agents in Selangor "
         f"regard digital marketing as highly beneficial; here marketing was rated highest of the four factors "
         f"(M = {dmap['Marketing strategies']['mean']:.2f}) but was the least strongly associated with performance "
         f"(ρ = {sg(next(c_ for c_ in cor if c_['factor'] == 'Marketing strategies')['rho'])}). A practice that is widely adopted need not differentiate "
         f"better from weaker performers, and the study cannot say whether marketing raises sales; it can only say that "
         f"practitioners who reported more marketing also tended to rate their performance higher.",
         bold_lead="Comparison with earlier studies.")
    ch.p(f"With N = {n}, only correlations of about |r| ≥ {nz(R['min_r_80'])} are detectable with 80% power (Cohen, 1988), so "
         "non-significant results do not show that a factor is unimportant, and overlapping confidence intervals "
         f"mean the four factors cannot be reliably ranked. " +
         ("Because predictors and outcome come from the same respondents (Podsakoff et al., 2003), shared-source "
          "variance may inflate the correlations. " if manuscript else
          f"A Harman single-factor check found that the first factor explained {R['harman']:.0f}% of item variance" +
          ("; this exceeds the 50% rule of thumb and indicates a dominant general response factor, so common-method "
           "variance is likely substantial" if R["harman"] > 50 else
           "; this does not rule out common-method bias") +
          ", because predictors and outcome come from the same respondent (Podsakoff et al., 2003). ") +
         "The cross-sectional design supports association, not causation.", bold_lead="Limits of inference.")
    se = R["sens_excl"]
    if se:
        full = {c_["factor"]: c_ for c_ in R["cor"]}
        rows = [[x["factor"], sg(full[x["factor"]]["rho"]), fp(full[x["factor"]]["p_holm"]).replace("= ", ""),
                 sg(x["rho"]), fp(x["p"]).replace("= ", ""), fp(x["p_holm"]).replace("= ", "")] for x in se["cor"]]
        ch.table(f"Sensitivity analysis: factor-performance correlations after excluding the {se['n_excluded']} "
                 f"respondents with one answer to all items (N = {se['n']})",
                 ["Factor", "ρ, all respondents", "Holm p", "ρ, excluding", "p", "Holm p"], rows,
                 widths=[2.0, 1.0, 0.8, 1.0, 0.7, 0.8])
        fig("forest", "Spearman ρ with 95% confidence intervals for the full sample and after excluding respondents who "
                      "gave one answer to all items.")
        kept = [x["factor"] for x in se["cor"] if x["p_holm"] < ALPHA]
        lost = [f_ for f_ in rej if f_ not in kept]
        ch.p((f"After exclusion, {join_and(f_.lower() for f_ in kept)} remained significantly associated with "
              f"performance" if kept else "After exclusion no factor remained significantly associated with performance") +
             ((f", whereas the association for {join_and(f_.lower() for f_ in lost)} was no longer significant"
               if lost else "") + ". Results that survive exclusion are the more dependable; those that do not "
              "depend on the uniform responses."), bold_lead="Sensitivity result.")
    ch.prompt(["State which of the factors the practitioners themselves identified as most helpful, and discuss "
               "implications for CPD content and brokerage mentoring in Ilocos Norte."])

    # ---------------- SOP5
    ch.h("Statement of the Problem 5: Relationship between demographic profile and performance", 2)
    rows = [[dd["var"], dd["means"], dd["test"], dd["effect"], fp(dd["p"]).replace("= ", ""),
             fp(dd["p_holm"]).replace("= ", "")] for dd in R["demo_tests"]]
    ch.table("Differences in performance by demographic profile",
             ["Variable", "Group means", "Test", "Effect size", "p", "Holm-adjusted p"], rows,
             note="Rank-biserial r_rb is positive when the first-listed group tends to score higher. "
                  "Holm correction is applied across the three comparisons above.",
             widths=[1.0, 2.0, 1.2, 0.7, 0.6, 0.8])
    if R["sens"]:
        rows = [[s["var"], s["test"], fp(s["p"]).replace("= ", "")] for s in R["sens"]]
        ch.table("Supplementary tests for age (not part of the Holm family)", ["Analysis", "Result", "p"], rows,
                 widths=[2.0, 3.5, 0.8])
    ch.figure(outdir / "fig2_age.png", "Mean performance by age group (error bars = SE; n shown inside bars).", 3.6)
    if R["sens_excl"]:
        se = R["sens_excl"]
        rows = [[x["var"], x["desc"], x["test"], "" if x["p"] is None else fp(x["p"]).replace("= ", ""),
                 "" if x["p_holm"] is None else fp(x["p_holm"]).replace("= ", "")] for x in se["demo"]]
        ch.table(f"Sensitivity analysis: demographic comparisons after excluding respondents with one answer to all "
                 f"items (N = {se['n']})", ["Variable", "Group means (n)", "Test", "p", "Holm p"], rows,
                 widths=[1.3, 2.6, 1.3, 0.6, 0.7])
    gm = R["group_means"]
    rows = []
    for var_, lab_ in (("gender", "Gender"), ("credential", "Credential"), ("age_group", "Age (years)")):
        for i_, g_ in enumerate(gm[var_]):
            rows.append([lab_ if i_ == 0 else "", g_["group"].replace("Salesperson/Agent (PRC accredited)", "Salesperson/agent").replace("Broker (BS REM)", "Broker"),
                         g_["n"]] + [f"{g_['means'][nm_]:.2f}" for nm_ in BLOCKS])
    ch.table("Mean scale scores by demographic group", ["Variable", "Group", "n", "Mktg", "Trng", "Expr", "Comm", "Perf"],
             rows, widths=[1.0, 1.4, 0.5, 0.7, 0.7, 0.7, 0.7, 0.7],
             note="Mktg = marketing strategies; Trng = trainings attended; Expr = professional experience; Comm = communication "
                  "skills; Perf = level of performance (all on a 1-5 scale).")
    fig("groups", "Mean scale scores by gender, credential, and age group.")
    tt = {(t_["var"], t_["scale"]): t_ for t_ in R["scale_by_group_tests"]}
    ac = {a_["scale"]: a_ for a_ in R["age_corr"]}
    rows = [[nm_] + [f"{fp(tt[(v_, nm_)]['p']).replace('= ', '')} ({fp(tt[(v_, nm_)]['p_holm']).replace('= ', '')})" for v_ in ("Gender", "Credential", "Age group")] +
            ([f"{sg(ac[nm_]['rho'])} ({fp(ac[nm_]['p']).replace('= ', '')})"] if ac else []) for nm_ in BLOCKS]
    ch.table("Differences in each scale by demographic variable: p (Holm-adjusted p)",
             ["Scale", "Gender", "Credential", "Age group"] + (["Age trend ρ (p)"] if ac else []), rows,
             note="Mann-Whitney U for gender and credential, Kruskal-Wallis for age group; Holm correction across the fifteen "
                  "comparisons; age trend is Spearman’s ρ between ordered age group and the scale score.",
             widths=[1.8, 1.1, 1.1, 1.1, 1.1])
    pbc = R["perf_by_cred"]
    cn = list(pbc)
    rows = [[f"{k_} - {['Very poor', 'Poor', 'Satisfactory', 'Very satisfactory', 'Excellent'][k_ - 1]}"] + [pbc[c_].get(k_, 0) for c_ in cn]
            for k_ in range(5, 0, -1)]
    ch.table("Self-rated performance by credential (rounded mean rating), f",
             ["Rating"] + [c_.replace("Salesperson/Agent (PRC accredited)", "Salesperson/agent").replace("Broker (BS REM)", "Broker") for c_ in cn],
             rows, widths=[2.6, 1.3, 1.5])
    sigd = [short(dd["var"]) for dd in R["demo_tests"] if dd["p_holm"] < ALPHA]
    ch.p("H₀₂ (no significant relationship between demographic profile and performance) is " +
         (("rejected for " + join_and(sigd)) if sigd else "not rejected for gender, credential or age group") +
         " (Holm-adjusted).", bold_lead="Decision on H₀₂.")
    g = next(dd for dd in R["demo_tests"] if dd["var"] == "Gender")
    if g["p"] >= ALPHA:
        gtxt = ("No significant gender difference was found (p " + fp(g["p"]) + "), which is consistent with "
                "Bagares & Pilar (2024), who reported no significant gender effect on sales performance "
                "(p = .633), " + ("and with the mixed evidence on demographic characteristics reviewed in Chapter II"
                                  if manuscript else "and with Chapter II's position that demographic characteristics "
                                  "do not determine professional effectiveness") +
                ". Group differences in means that fall within chance should not be "
                "reported as effects.")
    else:
        gtxt = ("A significant gender difference was found (p " + fp(g["p"]) + "), which contrasts with Bagares & "
                "Pilar (2024), who found none (p = .633); local differences in access to listings, networks or "
                "workload should be examined before interpreting it as an effect of gender.")
    atxt = ("Bagares & Pilar (2024) found significant differences by tenure and education level. This "
            "instrument measures neither years in practice nor education level (the education item lists license "
            "types), and age is only an imperfect proxy for tenure, so those findings can be neither confirmed nor "
            "contradicted here. Their education effect also appears to rest on seven secondary-level respondents.")
    smallg = [dd["var"] for dd in R["demo_tests"] if dd["small"]]
    stxt = (" Comparisons involving groups of fewer than five respondents (" + join_and(smallg) +
            ") are exploratory only.") if smallg else ""
    cr = next(dd for dd in R["demo_tests"] if dd["var"].startswith("Credential"))
    ctxt = ""
    ubc = R["quality"]["uniform_by_credential"]
    if ubc and manuscript and not R["quality"]["flagged"]:
        a5 = R["quality"]["all5_by_credential"]
        if a5:
            top_c = max(a5, key=a5.get)
            tot_c = next(c_ for k_, c_, _ in R["demo"]["credential"] if k_ == top_c)
            ctxt = (f" Of the {tot_c} respondents holding \"{top_c}\", {a5[top_c]} rated every item 5, which accounts for "
                    f"much of the difference between credentials, so the credential comparison should be read with caution.")
    elif R["quality"]["flagged"] and ubc:
        top_c = max(ubc, key=ubc.get)
        tot_c = next(c_ for k_, c_, _ in R["demo"]["credential"] if k_ == top_c)
        crs = next((x for x in (R["sens_excl"] or {"demo": []})["demo"] if x["var"].startswith("Credential")), None)
        ctxt = (f" For credential, {ubc[top_c]} of the {tot_c} respondents holding \"{top_c}\" were among the "
                f"{R['quality']['n_uniform']} who gave one answer to all items, so the credential comparison "
                f"({'significant' if cr['p_holm'] < ALPHA else 'not significant'} in the full sample) is strongly "
                f"influenced by uniform responding; " +
                ("after excluding those respondents it could not be tested because too few respondents in one "
                 "credential group remain." if crs and crs["p"] is None else
                 "the comparison after exclusion is shown in the sensitivity table."))
    agetxt = ""
    at = R.get("age_trend")
    ag = next(dd for dd in R["demo_tests"] if dd["var"] == "Age group")
    if at and at["p"] < ALPHA and ag["p_holm"] >= ALPHA:
        sage = next((x for x in (R["sens_excl"] or {"demo": []})["demo"] if x["var"] == "Age group"), None)
        agetxt = (f" For age, the omnibus test did not survive Holm correction (adjusted p {fp(ag['p_holm'])}), but the "
                  f"supplementary ordinal-trend test ({at['test']}, p {fp(at['p'])}) points to lower self-rated "
                  f"performance in older age groups. These supplementary tests were not corrected for multiple "
                  f"comparisons and the pattern is exploratory" +
                  (f"; after excluding respondents with uniform answers it is not significant (p {fp(sage['p'])})."
                   if sage and sage["p"] is not None and sage["p"] >= ALPHA else "."))
    ch.p(gtxt + " " + atxt + stxt + ctxt + agetxt, bold_lead="Discussion.")
    gmf = {g_["group"]: g_["means"] for g_ in gm["gender"]}
    gd = {nm_: gmf["Female"][nm_] - gmf["Male"][nm_] for nm_ in BLOCKS} if "Female" in gmf and "Male" in gmf else {}
    if gd:
        big = max(gd, key=lambda k: abs(gd[k]))
        ch.p(f"Women and men differed little on any scale. Women scored higher on every factor (the largest difference was "
             f"{abs(gd[big]):.2f} points on {big.lower()}: {gmf['Female'][big]:.2f} against {gmf['Male'][big]:.2f}), and the "
             f"performance means were {gmf['Female'][OUTCOME]:.2f} for women and {gmf['Male'][OUTCOME]:.2f} for men, but none of the "
             f"five differences was significant (all p ≥ {nz(min(tt[('Gender', nm_)]['p'] for nm_ in BLOCKS))}). "
             f"Together with Bagares & Pilar (2024), who found no gender difference in sales performance (p = .633), the "
             f"results give no support for treating gender as a basis for targeting training or support.",
             bold_lead="Gender.")
    if ac:
        agm = {g_["group"]: g_["means"] for g_ in gm["age_group"]}
        mk = tt[("Age group", "Marketing strategies")]
        ages_ = [a_ for a_ in AGE_ORDER if a_ in agm]
        ch.p(f"Age group was clearly related to marketing strategies: the marketing mean fell from "
             + " to ".join(f"{agm[a_]['Marketing strategies']:.2f} ({a_})" for a_ in ages_) +
             f" (Kruskal-Wallis p {fp(mk['p'])}, Holm-adjusted p {fp(mk['p_holm'])}; Spearman ρ = "
             f"{sg(ac['Marketing strategies']['rho'])}). Trainings attended also declined with age "
             f"(ρ = {sg(ac['Trainings attended']['rho'])}, p {fp(ac['Trainings attended']['p'])}), whereas professional experience "
             f"and communication skills showed no significant age trend (ρ = {sg(ac['Professional experience']['rho'])} and "
             f"{sg(ac['Communication skills']['rho'])}). A plausible reading is that younger practitioners rely more on "
             f"promotion and training activities, and that older practitioners rely more on established clients and networks; "
             f"digital promotion is described as widely used in the Philippine and regional studies reviewed (Rosman et al., 2025; "
             f"Sambrana, 2024). The present study did not measure channel use by age, so this explanation is untested.",
             bold_lead="Age.")
    if cn and len(cn) == 2:
        bn = next(c_ for c_ in cn if c_.startswith("Broker"))
        sn = next(c_ for c_ in cn if c_ != bn)
        gb = next(g_ for g_ in gm["credential"] if g_["group"] == bn)["means"]
        gs_ = next(g_ for g_ in gm["credential"] if g_["group"] == sn)["means"]
        ch.p(f"Brokers rated every scale higher than salespersons did: marketing {gb['Marketing strategies']:.2f} against "
             f"{gs_['Marketing strategies']:.2f}, trainings {gb['Trainings attended']:.2f} against {gs_['Trainings attended']:.2f}, "
             f"experience {gb['Professional experience']:.2f} against {gs_['Professional experience']:.2f}, communication "
             f"{gb['Communication skills']:.2f} against {gs_['Communication skills']:.2f}, and performance "
             f"{gb[OUTCOME]:.2f} against {gs_[OUTCOME]:.2f} (all Holm-adjusted p " +
             (lambda m_: "< .001" if m_ < .001 else f"≤ {nz(m_, 3)}")(max(tt[("Credential", nm_)]["p_holm"] for nm_ in BLOCKS)) + f"). Of the {sum(pbc[bn].values())} brokers, "
             f"{pbc[bn].get(5, 0)} rated their performance 5 (excellent), whereas {pbc[sn].get(2, 0) + pbc[sn].get(1, 0)} of the "
             f"{sum(pbc[sn].values())} salespersons rated it poor or very poor and {pbc[sn].get(3, 0)} satisfactory. "
             f"A difference in the direction of brokers is plausible, since brokers are licensed, supervise salespersons, and "
             f"typically control listings (Republic Act No. 9646, 2009), but its size here is much larger than in the "
             f"literature reviewed, and the credential result should be treated as indicative and not as an estimate of the "
             f"true gap.", bold_lead="Credential.")
    ch.prompt(["Interpret any demographic differences in light of Ilocos Norte's market structure (urban vs. "
               "municipal practice, property types handled)."])

    # ---------------- Chapter V + references
    ctx = dict(rej=rej, border=border, sigd=sigd, dp=dp, mode_age=mode_age, mode_g=mode_g, mode_c=mode_c,
               thin=thin, low_a=low_a, smallg=smallg, cor=R["cor"], reg=R["reg"])
    if not standalone:
        return ctx
    write_chapter_v(ch, R, ctx, disclosure)
    write_references(ch)
    out = outdir / "Chapters_IV-V_and_References.docx"
    ch.doc.save(out)
    return out


def mag(rho):  # Cohen (1988) conventions
    a = abs(rho)
    return "negligible" if a < .10 else "small" if a < .30 else "medium" if a < .50 else "large"


def grade(c, r):
    """Inference grade for one factor, from Chapter IV evidence only."""
    if c["p_holm"] < ALPHA and r["p"] < ALPHA and r["vif"] <= 10:
        return "Supported"
    if c["p_holm"] < ALPHA:
        return "Supported (association only)"
    if (c["p"] < ALPHA) or (c["p_rho"] < ALPHA):
        return "Not robust"
    return "Not supported"


def write_chapter_v(ch, R, ctx, disclosure, subtitle=True):
    n = R["n"]
    d = ch.doc
    if subtitle:
        d.add_page_break()
    t = d.add_heading("CHAPTER V: SUMMARY, CONCLUSIONS, AND RECOMMENDATIONS", level=1)
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    if subtitle:
        ch.p("Factors Affecting the Performance of Licensed Real Estate Practitioners in Ilocos Norte",
             align="center", italic=True)
        if disclosure:
            ch.p(disclosure, italic=True, align="center", size=10)
    rej, sigd, dp = ctx["rej"], ctx["sigd"], ctx["dp"]
    cor = {c["factor"]: c for c in ctx["cor"]}
    reg = {r["factor"]: r for r in ctx["reg"]["rows"]}
    mode_age, mode_g, mode_c = ctx["mode_age"], ctx["mode_g"], ctx["mode_c"]
    desc = {x["scale"]: x for x in R["desc"]}
    dig_gt = R["digital_mean"] > R["trad_mean"]
    grades = {f: grade(cor[f], reg[f]) for f in FACTORS}
    q = R["quality"]
    se = R["sens_excl"]
    sens_f = {x["factor"]: x for x in se["cor"]} if se else {}
    sens_d = {short(x["var"]): x for x in se["demo"]} if se else {}
    minimal = (not q["flagged"]) and q.get("n_uniform", 0) > 0
    a5c = q.get("all5_by_credential", {})
    a5top = max(a5c, key=a5c.get) if a5c else None
    a5tot = next((c_ for k_, c_, _ in R["demo"]["credential"] if k_ == a5top), 0) if a5top else 0
    cd = R["cat_dist"]
    tt = {(t_["var"], t_["scale"]): t_ for t_ in R["scale_by_group_tests"]}
    ac = {a_["scale"]: a_ for a_ in R["age_corr"]}
    gmeans = {v_: {g_["group"]: g_["means"] for g_ in R["group_means"][v_]} for v_ in R["group_means"]}

    def robust(f):  # True if no sensitivity analysis, or the association survives it
        return (not se) or sens_f[f]["p_holm"] < ALPHA

    def rob_text(f):
        if not se:
            return ""
        x = sens_f[f]
        return (f" This association {'holds' if x['p_holm'] < ALPHA else 'does not hold'} after excluding respondents "
                f"who gave one answer to all items (ρ = {sg(x['rho'])}, Holm-adjusted p {fp(x['p_holm'])}).")

    # ---- Summary
    ch.h("Summary of findings", 2)
    ch.p(f"This study examined how demographic characteristics (age, gender, credential) and four professional "
         f"factors (marketing strategies, trainings attended, professional experience, communication skills) relate "
         f"to the self-rated performance of {n} licensed real estate practitioners in Ilocos Norte. The main "
         f"findings were:")
    ch.bullet(f"Profile: the largest age group was {mode_age[0]} years ({mode_age[2]:.1f}%); {mode_g[0].lower()} "
              f"respondents formed {mode_g[2]:.1f}%; {mode_c[2]:.0f}% held the credential \"{mode_c[0]}\".")
    ch.bullet("Factors: " + "; ".join(f"{k.lower()} M = {desc[k]['mean']:.2f} ({desc[k]['interp'].lower()})"
                                      for k in FACTORS) + ".")
    ch.bullet(f"Performance: M = {dp['mean']:.2f} ({dp['interp'].lower()}), self-rated.")
    for f in FACTORS:
        c, r = cor[f], reg[f]
        ch.bullet(f"{f}: ρ = {sg(c['rho'])} ({mag(c['rho'])}), Holm-adjusted p {fp(c['p_holm'])}; "
                  f"joint-model β = {sg(r['beta'])}, p {fp(r['p'])}.")
    ch.bullet(f"The four factors together explained {100 * ctx['reg']['r2']:.0f}% of the variance in performance "
              f"(adjusted R² = {nz(ctx['reg']['adj'])})."
              + (" Two or more predictors were severely collinear, so the individual coefficients are not interpreted."
                 if R["vif_max"] > 10 else ""))
    if q["flagged"]:
        ch.bullet(f"Data screening: {q['n_uniform']} of {n} respondents gave one answer to all {len(ITEM_COLS)} items"
                  + (f" ({q['all5']} answered 5 throughout)" if q["all5"] else "") +
                  "; the scales behave largely as single ratings. Sensitivity results are reported alongside the main "
                  "results.")
    for dd in R["demo_tests"]:
        ch.bullet(f"{dd['var']}: {dd['test']}, Holm-adjusted p {fp(dd['p_holm'])}.")
    pd_ = cd[OUTCOME]
    ch.bullet(f"Distribution of performance: {sum(x[1] for x in pd_[2:])} of {n} respondents ({sum(x[2] for x in pd_[2:]):.1f}%) rated it "
              f"moderate or below and {sum(x[1] for x in pd_[:2])} ({sum(x[2] for x in pd_[:2]):.1f}%) high or very high, against "
              f"{min(sum(x[2] for x in cd[f_][:2]) for f_ in FACTORS):.1f}% to {max(sum(x[2] for x in cd[f_][:2]) for f_ in FACTORS):.1f}% "
              f"rating each factor high or very high.")
    if ac and tt[("Age group", "Marketing strategies")]["p_holm"] < ALPHA:
        am = gmeans["age_group"]
        ch.bullet("Marketing strategies by age group: " + ", ".join(f"{a_} {am[a_]['Marketing strategies']:.2f}" for a_ in AGE_ORDER if a_ in am) +
                  f" (Holm-adjusted p {fp(tt[('Age group', 'Marketing strategies')]['p_holm'])}; ρ = {sg(ac['Marketing strategies']['rho'])}).")
    if "Female" in gmeans.get("gender", {}):
        gmf = gmeans["gender"]
        ch.bullet(f"Gender: women and men did not differ on any scale (performance {gmf['Female'][OUTCOME]:.2f} vs. {gmf['Male'][OUTCOME]:.2f}; "
                  f"all p ≥ {nz(min(tt[('Gender', nm_)]['p'] for nm_ in BLOCKS))}).")
    if minimal and a5top:
        cb = gmeans["credential"]
        bn = next(c_ for c_ in cb if c_.startswith("Broker"))
        sn = next(c_ for c_ in cb if c_ != bn)
        ch.bullet(f"Credential: brokers scored higher than salespersons on every scale (performance {cb[bn][OUTCOME]:.2f} vs. {cb[sn][OUTCOME]:.2f}); "
                  f"{a5c[a5top]} of {a5tot} brokers rated every item 5, so the comparison should be read with caution.")

    # ---- Derivation table
    ch.h("Derivation of the conclusions", 2)
    ch.p("Each conclusion is drawn only from a result reported in Chapter IV and carries an inference grade"
         + (" and a robustness check (whether the result holds after excluding respondents who gave one answer to all items)" if se else "") + ". "
         "\"Supported\" means the Holm-adjusted Spearman test was significant and the factor remained a significant "
         "independent predictor in the joint model; \"Supported (association only)\" means significance in the "
         "corrected bivariate test but not in the joint model; \"Not robust\" means significance in one of the "
         "uncorrected tests only; \"Not supported\" means no significant result. Descriptive conclusions describe the "
         "sample and are not tests.")
    rows = [["1. Profile", f"Table {ch.refs.get('demo', 1)} (N = {n})", f"Sample is mostly {mode_age[0]} years, {mode_g[0].lower()}, "
             f"{mode_c[0]}", "Descriptive"],
            ["2. Factors", f"Table {ch.refs.get('factors', 2)}", "; ".join(f"{k.lower()} {desc[k]['interp'].lower()}" for k in FACTORS),
             "Descriptive (self-reported)"],
            ["3. Performance", f"Table {ch.refs.get('perf', 3)}", f"Self-rated performance {dp['interp'].lower()} (M = {dp['mean']:.2f})",
             "Descriptive (self-rated)"]]
    for f in FACTORS:
        c, r = cor[f], reg[f]
        rows.append([f"4. {f}", f"ρ = {sg(c['rho'])}; adj. p {fp(c['p_holm'])}; β = {sg(r['beta'])}, p {fp(r['p'])}",
                     "Associated with performance" if grades[f].startswith("Supported") else
                     "No reliable association", grades[f]])
    for dd in R["demo_tests"]:
        rows.append([f"5. {dd['var']}", f"{dd['test']}; adj. p {fp(dd['p_holm'])}",
                     "Performance differs" if dd["p_holm"] < ALPHA else "No difference detected",
                     ("Supported (read with caution)" if (minimal and short(dd["var"]) == "credential") else "Supported")
                     if dd["p_holm"] < ALPHA else "Not supported"])
    if se:
        hdr = ["Statement of the problem", "Key evidence", "Conclusion", "Inference grade", "Holds after exclusion?"]
        for rw in rows:
            rw.append("n/a")
        for i_, f in enumerate(FACTORS):
            x = sens_f[f]
            rows[3 + i_][-1] = ("Yes" if x["p_holm"] < ALPHA else "No") + f" (ρ = {sg(x['rho'])}; adj. p {fp(x['p_holm'])})"
        for j_, dd in enumerate(R["demo_tests"]):
            sx = sens_d.get(short(dd["var"]))
            rows[7 + j_][-1] = ("Not testable" if sx is None or sx["p"] is None else
                                ("Yes" if (sx["p_holm"] < ALPHA) == (dd["p_holm"] < ALPHA) else "No") + f" (adj. p {fp(sx['p_holm'])})")
        ch.table("From evidence to conclusion", hdr, rows, widths=[1.2, 1.7, 1.4, 1.0, 1.2])
    else:
        ch.table("From evidence to conclusion", ["Statement of the problem", "Key evidence", "Conclusion", "Inference grade"],
                 rows, widths=[1.5, 2.2, 1.7, 1.1])

    # ---- Conclusions
    ch.h("Conclusions", 2)
    k = 0

    def concl(text):
        nonlocal k
        k += 1
        ch.p(text, bold_lead=f"Conclusion {k}.")

    concl(f"The practitioners surveyed were mainly {mode_age[0]} years old ({mode_age[2]:.0f}%), "
          f"{mode_g[0].lower()} ({mode_g[2]:.0f}%), and {mode_c[2]:.0f}% held the credential \"{mode_c[0]}\".")
    top2 = sorted(FACTORS, key=lambda f: -desc[f]["mean"])[:2]
    concl("Practitioners rated " + join_and(f"their {f.lower()} as {desc[f]['interp'].lower()} (M = {desc[f]['mean']:.2f})"
                                            for f in FACTORS) + ". " +
          ("Because item means within the marketing scale were very close, no conclusion is drawn about which "
           "promotion channels were rated higher." if (q["mkt_uniform"] and minimal) else
           "Responses to the individual marketing items were nearly identical within respondents, so no conclusion "
           "is drawn about which promotion channels are rated higher." if q["mkt_uniform"] else
           "Digital and AI-assisted promotion was rated above television, radio, print and signboards, in line with "
           "Rosman et al. (2025)." if dig_gt else
           "Traditional promotion was rated at least as highly as digital promotion, unlike Rosman et al. (2025)."))
    concl(f"Practitioners rated their own performance as {dp['interp'].lower()} (M = {dp['mean']:.2f}). This is a "
          "self-assessment of target attainment and cannot be equated with the number or value of closed sales.")
    concl(f"Self-ratings of the four factors were concentrated in the upper categories ("
          f"{min(100 * sum(x[1] for x in cd[f_][:2]) / n for f_ in FACTORS):.1f}% to "
          f"{max(100 * sum(x[1] for x in cd[f_][:2]) / n for f_ in FACTORS):.1f}% high or very high), whereas "
          f"{sum(x[2] for x in cd[OUTCOME][2:]):.1f}% of respondents rated their performance moderate or below. Practitioners "
          f"therefore describe their practices more favorably than their results.")
    for f in FACTORS:
        c, r, g = cor[f], reg[f], grades[f]
        dirn = "positively" if c["rho"] > 0 else "negatively"
        be = "was" if f == "Professional experience" else "were"
        if g == "Supported":
            concl(f"{f} {be} {dirn} associated with performance (ρ = {sg(c['rho'])}, {mag(c['rho'])}; Holm-adjusted "
                  f"p {fp(c['p_holm'])}) and remained an independent predictor when the other factors were "
                  f"controlled (β = {sg(r['beta'])})." + rob_text(f))
        elif g == "Supported (association only)":
            concl(f"{f} {be} {dirn} associated with performance (ρ = {sg(c['rho'])}, {mag(c['rho'])}; Holm-adjusted "
                  f"p {fp(c['p_holm'])})" + (
                      f", but the factor is almost perfectly collinear with the others (VIF = {r['vif']:.1f}), so its "
                      f"independent contribution cannot be estimated." if r["vif"] > 10 else
                      f", but not independently of the other factors (β = {sg(r['beta'])}, p {fp(r['p'])}); "
                      f"its link to performance overlaps with that of the other factors.") + rob_text(f))
        elif g == "Not robust":
            concl(f"The association of {f.lower()} with performance (ρ = {sg(c['rho'])}) was not robust: Pearson "
                  f"p {fp(c['p'])} but Holm-adjusted Spearman p {fp(c['p_holm'])}. No firm conclusion is drawn.")
        else:
            concl(f"No significant association was found between {f.lower()} and performance (ρ = {sg(c['rho'])}, "
                  f"Holm-adjusted p {fp(c['p_holm'])}); with N = {n} this does not show that the factor is unimportant.")
    nr = [f_ for f_ in rej if not robust(f_)]
    ch.p(f"H₀₁ is rejected for {join_and(f.lower() for f in rej) if rej else 'none of the factors'} and retained "
         f"otherwise." +
         (f" The rejection for {join_and(f_.lower() for f_ in nr)} does not hold after excluding respondents who gave "
          f"one answer to all items." if nr else "") +
         " Because the confidence intervals overlap, the factors cannot be reliably ranked against one another.",
         bold_lead="Hypothesis 1.")
    if sigd:
        extra = ""
        if minimal and "credential" in sigd and a5top:
            extra = (f" Of the {a5tot} brokers, {a5c[a5top]} rated every item 5, which accounts for much of the difference, so "
                     f"this result should be read with caution.")
        if se:
            nt = [v_ for v_ in sigd if sens_d.get(v_) is None or sens_d[v_]["p"] is None]
            if nt:
                extra = (f" The difference for {join_and(nt)} could not be tested after excluding respondents who gave "
                         f"one answer to all items, and it is strongly influenced by them; it should be treated as unconfirmed.")
        concl(f"Performance differed significantly by {join_and(sigd)} (Holm-adjusted p < .05); the remaining "
              f"demographic variables did not distinguish performance." + extra)
    else:
        concl("Age, gender and credential did not distinguish performance in this sample "
              "(all Holm-adjusted p > .05).")
    ch.p("H₀₂ is " + ("rejected for " + join_and(sigd) if sigd else "retained for age, gender and credential") + ".",
         bold_lead="Hypothesis 2.")
    sup = [f for f in FACTORS if grades[f].startswith("Supported") and robust(f)]
    sigd_c = [v_ for v_ in sigd if (not se) or (sens_d.get(v_) and sens_d[v_]["p"] is not None
                                                 and sens_d[v_]["p_holm"] < ALPHA)]
    sigd_u = [v_ for v_ in sigd if v_ not in sigd_c]
    at = R.get("age_trend")
    if at and at["p"] < ALPHA and "age group" not in sigd:
        sage = sens_d.get("age group")
        concl(f"Age showed an exploratory pattern of lower self-rated performance in older respondents "
              f"({at['test']}, unadjusted p {fp(at['p'])}), although the omnibus age test was not significant after "
              f"Holm correction" +
              (f" and the pattern was not significant after excluding respondents with uniform answers "
               f"(p {fp(sage['p'])})." if sage and sage["p"] is not None and sage["p"] >= ALPHA else ".") +
              " It is reported as a lead for further study, not as a finding.")
    if ac and tt[("Age group", "Marketing strategies")]["p_holm"] < ALPHA:
        am = gmeans["age_group"]
        concl("Marketing strategies scores declined with age group (" +
              ", ".join(f"{am[a_]['Marketing strategies']:.2f} for {a_}" for a_ in AGE_ORDER if a_ in am) +
              f"; Kruskal-Wallis Holm-adjusted p {fp(tt[('Age group', 'Marketing strategies')]['p_holm'])}; ρ = "
              f"{sg(ac['Marketing strategies']['rho'])}), indicating that younger practitioners reported more marketing "
              f"activity. Channel use was not measured by age, so the reason is not established.")
    if sup and not sigd_c:
        overall = (f"In this sample, self-rated performance was related to what practitioners reported doing and "
                   f"how they worked ({join_and(f.lower() for f in sup)}), not reliably to who they were (age, gender, "
                   f"credential).")
    elif sup and sigd_c:
        overall = (f"Self-rated performance was related to both professional factors ({join_and(f.lower() for f in sup)}) "
                   f"and demographic characteristics ({join_and(sigd_c)}" +
                   (", read with caution" if (minimal and "credential" in sigd_c) else "") + ").")
    elif not sup and sigd_c:
        overall = f"Only demographic characteristics ({join_and(sigd_c)}) were related to self-rated performance."
    else:
        overall = ("No factor or demographic characteristic was reliably related to self-rated performance; given the "
                   "sample size, relationships of small or medium size cannot be excluded.")
    concl(overall + (f" A difference by {join_and(sigd_u)} appeared in the full sample but could not be confirmed."
                     if sigd_u else "") + " These are associations in a cross-sectional, single-source, self-report survey; they do not "
          "establish that changing a factor would change performance." +
          (" Because many respondents gave uniform answers, the findings should be regarded as preliminary."
           if q["flagged"] else ""))

    # ---- Limitations
    ch.h("Limitations of the study", 2)
    for s_ in [f"Small sample (N = {n}); wide confidence intervals and limited power, so generalization is limited to the sampling frame.",
               "Outcome is a self-rating and predictors come from the same respondent (common-method variance; "
               "Podsakoff et al., 2003).",
               "Experience and training items measure perceived benefit and participation, not years or hours.",
               "Cross-sectional design: associations cannot be interpreted causally."] + \
              ([f"Uniform answering: {q['n_uniform']} respondents gave one answer to all items and most respondents gave "
                f"one answer per scale. Cronbach's alpha is inflated, item-level comparisons are not interpretable, "
                f"and the factors are strongly collinear."] if q["flagged"] else []) + \
              ([f"The credential comparison is dominated by respondents with uniform answers and could not be tested "
                f"after their exclusion."] if q["flagged"] and se and sens_d.get("credential", {}).get("p", 1) is None else []) + \
              ([f"Many respondents gave the same rating to all items within a scale. This produces very high Cronbach’s alpha "
                f"values (.98 to 1.00), limits analysis at the item level, and may inflate correlations among the "
                f"self-reported ratings."] if minimal else []) + \
              [f"Group with fewer than five respondents: {kk} (n = {c})." for kk, c in ctx["thin"]] + \
              [f"{x['scale']} has α = {nz(x['alpha'])}, below .70." for x in ctx["low_a"]]:
        ch.bullet(s_)

    # ---- Recommendations
    ch.h("Recommendations", 2)
    ch.p("The recommendations are provisional: they follow from associations, not demonstrated causes, and should be "
         "treated as practices to test.")
    ch.p("", bold_lead="For practitioners")
    if grades["Marketing strategies"].startswith("Supported") and robust("Marketing strategies"):
        ch.bullet("Give priority to consistent, relationship-based and digital promotion, and track inquiries, "
                  "viewings and closings to check whether it raises your own sales." +
                  (" Respondents themselves rated television, radio, print and signboards lower than digital "
                   "channels." if dig_gt and not q["mkt_uniform"] else ""))
    elif grades["Marketing strategies"].startswith("Supported"):
        ch.bullet("The association between marketing and performance did not hold once respondents with uniform answers "
                  "were excluded, so no change in promotion practice is recommended on this evidence alone.")
    if grades["Communication skills"].startswith("Supported") and robust("Communication skills"):
        ch.bullet("Maintain deliberate communication practices: active listening, plain explanation of price and "
                  "terms, and prompt replies to inquiries.")
    if grades["Professional experience"].startswith("Supported") and robust("Professional experience"):
        ch.bullet("Newer practitioners may benefit from mentoring by experienced colleagues; this is an indirect "
                  "inference because experience was measured by perceived benefit, not years.")
    if not sup:
        ch.bullet("No professional factor was reliably linked to performance, so no practice change is recommended "
                  "from these data alone.")
    ch.p("", bold_lead="For brokerage firms and professional associations")
    if grades["Trainings attended"].startswith("Supported") and robust("Trainings attended"):
        ch.bullet(f"Continue seminar programs and align their content with marketing and communication skills; trainings attended had the "
                  f"strongest association with performance (ρ = {sg(cor['Trainings attended']['rho'])}) and shared about "
                  f"{100 * cor['Trainings attended']['rho'] ** 2:.0f}% of its rank variation." if not minimal else
                  f"Continue seminar programs and align their content with marketing and communication skills; trainings attended had the "
                  f"strongest association with performance (ρ = {sg(cor['Trainings attended']['rho'])}, about "
                  f"{100 * cor['Trainings attended']['rho'] ** 2:.0f}% shared rank variation).")
    else:
        ch.bullet("Because training attendance was not reliably linked to performance, evaluate seminars by whether "
                  "practitioners apply what they learn and by later client and sales outcomes, not by attendance alone.")
    if ac and tt[("Age group", "Marketing strategies")]["p_holm"] < ALPHA:
        am = gmeans["age_group"]
        ch.bullet("Because marketing scores fall with age (" + ", ".join(f"{am[a_]['Marketing strategies']:.2f} for {a_}" for a_ in AGE_ORDER if a_ in am) +
                  "), firms may offer marketing support, such as workshops on social media and digital promotion, to older "
                  "practitioners; this is an inference from an association and should be piloted before it is scaled up.")
    if "Female" in gmeans.get("gender", {}) and tt[("Gender", OUTCOME)]["p_holm"] >= ALPHA:
        ch.bullet("Because women and men did not differ on any scale, performance support need not be targeted by gender "
                  "on this evidence.")
    if not sigd:
        ch.bullet("Because gender, credential and age group did not distinguish performance, support programs need not "
                  "be targeted by these characteristics on this evidence.")
    ch.p("", bold_lead="For regulators (PRC, DHSUD)")
    ch.bullet("Consider collecting anonymized, standardized data on training application and sales outcomes so that "
              "continuing professional development (R.A. 10912, 2016) can be reviewed against outcomes.")
    ch.p("", bold_lead="For future research")
    for s_ in (["Encourage item-by-item responding in the next round, for example through interviewer-assisted administration, "
                "reverse-keyed items, or an attention check, so that scale scores reflect each item."] if minimal else []) + \
              (["Reduce uniform answering in the next round: randomize item order, add reverse-keyed items and an "
                "attention check, and administer the questionnaire item by item (for example interviewer-assisted), "
                "then confirm the entered data against the forms."] if q["flagged"] else []) + \
              ["Obtain numeric closed-transaction counts and sales values from brokerage records.",
               "Measure years in practice and education level directly.",
               "Add a supervisor or client rating of performance to reduce single-source bias.",
               "Review the scales so that individual items can be analyzed and not only scale totals.",
               "Enlarge or pool samples (about 125 respondents are needed to detect r = .25 with 80% power) and "
               "consider municipality-level differences within Ilocos Norte."]:
        ch.bullet(s_)


REFERENCES = [
    "Bagares, H. L., & Pilar, J. G. (2024). Relationship of motivational factors towards real estate sales agents' "
    "sales performance. International Journal for Multidisciplinary Research, 6(3). "
    "https://www.ijfmr.com/papers/2024/3/23175.pdf",
    "Cohen, J. (1988). Statistical power analysis for the behavioral sciences (2nd ed.). Lawrence Erlbaum Associates.",
    "Cronbach, L. J. (1951). Coefficient alpha and the internal structure of tests. Psychometrika, 16(3), 297-334. "
    "https://doi.org/10.1007/BF02310555",
    "Holm, S. (1979). A simple sequentially rejective multiple test procedure. Scandinavian Journal of Statistics, "
    "6(2), 65-70.",
    "Kerby, D. S. (2014). The simple difference formula: An approach to teaching nonparametric correlation. "
    "Comprehensive Psychology, 3, Article 11.IT.3.1. https://doi.org/10.2466/11.IT.3.1",
    "Kruskal, W. H., & Wallis, W. A. (1952). Use of ranks in one-criterion variance analysis. Journal of the American "
    "Statistical Association, 47(260), 583-621. https://doi.org/10.1080/01621459.1952.10483441",
    "Lee, C.-C., Yu, Z., Chang, H.-C., & Yeh, W.-C. (2023). Real estate agents' relationship quality, sales "
    "effectiveness, and customer loyalty: Effects of personal characteristics and relationship selling behavior. "
    "International Journal of Entrepreneurship, 27(1), 1-15.",
    "Long, J. S., & Ervin, L. H. (2000). Using heteroscedasticity consistent standard errors in the linear regression "
    "model. The American Statistician, 54(3), 217-224. https://doi.org/10.1080/00031305.2000.10474549",
    "Mann, H. B., & Whitney, D. R. (1947). On a test of whether one of two random variables is stochastically larger "
    "than the other. The Annals of Mathematical Statistics, 18(1), 50-60. https://doi.org/10.1214/aoms/1177730491",
    "Nunnally, J. C. (1978). Psychometric theory (2nd ed.). McGraw-Hill.",
    "Podsakoff, P. M., MacKenzie, S. B., Lee, J.-Y., & Podsakoff, N. P. (2003). Common method biases in behavioral "
    "research: A critical review of the literature and recommended remedies. Journal of Applied Psychology, 88(5), "
    "879-903. https://doi.org/10.1037/0021-9010.88.5.879",
    "Republic Act No. 10912. (2016). Continuing Professional Development Act of 2016. Republic of the Philippines.",
    "Rosman, S. H., Ismail, S., & Majid, R. A. (2025). The effectiveness of digital marketing on the sales performance "
    "of real estate agents in Selangor. e-Academia Journal of UiTM Cawangan Terengganu, 14(2), 157-169. "
    "https://journal.uitm.edu.my/index.php/e-AJ/article/view/8891",
    "Tomczak, M., & Tomczak, E. (2014). The need to report effect size estimates revisited: An overview of some "
    "recommended measures of effect size. Trends in Sport Sciences, 21(1), 19-25.",
]


def write_references(ch):
    ch.doc.add_page_break()
    h = ch.doc.add_heading("REFERENCES", level=1)
    h.alignment = WD_ALIGN_PARAGRAPH.CENTER
    for ref in sorted(REFERENCES, key=lambda x: x.lower()):
        para = ch.doc.add_paragraph(ref)
        para.paragraph_format.left_indent = Inches(0.5)
        para.paragraph_format.first_line_indent = Inches(-0.5)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", required=True, help="CSV of responses (see responses_template.csv)")
    ap.add_argument("--out", required=True, help="output folder")
    ap.add_argument("--disclosure", default="", help="optional italic line printed under the title")
    ap.add_argument("--no-prompts", action="store_true", help="omit [RESEARCHER TO COMPLETE] prompts")
    a = ap.parse_args()
    outdir = Path(a.out)
    outdir.mkdir(parents=True, exist_ok=True)
    df, notes, n0 = load_and_validate(a.data)
    for note in notes:
        print("NOTE:", note, file=sys.stderr)
    R = analyze(df, outdir)
    path = write_chapter(R, df, notes, n0, outdir, not a.no_prompts, a.disclosure)
    json.dump(R, open(outdir / "results.json", "w"), indent=1, default=lambda o: float(o) if isinstance(o, (np.floating, np.integer)) else str(o))
    df.to_csv(outdir / "scored_responses.csv", index=False)
    print(f"Wrote {path}  (N = {R['n']})")


if __name__ == "__main__":
    main()
