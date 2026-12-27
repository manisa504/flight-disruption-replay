"""Write architecture/replay.drawio and export every page. Run from the repository root: python architecture/build_diagrams.py

Colour icons are official Google Cloud icons and mark Google services that this project used.
Grey icons are Material Symbols and mark everything that ran somewhere else.
The export needs the draw.io desktop program on the path.
"""
import base64
import json
import subprocess
import xml.etree.ElementTree as E
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
INK, SOFT, LINE, BLUE, RED, GREEN, AMBER = "#202124", "#5f6368", "#dadce0", "#1a73e8", "#c5221f", "#188038", "#b06000"
PALE = {BLUE: "#e8f0fe", RED: "#fce8e6", GREEN: "#e6f4ea", AMBER: "#fef7e0", SOFT: "#f1f3f4"}
FONT = "fontFamily=Helvetica;"
R, L, T, B = (1, .5), (0, .5), (.5, 0), (.5, 1)
W = 1200
file = E.Element("mxfile", host="app.diagrams.net")
names = []


def icon(name, color=SOFT):
    google = HERE / "icons" / "google" / f"{name}.svg"
    text = google.read_text() if google.exists() else (HERE / "icons" / "local" / f"{name}.svg").read_text().replace("<svg ", f'<svg fill="{color}" ', 1)
    return "data:image/svg+xml," + base64.b64encode(text.encode()).decode()


class Page:
    def __init__(self, out, name, title, sub, height):
        names.append(out)
        self.id, self.n = out, 0
        model = E.SubElement(E.SubElement(file, "diagram", id=out, name=name), "mxGraphModel", grid="1", gridSize="10", page="1", pageScale="1", pageWidth=str(W), pageHeight=str(height), math="0", shadow="0", background="#ffffff")
        self.root = E.SubElement(model, "root")
        E.SubElement(self.root, "mxCell", id="0")
        E.SubElement(self.root, "mxCell", id="1", parent="0")
        self.cell("", 0, 0, W, height, "fillColor=#ffffff;strokeColor=none;")
        self.cell("", 20, 18, 5, 46, f"fillColor={BLUE};strokeColor=none;")
        self.text(f"<b>{title}</b>", 34, 14, 1100, 30, 22)
        self.text(sub, 34, 44, 1140, 22, 14, SOFT)

    def cell(self, value, x, y, w, h, style):
        self.n += 1
        c = E.SubElement(self.root, "mxCell", id=f"{self.id}{self.n}", value=value, style="html=1;whiteSpace=wrap;" + FONT + style, vertex="1", parent="1")
        E.SubElement(c, "mxGeometry", {"x": str(x), "y": str(y), "width": str(w), "height": str(h), "as": "geometry"})
        return c.get("id")

    def text(self, value, x, y, w, h, size=14, color=INK, align="left", valign="middle"):
        return self.cell(value, x, y, w, h, f"text;align={align};verticalAlign={valign};fontSize={size};fontColor={color};")

    def image(self, name, x, y, size=32, color=SOFT):
        return self.cell("", x, y, size, size, f"shape=image;aspect=fixed;imageAspect=1;image={icon(name, color)};")

    def zone(self, value, x, y, w, h, color=SOFT, mark=None, indent=14):
        self.cell("", x, y, w, h, f"rounded=1;arcSize=10;absoluteArcSize=1;fillColor={PALE[color] if color != SOFT else '#f8f9fa'};strokeColor={color if color != SOFT else LINE};strokeWidth=1.2;")
        if mark:
            self.image(mark, x + 12, y + 8, 22, color)
        self.text(f"<b>{value}</b>", x + (40 if mark else indent), y + 7, w - (50 if mark else indent + 10), 24, 14, color)

    def card(self, mark, title, sub, x, y, w=180, h=70, color=SOFT, fill="#ffffff", size=32):
        body = f"<b>{title}</b>" + (f"<br><font color='{SOFT}' style='font-size:13px'>{sub}</font>" if sub else "")
        i = self.cell(body, x, y, w, h, f"rounded=1;arcSize=8;absoluteArcSize=1;fillColor={fill};strokeColor={color if color != SOFT else '#bdc1c6'};strokeWidth=1.3;align=left;verticalAlign=middle;spacingLeft={size + 20};spacingRight=4;fontSize=14;fontColor={INK};")
        self.image(mark, x + 12, y + (h - size) / 2, size, color)
        return i

    def link(self, a, b, value="", ex=R, en=L, color=SOFT, dashed=0, both=0, points=()):
        self.n += 1
        style = f"edgeStyle=orthogonalEdgeStyle;rounded=1;html=1;strokeWidth=1.6;strokeColor={color};fontSize=13;{FONT}fontColor={INK};labelBackgroundColor=#ffffff;endArrow=block;endFill=1;endSize=5;dashed={dashed};" + ("startArrow=block;startFill=1;startSize=5;" if both else "")
        style += f"exitX={ex[0]};exitY={ex[1]};exitDx=0;exitDy=0;entryX={en[0]};entryY={en[1]};entryDx=0;entryDy=0;"
        c = E.SubElement(self.root, "mxCell", id=f"{self.id}{self.n}", value=value, style=style, edge="1", parent="1", source=a, target=b)
        g = E.SubElement(c, "mxGeometry", {"relative": "1", "as": "geometry"})
        if points:
            hold = E.SubElement(g, "Array", {"as": "points"})
            for x, y in points:
                E.SubElement(hold, "mxPoint", x=str(x), y=str(y))

    def line(self, x1, y1, x2, y2, color=SOFT, dashed=0, arrow=1, width=1.6):
        self.n += 1
        c = E.SubElement(self.root, "mxCell", id=f"{self.id}{self.n}", style=f"html=1;strokeWidth={width};strokeColor={color};dashed={dashed};endArrow={'block' if arrow else 'none'};endFill=1;endSize=5;", edge="1", parent="1")
        g = E.SubElement(c, "mxGeometry", {"relative": "1", "as": "geometry"})
        for point, x, y in (("sourcePoint", x1, y1), ("targetPoint", x2, y2)):
            E.SubElement(g, "mxPoint", {"x": str(x), "y": str(y), "as": point})

    def badge(self, value, x, y, color=BLUE, size=22):
        self.cell(f"<b>{value}</b>", x, y, size, size, f"ellipse;fillColor={color};strokeColor=none;fontColor=#ffffff;fontSize=12;")

    def pill(self, value, x, y, w, color):
        self.cell(f"<b>{value}</b>", x, y, w, 22, f"rounded=1;arcSize=50;fillColor={PALE[color]};strokeColor={color};fontColor={color};fontSize=13;")

    def note(self, value, y, h=44):
        self.cell(value, 20, y, W - 40, h, f"rounded=1;arcSize=8;absoluteArcSize=1;fillColor=#f8f9fa;strokeColor={LINE};align=left;verticalAlign=middle;spacingLeft=14;spacingRight=14;fontSize=14;fontColor={SOFT};")

    def legend(self, y):
        self.image("bigquery", 20, y, 20)
        self.text("Colour icon: a Google service", 46, y - 2, 220, 24, 13, SOFT)
        self.image("terminal", 270, y, 20)
        self.text("Grey icon: everything else", 296, y - 2, 220, 24, 13, SOFT)


def chain():
    day = json.loads((ROOT / "demo" / "src" / "replay.json").read_text())
    rows, flights, changed = day["rows"], day["flights"], day["changed"]["100"]
    place = lambda f: f"{day['airports'][f[1]][0]} to {day['airports'][f[2]][0]}"  # noqa: E731
    p = Page("chain", "Delay chain", "One late aircraft delays the next flight", "Two Boeing 757-200 aircraft at Minneapolis on July 10, 2026. All times are Eastern.", 640)
    at = lambda m: 215 + (m - 720) / 1080 * 955  # noqa: E731
    for h in range(720, 1801, 120):
        p.line(at(h), 108, at(h), 560, LINE, arrow=0, width=1)
        p.text(f"{(h - 240) // 60 % 12 or 12} {'AM' if (h - 240) % 1440 < 720 else 'PM'}", at(h) - 40, 82, 80, 22, 13, SOFT, "center")
    first = set(rows["000"][0][1:])

    def lane(tail, ids, y, after):
        p.card("flight", tail, "Boeing 757-200", 32, y, 165, 52, size=26)
        for i in ids:
            f = flights[i]
            a, b = (changed.get(str(i)) if after else None) or f[5]
            late, color = round(a - f[3]), BLUE if i in first else SOFT
            p.cell(f"<b>{place(f)}</b>", at(a), y + 2, at(b) - at(a), 32, f"rounded=1;arcSize=6;absoluteArcSize=1;fillColor={PALE[color]};strokeColor={color};fontSize=13;fontColor={INK};")
            if late >= 15:
                p.pill(f"{late} min late", at(a), y + 38, 96, RED if late > 15 else GREEN)
            elif i in first:
                p.pill(f"{late} min late", at(a), y + 38, 96, GREEN)
    for y, head, key, color in ((112, "What happened", "000", RED), (342, "With one swap (simulated)", "100", GREEN)):
        p.cell("", 20, y, W - 40, 212, f"rounded=1;arcSize=10;absoluteArcSize=1;fillColor=none;strokeColor={color};strokeWidth=1.4;")
        p.text(f"<b>{head}</b>", 32, y + 6, 300, 24, 15, color)
        lane(day["tails"][0], rows[key][0], y + 42, key == "100")
        lane(day["tails"][1], rows[key][1], y + 130, key == "100")
    p.note("The Los Angeles flight was due at 10:20 AM, but its aircraft landed from Boston at 11:22 AM. After the swap, the aircraft that stood ready takes the three blue flights.", 576)


def system():
    p = Page("system", "System", "System architecture: what ran, and where", "The study ran on one computer. The app ran once on Google Cloud, was checked and was then deleted.", 830)
    p.zone("Public data", 20, 220, 215, 300, mark="public")
    p.zone("Local computer", 265, 82, 625, 298, mark="laptop_mac")
    p.zone("Google AI", 920, 82, 260, 118, BLUE)
    p.zone("Public web", 920, 220, 260, 160, mark="public")
    p.zone("Google Cloud project, built with Terraform", 265, 500, 915, 270, BLUE, indent=116)
    src = [p.card(m, t, s, 32, 256 + k * 64, 191, 56, size=26) for k, (m, t, s) in enumerate((("flight", "BTS", "flight records"), ("badge", "FAA registry", "aircraft types"), ("thunderstorm", "Iowa Mesonet", "airport weather"), ("cloud", "Open-Meteo", "outlook weather")))]
    plan = p.card("rule", "Planners", "rule, OR Tools, agent", 487, 120, 190)
    gem = p.card("ai", "Gemini API", "development days only", 935, 118, 230)
    duck = p.card("database", "DuckDB", "aircraft chains", 280, 280, 175)
    sim = p.card("play_circle", "Replay", "view and simulator", 487, 280, 190)
    save = p.card("folder", "Saved results", "plans and reports", 709, 280, 168)
    web = p.card("web", "Vercel", "demo, stored results", 935, 256, 230, 52, size=26)
    p.card("auto_stories", "GitHub Pages", "story and film", 935, 318, 230, 52, size=26)
    user = p.card("person", "Controller", "uses the replay app", 935, 410, 230, 60)
    for k, s in enumerate(src):
        p.link(s, duck, en=(0, .5), points=((250, 284 + k * 64), (250, 315)))
    p.link(plan, gem, "four tools", both=1)
    p.link(plan, sim, "swaps", B, T, both=1)
    p.link(duck, sim)
    p.link(sim, save)
    p.link(save, web, en=(0, .5), points=((906, 315), (906, 282)))
    store = p.card("storage", "Cloud Storage", "table files", 280, 550, 175)
    big = p.card("bigquery", "BigQuery", "three tables", 487, 550, 190)
    run = p.card("run", "Cloud Run", "replay app", 709, 550, 168)
    iap = p.card("iap", "Identity Aware Proxy", "login", 935, 550, 230)
    p.card("logging", "Cloud Logging", "app and build logs", 280, 680, 175)
    job = p.card("run", "Cloud Run job", "checks the totals", 487, 680, 190)
    reg = p.card("registry", "Artifact Registry", "image", 709, 680, 175)
    build = p.card("build", "Cloud Build", "builds the image", 935, 680, 230)
    p.link(duck, store, "upload", B, T)
    p.link(store, big, "load")
    p.link(big, run, "")
    p.link(save, run, "in the image", B, T)
    p.link(user, iap, "sign in: refused", B, T, RED, 1)
    p.link(iap, run, ex=L, en=R)
    p.link(job, big, "check", T, B)
    p.link(build, reg, ex=L, en=R)
    p.link(reg, run, "deploy", (.48, 0), B)
    p.legend(792)


def data_flow():
    n = json.loads((ROOT / "reports" / "business_case.json").read_text())
    total = lambda k: f"{n[k]['flown_flights'] + n[k]['cancelled_flights']:,}"  # noqa: E731
    p = Page("data-flow", "Data flow", "Data flow: from public records to a measured result", "Each column is one stage. Each hour of a replay repeats the third stage.", 735)
    for k, (t, m) in enumerate((("1. Public sources", "download"), ("2. Prepared tables", "database"), ("3. Replay", "play_circle"), ("4. Results", "insights"))):
        p.zone(t, 20 + k * 298, 82, 266, 420, mark=m)
    c = lambda k, r, m, t, s: p.card(m, t, s, 32 + k * 298, 124 + r * 94, 242, 74)  # noqa: E731
    a = [c(0, 0, "flight", "BTS flight records", f"{total('all_reporting_airlines')} flights"), c(0, 1, "badge", "FAA aircraft registry", "tail number to model"), c(0, 2, "cloud", "Airport forecasts", "with their issue times"), c(0, 3, "thunderstorm", "Observed weather", "three hubs")]
    b = [c(1, 0, "schedule", "Flights in UTC", f"{total('DL')} are Delta"), c(1, 1, "airplane_ticket", "Aircraft types", "5,930 tail numbers"), c(1, 2, "visibility", "Visible forecasts", "from the issue time"), c(1, 3, "calendar_month", "Day list", "34 storm, 33 normal")]
    d = [c(2, 0, "flight_takeoff", "Aircraft chains", "each aircraft's day"), c(2, 1, "visibility_off", "View at one hour", "later facts are hidden"), c(2, 2, "swap_horiz", "Planner", "rule, optimizer or agent"), c(2, 3, "calculate", "Simulator", "with and without swaps")]
    e = [c(3, 2, "save", "Saved agent plans", "10 development days"), c(3, 3, "fact_check", "Reports", "JSON, CSV and text")]
    for x, y in zip(a, b):
        p.link(x, y)
    p.link(b[0], d[0])
    p.link(b[1], d[0], en=(0, .8), points=((598, 255), (598, 183)))
    p.link(b[2], d[1], points=((608, 349), (608, 255)))
    p.link(b[3], d[3])
    for x, y in zip(d, d[1:]):
        p.link(x, y, ex=B, en=T)
    p.link(d[2], e[0])
    p.link(d[3], e[1])
    p.zone("Google Cloud copy, deleted after the check", 20, 540, 862, 130, BLUE, indent=146)
    s = p.card("storage", "Cloud Storage", "three table files", 32, 580, 242, 74)
    q = p.card("bigquery", "BigQuery", "flights, types, forecasts", 330, 580, 242, 74)
    r = p.card("run", "Cloud Run", "check job and app", 628, 580, 242, 74)
    p.link(b[3], s, "upload", (.2, 1), T, points=((378, 520), (153, 520)))
    p.link(s, q)
    p.link(q, r)
    web = p.card("web", "Demo, story and film", "one stored day", 926, 580, 242, 74)
    p.link(e[1], web, "", B, T)
    p.legend(700)
    p.text("Observed weather only sorts the days. No planner sees it.", 640, 698, 540, 24, 13, SOFT, "right")


def lifecycle():
    p = Page("data-lifecycle", "Data lifecycle", "Data lifecycle: how the data is handled and controlled", "Every stage has a control that a reader can open in the repository.", 612)
    steps = (("download", "Collect", "Download public files and record the SHA 256 of each one.", "reports/checksums.json"), ("fact_check", "Check", "Compare row counts and trace five aircraft days to raw rows.", "reports/gate0.md"),
             ("cleaning_services", "Clean", "Convert times to UTC. Never store owner names or addresses.", "ingest.py"), ("database", "Store", "Keep raw files on one computer, outside Git.", ".gitignore"),
             ("visibility_off", "Reveal", "Show each fact only after its own time.", "view.py and a leakage test"), ("play_circle", "Use", "Plan, check and simulate. Replay each plan from its file.", "reports/plans"),
             ("public", "Publish", "Publish totals and one stored day, and no raw file.", "demo/src/replay.json"), ("delete", "Remove", "Delete all 33 Google Cloud resources and their tables.", "reports/gate6.md"))
    before = None
    for k, (mark, title, body, control) in enumerate(steps):
        col = k if k < 4 else 7 - k
        x, y, color = 20 + col * 298, 90 + (k // 4) * 235, BLUE
        i = p.cell("", x, y, 266, 190, "rounded=1;arcSize=10;absoluteArcSize=1;fillColor=#ffffff;strokeColor=#bdc1c6;strokeWidth=1.3;")
        p.cell("", x, y, 266, 52, f"rounded=1;arcSize=10;absoluteArcSize=1;fillColor={PALE[color]};strokeColor=#bdc1c6;strokeWidth=1.3;")
        p.image(mark, x + 14, y + 11, 30, color)
        p.text(f"<b>{title}</b>", x + 54, y + 10, 150, 32, 17)
        p.badge(k + 1, x + 230, y + 15)
        p.text(body, x + 14, y + 60, 240, 72, 14, INK, valign="top")
        p.image("lock", x + 14, y + 151, 20, GREEN)
        p.text(control, x + 40, y + 148, 220, 26, 13, GREEN)
        if before:
            p.link(before, i, "", *((R, L) if k < 4 else (B, T) if k == 4 else (L, R)))
        before = i
    for k, mark in enumerate(("storage", "bigquery", "run")):
        p.image(mark, 34 + k * 38, 436, 28)
    p.note("Anyone can download the same public files again and compare the checksums. Google Cloud held a copy of three tables between steps 6 and 8.", 550)


def decision():
    p = Page("decision", "Decision flow", "Decision flow: who decides at each step", "Code calculates and checks. The model proposes. A person approves.", 660)
    for k, (mark, name, sub, color) in enumerate((("code", "Python code", "facts and rules", SOFT), ("ai", "Gemini", "proposes only", BLUE), ("person", "Controller", "has the last word", AMBER))):
        y = 84 + k * 164
        p.cell("", 20, y, W - 40, 152, f"rounded=1;arcSize=10;absoluteArcSize=1;fillColor={PALE[color] if k else '#f8f9fa'};strokeColor={color if k else LINE};strokeWidth=1.2;")
        p.image(mark, 36, y + 40, 36, color)
        p.text(f"<b>{name}</b><br><font color='{SOFT}' style='font-size:13px'>{sub}</font>", 32, y + 82, 130, 44, 15)
    hide = p.card("visibility_off", "Hide the future", "after this hour", 175, 125, 185)
    ask = p.card("agents", "Propose swaps", "from a checked list", 280, 289, 195)
    legal = p.cell("<b>Same type,<br>airport and<br>30 minutes?</b>", 505, 100, 160, 120, f"rhombus;fillColor=#ffffff;strokeColor={INK};strokeWidth=1.3;fontSize=13;fontColor={INK};")
    sim = p.card("calculate", "Simulate", "delay minutes", 715, 125, 160)
    ok = p.card("thumb_up", "Approve or reject", "each swap", 780, 453, 195, color=AMBER)
    go = p.card("flight_takeoff", "Apply, move clock", "then compare", 970, 125, 200)
    p.link(hide, ask, "", (.75, 1), (.173, 0))
    p.link(ask, legal, "", R, B)
    p.link(legal, ask, "No: reject", L, (.6, 0), RED)
    p.link(legal, sim, "Yes", color=GREEN)
    p.link(sim, ok, "", (.75, 1), (.282, 0))
    p.link(ok, go, "approved", R, B)
    p.note("In the scored tests, code approved every legal swap so that the test could be repeated. In the replay app, a person approves each swap.", 590)


def sequence(p, people, xs, bottom):
    for (mark, name, color), x in zip(people, xs):
        p.line(x, 142, x, bottom, "#9aa0a6", 1, 0, 1.2)
        p.card(mark, name, "", x - 92, 82, 184, 60, color, size=30)


def message(p, xs, step, a, b, y, value, back=0, ground="#ffffff"):
    x1, x2 = xs[a], xs[b]
    p.line(x1, y, x2, y, BLUE if not back else SOFT, back)
    left = min(x1, x2)
    p.badge(step, left + 8, y - 25, BLUE if not back else SOFT, 20)
    p.cell(value, left + 33, y - 26, 420, 22, f"text;align=left;verticalAlign=middle;fontSize=14;fontColor={INK};labelBackgroundColor={ground};")


def agent_sequence():
    p = Page("agent-sequence", "Agent sequence", "Sequence: how the agent plans one hour", "Solid lines are requests. Dashed lines are answers.", 910)
    xs = [112, 356, 600, 844, 1088]
    p.cell("", 32, 398, 1136, 192, f"rounded=1;arcSize=8;absoluteArcSize=1;fillColor={PALE[BLUE]};strokeColor={BLUE};dashed=1;")
    sequence(p, [("play_circle", "Replay code", SOFT), ("smart_toy", "Agent code", SOFT), ("ai", "Gemini API", BLUE), ("rule", "Swap rules and predictions", SOFT), ("save", "Saved plan", SOFT)], xs, 830)
    m = lambda *a, **k: message(p, xs, *a, **k)  # noqa: E731
    m(1, 0, 1, 185, "facts known at this hour")
    m(2, 1, 3, 228, "find legal swaps and predict each saving")
    m(3, 3, 1, 270, "list of legal swaps", back=1)
    p.cell("If there is no legal swap, the hour ends here and no model is called. This happened in 15 of 150 decisions.", 264, 288, 904, 36, f"rounded=1;arcSize=8;absoluteArcSize=1;fillColor={PALE[AMBER]};strokeColor={AMBER};fontSize=14;fontColor={INK};")
    m(4, 1, 2, 376, "instructions, four tools")
    p.cell("<b>Repeats</b><br>6 steps at most<br>for each hour", 44, 408, 180, 66, f"text;align=left;verticalAlign=middle;fontSize=14;fontColor={BLUE};labelBackgroundColor={PALE[BLUE]};")
    m(5, 2, 1, 440, "asks for a tool", ground=PALE[BLUE])
    m(6, 1, 3, 484, "get_state, list_swaps or test_plan", ground=PALE[BLUE])
    m(7, 3, 1, 526, "numbers calculated by code", back=1, ground=PALE[BLUE])
    m(8, 1, 2, 568, "tool result", back=1, ground=PALE[BLUE])
    m(9, 2, 1, 634, "submit_plan, reasons")
    p.card("fact_check", "Check the plan", "ids, limits and every number in a reason", 250, 650, 330, 56, size=26)
    m(10, 1, 0, 742, "proposed swaps")
    m(11, 0, 3, 782, "apply each swap that is still legal")
    m(12, 1, 4, 822, "save the plan with its reasons, steps and cost")
    p.note("The score comes later, from replaying the saved plan. No model is called then, so the result is always the same.", 850)


def approval_sequence():
    p = Page("approval-sequence", "Approval sequence", "Sequence: a controller approves one swap in the replay app", "Solid lines are requests. Dashed lines are answers.", 880)
    xs = [112, 356, 600, 844, 1088]
    sequence(p, [("person", "Controller", AMBER), ("web", "App page", SOFT), ("run", "Cloud Run app", BLUE), ("bigquery", "BigQuery", BLUE), ("play_circle", "Replay and simulator", SOFT)], xs, 790)
    steps = ((0, 1, "chooses day and hour", 0), (1, 2, "asks for the replay", 0), (2, 3, "loads one day, once", 0), (3, 2, "flights, types, forecasts", 1), (2, 4, "replays the saved plan up to this hour", 0), (4, 2, "state and proposed swaps", 1), (2, 1, "facts and proposals", 1), (1, 0, "shows swap and limits", 1),
             (0, 1, "approves one swap", 0), (1, 2, "sends approved swaps", 0), (2, 4, "checks the swap again and simulates the day", 0), (4, 2, "delay with and without it", 1), (2, 1, "new totals", 1), (1, 0, "shows the effect", 1))
    for k, (a, b, value, back) in enumerate(steps):
        message(p, xs, k + 1, a, b, 185 + k * 43 + (18 if k > 7 else 0), value, back)
    p.note("On Google Cloud, an automated job ran this code, but Google's login refused the owner, so no person used it there. The approval steps were used on the local computer, where the same app reads DuckDB in place of BigQuery. The public demo has no server.", 805, 58)


def simulator():
    p = Page("simulator", "Simulator", "Simulator: how one flight gets its delay", "The same steps run for every flight, in time order, with and without the swaps.", 590)
    a = [p.card(m, t, s, 20, 92 + k * 100, 280, 76, c) for k, (m, t, s, c) in enumerate((("schedule", "Scheduled departure", "from the federal record", SOFT), ("flight_land", "Aircraft is ready", "last arrival plus turnaround", SOFT), ("swap_horiz", "Swap notice", "decision plus 30 minutes", BLUE)))]
    m = p.card("timer", "Take the latest", "of the three times", 370, 192, 200, 76)
    own = p.card("thunderstorm", "Add its own delay", "weather, traffic, crew", 640, 192, 215, 76)
    out = p.card("flight_takeoff", "Departure", "simulated time", 940, 192, 220, 76, GREEN)
    fly = p.card("flight", "Add flight time", "from the federal record", 940, 330, 220, 76)
    land = p.card("flight_land", "Arrival", "late minutes are counted", 640, 330, 215, 76, GREEN)
    p.link(a[0], m, en=(0, .2))
    p.link(a[1], m)
    p.link(a[2], m, en=(0, .8))
    p.link(m, own)
    p.link(own, out)
    p.link(out, fly, "", B, T)
    p.link(fly, land, "", L, R)
    p.link(land, a[1], "sets when the same aircraft is ready again", B, (0, .5), BLUE, 1, points=((747, 434), (6, 434), (6, 230)))
    for x, mark, text, color in ((20, "swap_horiz", "<b>What a swap changes.</b> It changes only the aircraft, and so only the time when it is ready. The flight keeps its own delay and flight time.", BLUE), (610, "balance", "<b>Measured error on storm days.</b> When an aircraft arrives too late for its next flight, the median error is 7.2 minutes and the mean is 20.4.", AMBER)):
        p.cell(text, x, 460, 570, 92, f"rounded=1;arcSize=8;absoluteArcSize=1;fillColor={PALE[color]};strokeColor={color};align=left;verticalAlign=middle;spacingLeft=58;spacingRight=12;fontSize=14;fontColor={INK};")
        p.image(mark, x + 14, 490, 32, color)


def evaluation():
    p = Page("evaluation", "Evaluation design", "Evaluation design: how the test stays honest", "The days and the metrics were fixed in a commit before the final test.", 622)
    days = p.card("calendar_month", "122 days", "June to September", 20, 262, 195, 80)
    rule = p.card("rule", "Weather rule", "written before any delay was compared", 265, 262, 225, 80)
    kinds = [p.card(m, t, s, 545, y, 250, 80, c) for m, t, s, y, c in (("sunny", "33 normal days", "measure the simulator", 110, SOFT), ("thunderstorm", "34 storm days", "random order, fixed seed", 262, BLUE), ("tune", "55 other days", "set the simulator", 414, SOFT))]
    parts = [p.card(m, t, s, 880, y, 300, 84, c) for m, t, s, y, c in (("science", "10 development days", "all methods and the agent, changes allowed", 140, BLUE), ("lock", "20 held out days", "scored once, the code refuses a second run", 260, GREEN), ("tune", "4 spare days", "also set the simulator", 380, SOFT))]
    p.link(days, rule)
    for k in kinds:
        p.link(rule, k)
    for k in parts:
        p.link(kinds[1], k)
    p.note("Every method gets the same facts, forecasts and limits: one decision an hour, at most 5 swaps an hour and at most 2 swaps a day for each aircraft. The agent did not run on the held out days, because the model budget was closed.", 540, 64)


def delivery():
    p = Page("delivery", "Delivery", "Delivery: how each part was built, approved and released", "One gate at a time. Nothing was deployed, published or pushed without approval.", 640)
    spec = p.card("description", "Specification", "gates and metrics", 20, 230, 200, 76)
    build = p.card("smart_toy", "Claude Code", "builds one gate", 285, 230, 200, 76)
    tests = p.card("checklist", "Tests and report", "with the failures", 285, 370, 200, 76)
    go = p.card("person", "Manisha Shah", "approves: GO", 550, 230, 200, 76, AMBER, PALE[AMBER])
    p.zone("Google Cloud, later deleted", 830, 84, 350, 218, BLUE)
    img = p.card("build", "Cloud Build", "tests and image", 845, 122, 320, 74)
    app = p.card("run", "Cloud Run and BigQuery", "deployed with Terraform", 845, 214, 320, 74)
    p.zone("Public web", 830, 326, 350, 218, mark="public")
    git = p.card("code", "GitHub", "code, tests and story page", 845, 364, 320, 74)
    demo = p.card("web", "Vercel", "demo with stored results", 845, 456, 320, 74)
    film = p.card("movie", "Film", "Blender, Higgsfield, ElevenLabs", 550, 456, 200, 76)
    p.link(spec, build, "reads")
    p.link(build, tests, "", B, T)
    p.link(tests, go, "report", R, (.5, 1))
    p.link(go, build, "not yet: fix", T, T, RED, 1, points=((650, 190), (385, 190)))
    p.link(go, img, "", points=((790, 268), (790, 159)))
    p.link(img, app, "", B, T)
    p.link(go, git, "", points=((790, 268), (790, 401)))
    p.link(go, demo, "", points=((790, 268), (790, 493)))
    p.link(film, git, "", (1, .3), (0, .75), points=((770, 479), (770, 419)))
    p.note("API keys stayed on the local computer. Raw data, keys and account numbers were never committed.", 570)


def main():
    for page in (chain, system, data_flow, lifecycle, decision, agent_sequence, approval_sequence, simulator, evaluation, delivery):
        page()
    out = HERE / "replay.drawio"
    E.ElementTree(file).write(out, encoding="unicode")
    (ROOT / "docs" / "diagrams").mkdir(parents=True, exist_ok=True)
    for k, name in enumerate(names, 1):
        for kind, folder, extra in (("svg", ROOT / "site" / "media", []), ("png", ROOT / "docs" / "diagrams", ["-s", "2"])):
            subprocess.run(["drawio", "-x", "-f", kind, "--theme", "light", "--embed-svg-fonts", "false", "-p", str(k), *extra, "-o", str(folder / f"{name}.{kind}"), str(out)], check=True, capture_output=True)


if __name__ == "__main__":
    main()
