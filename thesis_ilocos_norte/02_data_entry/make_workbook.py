"""Builds Survey_Data_Entry.xlsx for 'Factors Affecting the Performance of Licensed Real Estate
Practitioners in Ilocos Norte'.  Column codes match chapter4_kit/responses_template.csv."""
import sys
from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.worksheet.datavalidation import DataValidation

OUT = sys.argv[1]
NROWS = 120                      # respondent rows available (rows 2..121)
FIRST, LAST = 2, NROWS + 1

MKT = ["I regularly use Facebook and tiktok, instagram and among other social media platform to promote estate properties and services",
       "I use social media messaging and online communication to respond to inquiries and maintain contact with potential clients",
       "I use signboards, banners, tarpaulins and other physical promotional materials when marketing properties",
       "I actively encourage satisfied clients to refer potential buyers or sellers to me",
       "I consider radio advertising as means of promoting estate properties and services.",
       "I use AI tools in social media post for photos, videos and online listings to attract potential buyers or clients",
       "I use printed materials such as flyers, brochures, and business cards to promote real estate properties and services.",
       "I maintain good relationships with my previous clients, colleagues, friends and other professionals to generate referrals",
       "I use television advertising to increase awareness of my real estate properties and services.",
       "I participate in face-to-face activities, property presentions, open houses and community events to attract potential clients"]
TRN = ["I attend seminars and training programs related to the real estate industry to enhance my professional knowledge and skills.",
       "I apply the knowledge and skills gained from training and seminars to improve my real estate practice.",
       "I participate in continuing professional development (CPD) programs relevant to my real estate practice.",
       "I seek opportunities to attend workshops, conferences, and learning sessions that can improve my performance as a real estate practitioner.",
       "I attend seminars on current real estate laws, regulations, and government policies.",
       "I participate in professional development activities organized by real estate organizations, associations, or institutions.",
       "I participate in training related to real estate marketing, sales, and property promotion strategies.",
       "I attend seminars or workshops on property valuation, appraisal, and market analysis.",
       "I participate in training that enhances my communication, negotiation, and client-handling skills.",
       "I attend seminars that provide updates on new trends, technologies, and developments in the real estate industry."]
EXP = ["My years of experience have contributed to the improvement of my sales and professional performance.",
       "My years of experience in the real estate industry have improved my overall professional performance.",
       "My length of service in the real estate industry has enhanced my knowledge of real estate practices and transactions.",
       "My length of experience has contributed to my ability to make sound decisions when handling real estate transactions.",
       "My tenure in the real estate industry has helped me build a strong network of clients, property owners, and other professionals.",
       "My years of experience have helped me develop effective strategies for addressing challenges in real estate practice.",
       "My experience in the industry has increased my confidence in dealing with clients and business situations.",
       "My years of experience have improved my ability to handle different types of real estate transactions."]
COM = ["I communicate clearly and effectively with clients regarding real estate properties and transactions.",
       "I can explain property details, prices, terms, and conditions in a way that clients can easily understand.",
       "I listen carefully to clients' needs, concerns, and preferences when providing real estate services.",
       "I can effectively communicate and negotiate with buyers, sellers, property owners, and other real estate professionals.",
       "I use appropriate verbal and written communication when responding to clients' inquiries.",
       "I can maintain professional and respectful communication even when dealing with difficult or demanding clients.",
       "My communication skills help me establish trust and maintain good relationships with my clients."]
PRF = ["I consistently met my monthly transaction targets.",
       "I consistently achieved or exceeded the sales quota assigned to me by my company or organization.",
       "I successfully handled multiple clients and properties at the same time while maintaining my expected level of performance.",
       "I successfully completed transactions within the expected period or agreed timeline.",
       "I consistently converted prospective clients into successful closed transactions.",
       "I was able to increase or maintain my number of closed sales compared with my previous performance period.",
       "I was able to handle multiple real estate transactions simultaneously without significantly affecting their completion.",
       "I achieved a high target completion rate for my assigned sales objectives.",
       "I Consistency in achieving monthly sales targets for the past 6 to 12 months.",
       "I was able to achieve or exceed my individual sales quota despite changes in market conditions."]

# (prefix, items, part label, scale text, color, scale name, form item numbers)
BLOCKS = [
    ("M", MKT, "Part II-A  Marketing strategies", "5 Highly Influential, 4 Moderately Influential, 3 Neutral, 2 Slightly Influential, 1 Not Influential", "BDD7EE", "Marketing strategies", range(1, 11)),
    ("T", TRN, "Part II-B  Trainings attended", "5 Always, 4 Often, 3 Sometimes, 2 Rarely, 1 Never", "C6E0B4", "Trainings attended", range(11, 21)),
    ("E", EXP, "Part II-C  Professional experience", "5 Strongly agree, 4 Agree, 3 Neutral, 2 Disagree, 1 Strongly disagree", "FFE699", "Professional experience", range(21, 29)),
    ("C", COM, "Part II-D  Communication skills", "5 Strongly agree, 4 Agree, 3 Neutral, 2 Disagree, 1 Strongly disagree", "D9C3E8", "Communication skills", range(29, 36)),
    ("P", PRF, "Part III  Level of performance", "5 Excellent, 4 Very satisfactory, 3 Satisfactory, 2 Poor, 1 Very poor", "F8CBAD", "Level of performance", range(1, 11)),
]
DEMO = ["id", "role", "age_group", "gender", "credential"]
ROLES = ["Licensed Real Estate Broker", "Registered Real Estate Salesperson", "Accredited Real Estate Agent"]
AGES = ["18-25", "26-40", "41-59", "60+"]
GENDERS = ["Male", "Female"]
CREDS = ["Broker (BS REM)", "Salesperson/Agent (PRC accredited)"]

# column map
col = {}
c = 1
for name in DEMO:
    col[name] = c
    c += 1
block_cols = {}
for pre, items, *_ in BLOCKS:
    start = c
    for i in range(1, len(items) + 1):
        col[f"{pre}{i:02d}"] = c
        c += 1
    block_cols[pre] = (start, c - 1)
STATUS_COL = c
ITEM_FIRST, ITEM_LAST = block_cols["M"][0], block_cols["P"][1]

thin = Side(style="thin", color="BFBFBF")
border = Border(left=thin, right=thin, top=thin, bottom=thin)
wb = Workbook()

# ------------------------------------------------------------------ Data_Entry
ws = wb.active
ws.title = "Data_Entry"
hdr_fill = PatternFill("solid", fgColor="D9D9D9")
for name in DEMO:
    cell = ws.cell(1, col[name], name)
    cell.fill = hdr_fill
for pre, items, part, scale, color, sname, nums in BLOCKS:
    for i, (txt, n) in enumerate(zip(items, nums), 1):
        cell = ws.cell(1, col[f"{pre}{i:02d}"], f"{pre}{i:02d}")
        cell.fill = PatternFill("solid", fgColor=color)
        cell.comment = Comment(f"{part} - item {n}\n{txt}\nScale: {scale}", "Codebook", width=420, height=130)
ws.cell(1, STATUS_COL, "status").fill = hdr_fill
for cc in range(1, STATUS_COL + 1):
    h = ws.cell(1, cc)
    h.font = Font(bold=True)
    h.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    h.border = border
ws.row_dimensions[1].height = 24

for r in range(FIRST, LAST + 1):
    ws.cell(r, 1, f"R{r - 1:03d}")
    for cc in range(1, STATUS_COL + 1):
        cell = ws.cell(r, cc)
        cell.border = border
        if cc >= ITEM_FIRST and cc < STATUS_COL:
            cell.alignment = Alignment(horizontal="center")
    first, last = L(col["role"]), L(ITEM_LAST)
    ws.cell(r, STATUS_COL, (
        f'=IF(COUNTA({first}{r}:{last}{r})=0,"",IF(COUNTA({first}{r}:{last}{r})={ITEM_LAST - 1},"Complete",'
        f'"Missing "&({ITEM_LAST - 1}-COUNTA({first}{r}:{last}{r}))))')).alignment = Alignment(horizontal="center")

for name, w in [("id", 8), ("role", 34), ("age_group", 10), ("gender", 9), ("credential", 34)]:
    ws.column_dimensions[L(col[name])].width = w
for cc in range(ITEM_FIRST, ITEM_LAST + 1):
    ws.column_dimensions[L(cc)].width = 5.6
ws.column_dimensions[L(STATUS_COL)].width = 12
ws.freeze_panes = "B2"

def dv_list(values, name_cols, title):
    dv = DataValidation(type="list", formula1='"' + ",".join(values) + '"', allow_blank=True,
                        showErrorMessage=True, errorTitle="Choose from the list", error=title)
    ws.add_data_validation(dv)
    for cc in name_cols:
        dv.add(f"{L(cc)}{FIRST}:{L(cc)}{LAST}")

dv_list(ROLES, [col["role"]], "Pick one of the three roles from the dropdown.")
dv_list(AGES, [col["age_group"]], "Pick 18-25, 26-40, 41-59 or 60+.")
dv_list(GENDERS, [col["gender"]], "Pick Male or Female.")
dv_list(CREDS, [col["credential"]], "Pick one of the two credentials.")
dv_num = DataValidation(type="whole", operator="between", formula1="1", formula2="5", allow_blank=True,
                        showErrorMessage=True, errorTitle="Invalid score",
                        error="Enter a whole number from 1 to 5.", showInputMessage=True,
                        promptTitle="Score 1-5", prompt="Whole number 1 (lowest) to 5 (highest).")
ws.add_data_validation(dv_num)
dv_num.add(f"{L(ITEM_FIRST)}{FIRST}:{L(ITEM_LAST)}{LAST}")

red = PatternFill("solid", bgColor="FF9999", fgColor="FF9999")
rng = f"{L(ITEM_FIRST)}{FIRST}:{L(ITEM_LAST)}{LAST}"
tl = f"{L(ITEM_FIRST)}{FIRST}"
ws.conditional_formatting.add(rng, FormulaRule(
    formula=[f'AND({tl}<>"",OR(NOT(ISNUMBER({tl})),{tl}<1,{tl}>5,{tl}<>INT({tl})))'], fill=red))
sc = f"{L(STATUS_COL)}{FIRST}:{L(STATUS_COL)}{LAST}"
ws.conditional_formatting.add(sc, FormulaRule(formula=[f'LEFT({L(STATUS_COL)}{FIRST},7)="Missing"'],
                                              fill=PatternFill("solid", bgColor="FFE699", fgColor="FFE699")))
ws.conditional_formatting.add(sc, FormulaRule(formula=[f'{L(STATUS_COL)}{FIRST}="Complete"'],
                                              fill=PatternFill("solid", bgColor="C6EFCE", fgColor="C6EFCE")))

# ------------------------------------------------------------------ Instructions
wi = wb.create_sheet("Instructions")
lines = [
    ("HOW TO RECORD THE SURVEY", True),
    ("1. Use the Data_Entry sheet. One row = one questionnaire. IDs R001... are pre-filled (change them if you like, but keep them unique; never type names).", False),
    ("2. Columns role, age_group, gender, credential: click the cell and pick from the dropdown.", False),
    ("3. Item columns (M01-P10): type the circled number 1-5 and press Tab to move right (Enter moves down). Anything other than 1-5 is rejected; pasted bad values turn red.", False),
    ("4. Do not leave an answered row with blanks. The status column shows Complete (green) or 'Missing n' (yellow). Re-check the paper form for missing items rather than guessing.", False),
    ("5. Hover over an item header (M01, T01...) to read the question. The full wording is on the Codebook sheet.", False),
    ("6. Scores and Quick_Summary calculate automatically from complete rows. Do not type in those sheets.", False),
    ("7. Need more than 120 respondents? Select the last data row, copy it, and paste into the rows below.", False),
    ("", False),
    ("DEMOGRAPHIC CODES (as they appear on the form)", True),
    ("age_group:  18-25 = '18-25 years old (Young Adult)';  26-40 = 'Adult';  41-59 = 'Middle-aged';  60+ = '60 years old and above'", False),
    ("role: the three options of item 1.   credential: item 4 (Licensed Broker BS REM / Licensed Salesperson-Agent PRC accredited).", False),
    ("", False),
    ("SCALES", True),
    ("M01-M10 (form items 1-10): 5 Highly Influential ... 1 Not Influential.  [The form text says '4-point scale' but shows 5 points: use 1-5.]", False),
    ("T01-T10 (items 11-20): 5 Always, 4 Often, 3 Sometimes, 2 Rarely, 1 Never.", False),
    ("E01-E08 (items 21-28) and C01-C07 (items 29-35): 5 Strongly agree ... 1 Strongly disagree.", False),
    ("P01-P10 (Part III items 1-10): 5 Excellent, 4 Very satisfactory, 3 Satisfactory, 2 Poor, 1 Very poor.", False),
    ("", False),
    ("USING THE DATA IN THE CHAPTER IV-V BUILDER", True),
    ("Make Data_Entry the active sheet -> File > Save As > CSV (Comma delimited) -> responses.csv. Then:", False),
    ("   python build_chapter_iv.py --data responses.csv --out my_chapter4", False),
    ("The extra 'status' column and empty rows are ignored; rows with blanks are dropped and reported. Delete test rows first.", False),
    ("", False),
    ("INTERPRETATION SCALE USED ON Quick_Summary", True),
    ("4.21-5.00 Very high;  3.41-4.20 High;  2.61-3.40 Moderate;  1.81-2.60 Low;  1.00-1.80 Very low.", False),
    ("Quick_Summary uses Pearson r for a fast look only. The chapter script reports Spearman (primary), Holm correction, group tests and regression.", False),
]
wi.column_dimensions["A"].width = 150
for i, (t, b) in enumerate(lines, 1):
    cell = wi.cell(i, 1, t)
    cell.font = Font(bold=b, size=12 if b else 11, name="Calibri")
    cell.alignment = Alignment(wrap_text=True, vertical="top")

# ------------------------------------------------------------------ Codebook
wc = wb.create_sheet("Codebook")
heads = ["Column", "Part", "Form item", "Wording", "Scale"]
for j, h in enumerate(heads, 1):
    cell = wc.cell(1, j, h)
    cell.font = Font(bold=True)
    cell.fill = hdr_fill
rowi = 2
demo_rows = [("id", "-", "-", "Respondent code (no names)", "R001, R002, ..."),
             ("role", "Part I", "1", "Current real estate role", "; ".join(ROLES)),
             ("age_group", "Part I", "2", "Age", "; ".join(AGES)),
             ("gender", "Part I", "3", "Gender", "; ".join(GENDERS)),
             ("credential", "Part I", "4", "Educational attainment (as worded on the form)", "; ".join(CREDS))]
for r_ in demo_rows:
    for j, v in enumerate(r_, 1):
        wc.cell(rowi, j, v)
    rowi += 1
for pre, items, part, scale, color, sname, nums in BLOCKS:
    for i, (txt, n) in enumerate(zip(items, nums), 1):
        for j, v in enumerate([f"{pre}{i:02d}", part, n, txt, scale], 1):
            cell = wc.cell(rowi, j, v)
            if j == 1:
                cell.fill = PatternFill("solid", fgColor=color)
        rowi += 1
for letter, w in zip("ABCDE", [10, 34, 10, 110, 70]):
    wc.column_dimensions[letter].width = w
for r_ in wc.iter_rows(min_row=2):
    for cell in r_:
        cell.alignment = Alignment(wrap_text=True, vertical="top")
wc.freeze_panes = "A2"

# ------------------------------------------------------------------ Scores
wsr = wb.create_sheet("Scores")
sheads = ["id"] + [b[5] for b in BLOCKS]
for j, h in enumerate(sheads, 1):
    cell = wsr.cell(1, j, h)
    cell.font = Font(bold=True)
    cell.fill = hdr_fill
    cell.alignment = Alignment(wrap_text=True, horizontal="center")
for r in range(FIRST, LAST + 1):
    wsr.cell(r, 1, f'=IF(Data_Entry!{L(STATUS_COL)}{r}="Complete",Data_Entry!A{r},"")')
    for j, (pre, items, *_rest) in enumerate(BLOCKS, 2):
        a, b = block_cols[pre]
        rg = f"Data_Entry!{L(a)}{r}:{L(b)}{r}"
        wsr.cell(r, j, f'=IF(AND(Data_Entry!${L(STATUS_COL)}{r}="Complete",COUNT({rg})={len(items)}),AVERAGE({rg}),"")')
        wsr.cell(r, j).number_format = "0.00"
for letter in "ABCDEF":
    wsr.column_dimensions[letter].width = 16 if letter != "A" else 9
wsr.row_dimensions[1].height = 32
wsr.freeze_panes = "B2"

# ------------------------------------------------------------------ Quick_Summary
q = wb.create_sheet("Quick_Summary")
q.column_dimensions["A"].width = 38
for letter in "BCDEFG":
    q.column_dimensions[letter].width = 14
def title(r, t):
    q.cell(r, 1, t).font = Font(bold=True, size=12)
rngS = lambda c_: f"Scores!{c_}{FIRST}:{c_}{LAST}"
title(1, "QUICK SUMMARY (updates automatically; complete rows only)")
q.cell(2, 1, "Complete respondents (N)")
q.cell(2, 2, f'=COUNTIF(Data_Entry!{L(STATUS_COL)}{FIRST}:{L(STATUS_COL)}{LAST},"Complete")')
q.cell(3, 1, "Rows started but incomplete")
q.cell(3, 2, f'=COUNTIF(Data_Entry!{L(STATUS_COL)}{FIRST}:{L(STATUS_COL)}{LAST},"Missing*")')
title(5, "Demographic profile (complete rows)")
for j, h in enumerate(["Category", "f", "%"], 1):
    q.cell(6, j, h).font = Font(bold=True)
r = 7
cmp_rng = lambda name: f"Data_Entry!{L(col[name])}{FIRST}:{L(col[name])}{LAST}"
st_rng = f"Data_Entry!{L(STATUS_COL)}{FIRST}:{L(STATUS_COL)}{LAST}"
for label, name, vals in [("Role", "role", ROLES), ("Age", "age_group", AGES), ("Gender", "gender", GENDERS),
                          ("Credential", "credential", CREDS)]:
    q.cell(r, 1, label).font = Font(italic=True)
    r += 1
    for v in vals:
        q.cell(r, 1, "   " + v)
        q.cell(r, 2, f'=COUNTIFS({cmp_rng(name)},"{v}",{st_rng},"Complete")')
        q.cell(r, 3, f'=IF($B$2=0,"",B{r}/$B$2)')
        q.cell(r, 3).number_format = "0.0%"
        r += 1
r += 1
title(r, "Scale results (mean of item means per respondent)")
r += 1
for j, h in enumerate(["Scale", "Items", "Mean", "SD", "Interpretation"], 1):
    q.cell(r, j, h).font = Font(bold=True)
r += 1
scale_row = {}
for j, (pre, items, part, scale, color, sname, nums) in enumerate(BLOCKS, 2):
    c_ = L(j)
    q.cell(r, 1, sname)
    q.cell(r, 2, len(items))
    q.cell(r, 3, f'=IFERROR(AVERAGE({rngS(c_)}),"")').number_format = "0.00"
    q.cell(r, 4, f'=IFERROR(STDEV({rngS(c_)}),"")').number_format = "0.00"
    q.cell(r, 5, f'=IF(C{r}="","",IF(C{r}>=4.21,"Very high",IF(C{r}>=3.41,"High",IF(C{r}>=2.61,"Moderate",IF(C{r}>=1.81,"Low","Very low")))))')
    scale_row[pre] = r
    r += 1
r += 1
title(r, "Pearson correlation of each factor with performance (quick look only)")
r += 1
for j, h in enumerate(["Factor", "n", "r", "p (2-tailed)"], 1):
    q.cell(r, j, h).font = Font(bold=True)
r += 1
for j, (pre, items, part, scale, color, sname, nums) in enumerate(BLOCKS[:4], 2):
    c_ = L(j)
    q.cell(r, 1, sname)
    q.cell(r, 2, f'=SUMPRODUCT(ISNUMBER({rngS(c_)})*ISNUMBER({rngS("F")}))')
    q.cell(r, 3, f'=IFERROR(CORREL({rngS(c_)},{rngS("F")}),"")').number_format = "0.00"
    q.cell(r, 4, f'=IFERROR(IF(B{r}<3,"",TDIST(ABS(C{r}*SQRT((B{r}-2)/(1-C{r}^2))),B{r}-2,2)),"")').number_format = "0.000"
    r += 1
r += 1
q.cell(r, 1, "For the final analysis use the chapter script (Spearman + Holm, group tests, regression).").font = Font(italic=True)

wb.calculation.fullCalcOnLoad = True
wb.active = 0
wb.save(OUT)
print("saved", OUT, "status col", L(STATUS_COL), "item cols", L(ITEM_FIRST), L(ITEM_LAST))
