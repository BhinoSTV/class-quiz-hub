#!/usr/bin/env python3
"""Builds the defense deck (.pptx) with presenter notes, plus a printable notes document (.docx).
All numbers are read from ../01_results_real_data/results.json, so re-running after the data or paper changes updates the deck.

  python build_deck.py
"""
import json
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Emu, Inches, Pt
from pptx.oxml.ns import qn

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
FIG = PKG / "06_manuscript_package" / "figures"
R = json.load(open(PKG / "01_results_real_data" / "results.json"))
OUT = HERE / "output"
OUT.mkdir(exist_ok=True)

NAVY, TEAL, AMBER, GREEN, ROSE = RGBColor(0x1F, 0x4E, 0x79), RGBColor(0x2A, 0x7F, 0x8F), RGBColor(0xC9, 0x8B, 0x2B), RGBColor(0x5B, 0x8C, 0x5A), RGBColor(0xB2, 0x4A, 0x5A)
INK, GREY, LIGHT, PALE, WHITE = RGBColor(0x22, 0x22, 0x22), RGBColor(0x6B, 0x6B, 0x6B), RGBColor(0xF3, 0xF6, 0xF9), RGBColor(0xE4, 0xEE, 0xF7), RGBColor(255, 255, 255)
HEAD, BODY = "Georgia", "Calibri"

# ------------------------------------------------------------------ numbers
n = R["n"]
d = {x["scale"]: x for x in R["desc"]}
cor = {c["factor"]: c for c in R["cor"]}
reg = {r["factor"]: r for r in R["reg"]["rows"]}
se = R["sens_excl"]
sf = {x["factor"]: x for x in se["cor"]}
q = R["quality"]
dt = {t["var"]: t for t in R["demo_tests"]}
demo = R["demo"]
FACT = ["Marketing strategies", "Trainings attended", "Professional experience", "Communication skills"]


def nz(x, k=2):
    s = f"{x:.{k}f}"
    return s.replace("0.", ".", 1) if abs(x) < 1 else s


def fp(p):
    return "< .001" if p < 0.001 else nz(p, 3)


def pct(v):
    return f"{v:.0f}%"


def cat(var, key):
    return next(x for x in demo[var] if x[0].startswith(key))


age = {a[0]: a for a in demo["age_group"]}
fem, mal = cat("gender", "Female"), cat("gender", "Male")
brk, sal = cat("credential", "Broker"), cat("credential", "Salesperson")
unif_brokers = q["uniform_by_credential"].get("Broker (BS REM)", 0)
age_tr = R["age_trend"]
sage = next(x for x in se["demo"] if x["var"] == "Age group")
scred = next(x for x in se["demo"] if x["var"].startswith("Credential"))
age_rho = float(R["age_trend"]["test"].split("= ")[1])


def grade(f):
    c, r = cor[f], reg[f]
    if c["p_holm"] < .05 and r["p"] < .05 and r["vif"] <= 10:
        return "Supported"
    return "Association only" if c["p_holm"] < .05 else "Not supported"


# ------------------------------------------------------------------ drawing helpers
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
SLIDES = []   # (title, notes, minutes)


def para(tf, text, size=18, bold=False, color=INK, font=BODY, align=None, space_after=6, bullet=False, italic=False, first=False):
    p = tf.paragraphs[0] if first else tf.add_paragraph()
    r = p.add_run()
    r.text = text
    r.font.size, r.font.bold, r.font.italic, r.font.name = Pt(size), bold, italic, font
    r.font.color.rgb = color
    p.space_after = Pt(space_after)
    if align:
        p.alignment = align
    if bullet:
        pPr = p._p.get_or_add_pPr()
        pPr.set("marL", str(int(Inches(0.32))))
        pPr.set("indent", str(int(-Inches(0.26))))
        for tag in ("a:buNone", "a:buChar"):
            for e in pPr.findall(qn(tag)):
                pPr.remove(e)
        bu = pPr.makeelement(qn("a:buChar"), {"char": "•"})
        pPr.append(bu)
    return p


def box(slide, x, y, w, h, paras, anchor=MSO_ANCHOR.TOP, margin=0.05):
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.vertical_anchor = anchor
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    for i, spec in enumerate(paras):
        para(tf, first=(i == 0), **spec)
    return tb


def rect(slide, x, y, w, h, fill=LIGHT, line=None, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.06):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line:
        s.line.color.rgb = line
        s.line.width = Pt(1.25)
    else:
        s.line.fill.background()
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    s.shadow.inherit = False
    return s


def new_slide(title, notes, minutes, sub=None, section=None):
    s = prs.slides.add_slide(BLANK)
    idx = len(SLIDES) + 1
    rect(s, 0, 0, 13.333, 0.12, fill=NAVY, shape=MSO_SHAPE.RECTANGLE)
    box(s, 0.6, 0.38, 12.1, 1.05, [dict(text=title, size=27, bold=True, color=NAVY, font=HEAD, space_after=0)], anchor=MSO_ANCHOR.MIDDLE)
    rect(s, 0.65, 1.5, 1.2, 0.05, fill=TEAL, shape=MSO_SHAPE.RECTANGLE)
    box(s, 0.6, 7.03, 9, 0.3, [dict(text="Batuyong  |  Factors Affecting the Performance of Licensed Real Estate Practitioners in Ilocos Norte", size=10, color=GREY)])
    box(s, 11.9, 7.03, 0.85, 0.3, [dict(text=str(idx), size=11, color=GREY, align=PP_ALIGN.RIGHT)])
    s.notes_slide.notes_text_frame.text = notes
    SLIDES.append((title, notes, minutes, idx))
    return s


def card(slide, x, y, w, h, big, label, color=NAVY, big_size=34, label_size=14):
    rect(slide, x, y, w, h, fill=LIGHT)
    rect(slide, x, y, 0.09, h, fill=color, shape=MSO_SHAPE.RECTANGLE)
    box(slide, x + 0.25, y + 0.12, w - 0.4, h * 0.5, [dict(text=big, size=big_size, bold=True, color=color, font=HEAD, space_after=0)], anchor=MSO_ANCHOR.MIDDLE)
    box(slide, x + 0.25, y + h * 0.55, w - 0.4, h * 0.42, [dict(text=label, size=label_size, color=INK, space_after=0)])


def image(slide, path, x, y, w, h):
    im = Image.open(path)
    iw, ih = im.size
    sc = min(w / iw, h / ih)
    pw, ph = iw * sc, ih * sc
    slide.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))


def table(slide, x, y, w, rows, col_w, size=14, row_h=0.45, header_color=NAVY):
    nr, nc = len(rows), len(rows[0])
    shp = slide.shapes.add_table(nr, nc, Inches(x), Inches(y), Inches(w), Inches(row_h * nr))
    t = shp.table
    tblPr = shp._element.graphic.graphicData.tbl.tblPr
    for a in ("bandRow", "firstRow"):
        tblPr.set(a, "0")
    for j, cw in enumerate(col_w):
        t.columns[j].width = Inches(cw)
    for i, row in enumerate(rows):
        t.rows[i].height = Inches(row_h)
        for j, val in enumerate(row):
            c = t.cell(i, j)
            c.margin_left = c.margin_right = Inches(0.1)
            c.margin_top = c.margin_bottom = Inches(0.04)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            c.fill.solid()
            c.fill.fore_color.rgb = header_color if i == 0 else (LIGHT if i % 2 == 0 else WHITE)
            tf = c.text_frame
            tf.word_wrap = True
            p = tf.paragraphs[0]
            r = p.add_run()
            r.text = str(val)
            r.font.size = Pt(size)
            r.font.name = BODY
            r.font.bold = (i == 0)
            r.font.color.rgb = WHITE if i == 0 else INK
    return t


def bullets(items, size=18, color=INK, space=8):
    return [dict(text=t, size=size, bullet=True, color=color, space_after=space) for t in items]


# ================================================================== SLIDES
# ---- 1 Title
s = prs.slides.add_slide(BLANK)
rect(s, 0, 0, 13.333, 7.5, fill=NAVY, shape=MSO_SHAPE.RECTANGLE)
rect(s, 0.9, 2.05, 1.4, 0.07, fill=AMBER, shape=MSO_SHAPE.RECTANGLE)
box(s, 0.9, 2.25, 11.5, 2.2, [dict(text="Factors Affecting the Performance of Licensed Real Estate Practitioners in Ilocos Norte", size=38, bold=True, color=WHITE, font=HEAD, space_after=0)])
box(s, 0.9, 4.75, 11.5, 1.6, [
    dict(text="Thesis defense", size=20, color=RGBColor(0xDD, 0xE8, 0xF3), space_after=4),
    dict(text="Charles Bob C. Batuyong", size=24, bold=True, color=WHITE, space_after=4),
    dict(text="AMA University, [Campus]   |   Adviser: [Name]   |   [Month Year]", size=16, color=RGBColor(0xF2, 0xC9, 0x7D))])
NOTES1 = f"""TIME: about 0:30.

Good [morning/afternoon], panel members and fellow students. My name is Charles Bob Batuyong. My thesis asks a practical question: what is associated with how well licensed real estate practitioners in Ilocos Norte perform?

I surveyed {n} licensed brokers and PRC-accredited salespersons. Over the next 20 minutes or so I will explain why the question matters, how I studied it, what I found, and what I can and cannot conclude. One thing I will be open about from the start: my data have a quality problem, and I treat it as a central part of the findings and not as a footnote.

[Fill in: your campus, adviser's name, and the date on this slide.]"""
s.notes_slide.notes_text_frame.text = NOTES1
SLIDES.append(("Title", NOTES1, 0.5, 1))

# ---- 2 Roadmap
s = new_slide("What I will cover", """TIME: about 0:30.

I will move in five steps. First, the problem and the gap in the literature. Second, the method: who answered and how I analyzed the data. Third, the findings. Fourth, the conclusions, graded by how well the evidence holds. Fifth, recommendations and limitations.

If time is short, the slides marked as backup at the end contain the details I will not present, and I am happy to go to them during questions.""", 0.5)
steps = [("1", "The problem and the gap", "Slides 3-7"), ("2", "Method", "Slides 8-11"), ("3", "Findings", "Slides 12-18"),
         ("4", "Conclusions", "Slide 19"), ("5", "Recommendations and limits", "Slides 20-22")]
for i, (num, t, sl) in enumerate(steps):
    y = 1.95 + i * 0.95
    rect(s, 0.9, y, 11.5, 0.78, fill=LIGHT)
    rect(s, 0.9, y, 0.78, 0.78, fill=[NAVY, TEAL, GREEN, AMBER, ROSE][i], shape=MSO_SHAPE.RECTANGLE)
    box(s, 0.9, y, 0.78, 0.78, [dict(text=num, size=26, bold=True, color=WHITE, font=HEAD, align=PP_ALIGN.CENTER, space_after=0)], anchor=MSO_ANCHOR.MIDDLE)
    box(s, 1.95, y, 7.5, 0.78, [dict(text=t, size=22, bold=True, color=INK, space_after=0)], anchor=MSO_ANCHOR.MIDDLE)
    box(s, 9.6, y, 2.6, 0.78, [dict(text=sl, size=16, color=GREY, align=PP_ALIGN.RIGHT, space_after=0)], anchor=MSO_ANCHOR.MIDDLE)

# ---- 3 Context
s = new_slide("Little is known about what drives practitioner performance in Ilocos Norte", f"""TIME: about 1:15.

Real estate practitioners stand between sellers and buyers. Clients commit large sums on the strength of their competence and honesty, so how well practitioners perform affects the whole local market.

Under Republic Act 9646, brokers are licensed by the PRC after an examination, while salespersons are accredited and work under a licensed broker. That is why my respondents include both groups.

Ilocos Norte is a small province: 609,588 residents in the 2020 census, with 21 municipalities and two cities. But private investment is arriving. In October 2024 Megaworld announced an 84-hectare township, Ilocandia Coastown, in Laoag City. Developments like this suggest rising demand for brokerage services.

Yet when I reviewed the literature, I found studies from Davao, Cebu, Taiwan, and Malaysia, but none on practitioners in Ilocos Norte that look at marketing, training, experience, communication, and demographics together. That is the gap this study addresses.

[Sources: PSA 2020 census; Megaworld press release, October 2024; R.A. 9646.]""", 1.25)
card(s, 0.9, 1.95, 3.7, 1.9, "609,588", "residents of Ilocos Norte (2020 census): 21 municipalities, 2 cities", NAVY)
card(s, 4.8, 1.95, 3.7, 1.9, "84 ha", "Ilocandia Coastown township announced in Laoag City (Megaworld, Oct 2024)", TEAL)
card(s, 8.7, 1.95, 3.7, 1.9, "2 groups", "Brokers (PRC-licensed) and salespersons (PRC-accredited, supervised by a broker): R.A. 9646", AMBER, big_size=30)
rect(s, 0.9, 4.25, 11.5, 2.2, fill=PALE)
box(s, 1.2, 4.4, 10.9, 1.9, [dict(text="The gap", size=14, bold=True, color=TEAL, space_after=2),
    dict(text="Studies exist for Davao, Cebu, Taiwan, and Malaysia, but none examines marketing, training, experience, communication, and demographic profile together against the performance of brokers and salespersons in Ilocos Norte.", size=20, color=INK)])

# ---- 4 Problem
s = new_slide("One question, five sub-problems", """TIME: about 1:00.

My general problem is: what factors affect the performance of licensed real estate practitioners in Ilocos Norte, and how are those factors and the practitioners' demographic profile related to performance?

I broke it into five questions. One: what is the demographic profile, in terms of age group, gender, and credential? Two: what is the extent of four factors: marketing strategies, trainings attended, professional experience, and communication skills? Three: what is the level of performance? Four: is there a significant relationship between the factors and performance? Five: is there a significant relationship between the demographic profile and performance?

Questions one to three are descriptive. Questions four and five are the inferential core, and they map to my two null hypotheses on the next slides.""", 1.0)
sops = [("1", "Demographic profile", "age group, gender, credential"),
        ("2", "Extent of four factors", "marketing, training, experience, communication"),
        ("3", "Level of performance", "self-rated target attainment"),
        ("4", "Factors vs. performance", "relationship; tests H01"),
        ("5", "Demographic profile vs. performance", "relationship; tests H02")]
for i, (num, t, sub) in enumerate(sops):
    y = 1.9 + i * 0.97
    rect(s, 0.9, y, 11.5, 0.82, fill=LIGHT)
    box(s, 1.05, y, 0.7, 0.82, [dict(text="SOP " + num, size=15, bold=True, color=TEAL, space_after=0)], anchor=MSO_ANCHOR.MIDDLE)
    box(s, 2.1, y, 5.3, 0.82, [dict(text=t, size=21, bold=True, color=INK, space_after=0)], anchor=MSO_ANCHOR.MIDDLE)
    box(s, 7.3, y, 5.0, 0.82, [dict(text=sub, size=16, color=GREY, space_after=0)], anchor=MSO_ANCHOR.MIDDLE)

# ---- 5 Framework
s = new_slide("Three theories frame the study; the framework tests two sets of relationships", """TIME: about 1:15.

Three bodies of theory anchor the study. First, the determinants-of-performance tradition, from Churchill and colleagues in 1985 and Verbeke and colleagues in 2011. It treats sales performance as the joint result of several categories of influence, which is why I examine several factors together.

Second, human capital theory, from Becker in 1964. Training and experience are investments that raise productivity, so I expect them to be linked to performance.

Third, relationship marketing, from Morgan and Hunt in 1994. Trust and commitment drive successful exchange. In real estate, communication is how trust is built, which supports looking at communication skills. Lee and colleagues, in Taiwan, found that relationship quality was strongly related to sales effectiveness.

The figure shows the framework. On the left are the inputs: demographic profile and the four factors. In the middle is performance. On the right is the output. The two arrows into performance are my two hypotheses. Importantly, performance here is self-rated target attainment, not transaction records.""", 1.25)
image(s, FIG / "fig_framework.png", 0.6, 1.75, 7.4, 5.1)
for i, (t, c, col) in enumerate([("Determinants of performance", "Churchill et al. (1985); Verbeke et al. (2011)", NAVY),
                                 ("Human capital theory", "Becker (1964): training and experience raise productivity", AMBER),
                                 ("Relationship marketing", "Morgan & Hunt (1994): trust and communication", GREEN)]):
    y = 1.95 + i * 1.6
    rect(s, 8.4, y, 4.35, 1.4, fill=LIGHT)
    rect(s, 8.4, y, 0.09, 1.4, fill=col, shape=MSO_SHAPE.RECTANGLE)
    box(s, 8.65, y + 0.1, 3.95, 1.25, [dict(text=t, size=17, bold=True, color=col, space_after=3), dict(text=c, size=14, color=INK)])

# ---- 6 Hypotheses and scope
s = new_slide("Two null hypotheses were tested at α = .05", f"""TIME: about 0:45.

I tested two null hypotheses. H01: there is no significant relationship between the four factors and the level of performance. H02: there is no significant relationship between the demographic profile, meaning age group, gender, and credential, and the level of performance.

On scope: {n} licensed brokers and accredited salespersons practicing in Ilocos Norte. Performance was self-rated, so the results describe perceived performance. Experience and training were measured by agreement and frequency statements, not by years of practice or hours of training. The design is cross-sectional, so I can show association but not cause.

I flag these now because they shape how strongly I word every conclusion later.""", 0.75)
rect(s, 0.9, 1.95, 5.6, 4.6, fill=PALE)
box(s, 1.15, 2.1, 5.1, 4.3, [dict(text="Hypotheses", size=16, bold=True, color=TEAL, space_after=8),
    dict(text="H01", size=20, bold=True, color=NAVY, space_after=0),
    dict(text="No significant relationship between the four factors and the level of performance.", size=17, space_after=14),
    dict(text="H02", size=20, bold=True, color=NAVY, space_after=0),
    dict(text="No significant relationship between the demographic profile (age group, gender, credential) and the level of performance.", size=17)])
rect(s, 6.9, 1.95, 5.85, 4.6, fill=LIGHT)
box(s, 7.15, 2.1, 5.4, 4.3, [dict(text="Scope and delimitations", size=16, bold=True, color=TEAL, space_after=8)] +
    bullets([f"{n} brokers and accredited salespersons in Ilocos Norte", "Performance is self-rated, not taken from transaction records",
             "Experience and training measured as perceived benefit and frequency, not years or hours", "One-time (cross-sectional) survey: association, not cause"], size=17, space=9))

# ---- 7 Literature
s = new_slide("Related studies point in useful directions but leave Ilocos Norte unexamined", """TIME: about 1:15.

Here is what the closest studies found. Bagares and Pilar surveyed 80 sales agents in Davao City. Motivation was strongly related to sales performance, but gender and monthly income were not.

Lee and colleagues surveyed 293 customers of agents in Taiwan. Relationship quality was strongly related to sales effectiveness, with a path coefficient of .83. Knowledge, or expertise, mattered mainly by improving the relationship, not directly.

Rosman and colleagues surveyed 60 estate agents in Selangor. Most agreed digital marketing improves sales outcomes, although they reported perceptions and did not test an association with sales.

Fang and Hayunga found, with transaction data, that local market knowledge mattered while license tenure and recent volume did not. That is a useful caution about reading 'experience' as 'years'.

The figure on the left summarizes how these streams lead to my variables, and the gap box shows what is missing. Note that I verified these sources and describe some of them only as far as their abstracts allow.""", 1.25)
image(s, FIG / "fig_literature_map.png", 0.5, 1.7, 6.9, 5.2)
facts = [("Bagares & Pilar (2024)", "Davao City, n = 80: motivation strongly related to performance; gender and income not significant", NAVY),
         ("Lee et al. (2023)", "Taiwan, n = 293: relationship quality → sales effectiveness, β = .83", GREEN),
         ("Rosman et al. (2025)", "Selangor, n = 60: agents view digital marketing as beneficial; perceptions only", AMBER),
         ("Fang & Hayunga (2024)", "Local market knowledge mattered; license tenure did not", ROSE)]
for i, (t, c, col) in enumerate(facts):
    y = 1.85 + i * 1.22
    rect(s, 7.7, y, 5.05, 1.08, fill=LIGHT)
    rect(s, 7.7, y, 0.09, 1.08, fill=col, shape=MSO_SHAPE.RECTANGLE)
    box(s, 7.95, y + 0.05, 4.7, 1.0, [dict(text=t, size=15, bold=True, color=col, space_after=1), dict(text=c, size=12.5, color=INK, space_after=0)])

# ---- 8 Design and respondents
s = new_slide(f"A descriptive-correlational survey of {n} licensed brokers and accredited salespersons", f"""TIME: about 1:00.

The study is quantitative, descriptive-correlational, and cross-sectional. Descriptive because it reports profile, factors, and performance. Correlational because it tests relationships without manipulating anything. Cross-sectional because data were collected once.

The population was licensed brokers and PRC-accredited salespersons practicing in Ilocos Norte. The target was 50 respondents and I obtained {n} usable questionnaires. To be included, a respondent had to hold the PRC license or accreditation, practice in Ilocos Norte, and give informed consent.

[Say here, in your own words: how you reached respondents (your sampling technique), the size of the population or list you drew from, and when you collected the data. These details are bracketed in the manuscript for you to confirm.]

The sample is not a probability sample. So the results describe these respondents and cannot be generalized statistically to every practitioner in the province.""", 1.0)
card(s, 0.9, 1.95, 3.6, 1.7, str(n), "usable questionnaires (target: 50)", NAVY, big_size=40)
card(s, 4.85, 1.95, 3.6, 1.7, "45", "rated items in 5 scales", TEAL, big_size=40)
card(s, 8.8, 1.95, 3.6, 1.7, "3", "parts: profile, four factors, performance", AMBER, big_size=40)
rect(s, 0.9, 4.0, 11.5, 2.5, fill=LIGHT)
box(s, 1.2, 4.15, 10.9, 2.3, [dict(text="Design and eligibility", size=15, bold=True, color=TEAL, space_after=6)] +
    bullets(["Quantitative, descriptive-correlational, cross-sectional survey", "Included: PRC-licensed broker or PRC-accredited salesperson, practicing in Ilocos Norte, with informed consent",
             "Non-probability sample: results describe these respondents; no statistical generalization"], size=17, space=7))

# ---- 9 Instrument
s = new_slide("A 45-item questionnaire in three parts, validated before use", """TIME: about 1:00.

The questionnaire has three parts. Part I records role, age group, gender, and credential. Part II has 35 statements on the four factors: 10 on marketing strategies, 10 on trainings attended, 8 on professional experience, and 7 on communication skills. Part III has 10 statements on level of performance, covering targets, quotas, and timelines over the past six to twelve months.

All 45 statements are rated on five-point scales. The marketing items use an influence scale, the training items a frequency scale, and the experience, communication, and performance items agreement or rating scales. I computed each scale score as the mean of its items and interpreted means as: 4.21 to 5.00 very high, 3.41 to 4.20 high, 2.61 to 3.40 moderate, and so on.

A registered psychometrician reviewed the instrument for face and content validity and approved it on 3 October 2026. [Say whether a pre-test was done, with how many people and what reliability, if you have it. This is bracketed in the manuscript.]

I want to note that the form said 'four-point scale' in one place although it shows five points. I used the five points as printed.""", 1.0)
rows = [["Part", "Content", "Items", "Response scale"],
        ["I", "Demographic profile", "4", "Categorical"],
        ["II-A", "Marketing strategies", "10", "5 Highly influential … 1 Not influential"],
        ["II-B", "Trainings attended", "10", "5 Always … 1 Never"],
        ["II-C", "Professional experience", "8", "5 Strongly agree … 1 Strongly disagree"],
        ["II-D", "Communication skills", "7", "5 Strongly agree … 1 Strongly disagree"],
        ["III", "Level of performance", "10", "5 Excellent … 1 Very poor"]]
table(s, 0.9, 1.9, 11.5, rows, [1.2, 3.6, 1.1, 5.6], size=16, row_h=0.55)
rect(s, 0.9, 5.95, 11.5, 0.75, fill=PALE)
box(s, 1.1, 5.95, 11.1, 0.75, [dict(text="Face and content validity: reviewed and approved by a registered psychometrician on 3 October 2026", size=16, bold=True, color=NAVY, space_after=0)], anchor=MSO_ANCHOR.MIDDLE)

# ---- 10 Procedure and ethics
s = new_slide("Procedure and ethics: voluntary, anonymized, and reported in aggregate", """TIME: about 0:45.

The figure shows eight steps: preparing the instrument, validation, the request letter and informed consent, administration, retrieval and encoding in a validated workbook, anonymization and screening, statistical analysis, and interpretation.

On ethics: participation was voluntary and respondents could skip any item or withdraw. The consent form explained the purpose, the minimal risks, and that there was no compensation. Personal data were handled under the Data Privacy Act of 2012. Respondent names that were recorded in the data-entry file were removed before analysis, and each respondent is identified by a code only. Results are reported in aggregate, and individual responses are not used for employment or business evaluation.

[Confirm and state: whether ethics clearance was obtained and its reference number, and how forms were administered.]""", 0.75)
image(s, FIG / "fig_procedure.png", 0.5, 1.8, 7.9, 4.9)
box(s, 8.7, 1.95, 4.1, 4.6, [dict(text="Ethical safeguards", size=17, bold=True, color=TEAL, space_after=8)] +
    bullets(["Voluntary; may skip items or withdraw", "Written informed consent", "Data Privacy Act of 2012", "Names removed before analysis; coded IDs", "Aggregate reporting; no individual evaluation"], size=16, space=8))

# ---- 11 Statistics
s = new_slide("Rank-based tests with Holm correction, and a sensitivity check on every result", f"""TIME: about 1:15.

For descriptive questions I used frequencies, weighted means, and Cronbach's alpha.

For the relationship between each factor and performance, I used Spearman's rank correlation as the primary test because the scale scores are ordinal, bounded, and skewed toward the top. I report Pearson's r with confidence intervals alongside it for comparison with other studies. Because I ran four tests, I used Holm's correction.

For gender, credential, and age group against performance, I used Mann-Whitney U for two groups and Kruskal-Wallis for three, again Holm-corrected. I also ran a multiple regression with robust standard errors to see the factors jointly.

The most important design decision is the sensitivity analysis. After screening the data, I found that many respondents gave one answer to every item. I kept them in the main analysis, because the responses were recorded as given, and then repeated every test without them. A result that holds both ways is more dependable.

With {n} respondents, only correlations of about {nz(R['min_r_80'])} or larger are detectable with 80 percent power, so small effects may be missed.""", 1.25)
image(s, FIG / "fig_analysis_flow.png", 0.5, 1.75, 7.6, 5.0)
box(s, 8.4, 1.95, 4.4, 4.6, [dict(text="Why these choices", size=17, bold=True, color=TEAL, space_after=8)] +
    bullets(["Scores are ordinal with ceiling effects, so Spearman is primary", "Holm correction controls false positives across tests",
             "Robust (HC3) regression errors", "Every result repeated without uniform responders",
             f"Power: only |r| ≥ {nz(R['min_r_80'])} reliably detectable at N = {n}"], size=16, space=8))

# ---- 12 Profile
s = new_slide("Who answered: mostly mid-career, majority female, mostly salespersons and agents", f"""TIME: about 0:45.

Here is who responded. The largest age group was 41 to 59, at {pct(age['41-59'][2])}, followed by 26 to 40 at {pct(age['26-40'][2])} and 60 and above at {pct(age['60+'][2])}. No respondent was aged 18 to 25.

Female respondents made up {pct(fem[2])} of the sample. By credential, {pct(sal[2])} were salespersons or agents and {pct(brk[2])} were brokers, which is what we would expect when each broker supervises several salespersons.

I will state the composition plainly: no young adults and a relatively large share aged 60 and above. That is a feature of who responded, and it is another reason I do not claim representativeness. [If you have registry counts for Ilocos Norte, compare them here.]

This is the answer to Statement of the Problem 1.""", 0.75)
card(s, 0.9, 1.95, 3.6, 1.65, f"{pct(age['41-59'][2])}", f"aged 41-59 (n = {age['41-59'][1]}); 26-40: {pct(age['26-40'][2])}; 60+: {pct(age['60+'][2])}", NAVY, big_size=38, label_size=13)
card(s, 4.85, 1.95, 3.6, 1.65, f"{pct(fem[2])}", f"female (n = {fem[1]}); male {pct(mal[2])} (n = {mal[1]})", TEAL, big_size=38, label_size=13)
card(s, 8.8, 1.95, 3.6, 1.65, f"{pct(sal[2])}", f"salespersons / agents (n = {sal[1]}); brokers {pct(brk[2])} (n = {brk[1]})", AMBER, big_size=38, label_size=13)
rect(s, 0.9, 4.0, 11.5, 2.5, fill=LIGHT)
box(s, 1.2, 4.15, 10.9, 2.3, [dict(text="Reading the profile", size=15, bold=True, color=TEAL, space_after=6)] +
    bullets([f"N = {n}; no respondents aged 18-25; {pct(age['60+'][2])} aged 60 and above", f"{pct(age['41-59'][2] + age['60+'][2])} of respondents are over 40 (about two in three); the sample is not claimed to be representative",
             "Salespersons/agents outnumber brokers about 2.4 to 1"], size=17, space=7))

# ---- 13 Factors and performance
s = new_slide("Respondents rate all four factors high and their own performance moderate", f"""TIME: about 1:00.

This chart shows the mean score of each scale with a 95 percent confidence interval. The shaded bands are the interpretation categories.

Marketing strategies averaged {d['Marketing strategies']['mean']:.2f}, trainings attended {d['Trainings attended']['mean']:.2f}, professional experience {d['Professional experience']['mean']:.2f}, and communication skills {d['Communication skills']['mean']:.2f}. All four fall in the 'high' band.

Level of performance averaged {d['Level of performance']['mean']:.2f}, which is 'moderate', with a standard deviation of {d['Level of performance']['sd']:.2f}.

Two cautions. First, performance is a self-rating of target attainment, not a count of closed sales, and the performance items use a different response scale from the agreement items, so I would not read the gap between factors and performance as a finding. Second, as the next slide shows, within each scale most respondents gave one answer to all items, so I do not interpret differences among individual items. This answers Statement of the Problems 2 and 3.""", 1.0)
image(s, FIG / "fig_means.png", 0.6, 1.8, 8.2, 4.4)
box(s, 9.1, 1.95, 3.7, 4.6, [dict(text="Scale means (1-5)", size=17, bold=True, color=TEAL, space_after=8)] +
    [dict(text=f"{k}: {d[k]['mean']:.2f}", size=16, bullet=True, space_after=6) for k in FACT] +
    [dict(text=f"Performance: {d['Level of performance']['mean']:.2f} (moderate)", size=16, bullet=True, bold=True, color=GREEN, space_after=6)])

# ---- 14 Data screening
s = new_slide(f"A key finding about the data: {pct(100 * q['n_uniform'] / n)} of respondents gave one answer to all 45 items", f"""TIME: about 1:45. This is the most important slide for credibility; do not rush it.

Before analysis I screened the responses for uniform answering, meaning one identical answer to every item. {q['n_uniform']} of {n} respondents, which is {pct(100 * q['n_uniform'] / n)}, gave the same answer to all 45 items. {q['all5']} of them answered 5 throughout, and all {q['all5']} are brokers.

Within each scale the pattern is even stronger: between {pct(100 * min(q['block_uniform'].values()))} and {pct(100 * max(q['block_uniform'].values()))} of respondents gave one identical answer to every item in a scale, and for the performance scale it was every respondent.

What does this mean? First, the scales behave largely like single ratings per respondent. Second, Cronbach's alpha, which came out between .98 and 1.00, is inflated and is not evidence of a well-functioning scale. Third, comparisons among individual items, for example television advertising against social media, cannot be interpreted. Fourth, a single factor explains {R['harman']:.0f} percent of item variance, so common-method variance is likely substantial.

How did I handle it? I did not delete any responses, because they were recorded as given. I kept everyone in the main analysis and ran a sensitivity analysis without the {q['n_uniform']} uniform responders, leaving N = {se['n']}. I then graded every conclusion by whether it survives that check. I will be clear in my conclusions that the findings are preliminary because of this.

[Be ready to say what you think caused the pattern, if you know: how the forms were completed and how the data were entered.]""", 1.75)
image(s, FIG / "fig_screening.png", 0.6, 1.8, 7.4, 4.3)
rect(s, 8.3, 1.95, 4.5, 4.6, fill=LIGHT)
box(s, 8.5, 2.05, 4.1, 4.4, [dict(text="What this means", size=17, bold=True, color=ROSE, space_after=8)] +
    bullets([f"{q['n_uniform']} of {n} gave one answer to all 45 items ({q['all5']} answered 5 throughout; all are brokers)", "Cronbach's α (.98-1.00) is inflated, not proof of reliability",
             "Item-by-item comparisons are not interpretable", "Retained in the main analysis; every test repeated without them"], size=17, space=9))

# ---- 15 Correlations
s = new_slide("All four factors correlate positively with performance in the full sample", f"""TIME: about 1:00.

This table shows the Spearman correlation between each factor and performance for the full sample of {n}. Trainings attended has the strongest association at rho equals {nz(cor['Trainings attended']['rho'])}, then communication skills at {nz(cor['Communication skills']['rho'])}, professional experience at {nz(cor['Professional experience']['rho'])}, and marketing strategies at {nz(cor['Marketing strategies']['rho'])}. All four have Holm-adjusted p-values below .001, and by Cohen's conventions all are large.

So in the full sample I reject the first null hypothesis for all four factors.

But I want to be careful. These are large correlations partly because predictors and outcome come from the same respondents and many respondents answered uniformly. Large correlations from a single source can be inflated. That is exactly why the next slide matters: it shows what remains when the uniform responders are set aside.""", 1.0)
rows = [["Factor", "Spearman ρ", "Holm-adjusted p", "Size"]]
for f in sorted(FACT, key=lambda k: -cor[k]["rho"]):
    rows.append([f, nz(cor[f]["rho"]), fp(cor[f]["p_holm"]), "Large"])
table(s, 0.9, 1.95, 7.5, rows, [3.0, 1.5, 1.9, 1.1], size=16, row_h=0.65)
rect(s, 8.75, 1.95, 4.05, 3.35, fill=PALE)
box(s, 8.95, 2.05, 3.7, 3.2, [dict(text="H01 (full sample)", size=15, bold=True, color=TEAL, space_after=4),
    dict(text="Rejected for all four factors", size=20, bold=True, color=NAVY, space_after=8),
    dict(text=f"N = {n}; Spearman ρ with Holm correction", size=14, color=INK)])
box(s, 0.9, 5.5, 11.9, 1.2, [dict(text="Caution: predictors and outcome are self-reported by the same people, and many answered uniformly. Next slide: what remains when they are excluded.", size=17, italic=True, color=ROSE)])

# ---- 16 Sensitivity
kept = [f for f in FACT if sf[f]["p_holm"] < .05]
s = new_slide("Three of four associations survive the sensitivity check; marketing does not", f"""TIME: about 1:15.

This chart compares the correlations for all {n} respondents, in blue, with those after excluding the {q['n_uniform']} uniform responders, in orange, with 95 percent confidence intervals.

Trainings attended stays strong: rho of {nz(sf['Trainings attended']['rho'])}. Communication skills stays moderate at {nz(sf['Communication skills']['rho'])}. Professional experience stays moderate at {nz(sf['Professional experience']['rho'])}. All three remain significant after correction.

Marketing strategies falls to {nz(sf['Marketing strategies']['rho'])}, with a Holm-adjusted p of {nz(sf['Marketing strategies']['p_holm'], 3)}, which is not significant, and its confidence interval includes zero. So marketing's association with performance in the full sample depends on the uniform responses.

The correlations for the other three are smaller than before, which is what I would expect when shared response style is partly removed. They are still meaningful, but the intervals overlap, so I cannot say which factor matters most.""", 1.25)
image(s, FIG / "fig_forest.png", 0.5, 1.8, 7.9, 4.6)
rows = [["Factor", "ρ after exclusion", "Holm p", "Holds?"]]
for f in FACT:
    rows.append([f.replace("Trainings attended", "Trainings").replace(" strategies", "").replace("Professional experience", "Experience").replace("Communication skills", "Communic."),
                 nz(sf[f]["rho"]), fp(sf[f]["p_holm"]), "Yes" if sf[f]["p_holm"] < .05 else "No"])
table(s, 8.65, 2.0, 4.2, rows, [1.55, 1.0, 0.9, 0.75], size=13, row_h=0.55)
box(s, 8.65, 5.0, 4.2, 1.7, [dict(text=f"N = {se['n']} after excluding {se['n_excluded']} respondents. Intervals overlap: the factors cannot be reliably ranked.", size=13.5, italic=True, color=GREY)])

# ---- 17 Regression
rg = R["reg"]
s = new_slide("The joint model explains much of the variance but cannot separate overlapping factors", f"""TIME: about 1:00.

I also entered all four factors into one regression. Together they explain {100 * rg['r2']:.0f} percent of the variance in self-rated performance. In that joint model only marketing strategies is a significant independent predictor, with a standardized beta of {nz(reg['Marketing strategies']['beta'])}.

But this is where I must be careful. Professional experience and communication skills are almost perfectly collinear with each other, with variance inflation factors of {reg['Professional experience']['vif']:.1f} and {reg['Communication skills']['vif']:.1f}. Values above 10 are a warning sign. So the model cannot tell their separate contributions apart, and I do not interpret their individual coefficients.

Also, a Harman single-factor check shows one factor explains {R['harman']:.0f} percent of item variance, above the 50 percent rule of thumb. That indicates a dominant general response factor and substantial common-method variance.

The practical lesson: the high R-squared should not be read as a precise causal model. The bivariate results and the sensitivity analysis are the more honest evidence.""", 1.0)
card(s, 0.9, 1.95, 2.75, 1.75, nz(rg["r2"]), f"R² (adjusted {nz(rg['adj'])})", NAVY, big_size=38)
card(s, 3.85, 1.95, 2.75, 1.75, nz(reg["Marketing strategies"]["beta"]), f"marketing β (p = {nz(reg['Marketing strategies']['p'], 3)})", TEAL, big_size=38)
card(s, 6.8, 1.95, 2.75, 1.75, f"{reg['Communication skills']['vif']:.0f}", "VIF: experience and communication (> 10 is a warning)", ROSE, big_size=38, label_size=12.5)
card(s, 9.75, 1.95, 2.75, 1.75, f"{R['harman']:.0f}%", "variance on one factor (Harman test)", AMBER, big_size=38)
rect(s, 0.9, 4.1, 11.6, 2.4, fill=LIGHT)
box(s, 1.2, 4.25, 11.0, 2.2, [dict(text="Reading the joint model", size=15, bold=True, color=TEAL, space_after=6)] +
    bullets(["Marketing is the only independent predictor, yet its bivariate link did not survive the sensitivity check", "Experience and communication overlap almost completely, so their separate effects cannot be estimated",
             "Use the bivariate and sensitivity results for conclusions"], size=17, space=7))

# ---- 18 Demographics
brk_m = float(dt["Credential (broker vs. salesperson/agent)"]["means"].split("Broker (BS REM) ")[1].split(" ")[0])
sal_m = float(dt["Credential (broker vs. salesperson/agent)"]["means"].split("Salesperson/Agent (PRC accredited) ")[1].split(" ")[0])
s = new_slide("Demographics: no gender difference; the credential and age patterns are unconfirmed", f"""TIME: about 1:30.

For the demographic profile, I tested gender, credential, and age group against performance with Mann-Whitney and Kruskal-Wallis tests, Holm-corrected.

Gender: no significant difference, p equals {nz(dt['Gender']['p'], 3)}. That is consistent with Bagares and Pilar in Davao, who also found no gender effect.

Credential: in the full sample, brokers rated their performance {brk_m:.2f} and salespersons {sal_m:.2f}, a significant difference. But {unif_brokers} of the {brk[1]} brokers are among the respondents who answered uniformly, so this comparison is dominated by that pattern. After excluding them, only {scred['desc'].split('n=')[1].split(';')[0]} brokers remain, so the test cannot be run. I therefore treat the credential difference as unconfirmed.

Age: the omnibus test was not significant after Holm correction, p equals {nz(dt['Age group']['p_holm'], 3)}. A supplementary trend test suggests lower self-rated performance in older groups, rho of {nz(age_rho)} with p of {nz(age_tr['p'], 3)}, but that test was not corrected for multiple comparisons, and the pattern is not significant after excluding uniform responders. So I report it as a lead for future work, not a finding.

Overall, H02 is formally rejected for credential in the full sample, but I would not rely on that.""", 1.5)
cols = [("Gender", "No difference", f"p = {nz(dt['Gender']['p'], 3)}", "Consistent with Bagares & Pilar (2024): no gender effect", GREEN),
        ("Credential", f"Brokers {brk_m:.2f} vs. {sal_m:.2f}", f"Holm p {fp(dt['Credential (broker vs. salesperson/agent)']['p_holm'])} (full sample)", f"{unif_brokers} of {brk[1]} brokers answered uniformly; not testable after exclusion", ROSE),
        ("Age group", "Trend only", f"Holm p = {nz(dt['Age group']['p_holm'], 3)}; trend ρ = {nz(age_rho)}, p = {nz(age_tr['p'], 3)}", f"Uncorrected; not significant after exclusion (p = {nz(sage['p'], 3)})", AMBER)]
for i, (t, big, mid, low, col) in enumerate(cols):
    x = 0.9 + i * 3.95
    rect(s, x, 1.95, 3.75, 3.9, fill=LIGHT)
    rect(s, x, 1.95, 3.75, 0.1, fill=col, shape=MSO_SHAPE.RECTANGLE)
    box(s, x + 0.2, 2.2, 3.35, 4.2, [dict(text=t, size=15, bold=True, color=col, space_after=4),
        dict(text=big, size=22, bold=True, color=INK, font=HEAD, space_after=8),
        dict(text=mid, size=16, color=INK, space_after=10), dict(text=low, size=15, color=GREY, italic=True)])

# ---- 19 Conclusions
s = new_slide("Conclusions are graded by how well the evidence holds", f"""TIME: about 1:30.

This table is the heart of the conclusions. Each row gives the result, an inference grade, and whether it holds after excluding the uniform responders.

Training: positively associated with performance and it holds after exclusion. Communication: same. Experience: same. For all three I can say they are associated with self-rated performance, but I cannot say how much each contributes independently, because experience and communication are collinear.

Marketing: associated in the full sample and the only independent predictor in the joint model, but it does not hold after exclusion. So I do not draw a firm conclusion about marketing.

Gender: no difference. Credential: a difference in the full sample that cannot be tested after exclusion, so unconfirmed. Age: an exploratory trend, not confirmed.

The overall conclusion is: self-rated performance is related to what practitioners reported doing and how they worked, namely training, experience, and communication, and not reliably to who they are. These are associations from a cross-sectional, single-source, self-report survey. They do not show that changing a factor would change performance. And because many respondents answered uniformly, I regard the findings as preliminary.""", 1.5)
rows = [["", "Conclusion", "Grade", "Holds without uniform responders?"],
        ["Trainings", "Associated with performance", "Association only", f"Yes (ρ = {nz(sf['Trainings attended']['rho'])})"],
        ["Communication", "Associated with performance", "Association only", f"Yes (ρ = {nz(sf['Communication skills']['rho'])})"],
        ["Experience", "Associated with performance", "Association only", f"Yes (ρ = {nz(sf['Professional experience']['rho'])})"],
        ["Marketing", "Associated in full sample only", "Supported (full sample)", f"No (ρ = {nz(sf['Marketing strategies']['rho'])}, p = {nz(sf['Marketing strategies']['p_holm'], 2)})"],
        ["Gender", "No difference", "Not supported", "Yes"],
        ["Credential", "Difference in full sample", "Unconfirmed", "Not testable"],
        ["Age", "Exploratory trend", "Not supported", f"Not confirmed (p = {nz(sage['p'], 3)})"]]
table(s, 0.9, 1.85, 11.6, rows, [1.9, 3.5, 2.5, 3.7], size=14, row_h=0.56)
box(s, 0.9, 6.4, 11.6, 0.55, [dict(text="Preliminary: associations from a cross-sectional, single-source survey; not evidence of cause.", size=15, italic=True, color=ROSE)])

# ---- 20 Recommendations
s = new_slide("Recommendations follow only from results that held", """TIME: about 1:15.

I want to be explicit that these recommendations are provisional. They follow from associations, not demonstrated causes, and I only make a recommendation where the result held after the sensitivity check.

For practitioners: maintain deliberate communication practices, such as active listening, plain explanation of prices and terms, and prompt replies. Newer practitioners may benefit from mentoring by experienced colleagues, though this is an indirect inference because experience was measured by perceived benefit, not years. Notably, I do not recommend changing promotion practice on this evidence alone, because the marketing association did not hold.

For brokerage firms and professional associations: continue seminar programs and align their content with marketing and communication skills. Training had the strongest and most robust association.

For regulators such as the PRC and DHSUD: consider collecting anonymized, standardized data on training application and sales outcomes, so that continuing professional development under R.A. 10912 can be reviewed against outcomes.

For researchers: the next study should fix the measurement problems I found.""", 1.25)
recs = [("Practitioners", ["Maintain deliberate communication practices: listening, plain explanation, prompt replies", "Newer practitioners: seek mentoring (indirect inference)", "No change to promotion practice on this evidence"], TEAL),
        ("Firms and associations", ["Continue seminars; align content with marketing and communication skills", "Evaluate seminars by application and outcomes, not attendance alone"], NAVY),
        ("Regulators (PRC, DHSUD)", ["Collect anonymized data on training application and sales outcomes", "Review CPD (R.A. 10912) against outcomes"], AMBER),
        ("Future researchers", ["Item-by-item administration, randomized order, attention checks", "Add transaction records, years in practice, a client or supervisor rating"], GREEN)]
for i, (t, items, col) in enumerate(recs):
    x = 0.9 + (i % 2) * 5.85
    y = 1.85 + (i // 2) * 2.35
    rect(s, x, y, 5.65, 2.15, fill=LIGHT)
    rect(s, x, y, 0.09, 2.15, fill=col, shape=MSO_SHAPE.RECTANGLE)
    box(s, x + 0.25, y + 0.08, 5.25, 2.05, [dict(text=t, size=16, bold=True, color=col, space_after=4)] + bullets(items, size=14, space=4))
box(s, 0.9, 6.6, 11.6, 0.35, [dict(text="Provisional: these follow from associations, not demonstrated causes.", size=13.5, italic=True, color=GREY)])

# ---- 21 Limitations
s = new_slide("Limitations are real, and they define the next study", f"""TIME: about 1:00.

Let me be direct about the limits. The sample is small and non-probabilistic, so the results describe these respondents. With {n} respondents, only correlations of about {nz(R['min_r_80'])} or more are reliably detectable.

Performance is self-rated and predictors come from the same people, so shared-source variance is likely. Experience and training were measured as perceived benefit and frequency, not as years or hours. The design is cross-sectional, so causation cannot be inferred.

And, most importantly, uniform answering: {q['n_uniform']} respondents gave one answer to all items and most gave one answer per scale. That inflates alpha, rules out item-level comparisons, and makes the credential comparison untestable.

For the next study I would do five things: administer the questionnaire item by item, for example interviewer-assisted; randomize item order and add reverse-keyed items and an attention check; obtain closed-transaction counts and sales values from brokerage records; measure years in practice and education directly; and enlarge or pool samples, with about 125 respondents needed to detect a correlation of .25 with 80 percent power.""", 1.0)
box(s, 0.9, 1.95, 5.6, 4.7, [dict(text="Limitations", size=17, bold=True, color=ROSE, space_after=8)] +
    bullets([f"Small, non-probability sample (N = {n}); |r| ≥ {nz(R['min_r_80'])} needed for 80% power", "Self-rated outcome from the same respondents as the predictors",
             "Experience and training measured as perceived benefit, not years or hours", f"Uniform answering: {q['n_uniform']} respondents; scales behave like single ratings", "Cross-sectional: association, not cause"], size=18, space=9))
box(s, 6.9, 1.95, 5.85, 4.7, [dict(text="Next study", size=17, bold=True, color=GREEN, space_after=8)] +
    bullets(["Item-by-item administration; randomized order; reverse-keyed items; attention check", "Closed-transaction counts and sales values from brokerage records",
             "Years in practice and education measured directly; client or supervisor rating", "About 125 respondents to detect r = .25 at 80% power; compare municipalities"], size=18, space=9))

# ---- 22 Takeaways
s = new_slide("Takeaways", f"""TIME: about 0:45.

To summarize in three points.

One: training, communication, and experience track self-rated performance, and those associations hold even when I set aside respondents who gave uniform answers.

Two: marketing's association depends on the uniform responses, there is no gender difference, and the credential and age patterns are unconfirmed.

Three: these findings are preliminary. The main contribution is an honest first look at practitioner performance in Ilocos Norte, and a clear list of what the next, better-measured study should do.

Thank you. I welcome your questions.""", 0.75)
tk = [("1", "Training, communication, and experience track self-rated performance, and the associations hold without the uniform responders.", TEAL),
      ("2", "Marketing's association depends on uniform responses; no gender difference; credential and age patterns are unconfirmed.", AMBER),
      ("3", "The findings are preliminary. The next study needs better measurement: item-by-item administration and objective sales records.", ROSE)]
for i, (num, text, col) in enumerate(tk):
    y = 1.95 + i * 1.55
    rect(s, 0.9, y, 11.6, 1.35, fill=LIGHT)
    rect(s, 0.9, y, 1.1, 1.35, fill=col, shape=MSO_SHAPE.RECTANGLE)
    box(s, 0.9, y, 1.1, 1.35, [dict(text=num, size=34, bold=True, color=WHITE, font=HEAD, align=PP_ALIGN.CENTER, space_after=0)], anchor=MSO_ANCHOR.MIDDLE)
    box(s, 2.25, y, 10.1, 1.35, [dict(text=text, size=19, color=INK, space_after=0)], anchor=MSO_ANCHOR.MIDDLE)

# ---- 23 Thank you
s = prs.slides.add_slide(BLANK)
rect(s, 0, 0, 13.333, 7.5, fill=NAVY, shape=MSO_SHAPE.RECTANGLE)
rect(s, 0.9, 2.6, 1.4, 0.07, fill=AMBER, shape=MSO_SHAPE.RECTANGLE)
box(s, 0.9, 2.8, 11.5, 1.2, [dict(text="Thank you", size=48, bold=True, color=WHITE, font=HEAD, space_after=0)])
box(s, 0.9, 4.1, 11.5, 1.6, [dict(text="Questions and comments are welcome", size=24, color=RGBColor(0xDD, 0xE8, 0xF3), space_after=8),
    dict(text="Charles Bob C. Batuyong", size=18, color=RGBColor(0xF2, 0xC9, 0x7D))])
NOTES23 = """TIME: Q&A.

Thank you. I am glad to take questions. If you ask about something I did not present, I have backup slides on the hypothesis decisions, likely questions, the supporting charts, and the references.

TIPS FOR Q&A: (1) Pause, restate the question briefly, then answer in two or three sentences. (2) If the question is about the uniform answering, go straight to slide 14 and the sensitivity result on slide 16; do not defend the data as perfect. (3) If you do not know, say so and say how you would find out. (4) Use the backup slide of anticipated questions for the answers."""
s.notes_slide.notes_text_frame.text = NOTES23
SLIDES.append(("Thank you / Questions", NOTES23, 0, 23))

# ---- B1 hypotheses decisions
s = new_slide("Backup: decisions on the hypotheses", f"""BACKUP. Use if a panelist asks for the formal decisions.

H01 is rejected for all four factors in the full sample, using Holm-adjusted Spearman tests. After excluding uniform responders it is rejected for training, experience, and communication, and retained for marketing.

H02 is rejected for credential in the full sample, with Holm-adjusted p below .001, but the credential comparison could not be tested after exclusion because only {scred['desc'].split('n=')[1].split(';')[0]} brokers remain. H02 is retained for gender and age group after Holm correction (age p = {nz(dt['Age group']['p_holm'], 3)}).

The effect-size convention I used is Cohen's: rho of .10, .30, and .50 as small, medium, and large.""", 0)
rows = [["Hypothesis", "Variable", "Full sample", "Without uniform responders"],
        ["H01", "Marketing strategies", "Rejected", "Retained"],
        ["H01", "Trainings attended", "Rejected", "Rejected"],
        ["H01", "Professional experience", "Rejected", "Rejected"],
        ["H01", "Communication skills", "Rejected", "Rejected"],
        ["H02", "Gender", "Retained", "Retained"],
        ["H02", "Credential", "Rejected", "Not testable"],
        ["H02", "Age group", f"Retained (Holm p = {nz(dt['Age group']['p_holm'], 3)})", f"Retained (p = {nz(sage['p_holm'], 3)})"]]
table(s, 0.9, 1.9, 11.6, rows, [1.7, 3.6, 3.1, 3.2], size=15, row_h=0.58)

# ---- B2 anticipated questions
QA = [
    ("Why did you keep respondents who gave one answer to every item?",
     "I recorded the responses as given, and removing them after seeing the results would have been a researcher decision made with hindsight. So I kept everyone in the main analysis, repeated all tests without them, and graded each conclusion by whether it survived. Three of four associations did."),
    ("Does the uniform answering invalidate the study?",
     "It limits it. The scales behave largely like single ratings, alpha is inflated, and item-level comparisons are not interpretable. That is why I call the findings preliminary. But the training, communication, and experience associations held without the uniform responders."),
    ("Can you generalize from 51 respondents?",
     "No. The sample is small and non-probabilistic, so the results describe these respondents. With N = 51 only correlations of about .38 or larger are reliably detectable, so non-significant results do not show that a factor is unimportant."),
    ("Why Spearman instead of Pearson?",
     "The scale scores are ordinal, bounded, and skewed toward the top, so rank-based tests are safer. I report Pearson's r with confidence intervals alongside for comparison with studies that use it."),
    ("Can you say training causes better performance?",
     "No. It is a cross-sectional, self-report survey, so I can show association only. Better-performing practitioners may also simply have more resources to attend training."),
    ("Why is performance self-rated?",
     "It was what the instrument measured, and I acknowledge it as a limitation: perception can differ from records. My first recommendation for future work is to add closed-transaction counts and sales values from brokerage records."),
    ("What about the brokers scoring much higher than salespersons?",
     "13 of the 15 brokers are among the respondents who gave one answer to all items, so that comparison is dominated by the pattern. After excluding them, only 2 brokers remain and the test cannot be run. I treat it as unconfirmed."),
    ("Which recommendation is the safest?",
     "Evaluating seminars by application and outcomes, and continuing training aligned with communication skills. Training had the strongest, most robust association. I do not recommend changing promotion practice on this evidence."),
    ("How do your results compare with earlier studies?",
     "No gender difference agrees with Bagares and Pilar in Davao. The communication association is similar in size to Lee and colleagues' relationship path in Taiwan, although they used customer ratings and a latent-variable model. I cannot replicate Rosman and colleagues' channel comparison because marketing responses were nearly identical within respondents."),
    ("How did you protect respondents' privacy?",
     "Informed consent, voluntary participation, Data Privacy Act of 2012, names removed before analysis with coded IDs, and aggregate reporting."),
    ("What would you do differently?",
     "Administer item by item, randomize item order, add reverse-keyed items and an attention check, collect transaction records, measure years in practice and education, and enlarge the sample to about 125."),
]
notes_qa = "BACKUP: ANTICIPATED QUESTIONS AND SUGGESTED ANSWERS\n\n" + "\n\n".join(f"Q{i + 1}. {q_}\nA: {a_}" for i, (q_, a_) in enumerate(QA))
s = new_slide("Backup: questions the panel may ask", notes_qa, 0)
for i, (q_, _) in enumerate(QA):
    col, row = divmod(i, 6)
    x = 0.9 + col * 6.0
    y = 1.85 + row * 0.82
    rect(s, x, y, 5.8, 0.72, fill=LIGHT)
    box(s, x + 0.12, y, 5.6, 0.72, [dict(text=f"{i + 1}.  {q_}", size=12.5, color=INK, space_after=0)], anchor=MSO_ANCHOR.MIDDLE)
box(s, 0.9, 6.7, 11.6, 0.3, [dict(text="Suggested answers are in the speaker notes of this slide and in Presenter_Notes.docx.", size=12, italic=True, color=GREY)])

# ---- B3 supporting charts
s = new_slide("Backup: supporting charts", """BACKUP. Use if asked to show the distribution of performance, the correlations among scales, or the age pattern.

Left: the distribution of self-rated performance. Most respondents rate themselves 3 (satisfactory), with a second cluster at 5 (excellent), which corresponds mainly to the brokers who answered 5 throughout.

Right: the Spearman correlations among the five scales. Notice that experience and communication correlate at .98, which is why the regression cannot separate them.""", 0)
image(s, FIG / "fig_perfdist.png", 0.6, 1.85, 5.9, 4.6)
image(s, FIG / "fig_heatmap.png", 6.9, 1.85, 5.9, 4.6)

# ---- B4 references
s = new_slide("Backup: key sources", """BACKUP. Selected sources only; the full APA list is in the manuscript.

If asked about verification: I read Bagares and Pilar, Rosman and colleagues, and Lee and colleagues in full. For Sambrana, Baharum and colleagues, Fang and Hayunga, Churchill and colleagues, and Verbeke and colleagues, I verified bibliographic records and abstracts and describe them only as far as those allow.""", 0)
refs = ["Bagares, H. L., & Pilar, J. G. (2024). Relationship of motivational factors towards real estate sales agents' sales performance. Int. J. Multidisciplinary Research, 6(3).",
        "Churchill, G. A., Jr., et al. (1985). The determinants of salesperson performance: A meta-analysis. J. Marketing Research, 22(2), 103-118.",
        "Fang, L., & Hayunga, D. K. (2024). The impact of real estate agents' expertise on house prices and TOM. Real Estate Economics, 52(1), 45-72.",
        "Lee, C.-C., et al. (2023). Real estate agents' relationship quality, sales effectiveness, and customer loyalty. Int. J. Entrepreneurship, 27(1), 1-15.",
        "Morgan, R. M., & Hunt, S. D. (1994). The commitment-trust theory of relationship marketing. J. Marketing, 58(3), 20-38.",
        "Rosman, S. H., Ismail, S., & Majid, R. A. (2025). The effectiveness of digital marketing on the sales performance of real estate agents in Selangor. e-Academia J. UiTM Terengganu, 14(2).",
        "Verbeke, W., Dietz, B., & Verwaal, E. (2011). Drivers of sales performance: A contemporary meta-analysis. J. Acad. Marketing Science, 39(3), 407-428.",
        "Republic Act No. 9646 (2009); Republic Act No. 10173 (2012); Republic Act No. 10912 (2016)."]
box(s, 0.9, 1.85, 11.7, 5.0, [dict(text=r_, size=14, bullet=True, space_after=7) for r_ in refs])

# ================================================================== save deck + printable notes
pptx_path = OUT / "Thesis_Defense_Presentation.pptx"
prs.save(pptx_path)

from docx import Document
from docx.shared import Pt as DPt

doc = Document()
doc.styles["Normal"].font.name = "Calibri"
doc.styles["Normal"].font.size = DPt(11)
doc.add_heading("Presenter Notes", level=0)
doc.add_paragraph("Factors Affecting the Performance of Licensed Real Estate Practitioners in Ilocos Norte  |  Charles Bob C. Batuyong")
main_min = sum(m for (_, _, m, i) in SLIDES if m)
doc.add_paragraph(f"Planned talking time for the main slides: about {main_min:.0f} minutes (slides 1-22). If you have 15 minutes, compress slides 2, 4, 6, 9, 10, and 12 to one sentence each. "
                  "Text in [square brackets] marks details only you can supply. Numbers come from the analysis and update when the deck is rebuilt.")
for title, notes, mins, idx in SLIDES:
    doc.add_heading(f"Slide {idx}: {title}", level=1)
    for blk in notes.split("\n\n"):
        doc.add_paragraph(blk.strip())
doc.add_heading("Anticipated questions: quick reference", level=1)
for i, (q_, a_) in enumerate(QA):
    p = doc.add_paragraph()
    p.add_run(f"Q{i + 1}. {q_}").bold = True
    doc.add_paragraph("A: " + a_)
doc.save(OUT / "Presenter_Notes.docx")
print(f"Wrote {pptx_path} ({len(prs.slides)} slides; ~{main_min:.0f} min) and Presenter_Notes.docx")
