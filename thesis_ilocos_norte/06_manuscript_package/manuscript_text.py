"""Text of the manuscript: front matter, Chapters I-III and appendices.
Chapters IV-V are generated from the data by ../03_chapter_builder/build_chapter_iv.py.
Yellow-highlighted [[...]] segments are facts only the researcher can supply."""
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.shared import Inches, Pt

TITLE = "FACTORS AFFECTING THE PERFORMANCE OF LICENSED REAL ESTATE PRACTITIONERS IN ILOCOS NORTE"
AUTHOR = "Charles Bob C. Batuyong"


class W:
    """Thin writer over the builder's Chapter object."""

    def __init__(self, ch):
        self.ch = ch
        self.doc = ch.doc
        self.no_break_next = False
        self.fig_dir = None

    def pb(self):
        self.doc.add_page_break()

    def h1(self, text, page_break=True, center=True):
        p = self.doc.add_heading(text, level=1)
        if page_break and not self.no_break_next:
            p.paragraph_format.page_break_before = True
        self.no_break_next = False
        if center:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        return p

    def h2(self, text):
        return self.doc.add_heading(text, level=2)

    def h3(self, text):
        return self.doc.add_heading(text, level=3)

    def p(self, text, **kw):
        return self.ch.p(text, **kw)

    def c(self, text, bold=False, size=None, space_before=0, space_after=0, italic=False, single=True):
        para = self.doc.add_paragraph()
        para.alignment = WD_ALIGN_PARAGRAPH.CENTER
        if single:
            para.paragraph_format.line_spacing = 1.0
        para.paragraph_format.space_before = Pt(space_before)
        para.paragraph_format.space_after = Pt(space_after)
        self.ch.add_marked(para, text, italic=italic, size=size)
        if bold:
            for r in para.runs:
                r.bold = True
        return para

    def left(self, text, space_after=6, single=True, indent=0.0):
        para = self.doc.add_paragraph()
        if single:
            para.paragraph_format.line_spacing = 1.0
        para.paragraph_format.space_after = Pt(space_after)
        if indent:
            para.paragraph_format.left_indent = Inches(indent)
        self.ch.add_marked(para, text)
        return para

    def item(self, label, text, indent=0.5, hang=0.35):
        para = self.doc.add_paragraph()
        para.paragraph_format.left_indent = Inches(indent)
        para.paragraph_format.first_line_indent = Inches(-hang)
        self.ch.add_marked(para, f"{label}\t{text}")
        para.paragraph_format.tab_stops.add_tab_stop(Inches(indent))
        return para

    def bullet(self, text):
        self.ch.bullet(text)

    def term(self, name, conceptual, operational):
        para = self.doc.add_paragraph()
        para.paragraph_format.first_line_indent = Inches(0.5)
        r = para.add_run(name + ". ")
        r.bold = True
        self.ch.add_marked(para, conceptual + " ")
        r2 = para.add_run("Operationally, ")
        r2.italic = True
        self.ch.add_marked(para, operational)

    def table(self, *a, **k):
        return self.ch.table(*a, **k)

    def figure(self, *a, **k):
        return self.ch.figure(*a, **k)


# =============================================================================== FRONT MATTER
def title_page(w):
    w.c("AMA UNIVERSITY", bold=True, size=14, space_after=2)
    w.c("[[Campus / College / Department]]", size=12, space_after=90)
    w.c(TITLE, bold=True, size=15, space_after=90)
    w.c("A Thesis", size=12, space_after=2)
    w.c("Presented to the Faculty of [[College / Department]]", size=12, space_after=2)
    w.c("AMA University, [[Campus]]", size=12, space_after=48)
    w.c("In Partial Fulfillment of the Requirements for the Degree of", size=12, space_after=2)
    w.c("[[Degree Program]]", size=12, space_after=56)
    w.c("By", size=12, space_after=6)
    w.c(AUTHOR, bold=True, size=13, space_after=90)
    w.c("[[Month Year]]", size=12)


def approval_sheet(w):
    w.h1("APPROVAL SHEET", page_break=True)
    w.left(f"This thesis entitled <b>“{TITLE.title().replace(' In ', ' in ').replace(' Of ', ' of ').replace(' The ', ' the ')}”</b>, "
           f"prepared and submitted by <b>{AUTHOR}</b> in partial fulfillment of the requirements for the degree of "
           f"[[Degree Program]], has been examined and is recommended for acceptance and approval for oral examination.",
           space_after=18, single=False)
    w.left("______________________________", space_after=0)
    w.left("[[Name of Adviser]]", space_after=0)
    w.left("Thesis Adviser", space_after=18)
    w.left("Approved by the Committee on Oral Examination with a grade of [[__________]].", space_after=18, single=False)
    for role in ("Chairperson", "Member", "Member"):
        w.left("______________________________", space_after=0, indent=2.6)
        w.left(f"[[Name]], {role}", space_after=12, indent=2.6)
    w.left("Accepted and approved in partial fulfillment of the requirements for the degree of [[Degree Program]].",
           space_after=18, single=False)
    w.left("______________________________", space_after=0)
    w.left("[[Name]], [[Dean / Program Head]]", space_after=10)
    w.left("Date of oral examination: [[__________]]", space_after=0)
    w.left("[[Layout of this page to follow the AMA University thesis template.]]", space_after=0)


def acknowledgment(w):
    w.h1("ACKNOWLEDGMENT", page_break=True)
    w.p("The researcher expresses sincere gratitude to everyone who made this study possible.")
    w.p("To [[Name of Adviser]], thesis adviser, for patient guidance, critical comments, and encouragement from the "
        "proposal to the final manuscript.")
    w.p("To the members of the panel, [[names]], for their constructive suggestions that improved the study.")
    w.p("To Charissa Mae C. Custodio, RPm, for reviewing and validating the research instrument.")
    w.p("To the licensed real estate brokers and accredited salespersons of Ilocos Norte who gave their time to answer "
        "the questionnaire, and to the brokerage offices that allowed the researcher to reach them.")
    w.p("To the researcher’s family and friends for their understanding and support, and above all to Almighty God "
        "for strength and wisdom.")
    w.left("The Researcher", space_after=0, indent=4.2)


def abstract(w, R):
    d = {x["scale"]: x for x in R["desc"]}
    cor = {c["factor"]: c for c in R["cor"]}
    se = R["sens_excl"]
    sf = {x["factor"]: x for x in se["cor"]} if se else {}
    sg = lambda v: (f"{v:.2f}".replace("0.", ".", 1) if abs(v) < 1 else f"{v:.2f}")
    kept = [f.lower() for f in sf if sf[f]["p_holm"] < .05]
    w.h1("ABSTRACT", page_break=True)
    w.left(f"<b>Title:</b> {TITLE.capitalize().replace('ilocos norte', 'Ilocos Norte')}", space_after=2)
    w.left(f"<b>Researcher:</b> {AUTHOR}", space_after=2)
    w.left("<b>Degree:</b> [[Degree Program]], AMA University, [[Campus]], [[Year]]", space_after=2)
    w.left("<b>Adviser:</b> [[Name of Adviser]]", space_after=10)
    w.p(f"This study examined whether the demographic profile and four professional factors, namely marketing strategies, "
        f"trainings attended, professional experience, and communication skills, are related to the self-rated performance "
        f"of licensed real estate practitioners in Ilocos Norte. A descriptive-correlational, cross-sectional survey "
        f"was conducted among {R['n']} licensed brokers and accredited salespersons using a validated questionnaire of "
        f"45 rated items. Data were analyzed with weighted means, Spearman’s ρ with Holm correction, Mann-Whitney U and "
        f"Kruskal-Wallis tests, and multiple regression, and every test was repeated after excluding respondents who gave "
        f"one answer to all items. Practitioners rated their marketing, training, experience, and communication as high "
        f"(M = {d['Professional experience']['mean']:.2f} to {d['Marketing strategies']['mean']:.2f}) and their performance "
        f"as moderate (M = {d['Level of performance']['mean']:.2f}). All four factors were positively associated with "
        f"performance (ρ = {sg(cor['Marketing strategies']['rho'])} to {sg(cor['Trainings attended']['rho'])}); after "
        f"excluding uniform responders, the associations for {', '.join(kept[:-1]) + ', and ' + kept[-1] if len(kept) > 1 else ''.join(kept)} "
        f"remained significant, whereas that for marketing strategies did not. Gender did not differ in performance; "
        f"the apparent difference by credential could not be confirmed, and an age trend was exploratory. Because "
        f"{R['quality']['n_uniform']} respondents gave uniform answers, the findings are preliminary. The study "
        f"recommends outcome-based evaluation of training and a more robust measurement of performance in future research.")
    w.left("<b>Keywords:</b> real estate practitioners; sales performance; marketing strategies; training; professional "
           "experience; communication skills; Ilocos Norte", space_after=0)


# =============================================================================== CHAPTER I
def chapter1(w, R):
    w.h1("CHAPTER I: THE PROBLEM AND ITS BACKGROUND")
    w.h2("Introduction")
    w.p("Real estate practitioners stand between those who sell property and those who buy or lease it. They advertise "
        "listings, advise clients, negotiate terms, and coordinate the documents that complete a transaction. Because "
        "clients commit large sums on the strength of a practitioner’s competence and honesty, how well practitioners "
        "perform affects not only their own income but also the efficiency and trustworthiness of the local property market.")
    w.p("In the Philippines, the practice is regulated by Republic Act No. 9646, the Real Estate Service Act of the "
        "Philippines. The Act recognizes real estate brokers, appraisers, assessors, consultants, and salespersons. "
        "Brokers, appraisers, assessors, and consultants are licensed by the Professional Regulation Commission (PRC) "
        "after passing a licensure examination, while salespersons are accredited and work under the direct supervision "
        "of a licensed broker (Republic Act No. 9646, 2009). Renewal of professional licenses is tied to continuing "
        "professional development (CPD) requirements (Republic Act No. 10912, 2016), and the housing and real estate "
        "sector is also overseen by the Department of Human Settlements and Urban Development (DHSUD).")
    w.h2("Background of the Study")
    w.p("Ilocos Norte is the smallest province of the Ilocos Region, with 609,588 residents in the 2020 Census of "
        "Population and Housing, and comprises 21 municipalities and two cities (Philippine Statistics Authority [PSA], "
        "2022). Private investment is visible in the provincial capital: in October 2024, Megaworld announced an "
        "84-hectare mixed-use township, Ilocandia Coastown, along the western coastline of Laoag City (Megaworld Corp., "
        "2024). Developments of this kind suggest growing interest in the province’s property market and, with it, "
        "demand for competent brokerage services. Yet little is documented about what distinguishes higher- from "
        "lower-performing practitioners in the province.")
    w.p("Research on sales performance has long sought its determinants. Churchill et al. (1985) combined 1,653 "
        "associations reported in 116 studies and grouped the determinants of salesperson performance into categories "
        "such as role variables, skill, motivation, personal factors, and aptitude, noting that the strength of these "
        "relationships depended on the type of product sold. A later meta-analysis of studies published between 1982 and "
        "2008 found that sub-categories such as role ambiguity, cognitive aptitude, and work engagement predicted sales "
        "performance, and that the relationships varied with measurement method, research context, and type of sale "
        "(Verbeke et al., 2011).")
    w.p("Studies of real estate agents in the Philippines and neighboring countries address parts of this picture. "
        "Bagares and Pilar (2024) surveyed 80 sales agents in Davao City and found that motivational factors were strongly "
        "associated with sales performance, while gender and monthly income were not. Sambrana (2024) explored how "
        "licensed professionals in Cebu City use social media to market properties, and Rosman et al. (2025) reported that "
        "estate agents in Selangor, Malaysia, widely regarded digital marketing as beneficial to their sales. To the "
        "researcher’s knowledge, none of these studies examined licensed brokers and accredited salespersons in Ilocos "
        "Norte, and none examined marketing strategies, training, experience, communication, and demographic "
        "characteristics together.")
    w.p("This study therefore examines the demographic profile of licensed real estate practitioners in Ilocos Norte "
        "and four factors drawn from the literature and from the practice of the profession, namely marketing strategies, "
        "trainings attended, professional experience, and communication skills, and tests how each relates to the "
        "practitioners’ performance.")
    w.h2("Theoretical and Conceptual Framework")
    w.p("Three bodies of theory anchor the study. First, the determinants-of-performance tradition (Churchill et al., "
        "1985; Verbeke et al., 2011) treats sales performance as the joint result of several categories of influence "
        "rather than of a single trait, which justifies examining several factors together. Second, human capital theory "
        "(Becker, 1964) holds that education, training, and experience are investments that raise a worker’s productivity; "
        "it supports the expectation that trainings attended and professional experience are linked to performance. "
        "Third, relationship marketing theory (Morgan & Hunt, 1994) proposes that trust and commitment are central to "
        "successful exchange relationships; it supports the expectation that communication skills, which build trust "
        "with clients, and referral-oriented marketing are linked to performance. Lee et al. (2023) found that the "
        "quality of the agent-client relationship was strongly related to sales effectiveness, consistent with this view.")
    w.p("Figure 1 presents the conceptual framework in input-process-output form. The input consists of two sets of "
        "variables: the demographic profile (age group, gender, and credential) and the four factors. The outcome "
        "variable is the practitioners’ level of performance, measured as self-rated target attainment. The process "
        "comprises the survey, data screening, and the statistical analyses that test the relationships. The output is "
        "the set of findings, conclusions, and recommendations. The arrows from the demographic profile and the factors "
        "to performance correspond to Hypotheses H<sub>02</sub> and H<sub>01</sub>, respectively.".replace("<sub>", "").replace("</sub>", ""))
    w.figure(w.fig_dir / "fig_framework.png", "Conceptual framework of the study.", 5.9)
    w.h2("Statement of the Problem")
    w.p("This study determined the factors affecting the performance of licensed real estate practitioners in Ilocos "
        "Norte and the relationship of these factors and of the practitioners’ demographic profile to their performance. "
        "Specifically, it sought answers to the following questions:")
    w.item("1.", "What is the demographic profile of the respondents in terms of (a) age group, (b) gender, and (c) credential?")
    w.item("2.", "What is the extent of the factors affecting performance in terms of (a) marketing strategies, (b) trainings "
                 "attended, (c) professional experience, and (d) communication skills?")
    w.item("3.", "What is the level of performance of the respondents?")
    w.item("4.", "Is there a significant relationship between the factors affecting performance and the level of performance?")
    w.item("5.", "Is there a significant relationship between the demographic profile and the level of performance?")
    w.h2("Hypotheses")
    w.p("The following null hypotheses were tested at the .05 level of significance:")
    w.item("H<sub>01</sub>:".replace("<sub>", "").replace("</sub>", ""),
           "There is no significant relationship between the factors affecting performance (marketing strategies, "
           "trainings attended, professional experience, and communication skills) and the level of performance.")
    w.item("H<sub>02</sub>:".replace("<sub>", "").replace("</sub>", ""),
           "There is no significant relationship between the demographic profile (age group, gender, and credential) "
           "and the level of performance.")
    w.h2("Significance of the Study")
    w.p("The results of this study may be useful to the following:")
    w.p("The findings show which practices are associated with higher self-rated performance "
        "and which are not, so that practitioners can decide where to invest their time and money.", bold_lead="Real estate practitioners.")
    w.p("Firms can use the results to design or evaluate training, mentoring, and marketing support for "
        "their salespersons, and to see whether performance support needs to be targeted by demographic group.", bold_lead="Brokerage firms.")
    w.p("The PRC, the DHSUD, and associations such as the Real Estate "
        "Brokers Association of the Philippines may draw on the results when reviewing continuing professional development "
        "programs and when deciding what performance information should be collected.", bold_lead="Regulators and professional associations.")
    w.p("Buyers, sellers, and lessees benefit indirectly when practitioners and firms act on evidence about "
        "service quality.", bold_lead="Clients.")
    w.p("The study offers a documented instrument, a transparent analysis procedure, and an account of "
        "its measurement limitations that later studies of real estate practice in the Ilocos Region can build on.", bold_lead="Future researchers.")
    w.h2("Scope and Delimitations of the Study")
    w.p(f"The study covered licensed real estate brokers and PRC-accredited salespersons practicing in Ilocos Norte. "
        f"Data were gathered from {R['n']} respondents through a self-administered questionnaire. The study described "
        "the respondents’ demographic profile, the extent of four factors, and their level of performance, and tested "
        "the relationship of the factors and of the demographic profile with performance.")
    w.p("The study did not include unregistered practitioners or practitioners operating outside Ilocos Norte. "
        "Performance was measured by self-rating of target attainment and not by transaction records, so the results "
        "describe perceived performance. Experience and training were measured by respondents’ agreement with, and "
        "frequency of, statements about them and not by years of practice or hours of training. The design is "
        "cross-sectional; it can show association but not cause. The study did not examine appraisers, assessors, or "
        "consultants, nor differences between commercial, residential, and agricultural transactions.")
    w.h2("Definition of Terms")
    w.p("The following terms are defined conceptually and as used in this study.")
    w.term("Demographic profile", "The personal characteristics of a respondent.",
           "age group (18-25, 26-40, 41-59, 60 and above), gender (male or female), and credential (licensed broker "
           "holding a Bachelor of Science in Real Estate Management, or PRC-accredited salesperson/agent).")
    w.term("Licensed real estate broker", "A natural person who, for a professional fee or commission, acts as consultant or "
           "intermediary in real estate transactions and holds a valid license under Republic Act No. 9646.",
           "a respondent who identified as a licensed broker in Ilocos Norte.")
    w.term("Real estate salesperson (agent)", "A person accredited to perform real estate services on behalf of a licensed "
           "broker, for or in expectation of a share in the commission.",
           "a respondent who identified as a registered salesperson or accredited agent in Ilocos Norte.")
    w.term("Marketing strategies", "The planned activities used to promote properties and attract buyers and sellers.",
           "the respondent’s rating of ten statements about social media, messaging, signboards, referrals, radio, "
           "artificial-intelligence tools, printed materials, relationships, television, and face-to-face promotion.")
    w.term("Trainings attended", "Seminars, workshops, and continuing professional development activities that update "
           "knowledge and skills.",
           "the respondent’s rating of ten statements about how often he or she attends and applies such activities.")
    w.term("Professional experience", "Knowledge, skills, and networks gained through work in the profession.",
           "the respondent’s agreement with eight statements about the contribution of experience to his or her "
           "performance. It is not a count of years in practice.")
    w.term("Communication skills", "The ability to express information effectively and to listen and respond to clients.",
           "the respondent’s agreement with seven statements about clear explanation, listening, negotiation, and "
           "professionalism in communicating with clients.")
    w.term("Level of performance", "The degree to which a practitioner meets sales objectives.",
           "the respondent’s self-rating on ten statements about meeting targets, quotas, and timelines over the past "
           "six to twelve months.")
    w.term("Uniform responding", "Giving the same answer to every item of a questionnaire or scale.",
           "a respondent who selected the same number for all 45 rated items (or for all items of one scale).")


# =============================================================================== CHAPTER II
def chapter2(w, R):
    w.h1("CHAPTER II: REVIEW OF RELATED LITERATURE AND STUDIES")
    w.p("This chapter presents the literature and studies that frame the research problem. It begins with the "
        "regulatory and conceptual background of real estate service and of sales performance, then reviews literature "
        "on each variable, and ends with a table of related studies, a synthesis, and the research gap. The review draws "
        "only on sources whose bibliographic details and main findings the researcher could verify; where a source was "
        "available only as an abstract, its findings are described no further than the abstract allows.")
    w.h2("Related Literature")
    w.h3("The Real Estate Service Profession in the Philippines")
    w.p("Republic Act No. 9646 regulates the practice of real estate service in the Philippines and creates a "
        "Professional Regulatory Board under the PRC. It covers real estate brokers, appraisers, assessors, consultants, "
        "and salespersons. Practitioners other than salespersons must be licensed through a PRC examination; salespersons "
        "are accredited and operate under the direct supervision and accountability of a licensed broker (Republic Act "
        "No. 9646, 2009). This hierarchy matters for the present study because the respondents include both groups: "
        "brokers, who are licensed and may operate their own offices, and salespersons, who depend on a broker for "
        "accreditation, listings, and often for training and marketing support.")
    w.p("Continuing professional development is part of the regulatory framework. The Continuing Professional "
        "Development Act of 2016 (Republic Act No. 10912, 2016) makes CPD a condition for renewing professional licenses. "
        "In principle, therefore, practitioners attend seminars as a matter of compliance, whether or not they apply what "
        "they learn. This is one reason the study measures not only attendance but also the application of training.")
    w.h3("Sales Performance and Its Determinants")
    w.p("Sales performance is commonly measured by outcomes such as the number or value of completed sales, achievement "
        "of quotas, or ratings by supervisors and by the salespeople themselves. Each measure has weaknesses. Outcome "
        "records reflect territory, listings, and market conditions as well as skill; self-ratings reflect perception "
        "and may be influenced by how respondents wish to appear. Verbeke et al. (2011) found that the strength of the "
        "relationships between sales performance and its determinants varied with the measurement method used, which is "
        "a caution for any study that, like the present one, relies on self-rated performance.")
    w.p("The classic meta-analysis by Churchill et al. (1985) organized the determinants of salesperson performance into "
        "categories, among them role variables, skill, motivation, personal factors, and aptitude, and showed that their "
        "strength differed by type of product. Verbeke et al. (2011) revisited the field using studies published from 1982 "
        "to 2008 and reported, among other results, that role ambiguity was negatively related to performance (β = −.25) "
        "while cognitive aptitude and work engagement were positively related (β = .23 for each). They also suggested that "
        "as selling becomes more knowledge-intensive, salespeople increasingly act as knowledge brokers. For a profession "
        "such as real estate service, where practitioners must explain legal, financial, and technical information, this "
        "points to knowledge and communication as plausible drivers of performance.")
    w.h3("Education, Training, and Experience as Human Capital")
    w.p("Human capital theory (Becker, 1964) regards schooling, on-the-job training, and experience as investments that "
        "raise the productivity of workers. Applied to real estate service, it predicts that practitioners who invest in "
        "training and who accumulate experience should perform better. The evidence, however, is more qualified than the "
        "theory. Bagares and Pilar (2024) found that agents differed significantly in sales performance by experience in "
        "the industry and by educational level, but not by gender or monthly income. In a study of house sales, Fang and "
        "Hayunga (2024) reported that agents’ local market knowledge mattered for transaction outcomes, while the length "
        "of their license period and their recent transaction volume did not. Taken together, the studies suggest that what "
        "practitioners know and can apply counts for more than the time they have spent in the profession.")
    w.p("The effectiveness of training and continuing professional development in the real estate profession is itself an "
        "active research topic. Baharum et al. (2025) investigated the effectiveness of training programs and CPD in the "
        "professional real estate industry in a paper presented to the Pacific Rim Real Estate Society, reflecting the "
        "growing demand for continuing training as the sector changes. This literature supports measuring whether "
        "practitioners apply what they learn, and not only how often they attend.")
    w.h3("Relationship Marketing, Trust, and Communication")
    w.p("Relationship marketing theory proposes that trust and commitment are the key mediating variables of successful "
        "long-term exchange relationships; Morgan and Hunt (1994) conceptualized the theory and tested it with data from "
        "automobile tire retailers. Real estate transactions are high-value, infrequent, and information-intensive, which "
        "makes trust in the practitioner especially important. Lee et al. (2023) surveyed 293 customers of real estate "
        "agents in Taiwan and used structural equation modeling to show that relationship selling behavior was positively "
        "related to relationship quality (β = .66) and that relationship quality was strongly related to sales "
        "effectiveness (β = .83). Service-domain expertise was related to relationship quality (β = .48), but its direct "
        "path to sales effectiveness was not significant (β = −.07). In other words, in that study knowledge helped mainly "
        "by improving the relationship. Communication, the means by which knowledge is explained and trust is built, is "
        "therefore a plausible determinant of performance.")
    w.h3("Marketing Strategies and Digital Promotion")
    w.p("Marketing strategies are the means by which practitioners attract prospective buyers and sellers. Rosman et al. "
        "(2025) surveyed 60 practicing estate agents in Selangor and found that most agreed that digital marketing "
        "increased the volume of sales and the speed and convenience of advertising, although agreement was weaker that it "
        "reduced marketing costs (M = 3.30 against 4.72 for sales volume). Their instrument showed good internal "
        "consistency (Cronbach’s α = .838). Closer to the present setting, Sambrana (2024) explored the lived experiences "
        "of licensed real estate professionals and agents in Cebu City who use social media to market properties, from "
        "“likes” to earnings, and proposed a marketing model for practitioners. These studies indicate that digital promotion "
        "is widely practiced and valued in Southeast Asia; they do not show how much it contributes to sales once other "
        "factors are taken into account, which is a question this study addresses.")
    w.h3("Demographic Characteristics")
    w.p("The literature gives mixed guidance on demographic characteristics. Bagares and Pilar (2024) reported that "
        "gender and monthly income did not differ significantly in sales performance, whereas experience in the industry and "
        "educational level did. Lee et al. (2023) examined personal characteristics of agents, such as similarity to "
        "the customer and physical attractiveness, from the customer’s viewpoint; characteristic similarity was related to "
        "sales effectiveness (β = .15) but attractiveness was not related to relationship quality. In the meta-analytic "
        "literature, personal factors and aptitude are among the categories of determinants (Churchill et al., 1985; "
        "Verbeke et al., 2011), but their strength varies with context. The mixed evidence supports testing demographic "
        "variables without assuming a direction.")
    w.h2("Related Studies")
    w.p("Table 1 summarizes the studies most closely related to this research. They are discussed below in two groups.")
    rows = [
        ["Bagares & Pilar (2024)", "Real estate sales agents, Davao City; n = 80; descriptive-correlational survey, ANOVA, Pearson r",
         "Motivation strongly related to sales performance; gender and income not significant; experience and education significant",
         "Local analogue; demographic and performance variables"],
        ["Rosman et al. (2025)", "Estate agents, Selangor, Malaysia; n = 60; questionnaire survey, descriptive statistics",
         "Most agents agreed digital marketing improves sales outcomes; cost-saving item rated lowest",
         "Marketing strategies; reliability reporting"],
        ["Sambrana (2024)", "Licensed real estate professionals and agents, Cebu City; qualitative, lived experiences",
         "Social media marketing described as a path from engagement to earnings; marketing model proposed",
         "Philippine evidence on digital marketing"],
        ["Lee et al. (2023)", "Customers of real estate agents, Taiwan; n = 293; structural equation modeling",
         "Relationship quality strongly related to sales effectiveness (β = .83); expertise acted through relationship quality",
         "Communication and relationship building"],
        ["Fang & Hayunga (2024)", "House sales; agents’ expertise and market outcomes; transaction data",
         "Local market knowledge mattered; license tenure and recent volume did not",
         "Experience versus knowledge"],
        ["Baharum et al. (2025)", "Professional real estate industry; paper on training and CPD effectiveness (conference)",
         "Examined the effectiveness of training and CPD",
         "Training"],
        ["Verbeke et al. (2011)", "Meta-analysis of sales performance studies, 1982-2008",
         "Role ambiguity (β = −.25), cognitive aptitude (.23), and work engagement (.23) predicted performance; moderated by method and context",
         "Determinants framework; measurement caution"],
        ["Churchill et al. (1985)", "Meta-analysis of 116 articles reporting 1,653 associations",
         "Determinants grouped into role, skill, motivation, personal, and aptitude categories; moderated by product type",
         "Determinants framework"],
    ]
    w.table("Summary of related studies", ["Study", "Setting and design", "Main finding", "Relevance"], rows,
            widths=[1.15, 1.9, 2.2, 1.25])
    w.h3("Studies in the Philippines")
    w.p("The studies closest to this one are Philippine. Bagares and Pilar (2024) used a descriptive-correlational design "
        "with analysis of variance and Pearson correlation among 80 agents in Davao City. Their agents rated motivation "
        "and performance very high, a near-ceiling pattern that limits variation and may inflate correlations when both "
        "are self-reported, and their very high correlation between overall motivation and performance (r = .89) should "
        "be read with that in mind. Sambrana (2024) took a qualitative approach in Cebu City. Neither study examined "
        "training, communication, and marketing together against performance, and neither covered Ilocos Norte.")
    w.h3("Studies Abroad")
    w.p("Studies from other countries broaden the picture. Rosman et al. (2025) show that agents perceive digital "
        "marketing as beneficial, but their study reports perceptions and descriptive statistics and does not test the "
        "association with sales performance. Lee et al. (2023) provide a rigorous test of relationship quality using "
        "customer ratings, a design that avoids the single-source problem of self-reports. Fang and Hayunga (2024) "
        "show that, with objective transaction data, local knowledge rather than tenure explains market outcomes. These "
        "studies differ from the present one in method, respondent, and outcome, and their findings are therefore treated "
        "as directional guidance, not as benchmarks.")
    w.h2("Synthesis of the Literature")
    w.p("Four conclusions emerge from the review. First, sales performance has several determinants, and no single "
        "characteristic is sufficient (Churchill et al., 1985; Verbeke et al., 2011). Second, human capital theory "
        "predicts a positive relationship of training and experience with performance, but empirical findings indicate "
        "that applied knowledge matters more than tenure (Bagares & Pilar, 2024; Fang & Hayunga, 2024). Third, "
        "relationship quality, built through communication, is strongly associated with sales effectiveness in the one "
        "study that tested it directly (Lee et al., 2023). Fourth, digital promotion is widely practiced and valued by "
        "agents in the region (Rosman et al., 2025; Sambrana, 2024), but its independent contribution to performance has "
        "not been tested for practitioners in Ilocos Norte. Figure 2 shows how these streams connect to the variables of "
        "the study.")
    w.figure(w.fig_dir / "fig_literature_map.png", "Synthesis of the literature and research gap.", 5.4)
    w.p("These conclusions lead to the following expectations. For Hypothesis H01, the theories and studies reviewed "
        "lead to the expectation that marketing strategies, trainings attended, professional experience, and "
        "communication skills are positively associated with performance. For Hypothesis H02, the literature is mixed "
        "(gender not significant in Bagares & Pilar, 2024; experience and education significant), and no direction is "
        "expected. Because the performance measure is self-rated, an additional expectation is that correlations will be "
        "inflated by shared-source variance (Podsakoff et al., 2003), which is why the study checks the results against "
        "a sensitivity analysis.")
    w.h2("Research Gap")
    w.p("The review found no study that examines marketing strategies, trainings attended, professional experience, "
        "communication skills, and demographic characteristics together against the performance of licensed brokers and "
        "accredited salespersons in Ilocos Norte. Existing local studies come from other regions, use different "
        "constructs, or are qualitative. This study fills that gap by providing a quantitative description and test of "
        "these relationships in the province, together with an explicit assessment of the measurement problems that "
        "self-reported performance presents.")


# =============================================================================== CHAPTER III
def chapter3(w, R, df):
    n = R["n"]
    w.h1("CHAPTER III: METHODOLOGY")
    w.p("This chapter describes the research design, locale, respondents, instrument, validity and reliability, "
        "data-gathering procedure, ethical considerations, data processing, and statistical treatment used in the study.")
    w.h2("Research Design")
    w.p("The study used a quantitative, descriptive-correlational, cross-sectional survey design. It is descriptive "
        "because it reports the respondents’ profile, the extent of four factors, and their level of performance. It is "
        "correlational because it tests relationships between those variables and performance without manipulating "
        "any of them. It is cross-sectional because data were collected once. Figure 3 shows the sequence of steps.")
    w.figure(w.fig_dir / "fig_procedure.png", "Research procedure.", 5.9)
    w.h2("Locale of the Study")
    w.p("The study was conducted in the province of Ilocos Norte, Philippines, which has two cities and 21 municipalities "
        "(PSA, 2022). Respondents practiced in the province, including its capital, Laoag City, where large property "
        "developments are concentrated.")
    w.h2("Respondents of the Study")
    w.p("The population consisted of licensed real estate brokers and PRC-accredited real estate salespersons practicing in "
        "Ilocos Norte. [[State the size of the population or sampling frame and its source, for example the PRC or DHSUD "
        "roster or the association membership list, with date.]] The target sample was 50 respondents, and "
        f"{n} usable questionnaires were obtained. [[State the sampling technique, for example purposive, convenience, or "
        "snowball, and how respondents were reached.]] Because the sample was not drawn by probability methods, the "
        "results describe the respondents and cannot be generalized statistically to all practitioners in the province.")
    w.p("To be included, a respondent had to (a) hold a PRC license as a real estate broker or PRC accreditation as a real "
        "estate salesperson, (b) practice in Ilocos Norte, and (c) give informed consent. Unregistered practitioners and "
        "practitioners practicing only outside Ilocos Norte were excluded.")
    w.h2("Research Instrument")
    w.p("Data were gathered with a self-made, structured questionnaire in three parts (Appendix B). Part I records the "
        "demographic profile: role, age group, gender, and credential. Part II contains 35 statements on the four "
        "factors. Part III contains 10 statements on the level of performance. All 45 statements in Parts II and III are "
        "rated on five-point scales (Likert, 1932). Table 2 summarizes the structure. The form described Part II as a "
        "“4-point scale” although it displays five response points; all analyses use the five points as printed.")
    rows = [["Part I", "Demographic profile", "4", "Categorical", "-"],
            ["Part II-A", "Marketing strategies", "10 (items 1-10)", "5 Highly influential … 1 Not influential", "M01-M10"],
            ["Part II-B", "Trainings attended", "10 (items 11-20)", "5 Always … 1 Never", "T01-T10"],
            ["Part II-C", "Professional experience", "8 (items 21-28)", "5 Strongly agree … 1 Strongly disagree", "E01-E08"],
            ["Part II-D", "Communication skills", "7 (items 29-35)", "5 Strongly agree … 1 Strongly disagree", "C01-C07"],
            ["Part III", "Level of performance", "10", "5 Excellent … 1 Very poor", "P01-P10"]]
    w.table("Structure of the questionnaire", ["Part", "Content", "Items", "Response scale", "Codes"], rows,
            widths=[0.8, 1.6, 1.2, 1.9, 0.8])
    w.p("Scale scores were computed as the mean of the items in each scale. Means were interpreted with the following "
        "scale: 4.21-5.00 very high, 3.41-4.20 high, 2.61-3.40 moderate, 1.81-2.60 low, and 1.00-1.80 very low.")
    w.h2("Validity and Reliability of the Instrument")
    w.p("The instrument was reviewed for face and content validity by a registered psychometrician, who evaluated "
        "the clarity of language, the appropriateness of formatting and instructions, and the relevance of the items to the "
        "target respondents, and approved it for administration on 3 October 2026 (Appendix C). "
        "[[State whether the pre-test described in the proposal (non-participating practitioners in a neighboring province) "
        "was conducted, with the number of participants, the date, and the reliability obtained.]]")
    w.p("Internal consistency was computed on the actual data with Cronbach’s α (Cronbach, 1951), using .70 as the "
        "conventional minimum (Nunnally, 1978). As Chapter IV explains, the α values are inflated by uniform "
        "responding and are not by themselves evidence of reliability; for that reason they are reported with this "
        "caution and the sensitivity analysis is given equal weight.")
    w.h2("Data-Gathering Procedure")
    w.p("The researcher first obtained validation of the instrument. A letter stating the academic purpose of the study "
        "and an informed consent form were then provided to each respondent [[confirm]]. [[State how the questionnaire was "
        "administered (printed copies handed to brokerage offices or individuals, online form, or both) and the "
        "dates of data collection.]] Completed questionnaires were retrieved and checked for completeness, and responses "
        "were entered into a workbook with drop-down lists for the profile items and validation that accepts only whole "
        "numbers from 1 to 5. Respondent names recorded in the data-entry file were removed before analysis, and "
        "each respondent was identified by a code.")
    w.h2("Ethical Considerations")
    w.p("Participation was voluntary, and respondents could decline any item or withdraw without penalty. The consent "
        "form (Appendix A) explained the purpose of the study, the minimal risks, the absence of compensation, and the "
        "use of the data for academic purposes only. Personal information was handled in accordance with the Data "
        "Privacy Act of 2012 (Republic Act No. 10173, 2012). Responses were reported in aggregate, and individual "
        "responses were not used for employment or business evaluation. [[State whether ethics clearance was obtained "
        "from the institution, and its reference number.]]")
    w.h2("Data Processing and Screening")
    w.p("Only complete questionnaires were analyzed. Values were checked to be whole numbers from 1 to 5, and "
        "duplicate respondent codes were not allowed. Before analysis, responses were screened for uniform responding, "
        "defined as one identical answer to all 45 rated items or to all items of a scale. Respondents flagged by this "
        "rule were retained in the main analysis, because the responses were recorded as given, but all inferential "
        "tests were repeated without them as a sensitivity analysis. Results that held in both analyses were treated "
        "as more dependable than those that held in only one.")
    w.h2("Statistical Treatment of the Data")
    w.p("Analyses were run in Python using the pandas, SciPy, and statsmodels libraries. The treatment for each statement "
        "of the problem is shown in Figure 4 and Table 3. Normality of scale scores was examined with the Shapiro-Wilk "
        "test (Shapiro & Wilk, 1965); because scores were bounded, left-skewed, and ordinal, rank-based tests were "
        "used as the primary tests.")
    w.figure(w.fig_dir / "fig_analysis_flow.png", "Statistical treatment by statement of the problem.", 5.7)
    rows = [["1", "Age group, gender, credential", "Frequency, percentage", "-"],
            ["2", "Four factor scales", "Weighted mean, SD, interpretation scale, Cronbach’s α", "-"],
            ["3", "Level of performance", "Weighted mean, SD, frequency distribution", "-"],
            ["4", "Each factor vs. performance",
             "Spearman’s ρ with Holm correction (Holm, 1979); Pearson’s r with 95% CI; multiple regression on standardized "
             "scores with HC3 standard errors (Long & Ervin, 2000)", "Reject H01 where Holm-adjusted p < .05"],
            ["5", "Gender, credential, age group vs. performance",
             "Mann-Whitney U (Mann & Whitney, 1947) for two groups; Kruskal-Wallis H (Kruskal & Wallis, 1952) for three "
             "or more; effect sizes r_rb (Kerby, 2014) and ε² (Tomczak & Tomczak, 2014)",
             "Reject H02 where Holm-adjusted p < .05"]]
    w.table("Statistical treatment of the data", ["SOP", "Variables", "Statistic", "Decision rule"], rows,
            widths=[0.5, 1.6, 2.9, 1.0])
    w.p("Spearman’s ρ was chosen as the primary correlation because the scale scores are ordinal composites with ceiling "
        "effects; Pearson’s r is reported alongside it for comparison with studies that use it. Holm’s procedure "
        "controlled the family-wise error rate across the four factor tests and across the three demographic "
        "comparisons. Effect sizes were interpreted with Cohen’s (1988) conventions (ρ of .10, .30, and .50 as small, "
        "medium, and large). Statistical power was judged against the sample size: with 51 respondents, only "
        f"correlations of about |r| ≥ {R['min_r_80']:.2f} are detectable with 80% power. The significance level was α = .05.")
    w.p("Multiple regression was used to examine the factors jointly, with variance inflation factors as a check for "
        "collinearity. Because predictors and outcome were self-reported by the same respondents, a Harman "
        "single-factor check was used to judge the likely extent of common-method variance (Podsakoff et al., 2003).")
    w.h2("Limitations of the Methodology")
    w.p("Three features of the methodology limit what can be concluded. The sample is non-probabilistic and small. "
        "Performance is self-rated and is not verified against transaction records. And the instrument measures "
        "perceptions of experience and training instead of years or hours. Chapter IV shows how uniform responding "
        "adds a fourth limitation, and the sensitivity analysis was designed to address it.")


# =============================================================================== APPENDICES
def appendix_header(w, letter, title, first=False):
    w.h1(f"APPENDIX {letter}", page_break=True)
    w.c(title, bold=True, space_after=12)


def appendices(w, R, df, items_text):
    # ---- A consent form
    appendix_header(w, "A", "Informed Consent Form")
    w.c("INFORMED CONSENT FORM", bold=True, space_after=8)
    S = lambda t: w.left(t, space_after=6)
    S("Dear Participant,")
    S("You are respectfully invited to participate in the research study entitled “Factors Affecting the Performance "
      "of Licensed Real Estate Practitioners in Ilocos Norte.” This study aims to identify and examine the factors that "
      "may affect the performance of licensed real estate brokers and licensed real estate agents.")
    S("Your participation is voluntary and not forced. Before deciding whether to participate, please read the information below carefully.")
    for head, body in [
        ("Purpose of the Study",
         "The purpose of this study is to determine the factors that may influence the performance of licensed real estate "
         "brokers and licensed real estate agents. Specifically, the study will examine marketing strategies, trainings "
         "attended, years of experience, and communication skills. The study will also determine the respondents’ level of "
         "performance based on their monthly sales. If you agree to participate, you will be asked to answer a survey questionnaire."),
        ("Voluntary Participation",
         "Your participation in this study is completely voluntary. You have the right to refuse to participate or to withdraw "
         "from the study at any time without penalty or negative consequences. You may also choose not to answer any question "
         "that you are uncomfortable answering."),
        ("Confidentiality and Privacy",
         "All information that you provide will be treated with strict confidentiality. The information collected will be used "
         "solely for academic and research purposes. Your personal information and responses will not be disclosed to "
         "unauthorized individuals. The researcher will take reasonable measures to protect your identity and the "
         "confidentiality of your responses. Information regarding your monthly sales will be reported and analyzed in a "
         "manner that does not unnecessarily identify you as an individual. Individual responses will not be used for "
         "employment, business evaluation, or other purposes outside this research."),
        ("Possible Risks or Discomforts",
         "There are no anticipated significant risks associated with participating in this study. However, you may feel "
         "uncomfortable providing information about your professional background, performance, or monthly sales. You may "
         "decline to answer any question that makes you uncomfortable."),
        ("Possible Benefits",
         "You may not receive any direct financial or material benefit from participating in this study. However, your "
         "participation may contribute to a better understanding of the factors associated with the performance of real "
         "estate practitioners and may provide useful information for future research, professional development, training, "
         "and improvement of real estate practices."),
        ("Compensation",
         "There is no payment or monetary compensation for participating in this study, unless otherwise stated by the researcher."),
        ("Use of Research Data",
         "The information collected from this study will be used solely for academic purposes. The results may be presented "
         "in a research paper, thesis, academic presentation, or publication. Any presentation or publication of the findings "
         "will protect the confidentiality of individual participants."),
        ("Contact Information",
         "If you have questions, concerns, or would like additional information about this study, you may contact the "
         "researcher, Charles Bob C. Batuyong. Email address: ____________________________"),
        ("Consent Statement",
         "I have read and understood the information provided above regarding the study entitled “Factors Affecting the "
         "Performance of Practitioners in Ilocos Norte.” I understand the purpose and procedures of the study, the "
         "information that I will be asked to provide, and my rights as a participant. I understand that my participation is "
         "voluntary and that I may withdraw from the study at any time without penalty. By signing below, I voluntarily agree "
         "to participate in this research study and allow the researcher to use my responses for academic research purposes, "
         "subject to the confidentiality and privacy provisions stated above.")]:
        w.left(f"<b>{head}</b>", space_after=2)
        S(body)
    S("Participant’s Name: ___________________________________")
    S("Signature: __________________________________________")
    S("Date: _______________________________________________")
    w.left("<i>Note: the consent form is reproduced as administered.</i>", space_after=0)

    # ---- B questionnaire
    appendix_header(w, "B", "Survey Questionnaire")
    w.left("<b>PART I: DEMOGRAPHIC PROFILE OF THE RESPONDENTS</b>", space_after=4)
    w.left("Instructions: Please check ( √ ) or fill in the blank for the item that best describes you.", space_after=4)
    for i, (q, opts) in enumerate([
        ("Current real estate role", ["Licensed Real Estate Broker", "Registered Real Estate Salesperson", "Accredited Real Estate Agent"]),
        ("Age", ["18-25 years old (Young Adult)", "26-40 years old (Adult)", "41-59 years old (Middle-aged)", "60 years old and above"]),
        ("Gender", ["Male", "Female"]),
        ("Educational attainment", ["Licensed Broker (BS REM)", "Licensed Real Estate Salesperson / Agent (PRC accredited)"])], 1):
        w.left(f"{i}. {q}:", space_after=2)
        for o in opts:
            w.left(f"____ {o}", space_after=1, indent=0.4)
    w.left("", space_after=4)
    blocks = [("PART II-A: MARKETING STRATEGIES (items 1-10)",
               "Scale: 5 Highly Influential, 4 Moderately Influential, 3 Neutral, 2 Slightly Influential, 1 Not Influential", "MKT", 1),
              ("PART II-B: TRAININGS ATTENDED (items 11-20)", "Scale: 5 Always, 4 Often, 3 Sometimes, 2 Rarely, 1 Never", "TRN", 11),
              ("PART II-C: PROFESSIONAL EXPERIENCE (items 21-28)",
               "Scale: 5 Strongly agree, 4 Agree, 3 Neutral, 2 Disagree, 1 Strongly disagree", "EXP", 21),
              ("PART II-D: COMMUNICATION SKILLS (items 29-35)",
               "Scale: 5 Strongly agree, 4 Agree, 3 Neutral, 2 Disagree, 1 Strongly disagree", "COM", 29),
              ("PART III: LEVEL OF PERFORMANCE (items 1-10)",
               "Instructions: Assess your actual performance over the past 6 to 12 months. Scale: 5 Excellent, 4 Very satisfactory, "
               "3 Satisfactory, 2 Poor, 1 Very poor", "PRF", 1)]
    for head, scale, key, start in blocks:
        w.left(f"<b>{head}</b>", space_after=2)
        w.left(scale, space_after=4)
        rows = [[str(start + i), t, "1   2   3   4   5"] for i, t in enumerate(items_text[key])]
        w.table("", ["No.", "Statement", "Rating"], rows, widths=[0.4, 4.5, 1.1], numbered=False)

    # ---- C validation certificate
    appendix_header(w, "C", "Certification of Instrument Validation")
    w.c("CERTIFICATION", bold=True, space_after=8)
    w.left("This is to certify that the self-made research instrument that will be used in the study titled “FACTORS "
           "AFFECTING THE PERFORMANCE OF LICENSED REAL ESTATE PRACTITIONERS IN ILOCOS NORTE” prepared by Charles Bob "
           "Batuyong has been thoroughly reviewed and validated.", space_after=8, single=False)
    w.left("The undersigned psychometrician has evaluated the items for face and content validity, assessing clarity of "
           "language, appropriateness of formatting, instructions, and general relevance to the target respondents.",
           space_after=8, single=False)
    w.left("Based on the evaluation, the instrument is APPROVED for administration in the said research study.",
           space_after=8, single=False)
    w.left("Issued on the 3rd day of October 2026.", space_after=14)
    w.left("Validated and certified by:", space_after=14)
    w.left("Charissa Mae C. Custodio, RPm, MA Candidate", space_after=0)
    w.left("PRC License No.: 0016074", space_after=12)
    w.left("[[Insert a scanned copy of the signed certification here; the text above is a transcription.]]", space_after=0)

    # ---- D supplementary tables
    appendix_header(w, "D", "Supplementary Statistical Tables")
    names = [x["scale"] for x in R["desc"]]
    mat = R["spearman_matrix"]
    rows = [[a] + [f"{mat[a][b]:.2f}" for b in names] for a in names]
    w.table("Table D1. Spearman correlation matrix of the five scales (N = %d)" % R["n"],
            ["Scale"] + ["Mktg", "Trng", "Expr", "Comm", "Perf"], rows, numbered=False,
            widths=[2.0, 0.8, 0.8, 0.8, 0.8, 0.8])
    q = R["quality"]
    rows = [["All 45 items", f"{q['n_uniform']}", f"{100 * q['n_uniform'] / R['n']:.0f}%"]]
    rows += [[nm, f"{round(q['block_uniform'][nm] * R['n'])}", f"{100 * q['block_uniform'][nm]:.0f}%"] for nm in names]
    w.table("Table D2. Respondents giving one identical answer to every item", ["Scope", "Respondents", "Percent"], rows,
            numbered=False, widths=[3.0, 1.2, 1.2])
    rows = []
    codes = [f"{p}{i:02d}" for p, k in (("M", 10), ("T", 10), ("E", 8), ("C", 7), ("P", 10)) for i in range(1, k + 1)]
    for c in codes:
        rows.append([c, f"{R['item_means'][c]:.2f}"])
    half = (len(rows) + 1) // 2
    comb = [rows[i] + (rows[i + half] if i + half < len(rows) else ["", ""]) for i in range(half)]
    w.table("Table D3. Item means (all respondents; interpret with caution because of uniform responding)",
            ["Item", "Mean", "Item", "Mean"], comb, numbered=False, widths=[1.0, 1.0, 1.0, 1.0])

    # ---- E CV
    appendix_header(w, "E", "Curriculum Vitae")
    w.c(AUTHOR, bold=True, space_after=10)
    w.left("[[To be completed by the researcher: address, contact details, date and place of birth, educational background, "
           "seminars and trainings attended, and awards, following the AMA University template.]]", space_after=0)
