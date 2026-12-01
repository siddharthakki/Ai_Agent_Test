"""Builds the generated products for the 10-ideas sprint.

Outputs (next to this script):
  01-creator-revenue-tracker.xlsx
  03-monthly-budget-planner.pdf      (A4 + US Letter)
  09-video-planner-journal-6x9.pdf   (KDP paperback interior, 102 pages)
  10-space-word-search-6x9.pdf       (KDP interior, 30 puzzles + answer keys)
"""
import random
from pathlib import Path

from openpyxl import Workbook
from openpyxl.chart import BarChart, Reference
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.worksheet.datavalidation import DataValidation
from reportlab.lib.colors import HexColor
from reportlab.lib.pagesizes import A4, letter
from reportlab.lib.units import inch, mm
from reportlab.pdfgen import canvas

OUT = Path(__file__).parent
INK = HexColor("#151A30")
ACCENT = HexColor("#2F4FD8")
LINE = HexColor("#C9CEDD")
SOFT = HexColor("#EEF1FA")


# ---------------------------------------------------------------- 01 tracker
def build_tracker():
    wb = Workbook()
    head = Font(bold=True, color="FFFFFF")
    fill = PatternFill("solid", fgColor="151A30")
    thin = Side(style="thin", color="C9CEDD")
    box = Border(left=thin, right=thin, top=thin, bottom=thin)
    eur = '€#,##0.00'

    # Videos sheet
    v = wb.active
    v.title = "Videos"
    cols = ["Publish date", "Title", "Format", "Views", "Watch hours",
            "Subs gained", "Ad revenue (€)", "Affiliate (€)", "Sponsor (€)",
            "Total (€)", "RPM (€/1k views)", "Month"]
    v.append(cols)
    for i, w in enumerate([13, 46, 11, 11, 12, 11, 14, 13, 12, 12, 15, 10], 1):
        v.column_dimensions[chr(64 + i)].width = w
    for c in v[1]:
        c.font, c.fill, c.alignment = head, fill, Alignment(horizontal="center", wrap_text=True)
    dv = DataValidation(type="list", formula1='"Long,Short,Live"', allow_blank=True)
    v.add_data_validation(dv)
    example = [("2026-12-02", "EXAMPLE: Gemini vs Claude tested on 5 jobs", "Long", 1200, 85, 14, 3.1, 12, 0),
               ("2026-12-03", "EXAMPLE: The AI that noticed the trick question", "Short", 4300, 9, 6, 0.4, 0, 0)]
    for r in range(2, 302):
        if r - 2 < len(example):
            for j, val in enumerate(example[r - 2], 1):
                v.cell(r, j, val)
        v.cell(r, 10, f'=IF(B{r}="","",SUM(G{r}:I{r}))')
        v.cell(r, 11, f'=IF(OR(B{r}="",D{r}=0),"",J{r}/D{r}*1000)')
        v.cell(r, 12, f'=IF(A{r}="","",LEFT(A{r},7))')
        dv.add(f"C{r}")
        for j in range(1, 13):
            v.cell(r, j).border = box
        for j in (7, 8, 9, 10, 11):
            v.cell(r, j).number_format = eur
    v.freeze_panes = "A2"

    # Dashboard sheet
    d = wb.create_sheet("Dashboard", 0)
    d.column_dimensions["A"].width = 30
    d.column_dimensions["B"].width = 18
    d["A1"] = "Creator Revenue Dashboard"
    d["A1"].font = Font(bold=True, size=18, color="151A30")
    d["A2"] = "Enter videos on the 'Videos' tab (delete the two EXAMPLE rows). Everything here updates."
    d["A2"].font = Font(italic=True, color="5A6180")
    rows = [
        ("Daily income goal (€)", 500, None),
        ("Total revenue (€)", "=SUM(Videos!J2:J301)", eur),
        ("Total views", "=SUM(Videos!D2:D301)", '#,##0'),
        ("Total watch hours", "=SUM(Videos!E2:E301)", '#,##0'),
        ("Subscribers gained", "=SUM(Videos!F2:F301)", '#,##0'),
        ("Overall RPM (€/1k views)", "=IF(B6=0,0,B5/B6*1000)", eur),
        ("Videos published", '=COUNTA(Videos!B2:B301)', '0'),
        ("Revenue per video (€)", "=IF(B10=0,0,B5/B10)", eur),
        ("YPP watch-hour progress (of 4,000)", "=MIN(1,B7/4000)", '0%'),
        ("Monthly views needed for goal at current RPM", "=IF(B9=0,\"enter data\",B4*30/B9*1000)", '#,##0'),
    ]
    for i, (label, val, fmt) in enumerate(rows, start=4):
        d.cell(i, 1, label).font = Font(bold=True)
        c = d.cell(i, 2, val)
        c.border = box
        if fmt:
            c.number_format = fmt
    d["B4"].number_format = eur
    d["B4"].fill = PatternFill("solid", fgColor="E6EBFF")

    # Monthly summary
    d["D3"], d["E3"], d["F3"] = "Month", "Revenue (€)", "Views"
    for c in (d["D3"], d["E3"], d["F3"]):
        c.font, c.fill = head, fill
    for i in range(12):
        r = 4 + i
        d.cell(r, 4, f"=TEXT(DATE(2026,12+{i},1),\"yyyy-mm\")")
        d.cell(r, 5, f'=SUMIF(Videos!L$2:L$301,D{r},Videos!J$2:J$301)').number_format = eur
        d.cell(r, 6, f'=SUMIF(Videos!L$2:L$301,D{r},Videos!D$2:D$301)').number_format = '#,##0'
    d.column_dimensions["D"].width = 12
    d.column_dimensions["E"].width = 14
    d.column_dimensions["F"].width = 12
    ch = BarChart()
    ch.title = "Revenue by month"
    ch.y_axis.title = "€"
    ch.add_data(Reference(d, min_col=5, min_row=3, max_row=15), titles_from_data=True)
    ch.set_categories(Reference(d, min_col=4, min_row=4, max_row=15))
    ch.height, ch.width = 8, 16
    d.add_chart(ch, "H3")

    # Income streams sheet (non-YouTube)
    s = wb.create_sheet("Other income")
    s.append(["Date", "Stream", "Description", "Amount (€)", "Fees (€)", "Net (€)"])
    for c in s[1]:
        c.font, c.fill = head, fill
    sv = DataValidation(type="list", formula1='"Gumroad,Etsy,Fiverr,KDP,Newsletter,Affiliate,Client,Other"')
    s.add_data_validation(sv)
    for r in range(2, 202):
        sv.add(f"B{r}")
        s.cell(r, 6, f'=IF(D{r}="","",D{r}-E{r})').number_format = eur
        s.cell(r, 4).number_format = eur
        s.cell(r, 5).number_format = eur
    for col, w in zip("ABCDEF", (12, 14, 40, 12, 10, 12)):
        s.column_dimensions[col].width = w
    d["A15"] = "Other income, net (€)"
    d["A15"].font = Font(bold=True)
    d["B15"] = "=SUM('Other income'!F2:F201)"
    d["B15"].number_format = eur
    d["A16"] = "ALL income (€)"
    d["A16"].font = Font(bold=True, size=13)
    d["B16"] = "=B5+B15"
    d["B16"].number_format = eur
    d["B16"].font = Font(bold=True, size=13)
    wb.save(OUT / "01-creator-revenue-tracker.xlsx")


# ---------------------------------------------------------------- 03 budget
def build_budget():
    for size, tag in ((A4, "A4"), (letter, "Letter")):
        path = OUT / f"03-monthly-budget-planner-{tag}.pdf"
        c = canvas.Canvas(str(path), pagesize=size)
        W, H = size
        m = 15 * mm

        def header(title, sub):
            c.setFillColor(INK)
            c.rect(0, H - 28 * mm, W, 28 * mm, stroke=0, fill=1)
            c.setFillColor(HexColor("#FFFFFF"))
            c.setFont("Helvetica-Bold", 20)
            c.drawString(m, H - 16 * mm, title)
            c.setFont("Helvetica", 10)
            c.drawString(m, H - 23 * mm, sub)

        def table(y, title, rows, cols=("Item", "Planned", "Actual", "Difference")):
            c.setFillColor(ACCENT)
            c.setFont("Helvetica-Bold", 11)
            c.drawString(m, y, title)
            y -= 5 * mm
            widths = [0.46, 0.18, 0.18, 0.18]
            x = m
            c.setFillColor(SOFT)
            c.rect(m, y - 6 * mm, W - 2 * m, 6 * mm, stroke=0, fill=1)
            c.setFillColor(INK)
            c.setFont("Helvetica-Bold", 8)
            for col, w in zip(cols, widths):
                c.drawString(x + 2 * mm, y - 4.2 * mm, col)
                x += w * (W - 2 * m)
            y -= 6 * mm
            c.setStrokeColor(LINE)
            c.setFont("Helvetica", 8)
            for r in rows:
                c.line(m, y - 6.5 * mm, W - m, y - 6.5 * mm)
                c.drawString(m + 2 * mm, y - 4.5 * mm, r)
                y -= 6.5 * mm
            return y - 7 * mm

        # Page 1: monthly overview
        header("Monthly Budget Planner", "Month: ____________    Year: ________    Savings goal: €/$ ________")
        y = H - 38 * mm
        y = table(y, "INCOME", ["Salary / wages", "Side income", "Other", "", "TOTAL INCOME"])
        y = table(y, "FIXED COSTS", ["Rent / mortgage", "Utilities", "Phone & internet", "Insurance",
                                     "Transport", "Subscriptions", "Debt payments", "TOTAL FIXED"])
        y = table(y, "VARIABLE COSTS", ["Groceries", "Eating out", "Shopping", "Health",
                                        "Fun & hobbies", "Gifts", "Other", "TOTAL VARIABLE"])
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(m, y, "INCOME − FIXED − VARIABLE = ____________   →   Save / invest: ____________")
        c.showPage()

        # Page 2: 50/30/20 + savings tracker
        header("50 / 30 / 20 Check & Savings Tracker", "A simple split: 50% needs · 30% wants · 20% savings & debt")
        y = H - 40 * mm
        c.setFillColor(INK)
        c.setFont("Helvetica", 10)
        for label in ("Needs (50%)   target: ______   actual: ______",
                      "Wants (30%)   target: ______   actual: ______",
                      "Savings & debt (20%)   target: ______   actual: ______"):
            c.drawString(m, y, label)
            y -= 9 * mm
        y -= 4 * mm
        c.setFillColor(ACCENT)
        c.setFont("Helvetica-Bold", 11)
        c.drawString(m, y, "SAVINGS JAR: colour one box per 1% of your goal")
        y -= 6 * mm
        box = (W - 2 * m) / 10
        for row in range(10):
            for col in range(10):
                c.setStrokeColor(LINE)
                c.rect(m + col * box, y - (row + 1) * box * 0.55, box, box * 0.55, stroke=1, fill=0)
                c.setFont("Helvetica", 6)
                c.setFillColor(LINE)
                c.drawString(m + col * box + 1.5 * mm, y - (row + 1) * box * 0.55 + 1.5 * mm, str(row * 10 + col + 1))
        y -= 10 * box * 0.55 + 10 * mm
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 10)
        c.drawString(m, y, "Wins this month:")
        c.setStrokeColor(LINE)
        for i in range(4):
            c.line(m, y - (i + 1) * 8 * mm, W - m, y - (i + 1) * 8 * mm)
        c.showPage()

        # Page 3: daily spending log
        header("Daily Spending Log", "Write it down the same day. Awareness alone cuts spending.")
        y = table(H - 38 * mm, "", [""] * 30, cols=("Date · what", "Category", "Amount", "Need / Want"))
        c.showPage()
        c.save()


# ---------------------------------------------------------------- 09 journal
def build_journal():
    W, H = 6 * inch, 9 * inch
    c = canvas.Canvas(str(OUT / "09-video-planner-journal-6x9.pdf"), pagesize=(W, H))
    inner, outer, top = 0.75 * inch, 0.5 * inch, 0.6 * inch

    def margins(page):
        left = inner if page % 2 == 1 else outer
        return left, W - (outer if page % 2 == 1 else inner)

    # title page
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 26)
    c.drawCentredString(W / 2, H * 0.62, "Video Planner")
    c.setFont("Helvetica", 12)
    c.drawCentredString(W / 2, H * 0.62 - 26, "Plan 50 videos from idea to upload")
    c.setFont("Helvetica", 9)
    c.drawCentredString(W / 2, 0.8 * inch, "This journal belongs to ______________________")
    c.showPage()
    c.showPage()  # blank verso

    page = 3
    for n in range(1, 51):
        # left: plan
        l, r = margins(page)
        y = H - top
        c.setFillColor(ACCENT)
        c.setFont("Helvetica-Bold", 14)
        c.drawString(l, y, f"VIDEO #{n:02d} · PLAN")
        y -= 22
        c.setFillColor(INK)
        c.setFont("Helvetica", 9)
        fields = ["Working title", "Target keyword", "Search volume / competition", "Who is this for?",
                  "The ONE promise of this video", "Hook (first 5 seconds)", "", "Thumbnail idea (max 3 words)",
                  "Series / playlist", "Publish date"]
        for f in fields:
            if f:
                c.drawString(l, y, f)
            c.setStrokeColor(LINE)
            c.line(l, y - 14, r, y - 14)
            y -= 30
        c.setFont("Helvetica-Bold", 9)
        c.drawString(l, y, "Title options")
        y -= 16
        c.setFont("Helvetica", 9)
        for i in range(1, 4):
            c.drawString(l, y, f"{i}.")
            c.line(l + 12, y - 2, r, y - 2)
            y -= 20
        c.setFont("Helvetica", 7)
        c.setFillColor(LINE)
        c.drawCentredString(W / 2, 0.35 * inch, str(page))
        c.showPage()
        page += 1

        # right: outline + checklist + results
        l, r = margins(page)
        y = H - top
        c.setFillColor(ACCENT)
        c.setFont("Helvetica-Bold", 14)
        c.drawString(l, y, f"VIDEO #{n:02d} · BUILD")
        y -= 22
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 9)
        c.drawString(l, y, "Outline")
        y -= 16
        c.setFont("Helvetica", 9)
        for seg in ("Hook", "Stakes", "Segment 1", "Segment 2", "Segment 3", "Payoff", "Next video"):
            c.drawString(l, y, seg)
            c.setStrokeColor(LINE)
            c.line(l + 58, y - 2, r, y - 2)
            y -= 19
        y -= 6
        c.setFont("Helvetica-Bold", 9)
        c.drawString(l, y, "Upload checklist")
        y -= 15
        c.setFont("Helvetica", 9)
        for item in ("Script done", "Voice recorded", "Edited", "Thumbnail tested at phone size",
                     "Chapters + description", "End screen set", "Pinned comment", "AI disclosure (if needed)"):
            c.rect(l, y - 2, 7, 7, stroke=1, fill=0)
            c.drawString(l + 12, y - 1, item)
            y -= 14
        y -= 8
        c.setFont("Helvetica-Bold", 9)
        c.drawString(l, y, "Results after 7 days")
        y -= 16
        c.setFont("Helvetica", 9)
        c.drawString(l, y, "Views ______   Avg view duration ______   CTR ______   Subs ______")
        y -= 20
        c.drawString(l, y, "What I'll do differently:")
        c.line(l + 110, y - 2, r, y - 2)
        c.line(l, y - 20, r, y - 20)
        c.setFont("Helvetica", 7)
        c.setFillColor(LINE)
        c.drawCentredString(W / 2, 0.35 * inch, str(page))
        c.showPage()
        page += 1
    c.save()


# ---------------------------------------------------------------- 10 word search
SPACE_THEMES = {
    "The Planets": ["MERCURY", "VENUS", "EARTH", "MARS", "JUPITER", "SATURN", "URANUS", "NEPTUNE", "ORBIT", "RINGS", "MOON", "PLANET"],
    "The Sun": ["SUN", "STAR", "LIGHT", "HEAT", "FLARE", "CORONA", "PLASMA", "ENERGY", "SUNSPOT", "SOLAR", "GLOW", "RAYS"],
    "Our Moon": ["CRATER", "TIDE", "PHASE", "CRESCENT", "FULL", "NEW", "WAXING", "WANING", "ECLIPSE", "LUNAR", "DUST", "APOLLO"],
    "Rockets": ["ROCKET", "LAUNCH", "FUEL", "ENGINE", "BOOSTER", "COUNTDOWN", "LIFTOFF", "NOZZLE", "STAGE", "THRUST", "PAD", "FLAME"],
    "Astronauts": ["HELMET", "SUIT", "GLOVES", "OXYGEN", "CREW", "TRAINING", "SPACEWALK", "TETHER", "VISOR", "PILOT", "MISSION", "BRAVE"],
    "Stars": ["GIANT", "DWARF", "NOVA", "PULSAR", "TWINKLE", "BRIGHT", "CLUSTER", "BINARY", "NEUTRON", "RED", "BLUE", "WHITE"],
    "Galaxies": ["GALAXY", "SPIRAL", "MILKYWAY", "ANDROMEDA", "ARMS", "CORE", "HALO", "DISK", "ELLIPTICAL", "BILLION", "STARS", "VAST"],
    "Space Station": ["STATION", "MODULE", "DOCKING", "SOLARPANEL", "LAB", "ROBOTARM", "AIRLOCK", "CUPOLA", "FLOAT", "ZEROG", "SLEEP", "ORBIT"],
    "Comets & Asteroids": ["COMET", "TAIL", "ICE", "ASTEROID", "BELT", "METEOR", "SHOWER", "ROCK", "IMPACT", "NUCLEUS", "COMA", "DEBRIS"],
    "Telescopes": ["TELESCOPE", "LENS", "MIRROR", "ZOOM", "FOCUS", "HUBBLE", "WEBB", "OBSERVE", "DOME", "NIGHT", "SKY", "VIEW"],
    "Constellations": ["ORION", "LEO", "TAURUS", "PISCES", "CANCER", "DRACO", "LYRA", "CYGNUS", "PEGASUS", "HYDRA", "ARIES", "VIRGO"],
    "Rovers": ["ROVER", "WHEELS", "CAMERA", "DRILL", "SAMPLE", "CURIOSITY", "SPIRIT", "SOIL", "SIGNAL", "ANTENNA", "BATTERY", "EXPLORE"],
    "Gravity": ["GRAVITY", "MASS", "WEIGHT", "FALL", "PULL", "FORCE", "NEWTON", "APPLE", "ORBIT", "ESCAPE", "VELOCITY", "TIDE"],
    "Space Words": ["COSMOS", "UNIVERSE", "VOID", "LIGHTYEAR", "NEBULA", "QUASAR", "BLACKHOLE", "VACUUM", "INFINITY", "SPACE", "DARK", "DEEP"],
    "Mars": ["RED", "DUST", "STORM", "OLYMPUS", "CANYON", "ICECAP", "PHOBOS", "DEIMOS", "ROCKY", "COLD", "THIN", "AIR"],
}

DIRS = [(0, 1), (1, 0), (1, 1), (-1, 1), (0, -1), (1, -1)]


def make_grid(words, size, rng):
    for _ in range(500):
        grid = [[""] * size for _ in range(size)]
        placed = []
        ok = True
        for w in sorted(words, key=len, reverse=True):
            for _ in range(400):
                dr, dc = rng.choice(DIRS)
                r0, c0 = rng.randrange(size), rng.randrange(size)
                cells = [(r0 + dr * i, c0 + dc * i) for i in range(len(w))]
                if all(0 <= r < size and 0 <= cc < size and grid[r][cc] in ("", w[i])
                       for i, (r, cc) in enumerate(cells)):
                    for i, (r, cc) in enumerate(cells):
                        grid[r][cc] = w[i]
                    placed.append((w, cells))
                    break
            else:
                ok = False
                break
        if ok:
            filled = [[ch or rng.choice("ABCDEFGHIJKLMNOPRSTUVWY") for ch in row] for row in grid]
            return filled, placed
    raise RuntimeError("could not place words")


def verify(grid, placed):
    for w, cells in placed:
        assert "".join(grid[r][c] for r, c in cells) == w, w


def build_wordsearch():
    rng = random.Random(2026)
    W, H = 6 * inch, 9 * inch
    c = canvas.Canvas(str(OUT / "10-space-word-search-6x9.pdf"), pagesize=(W, H))
    c.setFillColor(INK)
    c.setFont("Helvetica-Bold", 24)
    c.drawCentredString(W / 2, H * 0.62, "Space Word Search")
    c.setFont("Helvetica", 12)
    c.drawCentredString(W / 2, H * 0.62 - 24, "30 large-print puzzles for kids ages 7–11")
    c.drawCentredString(W / 2, H * 0.62 - 42, "with answer keys")
    c.showPage()
    c.setFont("Helvetica", 10)
    c.drawString(0.75 * inch, H - 1 * inch, "How to play: find every word in the list. Words go across,")
    c.drawString(0.75 * inch, H - 1 * inch - 14, "down, diagonally and sometimes backwards!")
    c.showPage()

    puzzles = []
    themes = list(SPACE_THEMES.items())
    for i in range(30):
        name, words = themes[i % len(themes)]
        words = [w for w in words if len(w) <= 12]
        part = " (Part 2)" if i >= len(themes) else ""
        if part:
            rng.shuffle(words)
        grid, placed = make_grid(words, 13, rng)
        verify(grid, placed)
        puzzles.append((f"{name}{part}", words, grid, placed))

    def draw(grid, placed, x0, y0, cell, highlight):
        n = len(grid)
        if highlight:
            c.setFillColor(HexColor("#FFE08A"))
            for _, cells in placed:
                for r, cc in cells:
                    c.rect(x0 + cc * cell, y0 - (r + 1) * cell, cell, cell, stroke=0, fill=1)
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", cell * 0.62)
        for r in range(n):
            for cc in range(n):
                c.drawCentredString(x0 + cc * cell + cell / 2, y0 - (r + 1) * cell + cell * 0.28, grid[r][cc])
        c.setStrokeColor(INK)
        c.rect(x0, y0 - n * cell, n * cell, n * cell, stroke=1, fill=0)

    page = 3
    for i, (name, words, grid, placed) in enumerate(puzzles, 1):
        left = 0.75 * inch if page % 2 else 0.5 * inch
        usable = W - 1.25 * inch
        c.setFillColor(ACCENT)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(left, H - 0.75 * inch, f"Puzzle {i}: {name}")
        cell = usable / 13
        draw(grid, placed, left, H - 1.0 * inch, cell, False)
        y = H - 1.0 * inch - 13 * cell - 24
        c.setFillColor(INK)
        c.setFont("Helvetica", 11)
        for k, w in enumerate(sorted(words)):
            col, row = k % 3, k // 3
            c.rect(left + col * usable / 3, y - row * 20 - 1, 8, 8, stroke=1, fill=0)
            c.drawString(left + col * usable / 3 + 13, y - row * 20, w)
        c.setFont("Helvetica", 8)
        c.drawCentredString(W / 2, 0.35 * inch, str(page))
        c.showPage()
        page += 1

    # answer keys, 4 per page
    for start in range(0, 30, 4):
        c.setFillColor(INK)
        c.setFont("Helvetica-Bold", 14)
        c.drawString(0.6 * inch, H - 0.6 * inch, "Answer keys")
        cell = 2.2 * inch / 13
        for j, (name, words, grid, placed) in enumerate(puzzles[start:start + 4]):
            x0 = 0.6 * inch + (j % 2) * 2.6 * inch
            y0 = H - 1.1 * inch - (j // 2) * 3.7 * inch
            c.setFont("Helvetica-Bold", 9)
            c.setFillColor(INK)
            c.drawString(x0, y0 + 6, f"Puzzle {start + j + 1}")
            draw(grid, placed, x0, y0, cell, True)
        c.setFont("Helvetica", 8)
        c.drawCentredString(W / 2, 0.35 * inch, str(page))
        c.showPage()
        page += 1
    if page % 2 == 0:  # KDP needs even page count
        c.showPage()
    c.save()
    return len(puzzles)


if __name__ == "__main__":
    build_tracker()
    build_budget()
    build_journal()
    n = build_wordsearch()
    print("built tracker, budget planners, journal, word search with", n, "verified puzzles")
