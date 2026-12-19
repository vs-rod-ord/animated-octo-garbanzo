"""Opt-in "Cartesian" templates (`cartesian_*`): a faithful port of the
cartesian design from beautiful-html-templates (zarazhangrui, MIT).

Geometry is measured, not guessed: the real HTML was rendered at 1920x1080 in a
browser (Playwright; getBoundingClientRect on every element, Range rects per text
line, Chart.js chartArea/tick/bar positions) and re-derived here as flow
arithmetic, so other text lengths re-centre the way the CSS would.

Fonts: the design uses Playfair Display (headlines, numerals) and Inter (body,
labels). BOTH are in the DSL's metric set and bundled in myViewBoard on Windows
(measured widths agree with the browser to within ~1 %), so there is NO font
substitution and no size scaling. Playfair and Inter are not on Android.

Paragraphs are emitted one text box PER LINE at the CSS line-height (the app's
native line pitch is ~25 % tighter than the HTML's 1.6). Pass `compact: true` for
ordinary wrapped boxes instead.

Hairlines: the HTML uses 1 px lines at ~40-100 % strength; here they are 2 px
bands (so they survive rasterisation) in the same taupe, rings use fill-opacity.

Not ported (HTML-only chrome): nav dots, prev/next arrows, slide counter,
transitions, Chart.js animation and hover.
Deliberate differences: the line chart is 725 px tall instead of 875 px (the
HTML chart runs to y=1037, below the toolbar line; its x labels and legend would
be unreadable there), and the statement slide's decorative ring is clipped to
the canvas (OLF does not clip elements that extend off the page).
"""
import math

from . import font_metrics as fm
from .paths import arc_pt, circle_d, sector_d

# ------------------------------------------------------------- palette ------
BG, BG2 = "#EDE8E0", "#E2DBD1"
INK, TXT2, ACC, LINE = "#1A1A1A", "#5A5A5A", "#8A8178", "#B8B0A4"
WHITE = "#FFFFFF"
SERIF, SANS = "Playfair Display", "Inter"
ROLE = {"serif": SERIF, "sans": SANS}

#: Vertical nudge (px, NOT proportional to size) added to every text box so glyphs
#: sit where the browser put them. Re-measured 2026-10-13 from the app's own
#: thumbnails of Cartesian_Gallery (saved by the app): the app draws text a
#: near-constant ~6-7 px higher than "box top + font ascent" at every size
#: (Inter 11 px needs 7.0, 16 px 6.7, 28 px 6.5, 32 px 6.7; Playfair 88 px 5.9,
#: 160 px 5.2). The earlier em-proportional guess left small text 3-5 px high.
DY_PX = {"serif": 5.5, "sans": 6.7}
#: The app also insets text from its box: left-aligned ink starts ~4 px right of
#: the box edge, centred text is ~2 px right of centre, right-aligned ~0.
INSET_X = {"left": 4.0, "center": 2.0, "right": 0.0}
#: Wrapped text breaks a little before the limit (app vs browser sub-pixel).
WRAP_SAFETY = 0.985
#: Chart.js y-axis width = widest tick label + this (fitted to the measured
#: chartArea.left of both HTML charts: 41.75 and 48.16).
AXIS_PAD = 24.3


def _mix(fg, bg, a):
    f = [int(fg[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(bg[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x * a + y * (1 - a)):02X}" for x, y in zip(f, b))


def _r(v):
    return round(v, 1)


def _split_lines(v):
    if isinstance(v, (list, tuple)):
        return [str(x) for x in v]
    return [s for s in str(v).replace("\\n", "|").replace("\n", "|").split("|")]


def _nice_step(vmax):
    """Chart.js-like tick step: smallest 1/2/2.5/5 x 10^k with <= 9 intervals."""
    for e in range(-3, 7):
        for m in (1, 2, 2.5, 5):
            s = m * 10 ** e
            if vmax / s <= 9 + 1e-9:
                return s
    return 1


def _fmt(v, step):
    if v == 0:
        return "0"
    dec = 0
    s = f"{step:.6f}".rstrip("0")
    if "." in s:
        dec = len(s.split(".")[1])
    return f"{v:.{dec}f}"


# ------------------------------------------------------------------ page ----
class CP:
    """Accumulates Layer-2 elements for one cartesian page."""

    def __init__(self, p):
        self.compact = bool(p.get("compact"))
        self.els = []
        self.hair = _mix(LINE, BG, 0.85)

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

    def poly_d(self, quads):
        return " ".join("M" + " L".join(f"{_r(x)} {_r(y)}" for x, y in q) + " Z"
                        for q in quads)

    def line(self, x1, y1, x2, y2, color, w=2):
        self.els.append({"line": {"from": [_r(x1), _r(y1)], "to": [_r(x2), _r(y2)],
                                  "color": color, "width": w}})

    def hline(self, x, y, w, color=None, t=2):
        """Horizontal hairline whose 1 px CSS line has its TOP edge at y."""
        self.rect(x, y + 0.5 - t / 2, w, t, color or self.hair)

    def disc(self, cx, cy, r, fill, op=1.0):
        self.path(circle_d(cx, cy, r), fill, op)

    def ring(self, cx, cy, r, op=1.0, color=LINE, t=2):
        """Solid circle outline (CSS 1 px border, outer radius r)."""
        self.path(sector_d(cx, cy, r + 0.5, r + 0.5 - t, 0, 360), color, op)

    def ring_clipped(self, cx, cy, r, op, color=LINE, t=2):
        """Like ring() but only the parts inside the 1920x1080 canvas."""
        ro, ri = r + 0.5, r + 0.5 - t
        quads, step = [], 1.0
        n = int(360 / step)
        for k in range(n):
            a0, a1 = k * step, (k + 1) * step + 0.15
            pts = [arc_pt(cx, cy, ro, a0), arc_pt(cx, cy, ro, a1),
                   arc_pt(cx, cy, ri, a1), arc_pt(cx, cy, ri, a0)]
            if all(0 <= x <= 1920 and 0 <= y <= 1080 for x, y in pts):
                quads.append(pts)
        self.path(self.poly_d(quads), color, op)

    def ring_dashed(self, cx, cy, r, op, color=LINE, t=2, dash=6, gap=6):
        ro, ri = r + 0.5, r + 0.5 - t
        n = max(8, round(2 * math.pi * r / (dash + gap)))
        da = 360.0 / n
        span = da * dash / (dash + gap)
        quads = []
        for k in range(n):
            a0 = k * da
            a1 = a0 + span
            quads.append([arc_pt(cx, cy, ro, a0), arc_pt(cx, cy, ro, a1),
                          arc_pt(cx, cy, ri, a1), arc_pt(cx, cy, ri, a0)])
        self.path(self.poly_d(quads), color, op)

    def frame(self, x, y, w, h, fill, edge=None, t=2):
        """Box with a 1 px CSS border (drawn t px) and a flat fill."""
        self.rect(x, y, w, h, edge or self.hair)
        self.rect(x + t, y + t, w - 2 * t, h - 2 * t, fill)

    # ---- text --------------------------------------------------------------
    def tw(self, text, px, role="sans", bold=False, track=0.0):
        """Width (px) the text has at CSS size px (+ letter-spacing)."""
        return fm.text_width(text, px * 0.75, ROLE[role], bold) * 4 / 3 \
            + track * len(text)

    def wrap(self, text, wpx, px, role="sans", bold=False):
        return fm.wrap_lines(str(text), px * 0.75, wpx * WRAP_SAFETY,
                             ROLE[role], bold)

    def txt(self, content, x, y, w, px, lh, color, role="sans", bold=False,
            align="left", track=0.0, upper=False, nowrap=False,
            force_lines=None, pad=16):
        """Place text in a CSS box (x, y, w); `lh` = CSS line height (px).
        Returns the CSS block height (n_lines * lh)."""
        content = str(content)
        if upper:
            content = content.upper()
        font = ROLE[role]
        if force_lines is not None:
            lines = force_lines
        elif nowrap:
            lines = [content]
        else:
            lines = fm.wrap_lines(content, px * 0.75, w * WRAP_SAFETY, font, bold)
        n = len(lines)
        px_app = round(px)                      # the app stores whole px
        pt = px * 0.75
        h1 = fm.single_line_height(px_app * 0.75, font, bold)
        y = y + DY_PX[role]
        if self.compact and n > 1:
            self.els.append({"text": {
                "content": content, "size": round(pt, 2), "font": font,
                "bold": bold, "color": color, "align": align,
                "at": [_r(x - INSET_X[align]), _r(y + lh / 2 - h1 / 2)],
                "width": _r(w)}})
            return n * lh
        for i, ln in enumerate(lines):
            lw = fm.text_width(ln, px_app * 0.75, font, bold) * 4 / 3 \
                + track * len(ln)
            bw = lw * 1.06 + pad
            if align == "center":
                bx = x + w / 2 - bw / 2
            elif align == "right":
                bx = x + w - bw
            else:
                bx = x
            bx -= INSET_X[align]
            by = y + i * lh + lh / 2 - h1 / 2
            body = {"content": ln, "size": round(pt, 2), "font": font,
                    "bold": bold, "color": color, "align": align,
                    "at": [_r(bx), _r(by)], "width": _r(bw)}
            if track:
                body["tracking"] = round(track * 0.75, 2)
            self.els.append({"text": body})
        return n * lh

    def label(self, text, x, y, w, align="left"):
        """Uppercase Inter 12 / 3 px tracking, accent taupe. Returns 15."""
        self.txt(text, x, y, w, 12, 15, ACC, "sans", align=align, track=3,
                 upper=True, nowrap=True)
        return 15

    def page(self):
        return {"background": BG, "elements": self.els}


# ================================================================ geometry ====
PX0, CW = 76.8, 1766.4          # content left edge / width (4vw padding)


def _title_h(P, text, w, px, lh, bold=False):
    lines = P.wrap(text, w, px, "serif", bold)
    return lines, len(lines) * lh


# ============================================================ 1. title =======
def build_title(p):
    P = CP(p)
    lab, sub = p.get("label", ""), p.get("subtitle", "")
    tl, th = _title_h(P, p["title"], 1248, 88, 96.8)
    sl = P.wrap(sub, 768, 20.8) if sub else []
    H = (15 + 32.4 if lab else 0) + th + (21.6 + len(sl) * 33.28 if sub else 0)
    # decoration: 576 px ring bottom-right (right 5vw, bottom 10vh) + dashed 80 %
    P.ring(1536, 684, 288, 0.4)
    P.ring_dashed(1536, 684, 229.6, 0.4)
    y = (1080 - H) / 2
    if lab:
        P.label(lab, PX0, y, 1248)
        y += 15 + 32.4
    P.txt(p["title"], PX0, y, 1248, 88, 96.8, INK, "serif", force_lines=tl)
    y += th
    if sub:
        y += 21.6
        P.txt(sub, PX0, y, 768, 20.8, 33.28, TXT2, "sans", force_lines=sl)
    return P.page()


# ============================================================ 2. agenda ======
def build_agenda(p):
    P = CP(p)
    items = [str(i["label"] if isinstance(i, dict) else i) for i in p["items"]]
    n = len(items)
    colw = (CW - 115.2) / 2
    tl, th = _title_h(P, p["title"], colw, 48, 52.8)
    pl = P.wrap(p["text"], 576, 17.6) if p.get("text") else []
    h = (15 if p.get("label") else 0) + th + (32.4 + len(pl) * 28.16 if pl else 0)
    y = 540 - h / 2
    if p.get("label"):
        P.label(p["label"], PX0, y, colw)
        y += 15
    P.txt(p["title"], PX0, y, colw, 48, 52.8, INK, "serif", force_lines=tl)
    y += th
    if pl:
        y += 32.4
        P.txt(p["text"], PX0, y, 576, 17.6, 28.16, TXT2, "sans", force_lines=pl)
    rx = PX0 + colw + 115.2
    top = 540 - n * 82.6 / 2
    for i, it in enumerate(items):
        t = top + i * 82.6
        P.txt(f"{i + 1:02d}", rx, t + 21.6, 57.6, 24, 38.4, ACC, "serif",
              nowrap=True)
        P.txt(it, rx + 96, t + 30, colw - 96, 17.6, 28.16, TXT2, "sans",
              nowrap=True)
        P.hline(rx, t + 81.6, colw)
    return P.page()


# =========================================================== 3. statement ====
def build_statement(p):
    P = CP(p)
    lines = P.wrap(p["text"], 1152, 48, "serif")
    att = p.get("attribution", "")
    H = 80 + 21.6 + len(lines) * 52.8 + (32.4 + 16 if att else 0)
    top = (1080 - H) / 2
    P.ring_clipped(192, 492, 384, 0.2)
    P.txt('"', 384, top, 1152, 80, 80, _mix(LINE, BG, 0.5), "serif",
          align="center", nowrap=True)
    y = top + 80 + 21.6
    P.txt(p["text"], 384, y, 1152, 48, 52.8, INK, "serif", align="center",
          force_lines=lines)
    y += len(lines) * 52.8
    if att:
        P.txt(att, 384, y + 32.4, 1152, 13.6, 16, ACC, "sans", align="center",
              track=2, upper=True, nowrap=True)
    return P.page()


# ============================================================ chart helpers ===
def _legend(P, items, cx0, cw, top):
    """Chart.js bottom legend: point-style marker + label, 20 px apart.
    `items` = [(name, kind)] kind: 'solid' | 'dashed'; `top` = legend box top
    (41 px tall)."""
    ws = []
    for name, _ in items:
        tw = P.tw(name, 11)
        ws.append(16.5 + tw)
    total = sum(ws) + 20 * (len(ws) - 1)
    x = cx0 + (cw - total) / 2
    cy = top + 25.5
    for (name, kind), w in zip(items, ws):
        if kind == "solid":
            P.disc(x + 5.5, cy, 5.5, INK)
        else:
            P.path(sector_d(x + 5.5, cy, 5.5, 3.5, 0, 360), LINE)
        P.txt(name, x + 16.5, cy - 8, w - 16.5 + 10, 11, 16, TXT2, "sans", nowrap=True)
        x += w + 20


def _scale(P, series, area_w, area_h):
    vmax = max(max(s["values"]) for s in series)
    step = _nice_step(vmax)
    top_v = math.ceil(vmax / step - 1e-9) * step
    return step, top_v


def _grid(P, cx0, cy0, left, right, top, bottom, step, top_v, suffix):
    """Gridlines + y tick labels (Chart.js: grid #e2dbd1, ticks 11 px accent)."""
    k = int(round(top_v / step))
    for i in range(k + 1):
        v = i * step
        y = bottom - v / top_v * (bottom - top)
        P.rect(cx0 + left, cy0 + y - 1, right - left, 2, BG2)
        P.txt(_fmt(v, step) + suffix, cx0, cy0 + y - 8, left - 10, 11, 16, ACC,
              "sans", align="right", nowrap=True, pad=0)
    return k


def _dash_rect_outline(P, x0, y0, x1, y1, color, dash=5, gap=5, t=2):
    """Dashed rectangle outline (Chart.js borderDash [5,5]) as one path."""
    rects = []
    pat = dash + gap
    s = 0.0
    sides = [("h", x0, x1, y0), ("v", y0, y1, x1), ("h", x1, x0, y1),
             ("v", y1, y0, x0)]
    for kind, a, b, c in sides:
        L = abs(b - a)
        d = 1 if b > a else -1
        pos = 0.0
        while pos < L:
            ph = (s + pos) % pat
            if ph < dash:
                seg = min(dash - ph, L - pos)
                p0, p1 = a + d * pos, a + d * (pos + seg)
                lo, hi = min(p0, p1), max(p0, p1)
                if kind == "h":
                    ex0 = 1 if lo <= min(x0, x1) + 1e-6 else 0
                    ex1 = 1 if hi >= max(x0, x1) - 1e-6 else 0
                    rects.append((lo - ex0, c - t / 2, hi - lo + ex0 + ex1, t))
                else:
                    lo2 = max(lo, y0 + 1) if lo <= y0 + 1e-6 else lo
                    hi2 = min(hi, y1 - 1) if hi >= y1 - 1e-6 else hi
                    if hi2 > lo2:
                        rects.append((c - t / 2, lo2, t, hi2 - lo2))
                pos += seg
            else:
                pos += pat - ph
        s += L
    P.path(" ".join(f"M{_r(x)} {_r(y)} L{_r(x + w)} {_r(y)} L{_r(x + w)} "
                    f"{_r(y + h)} L{_r(x)} {_r(y + h)} Z" for x, y, w, h in rects),
           color)


# ============================================================ 4. bar chart ===
def build_bars(p):
    P = CP(p)
    cats = [str(c) for c in p["categories"]]
    series = p["series"]
    m, n = len(series), len(cats)
    colw = (CW - 96) / 2.5
    tl, th = _title_h(P, p["title"], colw, 48, 52.8)
    pl = P.wrap(p["text"], colw, 17.6) if p.get("text") else []
    h = (15 if p.get("label") else 0) + th + (21.6 + len(pl) * 28.16 if pl else 0)
    y = 540 - h / 2
    if p.get("label"):
        P.label(p["label"], PX0, y, colw)
        y += 15
    P.txt(p["title"], PX0, y, colw, 48, 52.8, INK, "serif", force_lines=tl)
    y += th
    if pl:
        P.txt(p["text"], PX0, y + 21.6, colw, 17.6, 28.16, TXT2, "sans",
              force_lines=pl)
    # --- chart canvas
    cx0, cy0 = PX0 + colw + 96, 243.0
    cwid, chei = colw * 1.5, 594.0
    step, top_v = _scale(P, series, cwid, chei)
    suffix = p.get("suffix", "")
    left = max(P.tw(_fmt(i * step, step) + suffix, 11)
               for i in range(int(round(top_v / step)) + 1)) + AXIS_PAD
    top, bottom, right = 16.6, chei - 83.4, cwid
    _grid(P, cx0, cy0, left, right, top, bottom, step, top_v, suffix)
    catw = (right - left) / n
    slot = catw * 0.8 / m
    bw = slot * 0.9
    dashed = []
    for si, s in enumerate(series):
        solid = (s.get("style") or ("solid" if si == 0 else "dashed")) == "solid"
        for ci, v in enumerate(s["values"]):
            cxm = left + catw * (ci + 0.5) + (si - (m - 1) / 2) * slot
            yt = bottom - float(v) / top_v * (bottom - top)
            if solid:
                P.rect(cx0 + cxm - bw / 2, cy0 + yt, bw, bottom - 0.5 - yt, INK)
            else:
                dashed.append((cx0 + cxm - bw / 2, cy0 + yt, cx0 + cxm + bw / 2,
                               cy0 + bottom - 0.5))
    for x0, y0, x1, y1 in dashed:
        _dash_rect_outline(P, x0, y0, x1, y1, LINE)
    for ci, c in enumerate(cats):
        cxm = left + catw * (ci + 0.5)
        P.txt(c, cx0 + cxm - 60, cy0 + bottom + 10, 120, 12, 14.4, INK, "sans",
              align="center", nowrap=True)
    _legend(P, [(s["name"], "solid" if (s.get("style") or ("solid" if i == 0
                else "dashed")) == "solid" else "dashed")
                for i, s in enumerate(series)], cx0, cwid, cy0 + chei - 41)
    return P.page()


# =========================================================== 5. two column ===
def build_split(p):
    P = CP(p)
    colw = (CW - 96) / 2
    rx = PX0 + colw + 96
    paras = [str(x) for x in (p.get("paragraphs") or [])]
    stats = p.get("stats") or []
    tl, th = _title_h(P, p["title"], colw, 48, 52.8)
    pls = [P.wrap(x, colw, 17.6) for x in paras]
    H = (15 if p.get("label") else 0) + th + 21.6
    for i, ls in enumerate(pls):
        H += len(ls) * 28.16 + 21.6
    if stats:
        H += 21.6 + 101.8
    # --- image placeholder (left, 60vh)
    ix, iy, iw, ih = PX0, 216.0, colw, 648.0
    if p.get("src"):
        P.els.append({"image": {"src": p["src"], "at": [_r(ix), _r(iy)],
                                "width": _r(iw), "height": _r(ih)}})
        P.rect(ix, iy, iw, 2, P.hair); P.rect(ix, iy + ih - 2, iw, 2, P.hair)
        P.rect(ix, iy, 2, ih, P.hair); P.rect(ix + iw - 2, iy, 2, ih, P.hair)
    else:
        P.frame(ix, iy, iw, ih, BG2)
        cx, cy = ix + iw / 2, iy + ih / 2
        t30 = math.tan(math.radians(30))
        dx = iw / 2 - 1
        dy = dx * t30
        col = _mix(LINE, BG2, 0.85)
        for sgn in (1, -1):
            P.line(cx - dx, cy + sgn * dy, cx + dx, cy - sgn * dy, col, 2)
        P.txt(p.get("image_label", "Visual Reference"), ix, cy - 7.5, iw, 12.8, 15,
              ACC, "sans", align="center", track=2, upper=True, nowrap=True)
    # --- text column
    y = 540 - H / 2
    if p.get("label"):
        P.label(p["label"], rx, y, colw)
        y += 15
    P.txt(p["title"], rx, y, colw, 48, 52.8, INK, "serif", force_lines=tl)
    y += th + 21.6
    for i, (para, ls) in enumerate(zip(paras, pls)):
        P.txt(para, rx, y, colw, 17.6, 28.16, TXT2, "sans", force_lines=ls)
        y += len(ls) * 28.16 + (43.2 if (i == len(paras) - 1 and stats) else 21.6)
    if stats:
        P.hline(rx, y, colw)
        sy = y + 1 + 32.4
        x = rx
        for s in stats:
            vw = P.tw(str(s["value"]), 32, "serif", True)
            lw = P.tw(str(s["label"]).upper(), 12.8, "sans", False, 1)
            w = max(vw, lw)
            P.txt(s["value"], x, sy, w + 20, 32, 43, INK, "serif", True,
                  nowrap=True)
            P.txt(s["label"], x, sy + 52.4 - 0.0, w + 20, 12.8, 15, ACC, "sans",
                  track=1, upper=True, nowrap=True)
            x += w + 57.6
    return P.page()


# ============================================================ 6. cards =======
_ROMAN = ["I", "II", "III", "IV", "V", "VI"]


def build_cards(p):
    P = CP(p)
    cards = p["cards"]
    n = len(cards)
    cw = (CW - 57.6 * (n - 1)) / n
    iw = cw - 2 - 76.8
    tl, th = _title_h(P, p["title"], CW, 48, 52.8)
    met = []
    for c in cards:
        tls = P.wrap(c["title"], iw, 20.8, "serif")
        pls = P.wrap(c.get("text", ""), iw, 14.4)
        met.append((tls, pls))
    card_h = max(1 + 43.2 + 40 + 32.4 + len(a) * 22.88 + 21.6 + len(b) * 23.04
                 + 43.2 + 1 for a, b in met)
    head_h = (15 if p.get("label") else 0) + th + 10.8
    H = head_h + 64.8 + card_h
    y = (1080 - H) / 2
    if p.get("label"):
        P.label(p["label"], PX0, y, CW, "center")
        y += 15
    P.txt(p["title"], PX0, y, CW, 48, 52.8, INK, "serif", align="center",
          force_lines=tl)
    y = (1080 - H) / 2 + head_h + 64.8
    fill = _mix(WHITE, BG, 0.3)
    for i, (c, (tls, pls)) in enumerate(zip(cards, met)):
        x = PX0 + i * (cw + 57.6)
        P.frame(x, y, cw, card_h, fill)
        ix, iy = x + 39.4, y + 44.2
        P.path(sector_d(ix + 20, iy + 20, 20.5, 18.5, 0, 360), P.hair)
        P.txt(c.get("icon") or _ROMAN[i % 6], ix, iy, 40, 16, 40, ACC, "sans",
              align="center", nowrap=True)
        ty = iy + 40 + 32.4
        P.txt(c["title"], ix, ty, iw, 20.8, 22.88, INK, "serif", force_lines=tls)
        ty += len(tls) * 22.88 + 21.6
        P.txt(c.get("text", ""), ix, ty, iw, 14.4, 23.04, TXT2, "sans",
              force_lines=pls)
    return P.page()


# ============================================================ 7. line chart ==
def _spline(pts, tension=0.4):
    """Chart.js default cubic interpolation -> list of cubic segments."""
    n = len(pts)
    ctrl = []
    for i, (x, y) in enumerate(pts):
        a = pts[i - 1] if i > 0 else pts[i]
        b = pts[i + 1] if i < n - 1 else pts[i]
        d01 = math.hypot(x - a[0], y - a[1])
        d12 = math.hypot(b[0] - x, b[1] - y)
        s = d01 / (d01 + d12) if (d01 + d12) else 0
        fa, fb = tension * s, tension * (1 - s)
        ctrl.append(((x - fa * (b[0] - a[0]), y - fa * (b[1] - a[1])),
                     (x + fb * (b[0] - a[0]), y + fb * (b[1] - a[1]))))
    segs = []
    for i in range(n - 1):
        segs.append((pts[i], ctrl[i][1], ctrl[i + 1][0], pts[i + 1]))
    return segs


def _sample(segs, per=24):
    out = [segs[0][0]]
    for p0, c1, c2, p3 in segs:
        for k in range(1, per + 1):
            t = k / per
            u = 1 - t
            out.append((u ** 3 * p0[0] + 3 * u * u * t * c1[0] + 3 * u * t * t * c2[0]
                        + t ** 3 * p3[0],
                        u ** 3 * p0[1] + 3 * u * u * t * c1[1] + 3 * u * t * t * c2[1]
                        + t ** 3 * p3[1]))
    return out


def _dashes_along(P, pts, color, dash=5, gap=5, t=2):
    """Thin ribbon quads along a sampled polyline, dash/gap in px, one path."""
    quads = []
    pat = dash + gap
    s = 0.0
    cur = []
    for i in range(len(pts) - 1):
        (x0, y0), (x1, y1) = pts[i], pts[i + 1]
        L = math.hypot(x1 - x0, y1 - y0)
        if L == 0:
            continue
        nx, ny = -(y1 - y0) / L * t / 2, (x1 - x0) / L * t / 2
        a = 0.0
        while a < L - 1e-9:
            ph = (s + a) % pat
            if ph < dash:
                seg = min(dash - ph, L - a)
                f0, f1 = a / L, (a + seg) / L
                px0, py0 = x0 + (x1 - x0) * f0, y0 + (y1 - y0) * f0
                px1, py1 = x0 + (x1 - x0) * f1, y0 + (y1 - y0) * f1
                quads.append([(px0 + nx, py0 + ny), (px1 + nx, py1 + ny),
                              (px1 - nx, py1 - ny), (px0 - nx, py0 - ny)])
                a += seg
            else:
                a += pat - ph
        s += L
    P.path(P.poly_d(quads), color)


def build_line(p):
    P = CP(p)
    cats = [str(c) for c in p["categories"]]
    series = p["series"]
    n = len(cats)
    pl = P.wrap(p["text"], 480, 17.6) if p.get("text") else []
    ph = len(pl) * 28.16
    head_h = max(75.8, ph)
    # header (left label+title, right paragraph)
    P.label(p.get("label", ""), PX0, 51.2, 600) if p.get("label") else None
    P.txt(p["title"], PX0, 66.2, 900, 48, 52.8, INK, "serif", nowrap=True)
    if pl:
        P.txt(p["text"], PX0 + CW - 480, 43.2, 480, 17.6, 28.16, TXT2, "sans",
              align="right", force_lines=pl)
    cx0, cy0 = PX0, 43.2 + head_h + 43.2
    cwid, chei = CW, float(p.get("chart_height", 725))
    step, top_v = _scale(P, series, cwid, chei)
    suffix = p.get("suffix", "")
    k = int(round(top_v / step))
    left = max(P.tw(_fmt(i * step, step) + suffix, 11) for i in range(k + 1)) + AXIS_PAD
    right = cwid - (P.tw(cats[-1], 12) / 2 + 7.3)
    top, bottom = 16.6, chei - 83.4
    _grid(P, cx0, cy0, left, right, top, bottom, step, top_v, suffix)
    xs = [left + i * (right - left) / (n - 1) for i in range(n)]
    for i, c in enumerate(cats):
        P.txt(c, cx0 + xs[i] - 60, cy0 + bottom + 10, 120, 12, 14.4, INK, "sans",
              align="center", nowrap=True)

    def pts_of(s):
        return [(cx0 + xs[i], cy0 + bottom - float(v) / top_v * (bottom - top))
                for i, v in enumerate(s["values"])]
    # Chart.js draws dataset 0 last (on top): paint in reverse order
    for si in reversed(range(len(series))):
        s = series[si]
        pts = pts_of(s)
        segs = _spline(pts)
        dense = _sample(segs)
        solid = (s.get("style") or ("solid" if si == 0 else "dashed")) == "solid"
        if solid:
            d = f"M{_r(pts[0][0])} {_r(cy0 + bottom)} L{_r(pts[0][0])} {_r(pts[0][1])} "
            for p0, c1, c2, p3 in segs:
                d += (f"C{_r(c1[0])} {_r(c1[1])} {_r(c2[0])} {_r(c2[1])} "
                      f"{_r(p3[0])} {_r(p3[1])} ")
            d += f"L{_r(pts[-1][0])} {_r(cy0 + bottom)} Z"
            P.path(d, INK, 0.05)
            P.els.append({"line": {"points": [[_r(x), _r(y)] for x, y in dense],
                                   "color": INK, "width": 2}})
            P.path(" ".join(circle_d(x, y, 6) for x, y in pts), BG)
            P.path(" ".join(circle_d(x, y, 4) for x, y in pts), INK)
        else:
            _dashes_along(P, dense, LINE)
            P.path(" ".join(circle_d(x, y, 4) for x, y in pts), LINE)
    _legend(P, [(s["name"], "solid" if (s.get("style") or ("solid" if i == 0
                else "dashed")) == "solid" else "dashed")
                for i, s in enumerate(series)], cx0, cwid, cy0 + chei - 41)
    return P.page()


# ============================================================ 8. timeline ====
def build_timeline(p):
    P = CP(p)
    ph = p["phases"]
    n = len(ph)
    iw = CW / n
    cw = iw - 57.6
    tl, th = _title_h(P, p["title"], CW, 48, 52.8)
    pls = [P.wrap(x.get("text", ""), cw, 13.6) for x in ph]
    item_h = 15 + 21.6 + 26 + 10.8 + max(len(x) for x in pls) * 21.76
    tl_h = 32.4 + item_h
    head_h = (15 if p.get("label") else 0) + th
    H = head_h + 64.8 + tl_h
    y = (1080 - H) / 2
    if p.get("label"):
        P.label(p["label"], PX0, y, CW)
        y += 15
    P.txt(p["title"], PX0, y, CW, 48, 52.8, INK, "serif", force_lines=tl)
    y = (1080 - H) / 2 + head_h + 64.8
    P.hline(PX0, y, CW)
    for i, (x, pls_i) in enumerate(zip(ph, pls)):
        ix = PX0 + i * iw
        ty = y + 32.4
        P.txt(x.get("tag", ""), ix, ty, cw, 12, 15, ACC, "sans", track=2,
              upper=True, nowrap=True)
        ty += 15 + 21.6
        P.txt(x["title"], ix, ty, cw, 19.2, 26, INK, "serif", True, nowrap=True)
        ty += 26 + 10.8
        P.txt(x.get("text", ""), ix, ty, cw, 13.6, 21.76, TXT2, "sans",
              force_lines=pls_i)
    return P.page()


# ============================================================== 9. team ======
def build_team(p):
    P = CP(p)
    people = p["people"]
    n = len(people)
    d, gap = 230.4, 76.8
    tl, th = _title_h(P, p["title"], CW, 48, 52.8)
    head_h = (15 if p.get("label") else 0) + th
    H = head_h + 64.8 + 303.4
    y = (1080 - H) / 2
    if p.get("label"):
        P.label(p["label"], PX0, y, CW, "center")
        y += 15
    P.txt(p["title"], PX0, y, CW, 48, 52.8, INK, "serif", align="center",
          force_lines=tl)
    gy = (1080 - H) / 2 + head_h + 64.8
    x0 = 960 - (n * d + (n - 1) * gap) / 2
    for i, pe in enumerate(people):
        x = x0 + i * (d + gap)
        cx, cy = x + d / 2, gy + d / 2
        P.disc(cx, cy, d / 2, BG2)
        P.path(sector_d(cx, cy, d / 2 + 0.5, d / 2 - 1.5, 0, 360), P.hair)
        ini = pe.get("initial") or str(pe["name"])[:1].upper()
        P.txt(ini, x, gy, d, 32, d, ACC, "sans", align="center", nowrap=True)
        P.txt(pe["name"], x - 20, gy + d + 21.6, d + 40, 19.2, 26, INK, "serif",
              True, align="center", nowrap=True)
        P.txt(pe.get("role", ""), x - 20, gy + d + 21.6 + 35.4, d + 40, 12.8, 15,
              ACC, "sans", align="center", track=1, upper=True, nowrap=True)
    return P.page()


# ============================================================ 10. closing =====
def build_closing(p):
    P = CP(p)
    lab, text, contact = p.get("label", ""), p.get("text", ""), p.get("contact", "")
    H = (15 if lab else 0) + 79.2 + (32.4 + 23.04 if text else 0) \
        + (43.2 + 16 if contact else 0)
    P.ring(960, 540, 480, 0.3)
    P.ring_dashed(960, 540, 335.3, 0.3)
    y = (1080 - H) / 2
    if lab:
        P.label(lab, 360, y, 1200, "center")
        y += 15
    P.txt(p["title"], 360, y, 1200, 72, 79.2, INK, "serif", align="center",
          nowrap=True)
    y += 79.2
    if text:
        y += 32.4
        P.txt(text, 360, y, 1200, 14.4, 23.04, ACC, "sans", align="center",
              track=3, upper=True, nowrap=True)
        y += 23.04
    if contact:
        P.txt(contact, 360, y + 43.2, 1200, 13.6, 16, ACC, "sans", align="center",
              nowrap=True)
    return P.page()


# ------------------------------------------------------------ registry -------
_COMMON = {"compact": {"default": False}}


def _norm(p):
    """YAML-friendly input: a list given for a text field is joined with spaces."""
    q = dict(p)
    for k in ("title", "text", "subtitle", "label", "attribution", "contact"):
        if isinstance(q.get(k), (list, tuple)):
            q[k] = " ".join(str(x) for x in q[k])
    return q


def _t(desc, builder, params, validate=None):
    ps = dict(_COMMON)
    ps.update(params)
    return {"description": desc, "params": ps,
            "builder": lambda p, _b=builder: _b(_norm(p)), "validate": validate}


def _list(p, key, lo, hi, where, errs, keys=()):
    v = p.get(key)
    if not isinstance(v, list) or not (lo <= len(v) <= hi):
        errs.append(f"{where}: '{key}' must be a list of {lo}-{hi} items")
        return
    for i, it in enumerate(v, 1):
        if keys and (not isinstance(it, dict) or any(k not in it for k in keys)):
            errs.append(f"{where}: {key}[{i}] needs {list(keys)}")


def _v_plain(p, where):
    return []


def _v_agenda(p, where):
    e = []; _list(p, "items", 2, 6, where, e); return e


def _v_chart(p, where):
    e = []
    _list(p, "categories", 2, 8, where, e)
    _list(p, "series", 1, 2, where, e, ("name", "values"))
    n = len(p.get("categories") or [])
    for i, s in enumerate(p.get("series") or [], 1):
        if isinstance(s, dict) and isinstance(s.get("values"), list):
            if len(s["values"]) != n:
                e.append(f"{where}: series[{i}] needs {n} values")
            elif any(float(v) < 0 for v in s["values"]):
                e.append(f"{where}: series[{i}] values must be >= 0 "
                         "(zero baseline)")
    return e


def _v_split(p, where):
    e = []
    if p.get("stats"):
        _list(p, "stats", 1, 4, where, e, ("value", "label"))
    return e


def _v_cards(p, where):
    e = []; _list(p, "cards", 2, 4, where, e, ("title",)); return e


def _v_timeline(p, where):
    e = []; _list(p, "phases", 2, 5, where, e, ("title",)); return e


def _v_team(p, where):
    e = []; _list(p, "people", 2, 6, where, e, ("name",)); return e


TEMPLATES = {
    "cartesian_title": _t("Cartesian: cover (label, serif title, sans subtitle) "
                          "with a compass ring bottom-right",
                          build_title, {"title": {"required": True},
                                        "label": {"default": ""},
                                        "subtitle": {"default": ""}}, _v_plain),
    "cartesian_agenda": _t("Cartesian: title + paragraph left, numbered hairline "
                           "list right", build_agenda,
                           {"title": {"required": True}, "label": {"default": ""},
                            "text": {"default": ""},
                            "items": {"required": True}}, _v_agenda),
    "cartesian_statement": _t("Cartesian: centred serif statement under a quote "
                              "mark, large faint ring left", build_statement,
                              {"text": {"required": True},
                               "attribution": {"default": ""}}, _v_plain),
    "cartesian_bars": _t("Cartesian: title + text left, grouped bar chart right "
                         "(solid ink series + dashed-outline target)",
                         build_bars,
                         {"title": {"required": True}, "label": {"default": ""},
                          "text": {"default": ""}, "suffix": {"default": ""},
                          "categories": {"required": True},
                          "series": {"required": True}}, _v_chart),
    "cartesian_split": _t("Cartesian: crossed-diagonal image placeholder left "
                          "(or `src` image), text + hairline stats right",
                          build_split,
                          {"title": {"required": True}, "label": {"default": ""},
                           "paragraphs": {"default": []},
                           "stats": {"default": []},
                           "image_label": {"default": "Visual Reference"},
                           "src": {"default": ""}}, _v_split),
    "cartesian_cards": _t("Cartesian: centred header over 2-4 tracing-paper "
                          "cards with ringed numerals", build_cards,
                          {"title": {"required": True}, "label": {"default": ""},
                           "cards": {"required": True}}, _v_cards),
    "cartesian_line": _t("Cartesian: header + right-aligned paragraph, full-width "
                         "smooth line chart (filled ink series + dashed "
                         "comparison)", build_line,
                         {"title": {"required": True}, "label": {"default": ""},
                          "text": {"default": ""}, "suffix": {"default": ""},
                          "chart_height": {"default": 725},
                          "categories": {"required": True},
                          "series": {"required": True}}, _v_chart),
    "cartesian_timeline": _t("Cartesian: 2-5 phases hung from a single hairline",
                             build_timeline,
                             {"title": {"required": True},
                              "label": {"default": ""},
                              "phases": {"required": True}}, _v_timeline),
    "cartesian_team": _t("Cartesian: 2-6 ringed portrait circles (initials) with "
                         "name and role", build_team,
                         {"title": {"required": True}, "label": {"default": ""},
                          "people": {"required": True}}, _v_team),
    "cartesian_closing": _t("Cartesian: centred closing title inside a large "
                            "compass ring", build_closing,
                            {"title": {"required": True},
                             "label": {"default": ""}, "text": {"default": ""},
                             "contact": {"default": ""}}, _v_plain),
}
