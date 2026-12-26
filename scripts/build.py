"""Draws the profile graphics and writes README.md. Standard library only.

  python scripts/build.py           redraw everything from the text below
  python scripts/build.py --fetch   read the contribution calendar first
"""
import base64
import json
import math
import re
import sys
import urllib.request
from datetime import date, timedelta
from html import escape
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
USER = "moazam-attiq"
SITE = "https://moazam-portfolio.vercel.app"

# ---------------------------------------------------------------- your content

ROLE = "Backend developer at Adroid IT Solutions"
INTRO = ("I build the servers behind web and mobile products: schema, APIs, "
         "sign-in, payments and deployment. Mostly NestJS, Node.js and PostgreSQL.")

FACTS = [("5+", "product backends owned, from schema to deployment"),
         ("35", "plugins in create-mosaik, my npm CLI"),
         ("3.79", "CGPA of 4.00, GIFT University")]

# key, title, description, built with, link
PROJECTS = [
    ("handoff", "HandOff", "Fans at a venue order food from their seat. I built the server behind it, "
     "plus the vendor and admin portals.",
     "NestJS, PostgreSQL, React, Stripe", f"{SITE}/projects/handoff"),
    ("getamurshid", "GetAMurshid", "Paid questions and calls with mentors. I own scheduling and mentor earnings.",
     "Node.js, MongoDB, Stripe", f"{SITE}/projects/getamurshid"),
    ("mosaik", "create-mosaik", "An npm CLI that sets up React, Express and NestJS projects with plugins that fit.",
     "TypeScript, Node.js, npm", "https://www.npmjs.com/package/create-mosaik"),
    ("solariq", "SolarIQ", "Solar monitoring on web and mobile. I led a team of four and built the backend.",
     "Express, MongoDB, React Native", f"{SITE}/projects/solariq"),
    ("primax", "Primax Portal", "A CRM that moves each lead through six roles. Used by a team of 30 to 50.",
     "Laravel, MariaDB", f"{SITE}/projects/primax-portal"),
    ("inventory", "555 Inventory", "Stock, ledgers, payments and staff costs for one business, in one place.",
     "NestJS, PostgreSQL, React", f"{SITE}/projects/555-inventory-system"),
    ("raqam", "Raqam", "My own finance tracker: accounts, budgets, recurring payments and CSV import.",
     "ASP.NET Core, PostgreSQL, React", f"https://github.com/{USER}/Raqam"),
]

TOOLS = [
    ("Backend", [("typescript", "TypeScript"), ("nestjs", "NestJS"), ("nodedotjs", "Node.js"),
                 ("express", "Express"), ("jsonwebtokens", "JWT")]),
    ("Data", [("postgresql", "PostgreSQL"), ("mysql", "MySQL"), ("mongodb", "MongoDB"),
              ("prisma", "Prisma"), ("drizzle", "Drizzle"), ("mongoose", "Mongoose")]),
    ("Services", [("stripe", "Stripe"), ("firebase", "Firebase"), ("sendgrid", "SendGrid"),
                  ("twilio", "Twilio"), ("cloudinary", "Cloudinary"), ("amazons3", "Amazon S3")]),
    ("Deployment", [("docker", "Docker"), ("nginx", "Nginx"), ("pm2", "PM2"),
                    ("almalinux", "AlmaLinux"), ("githubactions", "GitHub Actions")]),
    ("Interfaces", [("react", "React"), ("react", "React Native"), ("tailwindcss", "Tailwind")]),
]

EXPERIENCE = [
    ("Jan 2026 to now", "Backend developer, Adroid IT Solutions",
     "I own the backend of five-plus products, from schema to deployment."),
    ("Oct to Dec 2025", "Software engineering intern, Adroid IT Solutions",
     "Full-stack work. Moved into a full-time backend role after three months."),
    ("Jan 2023 to now", "Freelance software developer",
     "Three clients so far, including an inventory system and a CRM."),
    ("Aug 2026", "BS Software Engineering, GIFT University",
     "Graduated with a CGPA of 3.79 out of 4.00."),
]

EMAIL = "moazam498.mam@gmail.com"
LINKS = [("portfolio", "Portfolio", SITE),
         ("resume", "Résumé", f"{SITE}/Moazam-Attiq-Resume.pdf"),
         ("linkedin", "LinkedIn", "https://www.linkedin.com/in/moazam-attiq"),
         ("github", "Work GitHub", "https://github.com/moazam-adroid"),
         ("instagram", "Instagram", "https://www.instagram.com/the_moazam14/"),
         ("facebook", "Facebook", "https://www.facebook.com/the.moazam14")]

# --------------------------------------------------------------------- drawing

MAROON, GREEN, SKY, ORANGE = "#702637", "#376848", "#91bedf", "#e58b4c"
INK, CONCRETE, WHITE = "#22201f", "#d6d8d7", "#f4f5f4"
THEMES = {
    "light": dict(panel=CONCRETE, text=INK, soft="#4b4947", page=INK, empty="#c3c6c5", line="#bcbfbe",
                  levels=["#9dbfa9", "#6b9a7c", "#376848", "#1d4029"], maroon=MAROON, green=GREEN, seat=INK),
    "dark": dict(panel="#22201f", text=WHITE, soft="#bdbfbe", page=CONCRETE, empty="#353231", line="#3d3a38",
                 levels=["#376848", "#4f9068", "#7fc098", "#c0ecce"], maroon="#94364b", green="#437f58", seat=CONCRETE),
}
GLYPHS = json.loads((HERE / "glyphs.json").read_text("utf-8"))
ICONS = json.loads((HERE / "icons.json").read_text("utf-8"))


def width(s, font, size):
    f = GLYPHS[font]
    w = sum(f["glyphs"][c][0] for c in s) + sum(f["kern"].get(a + b, 0) for a, b in zip(s, s[1:]))
    return w * size / f["upm"]


def wrap(s, font, size, limit):
    lines = [""]
    for word in s.split():
        trial = (lines[-1] + " " + word).strip()
        if width(trial, font, size) <= limit or not lines[-1]:
            lines[-1] = trial
        else:
            lines.append(word)
    return lines


class Svg:
    def __init__(self, w, h, theme):
        self.w, self.h, self.t = w, h, THEMES[theme]
        self.body, self.defs, self.css = [], {}, []

    def add(self, s):
        self.body.append(s)

    def text(self, x, y, s, font, size, fill, anchor="start"):
        f, scale = GLYPHS[font], size / GLYPHS[font]["upm"]
        w = width(s, font, size)
        x -= {"start": 0, "middle": .5, "end": 1}[anchor] * w
        if x < 0 or x + w > self.w - 8:
            print(f"warning: too wide, shorten it: {s!r}")
        out, pen = [], 0
        for i, c in enumerate(s):
            adv, d = f["glyphs"][c]
            if d:
                key = f"{font[0]}{ord(c)}"
                self.defs[key] = f'<path id="{key}" d="{d}"/>'
                out.append(f'<use href="#{key}" x="{pen}"/>')
            pen += adv + f["kern"].get(s[i:i + 2], 0)
        self.add(f'<g fill="{fill}" transform="translate({x:.1f} {y:.1f}) scale({scale:.5f})">{"".join(out)}</g>')

    def para(self, x, y, s, font, size, fill, limit, lead=1.42):
        for line in wrap(s, font, size, limit):
            self.text(x, y, line, font, size, fill)
            y += size * lead
        return y

    def seat(self, x, y, size, rot=0, fill=None, cls="", style=""):
        """The seat mark from the portfolio: rounded back, square front. x, y is its centre."""
        self.defs["seat"] = ('<path id="seat" d="M-5 4.4V-.8Q-5-5-.8-5H.8Q5-5 5-.8V4.4Q5 5 4.4 5H-4.4Q-5 5-5 4.4Z"/>')
        attrs = (f' fill="{fill}"' if fill else "") + (f' class="{cls}"' if cls else "") + (f' style="{style}"' if style else "")
        turn = f" rotate({rot:.1f})" if rot else ""
        self.add(f'<use href="#seat" transform="translate({x:.1f} {y:.1f}){turn} scale({size / 10:.3f})"{attrs}/>')

    def panel(self, fill, x=0, y=0, w=None, h=None, r=26):
        w, h = w or self.w, h or self.h
        self.add(f'<path fill="{fill}" d="{block(x, y, w, h, r)}"/>')

    def icon(self, name, x, y, size, fill):
        self.add(f'<path fill="{fill}" transform="translate({x:.1f} {y:.1f}) scale({size / 24:.4f})" d="{ICONS[name]["d"]}"/>')

    def save(self, name, theme):
        css = "".join(self.css)
        if css:
            css += "@media (prefers-reduced-motion:reduce){*{animation:none!important}}"
        out = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {self.w:g} {self.h}" width="{self.w:g}" height="{self.h}">'
               + (f"<style>{css}</style>" if css else "")
               + f'<defs>{"".join(self.defs.values())}</defs>{"".join(self.body)}</svg>\n')
        folder = ROOT / "assets" / theme
        folder.mkdir(parents=True, exist_ok=True)
        (folder / f"{name}.svg").write_text(out, "utf-8")


def block(x, y, w, h, r):
    """Panels share the seat outline: rounded on top, square at the bottom."""
    b = 4
    return (f"M{x} {y + r}Q{x} {y} {x + r} {y}H{x + w - r}Q{x + w} {y} {x + w} {y + r}V{y + h - b}"
            f"Q{x + w} {y + h} {x + w - b} {y + h}H{x + b}Q{x} {y + h} {x} {y + h - b}Z")


def cell(i, n, gap):
    """Column i of n: (image width, panel x, panel width). Images sit flush, so the gutter is drawn inside."""
    return 840 / n, i * gap / n, (840 - (n - 1) * gap) / n


def hero(theme):
    s = Svg(840, 430, theme)
    t = s.t
    s.defs["clip"] = f'<clipPath id="clip"><path d="{block(0, 0, 840, 430, 26)}"/></clipPath>'
    s.panel(t["panel"])
    s.add('<g clip-path="url(#clip)">')
    cx, cy, step = 668, 236, 27
    colours = [(-150, -98, SKY), (-92, -34, t["maroon"]), (-28, 28, t["green"]), (34, 92, t["maroon"]), (98, 150, SKY)]
    route = []
    for row in range(7):
        radius = 158 + row * step
        for lo, hi, colour in colours:
            n = max(1, round(math.radians(hi - lo) * radius / step))
            for i in range(n):
                a = lo + (hi - lo) * (i + .5) / n
                x, y = cx + radius * math.cos(math.radians(a)), cy + radius * math.sin(math.radians(a))
                if x < 452 or not -14 < y < 446 or x > 856:
                    continue
                if x < 520 and 60 < y < 400:
                    continue
                s.seat(x, y, 19, a + 90, colour)
                if row == 1 and lo in (-150, -92) and 480 < x < 826 and y > 12:
                    route.append((a, x, y))
    # one order travels along the row, seat by seat
    route.sort()
    n = len(route)
    s.css.append(f"@keyframes hop{{0%,{100 / n:.2f}%{{opacity:1}}{100 / n + .01:.2f}%,100%{{opacity:0}}}}"
                 f".hop{{opacity:0;animation:hop {n * .34:.2f}s linear infinite}}")
    for i, (a, x, y) in enumerate(route):
        s.seat(x, y, 19, a + 90, ORANGE, "hop", f"animation-delay:{i * .34:.2f}s")
    s.add("</g>")
    # portrait in a seat-shaped frame
    px, py, pw, ph = cx - 102, cy - 116, 204, 232
    photo = base64.b64encode((HERE / "photo.jpg").read_bytes()).decode()
    s.defs["face"] = f'<clipPath id="face"><path d="{block(px, py, pw, ph, 78)}"/></clipPath>'
    s.add(f'<image href="data:image/jpeg;base64,{photo}" x="{px}" y="{py}" width="{pw}" height="{ph}" '
          'preserveAspectRatio="xMidYMid slice" clip-path="url(#face)"/>')
    s.text(40, 112, "Moazam", "display", 66, t["text"])
    s.text(40, 178, "Attiq", "display", 66, t["text"])
    s.text(40, 232, ROLE, "bold", 21, t["text"])
    s.para(40, 270, INTRO, "text", 20, t["soft"], 400)
    s.save("hero", theme)


NAV = [("work", "Work", "maroon"), ("toolkit", "Toolkit", SKY), ("experience", "Experience", "seat"),
       ("activity", "Activity", "green"), ("contact", "Contact", ORANGE)]


def headings(theme):
    t = THEMES[theme]
    for i, (key, label, colour) in enumerate(NAV):
        colour = t.get(colour, colour)
        cw, x, pw = cell(i, len(NAV), 10)
        s = Svg(cw, 52, theme)
        s.panel(t["panel"], x, 0, pw, 52, 16)
        size = 18
        w = 24 + width(label, "bold", size)
        s.seat(x + (pw - w) / 2 + 8, 26, 16, 0, colour)
        s.text(x + (pw - w) / 2 + 24, 32.5, label, "bold", size, t["text"])
        s.save(f"nav-{key}", theme)
        s = Svg(840, 64, theme)
        s.seat(15, 37, 26, 0, colour)
        s.text(42, 48, label, "display", 32, t["page"])
        s.save(f"title-{key}", theme)


def facts(theme):
    s = Svg(840, 128, theme)
    t = s.t
    for i, ((n, label), fill, ink) in enumerate(zip(FACTS, (MAROON, SKY, GREEN), (WHITE, INK, WHITE))):
        cw, off, pw = cell(i, 3, 14)
        x = i * cw + off
        s.panel(fill, x, 0, pw, 128, 26)
        s.text(x + 22, 76, n, "display", 42, ink)
        nx = x + 22 + width(n, "display", 42) + 16
        lines = wrap(label, "text", 16.5, x + pw - 14 - nx)
        y = 64 - (len(lines) - 1) * 10.5 + 5
        for line in lines:
            s.text(nx, y, line, "text", 16.5, ink)
            y += 21
    s.save("facts", theme)


# ---- project art: every picture is made of the same seats

def art_handoff(s, x, y, ink):
    s.css.append("@keyframes ride{0%,8%{transform:translate(0,0)}36%{transform:translate(0,-108px)}"
                 "62%{transform:translate(-108px,-108px)}68%,100%{transform:translate(-108px,-144px)}}"
                 "@keyframes land{0%,64%{opacity:0}68%,94%{opacity:1}100%{opacity:0}}"
                 ".ride{animation:ride 6s ease-in-out infinite}.land{opacity:0;animation:land 6s linear infinite}")
    for r in range(6):
        for c in range(9):
            if c == 6 or r == 2:
                continue
            s.seat(x + c * 36, y + r * 36, 25, 0, "#a34a5f" if r < 2 else "#8d3a4e")
    s.add('<g class="ride">')
    s.seat(x + 6 * 36, y + 5 * 36, 25, 0, ORANGE)
    s.add("</g>")
    s.add('<g class="land">')
    s.add(f'<rect x="{x + 28}" y="{y - 24}" width="160" height="34" rx="5" fill="{INK}"/>')
    s.text(x + 108, y - 1.5, "Row B, seat 4", "bold", 17, WHITE, "middle")
    s.add("</g>")


def art_getamurshid(s, x, y, ink):
    s.css.append("@keyframes book{0%,30%{fill:#5a8a6b}40%,100%{fill:#e58b4c}}.book{animation:book 5s ease-in-out infinite alternate}")
    taken = {(0, 1), (1, 0), (2, 2), (3, 0), (3, 1)}
    for c in range(5):
        for r in range(3):
            if (c, r) == (2, 1):
                s.seat(x + c * 24, y + r * 24, 18, 0, None, "book")
            else:
                s.seat(x + c * 24, y + r * 24, 18, 0, WHITE if (c, r) in taken else "#5a8a6b")


def art_mosaik(s, x, y, ink):
    s.css.append("@keyframes fit{0%,20%{transform:translate(26px,-22px)}45%,100%{transform:none}}"
                 ".fit{animation:fit 5s cubic-bezier(.3,1.3,.5,1) infinite alternate}")
    tiles = [(0, 0, 0, MAROON), (1, 0, 90, INK), (2, 0, 180, GREEN), (0, 1, 270, GREEN), (1, 1, 0, WHITE),
             (3, 1, 90, INK), (0, 2, 90, INK), (1, 2, 180, MAROON), (2, 2, 270, WHITE), (3, 2, 0, GREEN), (2, 1, 0, ORANGE)]
    for c, r, rot, fill in tiles:
        if fill == ORANGE:
            s.add('<g class="fit">')
        s.seat(x + c * 27, y + r * 27, 26, rot, fill)
        if fill == ORANGE:
            s.add("</g>")


def art_solariq(s, x, y, ink):
    y -= 6
    s.css.append("@keyframes sun{0%,100%{transform:rotate(-58deg)}50%{transform:rotate(58deg)}}"
                 f".sun{{transform-origin:{x + 50}px {y + 62}px;animation:sun 9s ease-in-out infinite}}")
    for i in range(9):
        a = math.radians(-160 + i * 17.5)
        s.seat(x + 50 + 56 * math.cos(a), y + 62 + 56 * math.sin(a), 11, math.degrees(a) + 90, s.t["line"])
    s.add('<g class="sun">')
    s.seat(x + 50, y + 6, 22, 0, ORANGE)
    s.add("</g>")
    for r in range(2):
        for c in range(4):
            s.seat(x + 11 + c * 26, y + 50 + r * 22, 19, 0, SKY)


def art_primax(s, x, y, ink):
    s.css.append("@keyframes lead{0%,6%{transform:none}14%,20%{transform:translateX(24px)}28%,34%{transform:translateX(48px)}"
                 "42%,48%{transform:translateX(72px)}56%,62%{transform:translateX(96px)}70%,94%{transform:translateX(120px)}100%{transform:translateX(120px)}}"
                 ".lead{animation:lead 7s ease-in-out infinite}")
    for c in range(6):
        s.seat(x + c * 24, y + 40, 19, 0, "#a34a5f")
    s.add('<g class="lead">')
    s.seat(x, y + 12, 19, 0, ORANGE)
    s.add("</g>")


def art_inventory(s, x, y, ink):
    s.css.append("@keyframes low{0%,55%{opacity:1}75%,100%{opacity:.25}}.low{animation:low 1.8s ease-in-out infinite alternate}")
    for c, n in enumerate((3, 2, 4, 1, 3)):
        for r in range(n):
            s.seat(x + c * 24, y + 64 - r * 21, 19, 0, ORANGE if n == 1 else INK, "low" if n == 1 else "")


def art_raqam(s, x, y, ink):
    s.css.append("@keyframes grow{0%{transform:scaleX(.55)}60%,100%{transform:none}}"
                 f".grow{{transform-origin:{x - 9}px 0;animation:grow 4s ease-in-out infinite alternate}}")
    for i, (w, fill) in enumerate(((112, WHITE), (78, ORANGE), (48, "#5a8a6b"))):
        s.add(f'<path class="grow" style="animation-delay:-{i * .7:.1f}s" fill="{fill}" d="{block(x - 9, y - 6 + i * 26, w, 18, 7)}"/>')


CARD = {"handoff": (MAROON, WHITE), "getamurshid": (GREEN, WHITE), "mosaik": (SKY, INK), "solariq": None,
        "primax": (MAROON, WHITE), "inventory": (SKY, INK), "raqam": (GREEN, WHITE)}


def projects(theme):
    t = THEMES[theme]
    for i, (key, title, about, stack, _) in enumerate(PROJECTS):
        fill, ink = CARD[key] or (t["panel"], t["text"])
        art = globals()["art_" + key]
        if key == "handoff":
            s = Svg(840, 290, theme)
            s.panel(fill)
            s.text(32, 72, title, "display", 44, ink)
            s.para(32, 116, about, "text", 20, ink, 400)
            s.text(32, 256, stack, "bold", 18, ink)
            art(s, 498, 64, ink)
        else:
            cw, x, pw = cell((i - 1) % 2, 2, 14)
            s = Svg(cw, 270, theme)
            s.panel(fill, x, 0, pw, 270)
            art(s, x + 38, 42, ink)
            s.text(x + 26, 154, title, "display", 26, ink)
            s.para(x + 26, 184, about, "text", 18, ink, pw - 48, 1.32)
            s.text(x + 26, 250, stack, "bold", 16, ink)
        s.save(f"work-{key}", theme)


def toolkit(theme):
    rows = len(TOOLS)
    s = Svg(840, 30 + rows * 96, theme)
    t = s.t
    s.panel(t["panel"])
    for r, (label, tools) in enumerate(TOOLS):
        y = 26 + r * 96
        s.text(32, y + 32, label, "display", 18, t["text"])
        for c, (icon, name) in enumerate(tools):
            x = 206 + c * 102
            s.add(f'<path fill="#fff" d="{block(x, y, 50, 50, 17)}"/>')
            s.icon(icon, x + 11, y + 12, 28, INK if icon == "drizzle" else ICONS[icon]["hex"])
            s.text(x, y + 70, name, "text", 15.5, t["text"])
    s.save("toolkit", theme)


def experience(theme):
    s = Svg(840, 32 + len(EXPERIENCE) * 88, theme)
    t = s.t
    s.panel(t["panel"])
    for i, (when, what, note) in enumerate(EXPERIENCE):
        y = 54 + i * 88
        s.seat(43, y - 6, 20, 0, (ORANGE, t["maroon"], SKY, t["green"])[i])
        s.text(68, y, when, "text", 18, t["soft"])
        s.text(238, y, what, "bold", 20, t["text"])
        s.text(238, y + 28, note, "text", 17.5, t["soft"])
    s.save("experience", theme)


def activity(theme):
    data = {date.fromisoformat(k): v for k, v in json.loads((HERE / "contributions.json").read_text()).items()}
    days = sorted(data)
    counts = [data[d][1] for d in days]
    run = best = 0
    for n in counts:
        run = run + 1 if n else 0
        best = max(best, run)
    # today may still be empty, so yesterday can carry the current run
    now = 0
    for n in (counts if counts[-1] else counts[:-1])[::-1]:
        if not n:
            break
        now += 1
    numbers = [(f"{sum(counts):,}", "contributions in a year"), (str(sum(1 for n in counts if n)), "active days"),
               (str(best), "days, longest streak"), (str(now), "days, current streak")]
    s = Svg(840, 330, theme)
    t = s.t
    s.panel(t["panel"])
    for i, (n, label) in enumerate(numbers):
        x = 32 + (0, 232, 400, 600)[i]
        s.text(x, 74, n, "display", 40, t["text"])
        s.text(x, 101, label, "text", 17, t["soft"])
    gx, gy, step, seat = 74, 162, 14, 11.2
    first = days[0] - timedelta(days=(days[0].weekday() + 1) % 7)
    for i, colour in enumerate(t["levels"], 1):
        s.css.append(f"@keyframes l{i}{{0%{{fill:{ORANGE}}}7%,100%{{fill:{colour}}}}}"
                     f".l{i}{{fill:{colour};animation:l{i} 11s linear infinite}}")
    months = [(col, d) for col in range(53) for d in [first + timedelta(days=7 * col)] if col == 0 or d.month != (d - timedelta(days=7)).month]
    if months[1][0] < 3:
        months.pop(0)
    for col, d in months:
        if col < 51:
            s.text(gx + col * step - 5, gy - 14, d.strftime("%b"), "text", 14.5, t["soft"])
    for d in days:
        col, row = divmod((d - first).days, 7)
        x, y = gx + col * step, gy + row * step
        level = data[d][0]
        s.seat(x, y, seat, 0, None if level else t["empty"], f"l{level}" if level else "",
               f"animation-delay:{col * .13:.2f}s" if level else "")
    for row, label in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        s.text(gx - 14, gy + row * step + 5, label, "text", 14.5, t["soft"], "end")
    ly = gy + 7 * step + 28
    s.text(32, ly + 5, "Every seat is a day. Orange is an order going out.", "text", 16, t["soft"])
    lx = 640
    s.text(lx, ly + 5, "Fewer", "text", 15, t["soft"])
    for i, colour in enumerate([t["empty"], *t["levels"]]):
        s.seat(lx + 54 + i * 16, ly, 12.5, 0, colour)
    s.text(lx + 54 + 5 * 16, ly + 5, "More", "text", 15, t["soft"])
    s.save("activity", theme)
    return numbers


def contact(theme):
    t = THEMES[theme]
    s = Svg(840, 150, theme)
    s.panel(ORANGE)
    s.text(32, 66, "Need a backend? Email me.", "display", 30, INK)
    s.text(32, 108, EMAIL, "bold", 23, INK)
    s.css.append("@keyframes sit{0%,12%{transform:translateY(-70px)}30%,100%{transform:none}}"
                 ".sit{animation:sit 4s cubic-bezier(.3,1.4,.5,1) infinite alternate}")
    for c in range(4):
        for r in range(2):
            if (c, r) == (2, 0):
                s.add('<g class="sit">')
                s.seat(676 + c * 36, 74 + r * 36, 28, 0, WHITE)
                s.add("</g>")
            else:
                s.seat(676 + c * 36, 74 + r * 36, 28, 0, INK)
    s.save("contact", theme)
    for i, (key, label, _) in enumerate(LINKS):
        cw, x, pw = cell(i % 3, 3, 14)
        s = Svg(cw, 62, theme)
        s.panel(t["panel"], x, 0, pw, 62, 18)
        if key in ICONS:
            s.icon(key, x + 22, 20, 22, t["text"])
        else:
            s.seat(x + 33, 31, 20, 0, t["maroon"] if key == "portfolio" else t["green"])
        s.text(x + 58, 38, label, "bold", 20, t["text"])
        s.save(f"link-{key}", theme)


# ------------------------------------------------------------------- calendar

class Calendar(HTMLParser):
    def __init__(self):
        super().__init__()
        self.cells, self.tips, self.tip = {}, {}, None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "td" and "data-date" in a:
            self.cells[a["id"]] = (a["data-date"], int(a["data-level"]))
        elif tag == "tool-tip":
            self.tip = a.get("for")

    def handle_data(self, text):
        if self.tip and text.strip():
            m = re.match(r"\s*([\d,]+) contribution", text)
            self.tips[self.tip] = int(m[1].replace(",", "")) if m else 0

    def handle_endtag(self, tag):
        if tag == "tool-tip":
            self.tip = None


def parse_calendar(html):
    c = Calendar()
    c.feed(html)
    return {day: [level, c.tips[key]] for key, (day, level) in sorted(c.cells.items(), key=lambda kv: kv[1])}


def fetch():
    req = urllib.request.Request(f"https://github.com/users/{USER}/contributions", headers={"User-Agent": USER})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = parse_calendar(r.read().decode())
    if len(data) < 360:
        sys.exit(f"Only {len(data)} days came back, so nothing was changed.")
    (HERE / "contributions.json").write_text(json.dumps(data, separators=(",", ":")))


# --------------------------------------------------------------------- README

def pic(name, alt, w="100%"):
    return (f'<picture><source media="(prefers-color-scheme: dark)" srcset="assets/dark/{name}.svg">'
            f'<img src="assets/light/{name}.svg" width="{w}" alt="{escape(alt)}"></picture>')


def link(url, inner):
    return f'<a href="{escape(url)}">{inner}</a>'


def readme(numbers):
    def title(key):
        return f'<a name="{key}"></a>\n\n' + pic(f"title-{key}", dict((k, l) for k, l, _ in NAV)[key])

    cards = [link(url, pic(f"work-{k}", f"{name}. {about} Built with {stack}.", "100%" if k == "handoff" else "50%"))
             for k, name, about, stack, url in PROJECTS]
    pairs = "\n\n".join(f"<p>{a}{b}</p>" for a, b in zip(cards[1::2], cards[2::2]))
    chips = [link(url, pic(f"link-{k}", label, "33.33%")) for k, label, url in LINKS]
    links = "\n\n".join(f"<p>{''.join(chips[i:i + 3])}</p>" for i in range(0, len(chips), 3))
    out = f"""<!-- Generated by scripts/build.py. Edit the text there, not here. -->

{link(SITE, pic("hero", f"Moazam Attiq. {ROLE}. {INTRO}"))}

<p>{"".join(link("#" + k, pic("nav-" + k, l, "20%")) for k, l, _ in NAV)}</p>

{pic("facts", "; ".join(f"{n} {label}" for n, label in FACTS))}

{title("work")}

{cards[0]}

{pairs}

Live now: [HandOff](https://fanhandoff.com) and [GetAMurshid](https://getamurshid.com).

<details>
<summary>More projects</summary>

- **[Lead-management platform]({SITE}/projects/lead-management-platform)**: access control by role and by record, Google and Apple sign-in, and Stripe payments. Client work under NDA.
- **[PayForge](https://github.com/{USER}/payforge)**: a sandbox for learning how payment systems work. NestJS, PostgreSQL and Redis. Early stage.
- **[LabLink]({SITE}/projects/lablink)**: a mobile app for at-home lab tests.
- **[MERN point of sale]({SITE}/projects/mern-point-of-sale)**: a grocery checkout system.

</details>

{title("toolkit")}

{pic("toolkit", ". ".join(f"{g}: {', '.join(n for _, n in ts)}" for g, ts in TOOLS))}

{title("experience")}

{pic("experience", " ".join(f"{a}: {b}. {c}" for a, b, c in EXPERIENCE))}

{title("activity")}

{pic("activity", "GitHub contribution calendar. " + "; ".join(f"{n} {l}" for n, l in numbers))}

{title("contact")}

{link("mailto:" + EMAIL, pic("contact", f"Need a backend? Email me at {EMAIL}"))}

{links}
"""
    (ROOT / "README.md").write_text(out, "utf-8")


if __name__ == "__main__":
    if "--fetch" in sys.argv:
        fetch()
    for theme in THEMES:
        for draw in (hero, headings, facts, projects, toolkit, experience, contact):
            draw(theme)
        numbers = activity(theme)
    readme(numbers)
