"""Opt-in "8-Bit Orbit" templates (`orbit_*`): a faithful port of the
8-bit-orbit design from beautiful-html-templates (zarazhangrui, MIT).

Geometry is NOT guessed: every number below was measured from the real HTML
rendered at 1920x1080 in a browser (getBoundingClientRect on every element,
with the real Tektur / Chakra Petch / Space Mono loaded), then re-derived here
as flow arithmetic (so other text lengths re-centre the way the CSS would).

Fonts: Tektur, Chakra Petch and Space Mono are NOT available in myViewBoard, and
the DSL only accepts fonts it has metrics for. Each role therefore uses a
substitute, drawn at a size that is *width-matched* to the original face (the
calibration constants come from measured line widths), so wraps and layout stay
the same as the HTML. See FONT_SETS for the choices.

Paragraphs are emitted one text box PER LINE at the CSS line-height (the
substitute faces have a tighter native line pitch than the HTML's 1.6-1.8).
Pass `compact: true` to get ordinary single wrapped boxes instead.

Not ported (HTML-only chrome / invisible at this fidelity): nav dots, slide
counter, key hint, scanlines (4% navy), film grain (3.5%), CRT vignette (navy
on navy), and all animation (stars twinkle, bars grow, numbers count up).
"""
import math
import random

from . import font_metrics as fm

# ------------------------------------------------------------- palette ------
VOID, NAVY = "#0A0E27", "#0F1B3D"
CYAN, PINK, YELLOW = "#5EDCF4", "#F0A6CA", "#F4D03F"
LAV, WHITE = "#E2D5F2", "#FFFFFF"

#: surface -> (background, grid colour, grid alpha, is_dark)
SURFACES = {
    "void":     (VOID, CYAN, 0.07, True),
    "pink":     (PINK, NAVY, 0.06, False),
    "cyan":     (CYAN, NAVY, 0.08, False),
    "lavender": (LAV, NAVY, 0.05, False),
}

#: Substitute faces (DSL-measurable families only). Windows-portable only for
#: the non-Segoe sets (Poppins/Inter/Montserrat/Noto Sans are not on Android).
FONT_SETS = {
    "poppins":    {"display": "Poppins", "body": "Inter", "mono": "Courier New"},
    "montserrat": {"display": "Montserrat", "body": "Noto Sans",
                   "mono": "Courier New"},
    "segoe":      {"display": "Segoe UI", "body": "Segoe UI",
                   "mono": "Courier New"},
}

# ----------------------------------------------- measured calibration data ----
# (text, css_px, measured_line_width_px): used to width-match substitutes.
_BODY = [("A retro-futuristic deck engine for bold storytellers. Built", 19.2, 485),
         ("Pixel components, iconography, and atmospheric effects coded.", 13.6, 395.9),
         ("Wireframes, palette selection, and core grid system", 13.6, 317.9),
         ("Charting engine, animated counters, and dynamic state binding.", 13.6, 393.6),
         ("Public release with full documentation and community support.", 13.6, 389.6),
         ("Every presentation is an opportunity to transport your audience. This", 18.4, 455.1),
         ("Real-time aggregate figures from active deployments", 14.4, 350.5)]
_D700 = [("Resource Allocation", 44.8, 436), ("Development Roadmap", 44.8, 506.9),
         ("Four Engines Running", 44.8, 477.1), ("Quarterly Growth Metrics", 44.8, 560),
         ("Platform Vitals", 44.8, 331.8), ("Concept & Architecture", 16, 183.4),
         ("Modular Blocks", 17.6, 131.3), ("Retro Atmosphere", 17.6, 160)]
_D400 = [("Rookie", 19.2, 62.4), ("Arcade", 19.2, 66.7), ("Boss", 19.2, 46.9)]
_D900 = [("ORBIT", 128, 410.9 - 5 * 5.12), ("8-BIT", 128, 366.1 - 5 * 5.12),
         ("847", 56, 104.7), ("12.4M", 56, 152.9), ("99.9%", 56, 158.5),
         ("2048", 56, 142.8)]
SPACE_MONO_ADV = 0.612            # em, measured (Space Mono 400/700)
#: Vertical nudge (em of the CSS font size) added when a text box is placed, so
#: the glyphs sit where the browser put them. Measured 2026-10-13 by comparing
#: ink rows in the app's own thumbnails with the HTML screenshots: the app draws
#: Courier New ~0.6 em, Poppins ~0.09 em and Inter ~0.2 em higher than a
#: geometric "centre the line box" placement predicts.
DY_EM = {"mono": 0.60, "display": 0.09, "body": 0.20}
#: Body text wraps a little before the width-matched limit (Chakra Petch wraps
#: "...grid system / established." where the scaled Inter just fits).
BODY_WRAP_SAFETY = 0.985

_CAL = {}


def _ratio(font, bold, samples):
    r = [w / (fm.text_width(s, px * 0.75, font, bold) * 4 / 3)
         for s, px, w in samples]
    return sum(r) / len(r)


def _cal(fonts):
    if fonts not in _CAL:
        fs = FONT_SETS[fonts]
        adv = fm.text_width("0" * 20, 100, fs["mono"], True) / 20 / 100
        _CAL[fonts] = {
            "body": _ratio(fs["body"], False, _BODY),
            "d700": _ratio(fs["display"], True, _D700),
            "d400": _ratio(fs["display"], False, _D400),
            "d900": _ratio(fs["display"], True, _D900),
            "mono": SPACE_MONO_ADV / adv,
        }
    return _CAL[fonts]


def _mix(fg, bg, a):
    f = [int(fg[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(bg[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x * a + y * (1 - a)):02X}" for x, y in zip(f, b))


def _r(v):
    return round(v, 1)


# ------------------------------------------------------------------ page ----
class OP:
    """Accumulates Layer-2 elements for one orbit page."""

    def __init__(self, p, default_surface):
        self.surface = p.get("surface") or default_surface
        if self.surface not in SURFACES:
            raise ValueError(f"surface must be one of {sorted(SURFACES)}")
        self.bg, self.gridc, self.gridw, self.dark = SURFACES[self.surface]
        self.fonts = p.get("fonts") or "poppins"
        if self.fonts not in FONT_SETS:
            raise ValueError(f"fonts must be one of {sorted(FONT_SETS)}")
        self.F = FONT_SETS[self.fonts]
        self.cal = _cal(self.fonts)
        self.compact = bool(p.get("compact"))
        self.seed = int(p.get("seed", 7))
        self.els = []
        self._grid()

    # ---- colour roles ------------------------------------------------------
    @property
    def head(self):                       # headline colour
        return CYAN if self.dark else NAVY

    @property
    def fg(self):                         # strong text on this surface
        return WHITE if self.dark else NAVY

    @property
    def sub(self):                        # mono sub-headings / captions
        return PINK if self.dark else _mix(NAVY, self.bg, 0.65)

    @property
    def hair(self):                       # frame colour (borders, rails)
        return CYAN if self.dark else NAVY

    @property
    def body(self):                       # body paragraph colour
        return _mix(WHITE, self.bg, 0.7) if self.dark else _mix(NAVY, self.bg, 0.75)

    # ---- primitives --------------------------------------------------------
    def rect(self, x, y, w, h, fill):
        self.els.append({"shape": {"kind": "rect", "at": [_r(x), _r(y)],
                                   "width": _r(w), "height": _r(h),
                                   "fill": fill}})

    def path(self, d, fill, op=1.0):
        body = {"d": d, "fill": fill}
        if op < 1:
            body["fill_opacity"] = round(op, 3)
        self.els.append({"path": body})

    def poly(self, pts, fill, op=1.0):
        d = "M" + " L".join(f"{_r(x)} {_r(y)}" for x, y in pts) + " Z"
        self.path(d, fill, op)

    def rects_path(self, rects, fill, op=1.0):
        """Many non-overlapping rects as ONE path element (even-odd safe)."""
        if not rects:
            return
        d = " ".join(f"M{_r(x)} {_r(y)} L{_r(x + w)} {_r(y)} "
                     f"L{_r(x + w)} {_r(y + h)} L{_r(x)} {_r(y + h)} Z"
                     for x, y, w, h in rects)
        self.path(d, fill, op)

    # ---- atmosphere --------------------------------------------------------
    def _grid(self):
        """40 px etched grid (1 px lines in the HTML; 2 px at 60 % strength
        here so they survive rasterisation). Two paths: even-odd would punch
        holes where verticals cross horizontals."""
        col = _mix(self.gridc, self.bg, self.gridw * 0.6)
        self.rects_path([(x - 1, 0, 2, 1080) for x in range(40, 1920, 40)], col)
        self.rects_path([(0, y - 1, 1920, 2) for y in range(40, 1080, 40)], col)

    def stars(self, count, seed_off=0):
        """Static starfield: 4 px (6 px every 4th) squares in cyan/yellow/pink."""
        rnd = random.Random(self.seed * 101 + seed_off)
        groups = {}
        for i in range(1, count + 1):
            x, y = rnd.random() * 1920, rnd.random() * 1080
            col = PINK if i % 3 == 0 else YELLOW if i % 2 == 0 else CYAN
            s = 6 if i % 4 == 0 else 4
            groups.setdefault(col, []).append((round(x), round(y), s, s))
        for col, rs in groups.items():
            self.rects_path(rs, col, 0.8)

    def particles(self, count, seed_off=0):
        """Floating 8 px squares at 40 % opacity (cyan, pink, yellow cycle)."""
        rnd = random.Random(self.seed * 103 + seed_off)
        groups = {}
        for i in range(count):
            col = (CYAN, PINK, YELLOW)[i % 3]
            groups.setdefault(col, []).append(
                (round(rnd.random() * 1900), round(rnd.random() * 1060), 8, 8))
        for col, rs in groups.items():
            self.rects_path(rs, col, 0.4)

    # ---- text --------------------------------------------------------------
    def ow(self, text, px, role="body", bold=False, track=0.0, weight=700):
        """Width (px) the ORIGINAL face would have: used to size pills/buttons."""
        if role == "mono":
            return len(text) * (SPACE_MONO_ADV * px + track)
        pt = px * 0.75 * self._scale(role, bold, weight)
        return fm.text_width(text, pt, self.F[role], bold) * 4 / 3 + track * len(text)

    def _scale(self, role, bold, weight=700):
        c = self.cal
        if role == "mono":
            return c["mono"]
        if role == "body":
            return c["body"]
        return c["d900"] if weight >= 900 else c["d700"] if bold else c["d400"]

    def wrap(self, text, wpx, px, role="body", bold=False, weight=700):
        """Wrapped lines at CSS width `wpx` for CSS size `px` (width-matched)."""
        pt = px * 0.75 * self._scale(role, bold, weight)
        if role == "body":
            wpx = wpx * BODY_WRAP_SAFETY
        return fm.wrap_lines(text, pt, wpx, self.F[role], bold)

    def txt(self, content, x, y, w, px, lh, color, role="body", bold=False,
            align="left", track=0.0, weight=700, shadow=(), upper=False,
            link=None, nowrap=False, force_lines=None, pad=16):
        """Place text in a CSS box (x, y, w); `lh` = CSS line height (px).

        Returns the CSS block height (n_lines * lh). `shadow` is a sequence of
        (dx, dy, colour) drawn first, bottom-most first.
        """
        content = str(content)
        if upper:
            content = content.upper()
        font = self.F[role]
        pt = px * 0.75 * self._scale(role, bold, weight)
        if force_lines is not None:
            lines = force_lines
        elif nowrap:
            lines = [content]
        else:
            lines = fm.wrap_lines(content, pt, w * (BODY_WRAP_SAFETY
                                                    if role == "body" else 1),
                                  font, bold)
        h1 = fm.single_line_height(pt, font, bold)
        y = y + DY_EM[role] * px
        n = len(lines)
        if self.compact and n > 1 and not shadow:
            body = {"content": content,
                    "size": round(pt, 2), "font": font, "bold": bold,
                    "color": color, "align": align,
                    "at": [_r(x), _r(y + lh / 2 - h1 / 2)], "width": _r(w)}
            if link:
                body["link"] = {"url": link} if isinstance(link, str) else link
            self.els.append({"text": body})
            return n * lh
        passes = [(dx, dy, c) for dx, dy, c in shadow] + [(0, 0, color)]
        for dx, dy, col in passes:
            for i, ln in enumerate(lines):
                lw = fm.text_width(ln, pt, font, bold) * 4 / 3 + track * len(ln)
                bw = lw * 1.06 + pad
                if align == "center":
                    bx = x + w / 2 - bw / 2
                elif align == "right":
                    bx = x + w - bw
                else:
                    bx = x
                by = y + i * lh + lh / 2 - h1 / 2
                body = {"content": ln, "size": round(pt, 2), "font": font,
                        "bold": bold, "color": col, "align": align,
                        "at": [_r(bx + dx), _r(by + dy)], "width": _r(bw)}
                if track:
                    body["tracking"] = round(track * 0.75, 2)
                if link and not (dx or dy):
                    body["link"] = {"url": link} if isinstance(link, str) else link
                self.els.append({"text": body})
        return n * lh

    # ---- components --------------------------------------------------------
    def pill(self, cx, y, text, fg=YELLOW, fill=NAVY, anchor="center"):
        """Navy mono label pill (12 px / 700 / 0.2em, padding 6 14). Returns h."""
        t = str(text).upper()
        w = self.ow(t, 12, "mono", track=2.4) + 28
        x = cx - w / 2 if anchor == "center" else cx
        self.rect(x, y, w, 29, fill)
        self.txt(t, x + 14, y + 6, w - 28, 12, 17, fg, "mono", True, track=2.4,
                 nowrap=True)
        return 29

    def corners(self, x, y, w, h, color, size=24, t=4, out=8):
        """Outward-facing L brackets (top-left + bottom-right)."""
        for bx, by, flip in ((x - out, y - out, 1), (x + w + out - size, y + h + out - size, -1)):
            if flip == 1:
                self.rect(bx, by, size, t, color)
                self.rect(bx, by, t, size, color)
            else:
                self.rect(bx, by + size - t, size, t, color)
                self.rect(bx + size - t, by, t, size, color)

    def button(self, x, y, w, h, label, px, fill, halo, track=1.28, upper=True):
        """Signature pixel button: 3 navy + 3 halo offsets (4 px unit)."""
        for dx, dy in ((8, 4), (4, 8), (8, 8)):
            self.rect(x + dx, y + dy, w, h, halo)
        for dx, dy in ((4, 0), (0, 4), (4, 4)):
            self.rect(x + dx, y + dy, w, h, NAVY)
        self.rect(x, y, w, h, fill)
        lh = fm.single_line_height(px * 0.75 * self.cal["d700"], self.F["display"], True)
        self.txt(label, x, y + h / 2 - 10.5, w, px, 21, NAVY, "display", True,
                 align="center", track=track, upper=upper, nowrap=True)

    def page(self):
        return {"background": self.bg, "elements": self.els}


def _split_lines(v):
    if isinstance(v, (list, tuple)):
        return [str(x) for x in v]
    return [s for s in str(v).replace("\\n", "|").replace("\n", "|").split("|")]


def _clip(poly, a, b, c, keep_ge):
    """Clip polygon to the half-plane a*x + b*y + c >= 0 (or <= 0)."""
    out = []
    n = len(poly)
    for i in range(n):
        p, q = poly[i], poly[(i + 1) % n]
        sp = a * p[0] + b * p[1] + c
        sq = a * q[0] + b * q[1] + c
        if not keep_ge:
            sp, sq = -sp, -sq
        if sp >= 0:
            out.append(p)
        if (sp >= 0) != (sq >= 0):
            t = sp / (sp - sq)
            out.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
    return out


# ============================================================ 1. hero =========
def build_hero(p):
    P = OP(p, "void")
    P.stars(50, 1)
    P.particles(16, 2)
    title = _split_lines(p["title"])
    # hero size: 128 px, shrunk (width-matched) so the widest line stays <= 1150
    px = 128
    while px > 48 and max(P.ow(t, px, "display", True, px * 0.04, 900)
                          for t in title) > 1150:
        px -= 4
    lh = round(px * 1.05, 1)
    tag_lines = P.wrap(p.get("tagline", ""), 500, 19.2) if p.get("tagline") else []
    badges = [str(b) for b in (p.get("badges") or [])]
    h = 20 + 24 + len(title) * lh + (32 + len(tag_lines) * 34.56 if tag_lines else 0)
    h += 48 + 37 if badges else 0
    y = (1080 - h) / 2
    P.txt(p.get("eyebrow", ""), 480, y, 960, 13.6, 20, P.sub if not P.dark else PINK, "mono", False,
          align="center", track=4.08, upper=True, nowrap=True) if p.get("eyebrow") else None
    y += 44
    for t in title:
        P.txt(t, 360, y, 1200, px, lh, P.head, "display", True, align="center",
              track=px * 0.04, weight=900, nowrap=True,
              shadow=((8, 8, NAVY), (4, 4, YELLOW)) if P.dark
              else ((8, 8, CYAN), (4, 4, YELLOW)))
        y += lh
    if tag_lines:
        y += 32
        P.txt(p["tagline"], 710, y, 500, 19.2, 34.56, P.body,
              "body", align="center", force_lines=tag_lines)
        y += len(tag_lines) * 34.56
    if badges:
        y += 48
        ws = [P.ow(b.upper(), 11.2, "mono", track=1.12) + 36 + 4 for b in badges]
        x = 960 - (sum(ws) + 16 * (len(ws) - 1)) / 2
        for b, w in zip(badges, ws):
            bc = YELLOW if P.dark else NAVY
            P.rect(x, y, w, 37, bc)
            P.rect(x + 2, y + 2, w - 4, 33, VOID if P.dark else P.bg)
            P.txt(b, x + 2, y + 10, w - 4, 11.2, 17, bc, "mono", False,
                  align="center", track=1.12, upper=True, nowrap=True)
            x += w + 16
    return P.page()


# ======================================================= 2. split intro ======
def build_split(p):
    P = OP(p, "pink")
    h2s, h2lh, plh = 38.4, 44.16, 31.28
    t_lines = P.wrap(p["title"], 460, h2s, "display", True)
    paras = [str(x) for x in (p.get("paragraphs") or [])]
    p_lines = [P.wrap(x, 460, 18.4) for x in paras]
    col_h = 29 + 24 + len(t_lines) * h2lh + 19.2
    col_h += sum(len(l) * plh for l in p_lines) + 16 * max(0, len(paras) - 1)
    H = max(380, col_h)
    top = (1080 - H) / 2
    zx, zy = 475.8, top + (H - 380) / 2
    # --- avatar zone: navy square, diagonal cyan hatch, pixel face, brackets
    P.rect(zx, zy, 380, 380, NAVY)
    if p.get("src"):
        P.els.append({"image": {"src": p["src"], "at": [_r(zx), _r(zy)],
                                "width": 380, "height": 380}})
    else:
        hatch = _mix(CYAN, NAVY, 0.10)
        L = 380 * math.sqrt(2)
        k = 0
        while 10 + 20 * k < L:
            poly = [(0, 0), (380, 0), (380, 380), (0, 380)]
            # t = (x - y)/sqrt(2) + L/2  ->  x - y in [(a-L/2)*sqrt2, (b-L/2)*sqrt2]
            lo = (10 + 20 * k - L / 2) * math.sqrt(2)
            hi = (20 + 20 * k - L / 2) * math.sqrt(2)
            poly = _clip(poly, 1, -1, -lo, True)
            if poly:
                poly = _clip(poly, 1, -1, -hi, False)
            if len(poly) >= 3:
                P.poly([(zx + a, zy + b) for a, b in poly], hatch)
            k += 1
        # face: 120 px box centred; eyes 24 sq at (16,30)/(80,30); mouth 60x16
        fx, fy = zx + 130, zy + 130
        P.rect(fx + 16, fy + 30, 24, 24, CYAN)
        P.rect(fx + 80, fy + 30, 24, 24, CYAN)
        P.rect(fx + 30, fy + 80, 60, 16, PINK)
    P.corners(zx, zy, 380, 380, YELLOW)
    # --- text column
    x, y = 998.4, top + (H - col_h) / 2
    P.pill(x, y, p.get("label", ""), YELLOW, NAVY, anchor="left")
    y += 29 + 24
    P.txt(p["title"], x, y, 460, h2s, h2lh, P.head, "display", True,
          force_lines=t_lines)
    y += len(t_lines) * h2lh + 19.2
    for para, ls in zip(paras, p_lines):
        P.txt(para, x, y, 460, 18.4, plh, P.body, "body", force_lines=ls)
        y += len(ls) * plh + 16
    return P.page()


# ===================================================== 3. feature grid =======
_ICONS = ("cube", "diamond", "cross", "circle")


def _icon(P, kind, cx, y):
    """48 px icon slot whose top is `y`, centred on cx."""
    x = cx - 24
    if kind == "cube":
        P.rect(x + 6, y + 6, 48, 48, YELLOW)
        P.rect(x, y, 48, 48, NAVY)
    elif kind == "diamond":
        c, r = (cx, y + 6 + 18), 18 * math.sqrt(2)
        P.poly([(c[0], c[1] - r), (c[0] + r, c[1]), (c[0], c[1] + r),
                (c[0] - r, c[1])], CYAN)
    elif kind == "cross":
        P.rect(x, y, 48, 48, PINK)
        P.rect(x + 4, y + 10, 40, 28, NAVY)
        P.rect(x + 10, y + 4, 28, 40, NAVY)
    else:                                   # circle: 6 px ring + 20 px core
        P.rect(x, y, 48, 6, YELLOW); P.rect(x, y + 42, 48, 6, YELLOW)
        P.rect(x, y + 6, 6, 36, YELLOW); P.rect(x + 42, y + 6, 6, 36, YELLOW)
        P.rect(x + 14, y + 14, 20, 20, YELLOW)


def build_features(p):
    P = OP(p, "cyan")
    cards = p["cards"]; n = len(cards)
    cw = (1000 - 24 * (n - 1)) / n
    iw = cw - 52
    h3lh, plh = 20.24, 21.76
    metr = []
    for c in cards:
        tl = P.wrap(c["title"], iw, 17.6, "display", True)
        pl = P.wrap(c.get("text", ""), iw, 13.6)
        metr.append((tl, pl))
    card_h = max(4 + 32 + 48 + 16 + len(t) * h3lh + 8 + len(q) * plh + 32
                 for t, q in metr)
    total = 29 + 24 + 51.52 + 40 + card_h
    y = (1080 - total) / 2
    P.pill(960, y, p.get("label", ""), CYAN, NAVY)
    y += 29 + 24
    P.txt(p["title"], 160, y, 1600, 44.8, 51.52, P.head, "display", True,
          align="center", nowrap=True)
    y += 51.52 + 40
    x0 = 960 - (n * cw + 24 * (n - 1)) / 2
    glass = _mix(WHITE, P.bg, 0.15)
    edge = _mix(NAVY, glass, 0.20) if not P.dark else _mix(CYAN, glass, 0.25)
    for i, (c, (tl, pl)) in enumerate(zip(cards, metr)):
        cx = x0 + i * (cw + 24)
        P.rect(cx, y, cw, card_h, edge)
        P.rect(cx + 2, y + 2, cw - 4, card_h - 4, glass)
        # brackets sit on the OUTER edge (absolute -2 inside the border box)
        bk = P.hair
        P.rect(cx, y, 16, 4, bk); P.rect(cx, y, 4, 16, bk)
        P.rect(cx + cw - 16, y + card_h - 4, 16, 4, bk)
        P.rect(cx + cw - 4, y + card_h - 16, 4, 16, bk)
        kind = c.get("icon") or _ICONS[i % 4]
        _icon(P, kind, cx + cw / 2, y + 34)
        ty = y + 34 + 48 + 16
        P.txt(c["title"], cx + 26, ty, iw, 17.6, h3lh, P.fg, "display", True,
              align="center", force_lines=tl)
        P.txt(c.get("text", ""), cx + 26, ty + len(tl) * h3lh + 8, iw, 13.6, plh,
              _mix(NAVY, glass, 0.75) if not P.dark else P.body, "body",
              align="center", force_lines=pl)
    return P.page()


# ============================================================ 4. bar chart ===
_TONES = (CYAN, PINK, YELLOW)


def build_bars(p):
    P = OP(p, "void")
    P.stars(30, 4)
    bars = p["bars"]; n = len(bars)
    total = 29 + 24 + 51.52 + 8 + 21.76 + 48 + 320
    y = (1080 - total) / 2
    P.pill(960, y, p.get("label", ""), YELLOW, NAVY)
    y += 53
    P.txt(p["title"], 160, y, 1600, 44.8, 51.52, P.head, "display", True,
          align="center", nowrap=True)
    y += 51.52 + 8
    if p.get("subtitle"):
        P.txt(p["subtitle"], 360, y, 1200, 12.8, 21.76, P.sub, "mono",
              align="center", track=1.92, nowrap=True)
    chart_top = y + 21.76 + 48
    chart_bot = chart_top + 320
    base = chart_bot - 29                       # bars' bottom edge
    P.rect(510, chart_bot - 2, 900, 2, _mix(P.hair, P.bg, 0.5))
    gw = min(100, (860 - 24 * (n - 1)) / n)
    x0 = 960 - (n * gw + 24 * (n - 1)) / 2
    avail = 320 - 58
    for i, b in enumerate(bars):
        v = float(b["value"])
        h = max(4, avail * v / 100)
        x = x0 + i * (gw + 24)
        col = _TONES[i % 3]
        for dx, dy, ww, hh in ((4, 0, gw, h), (0, 4, gw, h), (4, 4, gw, h)):
            P.rect(x + dx, base - h + dy, ww, hh, NAVY)
        P.rect(x, base - h, gw, h, col)
        P.txt(f"{v:g}", x, base - h - 29, gw, 12, 17,
              YELLOW if P.dark else NAVY, "mono", True,
              align="center", nowrap=True)
        P.txt(b["label"], x - 20, chart_bot - 17, gw + 40, 11.2, 17,
              _mix(P.fg, P.bg, 0.8), "mono", False, align="center",
              track=0.56, nowrap=True)
    return P.page()


# ======================================================= 5. horizontal bars ==
def build_hbars(p):
    P = OP(p, "lavender")
    rows = p["rows"]; n = len(rows)
    total = 29 + 24 + 51.52 + 8 + 21.76 + 40 + n * 32 + (n - 1) * 20
    y = (1080 - total) / 2
    P.pill(960, y, p.get("label", ""), YELLOW, NAVY)
    y += 53
    P.txt(p["title"], 160, y, 1600, 44.8, 51.52, P.head, "display", True,
          align="center", nowrap=True)
    y += 51.52 + 8
    if p.get("subtitle"):
        P.txt(p["subtitle"], 360, y, 1200, 12.8, 21.76, _mix(P.fg, P.bg, 0.6),
              "mono", align="center", track=1.92, nowrap=True)
    y += 21.76 + 40
    track = _mix(P.fg, P.bg, 0.10)
    styles = (((NAVY, YELLOW), (CYAN, NAVY), (PINK, NAVY)) if not P.dark
              else ((CYAN, YELLOW), (PINK, NAVY), (YELLOW, NAVY)))
    for i, r in enumerate(rows):
        v = float(r["value"])
        P.txt(r["label"], 510, y + 7.5, 120, 12, 17, P.fg, "mono", True,
              align="right", nowrap=True)
        P.rect(646, y, 698, 32, track)
        fill, sh = styles[i % 3]
        wv = 698 * v / 100
        P.rect(650, y + 4, wv, 32, sh)
        P.rect(646, y, wv, 32, fill)
        P.txt(f"{v:g}%", 1360, y + 6.5, 50, 12.8, 19, P.fg, "mono", True,
              nowrap=True)
        y += 52
    return P.page()


# ============================================================ 6. timeline ====
def build_timeline(p):
    P = OP(p, "pink")
    ev = p["events"]; n = len(ev)
    done = int(p.get("done", n // 2))
    rows = []
    for e in ev:
        pl = P.wrap(e.get("text", ""), 396, 13.6)
        rows.append((pl, 52.4 + len(pl) * 20.4))
    H = sum(r[1] for r in rows) + 32 * (n - 1)
    total = 29 + 24 + 51.52 + 40 + H
    y = (1080 - total) / 2
    P.pill(960, y, p.get("label", ""), YELLOW, NAVY)
    y += 53
    P.txt(p["title"], 160, y, 1600, 44.8, 51.52, P.head, "display", True,
          align="center", nowrap=True)
    y += 51.52 + 40
    # dashed pixel rail: 16 on / 8 off
    dashes, yy = [], y
    while yy < y + H:
        dashes.append((958, yy, 4, min(16, y + H - yy)))
        yy += 24
    P.rects_path(dashes, P.hair)
    ry = y
    for i, (e, (pl, rh)) in enumerate(zip(ev, rows)):
        left = i % 2 == 0
        cy = ry + rh / 2
        nf = YELLOW if i < done else CYAN
        P.rect(948, cy - 12, 24, 24, P.hair)
        P.rect(952, cy - 8, 16, 16, nf)
        col_x, al = (510, "right") if left else (1014, "left")
        dt = str(e["date"])
        dw = P.ow(dt, 11.2, "mono") + 20
        dx = 906 - dw if left else 1014
        P.rect(dx, ry + 1, dw, 21, NAVY)
        P.txt(dt, dx + 10, ry + 3, dw - 20, 11.2, 17, CYAN, "mono",
              align="left", nowrap=True)
        P.txt(e["title"], col_x, ry + 30, 396, 16, 18.4, P.fg, "display", True,
              align=al, nowrap=True)
        P.txt(e.get("text", ""), col_x, ry + 52.4 - 0.0, 396, 13.6, 20.4,
              _mix(P.fg, P.bg, 0.70), "body", align=al, force_lines=pl)
        ry += rh + 32
    return P.page()


# ============================================================== 7. stats =====
def build_stats(p):
    P = OP(p, "void")
    P.stars(35, 7)
    st = p["stats"]; n = len(st)
    sub = p.get("subtitle")
    total = 29 + 24 + 51.52 + (8 + 24.48 if sub else 0) + 40 + 149
    y = (1080 - total) / 2
    P.pill(960, y, p.get("label", ""), YELLOW, NAVY)
    y += 53
    P.txt(p["title"], 160, y, 1600, 44.8, 51.52, CYAN, "display", True,
          align="center", nowrap=True)
    y += 51.52
    if sub:
        y += 8
        P.txt(sub, 360, y, 1200, 14.4, 24.48, _mix(P.fg, P.bg, 0.5), "body",
              align="center", nowrap=True)
        y += 24.48
    y += 40
    cw = (900 - 32 * (n - 1)) / n
    x0 = 960 - (n * cw + 32 * (n - 1)) / 2
    fill = _mix(P.hair, P.bg, 0.08)
    edge = _mix(P.hair, fill, 0.20)
    for i, s in enumerate(st):
        x = x0 + i * (cw + 32)
        P.rect(x, y, cw, 149, edge)
        P.rect(x + 2, y + 2, cw - 4, 145, fill)
        P.rect(x, y, 20, 4, P.hair); P.rect(x, y, 4, 20, P.hair)
        P.rect(x + cw - 20, y + 145, 20, 4, P.hair)
        P.rect(x + cw - 4, y + 129, 4, 20, P.hair)
        iw = cw - 36
        P.txt(s["value"], x + 18, y + 34, iw, 56, 56, P.head, "display", True,
              align="center", weight=900, nowrap=True,
              shadow=((3, 3, NAVY if P.dark else CYAN),))
        P.txt(s["label"], x + 18, y + 98, iw, 11.2, 17, P.sub, "mono",
              align="center", track=1.344, upper=True, nowrap=True)
    return P.page()


# ============================================================== 8. quote =====
def build_quote(p):
    P = OP(p, "cyan")
    ql = P.wrap(p["quote"], 604, 25.6)
    H = 48 + len(ql) * 46.08 + 24 + 4 + 32 + 19 + 48
    top = (1080 - H) / 2
    # giant faint quote mark (navy at 15 %), then the body
    P.txt('"', 860, top - 20, 200, 128, 128, _mix(P.fg, P.bg, 0.15), "display",
          True, align="center", nowrap=True)
    if P.bg != P.hair:
        P.corners(610, top, 700, H, P.hair)
    y = top + 48
    P.txt(p["quote"], 658, y, 604, 25.6, 46.08, P.fg, "body", align="center",
          force_lines=ql)
    y += len(ql) * 46.08 + 24
    P.rect(934, y + 4, 60, 4, NAVY if not P.dark else CYAN)
    P.rect(930, y, 60, 4, YELLOW)
    y += 4 + 32
    P.txt("— " + str(p["author"]), 360, y, 1200, 12.8, 19,
          _mix(P.fg, P.bg, 0.7), "mono", align="center", track=1.28, nowrap=True)
    return P.page()


# ============================================================== 9. tiers =====
def build_tiers(p):
    P = OP(p, "lavender")
    tiers = p["tiers"]; n = len(tiers)
    metr = []
    for t in tiers:
        dl = P.wrap(t.get("desc", ""), 228, 12.8)
        metr.append(dl)
    card_h = max(36 + 25 + 8 + 48 + 4 + len(dl) * 19.2 + 20
                 + len(t.get("features", [])) * 34.8 + 24 + 41 + 36
                 for t, dl in zip(tiers, metr))
    total = 29 + 24 + 51.52 + 40 + card_h
    y = (1080 - total) / 2
    P.pill(960, y, p.get("label", ""), PINK, NAVY)
    y += 53
    P.txt(p["title"], 160, y, 1600, 44.8, 51.52, P.head, "display", True,
          align="center", nowrap=True)
    y += 51.52 + 40
    cw, gap = 284, 24
    x0 = 960 - (n * cw + gap * (n - 1)) / 2
    shadow_n = _mix(NAVY, P.bg, 0.15)
    for i, t in enumerate(tiers):
        feat = bool(t.get("featured"))
        cx = x0 + i * (cw + gap)
        cy = y - 12 if feat else y
        if feat:
            P.rect(cx + 8, cy + 8, cw, card_h, YELLOW)
            P.rect(cx, cy, cw, card_h, NAVY)
            ink, dim, hair = WHITE, _mix(WHITE, NAVY, 0.6), _mix(WHITE, NAVY, 0.10)
            namec, pricec, per = YELLOW, PINK, _mix(WHITE, NAVY, 0.5)
            btn = (PINK, CYAN)
        else:
            P.rect(cx + 6, cy + 6, cw, card_h, shadow_n)
            P.rect(cx, cy, cw, card_h, WHITE)
            ink, dim, hair = VOID, _mix(NAVY, WHITE, 0.6), _mix(NAVY, WHITE, 0.15)
            namec, pricec, per = VOID, CYAN, _mix(NAVY, WHITE, 0.5)
            btn = (CYAN, YELLOW)
        ix, iw = cx + 28, 228
        ty = cy + 36
        P.txt(t["name"], ix, ty, iw, 19.2, 25, namec, "display", False,
              align="center", nowrap=True)
        ty += 25 + 8
        price = str(t["price"]); pw = P.ow(price, 32, "mono", track=0)
        unit = str(t.get("per", "/mo")); uw = P.ow(unit, 12.8, "mono")
        sx = cx + cw / 2 - (pw + uw) / 2
        P.txt(price, sx, ty, pw + 8, 32, 48, pricec, "mono", True, nowrap=True)
        P.txt(unit, sx + pw, ty + 22, uw + 8, 12.8, 19, per, "mono", True,
              nowrap=True)
        ty += 48 + 4
        dl = metr[i]
        P.txt(t.get("desc", ""), ix, ty, iw, 12.8, 19.2, dim, "body",
              align="center", force_lines=dl)
        ty += len(dl) * 19.2 + 20
        for f in t.get("features", []):
            P.txt("+", ix, ty + 6.5, 20, 12.8, 21.76, CYAN, "mono", True,
                  nowrap=True, pad=0)
            P.txt(f, ix + 20, ty + 6, iw - 20, 12.8, 21.76, ink, "body",
                  nowrap=True)
            dd = [(ix + k, ty + 33.8, 4, 1) for k in range(0, 228, 7)]
            P.rects_path(dd, hair)
            ty += 34.8
        ty += 24
        bl = str(t.get("button", "Select"))
        bw = P.ow(bl.upper(), 12.8, "display", True, 1.024) + 48
        P.button(cx + cw / 2 - bw / 2, ty, bw, 41, bl, 12.8, btn[0], btn[1],
                 track=1.024)
    return P.page()


# ============================================================== 10. cta ======
def build_cta(p):
    P = OP(p, "void")
    P.stars(45, 10)
    P.particles(20, 11)
    # decorative pixel landscape: 12 flat-topped columns, navy at 30 %
    heights = [30, 50, 70, 40, 60, 35, 55, 45, 80, 25, 50, 40]
    widths = [60 + (i % 3) * 20 for i in range(12)]
    x = 960 - sum(widths) / 2
    cols = []
    for w, h in zip(widths, heights):
        cols.append((x, 1080 - h, w, h)); x += w
    P.rects_path(cols, _mix(NAVY, P.bg, 0.30))
    title = _split_lines(p["title"])
    body = p.get("text", "")
    bl = P.wrap(body, 600, 17.6) if body else []
    btns = p.get("buttons") or []
    H = len(title) * 64.4 + (16 + len(bl) * 29.92 + 40 if bl else 0) + 53
    y = (1080 - H) / 2
    for t in title:
        P.txt(t, 360, y, 1200, 56, 64.4, P.head, "display", True, align="center",
              nowrap=True, shadow=((8, 8, YELLOW), (4, 4, NAVY if P.dark else CYAN)))
        y += 64.4
    if bl:
        y += 16
        P.txt(body, 660, y, 600, 17.6, 29.92, P.body, "body",
              align="center", force_lines=bl)
        y += len(bl) * 29.92 + 40
    ws = [P.ow(str(b["label"]).upper(), 16, "display", True, 1.28) + 72
          for b in btns]
    x = 960 - (sum(ws) + 20 * (len(ws) - 1)) / 2
    for i, (b, w) in enumerate(zip(btns, ws)):
        pink = b.get("tone", "cyan" if i == 0 else "pink") == "pink"
        P.button(x, y, w, 53, str(b["label"]), 16, PINK if pink else CYAN,
                 CYAN if pink else YELLOW)
        x += w + 20
    return P.page()


# ------------------------------------------------------------ registry -------
_COMMON = {"surface": {"default": ""}, "fonts": {"default": "poppins"},
           "compact": {"default": False}, "seed": {"default": 7}}


def _t(desc, builder, params, validate=None):
    ps = dict(_COMMON)
    ps.update(params)
    return {"description": desc, "params": ps, "builder": builder,
            "validate": validate}


def _chk(p, where, errs):
    if p.get("surface") and p["surface"] not in SURFACES:
        errs.append(f"{where}: surface must be one of {sorted(SURFACES)}")
    if p.get("fonts") not in FONT_SETS:
        errs.append(f"{where}: fonts must be one of {sorted(FONT_SETS)}")


def _list(p, key, lo, hi, where, errs, keys=()):
    v = p.get(key)
    if not isinstance(v, list) or not (lo <= len(v) <= hi):
        errs.append(f"{where}: '{key}' must be a list of {lo}-{hi} items")
        return
    for i, it in enumerate(v, 1):
        if not isinstance(it, dict) or any(k not in it for k in keys):
            errs.append(f"{where}: {key}[{i}] needs {list(keys)}")


def _v_features(p, where):
    e = []; _chk(p, where, e); _list(p, "cards", 2, 4, where, e, ("title",)); return e


def _v_bars(p, where):
    e = []; _chk(p, where, e); _list(p, "bars", 2, 8, where, e, ("label", "value")); return e


def _v_hbars(p, where):
    e = []; _chk(p, where, e); _list(p, "rows", 2, 7, where, e, ("label", "value")); return e


def _v_timeline(p, where):
    e = []; _chk(p, where, e); _list(p, "events", 2, 6, where, e, ("date", "title")); return e


def _v_stats(p, where):
    e = []; _chk(p, where, e); _list(p, "stats", 1, 4, where, e, ("value", "label")); return e


def _v_tiers(p, where):
    e = []; _chk(p, where, e); _list(p, "tiers", 2, 3, where, e, ("name", "price")); return e


def _v_cta(p, where):
    e = []; _chk(p, where, e); _list(p, "buttons", 1, 3, where, e, ("label",)); return e


def _v_plain(p, where):
    e = []; _chk(p, where, e); return e


TEMPLATES = {
    "orbit_hero": _t("8-Bit Orbit: cover (eyebrow, 1-3 line pixel title with "
                     "stacked shadow, tagline, outline badges) on the starfield",
                     build_hero, {"title": {"required": True},
                                  "eyebrow": {"default": ""},
                                  "tagline": {"default": ""},
                                  "badges": {"default": []}}, _v_plain),
    "orbit_split": _t("8-Bit Orbit: pixel-avatar zone left, label + title + "
                      "paragraphs right",
                      build_split, {"title": {"required": True},
                                    "label": {"default": ""},
                                    "paragraphs": {"default": []},
                                    "src": {"default": ""}}, _v_plain),
    "orbit_features": _t("8-Bit Orbit: 2-4 glass feature cards with pixel icons "
                         "(cube/diamond/cross/circle)",
                         build_features, {"title": {"required": True},
                                          "label": {"default": ""},
                                          "cards": {"required": True}},
                         _v_features),
    "orbit_bars": _t("8-Bit Orbit: vertical bar chart (values 0-100) with L-shadow "
                     "bars, cyan/pink/yellow cycle",
                     build_bars, {"title": {"required": True},
                                  "label": {"default": ""},
                                  "subtitle": {"default": ""},
                                  "bars": {"required": True}}, _v_bars),
    "orbit_hbars": _t("8-Bit Orbit: horizontal bar chart (values 0-100) with "
                      "offset-shadow fills", build_hbars,
                      {"title": {"required": True}, "label": {"default": ""},
                       "subtitle": {"default": ""},
                       "rows": {"required": True}}, _v_hbars),
    "orbit_timeline": _t("8-Bit Orbit: alternating left/right roadmap on a dashed "
                         "pixel rail", build_timeline,
                         {"title": {"required": True}, "label": {"default": ""},
                          "events": {"required": True}, "done": {"default": 2}},
                         _v_timeline),
    "orbit_stats": _t("8-Bit Orbit: 1-4 glass stat tiles (big shadowed numerals)",
                      build_stats, {"title": {"required": True},
                                    "label": {"default": ""},
                                    "subtitle": {"default": ""},
                                    "stats": {"required": True}}, _v_stats),
    "orbit_quote": _t("8-Bit Orbit: centred quote with yellow rule + mono author",
                      build_quote, {"quote": {"required": True},
                                    "author": {"required": True}}, _v_plain),
    "orbit_tiers": _t("8-Bit Orbit: 2-3 pricing/option cards, one featured, "
                      "stacked-shadow buttons", build_tiers,
                      {"title": {"required": True}, "label": {"default": ""},
                       "tiers": {"required": True}}, _v_tiers),
    "orbit_cta": _t("8-Bit Orbit: closing call-to-action with pixel landscape and "
                    "buttons", build_cta, {"title": {"required": True},
                                           "text": {"default": ""},
                                           "buttons": {"required": True}},
                    _v_cta),
}
