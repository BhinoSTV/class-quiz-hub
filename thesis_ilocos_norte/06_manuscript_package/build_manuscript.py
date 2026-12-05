#!/usr/bin/env python3
"""Assembles the complete manuscript package (.docx) and checks it by rendering to PDF.

  python build_manuscript.py            -> Manuscript_Complete.docx (+ PDF preview if LibreOffice is available)

Layout assumptions (no AMA University template was available; adjust in LAYOUT if your template differs):
Letter paper, Times New Roman 12, double-spaced body, left margin 1.5 in, other margins 1 in,
front matter numbered in lower-case roman, body in arabic starting at Chapter I.
"""
import importlib.util
import re
import subprocess
import sys
from pathlib import Path

from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt
from openpyxl import load_workbook

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
sys.path.insert(0, str(HERE))
FIG = HERE / "figures"
CSV = PKG / "01_results_real_data" / "responses_anonymized.csv"
OUTDIR = HERE / "output"
OUTDIR.mkdir(exist_ok=True)

LAYOUT = dict(left=1.5, right=1.0, top=1.0, bottom=1.0, body_spacing=2.0, first_line=0.5, text_width=6.0)

spec = importlib.util.spec_from_file_location("bci", PKG / "03_chapter_builder" / "build_chapter_iv.py")
bci = importlib.util.module_from_spec(spec)
spec.loader.exec_module(bci)
import manuscript_text as MT  # noqa: E402

REFERENCES = [
    "Bagares, H. L., & Pilar, J. G. (2024). Relationship of motivational factors towards real estate sales agents' sales performance. <i>International Journal for Multidisciplinary Research, 6</i>(3). https://www.ijfmr.com/papers/2024/3/23175.pdf",
    "Baharum, Z. A., Huri, N., & Wan Rodi, W. N. (2025). <i>The effectiveness of training and continuing professional development in the professional real estate industry</i> [Conference paper]. 31st Annual Conference of the Pacific Rim Real Estate Society, Hobart, Australia. https://www.prres.org/uploads/1367/274/THE-EFFECTIVENESS-OF-TRAINING-AND-CONTINUING-PROFESSIONAL-DEVELOPMENT-IN-THE-PROFESSIONAL-REAL-ESTATE-INDUSTRY.pdf",
    "Becker, G. S. (1964). <i>Human capital: A theoretical and empirical analysis, with special reference to education.</i> National Bureau of Economic Research.",
    "Churchill, G. A., Jr., Ford, N. M., Hartley, S. W., & Walker, O. C., Jr. (1985). The determinants of salesperson performance: A meta-analysis. <i>Journal of Marketing Research, 22</i>(2), 103-118. https://doi.org/10.1177/002224378502200201",
    "Cohen, J. (1988). <i>Statistical power analysis for the behavioral sciences</i> (2nd ed.). Lawrence Erlbaum Associates.",
    "Cronbach, L. J. (1951). Coefficient alpha and the internal structure of tests. <i>Psychometrika, 16</i>(3), 297-334. https://doi.org/10.1007/BF02310555",
    "Fang, L., & Hayunga, D. K. (2024). The impact of real estate agents' expertise on house prices and TOM. <i>Real Estate Economics, 52</i>(1), 45-72. https://doi.org/10.1111/1540-6229.12466",
    "Holm, S. (1979). A simple sequentially rejective multiple test procedure. <i>Scandinavian Journal of Statistics, 6</i>(2), 65-70.",
    "Kerby, D. S. (2014). The simple difference formula: An approach to teaching nonparametric correlation. <i>Comprehensive Psychology, 3</i>, Article 11.IT.3.1. https://doi.org/10.2466/11.IT.3.1",
    "Kruskal, W. H., & Wallis, W. A. (1952). Use of ranks in one-criterion variance analysis. <i>Journal of the American Statistical Association, 47</i>(260), 583-621. https://doi.org/10.1080/01621459.1952.10483441",
    "Lee, C.-C., Yu, Z., Chang, H.-C., & Yeh, W.-C. (2023). Real estate agents' relationship quality, sales effectiveness, and customer loyalty: Effects of personal characteristics and relationship selling behavior. <i>International Journal of Entrepreneurship, 27</i>(1), 1-15.",
    "Likert, R. (1932). A technique for the measurement of attitudes. <i>Archives of Psychology, 22</i>(140), 1-55.",
    "Long, J. S., & Ervin, L. H. (2000). Using heteroscedasticity consistent standard errors in the linear regression model. <i>The American Statistician, 54</i>(3), 217-224. https://doi.org/10.1080/00031305.2000.10474549",
    "Mann, H. B., & Whitney, D. R. (1947). On a test of whether one of two random variables is stochastically larger than the other. <i>The Annals of Mathematical Statistics, 18</i>(1), 50-60. https://doi.org/10.1214/aoms/1177730491",
    "Megaworld Corp. (2024, October). <i>Megaworld expands township portfolio to the North with 84-hectare township in Ilocos Norte</i> [Press release]. https://megaworldcorp.com/news-and-updates/megaworld-expands-township-portfolio-north-84-hectare-township-ilocos-norte",
    "Morgan, R. M., & Hunt, S. D. (1994). The commitment-trust theory of relationship marketing. <i>Journal of Marketing, 58</i>(3), 20-38. https://doi.org/10.1177/002224299405800302",
    "Nunnally, J. C. (1978). <i>Psychometric theory</i> (2nd ed.). McGraw-Hill.",
    "Philippine Statistics Authority. (2022). <i>2020 Census of Population and Housing (2020 CPH): Population counts, Region I - Ilocos</i> [Press release]. https://psa.gov.ph/system/files/phcd/2022-12/3_Press%20Release_2020%20CPH_RSSO%20I_signed.pdf",
    "Podsakoff, P. M., MacKenzie, S. B., Lee, J.-Y., & Podsakoff, N. P. (2003). Common method biases in behavioral research: A critical review of the literature and recommended remedies. <i>Journal of Applied Psychology, 88</i>(5), 879-903. https://doi.org/10.1037/0021-9010.88.5.879",
    "Republic Act No. 9646. (2009). <i>An act regulating the practice of real estate service in the Philippines (Real Estate Service Act of the Philippines)</i>. Republic of the Philippines.",
    "Republic Act No. 10173. (2012). <i>Data Privacy Act of 2012</i>. Republic of the Philippines.",
    "Republic Act No. 10912. (2016). <i>Continuing Professional Development Act of 2016</i>. Republic of the Philippines.",
    "Rosman, S. H., Ismail, S., & Majid, R. A. (2025). The effectiveness of digital marketing on the sales performance of real estate agents in Selangor. <i>e-Academia Journal of UiTM Cawangan Terengganu, 14</i>(2), 157-169. https://journal.uitm.edu.my/index.php/e-AJ/article/view/8891",
    "Sambrana, G. R. (2024). From likes to earnings: The lived experiences of real estate professionals using social media marketing. <i>American Journal of Multidisciplinary Research and Innovation</i>. https://journals.e-palli.com/home/index.php/ajmri/article/view/3216",
    "Shapiro, S. S., & Wilk, M. B. (1965). An analysis of variance test for normality (complete samples). <i>Biometrika, 52</i>(3-4), 591-611.",
    "Tomczak, M., & Tomczak, E. (2014). The need to report effect size estimates revisited: An overview of some recommended measures of effect size. <i>Trends in Sport Sciences, 21</i>(1), 19-25.",
    "Verbeke, W., Dietz, B., & Verwaal, E. (2011). Drivers of sales performance: A contemporary meta-analysis. Have salespeople become knowledge brokers? <i>Journal of the Academy of Marketing Science, 39</i>(3), 407-428. https://doi.org/10.1007/s11747-010-0211-8",
]


# ------------------------------------------------------------------------------------------ helpers
def roman(n):
    vals = [(10, "x"), (9, "ix"), (5, "v"), (4, "iv"), (1, "i")]
    out = ""
    for v, s in vals:
        while n >= v:
            out += s
            n -= v
    return out


def set_pgnum(section, fmt, start=1):
    sp = section._sectPr
    for e in sp.findall(qn("w:pgNumType")):
        sp.remove(e)
    el = OxmlElement("w:pgNumType")
    el.set(qn("w:fmt"), fmt)
    el.set(qn("w:start"), str(start))
    cols = sp.find(qn("w:cols"))
    if cols is not None:
        cols.addprevious(el)
    else:
        sp.append(el)


def add_field(run, instr):
    for kind, txt in (("begin", None), (None, instr), ("end", None)):
        if kind:
            el = OxmlElement("w:fldChar")
            el.set(qn("w:fldCharType"), kind)
        else:
            el = OxmlElement("w:instrText")
            el.set(qn("xml:space"), "preserve")
            el.text = txt
        run._r.append(el)


def page_footer(section):
    section.footer.is_linked_to_previous = False
    para = section.footer.paragraphs[0]
    for r in list(para.runs):
        r._r.getparent().remove(r._r)
    para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_field(para.add_run(), "PAGE")
    for r in para.runs:
        r.font.name = "Times New Roman"
        r.font.size = Pt(11)


def setup_section(section):
    section.left_margin = Inches(LAYOUT["left"])
    section.right_margin = Inches(LAYOUT["right"])
    section.top_margin = Inches(LAYOUT["top"])
    section.bottom_margin = Inches(LAYOUT["bottom"])
    section.footer_distance = Inches(0.5)


def load_items():
    wb = load_workbook(PKG / "02_data_entry" / "Survey_Data_Entry.xlsx", read_only=True)
    ws = wb["Codebook"]
    out = {"MKT": [], "TRN": [], "EXP": [], "COM": [], "PRF": []}
    key = {"M": "MKT", "T": "TRN", "E": "EXP", "C": "COM", "P": "PRF"}
    for row in ws.iter_rows(min_row=2, values_only=True):
        code, wording = row[0], row[3]
        if code and len(str(code)) == 3 and str(code)[0] in key and str(code)[1:].isdigit():
            out[key[str(code)[0]]].append(wording)
    return out


# ------------------------------------------------------------------------------------------ build
def build(pagemap, out_path):
    df, notes, n0 = bci.load_and_validate(CSV)
    R = bci.analyze(df, FIG)
    # The manuscript reports the full-sample analysis; screening/sensitivity sections are not part of it.
    R["quality"]["flagged"] = False
    R["sens_excl"] = None
    ch = bci.Chapter(False, spacing=LAYOUT["body_spacing"], fli=LAYOUT["first_line"], table_scale=0.92, table_pt=9)
    doc = ch.doc
    # heading styles
    for name, size, ital in (("Heading 1", 14, False), ("Heading 2", 12.5, False), ("Heading 3", 12, True)):
        st = doc.styles[name]
        st.font.size = Pt(size)
        st.font.italic = ital
        st.paragraph_format.line_spacing = 1.0
        st.paragraph_format.space_before = Pt(0 if name == "Heading 1" else 12)
        st.paragraph_format.space_after = Pt(8 if name == "Heading 1" else 6)
        st.paragraph_format.keep_with_next = True
        rf = st.element.rPr.rFonts
        for a_ in ("asciiTheme", "hAnsiTheme", "eastAsiaTheme", "cstheme"):
            if qn("w:" + a_) in rf.attrib:
                del rf.attrib[qn("w:" + a_)]
        rf.set(qn("w:ascii"), "Times New Roman")
        rf.set(qn("w:hAnsi"), "Times New Roman")
    w = MT.W(ch)
    w.fig_dir = FIG
    setup_section(doc.sections[0])
    doc.sections[0].different_first_page_header_footer = True
    page_footer(doc.sections[0])
    set_pgnum(doc.sections[0], "lowerRoman", 1)

    # ----- front matter
    MT.title_page(w)
    MT.approval_sheet(w)
    MT.acknowledgment(w)
    MT.abstract(w, R)
    placeholders = {}
    for key, title in (("TOC", "TABLE OF CONTENTS"), ("LOT", "LIST OF TABLES"), ("LOF", "LIST OF FIGURES"), ("LOA", "LIST OF APPENDICES")):
        if key == "TOC":
            h = doc.add_paragraph()
            h.paragraph_format.page_break_before = True
            h.alignment = WD_ALIGN_PARAGRAPH.CENTER
            h.paragraph_format.line_spacing = 1.0
            h.paragraph_format.space_after = Pt(12)
            r = h.add_run(title)
            r.bold = True
            r.font.size = Pt(14)
        else:
            hp = doc.add_heading(title, level=1)
            hp.paragraph_format.page_break_before = True
            hp.alignment = WD_ALIGN_PARAGRAPH.CENTER
        ph = doc.add_paragraph("@@" + key + "@@")
        placeholders[key] = ph

    # ----- body section
    sec2 = doc.add_section(WD_SECTION.NEW_PAGE)
    setup_section(sec2)
    sec2.different_first_page_header_footer = False
    page_footer(sec2)
    set_pgnum(sec2, "decimal", 1)
    items = load_items()
    figs = {k: FIG / f"fig_{v}.png" for k, v in dict(means="means", perfdist="perfdist", heatmap="heatmap",
                                                     catdist="catdist", groups="groups").items()}
    w.no_break_next = True
    MT.chapter1(w, R)
    MT.chapter2(w, R)
    MT.chapter3(w, R, df)
    ctx = bci.write_chapter(R, df, notes, n0, FIG, False, "", ch=ch, figs=figs, manuscript=True)
    bci.write_chapter_v(ch, R, ctx, "", subtitle=False)
    for para in doc.paragraphs:
        if para.style.name == "Heading 1" and para.text.startswith(("CHAPTER IV", "CHAPTER V:")):
            para.paragraph_format.page_break_before = True
    # references
    w.h1("REFERENCES")
    for ref in sorted(REFERENCES, key=lambda s: re.sub(r"<[^>]+>", "", s).lower()):
        para = doc.add_paragraph()
        para.paragraph_format.left_indent = Inches(0.5)
        para.paragraph_format.first_line_indent = Inches(-0.5)
        para.paragraph_format.line_spacing = 1.15
        para.paragraph_format.space_after = Pt(8)
        ch.add_marked(para, ref)
    MT.appendices(w, R, df, items)

    # ----- tables of contents and lists
    heads = []
    for p in doc.paragraphs:
        if p.style.name.startswith("Heading") and p.text.strip():
            heads.append((int(p.style.name.split()[-1]), p.text.strip()))
    appendix_titles = [(1, t) for lvl, t in heads if t.startswith("APPENDIX ")]
    fill_lists(doc, placeholders, heads, ch.table_list, ch.figure_list, pagemap)
    doc.save(out_path)
    return doc, heads, ch.table_list, ch.figure_list


def leader_par(doc, anchor, text, page, indent=0.0, hang=0.0, bold=False):
    para = doc.add_paragraph()
    anchor._p.addprevious(para._p)
    pf = para.paragraph_format
    pf.line_spacing = 1.0
    pf.space_after = Pt(4)
    pf.left_indent = Inches(indent + hang)
    pf.first_line_indent = Inches(-hang)
    pf.right_indent = Inches(0.3)
    pf.tab_stops.add_tab_stop(Inches(LAYOUT["text_width"]), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
    r = para.add_run(text)
    r.bold = bold
    para.add_run("\t" + page)
    # allow the page number to sit beyond the right indent
    return para


def fill_lists(doc, ph, heads, tables, figures, pagemap):
    pm = pagemap or {}
    toc_paras = []
    for lvl, text in heads:
        if text in ("LIST OF TABLES", "LIST OF FIGURES", "LIST OF APPENDICES") or True:
            pg = pm.get(("H", text), "00")
            para = leader_par(doc, ph["TOC"], text, pg, indent=0.3 * (lvl - 1), hang=0.0, bold=(lvl == 1))
            toc_paras.append(para)
    # wrap the entries in a Word TOC field so Word can refresh them
    if toc_paras:
        first, last = toc_paras[0], toc_paras[-1]
        beg = OxmlElement("w:r")
        for kind in ("begin",):
            f = OxmlElement("w:fldChar")
            f.set(qn("w:fldCharType"), kind)
            beg.append(f)
        ins = OxmlElement("w:r")
        it = OxmlElement("w:instrText")
        it.set(qn("xml:space"), "preserve")
        it.text = ' TOC \\o "1-3" \\h \\z \\u '
        ins.append(it)
        sep = OxmlElement("w:r")
        f = OxmlElement("w:fldChar")
        f.set(qn("w:fldCharType"), "separate")
        sep.append(f)
        first._p.insert(1 if first._p.pPr is not None else 0, sep)
        first._p.insert(1 if first._p.pPr is not None else 0, ins)
        first._p.insert(1 if first._p.pPr is not None else 0, beg)
        end = OxmlElement("w:r")
        f = OxmlElement("w:fldChar")
        f.set(qn("w:fldCharType"), "end")
        end.append(f)
        last._p.append(end)
    ph["TOC"]._p.getparent().remove(ph["TOC"]._p)
    for cap in tables:
        leader_par(doc, ph["LOT"], cap, pm.get(("T", cap), "00"), hang=0.6)
    ph["LOT"]._p.getparent().remove(ph["LOT"]._p)
    for cap in figures:
        leader_par(doc, ph["LOF"], cap, pm.get(("F", cap), "00"), hang=0.6)
    ph["LOF"]._p.getparent().remove(ph["LOF"]._p)
    names = {"A": "Informed Consent Form", "B": "Survey Questionnaire", "C": "Certification of Instrument Validation",
             "D": "Supplementary Statistical Tables", "E": "Curriculum Vitae"}
    for k, v in names.items():
        leader_par(doc, ph["LOA"], f"Appendix {k}. {v}", pm.get(("H", f"APPENDIX {k}"), "00"), hang=0.6)
    ph["LOA"]._p.getparent().remove(ph["LOA"]._p)


# ------------------------------------------------------------------------------------------ pagination from a PDF render
def render_pdf(docx_path):
    subprocess.run(["soffice", "--headless", "--convert-to", "pdf", "--outdir", str(OUTDIR), str(docx_path)],
                   check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return OUTDIR / (Path(docx_path).stem + ".pdf")


def pdf_pages(pdf):
    txt = subprocess.run(["pdftotext", "-layout", str(pdf), "-"], capture_output=True, text=True, check=True).stdout
    pages = txt.split("\f")
    if pages and not pages[-1].strip():
        pages = pages[:-1]
    return [[ln.strip() for ln in pg.splitlines() if ln.strip()] for pg in pages]


def norm(s):
    return re.sub(r"\s+", " ", s).strip()


def find_line(lines, target, prefix=False):
    t = norm(target)
    for i, ln in enumerate(lines):
        cand = norm(ln)
        if prefix:
            if cand.startswith(t[:40]):
                return True
        else:
            joined = cand
            if joined == t:
                return True
            for k in (1, 2, 3):
                if i + k < len(lines):
                    joined = norm(joined + " " + lines[i + k])
                    if joined == t:
                        return True
    return False


def compute_pagemap(pdf, heads, tables, figures):
    pages = pdf_pages(pdf)
    first_body = None
    for i, lines in enumerate(pages):
        if find_line(lines, "CHAPTER I: THE PROBLEM AND ITS BACKGROUND"):
            first_body = i
            break
    assert first_body is not None, "could not locate Chapter I in the render"
    F = first_body  # number of physical pages before the body

    def shown(phys):  # phys is 0-based page index
        return roman(phys + 1) if phys < F else str(phys - F + 1)

    pm = {}
    cur = 0
    for lvl, text in heads:
        found = None
        for i in range(cur, len(pages)):
            if i < F and text.startswith(("CHAPTER", "REFERENCES", "APPENDIX")):
                continue
            if find_line(pages[i], text):
                found = i
                break
        if found is None:
            print("WARNING: heading not found in render:", text)
            continue
        pm[("H", text)] = shown(found)
        cur = found
    cur = F
    for cap in tables:
        for i in range(cur, len(pages)):
            if find_line(pages[i], cap, prefix=True):
                pm[("T", cap)] = shown(i)
                cur = i
                break
        else:
            print("WARNING: table caption not found:", cap[:50])
    cur = F
    for cap in figures:
        for i in range(cur, len(pages)):
            if find_line(pages[i], cap, prefix=True):
                pm[("F", cap)] = shown(i)
                cur = i
                break
        else:
            print("WARNING: figure caption not found:", cap[:50])
    return pm, len(pages), F


def main():
    tmp = OUTDIR / "Manuscript_Complete.docx"
    doc, heads, tables, figures = build(None, tmp)
    pdf = render_pdf(tmp)
    pm, npages, F = compute_pagemap(pdf, heads, tables, figures)
    for attempt in range(3):
        doc, heads, tables, figures = build(pm, tmp)
        pdf = render_pdf(tmp)
        pm2, npages, F = compute_pagemap(pdf, heads, tables, figures)
        if pm2 == pm:
            break
        pm = pm2
    print(f"Wrote {tmp}  ({npages} pages; front matter {F} pages; page map stable: {pm2 == pm})")


if __name__ == "__main__":
    main()
