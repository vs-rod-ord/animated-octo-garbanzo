"""Opt-in "Raw Grid" templates (`rawgrid_*`): a faithful port of the raw-grid
design from beautiful-html-templates (zarazhangrui, MIT): a neo-brutalist deck of
full-bleed panels with 3 px ink borders on a pink / sage / ink palette.

Geometry is measured from the real HTML rendered in a browser (getBoundingClientRect
and Range rects on every element, SVG circle boxes) and re-derived here as flow
arithmetic, so other text lengths re-centre the way the CSS does.

FRAME: the HTML is a full-bleed 1920x1080 deck whose text would run into the
myViewBoard toolbar zone (y > 880). The deck is therefore laid out in a 1920x880
frame (param `frame`, default 880; the measurements were taken at exactly that
height) and the bottom-most panels, their colour fills and the vertical borders
are extended down to y=1080, so no text sits below y=880.

Font: Segoe UI (the HTML's own first-choice font; a Windows system font and in the
DSL metric set). The HTML uses weights 900/800 (Segoe UI *Black*), 700, 600 and 500;
the app has only Regular and Bold, so Black is drawn Bold with extra letter-spacing
that makes each line exactly as wide as the Black original (measured: Black is
~4.15 % wider than Bold, the digit "1" is ~16 % narrower), and the 600/500 weights
are drawn Semibold->Bold (negative tracking) and Regular (+tracking). Glyph
heights are exact. Tracking is carried in the RTF only: on Android (no RTF, no
Segoe UI) widths will differ.

Paragraphs are emitted one text box PER LINE at the CSS line-height; `compact: true`
gives ordinary wrapped boxes.

Not ported (HTML-only chrome): the keyboard/touch navigation, hover colours,
slide-change handler. The arrow glyph "→" is drawn as a native rectangle +
triangle (the app's save drops Unicode arrows from the JSON text mirror).
"""
import math

from . import font_metrics as fm
from .paths import sector_d

# ------------------------------------------------------------- palette ------
INK, WHITE = "#0A0A0A", "#FFFFFF"
PINK, GREEN, GRAY = "#F2D4CF", "#E5EDD6", "#F5F5F5"
TONES = {"white": WHITE, "pink": PINK, "green": GREEN, "gray": GRAY,
         "black": INK, "ink": INK}
BORDER = 3.0
FONT = "Segoe UI"

#: app text offset (see cartesian_style): the app draws text ~6-7 px above "box top +
#: ascent" and insets it from the box. Segoe UI is calibrated from Inter (6.7) and
#: Playfair (5.5); VERIFY on an app-saved copy.
DY_PX = 6.0
INSET_X = {"left": 4.0, "center": 2.0, "right": 0.0}
WRAP_SAFETY = 0.999

# measured browser width / metric width (see module doc)
_R_BLACK = 1.0415
_R_BLACK_ONE = 0.842          # Black "1" vs the (tabular) Bold digit width
_R_SEMI = 1.02                # 600 vs Regular
_R_REG = 1.035                # 500 vs Regular
_ONE_BOLD_EM = None


def _mix(fg, bg, a):
    f = [int(fg[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(bg[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x * a + y * (1 - a)):02X}" for x, y in zip(f, b))


def _r(v):
    return round(v, 1)


def _tone(t, default="white"):
    t = (t or default)
    if t in TONES:
        return TONES[t]
    return t


def _lines(v):
    if isinstance(v, (list, tuple)):
        return [str(x) for x in v]
    return [s for s in str(v).replace("\\n", "|").replace("\n", "|").split("|")]


def _tw(text, px, bold):
    return fm.text_width(text, px * 0.75, FONT, bold) * 4 / 3


def model_width(text, px, kind):
    """Width (px, no letter-spacing) the browser's real weight has for `text`."""
    if kind == "black":
        n1 = text.count("1")
        w1 = _tw("1", px, True) if n1 else 0
        return _R_BLACK * (_tw(text, px, True) - n1 * w1) + n1 * _R_BLACK_ONE * w1
    if kind == "bold":
        return _tw(text, px, True)
    if kind == "semi":
        return _R_SEMI * _tw(text, px, False)
    return _R_REG * _tw(text, px, False)


def _face(kind):
    return kind in ("black", "bold", "semi")


# ------------------------------------------------------------------ page ----
class RP:
    def __init__(self, p):
        self.compact = bool(p.get("compact"))
        self.FH = float(p.get("frame", 880))
        self.els = []

    # ---- primitives --------------------------------------------------------
    def rect(self, x, y, w, h, fill, op=1.0):
        if w <= 0 or h <= 0:
            return
        body = {"kind": "rect", "at": [_r(x), _r(y)], "width": _r(w),
                "height": _r(h), "fill": fill}
        self.els.append({"shape": body})

    def path(self, d, fill, op=1.0):
        body = {"d": d, "fill": fill}
        if op < 1:
            body["fill_opacity"] = round(op, 3)
        self.els.append({"path": body})

    def box(self, x, y, w, h, fill, sides="trbl", t=BORDER, edge=INK):
        """Filled box with ink borders on the given sides (inside the box)."""
        self.rect(x, y, w, h, fill)
        if "t" in sides:
            self.rect(x, y, w, t, edge)
        if "b" in sides:
            self.rect(x, y + h - t, w, t, edge)
        if "l" in sides:
            self.rect(x, y, t, h, edge)
        if "r" in sides:
            self.rect(x + w - t, y, t, h, edge)

    def arrow(self, x, cy, length, thick, color):
        """Right arrow (shaft + head) as native shapes; x = left, cy = centre."""
        hl = max(thick * 2.4, length * 0.38)
        hh = max(thick * 1.9, length * 0.36)
        self.rect(x, cy - thick / 2, length - hl * 0.4, thick, color)
        self.path(f"M{_r(x + length - hl)} {_r(cy - hh)} L{_r(x + length)} {_r(cy)} "
                  f"L{_r(x + length - hl)} {_r(cy + hh)} Z", color)

    # ---- text --------------------------------------------------------------
    def wrap(self, text, wpx, px, kind="reg", ls=0.0, upper=False):
        text = str(text).upper() if upper else str(text)
        words = text.split(" ")
        lines, cur = [], ""
        lim = wpx * WRAP_SAFETY
        for w in words:
            cand = (cur + " " + w) if cur else w
            if cur and model_width(cand, px, kind) + ls * len(cand) > lim:
                lines.append(cur)
                cur = w
            else:
                cur = cand
        if cur or not lines:
            lines.append(cur)
        return lines

    def tw(self, text, px, kind="reg", ls=0.0, upper=False):
        t = str(text).upper() if upper else str(text)
        return model_width(t, px, kind) + ls * len(t)

    def txt(self, content, x, y, w, px, lh, color, kind="reg", align="left", ls=0.0,
            upper=False, nowrap=False, force_lines=None, pad=16):
        """Place text in a CSS box (x, y, w); `lh` = CSS line height (px).
        Returns n_lines * lh."""
        content = str(content)
        if upper:
            content = content.upper()
        bold = _face(kind)
        if force_lines is not None:
            lines = force_lines
        elif nowrap:
            lines = [content]
        else:
            lines = self.wrap(content, w, px, kind, ls)
        n = len(lines)
        px_app = round(px)
        h1 = fm.single_line_height(px_app * 0.75, FONT, bold)
        y = y + DY_PX
        if self.compact and n > 1:
            self.els.append({"text": {
                "content": content, "size": round(px * 0.75, 2), "font": FONT,
                "bold": bold, "color": color, "align": align,
                "at": [_r(x - INSET_X[align]), _r(y + lh / 2 - h1 / 2)],
                "width": _r(w)}})
            return n * lh
        for i, ln in enumerate(lines):
            tgt = model_width(ln, px, kind) + ls * len(ln)     # browser width
            drawn = _tw(ln, px_app, bold)
            track = (tgt - drawn) / max(1, len(ln))            # px per char
            lw = tgt
            bw = lw * 1.06 + pad
            if align == "center":
                bx = x + w / 2 - bw / 2
            elif align == "right":
                bx = x + w - bw
            else:
                bx = x
            bx -= INSET_X[align]
            by = y + i * lh + lh / 2 - h1 / 2
            body = {"content": ln, "size": round(px * 0.75, 2), "font": FONT,
                    "bold": bold, "color": color, "align": align,
                    "at": [_r(bx), _r(by)], "width": _r(bw)}
            if abs(track) > 0.05:
                body["tracking"] = round(track * 0.75, 2)
            self.els.append({"text": body})
        return n * lh

    def pill(self, x, y, text, fg=WHITE, fill=INK):
        """Black label pill (11 px / 800 / 0.08em, padding 6 14). Returns (w, h)."""
        t = str(text).upper()
        w = self.tw(t, 11, "black", 0.88) + 28
        self.rect(x, y, w, 27, fill)
        self.txt(t, x + 14, y + 6, w - 28, 11, 15, fg, "black", ls=0.88,
                 nowrap=True)
        return w, 27

    def page(self):
        return {"background": WHITE, "elements": self.els}


def _hdr(P, title, label=None, caption=None):
    """Header band: 110.2 px, title left (36 px / 800), pill or caption right."""
    P.rect(0, 0, 1920, 107.2, WHITE)
    P.rect(0, 107.2, 1920, BORDER, INK)
    P.txt(title, 64, 32, 1792, 36, 43.2, INK, "black", ls=0.36, upper=True,
          nowrap=True)
    if label:
        w = P.tw(str(label).upper(), 11, "black", 0.88) + 28
        P.pill(1856 - w, 40.1, label)
    elif caption:
        t = str(caption).upper()
        w = P.tw(t, 13, "bold", 1.04)
        P.txt(t, 1856 - w, 45.1, w + 8, 13, 17, INK, "bold", ls=1.04, nowrap=True)
    return 110.2


def _extend(P, x, w, color, y0=None):
    """Extend a panel colour from the frame bottom to the canvas bottom."""
    y0 = P.FH if y0 is None else y0
    if y0 < 1080:
        P.rect(x, y0, w, 1080 - y0, color)


def _vline(P, x, y0, y1):
    P.rect(x - BORDER / 2, y0, BORDER, y1 - y0, INK)


# ============================================================ 1. cover =======
def build_cover(p):
    P = RP(p)
    FH = P.FH
    items = [str(i) for i in (p.get("items") or [])]
    n = len(items)
    hl = int(p.get("highlight", 2 if n > 2 else -1))
    # left pink panel
    P.rect(0, 0, 960, 1080, PINK)
    _vline(P, 958.5, 0, 1080)
    # brand row
    P.box(64, 64, 48, 48, WHITE)
    P.txt(p.get("mark", "RG"), 64, 64, 48, 18, 48, INK, "black", align="center",
          nowrap=True)
    P.txt(p.get("brand", "RAW GRID"), 124, 74.5, 300, 20, 27, INK, "black",
          ls=-0.4, nowrap=True)
    # cta (bottom)
    cta = p.get("cta", "")
    cta_top = FH - 64 - 27
    if cta:
        t = str(cta).upper()
        tw_ = P.tw(t, 11, "black", 0.88)
        w = 14 + 14.3 + tw_ + 14
        P.rect(64, cta_top, w, 27, INK)
        P.arrow(78, cta_top + 13.5, 11, 2, WHITE)
        P.txt(t, 92.3, cta_top + 6, tw_ + 8, 11, 15, WHITE, "black", ls=0.88,
              nowrap=True)
    # headline, centred between brand and cta
    lines = _lines(p["headline"])
    H = len(lines) * 100.8
    y = ((112 + cta_top) / 2) - H / 2
    for ln in lines:
        P.txt(ln, 64, y, 829, 96, 100.8, INK, "black", ls=-1.92, upper=True,
              nowrap=True)
        y += 100.8
    # right list
    if n:
        c = (FH - BORDER * (n - 1)) / n
        for i, it in enumerate(items):
            top = i * (c + BORDER)
            if i == hl:
                P.rect(960, top, 960, c + (BORDER if i < n - 1 else 0), GREEN)
            if i < n - 1:
                P.rect(960, top + c, 960, BORDER, INK)
            P.arrow(1008, top + c / 2, 20, 3, INK)
            P.txt(it, 1048.2, top, 800, 28, c, INK, "black", ls=0.56, upper=True,
                  nowrap=True)
        if hl == n - 1:
            _extend(P, 960, 960, GREEN)
    return P.page()


# ============================================================ 2. split =======
def build_split(p):
    P = RP(p)
    FH = P.FH
    P.rect(0, 0, 864, 1080, WHITE)
    _vline(P, 862.5, 0, 1080)
    lab, title, text = p.get("label", ""), p["title"], p.get("text", "")
    tl = P.wrap(title, 733, 64, "black", -0.64, True)
    bl = P.wrap(text, 420, 20, "reg") if text else []
    H = (17 + 48 if lab else 0) + len(tl) * 70.4 + (24 + len(bl) * 32 if bl else 0)
    y = (FH - H) / 2
    if lab:
        P.rect(64, y + 6.5, 60, 4, INK)
        P.txt(str(lab).upper(), 140, y, 600, 13, 17, INK, "bold", ls=1.04,
              nowrap=True)
        y += 17 + 48
    P.txt(title, 64, y, 733, 64, 70.4, INK, "black", ls=-0.64, upper=True,
          force_lines=tl)
    y += len(tl) * 70.4
    if bl:
        y += 24
        P.txt(text, 64, y, 420, 20, 32, INK, "reg", force_lines=bl)
    blocks = p["blocks"]
    nb = len(blocks)
    bh = FH / nb
    for i, b in enumerate(blocks):
        top = i * bh
        col = _tone(b.get("tone"), "green" if i == 1 else "white")
        last = i == nb - 1
        P.rect(864, top, 1056, bh + (1080 - FH if last else 0), col)
        if not last:
            P.rect(864, top + bh - BORDER, 1056, BORDER, INK)
        inner = bh - (0 if last else BORDER)
        bt = P.wrap(b.get("text", ""), 960, 20, "reg") if b.get("text") else []
        content = 120 + (8 + 28.6) + (12 + len(bt) * 32 if bt else 0)
        yy = top + (inner - content) / 2
        P.txt(b["value"], 912, yy, 960, 120, 120, INK, "black", ls=-4.8,
              nowrap=True)
        yy += 120 + 8
        P.txt(b["label"], 912, yy, 960, 22, 28.6, INK, "bold", ls=0.88,
              upper=True, nowrap=True)
        yy += 28.6
        if bt:
            yy += 12
            P.txt(b["text"], 912, yy, 960, 20, 32, _mix(INK, col, 0.7), "reg",
                  force_lines=bt)
    return P.page()


# ============================================================ 3. bars ========
def build_bars(p):
    P = RP(p)
    FH = P.FH
    hh = _hdr(P, p["title"], p.get("label"))
    bh = FH - hh
    # column divider
    _vline(P, 958.5, hh, 1080)
    bars = p["bars"]
    n = len(bars)
    ct = p.get("chart_title", "")
    H = (28.6 + 24 if ct else 0) + n * 74
    y = hh + (bh - H) / 2
    if ct:
        P.txt(ct, 48, y, 861, 22, 28.6, INK, "bold", ls=0.88, upper=True,
              nowrap=True)
        y += 28.6 + 24
    tones = ("pink", "green", "black")
    for i, b in enumerate(bars):
        P.txt(b["label"], 48, y, 861, 12, 16, INK, "bold", ls=0.72, upper=True,
              nowrap=True)
        ty = y + 22
        P.box(48, ty, 861, 32, WHITE)
        v = float(b["value"])
        tone = b.get("tone") or tones[i % 3]
        col = _tone(tone)
        fw = 855 * v / 100.0
        P.rect(51, ty + 3, fw, 26, col)
        disp = b.get("display") or f"{v:g}%"
        P.txt(disp, 61, ty + 3, 400, 12, 26, WHITE if col == INK else INK,
              "black", nowrap=True)
        y += 74
    stats = p.get("stats") or []
    ns = len(stats)
    if ns:
        tot = ns * 142 + (ns - 1) * 32
        y = hh + (bh - tot) / 2
        for s in stats:
            col = _tone(s.get("tone"), "white")
            P.box(1008, y, 864, 142, col)
            P.txt(s["value"], 1039, y + 31, 802, 56, 56, INK, "black",
                  nowrap=True)
            P.txt(s["label"], 1039, y + 95, 802, 12, 16, INK, "bold", ls=0.72,
                  upper=True, nowrap=True)
            y += 142 + 32
    return P.page()


# ============================================================ 4. grid ========
def build_grid(p):
    P = RP(p)
    FH = P.FH
    hh = _hdr(P, p["title"], None, p.get("caption"))
    cards = p["cards"]
    rh = (FH - hh) / 2
    spec = [("rb", "white"), ("b", "green"), ("r", "pink"), ("", "gray")]
    roman = ["I", "II", "III", "IV"]
    for i, c in enumerate(cards[:4]):
        col_i, row_i = i % 2, i // 2
        x, y = col_i * 960, hh + row_i * rh
        sides, tone = spec[i]
        col = _tone(c.get("tone"), tone)
        ext = row_i == 1
        P.rect(x, y, 960, rh + (1080 - FH if ext else 0), col)
        if "r" in sides:
            P.rect(x + 957, y, 3, rh + (1080 - FH if ext else 0), INK)
        if "b" in sides:
            P.rect(x, y + rh - 3, 960, 3, INK)
        bw = 960 - (3 if "r" in sides else 0) - 96
        px0 = x + 48
        P.txt(f"{i + 1:02d}", px0, y + 48, 300, 72, 72, _mix(INK, col, 0.35),
              "black", nowrap=True)
        ix = x + 960 - (3 if "r" in sides else 0) - 48 - 48
        P.box(ix, y + 48, 48, 48, WHITE)
        P.txt(c.get("icon") or roman[i], ix, y + 48, 48, 20, 48, INK, "black",
              align="center", nowrap=True)
        bl = P.wrap(c.get("text", ""), bw, 20, "reg")
        bottom = y + rh - (3 if "b" in sides else 0) - 48
        ty = bottom - (28.6 + 10 + len(bl) * 32)
        P.txt(c["title"], px0, ty, bw, 22, 28.6, INK, "bold", ls=0.88, upper=True,
              nowrap=True)
        P.txt(c.get("text", ""), px0, ty + 38.6, bw, 20, 32, INK, "reg",
              force_lines=bl)
    return P.page()


# ============================================================ 5. image =======
def build_image(p):
    P = RP(p)
    FH = P.FH
    P.rect(0, 0, 1056, 1080, INK)
    px_, py_, pw, ph = 105.6, FH * 0.15, 844.8, FH * 0.70
    if p.get("src"):
        P.els.append({"image": {"src": p["src"], "at": [_r(px_), _r(py_)],
                                "width": _r(pw), "height": _r(ph)}})
    edge = _mix(WHITE, INK, 0.6)
    for rx, ry, rw, rh in ((px_, py_, pw, 4), (px_, py_ + ph - 4, pw, 4),
                           (px_, py_, 4, ph), (px_ + pw - 4, py_, 4, ph)):
        P.rect(rx, ry, rw, rh, edge)
    if not p.get("src"):
        P.txt(p.get("image_label", "[ Image Placeholder ]"), px_, py_ + ph / 2 - 9.5,
              pw, 14, 19, edge, "bold", align="center", ls=1.4, upper=True,
              nowrap=True)
    x = 1120
    badge = p.get("badge", "")
    title = p["title"]
    paras = [str(t) for t in (p.get("paragraphs") or [])]
    tl = P.wrap(title, 736, 64, "black", -0.64, True)
    pls = [P.wrap(t, 736, 20, "reg") for t in paras]
    H = (27 + 40 if badge else 0) + len(tl) * 70.4 + 20
    for i, ls_ in enumerate(pls):
        H += len(ls_) * 32 + (20 if i < len(pls) - 1 else 0)
    H += 32 + 4 if paras else 4
    y = (FH - H) / 2
    if badge:
        P.pill(x, y, badge)
        y += 27 + 40
    P.txt(title, x, y, 736, 64, 70.4, INK, "black", ls=-0.64, upper=True,
          force_lines=tl)
    y += len(tl) * 70.4 + 20
    for i, (t, ls_) in enumerate(zip(paras, pls)):
        col = INK if i == 0 else _mix(INK, WHITE, 0.7)
        P.txt(t, x, y, 736, 20, 32, col, "reg", force_lines=ls_)
        y += len(ls_) * 32 + 20
    y += 12
    P.rect(x, y, 60, 4, INK)
    return P.page()


# ============================================================ 6. steps =======
def build_steps(p):
    P = RP(p)
    FH = P.FH
    hh = _hdr(P, p["title"])
    steps = p["steps"]
    n = len(steps)
    c = (1792 - BORDER * (n - 1)) / n
    default = [None] * (n - 2) + ["green", "pink"] if n >= 3 else [None] * n
    x = 64.0
    for i, s in enumerate(steps):
        w = c + (BORDER if i > 0 else 0)
        tone = s.get("tone") or default[i]
        col = _tone(tone, "white")
        if tone:
            P.rect(x, hh, w, 1080 - hh, col)
        if i > 0:
            P.rect(x, hh, BORDER, 1080 - hh, INK)
        ix = x + (BORDER if i > 0 else 0) + 28
        iw = c - 56
        P.txt(f"{i + 1:02d}", ix, hh + 48, iw, 80, 80, _mix(INK, col, 0.2),
              "black", nowrap=True)
        P.txt(s["title"], ix, hh + 48 + 80 + 28, iw, 22, 28.6, INK, "bold",
              ls=0.88, upper=True, nowrap=True)
        P.txt(s.get("text", ""), ix, hh + 48 + 80 + 28 + 28.6 + 12, iw, 20, 32,
              INK, "reg")
        x += w
    # connectors (drawn last, on top of the borders)
    x = 64.0
    for i, s in enumerate(steps[:-1]):
        w = c + (BORDER if i > 0 else 0)
        right = x + w
        cx = right + 18 - 32
        P.box(cx, hh + 64, 32, 32, INK)
        P.arrow(cx + 8, hh + 64 + 16, 15, 2.4, WHITE)
        x += w
    return P.page()


# ============================================================ 7. donut =======
def build_donut(p):
    P = RP(p)
    FH = P.FH
    _vline(P, 958.5, 0, 1080)
    segs = p["segments"]
    S = 320.0
    cx = 478.5
    legend_h = 17
    tot = S + 40 + legend_h
    top = (FH - tot) / 2
    cy = top + S / 2
    k = S / 200
    ro, ri = 92 * k, 68 * k
    a0 = 0.0
    for sg in segs:
        v = float(sg["value"])
        a1 = a0 + 360.0 * v / 100.0
        P.path(sector_d(cx, cy, ro, ro - 24 * k, a0, a1), _tone(sg.get("tone")))
        a0 = a1
    P.path(sector_d(cx, cy, 68 * k + 0.75 * k, 68 * k - 0.75 * k, 0, 360), INK, 0.1)
    P.txt(p.get("center_value", ""), cx - 150, cy - 35.5 + 0.0, 300, 52, 52, INK,
          "black", align="center", nowrap=True)
    P.txt(str(p.get("center_label", "")).upper(), cx - 150, cy + 20.5, 300, 11, 15,
          INK, "bold", align="center", ls=0.66, nowrap=True)
    # legend
    ws = [16 + 8 + P.tw(str(s["label"]).upper(), 13, "bold") for s in segs]
    x = cx - (sum(ws) + 24 * (len(ws) - 1)) / 2
    ly = top + S + 40
    for s, w in zip(segs, ws):
        P.box(x, ly + 0.5, 16, 16, _tone(s.get("tone")))
        P.txt(str(s["label"]).upper(), x + 24, ly, w, 13, 17, INK, "bold",
              nowrap=True)
        x += w + 24
    # metric rows
    mets = p["metrics"]
    n = len(mets)
    c = (FH - BORDER * (n - 1)) / n
    default = [None, "green", None, "pink", None]
    for i, m in enumerate(mets):
        top_i = i * (c + BORDER)
        tone = m.get("tone") or default[i % 5]
        col = _tone(tone, "white")
        last = i == n - 1
        hrow = c + (0 if last else BORDER) + (1080 - FH if last else 0)
        if tone:
            P.rect(960, top_i, 960, hrow, col)
        if not last:
            P.rect(960, top_i + c, 960, BORDER, INK)
        mid = top_i + c / 2
        nw = max(120, P.tw(str(m["value"]), 56, "black"))
        P.txt(m["value"], 1024, mid - 37, nw + 20, 56, 74, INK, "black",
              nowrap=True)
        ix = 1024 + nw + 32
        P.txt(m["title"], ix, mid - 24.8, 600, 22, 28.6, INK, "bold", ls=0.88,
              upper=True, nowrap=True)
        P.txt(m.get("text", ""), ix, mid - 24.8 + 28.6 + 4, 700, 13, 17, INK,
              "bold", ls=1.04, upper=True, nowrap=True)
    return P.page()


# ============================================================ 8. statement ===
def build_statement(p):
    P = RP(p)
    FH = P.FH
    stats = p["stats"]
    n = len(stats)
    bh = 140
    top_h = FH - bh
    P.rect(0, 0, 1920, top_h, GREEN)
    P.rect(0, top_h - BORDER, 1920, BORDER, INK)
    P.txt('"', 64, 40, 300, 160, 160, _mix(INK, GREEN, 0.15), "black", nowrap=True)
    tl = P.wrap(p["text"], 900, 64, "black", -0.64, True)
    H = len(tl) * 70.4 + 24 + 4
    y = (top_h - BORDER - H) / 2
    P.txt(p["text"], 64, y, 900, 64, 70.4, INK, "black", ls=-0.64, upper=True,
          force_lines=tl)
    P.rect(64, y + len(tl) * 70.4 + 24, 60, 4, INK)
    cw = 1920 / n
    default = ["white", "pink", "gray", "black"]
    for i, s in enumerate(stats):
        x = i * cw
        col = _tone(s.get("tone"), default[i % 4])
        P.rect(x, top_h, cw, 1080 - top_h, col)
        if i < n - 1:
            P.rect(x + cw - BORDER, top_h, BORDER, 1080 - top_h, INK)
        fg = WHITE if col == INK else INK
        yy = top_h + (bh - 69) / 2
        P.txt(s["value"], x, yy, cw, 36, 48, fg, "black", align="center",
              nowrap=True)
        P.txt(str(s["label"]).upper(), x, yy + 52, cw, 13, 17, fg, "bold",
              align="center", ls=1.04, nowrap=True)
    return P.page()


# ============================================================ 9. table =======
def build_table(p):
    P = RP(p)
    hh = _hdr(P, p["title"], p.get("label"))
    cols = [str(c) for c in p["columns"]]
    rows = [[str(c) for c in r] for r in p["rows"]]
    nc = len(cols)
    # auto table layout: extra width shared in proportion to max-content widths
    mc = []
    for j in range(nc):
        w = P.tw(cols[j], 14, "black", 0.84, True)
        for r in rows:
            w = max(w, P.tw(r[j], 17, "semi"))
        mc.append(w + 43)
    tot = 1789.0
    widths = [tot * m / sum(mc) for m in mc]
    x0, y0 = 64.0, 158.2
    th_h, tr_h = 62.0, 65.0
    H = 3 + th_h + len(rows) * tr_h
    P.rect(x0, y0, 1792, H, INK)
    xs = [65.5]
    for w in widths:
        xs.append(xs[-1] + w)
    # header cells
    for j in range(nc):
        P.txt(cols[j], xs[j] + 21.5, y0 + 1.5 + 21.5, widths[j], 14, 19,
              WHITE, "black", ls=0.84, upper=True, nowrap=True)
    ry = y0 + 1.5 + th_h
    for i, r in enumerate(rows):
        col = GRAY if i % 2 == 1 else WHITE
        for j in range(nc):
            P.rect(xs[j] + 1.5, ry + 1.5, widths[j] - 3, tr_h - 3, col)
            P.txt(r[j], xs[j] + 21.5, ry + 21.5, widths[j], 17, 22, INK, "semi",
                  nowrap=True)
        ry += tr_h
    return P.page()


# ============================================================ 10. closing ====
def build_closing(p):
    P = RP(p)
    FH = P.FH
    P.rect(0, 0, 960, 1080, PINK)
    _vline(P, 958.5, 0, 1080)
    lines = _lines(p["title"])
    text = p.get("text", "")
    bl = P.wrap(text, 380, 20, "reg") if text else []
    cta = p.get("cta", "")
    H = len(lines) * 100.8 + (24 + len(bl) * 32 if bl else 0)
    H += (32 + 27 if cta else 0)
    y = (FH - H) / 2
    for ln in lines:
        P.txt(ln, 64, y, 829, 96, 100.8, INK, "black", ls=-1.92, upper=True,
              nowrap=True)
        y += 100.8
    if bl:
        y += 24
        P.txt(text, 64, y, 380, 20, 32, INK, "reg", force_lines=bl)
        y += len(bl) * 32
    if cta:
        y += 32
        t = str(cta).upper()
        tw_ = P.tw(t, 11, "black", 0.88)
        w = 14 + 14.3 + tw_ + 14
        P.rect(64, y, w, 27, INK)
        P.arrow(78, y + 13.5, 11, 2, WHITE)
        P.txt(t, 92.3, y + 6, tw_ + 8, 11, 15, WHITE, "black", ls=0.88, nowrap=True)
    # right column
    btn = p.get("buttons") or []
    bh = 100
    top_h = FH - bh if btn else FH
    P.rect(960, 0, 960, 1080, WHITE)
    heading = p.get("heading", "")
    contacts = p.get("contact") or []
    Hc = (43.2 + 20 if heading else 0) + len(contacts) * 32 + max(0, len(contacts) - 1) * 8
    yy = (top_h - (BORDER if btn else 0) - Hc) / 2
    if heading:
        P.txt(heading, 1024, yy, 832, 36, 43.2, INK, "black", ls=0.36, upper=True,
              nowrap=True)
        yy += 43.2 + 20
    for c in contacts:
        lab = str(c["label"]) + ":"
        lw = P.tw(lab, 20, "bold")
        P.txt(lab, 1024, yy, lw + 8, 20, 32, INK, "bold", nowrap=True, pad=2)
        P.txt(c["value"], 1024 + lw + 5.5, yy, 800, 20, 32, INK, "reg",
              nowrap=True)
        yy += 32 + 8
    if btn:
        P.rect(960, top_h - BORDER, 960, BORDER, INK)
        n = len(btn)
        bw = 960 / n
        default = ["green", "black"]
        for i, b in enumerate(btn):
            x = 960 + i * bw
            col = _tone(b.get("tone"), default[i % 2])
            P.rect(x, top_h, bw, 1080 - top_h, col)
            if i < n - 1:
                P.rect(x + bw - BORDER, top_h, BORDER, 1080 - top_h, INK)
            fg = WHITE if col == INK else INK
            P.txt(str(b["label"]).upper(), x, top_h, bw, 13, bh, fg, "black",
                  align="center", ls=0.52, nowrap=True)
    return P.page()


# ------------------------------------------------------------ registry -------
_COMMON = {"compact": {"default": False}, "frame": {"default": 880}}


def _t(desc, builder, params, validate=None):
    ps = dict(_COMMON)
    ps.update(params)
    return {"description": desc, "params": ps,
            "builder": lambda p, _b=builder: _b(p), "validate": validate}


def _frame(p, where, errs):
    try:
        f = float(p.get("frame", 880))
        if not 600 <= f <= 1080:
            errs.append(f"{where}: frame must be 600-1080 (text below 880 hits "
                        "the toolbar)")
    except (TypeError, ValueError):
        errs.append(f"{where}: frame must be a number")


def _list(p, key, lo, hi, where, errs, keys=()):
    v = p.get(key)
    if not isinstance(v, list) or not (lo <= len(v) <= hi):
        errs.append(f"{where}: '{key}' must be a list of {lo}-{hi} items")
        return
    for i, it in enumerate(v, 1):
        if keys and (not isinstance(it, dict) or any(k not in it for k in keys)):
            errs.append(f"{where}: {key}[{i}] needs {list(keys)}")


def _v_plain(p, where):
    e = []; _frame(p, where, e); return e


def _v_cover(p, where):
    e = []; _frame(p, where, e)
    if p.get("items"):
        _list(p, "items", 2, 9, where, e)
    return e


def _v_split(p, where):
    e = []; _frame(p, where, e); _list(p, "blocks", 1, 3, where, e, ("value", "label")); return e


def _v_bars(p, where):
    e = []; _frame(p, where, e); _list(p, "bars", 2, 6, where, e, ("label", "value"))
    if p.get("stats"):
        _list(p, "stats", 1, 4, where, e, ("value", "label"))
    return e


def _v_grid(p, where):
    e = []; _frame(p, where, e); _list(p, "cards", 4, 4, where, e, ("title",)); return e


def _v_steps(p, where):
    e = []; _frame(p, where, e); _list(p, "steps", 2, 5, where, e, ("title",)); return e


def _v_donut(p, where):
    e = []; _frame(p, where, e)
    _list(p, "segments", 2, 4, where, e, ("label", "value"))
    _list(p, "metrics", 2, 5, where, e, ("value", "title"))
    s = sum(float(x.get("value", 0)) for x in (p.get("segments") or [])
            if isinstance(x, dict))
    if s > 100.01:
        e.append(f"{where}: segment values sum to {s:g} (> 100)")
    return e


def _v_statement(p, where):
    e = []; _frame(p, where, e); _list(p, "stats", 2, 4, where, e, ("value", "label")); return e


def _v_table(p, where):
    e = []; _frame(p, where, e)
    _list(p, "columns", 2, 5, where, e)
    _list(p, "rows", 1, 9, where, e)
    nc = len(p.get("columns") or [])
    for i, r in enumerate(p.get("rows") or [], 1):
        if not isinstance(r, list) or len(r) != nc:
            e.append(f"{where}: rows[{i}] needs {nc} cells")
    return e


TEMPLATES = {
    "rawgrid_cover": _t("Raw Grid: pink brand/headline panel left, ruled city list "
                        "right (one row highlighted)", build_cover,
                        {"headline": {"required": True}, "brand": {"default": "RAW GRID"},
                         "mark": {"default": "RG"}, "cta": {"default": ""},
                         "items": {"default": []}, "highlight": {"default": 2}},
                        _v_cover),
    "rawgrid_split": _t("Raw Grid: ruled text column left, 1-3 stacked big-number "
                        "blocks right", build_split,
                        {"title": {"required": True}, "label": {"default": ""},
                         "text": {"default": ""}, "blocks": {"required": True}},
                        _v_split),
    "rawgrid_bars": _t("Raw Grid: header band, horizontal bar tracks left (values "
                       "0-100) + stat boxes right", build_bars,
                       {"title": {"required": True}, "label": {"default": ""},
                        "chart_title": {"default": ""}, "bars": {"required": True},
                        "stats": {"default": []}}, _v_bars),
    "rawgrid_grid": _t("Raw Grid: header band over a 2x2 ruled card grid with big "
                       "faint numerals and roman icons", build_grid,
                       {"title": {"required": True}, "caption": {"default": ""},
                        "cards": {"required": True}}, _v_grid),
    "rawgrid_image": _t("Raw Grid: black image panel (placeholder or `src`) left, "
                        "badge + headline + paragraphs right", build_image,
                        {"title": {"required": True}, "badge": {"default": ""},
                         "paragraphs": {"default": []}, "src": {"default": ""},
                         "image_label": {"default": "[ Image Placeholder ]"}},
                        _v_plain),
    "rawgrid_steps": _t("Raw Grid: 2-5 ruled process columns with faint numerals "
                        "and arrow connectors", build_steps,
                        {"title": {"required": True}, "steps": {"required": True}},
                        _v_steps),
    "rawgrid_donut": _t("Raw Grid: donut chart + legend left, 2-5 ruled metric "
                        "rows right", build_donut,
                        {"segments": {"required": True},
                         "metrics": {"required": True},
                         "center_value": {"default": ""},
                         "center_label": {"default": ""}}, _v_donut),
    "rawgrid_statement": _t("Raw Grid: sage statement panel with faint quote mark "
                            "over a band of 2-4 coloured stat cells",
                            build_statement, {"text": {"required": True},
                                              "stats": {"required": True}},
                            _v_statement),
    "rawgrid_table": _t("Raw Grid: header band + heavy-ruled comparison table "
                        "(black header, striped rows)", build_table,
                        {"title": {"required": True}, "label": {"default": ""},
                         "columns": {"required": True}, "rows": {"required": True}},
                        _v_table),
    "rawgrid_closing": _t("Raw Grid: pink call-to-action left, contact list + two "
                          "button blocks right", build_closing,
                          {"title": {"required": True}, "text": {"default": ""},
                           "cta": {"default": ""}, "heading": {"default": ""},
                           "contact": {"default": []}, "buttons": {"default": []}},
                          _v_plain),
}
