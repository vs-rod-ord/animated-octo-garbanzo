"""Opt-in "Claude style" templates (gray + ochre first palette).

Nothing here is used unless a spec explicitly asks for a `claude_*` template.
Existing templates, themes and defaults are untouched.

Why Python builders instead of YAML templates: these layouts need arithmetic
(card grids, table rows, auto-fit sizes), and the YAML template language has no
loops. Each builder returns an ordinary Layer-2 page dict, so everything
downstream (font metrics, RTF, IDs, validation) is the normal engine path.

Design source: Claude Design export `template-study/Surface_Pro_8_AI_server_setup`
(1920x1080), measured from its XML, then compressed vertically so content stays
above y=880 (myViewBoard's bottom toolbar covers anything lower).

Swapping the colour scheme later = add an entry to PALETTES. Swapping fonts =
edit FONTS. No layout code refers to a hex value or a font name.
"""
from . import font_metrics as fm

# --------------------------------------------------------------- tokens -----
#: Palettes. Each has a "light" and "dark" surface; every layout reads colours
#: only through these role names.
#:   bg      slide background           panel    code/inset panel fill
#:   fg      main text                  line     hairline (flattened; see note)
#:   muted   secondary text             ghost    giant decorative numerals
#:   acc_big accent for large display   acc_small accent for small text
#:
#: Hairlines in the source are ink at 16% (light) / 20% (dark) opacity. OLF has
#: no confirmed alpha support, so they are pre-composited onto the background:
#:   light  #201F1D @16% over #F3F2F2 -> #D1D0D0
#:   dark   #F3F2F2 @20% over #1A1917 -> #454443
PALETTES = {
    "claude-gray": {
        "light": {"bg": "#F3F2F2", "fg": "#201F1D", "soft": "#201F1D",
                  "muted": "#605D5D", "line": "#D1D0D0", "panel": "#EAE9E9",
                  "ghost": "#E6E5E5", "acc_big": "#B68235",
                  "acc_small": "#7D5411", "rule": "#B68235"},
        "dark": {"bg": "#1A1917", "fg": "#F3F2F2", "soft": "#D7D3D3",
                 "muted": "#9B9797", "line": "#454443", "panel": "#252320",
                 "ghost": "#272625", "acc_big": "#E1AD66",
                 "acc_small": "#C28D41", "rule": "#B68235"},
    },
    # Cream + terracotta: the claude.com brand look (second "Claude look").
    # Hex values are representative; sources disagree slightly on the accent.
    # Hairlines pre-composited as above:
    #   light  #141413 @16% over #FAF9F5 -> #D5D4D1
    #   dark   #FAF9F5 @20% over #141413 -> #424240
    # Contrast (WCAG): acc_small on cream 4.7:1 (small text), acc_big 3.1:1
    # (large display only); dark acc_small 7.0:1.
    "claude-cream": {
        "light": {"bg": "#FAF9F5", "fg": "#141413", "soft": "#141413",
                  "muted": "#6B6A64", "line": "#D5D4D1", "panel": "#F0EEE6",
                  "ghost": "#EFECE2", "acc_big": "#CC785C",
                  "acc_small": "#B0553A", "rule": "#CC785C"},
        "dark": {"bg": "#141413", "fg": "#FAF9F5", "soft": "#D8D6CE",
                 "muted": "#A3A19A", "line": "#424240", "panel": "#222221",
                 "ghost": "#201F1E", "acc_big": "#D97757",
                 "acc_small": "#E08A6B", "rule": "#D97757"},
    },
    # ---- Bold-pack palettes (dreamid27/frontend-slides bold-template-pack) -----
    # Colours only; the pack's fonts (Source Serif 4, Cormorant Garamond, ...) are
    # not bundled in myViewBoard, so the family keeps Gelasio + Courier New.
    # Hairlines are the pack's own border colours or ink @16% pre-composited.
    # Contrast (WCAG): acc_big on light is display-only (1.8-2.4:1); acc_small on
    # light >= 4.5:1; muted >= 5:1 on every surface.
    #
    # Signal: deep editorial navy + warm cream paper, one antique-gold accent.
    "signal": {
        "fonts": {"display": "Merriweather", "body": "Inter"},
        "light": {"bg": "#F0ECE3", "fg": "#1A2030", "soft": "#1A2030",
                  "muted": "#5A6270", "line": "#CAC4B4", "panel": "#E6E0D4",
                  "ghost": "#E4DFD3", "acc_big": "#C8A870",
                  "acc_small": "#7E5F24", "rule": "#C8A870"},
        "dark": {"bg": "#1C2644", "fg": "#E2DCD0", "soft": "#E2DCD0",
                 "muted": "#8A96A8", "line": "#2E3D5C", "panel": "#232F55",
                 "ghost": "#222C4A", "acc_big": "#C8A870",
                 "acc_small": "#C8A870", "rule": "#C8A870"},
    },
    # Editorial Forest: oat-cream paper, forest green ground, dusty-rose accent.
    "editorial-forest": {
        "fonts": {"display": "Gelasio", "body": "Gelasio"},
        "light": {"bg": "#EFE7D4", "fg": "#1A1A17", "soft": "#1A1A17",
                  "muted": "#5C5A4A", "line": "#CDC6B6", "panel": "#E6DCC4",
                  "ghost": "#E3DBC8", "acc_big": "#D27E96",
                  "acc_small": "#A8476A", "rule": "#D27E96"},
        "dark": {"bg": "#2E4A2A", "fg": "#EFE7D4", "soft": "#EFE7D4",
                 "muted": "#B9C2A6", "line": "#4D6345", "panel": "#243A21",
                 "ghost": "#38533A", "acc_big": "#E89CB1",
                 "acc_small": "#E89CB1", "rule": "#E89CB1"},
    },
    # Soft Editorial: warm paper, pastel pink accent. The pack is light-only; the
    # dark surface is derived (its ink as ground) and not from the source.
    "soft-editorial": {
        "fonts": {"display": "Playfair Display", "body": "Lato"},
        "light": {"bg": "#F2EEDF", "fg": "#2A241B", "soft": "#2A241B",
                  "muted": "#5C5345", "line": "#D2CEC0", "panel": "#ECE6D2",
                  "ghost": "#E6E1D0", "acc_big": "#E1A4C2",
                  "acc_small": "#9A4A74", "rule": "#E1A4C2"},
        "dark": {"bg": "#2A241B", "fg": "#F2EEDF", "soft": "#F2EEDF",
                 "muted": "#B5AC9A", "line": "#4A443A", "panel": "#332C22",
                 "ghost": "#352E24", "acc_big": "#E1A4C2",
                 "acc_small": "#E1A4C2", "rule": "#E1A4C2"},
    },
}

#: Text role = Gelasio (ships inside myViewBoard; metric clone of Georgia, the
#: font in the export's Georgia variant).
#:
#: Mono role = Courier New Bold (changed from Cousine 2026-10-12): in a real
#: render Cousine's glyph tops were clipped (it sets USE_TYPO_METRICS), while
#: Courier New is a Windows system font with the same advance widths, and the
#: bold face was judged to look closest to Cousine. Widths are measured through
#: the Cousine proxy (identical), heights through Courier New's own metrics.
FONTS = {"display": "Gelasio", "body": "Gelasio", "mono": "Courier New"}
MONO_BOLD = True

# Colour-only ports of the remaining bold-pack design systems (see bold_palettes.py).
from . import bold_palettes as _bp
from . import claude_skins as _sk
for _k, _v in _bp.build().items():
    PALETTES.setdefault(_k, _v)

DEFAULT_PALETTE = "claude-gray"

#: Set by expand.build before each templated page: {"n": 1-based page number, "total": page count}.
PAGE_CTX = {"n": 1, "total": 1}

#: Descriptive palette names (the design names promised a look the skins only partly deliver).
PALETTE_ALIASES = {
    "yellow-charcoal": "studio", "navy-yellow": "vellum", "forest-coral": "grove", "tan-green": "retro-zine",
    "orange-black": "broadside", "cream-ink": "monochrome", "navy-gold": "signal", "peach-black": "playful",
    "forest-pink": "editorial-forest", "navy-grey-yellow": "biennale-yellow", "green-orange": "mat",
    "cream-oxblood": "long-table", "ink-ochre-shadow": "creative-mode", "cream-pink-blue": "block-frame",
    "paper-lime-pill": "capsule",
}


for _a, _o in PALETTE_ALIASES.items():
    PALETTES.setdefault(_a, PALETTES[_o])


def resolve_palette(name):
    return PALETTE_ALIASES.get(name, name)

#: A palette may carry {"fonts": {"display": ..., "body": ..., "mono": ...}}; any
#: role it omits keeps the default above. Builders read FONTS[...] at call time,
#: and Page() (and every validator, via _t) re-points FONTS at the palette in use.
_DEFAULT_FONTS = dict(FONTS)


def _font_sets():
    sets = {}
    for pair in set(_bp.FONT_PAIRS.values()):
        sets[f"{pair[0]}-{pair[1]}".lower().replace(" ", "-")] = {"display": pair[0], "body": pair[1]}
    for fam in ("Gelasio", "Montserrat", "Raleway", "Lato", "Inter", "Poppins", "Merriweather", "Playfair Display", "Oswald"):
        sets.setdefault(fam.lower().replace(" ", "-"), {"display": fam, "body": fam})
    return sets


#: Named font sets for the separate `font:` param ("playfair-display-lato", "poppins", ...). A raw
#: "Display/Body" string also works. Empty = the palette's own font pair.
FONT_SETS = _font_sets()


def resolve_font(font):
    if not font or str(font).lower() in ("default", "palette", "none"):
        return {}
    f = str(font)
    if f in FONT_SETS or f.lower() in FONT_SETS:
        return dict(FONT_SETS.get(f) or FONT_SETS[f.lower()])
    if "/" in f:
        d, _, b = f.partition("/")
        return {"display": d.strip(), "body": (b or d).strip()}
    raise ValueError(f"unknown font set {font!r} (use one of {sorted(FONT_SETS)} or 'Display/Body')")


def _set_fonts(theme, font=None):
    FONTS.clear()
    FONTS.update(_DEFAULT_FONTS)
    pal = PALETTES.get(theme or DEFAULT_PALETTE) or {}
    FONTS.update(pal.get("fonts") or {})
    FONTS.update(resolve_font(font))


# ------------------------------------------------------------- geometry -----
X0, XR, CW = 100, 1820, 1720        # left, right, content width
RULE_Y = 204                         # hairline under the title
TOP = 250                            # content starts here
BOT = 870                            # content must end above SAFE_BOTTOM (880)


# -------------------------------------------------------------- helpers -----
def _lines(text, size, width, font, bold=False):
    # JSON stores font-size as whole px (round(pt * 4/3)), so the app wraps at
    # the rounded size: 26 pt -> 35 px = 26.25 pt (+1%).
    size = round(size * 4 / 3) * 0.75
    return fm.count_lines(str(text), size, width, font, bold)


def fit_size(text, width, sizes, font, bold=False, max_lines=1):
    """Largest size in `sizes` (descending) whose text wraps to <= max_lines."""
    for s in sizes:
        if _lines(text, s, width, font, bold) <= max_lines:
            return s
    return sizes[-1]


def text_h(text, size, width, font, bold=False):
    """Rendered height of a text block, without placing it."""
    n = _lines(text, size, width, font, bold)
    return fm.block_height(size, n, font, bold)


def fit_stack(texts, width, sizes, gap, avail, font, bold=False):
    """Largest size in `sizes` (descending) at which `texts` stacked with `gap`
    between them fit in `avail` pixels."""
    for s in sizes:
        total = sum(text_h(t, s, width, font, bold) for t in texts)
        if total + gap * max(0, len(texts) - 1) <= avail:
            return s
    return sizes[-1]


class Page:
    """Accumulates Layer-2 elements for one page in one palette surface."""

    def __init__(self, palette, variant, skin=None, font=None, params=None):
        if palette not in PALETTES:
            raise ValueError(f"unknown palette {palette!r} "
                             f"(available: {sorted(PALETTES)})")
        if variant not in ("light", "dark"):
            raise ValueError("variant must be 'light' or 'dark'")
        self.S = PALETTES[palette][variant]
        self.variant = variant
        self.skin = _sk.get(skin, palette)
        self.params = params or {}
        # colour/font overrides belong to the skin of the same name; pairing a skin with another palette keeps
        # the skin's surface style and composition only.
        sk_name = palette if (skin is True or str(skin).lower() == "true") else skin
        same = bool(self.skin) and sk_name == palette
        sk_ = self.skin
        if sk_ and same:
            if variant == "dark" and sk_.get("dark_acc"):
                self.S = dict(self.S, acc_big=sk_["dark_acc"], acc_small=sk_["dark_acc"], rule=sk_["dark_acc"],
                              muted=sk_.get("dark_muted", self.S["muted"]))
            if variant == "light" and sk_.get("light_muted"):
                self.S = dict(self.S, muted=sk_["light_muted"])
            if sk_.get("fg_accents") is True or sk_.get("fg_accents") == variant:
                self.S = dict(self.S, acc_big=self.S["fg"], acc_small=self.S["muted"], rule=self.S["fg"])
            if variant == "dark" and sk_.get("dark_bg"):
                self.S = dict(self.S, bg=sk_["dark_bg"], panel=sk_.get("dark_panel", self.S["panel"]))
            if variant == "light" and sk_.get("light_bg"):
                self.S = dict(self.S, bg=sk_["light_bg"], fg=sk_.get("light_fg", self.S["fg"]),
                              soft=sk_.get("light_fg", self.S["soft"]))
        _set_fonts(palette, font)
        if sk_ and same and sk_.get("fonts") and not font:
            FONTS.update(sk_["fonts"])
        self.els = []

    # --- primitives ---------------------------------------------------------
    def text(self, content, x, y, w, size, color, role="body", bold=False,
             align="left", link=None, tracking=None, rotate=None,
             grow=True):
        """Place a text block; returns its bottom y (computed, never guessed)."""
        font = FONTS[role]
        if role == "mono" and MONO_BOLD:
            bold = True
        content = str(content)
        n = _lines(content, size, w, font, bold)
        if grow and not rotate and w > 120:
            # The app wraps a hair before the metric limit (measured: lines at
            # >= ~0.985 of the limit wrap), and orphan words look bad. If the
            # text is borderline, or one more line than a slightly wider box
            # needs, widen the box up to 8% (shifting x to keep the alignment).
            def _safe(sc):
                k = _lines(content, size, w * sc, font, bold)
                return k, _lines(content, size, w * sc * 0.975, font, bold) == k
            w2 = None
            scales = (1.0, 1.03, 1.06, 1.09, 1.12)
            best = min(_safe(sc)[0] for sc in scales[:4])   # fewest lines <= +9%
            for sc in scales:
                k, ok = _safe(sc)
                if ok and k <= max(best, 1) and k <= n:
                    w2 = w * sc if sc > 1.0 else None
                    break
            if w2:
                dw = int(round(w2 - w))
                if (x + w + dw > 1900 if align == "left"
                        else x - dw < 20 if align == "right"
                        else x - dw // 2 < 20 or x + w + dw // 2 > 1900):
                    dw = 0
            if w2 and dw:
                if align == "right":
                    x -= dw
                elif align == "center":
                    x -= dw // 2
                w += dw
                n = _lines(content, size, w, font, bold)
        h = fm.block_height(size, n, font, bold)
        body = {"content": content, "size": size, "font": font, "bold": bold,
                "color": color, "align": align, "at": [x, y], "width": w}
        if link:
            body["link"] = {"url": link} if isinstance(link, str) else link
        if tracking:
            body["tracking"] = tracking
        if rotate:
            body["rotate"] = rotate
        self.els.append({"text": body})
        return y + h

    def rect(self, x, y, w, h, fill, stroke=None, sw=0):
        body = {"kind": "rect", "at": [x, y], "width": w, "height": h,
                "fill": fill}
        if stroke:
            body["stroke"] = stroke
            body["stroke_width"] = sw
        self.els.append({"shape": body})

    def line(self, x1, y1, x2, y2, color, w=2, dashed=False):
        body = {"from": [x1, y1], "to": [x2, y2], "color": color, "width": w}
        if dashed:
            body["dashed"] = True
        self.els.append({"line": body})

    def sector(self, cx, cy, r, r_in, a0, a1, fill, opacity=1.0):
        """Native path ring sector; degrees clockwise from 12 o'clock."""
        body = {"sector": {"at": [cx, cy], "r": r, "r_inner": r_in,
                           "start": a0, "end": a1}, "fill": fill}
        if opacity < 1:
            body["fill_opacity"] = opacity
        self.els.append({"path": body})

    def area(self, points, baseline, fill, opacity=1.0):
        """Native path filled area under a polyline (straight segments)."""
        body = {"area": {"points": [[round(x, 2), round(y, 2)] for x, y in points],
                         "baseline": baseline}, "fill": fill}
        if opacity < 1:
            body["fill_opacity"] = opacity
        self.els.append({"path": body})

    def polyline(self, points, color, w=3):
        self.els.append({"line": {"points": [[round(x, 2), round(y, 2)] for x, y in points],
                                  "color": color, "width": w}})

    def scrim(self, y0, y1, color, steps=28, max_op=0.94, x=0, w=1920):
        """Vertical fade 0 -> max_op as stacked translucent `path` bands."""
        h = (y1 - y0) / steps
        for i in range(steps):
            op = max_op * ((i + 1) / steps) ** 1.4
            ya, yb = round(y0 + i * h), round(y0 + (i + 1) * h)
            self.els.append({"path": {"d": f"M{x} {ya} L{x + w} {ya} L{x + w} {yb} L{x} {yb} Z",
                                      "fill": color, "fill_opacity": round(op, 3)}})

    def glow(self, cx, cy, r, color, opacity):
        """Soft radial glow: concentric translucent discs (no gradient fill in OLF)."""
        from .paths import circle_d
        k = 9
        for i in range(k):
            self.els.append({"path": {"d": circle_d(cx, cy, r * (1 - i / k)),
                                      "fill": color,
                                      "fill_opacity": round(opacity / k * 1.6, 3)}})

    def tri(self, pts, fill):
        """Small solid triangle as a native `path` (no Unicode arrow glyphs)."""
        d = "M" + " L".join(f"{round(x, 1)} {round(y, 1)}" for x, y in pts) + " Z"
        self.els.append({"path": {"d": d, "fill": fill}})

    def play(self, cx, cy, d, ring, fill=None):
        """Play glyph: ringed disc + right-pointing triangle."""
        S = self.S
        self.dot(cx, cy, d, fill or S["bg"], ring, 3)
        r = d * 0.2
        self.tri([(cx - r * 0.7, cy - r), (cx - r * 0.7, cy + r), (cx + r * 1.1, cy)], ring)

    def hline(self, x, y, w, color, t=2):
        self.rect(x, y, w, t, color)

    def dot(self, cx, cy, d, fill, stroke=None, sw=0):
        body = {"kind": "circle", "at": [cx - d / 2, cy - d / 2], "width": d,
                "height": d, "fill": fill}
        if stroke:
            body["stroke"] = stroke
            body["stroke_width"] = sw
        self.els.append({"shape": body})

    def image(self, src, x, y, w, h):
        self.els.append({"image": {"src": src, "at": [x, y], "width": w,
                                   "height": h}})

    # --- skin helpers (all no-ops without a skin) ----------------------------
    def rr(self, x, y, w, h, fill, stroke=None, sw=0, radius=0):
        """Rect, or rounded-rect when radius > 0."""
        if not radius:
            return self.rect(x, y, w, h, fill, stroke, sw)
        body = {"kind": "rounded-rect", "at": [x, y], "width": w, "height": h,
                "fill": fill, "radius": min(radius, min(w, h) / 2)}
        if stroke:
            body["stroke"] = stroke
            body["stroke_width"] = sw
        self.els.append({"shape": body})

    def _ink_palette(self, fill):
        ink = self.skin["ink"]
        return dict(self.S, bg=fill, fg=ink, soft=ink, muted="#3D3D3D", acc_small=ink,
                    acc_big=ink, line=ink, panel=fill, rule=ink)

    def _ink(self):
        return self.skin["ink"] if self.variant == "light" else self.S["fg"]

    def _shadows(self, x, y, w, h, r):
        for dx, dy, sp, col in self.skin["shadow"]:
            self.rr(x + dx - sp, y + dy - sp, w + 2 * sp, h + 2 * sp, col, radius=(r + sp) if r else 0)

    def card(self, x, y, w, h, i=None, band=0):
        """Flat outline card (default) or a skinned card.  Returns the palette to use for text drawn
        on the card (None = the page palette), so layouts can write `C = P.card(...) or S`.
        Skin styles: fill = whole card is a swatch; tab = white card + swatch header band of height
        `band`; badge = white rounded card (the swatch is exposed as self.sw for pills/numerals)."""
        sk = self.skin
        if not sk:
            self.rect(x, y, w, h, self.S["bg"], self.S["line"], 2)
            return None
        r = sk["radius"]; bw = sk["border"]; st = sk["style"]
        if st == "flat":
            self.sw = None
            if w < 1400 and sk.get("flat_rule", True):
                self.rect(x, y, w, 2, self.S["fg"])
            return None
        light = self.variant == "light"
        sw = sk["swatches"][i % len(sk["swatches"])] if (i is not None and sk.get("swatches")) else None
        self.sw = sw
        edge = self._ink()
        self._shadows(x, y, w, h, r)
        if st == "fill" and sw:
            self.rr(x, y, w, h, sw, edge, bw, r)
            return self._ink_palette(sw)
        fill = sk["neutral"] if light else self.S["panel"]
        self.rr(x, y, w, h, fill, edge, bw, r)
        if st == "tab" and sw and band:
            self.rect(x + bw, y + bw, w - 2 * bw, band - bw, sw)
            self.rect(x + bw, y + band, w - 2 * bw, bw, edge)
            return self._ink_palette(fill) if light else None
        return self._ink_palette(fill) if light and st == "tab" else None

    def token(self, text, x, y, i=0, d=64, size=26):
        """Index token (agenda number, quiz letter, step number): swatch square or circle with the text centred.
        Returns the bottom y.  No-op fallback (plain text) without a skin."""
        sk = self.skin
        if not sk:
            return self.text(str(text), x, y, d, size, self.S["acc_big"], role="display")
        col = sk["swatches"][i % len(sk["swatches"])]; ink = self._ink()
        if sk["token"] == "plain":
            mh = fm.block_height(size, 1, FONTS["mono"], True)      # centre on the same line as the row text
            self.text(str(text), x, y + int((d - mh) / 2) + 4, d, size, self.S["fg"], role="mono", bold=True, grow=False)
            return y + d
        if sk["token"] == "circle":
            self.dot(x + d / 2, y + d / 2, d, col, ink, max(2, sk["border"]))
        else:
            self.rect(x + 4, y + 4, d, d, ink)
            self.rect(x, y, d, d, col, ink, 3)
        th = fm.block_height(size, 1, FONTS["display"], True)
        self.text(str(text), x, y + int((d - th) / 2) + 1, d, size, sk["ink"], role="display", bold=True,
                  align="center", grow=False)
        return y + d

    def sep(self, x, y, w):
        """Row separator: hairline, or the skin's ink rule (solid / dashed)."""
        sk = self.skin
        if not sk or not sk.get("sep"):
            return self.hline(x, y, w, self.S["line"])
        wd, dashed = sk["sep"]
        if dashed:
            return self.line(x, y, x + w, y, self._ink(), wd, True)
        return self.hline(x, y, w, self._ink(), wd)

    def frame(self, x, y, w, h):
        """Frame behind an image (hairline, or border + hard shadow)."""
        sk = self.skin
        if not sk:
            return self.rect(x - 2, y - 2, w + 4, h + 4, self.S["line"])
        self._shadows(x, y, w, h, sk["radius"] and 24)
        self.rr(x - sk["border"], y - sk["border"], w + 2 * sk["border"], h + 2 * sk["border"], self._ink(),
                radius=sk["radius"] and 24)

    def decor_title(self):
        """Title-page art for the skin; returns the width left for the title text."""
        sk = self.skin
        if not sk or not sk.get("decor"):
            return 1500
        ink, sw, bw = sk["ink"], sk["swatches"], sk["border"]
        if sk["decor"] == "stack":
            self.rect(1330 + 12, 170 + 12, 440, 440, ink)
            self.rect(1330, 170, 440, 440, sw[0], ink, 4)
            self.rect(1420 + 12, 260 + 12, 270, 270, sw[3])
            self.rect(1420, 260, 270, 270, sw[1], ink, 4)
            self.rect(1470, 320, 170, 90, "#FBD6E8", ink, 3)
            self.dot(1670, 600, 96, sw[2], ink, 4)
        elif sk["decor"] == "blocks":
            self.rect(1390 + 8, 190 + 8, 340, 200, ink)
            self.rect(1390, 190, 340, 200, sw[3], ink, 4)
            self.dot(1500, 470, 220, sw[0], ink, 4)
            self.rect(1560 + 8, 380 + 8, 220, 130, ink)
            self.rect(1560, 380, 220, 130, sw[1], ink, 4)
            self.rect(1360 + 8, 560 + 8, 160, 90, ink)
            self.rect(1360, 560, 160, 90, sw[2], ink, 4)
        else:
            for k, (dx, wd) in enumerate(((0, 420), (90, 380), (30, 460), (140, 300), (60, 400))):
                self.rr(1290 + dx, 190 + k * 108, wd, 84, sw[k % len(sw)], ink, 2, 42)
        return 1100

    def comp(self, key, default=None):
        """Tier 1.5 composition setting of the active skin (None without a skin)."""
        sk = self.skin
        return ((sk or {}).get("comp") or {}).get(key, default)

    def counter_text(self):
        return f"{PAGE_CTX['n']:02d} / {PAGE_CTX['total']:02d}"

    def title_color(self):
        sk = self.skin; S = self.S
        if sk and sk.get("title_acc") in (self.variant, "always"):
            return S["acc_big"]
        return S["fg"]

    def label(self, text, x, y, size=18, fill=None, color=None, width=None, align="left"):
        """Eyebrow / card label.  Plain accent text, or a pill / tag when the skin asks.  Returns bottom y."""
        S = self.S; sk = self.skin
        text = str(text)
        if sk and sk["eyebrow"] == "plain" and sk.get("eyebrow_font") == "mono":
            if sk.get("eyebrow_wrap"):
                text = sk["eyebrow_wrap"][0] + text + sk["eyebrow_wrap"][-1]
            return self.text(text.upper(), x, y, min(width or 800, 1900 - x), size, color or S["acc_small"], role="mono", tracking=2, align=align)
        if not sk or sk["eyebrow"] == "plain":
            return self.text(text.upper(), x, y, width or 800, size, color or S["acc_small"])
        font = FONTS["body"]; fs = round(size * 4 / 3) * 0.75
        tw = fm.text_width(text.upper(), fs, font, True) * 1.16 + 2 * (18 if sk["eyebrow"] == "pill" else 14)
        th = int(size * 2.1)
        pad = 18 if sk["eyebrow"] == "pill" else 14
        self.rr(x, y, int(tw), th, fill or sk["eyebrow_fill"], sk["ink"], max(2, sk["border"] // 2),
                th // 2 if sk["eyebrow"] == "pill" else 0)
        self.text(text.upper(), x + pad, y + (th - fm.block_height(size, 1, font, True)) // 2 + 1,
                  int(tw) + 80, size, sk["ink"], bold=True, grow=False)
        return y + th

    def chrome(self, eyebrow, title):
        """Eyebrow + title + hairline, the header every content slide shares."""
        S = self.S; sk = self.skin
        ty = 78
        al = self.comp("align", "left")
        if sk and sk.get("meta_rule"):
            if eyebrow:
                self.label(eyebrow, X0, 24, 15, width=(CW if al == "center" else None), align=al)
            if self.comp("header_counter"):
                self.text(self.counter_text(), XR - 300, 24, 300, 15, S["acc_small"], role="mono", align="right",
                          tracking=2, grow=False)
            self.hline(X0, 56, CW, S["line"])
            eyebrow = None
        if eyebrow:
            if sk and sk.get("eyebrow_font"):
                ty = max(ty, int(self.label(eyebrow, X0, 38, 15, width=(CW if al == "center" else None), align=al)) + 14)
            elif sk and sk["eyebrow"] != "plain":
                ty = max(ty, int(self.label(eyebrow, X0, 38, 17)) + 14)
            else:
                # taller faces (Oswald, Playfair) need the title nudged down a few px
                ty = max(ty, int(self.text(eyebrow, X0, 44, 800, 18, S["acc_small"])) + 2)
        if sk and sk["upper_titles"]:
            title = str(title).upper()
        elif sk and sk.get("title_case") == "lower":
            title = str(title).lower()
        size = fit_size(title, CW, self.comp("chrome_sizes") or [66, 60, 54, 48, 44, 40], FONTS["display"],
                        bool(sk and sk["title_bold"]))
        self.text(title, X0, ty, CW, size, self.title_color(), role="display", bold=bool(sk and sk["title_bold"]),
                  tracking=(sk or {}).get("title_track") or None, align=al)
        if sk and sk.get("rule_under") is False:
            pass
        elif sk and sk["rule"]:
            rw, rc = sk["rule"]
            self.hline(X0, RULE_Y, CW, rc if self.variant == "light" else S["fg"], rw)
        else:
            self.hline(X0, RULE_Y, CW, S["line"])

    def page(self):
        ft = self.comp("footer")
        if ft:
            S = self.S
            if ft == "strip":
                self.hline(X0, 842, CW, S["line"], 1)
                left = (self.params or {}).get("footer_text") or self.comp("footer_text", "")
                if left:
                    self.text(left, X0, 850, 900, 14, S["muted"], role="mono", tracking=2, grow=False)
                self.text(self.counter_text(), XR - 300, 850, 300, 14, S["muted"], role="mono", align="right",
                          tracking=2, grow=False)
            elif ft == "counter-left":
                self.text(self.counter_text(), X0, 836, 600, 15, S["acc_small"], role="mono", tracking=2, grow=False)
        return {"background": self.S["bg"], "elements": self.els}


def _pal(p):
    return resolve_palette(p.get("palette") or p.get("theme") or DEFAULT_PALETTE)


def _new(p, default_variant):
    return Page(_pal(p), p.get("variant") or default_variant, p.get("style") or p.get("skin"),
                p.get("font"), p)


# ============================================================ 1. title ======
def build_title(p):
    P = _new(p, "dark"); S = P.S
    al = P.comp("align", "left")
    if p.get("eyebrow"):
        if P.skin:
            P.label(p["eyebrow"], X0, 70, 21, width=(CW if al == "center" else None), align=al)
        else:
            P.text(str(p["eyebrow"]).upper(), X0, 84, 1500, 21, S["acc_small"])
    title = p["title"]
    if P.skin and P.skin["upper_titles"]:
        title = str(title).upper()
    elif P.skin and P.skin.get("title_case") == "lower":
        title = str(title).lower()
    tw_ = P.decor_title()
    if al == "center":
        tw_ = CW
    size = fit_size(title, tw_, P.comp("title_sizes") or [120, 108, 96, 88, 80, 72, 64],
                    FONTS["display"], max_lines=3)
    ty = P.comp("title_y", 230)
    y = P.text(title, X0, ty, tw_, size, P.title_color(), role="display", bold=bool(P.skin and P.skin["title_bold"]),
               align=al, tracking=(P.skin or {}).get("title_track") or None)
    y += 34
    rx = (1920 - 240) // 2 if al == "center" else X0
    if not (P.skin and P.skin.get("rule_under") is False and P.comp("no_title_rule")):
        P.hline(rx, y, 240, S["rule"], P.skin["rule"][0] + 2 if P.skin and P.skin["rule"] else 2)
    if p.get("subtitle"):
        sw_ = min(1400, tw_)
        y = P.text(p["subtitle"], (1920 - sw_) // 2 if al == "center" else X0, y + 34, sw_, 30, S["soft"], align=al)
    if p.get("footer"):
        P.text(p["footer"], X0, 800, CW if al == "center" else 1500, 21, S["muted"], align=al)
    return P.page()


# ============================================================ 2. content ====
def build_content(p):
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    items = p.get("items") or []
    code = p.get("panel") or []
    numbered = p.get("numbered", True)
    left_w = 760 if code else 1400
    y = TOP + 14
    for i, it in enumerate(items):
        if numbered and P.skin:
            P.token(i + 1, X0, y - 10, i, 52, 22)
            bottom = P.text(it, X0 + 78, y, left_w - 78, 24, S["fg"])
        elif numbered:
            P.text(f"{i + 1}.", X0, y, 56, 24, S["acc_small"])
            bottom = P.text(it, X0 + 56, y, left_w - 56, 24, S["fg"])
        else:
            bottom = P.text(it, X0, y, left_w, 24, S["fg"])
        y = bottom + 26
    if p.get("note"):
        P.sep(X0, y + 6, 520)
        P.text(p["note"], X0, y + 30, left_w, 22, S["muted"])
    if code:
        px, pw = 943, 877
        pitch = 50
        ph = min(BOT - TOP, 40 + len(code) * pitch + 12)
        P.rect(px, TOP, pw, ph, S["panel"], S["line"], 2)
        cy = TOP + 34
        for line in code:
            col = S["acc_small"] if str(line).lstrip().startswith("#") else S["fg"]
            bottom = P.text(line, px + 40, cy, pw - 80, 21, col, role="mono")
            cy = max(cy + pitch, bottom + 8)
    return P.page()


# ============================================================ 3. cards ======
def build_cards(p):
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    cards = p["cards"]
    n = len(cards)
    cols = 2 if n == 4 else min(3, n)
    rows = -(-n // cols)
    gap, vgap = 28, 24
    ch = 296 if rows == 2 else 360
    cw = (CW - gap * (cols - 1)) // cols
    for i, c in enumerate(cards):
        cx = X0 + (i % cols) * (cw + gap)
        cy = TOP + (i // cols) * (ch + vgap)
        C = P.card(cx, cy, cw, ch, i, band=92) or S
        y = cy + 34
        iw = cw - 80
        if c.get("label"):
            y = P.label(c["label"], cx + 40, y, 18,
                        fill=(P.sw if P.skin and P.skin["style"] == "badge" else P.skin and P.skin["paper"]),
                        color=C["acc_small"], width=iw) + 10
        if c.get("value"):
            vs = fit_size(c["value"], iw, [54, 48, 44, 40, 36],
                          FONTS["display"])
            y = P.text(c["value"], cx + 40, y, iw, vs, C["fg"],
                       role="display", bold=bool(P.skin and P.skin["title_bold"])) + 6
        if c.get("text"):
            P.text(c["text"], cx + 40, y, iw, 22, C["fg"])
    return P.page()


# ============================================================ 4. stats ======
def build_stats(p):
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    stats = p["stats"]
    n = len(stats)
    gap = 60
    colw = (CW - gap * (n - 1)) // n
    inner = colw - 40
    size = min(fit_size(s["value"], inner, [132, 120, 108, 96, 84, 72, 60, 54],
                        FONTS["display"]) for s in stats)
    sk = P.skin
    need = max(text_h(s["value"], size, colw, FONTS["display"]) + 42
               + text_h(s["caption"], 24, inner, FONTS["body"]) for s in stats)
    for i, s in enumerate(stats):
        cx = X0 + i * (colw + gap)
        C = S
        if sk:
            C = P.card(cx - 28, TOP + 50, inner + 56, int(need) + 130, i, band=26) or S
        y = P.text(s["value"], cx, TOP + 100, colw, size, C["fg"] if sk else S["acc_big"],
                   role="display", bold=bool(sk and sk["title_bold"]))
        if sk and sk["style"] == "badge":
            P.hline(cx, y + 18, inner, P.sw, 8)
        elif sk:
            P.sep(cx, y + 18, inner)
        else:
            P.hline(cx, y + 18, inner, C["line"], 2)
        P.text(s["caption"], cx, y + 42, inner, 24, C["fg"])
    return P.page()


# ============================================================ 5. table ======
def build_table(p):
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    headers, rows = p["headers"], p["rows"]
    mono = set(p.get("mono_cols") or [])
    ncol = len(headers)
    weights = p.get("widths") or ([24] + [76 / (ncol - 1)] * (ncol - 1))
    tot = float(sum(weights))
    widths = [int(CW * w / tot) for w in weights]
    xs = [X0 + sum(widths[:i]) for i in range(ncol)]
    sk = P.skin
    hy = TOP + 50
    pitch = min(92, (BOT - hy) // max(1, len(rows)))
    quiet = bool(sk and sk["style"] == "flat" and not sk.get("flat_rule", True))   # hairlines only (vellum)
    if sk and not quiet:
        ink = sk["ink"] if P.variant == "light" else S["fg"]
        P.rr(X0, TOP - 8, CW, 58 + pitch * len(rows) + 4, sk["neutral"] if P.variant == "light" else S["panel"],
             ink, sk["border"], min(sk["radius"], 28))
        if sk["head_band"]:
            P.rect(X0, TOP - 8, CW, 58, ink)
    for c, h in enumerate(headers):
        P.text(str(h).upper(), xs[c] + (16 if (sk and not quiet) else 0), TOP + 4, widths[c] - 20, 18,
               (sk["paper"] if sk and sk["head_band"] and P.variant == "light" else S["muted"]) if sk else S["muted"],
               bold=bool(sk))
    if quiet:
        P.hline(X0, hy, CW, S["line"])
    else:
        P.hline(X0, hy, CW, S["line"] if not sk else (sk["ink"] if P.variant == "light" else S["fg"]), 2 if not sk else sk["border"] // 2 + 1)
    for r, row in enumerate(rows):
        ry = hy + r * pitch
        xo = 16 if (sk and not quiet) else 0
        for c, cell in enumerate(row):
            if c in mono:
                P.text(cell, xs[c] + xo, ry + pitch // 2 - 22, widths[c] - 20, 21,
                       S["fg"], role="mono")
            else:
                P.text(cell, xs[c] + xo, ry + pitch // 2 - 22, widths[c] - 20, 22,
                       S["fg"], bold=(c == 0))
        if r < len(rows) - 1:
            P.hline(X0, ry + pitch, CW, S["line"] if (not sk or quiet) else (sk["ink"] if P.variant == "light" else S["fg"]), 2)
    return P.page()


# ============================================================ 6. ledger =====
def build_ledger(p):
    P = _new(p, "dark"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    rows = p["rows"]
    pitch = min(110, (BOT - TOP) // len(rows))
    for i, r in enumerate(rows):
        ry = TOP + 40 + i * pitch
        ls = fit_size(r["label"], 360, [30, 26, 22], FONTS["display"])
        P.text(r["label"], X0, ry, 360, ls, S["acc_big"], role="display")
        P.text(r["text"], 480, ry + 4, 1340, 24, S["fg"])
        if i < len(rows) - 1:
            P.sep(X0, ry + pitch - 22, CW)
    return P.page()


# ============================================================ 7. section ====
def build_section(p):
    P = _new(p, "light"); S = P.S
    # ghost numeral sits entirely above the title block so no boxes overlap
    gsz = next((g for g in (230, 200, 170, 140, 110)
                if text_h(str(p["number"]), g, 940, FONTS["display"]) <= 370),
               110)
    P.text(str(p["number"]), 880, 20, 940, gsz, S["ghost"], role="display",
           align="right")
    title = p["title"]
    size = fit_size(title, 1000, [90, 80, 72, 64, 56], FONTS["display"],
                    max_lines=2)
    al = P.comp("align", "left")
    ty = P.comp("section_y", 430)
    if P.skin and al == "center":
        P.rect((1920 - 72) // 2, ty - 40, 72, 6, S["fg"])
    elif P.skin:
        P.rr(X0, ty - 52, 150, 24, (S["fg"] if P.skin["style"] == "flat" else P.skin["swatches"][0]), P._ink(), P.skin["border"] // 2 + 1, 12 if P.skin["style"] == "badge" else 0)
    else:
        P.rect(X0, ty - 40, 72, 8, S["acc_big"])
    if al == "center":
        y = P.text(title, X0, ty, CW, size, P.title_color(), role="display", align="center",
                   bold=bool(P.skin and P.skin["title_bold"]))
        if p.get("lead"):
            P.text(p["lead"], (1920 - 900) // 2, y + 22, 900, 24, S["muted"], align="center")
    else:
        y = P.text(title, X0, ty, 1000, size, P.title_color(), role="display",
                   bold=bool(P.skin and P.skin["title_bold"]))
        if p.get("lead"):
            P.text(p["lead"], X0, y + 22, 900, 24, S["muted"])
    labels = p.get("rail") or []
    if labels:
        P.hline(X0, 770, CW, S["line"])
        cur = int(p.get("current", 0))
        x = X0
        # Dots align to the CAPITALS, not the text box: the box also holds
        # the ascender/descender room, so the capitals' visual centre sits
        # about 5 px below the box top (measured in the app, 2026-10-12:
        # centring on the box put the dots ~8 px too low).
        label_y, dot_y = 797, 802
        for i, lab in enumerate(labels):
            if i < cur:
                P.dot(x + 6, dot_y, 12, S["muted"])
            elif i == cur:
                P.dot(x + 6, dot_y, 12, S["acc_big"])
            else:
                P.dot(x + 6, dot_y, 12, S["bg"], S["muted"], 2)
            col = S["acc_small"] if i == cur else S["muted"]
            lab = str(lab).upper()
            lw = int(len(lab) * 13) + 12      # mono: ~0.6em per char at 21px
            P.text(lab, x + 26, label_y, lw, 16, col, role="mono")
            x += 26 + lw + 50
    return P.page()


# ============================================================ 8. agenda =====
def build_agenda(p):
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    items = p["items"]
    pitch = min(124, (BOT - TOP) // len(items))
    for i, it in enumerate(items):
        ry = TOP + 36 + i * pitch
        if P.skin:
            P.token(f"{i + 1:02d}", X0, ry - 14, i)
        else:
            P.text(f"{i + 1:02d}", X0, ry, 120, 30, S["acc_big"], role="display")
        link = {"to_page": int(it["page"])} if it.get("page") else None
        P.text(it["title"], 250, ry, 760, 30, S["fg"], role="display",
               link=link)
        if it.get("text"):
            P.text(it["text"], 1040, ry + 6, 780, 22, S["muted"])
        if i < len(items) - 1:
            P.sep(X0, ry + pitch - 24, CW)
    return P.page()


# ============================================================ 9. quiz =======
def build_quiz(p):
    P = _new(p, "light"); S = P.S
    qy = 78
    if p.get("eyebrow"):
        qy = max(qy, int(P.text(p["eyebrow"], X0, 44, 800, 18,
                                S["acc_small"])) + 2)
    q = p["question"]
    qs = fit_size(q, CW, [48, 44, 40, 36, 32], FONTS["display"], max_lines=3)
    y = P.text(q, X0, qy, CW, qs, S["fg"], role="display")
    ry = y + 18
    P.sep(X0, ry, CW)
    opts = p["options"]
    start = ry + 28
    pitch = min(124, (BOT - start) // len(opts))
    for i, o in enumerate(opts):
        oy = start + i * pitch
        if P.skin:
            P.token(chr(65 + i), X0, oy - 12, i, 64, 28)
        else:
            P.text(chr(65 + i), X0, oy, 90, 33, S["acc_big"], role="display")
        P.text(o, 200, oy + 4, 1500, 28, S["fg"])
        if i < len(opts) - 1:
            P.sep(X0, oy + pitch - 20, CW)
    return P.page()


# ============================================================ 10. vocab =====
def build_vocab(p):
    P = _new(p, "light"); S = P.S
    if p.get("eyebrow"):
        P.text(p["eyebrow"], X0, 44, 800, 18, S["acc_small"])
    term = p["term"]
    ts = fit_size(term, CW, [120, 108, 96, 84, 72], FONTS["display"])
    y = P.text(term, X0, 100, CW, ts, S["fg"], role="display")
    if p.get("pron"):
        y = P.text(p["pron"], X0, y + 6, CW, 20, S["muted"], role="mono")
    P.sep(X0, y + 28, CW)
    y += 62
    if P.skin:
        P.label("DEFINITION", X0, y, 17)
        y = P.text(p["definition"], X0, y + 62, 1500, 30, S["fg"]) - 10
    else:
        P.text("DEFINITION", X0, y, 400, 18, S["acc_small"])
        y = P.text(p["definition"], X0, y + 36, 1500, 30, S["fg"])
    if p.get("example"):
        y += 36
        if P.skin:
            P.label("EXAMPLE", X0, y, 17, fill=P.skin["swatches"][1])
            P.text(p["example"], X0, y + 62, 1500, 26, S["muted"])
        else:
            P.text("EXAMPLE", X0, y, 400, 18, S["acc_small"])
            P.text(p["example"], X0, y + 36, 1500, 26, S["muted"])
    return P.page()


# ============================================================ 11. quote =====
def build_quote(p):
    P = _new(p, "light"); S = P.S
    q = p["quote"]
    qs = fit_size(q, 1350, [54, 48, 44, 40, 36, 32], FONTS["display"],
                  max_lines=5)
    if P.skin:
        qh = text_h(q, qs, 1350, FONTS["display"]) + 44 + 26 + 60 + (28 if p.get("role") else 0)
        qy = max(150, int((880 - 120 - qh) / 2) - 40)
        C = P.card(200, qy, 1520, int(qh) + 150, 0) or S
        if P.comp("align") == "center":
            P.text("\u201c", (1920 - 42) // 2, qy - 14, 42, 84, C["fg"], role="display", bold=True, grow=False)
        else:
            P.text("\u201c", 236, qy - 14, 42, 150, C["fg"], role="display", bold=True, grow=False)
        S = C
        top = qy + (136 if P.comp("align") == "center" else 110)
    else:
        P.text("“", 80, 30, 180, 330, S["ghost"], role="display")
        top = 310
    cen = P.comp("align") == "center"
    al = "center" if cen else "left"
    y = P.text(q, 280, top, 1350, qs, S["fg"], role="display", align=al)
    y += 44
    P.hline((1920 - 240) // 2 if cen else 280, y, 240, S["rule"])
    bx, bw = (360, 1200) if cen else (280, 1200)
    if p.get("by"):
        y = P.text(str(p["by"]).upper(), bx, y + 26, bw, 21, S["acc_small"], align=al)
    if p.get("role"):
        P.text(p["role"], bx, y + 6, bw, 20, S["muted"], align=al)
    return P.page()


# ============================================================ 12. steps =====
def build_steps(p):
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    steps = p["steps"]
    n = len(steps)
    gap = 28
    cw = (CW - gap * (n - 1)) // n
    ch = 290
    iw = cw - 80
    need = 0
    for s in steps:
        h = 30 + text_h("1", 54, iw, FONTS["display"]) + 8
        if isinstance(s, dict):
            if s.get("title"):
                h += text_h(s["title"], 26, iw, FONTS["display"], True) + 6
            h += text_h(s.get("text", ""), 22, iw, FONTS["body"])
        else:
            h += text_h(s, 24, iw, FONTS["body"])
        need = max(need, h + 30)
    ch = max(ch, int(need))
    for i, s in enumerate(steps):
        cx = X0 + i * (cw + gap)
        C = P.card(cx, TOP, cw, ch, i, band=118) or S
        if P.skin and P.skin["style"] == "badge":
            y = P.token(i + 1, cx + 40, TOP + 28, i, 76, 34) + 14
        else:
            y = P.text(str(i + 1), cx + 40, TOP + 30, iw, 54, C["acc_big"],
                       role="display", bold=bool(P.skin and P.skin["title_bold"])) + 8
            if P.skin and P.skin["style"] == "tab":
                y = max(y, TOP + 118 + 22)
        if isinstance(s, dict):
            if s.get("title"):
                y = P.text(s["title"], cx + 40, y, iw, 26, C["fg"],
                           role="display", bold=True) + 6
            P.text(s.get("text", ""), cx + 40, y, iw, 22, C["fg"])
        else:
            P.text(s, cx + 40, y, iw, 24, C["fg"])
    notes = p.get("notes") or []
    if notes:
        ncw = (CW - 60) // len(notes)
        for i, t in enumerate(notes):
            P.text(t, X0 + i * (ncw + 60), TOP + ch + 44, ncw, 22, S["muted"])
    return P.page()


# ============================================================ 13. compare ===
def build_compare(p):
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    gap = 80
    cw = (CW - gap) // 2
    if not P.skin:
        P.rect(X0 + cw + gap // 2 - 1, TOP + 10, 2, 560, S["line"])
    for side, key in enumerate(("left", "right")):
        col = p[key]
        x = X0 + side * (cw + gap)
        y = TOP + 10
        C = S
        if P.skin:
            C = P.card(x - 30, TOP - 14, cw + 60, BOT - TOP + 20, side, band=0) or S
            x += 6; y += 14
        if col.get("label"):
            y = P.text(str(col["label"]).upper(), x, y, cw, 18,
                       C["acc_small"]) + 8
        hs = fit_size(col["heading"], cw - (12 if P.skin else 0), [40, 36, 32], FONTS["display"])
        y = P.text(col["heading"], x, y, cw - (12 if P.skin else 0), hs, C["fg"], role="display",
                   bold=bool(P.skin and P.skin["title_bold"])) + 18
        if P.skin:
            P.sep(x, y, cw - 12)
        else:
            P.hline(x, y, cw, S["line"])
        y += 30
        items = col["items"]
        iw = cw - 34
        size = fit_stack(items, iw, [26, 24, 22, 20], 22, BOT - y, FONTS["body"])
        for it in items:
            # 0.50 (was 0.55): the app showed the dots ~2 px below the
            # x-height centre of the first line.
            P.dot(x + 6, y + int(size * 4 / 3 * 0.50), 10, C["fg"] if P.skin else S["acc_big"])
            y = P.text(it, x + 34, y, iw - (12 if P.skin else 0), size, C["fg"]) + 22
    return P.page()


# =========================================================== 14. timeline ===
def build_timeline(p):
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    events = p["events"]
    n = len(events)
    gap = 40
    colw = (CW - gap * (n - 1)) // n
    ly = 490
    cur = p.get("current")
    if P.skin:
        P.hline(X0, ly - 2, CW, P._ink(), P.skin["border"])
    else:
        P.hline(X0, ly, CW, S["line"])
    for i, e in enumerate(events):
        cx = X0 + i * (colw + gap)
        if P.skin:
            sw_ = P.skin["swatches"][i % len(P.skin["swatches"])]
            if cur is not None and i > int(cur):
                sw_ = S["bg"]
            P.dot(cx + 14, ly, 30, sw_, P._ink(), P.skin["border"] // 2 + 2)
        elif cur is None or i == int(cur):
            P.dot(cx + 9, ly + 1, 18, S["acc_big"])
        elif i < int(cur):
            P.dot(cx + 9, ly + 1, 18, S["muted"])
        else:
            P.dot(cx + 9, ly + 1, 18, S["bg"], S["muted"], 2)
        if e.get("label") and P.skin:
            P.label(e["label"], cx, ly - 78, 16, fill=P.skin["swatches"][i % len(P.skin["swatches"])], width=400)
        elif e.get("label"):
            lab = str(e["label"]).upper()
            ls = fit_size(lab, colw, [20, 18, 16], FONTS["mono"])
            P.text(lab, cx, ly - 66, colw, ls, S["acc_small"], role="mono")
        ts = fit_size(e["title"], colw, [32, 28, 26, 24, 22], FONTS["display"],
                      max_lines=2)
        y = P.text(e["title"], cx, ly + 44, colw, ts, S["fg"],
                   role="display") + 12
        if e.get("text"):
            size = 22
            P.text(e["text"], cx, y, colw, size, S["muted"])
    return P.page()


# ============================================================ 15. image =====
IMG_W, IMG_H = 1000, 620


def build_image(p):
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    w = int(p.get("image_w") or IMG_W)
    h = int(p.get("image_h") or IMG_H)
    h = min(h, BOT - TOP)
    P.frame(X0, TOP, w, h)      # hairline frame (skin: border + hard shadow)
    P.image(p["src"], X0, TOP, w, h)
    cx = X0 + w + 60
    cw = XR - cx
    y = TOP
    if p.get("kicker"):
        y = P.text(str(p["kicker"]).upper(), cx, y, cw, 18, S["acc_small"]) + 14
    if p.get("caption"):
        cs = fit_size(p["caption"], cw, [30, 28, 26, 24, 22],
                      FONTS["display"], max_lines=9)
        P.text(p["caption"], cx, y, cw, cs, S["fg"], role="display")
    if p.get("credit"):
        P.text(p["credit"], cx, TOP + h - 36, cw, 18, S["muted"])
    return P.page()


# ======================================================== 16. exit ticket ===
def build_exit_ticket(p):
    P = _new(p, "light"); S = P.S
    P.text(p.get("eyebrow") or "Exit ticket", X0, 44, 800, 18, S["acc_small"])
    if p.get("name_line", True):
        P.text("NAME", 1420, 44, 80, 18, S["muted"])
        P.hline(1510, 64, 310, S["muted"])
    q = p["prompt"]
    qs = fit_size(q, CW, [54, 48, 44, 40, 36], FONTS["display"], max_lines=3)
    y = P.text(q, X0, 90, CW, qs, S["fg"], role="display")
    if p.get("hint"):
        y = P.text(p["hint"], X0, y + 16, CW, 22, S["muted"])
    n = int(p.get("lines") or 4)
    start = y + 90
    pitch = min(110, (BOT - start) // n)
    for i in range(n):
        P.sep(X0, start + i * pitch, CW)
    return P.page()


# ========================================================== 17. checklist ===
def build_checklist(p):
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    items = [i if isinstance(i, dict) else {"text": i} for i in p["items"]]
    n = len(items)
    cols = 2 if n > 5 else 1
    rows = -(-n // cols)
    gap = 80
    cw = (CW - gap * (cols - 1)) // cols if cols > 1 else 1400
    pitch = min(110, (BOT - TOP - 20) // rows)
    for i, it in enumerate(items):
        x = X0 + (i // rows) * (cw + gap)
        ry = TOP + 20 + (i % rows) * pitch
        # Box centre aligns to the capitals of the 28pt text (measured in the
        # app 2026-10-12: the first version, ry+4, sat ~6 px low).
        if P.skin:
            P.rect(x + 4, ry + 2, 36, 36, P.skin["ink"] if P.variant == "light" else S["fg"])
            P.rect(x, ry - 2, 36, 36, P.skin["swatches"][i % len(P.skin["swatches"])] if it.get("done") else S["bg"],
                   P._ink(), 3)
            if it.get("done"):
                P.rect(x + 9, ry + 7, 18, 18, P._ink())
        else:
            P.rect(x, ry - 2, 36, 36, S["bg"], S["muted"], 2)
            if it.get("done"):
                P.rect(x + 9, ry + 7, 18, 18, S["acc_big"])
        P.text(it["text"], x + 64, ry, cw - 64, 28, S["fg"])
        if (i % rows) < rows - 1 and i < n - 1:
            P.sep(x, ry + pitch - 20, cw)
    return P.page()


# ======================================================== 18. big number ====
def build_big_number(p):
    P = _new(p, "light"); S = P.S
    if p.get("eyebrow"):
        if P.skin and P.skin.get("eyebrow_font"):
            P.label(p["eyebrow"], X0, 44, 15)
        else:
            P.text(p["eyebrow"], X0, 44, 800, 18, S["acc_small"])
    v = str(p["value"])
    size = fit_size(v, CW, [240, 216, 192, 168, 144, 120, 96],
                    FONTS["display"])
    cs = fit_size(p["caption"], 1400, [44, 40, 36, 32], FONTS["display"],
                  max_lines=2)
    C = S
    if P.skin:
        tot = 130 + text_h(v, size, CW, FONTS["display"]) + 22 + 34 + text_h(p["caption"], cs, 1400, FONTS["display"])
        if p.get("context"):
            tot += 22 + text_h(p["context"], 24, 1300, FONTS["body"])
        C = P.card(X0 - 44, 96, CW + 88, min(int(tot) + 40, 880) - 96, 0, band=0) or S
    cen = P.comp("align") == "center"
    al = "center" if cen else "left"
    y = P.text(v, X0, 130, CW, size, (S["acc_big"] if P.skin["style"] == "flat" and not P.skin.get("fg_accents") else C["fg"]) if P.skin else S["acc_big"], role="display",
               bold=bool(P.skin and P.skin["title_bold"]), align=al)
    y += 22
    if P.skin:
        P.sep((1920 - 240) // 2 if cen else X0, y, 240)
    else:
        P.hline(X0, y, 240, S["rule"])
    y = P.text(p["caption"], X0 if not cen else (1920 - 1400) // 2, y + 34, 1400, cs, C["fg"], role="display", align=al)
    if p.get("context"):
        P.text(p["context"], X0 if not cen else (1920 - 1300) // 2, y + 22, 1300, 24, C["muted"], align=al)
    return P.page()


# ===================================== 19-23. frontend-slides ports ======
# Ported from the layout presets in dreamid27/frontend-slides (MIT); geometry
# re-derived for 1920x1080 with all content above y=880. See
# MD/Frontend_Slides_Study.md.

def build_keynote_figure(p):
    """One hero number (left) + a ruled rail of 2-3 supporting stats (right)."""
    P = _new(p, "light"); S = P.S
    if p.get("eyebrow"):
        P.text(p["eyebrow"], X0, 44, 800, 18, S["acc_small"])
    v = str(p["value"])
    size = fit_size(v, 1000, [220, 200, 180, 160, 140, 120, 96], FONTS["display"])
    y = P.text(v, X0, 170, 1000, size, S["acc_big"], role="display")
    P.hline(X0, y + 18, 240, S["rule"])
    y = P.text(p["label"], X0, y + 44, 1000, 24, S["fg"], bold=True)
    if p.get("reading"):
        P.text(p["reading"], X0, y + 26, 820, 26, S["muted"])
    rx, rw = 1240, XR - 1240
    rows = p["rail"]; pitch = 230
    for i, r in enumerate(rows):
        ry = 200 + i * pitch
        P.hline(rx, ry, rw, S["line"])
        vs = fit_size(str(r["value"]), rw, [72, 64, 56, 48], FONTS["display"])
        yy = P.text(r["value"], rx, ry + 24, rw, vs, S["fg"], role="display")
        P.text(r["label"], rx, yy + 6, rw, 20, S["muted"])
    return P.page()


def build_hanging_numerals(p):
    """Exactly 3 items; giant faint numerals hang in the left gutter."""
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    items = p["items"]
    pitch = (BOT - TOP) // 3
    for i, it in enumerate(items):
        ry = TOP + i * pitch
        P.hline(X0, ry, CW, S["line"])
        P.text(f"{i + 1:02d}", X0, ry + 6, 320, 96, S["ghost"], role="display")
        ts = fit_size(it["title"], 1300, [44, 40, 36, 32], FONTS["display"])
        y = P.text(it["title"], 460, ry + 28, 1300, ts, S["fg"], role="display")
        P.text(it["text"], 460, y + 14, 1200, 24, S["muted"])
    return P.page()


def build_ratio_split(p):
    """Before (muted, left) faces after (accent, right) with a delta chip between."""
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    b, a = p["before"], p["after"]
    sizes = [200, 180, 160, 140, 120, 96, 80]
    size = min(fit_size(str(b["value"]), 700, sizes, FONTS["display"]),
               fit_size(str(a["value"]), 700, sizes, FONTS["display"]))
    while size > 80 and 330 + text_h(str(b["value"]), size, 700,
                                     FONTS["display"]) > 690:
        size -= 10
    y1 = P.text(b["value"], X0, 330, 700, size, S["muted"], role="display")
    P.text(a["value"], 1120, 330, 700, size, S["acc_big"], role="display")
    P.text(b["label"], X0, y1 + 20, 700, 26, S["muted"])
    P.text(a["label"], 1120, y1 + 20, 700, 26, S["fg"], bold=True)
    mid = 330 + int(size * 4 / 3 * 0.55)
    P.hline(830, mid, 70, S["line"])
    P.hline(1020, mid, 70, S["line"])
    P.rect(900, mid - 30, 120, 60, S["bg"], S["acc_small"], 2)
    P.text(p["delta"], 900, mid - 13, 120, 20, S["acc_small"], role="mono",
           align="center")
    if p.get("reading"):
        P.hline(X0, 760, CW, S["line"])
        P.text(p["reading"], X0, 790, 1400, 26, S["fg"])
    return P.page()


def build_bar_ledger(p):
    """3-4 labelled horizontal bars in true proportion; one highlighted."""
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    items = p["items"]
    hi = int(p.get("highlight", 0))
    vmax = max(float(i["value"]) for i in items)
    maxw = 900; bx = 620
    pitch = (BOT - TOP - 20) // len(items)
    for k, it in enumerate(items):
        ry = TOP + 20 + k * pitch
        P.text(it["label"], X0, ry + 6, 480, 28, S["fg"], bold=(k == hi))
        w = max(8, int(maxw * float(it["value"]) / vmax))
        P.rect(bx, ry, w, 56, S["acc_big"] if k == hi else S["muted"])
        shown = it.get("display", str(it["value"]))
        P.text(shown, bx + w + 20, ry + 6, 260, 28, S["acc_small"] if k == hi
               else S["fg"], role="display")
    if p.get("source"):
        P.text(p["source"], X0, 836, 1400, 16, S["muted"], role="mono")
    return P.page()


def build_lexicon(p):
    """Dictionary-entry grammar: headword, pronunciation, two numbered senses."""
    P = _new(p, "light"); S = P.S
    if p.get("eyebrow"):
        P.text(p["eyebrow"], X0, 44, 800, 18, S["acc_small"])
    t = str(p["term"]).lower()
    size = fit_size(t, CW, [132, 120, 108, 96, 84], FONTS["display"])
    y = P.text(t, X0, 120, CW, size, S["fg"], role="display")
    if p.get("pron"):
        y = P.text(p["pron"], X0, y + 10, 900, 20, S["acc_small"], role="mono")
    y += 40
    s1, s2 = p["senses"]
    P.hline(X0, y, CW, S["line"])
    P.text("1", X0, y + 26, 60, 24, S["muted"], role="mono")
    y1 = P.text(s1, 200, y + 22, 1400, 30, S["muted"])
    y = y1 + 28
    P.hline(X0, y, CW, S["line"])
    P.text("2", X0, y + 26, 60, 24, S["acc_small"], role="mono")
    y2 = P.text(s2, 200, y + 22, 1400, 30, S["fg"], bold=True)
    if p.get("usage"):
        P.hline(X0, y2 + 28, 240, S["rule"])
        P.text(p["usage"], X0, y2 + 52, 1300, 26, S["muted"])
    return P.page()


def build_spine(p):
    """Series 'spine' opening: tinted left column with a rotated, tracked
    series label (reads bottom-to-top), monogram and date; title on the right.
    Ported from frontend-slides' Spine preset (spine rule x:600)."""
    P = _new(p, "light"); S = P.S
    SPX = 600                                   # spine rule x
    P.rect(0, 0, SPX, 880, S["panel"])          # ends at the safe-area edge
    P.rect(SPX, 0, 2, 880, S["line"])
    cx = SPX // 2
    if p.get("monogram"):
        P.text(p["monogram"], cx - 150, 70, 300, 48, S["fg"], role="display",
               bold=True, align="center")
    label = str(p["label"]).upper()
    trk = 8                                     # pt of extra spacing per letter
    adv = 16 * 4 / 3 * 0.6 + trk * 4 / 3        # px per char, mono 16 pt
    lw = int(len(label) * adv) + 24
    lh = fm.block_height(16, 1, FONTS["mono"], True)
    P.text(label, cx - lw / 2, 470 - lh / 2, lw, 16, S["muted"], role="mono",
           align="center", tracking=trk, rotate=-90)
    if p.get("date"):
        P.text(str(p["date"]).upper(), cx - 200, 826, 400, 16, S["muted"],
               role="mono", align="center", tracking=2)
    fx, fw = 696, 1124
    if p.get("kicker"):
        P.text(str(p["kicker"]).upper(), fx, 170, fw, 16, S["acc_small"],
               role="mono", tracking=3)
    title = p["title"]
    lead_h = (text_h(p["lead"], 24, 760, FONTS["body"]) + 36
              if p.get("lead") else 0)
    size = next((z for z in [128, 120, 112, 104, 96, 88, 80, 72, 64]
                 if _lines(title, z, 1030, FONTS["display"]) <= 3
                 and 250 + text_h(title, z, 1030, FONTS["display"])
                 + lead_h <= 806), 64)
    y = P.text(title, fx, 250, 1030, size, S["fg"], role="display")
    if p.get("lead"):
        y = P.text(p["lead"], fx, y + 36, 760, 24, S["muted"])
    if p.get("counter"):
        P.text(str(p["counter"]).upper(), XR - 400, 826, 400, 16, S["muted"],
               role="mono", align="right", tracking=2)
    return P.page()


# ============================= batch 3: frontend-slides ports (7) ============
def _mix(fg, bg, a):
    """Pre-composited tint: fg at opacity `a` over bg (OLF alpha unconfirmed)."""
    f = [int(fg[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(bg[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x * a + y * (1 - a)):02X}" for x, y in zip(f, b))


def _footer(P, p):
    """Optional tracked mono footer: `source` bottom-left, `counter` bottom-right."""
    S = P.S
    if p.get("source"):
        P.text(str(p["source"]).upper(), X0, 826, 1200, 16, S["muted"],
               role="mono", tracking=2)
    if p.get("counter"):
        P.text(str(p["counter"]).upper(), XR - 400, 826, 400, 16, S["muted"],
               role="mono", align="right", tracking=2)


def build_chapter_gate(p):
    """Giant solid-faint chapter numeral right, title left, numbered rail below."""
    P = _new(p, "light"); S = P.S
    if p.get("kicker"):
        P.text(str(p["kicker"]).upper(), X0, 56, 800, 16, S["acc_small"],
               role="mono", tracking=3)
    P.text(f"{int(p['number']):02d}", 1150, 120, 670, 300, S["ghost"],
           role="display", align="right")
    title = p["title"]
    size = fit_size(title, 900, [80, 72, 64, 56], FONTS["display"],
                    max_lines=2)
    ty = 340
    P.rect(X0, ty - 40, 72, 8, S["acc_big"])
    y = P.text(title, X0, ty, 900, size, S["fg"], role="display")
    if p.get("framing"):
        P.text(p["framing"], X0, y + 22, 900, 24, S["muted"])
    labels = p.get("rail") or []
    if labels:
        P.hline(X0, 770, CW, S["line"])
        cur = int(p.get("current", 0))
        x = X0
        for i, lab in enumerate(labels):
            col = S["acc_small"] if i == cur else S["muted"]
            if i < cur:
                P.dot(x + 6, 802, 12, S["muted"])
            elif i == cur:
                P.dot(x + 6, 802, 12, S["acc_big"])
            else:
                P.dot(x + 6, 802, 12, S["bg"], S["muted"], 2)
            txt = f"{i + 1:02d} {str(lab).upper()}"
            lw = int(len(txt) * 13) + 12
            P.text(txt, x + 26, 797, lw, 16, col, role="mono", tracking=2)
            x += 26 + lw + 50
    return P.page()


def build_index_ledger(p):
    """The deck's contents at display scale: current part bright, rest faint."""
    P = _new(p, "light"); S = P.S
    if p.get("kicker"):
        P.text(str(p["kicker"]).upper(), X0, 56, 800, 16, S["acc_small"],
               role="mono", tracking=3)
    if p.get("counter"):
        P.text(str(p["counter"]).upper(), XR - 400, 56, 400, 16, S["muted"],
               role="mono", align="right", tracking=2)
    rows = p["rows"]; cur = int(p.get("current", 0))
    n = len(rows)
    avail = 800 - 150 - (80 if p.get("framing") else 0)
    pitch = min(124, avail // n)
    longest = max((str(r["title"]) if isinstance(r, dict) else str(r)
                   for r in rows), key=len)
    size = 40
    for sz in (72, 64, 56, 48, 44, 40):
        if (_lines(longest, sz, 1500, FONTS["display"]) == 1 and
                fm.block_height(sz, 1, FONTS["display"]) <= pitch - 6):
            size = sz
            break
    for i, r in enumerate(rows):
        title = r["title"] if isinstance(r, dict) else r
        link = {"to_page": int(r["page"])} if isinstance(r, dict) and r.get("page") else None
        ry = 150 + i * pitch
        on = i == cur
        if on:
            P.rect(X0, ry + 4, 12, int(size * 4 / 3) + 10, S["acc_big"])
        P.text(f"{i + 1:02d}", 160, ry + int(size * 0.42), 120, 20,
               S["acc_small"] if on else S["ghost"], role="mono", tracking=2)
        P.text(title, 290, ry, 1500, size, S["fg"] if on else S["ghost"],
               role="display", link=link)
    if p.get("framing"):
        P.text(p["framing"], 160, 150 + n * pitch + 20, 1100, 22, S["muted"])
    return P.page()


def build_staircase(p):
    """3-4 strictly ordered steps descending to the right; position = sequence."""
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    steps = p["steps"]
    n = len(steps)

    def _sh(st, cap, tsz, bsz):
        ts = fit_size(st["title"], 640, [z for z in (36, 34, 32, 28, 26, 24)
                                         if z <= cap], FONTS["display"])
        h = text_h(st["title"], ts, 640, FONTS["display"])
        if st.get("text"):
            h += 8 + text_h(st["text"], bsz, 560, FONTS["body"])
        return ts, h

    for cap, bsz in ((36, 22), (28, 20), (24, 18)):
        hs = [_sh(st, cap, 0, bsz)[1] for st in steps]
        pitch = max(150, int(max(hs[:-1] or hs)) + 14)
        if 262 + pitch * (n - 1) + hs[-1] <= BOT:
            break
    else:
        pitch = max(110, (BOT - 262 - int(hs[-1])) // max(1, n - 1))
    for k, st in enumerate(steps):
        x = X0 + k * 250
        y = 262 + k * pitch
        P.text(f"{k + 1:02d}", x, y + 12, 60, 20, S["acc_small"], role="mono",
               tracking=2)
        ts = _sh(st, cap, 0, bsz)[0]
        ty = P.text(st["title"], x + 70, y, 640, ts, S["fg"], role="display")
        if st.get("text"):
            P.text(st["text"], x + 70, ty + 8, 560, bsz, S["muted"])
    return P.page()


def build_annals(p):
    """Vertical chronicle: year gutter, spine nodes, titles, description column."""
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    ev = p["events"]; n = len(ev)
    pitch = 135 if n == 4 else 180
    y0 = 270
    ts = 34
    cys = []
    for k, e in enumerate(ev):
        y = y0 + k * pitch
        last = k == n - 1
        cy = y + int(ts * 4 / 3 * 0.42)
        cys.append(cy)
        P.text(str(e["year"]), 100, cy - 15, 212, 20,
               S["acc_small"] if last else S["muted"], role="mono",
               align="right", tracking=1)
        P.text(e["title"], 420, y, 700, ts, S["fg"], role="display")
        if e.get("text"):
            P.text(e["text"], 1150, y + 4, 670, 22, S["muted"])
    P.rect(359, cys[0], 2, cys[-1] - cys[0], S["line"])
    for k, cy in enumerate(cys):
        last = k == n - 1
        d = 18 if last else 12
        P.dot(360, cy, d, S["acc_big"] if last else S["fg"])
    _footer(P, p)
    return P.page()


def build_horizons(p):
    """Now / Next / Later columns; ink fades with distance (100 / 70 / 45 %)."""
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    cw, gut = 500, 110
    for k, (key, word, a) in enumerate((("now", "Now", 1.0), ("next", "Next", 0.70),
                                        ("later", "Later", 0.45))):
        col = p[key]; x = X0 + k * (cw + gut)
        fg = _mix(S["fg"], S["bg"], a); mu = _mix(S["muted"], S["bg"], a)
        ln = _mix(S["line"], S["bg"], 1.0)
        if k == 0:
            P.rect(x, 268, 14, 14, S["acc_big"])
            P.text(word, x + 28, 250, cw - 28, 40, fg, role="display")
        else:
            P.text(word, x, 250, cw, 40, fg, role="display")
        ry = max(318, int(250 + text_h(word, 40, cw, FONTS["display"])) + 6)
        P.text(str(col.get("range", "")).upper(), x, ry, cw, 16, mu,
               role="mono", tracking=2)
        P.hline(x, ry + 42, cw, ln)
        for i, it in enumerate(col["items"]):
            iy = ry + 72 + i * 150
            ty = P.text(it["title"], x, iy, cw, 28, fg, role="display")
            if it.get("note"):
                P.text(it["note"], x, ty + 6, cw, 20, mu)
    _footer(P, p)
    return P.page()


def build_colloquy(p):
    """Three real questions (right-aligned, display) answered across an axis."""
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    P.rect(959, 244, 2, 590, S["line"])
    for i, qa in enumerate(p["pairs"]):
        y = 256 + i * 205
        P.text(f"Q{i + 1}", 160, y, 760, 16, S["acc_small"], role="mono",
               align="right", tracking=2)
        P.text(f"A{i + 1}", 1000, y, 400, 16, S["muted"], role="mono",
               tracking=2)
        P.text(qa["q"], 160, y + 34, 760, 32, S["fg"], role="display",
               align="right")
        P.text(qa["a"], 1000, y + 34, 820, 24, S["muted"])
    _footer(P, p)
    return P.page()


def build_brief(p):
    """The reading slide: lead sentence, one paragraph, 2-3 margin notes."""
    P = _new(p, "light"); S = P.S
    if p.get("eyebrow"):
        P.text(p["eyebrow"], X0, 44, 800, 18, S["acc_small"])
    P.hline(X0, 110, CW, S["line"])
    lead = p["lead"]
    ls = fit_size(lead, 1250, [52, 48, 44, 40], FONTS["display"], max_lines=2)
    y = P.text(lead, X0, 170, 1250, ls, S["fg"], role="display")
    P.hline(X0, y + 26, 560, S["rule"])
    notes = p.get("notes") or []
    pw = 1150 if notes else 1400
    py = y + 60
    P.text(p["paragraph"], X0, py, pw, 24, S["fg"])
    for i, nt in enumerate(notes):
        ny = py + i * 150
        P.rect(1360, ny, 48, 2, S["acc_big"])
        P.text(nt, 1360, ny + 16, 460, 17, S["muted"], role="mono")
    _footer(P, p)
    return P.page()


# ===================== batch 4: closings (frontend-slides ports) =============
def _kicker(P, p, key="eyebrow", y=56):
    if p.get(key):
        P.text(str(p[key]).upper(), X0, y, 900, 16, P.S["acc_small"],
               role="mono", tracking=3)


def _counter_top(P, p, y=56):
    if p.get("counter"):
        P.text(str(p["counter"]).upper(), XR - 400, y, 400, 16, P.S["muted"],
               role="mono", align="right", tracking=2)


def build_settlement(p):
    """Close as a settled account: shown / asked / unlocked, double rule, last line."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p)
    P.hline(X0, 110, CW, S["line"])
    top, pitch = 150, 122
    for i, r in enumerate(p["rows"]):
        ry = top + i * pitch
        ask = i == 1
        P.text(str(r["label"]).upper(), X0, ry + 50, 420, 16,
               S["acc_small"] if ask else S["muted"], role="mono", tracking=3)
        es = fit_size(r["text"], 1150, [34, 32, 30, 28], FONTS["display"])
        h = text_h(r["text"], es, 1150, FONTS["display"])
        P.text(r["text"], XR - 1150, ry + (pitch - h) // 2, 1150, es,
               S["acc_big"] if ask else S["fg"], role="display", align="right")
        P.hline(X0, ry + pitch - 2, CW, S["line"])
    dy = top + 3 * pitch + 24
    P.hline(X0, dy, CW, S["fg"]); P.hline(X0, dy + 8, CW, S["fg"])
    size = fit_size(p["line"], 1600, [80, 72, 64, 56], FONTS["display"],
                    max_lines=2)
    P.text(p["line"], X0, dy + 56, 1600, size, S["fg"], role="display")
    _footer(P, {"source": p.get("contact"), "counter": p.get("counter")})
    return P.page()


def build_nightfall(p):
    """Inverted close: one final statement over a ruled band of three proven figures."""
    P = _new(p, "dark"); S = P.S
    _kicker(P, p)
    st = p["statement"]
    size = fit_size(st, 1300, [72, 64, 56, 48], FONTS["display"], max_lines=2)
    P.text(st, 310, 190, 1300, size, S["fg"], role="display", align="center")
    P.hline(310, 520, 1300, S["line"]); P.hline(310, 700, 1300, S["line"])
    acc = p.get("accent")
    for i, f in enumerate(p["figures"]):
        cx = 310 + i * 433
        on = acc is not None and int(acc) == i
        P.text(str(f["value"]), cx, 552, 433, 40, S["acc_big"] if on else S["fg"],
               role="mono", align="center")
        P.text(str(f["label"]).upper(), cx, 628, 433, 16, S["muted"],
               role="mono", align="center", tracking=2)
    if p.get("contact"):
        P.text(str(p["contact"]).upper(), X0, 790, CW, 16, S["muted"],
               role="mono", align="center", tracking=2)
    return P.page()


def build_whisper(p):
    """Anti-scale close: one quiet centred line under a tiny accent mark."""
    P = _new(p, "light"); S = P.S
    _counter_top(P, p)
    P.rect(955, 380, 10, 10, S["acc_big"])
    st = p["statement"]
    size = fit_size(st, CW, [44, 40, 36, 32], FONTS["display"])
    P.text(st, X0, 430, CW, size, S["fg"], role="display", align="center")
    if p.get("contact"):
        P.text(p["contact"], X0, 826, CW, 16, S["muted"], role="mono",
               align="center", tracking=1)
    return P.page()


def build_recap_rail(p):
    """The journey completed: every part a node, the last an open ring (what's next)."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p)
    _counter_top(P, p)
    st = p["statement"]
    size = fit_size(st, 1400, [96, 88, 80, 72], FONTS["display"], max_lines=2)
    P.text(st, X0, 130, 1400, size, S["fg"], role="display")
    nodes = p["nodes"]; n = len(nodes)
    ty = 520
    P.hline(X0, ty, CW, S["line"])
    x0, x1 = X0 + 8, XR - 8
    for i, lab in enumerate(nodes):
        cx = x0 + (x1 - x0) * i // (n - 1)
        last = i == n - 1
        if last:
            P.dot(cx, ty + 1, 20, S["bg"], S["acc_big"], 3)
        else:
            P.dot(cx, ty + 1, 12, S["muted"])
        col = S["acc_small"] if last else S["muted"]
        txt = str(lab).upper()
        if i == 0:
            P.text(txt, X0, ty + 26, 240, 16, col, role="mono", tracking=2)
        elif last:
            P.text(txt, XR - 240, ty + 26, 240, 16, col, role="mono",
                   align="right", tracking=2)
        else:
            P.text(txt, cx - 120, ty + 26, 240, 16, col, role="mono",
                   align="center", tracking=2)
    if p.get("coda"):
        P.text(p["coda"], X0, 640, 1000, 24, S["muted"])
    P.hline(X0, 800, CW, S["line"])
    if p.get("contact"):
        P.text(p["contact"], X0, 826, 1100, 16, S["muted"], role="mono",
               tracking=1)
    if p.get("org"):
        P.text(str(p["org"]).upper(), XR - 500, 826, 500, 16, S["muted"],
               role="mono", align="right", tracking=2)
    return P.page()


# ===================== batch 5: chart templates (frontend-slides ports) ======
# Chart helpers: every mark is a rect / line / circle computed from the data, in
# true proportion from a zero baseline (the presets' honesty rules). One accent
# mark per chart. Values are plain numbers; labels are formatted with `_num`.

def _num(v, signed=False):
    """1234.5 -> '1,234.5'; ints without a decimal point."""
    f = float(v)
    t = f"{abs(f):,.10g}" if abs(f) < 1e15 else str(f)
    if signed:
        return ("+" if f >= 0 else "\u2212") + t
    return ("\u2212" if f < 0 else "") + t


def _chart_head(P, p):
    P.chrome(p.get("eyebrow"), p["title"])
    if p.get("reading"):
        P.text(str(p["reading"]).upper(), X0, 222, CW, 16, P.S["muted"],
               role="mono", tracking=2)


def build_skyline(p):
    """6-10 chronological columns from a zero baseline; accent column last."""
    P = _new(p, "light"); S = P.S
    _chart_head(P, p)
    items = p["items"]; n = len(items)
    vals = [float(i["value"]) for i in items]
    vmax = max(vals)
    acc = p.get("accent")
    acc = n - 1 if acc is None else int(acc)
    base, maxh = 762, 430
    bw = min(110, int(CW / n * 0.62))
    quiet = _mix(S["muted"], S["bg"], 0.45)
    for i, it in enumerate(items):
        x = X0 + i * (CW - bw) // (n - 1)
        h = max(2, int(maxh * vals[i] / vmax)) if vals[i] > 0 else 0
        if h:
            P.rect(x, base - h, bw, h, S["acc_big"] if i == acc else quiet)
        P.text(str(it["label"]).upper(), x - 20, base + 14, bw + 40, 16,
               S["acc_small"] if i == acc else S["muted"], role="mono",
               align="center")
        if i == 0 or i == acc:
            txt = it.get("display") or _num(vals[i])
            P.text(txt, x - 40, base - h - 40, bw + 80, 20,
                   S["acc_small"] if i == acc else S["muted"], role="mono",
                   align="center")
    P.hline(X0, base, CW, S["line"])
    _footer(P, p)
    return P.page()


def build_tally(p):
    """One share as a 10x10 waffle filled in reading order; count = percentage."""
    P = _new(p, "light"); S = P.S
    _chart_head(P, p)
    pct = int(round(float(p["percent"])))
    cell, gap = 34, 10
    gx, gy = XR - (10 * cell + 9 * gap), 290
    for k in range(100):
        r, c = divmod(k, 10)
        P.rect(gx + c * (cell + gap), gy + r * (cell + gap), cell, cell,
               S["acc_big"] if k < pct else S["line"])
    fs = next((z for z in (200, 180, 160, 140, 120, 100)
               if 270 + text_h(f"{pct}%", z, 900, FONTS["display"])
               + 10 + text_h(p["sentence"], 28, 800, FONTS["body"]) <= 760),
              100)
    y = P.text(f"{pct}%", X0, 270, 900, fs, S["acc_big"], role="display")
    y = P.text(p["sentence"], X0, y + 10, 800, 28, S["fg"])
    if p.get("footnote"):
        P.text(str(p["footnote"]).upper(), X0, 770, 900, 16, S["muted"],
               role="mono", tracking=2)
    _footer(P, p)
    return P.page()


def build_bridge(p):
    """Waterfall: grounded start, floating signed steps, grounded accent end."""
    P = _new(p, "light"); S = P.S
    _chart_head(P, p)
    st, steps, en = p["start"], p["steps"], p["end"]
    cols = [("start", st)] + [("step", x) for x in steps] + [("end", en)]
    n = len(cols)
    w = {4: 220, 5: 200, 6: 180}[n]
    levels = [float(st["value"])]
    for x in steps:
        levels.append(levels[-1] + float(x["value"]))
    top = max(levels + [float(en["value"])]) * 1.06
    base, field = 760, 430
    k = field / top
    Y = lambda v: base - v * k
    P.hline(X0, base, CW, S["line"])
    for i, (kind, c) in enumerate(cols):
        x = X0 + i * (CW - w) // (n - 1)
        v = float(c["value"])
        if kind == "start":
            y0, y1 = Y(v), base
            P.rect(x, int(y0), w, int(y1 - y0), S["fg"]); lab_y = y0 - 34
            txt, col = _num(v), S["fg"]
        elif kind == "end":
            y0, y1 = Y(v), base
            P.rect(x, int(y0), w, int(y1 - y0), S["acc_big"]); lab_y = y0 - 34
            txt, col = _num(v), S["acc_small"]
        else:
            r0 = levels[i - 1]; r1 = levels[i]
            ya, yb = Y(max(r0, r1)), Y(min(r0, r1))
            if v >= 0:
                P.rect(x, int(ya), w, int(yb - ya), S["muted"]); lab_y = ya - 34
                col = S["muted"]
            else:
                P.rect(x, int(ya), w, int(yb - ya), S["bg"], S["muted"], 2)
                lab_y = yb + 12; col = S["muted"]
            txt = _num(v, signed=True)
        P.text(txt, x - 20, int(lab_y), w + 40, 20, col, role="mono",
               align="center")
        P.text(str(c["label"]).upper(), x - 20, base + 16, w + 40, 16,
               S["muted"], role="mono", align="center", tracking=1)
        if kind != "end":
            lvl = levels[i] if kind != "start" else levels[0]
            nx = X0 + (i + 1) * (CW - w) // (n - 1)
            P.line(x + w, int(Y(lvl)), nx, int(Y(lvl)), S["muted"], 2, True)
    _footer(P, p)
    return P.page()


def _rows_geometry(n):
    pitch = {3: 170, 4: 128, 5: 100}[n]
    return pitch, 330 + pitch // 2 - 20


def _lab_size(label, width=380, cap=46):
    """Row-label size: largest <=28 pt whose box stays within `cap` px."""
    return next((z for z in (28, 26, 24, 22, 20)
                 if text_h(label, z, width, FONTS["display"]) <= cap), 20)


def _zero_pole(P, x, unit):
    P.rect(x - 1, 290, 2, 490, P.S["line"])
    P.text(unit, x - 150, 788, 300, 16, P.S["muted"], role="mono",
           align="center", tracking=1)


def build_caliper(p):
    """Dumbbell rows: open 'then' marker to filled 'now' marker on a zero-poled scale."""
    P = _new(p, "light"); S = P.S
    _chart_head(P, p)
    rows = p["rows"]; n = len(rows)
    pitch, y0 = _rows_geometry(n)
    X_ZERO, X_MAX = 520, 1760
    vmax = max(max(float(r["then"]), float(r["now"])) for r in rows) * 1.08
    X = lambda v: X_ZERO + (X_MAX - X_ZERO) * float(v) / vmax
    acc = int(p.get("accent", 0))
    _zero_pole(P, X_ZERO, p.get("unit", "0"))
    for i, r in enumerate(rows):
        cy = y0 + i * pitch
        on = i == acc
        ink = S["acc_big"] if on else S["fg"]
        soft = S["acc_big"] if on else S["muted"]
        P.text(r["label"], 100, cy - 20, 380, _lab_size(r["label"]),
               S["acc_small"] if on else S["fg"],
               role="display", align="right")
        xa, xb = X(r["then"]), X(r["now"])
        lo, hi = min(xa, xb), max(xa, xb)
        P.rect(int(lo), cy - 2, int(hi - lo), 4, soft)
        P.rect(int(xa) - 10, cy - 10, 20, 20, S["bg"], soft, 3)
        P.rect(int(xb) - 10, cy - 10, 20, 20, ink)
        for xv, val in ((xa, r["then"]), (xb, r["now"])):
            lx = int(xv) + 22 if xv == hi else int(xv) - 22 - 90
            P.text(_num(val), lx, cy - 13, 90, 16,
                   S["acc_small"] if on else S["fg"], role="mono",
                   align="left" if xv == hi else "right")
        if i == 0:
            for xv, tag in ((xa, p.get("then_tag", "then")), (xb, p.get("now_tag", "now"))):
                P.text(str(tag).upper(), int(xv) - 60, cy - 52, 120, 16,
                       S["muted"], role="mono", align="center", tracking=1)
    _footer(P, p)
    return P.page()


def build_gamut(p):
    """Range rows: band from min to max with a median tick, one zero-poled scale."""
    P = _new(p, "light"); S = P.S
    _chart_head(P, p)
    rows = p["rows"]; n = len(rows)
    pitch, y0 = _rows_geometry(n)
    X_ZERO, X_MAX = 520, 1760
    vmax = max(float(r["max"]) for r in rows) * 1.10
    X = lambda v: X_ZERO + (X_MAX - X_ZERO) * float(v) / vmax
    acc = int(p.get("accent", 0))
    _zero_pole(P, X_ZERO, p.get("unit", "0"))
    for i, r in enumerate(rows):
        cy = y0 + i * pitch
        on = i == acc
        P.text(r["label"], 100, cy - 20, 380, _lab_size(r["label"]),
               S["acc_small"] if on else S["fg"],
               role="display", align="right")
        a, b, m = X(r["min"]), X(r["max"]), X(r["median"])
        band = _mix(S["acc_big"], S["bg"], 0.35) if on else S["line"]
        P.rect(int(a), cy - 12, int(b - a), 24, band)
        P.rect(int(m) - 3, cy - 20, 6, 40, S["acc_big"] if on else S["fg"])
        col = S["acc_small"] if on else S["muted"]
        P.text(_num(r["min"]), int(a) - 16 - 90, cy - 11, 90, 16, col, role="mono",
               align="right")
        P.text(_num(r["max"]), int(b) + 16, cy - 11, 90, 16, col, role="mono")
        P.text(_num(r["median"]), int(m) - 50, cy - 56, 100, 18,
               S["acc_small"] if on else S["fg"], role="mono", align="center")
    _footer(P, p)
    return P.page()


def build_datum(p):
    """Bullet rows: delivered as % of target against one vertical promise line."""
    P = _new(p, "light"); S = P.S
    _chart_head(P, p)
    rows = p["rows"]
    X0F, PX = 500, 7.5                          # 0% at x=500, 7.5 px per percent
    acc = int(p.get("accent", 0))
    xd = int(X0F + 100 * PX)
    P.text("TARGET", xd - 100, 276, 200, 16, S["muted"], role="mono",
           align="center", tracking=2)
    P.rect(xd - 1, 300, 2, 482, S["fg"])
    for i, r in enumerate(rows):
        cy = 380 + i * 160
        on = i == acc
        pct = min(120.0, 100.0 * float(r["actual"]) / float(r["target"]))
        P.text(r["label"], 100, cy - 54, 380, 28, S["acc_small"] if on else S["fg"],
               role="display")
        P.text(str(r.get("target_label", "")).upper(), 100, cy + 2, 380, 16,
               S["muted"], role="mono", tracking=1)
        P.rect(X0F, cy - 22, int(120 * PX), 44, S["line"])
        P.rect(X0F, cy - 22, max(4, int(pct * PX)), 44, S["acc_big"] if on else S["fg"])
        txt = r.get("display") or f"{_num(r['actual'])} / {_num(r['target'])}"
        P.text(txt, int(X0F + 120 * PX) + 24, cy - 12, 420, 20,
               S["acc_small"] if on else S["muted"], role="mono")
    P.text("0", X0F - 50, 790, 100, 16, S["muted"], role="mono", align="center")
    P.hline(X0F, 782, int(120 * PX), S["line"])
    _footer(P, p)
    return P.page()


# ===================== batch 6: path-based charts (aperture, tideline, quartet) =====
def build_aperture(p):
    """Thin-ring donut (total in the hole) + ledger that doubles as the legend."""
    P = _new(p, "light"); S = P.S
    _chart_head(P, p)
    segs = p["segments"]; n = len(segs)
    vals = [float(x["value"]) for x in segs]
    tot = sum(vals)
    acc = int(p.get("accent", 0))
    cx, cy, ro, ri = 400, 525, 235, 170
    gap = 6.0 / ((ro + ri) / 2) * 57.2958          # ~6 px of circumference
    a = 0.0
    shades = [0.62, 0.42, 0.30, 0.20, 0.14]
    k = 0
    cols = []
    for i, v in enumerate(vals):
        span = 360.0 * v / tot
        if i == acc:
            col = S["acc_big"]
        else:
            col = _mix(S["fg"], S["bg"], shades[min(k, 4)]); k += 1
        cols.append(col)
        P.sector(cx, cy, ro, ri, a + gap / 2, a + span - gap / 2, col)
        a += span
    P.text(str(p["total"]), cx - 150, cy - 90, 300, 66, S["fg"], role="display",
           align="center")
    if p.get("unit"):
        P.text(str(p["unit"]).upper(), cx - 150, cy + 50, 300, 16, S["muted"],
               role="mono", align="center", tracking=2)
    rowh = 110 if n <= 4 else 100
    y0 = 270
    lx, lw = 900, XR - 900
    P.hline(lx, y0, lw, S["line"])
    for i, sg in enumerate(segs):
        ry = y0 + i * rowh
        on = i == acc
        P.rect(lx, ry + rowh // 2 - 11, 22, 22, cols[i])
        nm = P.text(sg["name"], lx + 50, ry + 20, 520, 26,
                    S["fg"], bold=on)
        if sg.get("detail"):
            P.text(sg["detail"], lx + 50, nm + 2, 520, 16, S["muted"], role="mono")
        P.text(f"{int(round(vals[i] * 100 / tot))}%", XR - 220, ry + rowh // 2 - 20,
               220, 24, S["acc_small"] if on else S["fg"], role="mono",
               align="right")
        P.hline(lx, ry + rowh, lw, S["line"])
    _footer(P, p)
    return P.page()


def build_tideline(p):
    """One series as a straight-segment area from a zero baseline; start + end labels."""
    P = _new(p, "light"); S = P.S
    _chart_head(P, p)
    vals = [float(v) for v in p["values"]]; n = len(vals)
    XE, base, top = 1820, 760, 380
    ymax = max(vals) * 1.05
    pts = [(XE * i / (n - 1), base - top * v / ymax) for i, v in enumerate(vals)]
    P.area(pts, base, _mix(S["fg"], S["bg"], 0.14))
    P.polyline(pts, S["fg"], 4)
    P.hline(0, base, 1920, S["line"])
    ex, ey = pts[-1]
    P.dot(ex, ey, 18, S["acc_big"])
    ev = p.get("end_value") or _num(vals[-1])
    evh = text_h(str(ev), 44, 500, FONTS["display"])
    P.text(str(ev), XE - 500, int(ey) - 50 - evh, 500, 44, S["acc_small"],
           role="display", align="right")
    if p.get("end_label"):
        P.text(str(p["end_label"]).upper(), XE - 500, int(ey) - 44, 500, 16,
               S["muted"], role="mono", align="right", tracking=1)
    sv = p.get("start_label") or _num(vals[0])
    y100 = base - top * (vals[0] + (vals[1] - vals[0]) * (100 / (XE / (n - 1)))
                         if XE / (n - 1) > 100 else vals[0]) / ymax
    P.text(str(sv), X0, int(min(pts[0][1], y100)) - 56, 500, 16, S["muted"],
           role="mono")
    for t in p.get("ticks") or []:
        tx = XE * float(t["at"]) / (n - 1)
        P.text(str(t["label"]).upper(), int(tx) - 100, base + 14, 200, 16,
               S["muted"], role="mono", align="center", tracking=1)
    _footer(P, p)
    return P.page()


def build_quartet(p):
    """Four small multiples on ONE shared y-scale; one accent panel."""
    P = _new(p, "light"); S = P.S
    _chart_head(P, p)
    series = p["series"]
    ymax = max(float(v) for sr in series for v in sr["values"]) * 1.04
    acc = int(p.get("accent", 0))
    pw, ph, chh = 812, 250, 170
    xs = [X0, X0 + pw + 96]
    ys = [262, 548]
    for i, sr in enumerate(series):
        px, py = xs[i % 2], ys[i // 2]
        on = i == acc
        P.text(sr["name"], px, py, 560, 24, S["acc_small"] if on else S["fg"],
               role="display")
        end = sr.get("end") or _num(sr["values"][-1])
        P.text(str(end), px + pw - 200, py + 6, 200, 18, S["acc_small"] if on else S["fg"],
               role="mono", align="right")
        vals = [float(v) for v in sr["values"]]; m = len(vals)
        base = py + 64 + chh
        pts = [(px + pw * j / (m - 1), base - chh * v / ymax)
               for j, v in enumerate(vals)]
        P.area(pts, base, S["acc_big"] if on else _mix(S["fg"], S["bg"], 0.16))
        P.polyline(pts, S["acc_small"] if on else S["muted"], 3)
        P.hline(px, base, pw, S["line"])
    _footer(P, p)
    return P.page()


# ===================== batch 7: openings (frontend-slides opening presets) ========
def _mono(P, text, x, y, w, color, size=16, align="left", tracking=2):
    return P.text(str(text).upper(), x, y, w, size, color, role="mono",
                  align=align, tracking=tracking)


def _title_block(P, text, x, y, w, sizes, max_lines, color=None, align="left",
                 max_h=None):
    size = fit_size(text, w, sizes, FONTS["display"], max_lines=max_lines)
    if max_h:
        for z in sizes:
            if (z <= size and text_h(text, z, w, FONTS["display"]) <= max_h):
                size = z
                break
        else:
            size = sizes[-1]
    h = text_h(text, size, w, FONTS["display"])
    return size, h


def build_horizon(p):
    """A full-width rule is the horizon; the title stands on it."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p); _counter_top(P, p)
    hy = 480
    size, h = _title_block(P, p["title"], X0, 0, CW, [110, 100, 92, 84, 76, 68], 2,
                          max_h=hy - 16 - 100)
    P.text(p["title"], X0, hy - 16 - h, CW, size, S["fg"], role="display")
    P.hline(0, hy, 1920, S["line"])
    P.rect(X0, hy - 2, 240, 7, S["acc_big"])
    if p.get("lead"):
        P.text(p["lead"], X0, hy + 56, 720, 26, S["muted"])
    for i, m in enumerate(p.get("meta") or []):
        _mono(P, m, XR - 560, hy + 60 + i * 46, 560, S["muted"], align="right")
    return P.page()


def build_masthead(p):
    """Newspaper nameplate: one-line title, thick-thin rules, 3-part meta row, ghost cap."""
    P = _new(p, "light"); S = P.S
    title = p["title"]
    size = fit_size(title, CW, [96, 88, 80, 74, 68], FONTS["display"])
    h = text_h(title, size, CW, FONTS["display"])
    P.text(title, X0, 60, CW, size, S["fg"], role="display")
    y = 60 + h + 12
    P.hline(X0, y, CW, S["fg"], 5)
    m = p["meta"]
    _mono(P, m[0], X0, y + 24, 560, S["acc_small"], tracking=3)
    _mono(P, m[1], 700, y + 24, 520, S["muted"], align="center")
    _mono(P, m[2], XR - 560, y + 24, 560, S["muted"], align="right")
    P.hline(X0, y + 64, CW, S["line"])
    cap = str(p.get("dropcap") or title[0]).upper()[:1]
    ch = text_h(cap, 210, 420, FONTS["display"])
    P.text(cap, 60, 812 - ch, 420, 210, S["ghost"], role="display")
    lead = p["lead"]
    lh = text_h(lead, 28, 700, FONTS["body"])
    ly = 790 - lh
    P.rect(1120, ly - 34, 64, 8, S["acc_big"])
    P.text(lead, 1120, ly, 700, 28, S["muted"])
    _footer(P, p)
    return P.page()


def build_dossier(p):
    """Case-file opening: ruled 4-cell metadata grid, outlined chip, subject-line title."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p)
    P.hline(X0, 104, CW, S["line"])
    P.hline(X0, 150, CW, S["line"])
    P.hline(X0, 276, CW, S["line"])
    cw = CW // 4
    for i, c in enumerate(p["cells"]):
        x = X0 + i * cw
        if i:
            P.rect(x - 1, 150, 2, 126, S["line"])
        _mono(P, c["label"], x + (24 if i else 0), 172, cw - 30, S["muted"], size=14)
        P.text(c["value"], x + (24 if i else 0), 210, cw - 36, 26, S["fg"], role="display")
    chip = str(p["chip"]).upper()
    cwid = len(chip) * 19 + 64
    P.rect(X0, 330, cwid, 54, S["bg"], S["acc_big"], 2)
    _mono(P, chip, X0 + 32, 345, cwid - 40, S["acc_small"], size=17, tracking=3)
    title = p["title"]
    ldh = (text_h(p["lead"], 26, 1200, FONTS["body"]) + 28
           if p.get("lead") else 0)
    size = next((z for z in [88, 80, 72, 66, 60, 54]
                 if _lines(title, z, 1500, FONTS["display"]) <= 2
                 and 430 + text_h(title, z, 1500, FONTS["display"]) + ldh
                 <= 792), 54)
    y = P.text(title, X0, 430, 1500, size, S["fg"], role="display")
    if p.get("lead"):
        P.text(p["lead"], X0, y + 28, 1200, 26, S["muted"])
    P.hline(X0, 800, CW, S["line"])
    _footer(P, p)
    return P.page()


def build_prologue(p):
    """Centered epigraph above, left-anchored title below: floats vs. stands."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p); _counter_top(P, p)
    P.hline(X0, 104, CW, S["line"])
    ep = p["epigraph"]
    es = fit_size(ep, 1100, [40, 38, 36, 34, 32], FONTS["display"], max_lines=3)
    y = P.text(ep, 410, 170, 1100, es, S["fg"], role="display", align="center")
    _mono(P, "\u2014 " + str(p["attribution"]), 410, y + 24, 1100, S["muted"],
          align="center", tracking=3)
    P.rect(920, 470, 80, 4, S["acc_big"])
    title = p["title"]
    ts = fit_size(title, 1400, [70, 64, 60, 56], FONTS["display"], max_lines=2)
    y = P.text(title, X0, 510, 1400, ts, S["fg"], role="display")
    if p.get("subtitle"):
        P.text(p["subtitle"], X0, y + 14, 1400, 26, S["muted"])
    _footer(P, p)
    return P.page()


def build_monolith(p):
    """Symmetric: plumb line, centred 1-2 line title, tracked inscription, four corners."""
    P = _new(p, "light"); S = P.S
    c = p["corners"]
    _mono(P, c[0], X0, 56, 800, S["acc_small"], tracking=3)
    _mono(P, c[1], XR - 800, 56, 800, S["muted"], align="right")
    _mono(P, c[2], X0, 826, 800, S["muted"])
    _mono(P, c[3], XR - 800, 826, 800, S["muted"], align="right")
    P.rect(958, 0, 4, 190, S["acc_big"])
    title = p["title"]
    size = fit_size(title, CW, [140, 128, 116, 104, 96, 88], FONTS["display"],
                    max_lines=2)
    h = text_h(title, size, CW, FONTS["display"])
    y = max(240, 470 - h // 2)
    P.text(title, X0, y, CW, size, S["fg"], role="display", align="center")
    if p.get("inscription"):
        _mono(P, p["inscription"], X0, y + h + 40, CW, S["muted"], align="center",
              tracking=8)
    return P.page()


def build_corner_weight(p):
    """Heavy title top-left, small presenter card bottom-right, empty diagonal between."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p, y=64)
    title = p["title"]
    size = fit_size(title, 1100, [100, 92, 84, 76, 68], FONTS["display"], max_lines=3)
    y = P.text(title, X0, 120, 1100, size, S["fg"], role="display")
    P.hline(X0, y + 28, 200, S["line"])
    lines = p["card_lines"]
    nm_h = text_h(p["name"], 28, 700, FONTS["display"])
    card_h = 6 + 24 + nm_h + 16 + len(lines) * 36
    top = 850 - card_h
    P.rect(XR - 48, top, 48, 6, S["acc_big"])
    ny = top + 30
    P.text(p["name"], XR - 700, ny, 700, 28, S["fg"], role="display", align="right")
    for i, ln in enumerate(lines):
        _mono(P, ln, XR - 700, ny + nm_h + 16 + i * 36, 700, S["muted"],
              align="right")
    return P.page()


def build_atlas(p):
    """Survey-sheet opening: faint grid, corner references, crosshair + tag, lower-left title."""
    P = _new(p, "light"); S = P.S
    gl = _mix(S["line"], S["bg"], 0.55)
    for x in range(240, 1900, 240):
        P.rect(x, 0, 2, 880, gl)
    for y in range(160, 800, 160):
        P.rect(0, y, 1920, 2, gl)
    r = p["refs"]
    _mono(P, r[0], 40, 40, 400, S["muted"])
    _mono(P, r[1], 1920 - 440, 40, 400, S["muted"], align="right")
    _mono(P, r[2], 40, 826, 600, S["muted"])
    _mono(P, r[3], 1920 - 640, 826, 600, S["muted"], align="right")
    cx, cy = 1240, 300
    P.rect(cx - 56, cy - 1, 112, 3, S["acc_big"])
    P.rect(cx - 1, cy - 56, 3, 112, S["acc_big"])
    P.dot(cx, cy, 26, S["bg"], S["acc_big"], 3)
    _mono(P, p["tag"], cx + 80, cy - 12, 560, S["acc_small"], size=17, tracking=3)
    title = p["title"]
    lead = p.get("lead")
    lh = text_h(lead, 26, 780, FONTS["body"]) if lead else 0
    for size in (92, 84, 76, 70, 64, 56):
        if _lines(title, size, 1250, FONTS["display"]) > 2 and size > 56:
            continue
        h = text_h(title, size, 1250, FONTS["display"])
        top = 770 - lh - (30 if lead else 0) - h
        if top >= 340:
            break
    P.text(title, X0, top, 1250, size, S["fg"], role="display")
    if lead:
        P.text(lead, X0, top + h + 30, 780, 26, S["muted"])
    return P.page()


def build_marquee(p):
    """Offset marquee: ghost numeral right, accent bar, big left title, short lead."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p); _counter_top(P, p)
    P.hline(X0, 104, CW, S["line"])
    title = p["title"]
    lead = p.get("lead")
    lh = text_h(lead, 26, 900, FONTS["body"]) if lead else 0
    for size in (100, 92, 84, 76, 68, 60):
        if _lines(title, size, 1360, FONTS["display"]) > 3 and size > 60:
            continue
        h = text_h(title, size, 1360, FONTS["display"])
        top = 790 - lh - (36 if lead else 0) - h
        if top >= 420:
            break
    nz = next((g for g in (220, 190, 160, 130, 100)
               if 110 + text_h(str(p["numeral"]), g, 880, FONTS["display"])
               <= top - 48), 100)
    P.text(str(p["numeral"]), 980, 110, 880, nz, S["ghost"], role="display",
           align="right")
    P.rect(X0, top - 40, 72, 8, S["acc_big"])
    P.text(title, X0, top, 1360, size, S["fg"], role="display")
    if lead:
        P.text(lead, X0, top + h + 36, 900, 26, S["muted"])
    _footer(P, p)
    return P.page()


def build_poster(p):
    """Four stacked rows: solid, soft, solid, accent. No lead; context in chrome."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p); _counter_top(P, p)
    cols = [S["fg"], _mix(S["fg"], S["bg"], 0.45), S["fg"], S["acc_big"]]
    rows = [str(r).upper() for r in p["rows"]]
    psz = next((z for z in (90, 82, 74, 66, 58)
                if all(text_h(r, z, CW, FONTS["display"]) <= 164
                       for r in rows)), 58)
    for i, row in enumerate(rows):
        P.text(row, X0, 104 + i * 168, CW, psz, cols[i], role="display")
    _footer(P, p)
    return P.page()


# ===================== batch 8: remaining charts =================================
def build_terrace(p):
    """Histogram: 8-12 equal bins from a zero baseline, modal bin accent + only count."""
    P = _new(p, "light"); S = P.S
    _chart_head(P, p)
    counts = [float(c) for c in p["bins"]]; n = len(counts)
    edges = [str(e) for e in p["edges"]]
    base, maxh, gap = 760, 430, 6
    bw = (CW - gap * (n - 1)) / n
    vmax = max(counts); mode = counts.index(vmax)
    mass = _mix(S["fg"], S["bg"], 0.30)
    for i, c in enumerate(counts):
        h = max(2, int(maxh * c / vmax)) if c > 0 else 0
        x = X0 + i * (bw + gap)
        if h:
            P.rect(int(x), base - h, int(bw), h, S["acc_big"] if i == mode else mass)
        if i == mode:
            P.text(p.get("mode_label") or _num(c), int(x) - 40, base - h - 44,
                   int(bw) + 80, 20, S["acc_small"], role="mono", align="center")
    P.hline(X0, base, CW, S["line"])
    for i in range(0, n + 1, 2):
        ex = X0 + i * (bw + gap) - gap / 2
        P.text(edges[i], int(ex) - 70, base + 14, 140, 16, S["muted"], role="mono",
               align="center")
    _footer(P, p)
    return P.page()


def _nudge(ys, gap):
    """Spread label centres so neighbours are >= gap apart (order preserved)."""
    order = sorted(range(len(ys)), key=lambda i: ys[i])
    out = list(ys)
    for a, b in zip(order, order[1:]):
        if out[b] - out[a] < gap:
            out[b] = out[a] + gap
    return out


def build_crossover(p):
    """Slope chart: exactly two time points, one shared linear scale, one accent mover."""
    P = _new(p, "light"); S = P.S
    _chart_head(P, p)
    ser = p["series"]; acc = int(p.get("accent", 0))
    xl, xr = 760, 1360
    vals = [float(v) for sr in ser for v in (sr["start"], sr["end"])]
    lo, hi = min(vals), max(vals)
    pad = (hi - lo) * 0.08 or 1
    lo -= pad; hi += pad
    ytop, ybot = 300, 770
    Y = lambda v: ybot - (ybot - ytop) * (float(v) - lo) / (hi - lo)
    P.rect(xl - 1, 280, 2, 500, S["line"]); P.rect(xr - 1, 280, 2, 500, S["line"])
    P.text(str(p["poles"][0]).upper(), xl - 200, 790, 400, 16, S["muted"], role="mono",
           align="center", tracking=2)
    P.text(str(p["poles"][1]).upper(), xr - 200, 790, 400, 16, S["muted"], role="mono",
           align="center", tracking=2)
    soft = _mix(S["muted"], S["bg"], 0.65)
    ly = _nudge([Y(sr["start"]) for sr in ser], 40)
    ry = _nudge([Y(sr["end"]) for sr in ser], 44)
    for i, sr in enumerate(ser):
        on = i == acc
        y0, y1 = Y(sr["start"]), Y(sr["end"])
        P.line(xl, y0, xr, y1, S["acc_big"] if on else soft, 5 if on else 3)
        d = 18 if on else 12
        P.dot(xl, y0, d, S["acc_big"] if on else soft)
        P.dot(xr, y1, d, S["acc_big"] if on else soft)
        P.text(f"{sr['name']}  {sr.get('start_label') or _num(sr['start'])}",
               X0, int(ly[i]) - 16, xl - 30 - X0, 22,
               S["acc_small"] if on else S["fg"], bold=on, align="right")
        txt = sr.get("end_label") or _num(sr["end"])
        P.text(txt, xr + 34, int(ry[i]) - 18, 110, 26 if on else 22,
               S["acc_small"] if on else S["fg"], role="mono")
        if on:
            dl = float(sr["end"]) - float(sr["start"])
            P.text(f"{dl:+g}".replace("-", "\u2212"), xr + 150, int(ry[i]) - 12, 160,
                   18, S["acc_small"], role="mono")
    _footer(P, p)
    return P.page()


def build_alloy(p):
    """One proportional band (4-6 segments, descending, Other last) + label row."""
    P = _new(p, "light"); S = P.S
    _chart_head(P, p)
    segs = p["segments"]; n = len(segs)
    vals = [float(x["value"]) for x in segs]
    acc = p.get("accent"); acc = None if acc is None else int(acc)
    gap = 6
    avail = CW - gap * (n - 1)
    shades = [0.52, 0.34, 0.20, 0.10, 0.10]
    x = float(X0); k = 0
    for i, sg in enumerate(segs):
        w = avail * vals[i] / sum(vals)
        if i == acc:
            col = S["acc_big"]
        else:
            col = _mix(S["fg"], S["bg"], shades[min(k, 4)]); k += 1
        P.rect(int(x), 340, int(w), 220, col)
        P.rect(int(x), 586, 20, 3, S["line"])
        P.text(f"{int(round(vals[i]))}%", int(x), 600, max(int(w), 150), 26,
               S["acc_small"] if i == acc else S["fg"], role="mono")
        P.text(sg["name"], int(x), 646, max(int(w), 150), 17, S["muted"])
        x += w + gap
    _footer(P, p)
    return P.page()


def build_ascent(p):
    """Cumulative actual vs a committed straight-line plan, stopping at today."""
    P = _new(p, "light"); S = P.S
    _chart_head(P, p)
    fx0, fx1, y0 = 300, 1760, 760
    target = float(p["target"]); tf = float(p["today"])
    act = [float(v) for v in p["actual"]]; m = len(act)
    vmax = max(target, max(act) * 1.04)
    ytar = y0 - 430 * target / vmax
    Y = lambda v: y0 - 430 * v / vmax
    tx = fx0 + (fx1 - fx0) * tf
    pts = [(fx0 + (tx - fx0) * j / (m - 1), Y(v)) for j, v in enumerate(act)]
    P.area(pts, y0, S["acc_big"], 0.85)
    P.hline(fx0, y0, fx1 - fx0, S["line"])
    P.line(fx0, y0, fx1, ytar, S["fg"], 3)
    P.line(tx, ytar, tx, y0, S["muted"], 2, dashed=True)
    P.text(str(p["start"]).upper(), fx0 - 60, y0 + 14, 220, 16, S["muted"], role="mono")
    P.text(str(p["end"]).upper(), fx1 - 160, y0 + 14, 220, 16, S["muted"], role="mono",
           align="right")
    P.rect(fx1 - 8, int(ytar) - 8, 16, 16, S["bg"], S["fg"], 3)
    P.text(f"TARGET {_num(target)}", fx1 - 400, int(ytar) - 44, 400, 18, S["fg"],
           role="mono", align="right", tracking=1)
    P.text("TODAY", int(tx) - 100, int(ytar) - 30, 200, 15, S["muted"], role="mono",
           align="center", tracking=2)
    plan_t = target * tf
    py, ay = Y(plan_t), Y(act[-1])
    P.rect(int(tx) - 8, int(py) - 8, 16, 16, S["bg"], S["fg"], 3)
    P.text(_num(plan_t), int(tx) + 20, int(py) - 14, 200, 20, S["muted"], role="mono")
    P.rect(int(tx) - 9, int(ay) - 9, 18, 18, S["acc_big"])
    P.text(_num(act[-1]), int(tx) - 230, int(ay) - 14, 200, 22, S["acc_small"],
           role="mono", align="right")
    gap = act[-1] - plan_t
    P.text(f"{gap:+,.0f}".replace("+", "+").replace("-", "\u2212"), int(tx) + 22,
           int((py + ay) / 2) - 12, 220, 20, S["fg"], role="mono")
    _footer(P, p)
    return P.page()


def build_loom(p):
    """7x12 heat matrix in one ink, 5 equal-width depths, one ringed peak cell."""
    P = _new(p, "light"); S = P.S
    _chart_head(P, p)
    rows = [[float(v) for v in r] for r in p["rows"]]
    nr, nc = len(rows), len(rows[0])
    labels = p.get("row_labels") or ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
    marks = p.get("col_marks") or ["00", "06", "12", "18", "24"]
    flat = [v for r in rows for v in r]
    lo, hi = min(flat), max(flat)
    levels = [0.06, 0.15, 0.30, 0.50, 0.78]
    gx, gy = 8, 8
    x0, y0 = 300, 280
    cw = (XR - x0 - gx * (nc - 1)) / nc
    ch = 52
    pk = max(((v, r, c) for r, row in enumerate(rows) for c, v in enumerate(row)))
    for r, row in enumerate(rows):
        P.text(str(labels[r]).upper(), 100, y0 + r * (ch + gy) + 14, 170, 16,
               S["muted"], role="mono", align="right", tracking=1)
        for c, v in enumerate(row):
            d = 0 if hi == lo else min(4, int(5 * (v - lo) / (hi - lo)))
            x = x0 + c * (cw + gx); y = y0 + r * (ch + gy)
            if (v, r, c) == pk:
                P.rect(int(x) - 5, y - 5, int(cw) + 10, ch + 10, S["acc_big"])
            P.rect(int(x), y, int(cw), ch, _mix(S["fg"], S["bg"], levels[d]))
            if (v, r, c) == pk:
                P.text(_num(v), int(x), y + 14, int(cw), 18, S["bg"], role="mono",
                       align="center")
    my = y0 + nr * (ch + gy) + 6
    k = len(marks)
    for i, m in enumerate(marks):
        mx = x0 + (XR - x0) * i / (k - 1)
        al = "left" if i == 0 else ("right" if i == k - 1 else "center")
        bx = mx if i == 0 else (mx - 200 if i == k - 1 else mx - 100)
        P.text(str(m), int(bx), my, 200, 16, S["muted"], role="mono", align=al)
    _footer(P, p)
    return P.page()


def build_constellation(p):
    """Labelled scatter, rails span the data, one accent point, no third encoding."""
    P = _new(p, "light"); S = P.S
    _chart_head(P, p)
    pts = p["points"]; acc = int(p.get("accent", 0))
    fx0, fx1, fy0, fy1 = 340, 1760, 760, 300
    xs = [float(q["x"]) for q in pts]; ys = [float(q["y"]) for q in pts]
    px = (max(xs) - min(xs)) * 0.05 or 1; py = (max(ys) - min(ys)) * 0.05 or 1
    xlo, xhi, ylo, yhi = min(xs) - px, max(xs) + px, min(ys) - py, max(ys) + py
    X = lambda v: fx0 + (fx1 - fx0) * (float(v) - xlo) / (xhi - xlo)
    Y = lambda v: fy0 - (fy0 - fy1) * (float(v) - ylo) / (yhi - ylo)
    P.rect(fx0 - 1, fy1, 2, fy0 - fy1, S["line"])
    P.hline(fx0, fy0, fx1 - fx0, S["line"])
    P.text(_num(yhi), 140, fy1 - 10, 180, 17, S["muted"], role="mono", align="right")
    P.text(_num(ylo), 140, fy0 - 20, 180, 17, S["muted"], role="mono", align="right")
    P.text(_num(xlo), fx0 - 60, fy0 + 14, 120, 17, S["muted"], role="mono")
    P.text(_num(xhi), fx1 - 120, fy0 + 14, 180, 17, S["muted"], role="mono", align="right")
    P.text(str(p["x_name"]).upper() + " \u2192", fx0 + 300, fy0 + 14, 800, 15,
           S["muted"], role="mono", align="center", tracking=2)
    P.text("\u2191 " + str(p["y_name"]).upper(), 100, fy1 - 40, 600, 15, S["muted"],
           role="mono", tracking=2)
    quiet = S["muted"]
    order = sorted(range(len(pts)), key=lambda i: Y(pts[i]["y"]))
    placed = []
    for i in order:
        q = pts[i]; cx, cy = X(q["x"]), Y(q["y"])
        on = i == acc; d = 22 if on else 16
        P.rect(int(cx - d / 2), int(cy - d / 2), d, d, S["acc_big"] if on else quiet)
        left = cx > fx1 - 260
        lw = 240
        ly = int(cy) - 12
        for (ay) in placed:
            if abs(ay - ly) < 26 and True:
                ly = ay + 26
        placed.append(ly)
        P.text(q["name"], int(cx - d / 2 - 14 - lw) if left else int(cx + d / 2 + 14),
               ly, lw, 17, S["acc_small"] if on else S["fg"], role="mono",
               align="right" if left else "left")
    _footer(P, p)
    return P.page()


def build_wings(p):
    """Butterfly: two groups mirrored on ONE scale around a centre gutter of labels."""
    P = _new(p, "light"); S = P.S
    _chart_head(P, p)
    rows = p["rows"]; n = len(rows); acc = int(p.get("accent", 0))
    gl, gr = 780, 1140
    P.text(p["groups"][0], X0, 276, gl - 20 - X0, 26, S["fg"], role="display",
           align="right", bold=True)
    P.text(p["groups"][1], gr + 20, 276, 700, 26, S["fg"], role="display", bold=True)
    mx = max(float(v) for r in rows for v in (r["left"], r["right"]))
    k = 560 / mx
    pitch = min(110, (770 - 372) / max(1, n - 1))
    bh = 36
    mass = _mix(S["fg"], S["bg"], 0.30)
    for i, r in enumerate(rows):
        cy = 372 + i * pitch
        on = i == acc
        col = S["acc_big"] if on else mass
        lw = max(2, int(k * float(r["left"]))); rw = max(2, int(k * float(r["right"])))
        P.rect(gl - lw, int(cy - bh / 2), lw, bh, col)
        P.rect(gr, int(cy - bh / 2), rw, bh, col)
        P.text(r["name"], gl, int(cy) - 14, gr - gl, 22,
               S["acc_small"] if on else S["fg"], role="display", bold=True,
               align="center")
        P.text(r.get("left_label") or _num(r["left"]), gl - lw - 130, int(cy) - 12,
               110, 18, S["acc_small"] if on else S["muted"], role="mono", align="right")
        P.text(r.get("right_label") or _num(r["right"]), gr + rw + 20, int(cy) - 12,
               110, 18, S["acc_small"] if on else S["muted"], role="mono")
    _footer(P, p)
    return P.page()


# ===================== batch 9: closings (frontend-slides closing presets) ========
def _contact(c):
    if isinstance(c, (list, tuple)):
        return "  \u00b7  ".join(str(x) for x in c)
    return str(c)


def build_terminal_frame(p):
    """Dark: hairline frame, one statement, coda, 3-cell contact strip."""
    P = _new(p, "dark"); S = P.S
    L, T, R, Bt = 40, 40, 1880, 862
    P.rect(L, T, R - L, 2, S["line"]); P.rect(L, Bt, R - L, 2, S["line"])
    P.rect(L, T, 2, Bt - T, S["line"]); P.rect(R - 2, T, 2, Bt - T, S["line"])
    if p.get("eyebrow"):
        _mono(P, p["eyebrow"], 110, 78, 900, S["acc_small"], tracking=3)
    if p.get("counter"):
        _mono(P, p["counter"], 1810 - 400, 78, 400, S["muted"], align="right")
    st = p["statement"]
    size = fit_size(st, 1500, [96, 88, 80, 72], FONTS["display"], max_lines=2)
    h = text_h(st, size, 1500, FONTS["display"])
    top = 470 - h
    P.text(st, 110, top, 1500, size, S["fg"], role="display")
    if p.get("coda"):
        P.text(p["coda"], 110, 496, 1000, 24, S["muted"])
    cells = p["contacts"]
    cw = 1700 // 3
    P.hline(110, 650, 1700, S["line"])
    for i, c in enumerate(cells):
        x = 110 + i * cw
        if i:
            P.rect(x, 650, 2, 150, S["line"])
        pad = 40 if i else 0
        _mono(P, c["label"], x + pad, 684, cw - pad - 10, S["muted"], size=14, tracking=3)
        P.text(c["value"], x + pad, 724, cw - pad - 10, 24, S["fg"])
    return P.page()


def build_echo_stack(p):
    """Five identical rows fading in to a final solid row with accent punctuation."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p); _counter_top(P, p)
    ph = p["phrase"]; pu = p.get("punct", ".")
    size = next((z for z in [72, 68, 64, 60, 56, 52, 48, 44]
                 if _lines(ph + pu, z, CW, FONTS["display"]) <= 1
                 and 110 + 5 * (text_h(ph, z, CW, FONTS["display"]) + 4)
                 <= 786), 44)
    h = text_h(ph, size, CW, FONTS["display"])
    pitch = h + 4
    for i, a in enumerate([0.10, 0.18, 0.32, 0.55]):
        P.text(ph, X0, 110 + i * pitch, CW, size, _mix(S["fg"], S["bg"], a),
               role="display")
    y = 110 + 4 * pitch
    w = int(fm.text_width(ph, round(size * 4 / 3) * 0.75, FONTS["display"])
            * 4 / 3 * 1.03) + 6
    P.text(ph, X0, y, w if pu else CW, size, S["fg"], role="display",
           grow=False)
    if pu:
        P.text(pu, X0 + w, y, 200, size, S["acc_big"], role="display",
               grow=False)
    P.hline(X0, 800, CW, S["line"])
    if p.get("contact"):
        P.text(_contact(p["contact"]), X0, 826, 1200, 16, S["muted"], role="mono",
               tracking=1)
    if p.get("org"):
        _mono(P, p["org"], XR - 500, 826, 500, S["muted"], align="right")
    return P.page()


def build_split_curtain(p):
    """Statement over an inverted ribbon holding a 3-cell contact grid."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p); _counter_top(P, p)
    st = p["statement"]
    size = fit_size(st, 1500, [100, 92, 84, 76], FONTS["display"], max_lines=2)
    y = P.text(st, X0, 130, 1500, size, S["fg"], role="display")
    if p.get("sub"):
        P.text(p["sub"], X0, y + 22, 900, 24, S["muted"])
    P.rect(0, 580, 1920, 296, S["fg"])
    P.rect(X0, 574, 160, 10, S["acc_big"])
    cw = CW // 3
    soft = _mix(S["bg"], S["fg"], 0.60); hair = _mix(S["bg"], S["fg"], 0.25)
    for i, c in enumerate(p["contacts"]):
        x = X0 + i * cw
        if i:
            P.rect(x, 660, 2, 150, hair)
        pad = 48 if i else 0
        _mono(P, c["label"], x + pad, 676, cw - pad - 10, soft, size=14, tracking=3)
        P.text(c["value"], x + pad, 718, cw - pad - 10, 24, S["bg"])
    return P.page()


def build_center_seal(p):
    """Ring seal + one centred statement + coda + contact line."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p); _counter_top(P, p)
    P.dot(960, 215, 112, S["bg"], S["acc_big"], 3)
    if p.get("monogram"):
        _mono(P, p["monogram"], 880, 203, 160, S["acc_small"], size=20, align="center",
              tracking=4)
    st = p["statement"]
    size = fit_size(st, CW, [110, 100, 92, 84, 76], FONTS["display"], max_lines=2)
    y = P.text(st, X0, 320, CW, size, S["fg"], role="display", align="center")
    if p.get("coda"):
        P.text(p["coda"], 560, y + 26, 800, 24, S["muted"], align="center")
    if p.get("contact"):
        P.text(_contact(p["contact"]), X0, 800, CW, 17, S["muted"], role="mono",
               align="center", tracking=1)
    return P.page()


def build_credits_roll(p):
    """Centred statement, then role/name credits around a centre gutter."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p); _counter_top(P, p)
    st = p["statement"]
    size = fit_size(st, CW, [90, 84, 78, 72], FONTS["display"])
    y = P.text(st, X0, 110, CW, size, S["fg"], role="display", align="center")
    rows = p["credits"]
    pitch = 52 if len(rows) <= 6 else 46
    y0 = max(int(y) + 50, 320)
    for i, r in enumerate(rows):
        yy = y0 + i * pitch
        _mono(P, r["role"], 340, yy + 8, 596, S["muted"], size=15, align="right",
              tracking=2)
        P.text(r["name"], 984, yy, 760, 26, S["fg"], role="display", bold=True)
    if p.get("contact"):
        P.text(_contact(p["contact"]), X0, 800, CW, 16, S["muted"], role="mono",
               align="center", tracking=1)
    return P.page()


def build_postscript(p):
    """First-person conclusion, one named signatory, one P.S. with one ask."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p); _counter_top(P, p)
    st = p["statement"]
    size = fit_size(st, 1300, [88, 80, 74, 68, 62], FONTS["display"], max_lines=2)
    y = P.text(st, X0, 110, 1300, size, S["fg"], role="display")
    if p.get("coda"):
        y = P.text(p["coda"], X0, y + 34, 900, 26, S["muted"])
    sy = max(int(y) + 50, 520)
    P.rect(X0, sy, 48, 6, S["acc_big"])
    ny = P.text(p["name"], X0, sy + 28, 900, 32, S["fg"], role="display", bold=True)
    _mono(P, p["role"], X0, ny + 8, 900, S["muted"], size=15, tracking=2)
    if p.get("ps"):
        P.hline(X0, 784, CW, S["line"])
        _mono(P, "P.S.", X0, 812, 100, S["acc_small"], size=17, tracking=3)
        P.text(p["ps"], X0 + 110, 806, 1500, 24, S["fg"])
    return P.page()


def build_counterpoise(p):
    """Right-aligned statement against a bottom-left contact stack; empty diagonal."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p, y=64)
    st = p["statement"]
    size = fit_size(st, 1300, [90, 84, 78, 72, 66], FONTS["display"], max_lines=3)
    y = P.text(st, XR - 1300, 120, 1300, size, S["fg"], role="display", align="right")
    P.hline(XR - 200, y + 30, 200, S["line"])
    ents = p["contacts"]
    pitch = 98
    top = 850 - len(ents) * pitch
    for i, c in enumerate(ents):
        yy = top + i * pitch
        P.hline(X0, yy, 560, S["line"])
        _mono(P, c["label"], X0, yy + 16, 560, S["muted"], size=14, tracking=3)
        P.text(c["value"], X0, yy + 46, 560, 26, S["fg"])
    if p.get("counter"):
        _mono(P, p["counter"], XR - 400, 826, 400, S["muted"], align="right")
    return P.page()


def build_callback(p):
    """Struck-through opening claim, then the landing line 40% larger."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p); _counter_top(P, p)
    P.hline(X0, 104, CW, S["line"])
    _mono(P, p.get("tag_from", "Where we started"), X0, 190, 600, S["muted"],
          tracking=3)
    cl = p["claim"]
    cs = fit_size(cl, 1600, [56, 52, 48, 44, 40], FONTS["display"], max_lines=2)
    cy = 240
    ch = text_h(cl, cs, 1600, FONTS["display"])
    lines = fm.wrap_lines(cl, cs, 1600, FONTS["display"])
    muted = S["muted"]
    P.text(cl, X0, cy, 1600, cs, muted, role="display")
    pitch = ch / len(lines)
    if p.get("strike") is not False and p.get("strike") != "false":
        for k, ln in enumerate(lines):
            w = fm.text_width(ln, cs, FONTS["display"]) * 4 / 3
            P.rect(X0, int(cy + pitch * k + pitch * 0.46), int(w), 3, S["muted"])
    _mono(P, p.get("tag_to", "Where we land"), X0, 450, 600, S["acc_small"], tracking=3)
    ld = p["landing"]
    ls = fit_size(ld, 1650, [80, 74, 68, 62, 56], FONTS["display"], max_lines=2)
    P.text(ld, X0, 500, 1650, ls, S["fg"], role="display")
    P.hline(X0, 800, CW, S["line"])
    if p.get("contact"):
        _mono(P, p["contact"], X0, 826, 1200, S["muted"])
    return P.page()


# ===================== batch 10: full-height openings/closings, waypoint, tiers ====
# Full-height templates (half_plate, split_ledger, cover_*) deliberately let
# plates/panels/images run to y=1080 (Roderick OK'd going beyond the toolbar
# line for these); every TEXT box still ends above y=880.
def _plate(P, p, x, y, w, h):
    """Image if `src` given, else an inverted atmosphere plate with a monogram."""
    S = P.S
    if p.get("src"):
        P.image(p["src"], x, y, w, h)
        return
    P.rect(x, y, w, h, S["fg"])
    P.glow(x + w * 0.62, y + h * 0.32, w * 0.40, S["acc_big"], 0.30)
    P.glow(x + w * 0.30, y + h * 0.70, w * 0.30, S["bg"], 0.12)


def build_half_plate(p):
    """50/50: image (or atmosphere) plate left, kicker/title/lead right."""
    P = _new(p, "light"); S = P.S
    _plate(P, p, 0, 0, 960, 1080)
    if p.get("caption"):
        cw = min(860, len(str(p["caption"])) * 17 + 40)
        P.rect(48, 786, cw, 52, S["bg"])
        _mono(P, p["caption"], 68, 800, cw - 30, S["muted"], size=14, tracking=2)
    x = 1056; w = 764
    if p.get("eyebrow"):
        _mono(P, p["eyebrow"], x, 56, w, S["acc_small"], tracking=3)
    title = p["title"]
    size = fit_size(title, w, [84, 78, 72, 66, 60], FONTS["display"], max_lines=3)
    h = text_h(title, size, w, FONTS["display"])
    lead = p.get("lead")
    lh = text_h(lead, 24, 620, FONTS["body"]) if lead else 0
    top = 440 - (h + (36 + lh if lead else 0)) // 2
    top = max(top, 190)
    P.rect(x, top - 44, 72, 8, S["acc_big"])
    P.text(title, x, top, w, size, S["fg"], role="display")
    if lead:
        P.text(lead, x, top + h + 36, 620, 24, S["muted"])
    P.hline(x, 800, w, S["line"])
    if p.get("source"):
        _mono(P, p["source"], x, 826, 500, S["muted"])
    if p.get("counter"):
        _mono(P, p["counter"], 1820 - 240, 826, 240, S["muted"], align="right")
    return P.page()


def build_split_ledger(p):
    """Inverted left panel with meta stack; numeral straddles the seam; title right."""
    P = _new(p, "light"); S = P.S
    P.rect(0, 0, 720, 1080, S["fg"])
    if p.get("eyebrow"):
        _mono(P, p["eyebrow"], X0, 56, 560, S["acc_big"], tracking=3)
    soft = _mix(S["bg"], S["fg"], 0.70)
    meta = p["meta"]
    for i, m in enumerate(meta):
        yy = 830 - (len(meta) - 1 - i) * 52
        _mono(P, m, X0, yy, 560, soft)
    nz = next((g for g in (170, 150, 130, 110, 90)
               if 90 + text_h(str(p["numeral"]), g, 500, FONTS["display"])
               <= 392), 90)
    P.text(str(p["numeral"]), 470, 90, 500, nz, S["acc_big"], role="display",
           align="center")
    x = 816; w = 1004
    title = p["title"]
    size = fit_size(title, w, [84, 76, 70, 64], FONTS["display"], max_lines=3)
    h = text_h(title, size, w, FONTS["display"])
    top = 400
    P.text(title, x, top, w, size, S["fg"], role="display")
    if p.get("lead"):
        P.text(p["lead"], x, top + h + 28, 600, 24, S["muted"])
    P.hline(x, 800, w, S["line"])
    if p.get("counter"):
        _mono(P, p["counter"], 1820 - 300, 826, 300, S["muted"], align="right")
    return P.page()


def _cover(P, p, tail_key):
    S = P.S
    if p.get("src"):
        P.image(p["src"], 0, 0, 1920, 1080)
    else:
        P.glow(1400, 420, 420, S["acc_big"], 0.30)
        P.glow(520, 600, 340, S["fg"], 0.10)
    P.scrim(340, 1080, S["bg"], 30, 0.94)
    _kicker(P, p); _counter_top(P, p)
    title = p["title"] if "title" in p else p["statement"]
    size = fit_size(title, 1500, [100, 92, 84, 76, 68], FONTS["display"], max_lines=2)
    h = text_h(title, size, 1500, FONTS["display"])
    top = 770 - h
    P.text(title, X0, top, 1500, size, S["fg"], role="display")
    tail = p.get(tail_key)
    if tail:
        txt = _contact(tail) if isinstance(tail, (list, tuple)) else str(tail)
        P.text(txt.upper() if tail_key == "caption" else txt, X0, 794, CW, 17,
               S["muted"], role="mono", tracking=2)
    return P.page()


def build_cover_caption(p):
    """Cinematic opening: full-bleed image/atmosphere, bottom scrim, title + caption."""
    return _cover(_new(p, "dark"), p, "caption")


def build_cover_coda(p):
    """Cinematic closing: same scrim composition, statement + contact row."""
    return _cover(_new(p, "dark"), p, "contact")


def build_waypoint(p):
    """Section divider: centred title over a journey line, current stop labelled."""
    P = _new(p, "light"); S = P.S
    if p.get("deck"):
        _mono(P, p["deck"], X0, 56, 900, S["muted"], tracking=2)
    _counter_top(P, p)
    n = int(p["total"]); cur = int(p["current"])
    part = p.get("part") or f"Part {cur} of {n}"
    _mono(P, part, X0, 230, CW, S["acc_small"], size=16, align="center", tracking=6)
    title = p["title"]
    size = fit_size(title, CW, [110, 100, 92, 84, 76], FONTS["display"], max_lines=2)
    P.text(title, X0, 290, CW, size, S["fg"], role="display", align="center")
    x0, x1, ty = 560, 1360, 640
    P.rect(x0, ty, x1 - x0, 2, S["line"])
    for i in range(n):
        cx = x0 + (x1 - x0) * i / (n - 1)
        if i + 1 == cur:
            P.dot(cx, ty + 1, 24, S["acc_big"])
        elif i + 1 < cur:
            P.dot(cx, ty + 1, 14, S["muted"])
        else:
            P.dot(cx, ty + 1, 14, S["bg"], _mix(S["muted"], S["bg"], 0.5), 2)
        if i + 1 == cur and p.get("label"):
            _mono(P, p["label"], int(cx) - 250, ty + 38, 500, S["acc_small"],
                  size=14, align="center", tracking=3)
    return P.page()


def build_tiers(p):
    """Exactly 3 columns: name / price / cadence / 4 row-aligned feature lines."""
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    rec = p.get("recommended"); rec = None if rec in (None, "") else int(rec)
    for i, t in enumerate(p["tiers"]):
        x = X0 + i * 600; w = 520
        on = rec == i
        if on:
            P.rect(x, 262, w, 8, S["acc_big"])
        _mono(P, t["name"], x, 296, w, S["acc_small"] if on else S["muted"],
              size=17, tracking=3)
        psz = next((z for z in (70, 64, 58, 52, 46)
                    if text_h(t["price"], z, w, FONTS["display"], True)
                    <= 128), 46)
        P.text(t["price"], x, 340, w, psz, S["fg"], role="display", bold=True)
        _mono(P, t["cadence"], x, 474, w, S["muted"], size=15)
        P.hline(x, 546, w, S["line"])
        for k, f in enumerate(t["features"]):
            P.text(f, x, 574 + k * 58, w, 22, S["fg"])
    _footer(P, p)
    return P.page()


# ===================== batch 11: video poster frames, circuit, consortium, roster ===
# OLF has no proven embedded-video slot, so the video presets keep their geometry
# but render a POSTER FRAME (image `src`, or a placeholder) with a play glyph. A
# `url` (a YouTube link) becomes the app's own YouTube widget (`video:` element)
# laid over the frame; without `url` the poster frame + play glyph remain.
# video_backdrop is the exception: a widget cannot sit under a scrim, so its chip
# is a text link to `url` instead (web links from a generator unverified).
def _frame(P, p, x, y, w, h, glyph=88):
    S = P.S
    if p.get("src"):
        P.image(p["src"], x, y, w, h)
    else:
        P.rect(x, y, w, h, S["panel"])
        P.glow(x + w * 0.62, y + h * 0.5, min(w, h) * 0.42, S["acc_big"], 0.22)
    P.rect(x, y, w, 2, S["line"]); P.rect(x, y + h - 2, w, 2, S["line"])
    P.rect(x, y, 2, h, S["line"]); P.rect(x + w - 2, y, 2, h, S["line"])
    P.play(x + w / 2, y + h / 2, glyph, S["fg"])


def _player(P, p, x, y, w, h, glyph=88):
    """YouTube widget (`url`) over a poster frame; frame alone without a url."""
    _frame(P, p, x, y, w, h, glyph) if not p.get("url") else None
    if p.get("url"):
        P.rect(x, y, w, h, P.S["panel"], P.S["line"], 2)
        P.els.append({"video": {"url": p["url"], "at": [x + 2, y + 2],
                                "width": w - 4, "height": h - 4}})


def _linked(P, text, x, y, w, size, color, p, **kw):
    kw.setdefault("role", "mono")
    return P.text(text, x, y, w, size, color, link=p.get("url") or None, **kw)


def build_video_backdrop(p):
    """Full-bleed poster/atmosphere under a uniform + bottom scrim; one watch chip."""
    P = _new(p, "dark"); S = P.S
    if p.get("src"):
        P.image(p["src"], 0, 0, 1920, 1080)
    else:
        P.glow(1400, 420, 420, S["acc_big"], 0.30)
        P.glow(520, 600, 340, S["fg"], 0.10)
    P.els.append({"path": {"d": "M0 0 L1920 0 L1920 1080 L0 1080 Z", "fill": S["bg"],
                           "fill_opacity": 0.45}})
    P.scrim(420, 1080, S["bg"], 24, 0.5)
    _kicker(P, p); _counter_top(P, p)
    st = p["statement"]
    size = fit_size(st, 1500, [100, 92, 84, 76, 68], FONTS["display"], max_lines=2)
    h = text_h(st, size, 1500, FONTS["display"])
    top = 700 - h
    P.text(st, X0, top, 1500, size, S["fg"], role="display")
    cw = len(str(p["chip"])) * 18 + 110
    cy = 730
    P.rect(X0, cy, cw, 60, S["bg"], S["line"], 2)
    P.tri([(X0 + 28, cy + 18), (X0 + 28, cy + 42), (X0 + 48, cy + 30)], S["acc_big"])
    _linked(P, str(p["chip"]).upper(), X0 + 66, cy + 20, cw - 80, 15, S["fg"], p,
            tracking=2)
    return P.page()


def build_video_filmstrip(p):
    """One main player + a rail of 2-3 further clips with durations."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p); _counter_top(P, p)
    hd = p["title"]
    size = fit_size(hd, 1500, [60, 56, 52, 48], FONTS["display"])
    P.text(hd, X0, 96, 1500, size, S["fg"], role="display")
    _player(P, p, X0, 236, 960, 540)
    if p.get("caption"):
        _mono(P, p["caption"], X0, 796, 960, S["muted"], size=14, tracking=2)
    rx = 1152
    _mono(P, p.get("rail_label", "More clips"), rx, 236, 600, S["acc_small"], size=14,
          tracking=4)
    for i, r in enumerate(p["rail"]):
        ry = 288 + i * 180
        if i:
            P.rect(rx, ry - 22, 668, 2, S["line"])
        P.rect(rx, ry, 240, 135, S["panel"], S["line"], 2)
        P.play(rx + 120, ry + 67, 44, S["fg"])
        P.text(r["title"], rx + 264, ry + 22, 400, 20, S["fg"], role="display", bold=True)
        _mono(P, r["duration"], rx + 264, ry + 76, 400, S["muted"], size=14)
    return P.page()


def build_video_letterbox(p):
    """Full-bleed cinemascope band with caption + runtime underneath."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p); _counter_top(P, p)
    t = p["title"]
    size = fit_size(t, CW, [72, 66, 60, 56], FONTS["display"])
    P.text(t, X0, 108, CW, size, S["fg"], role="display")
    by, bh = 250, 520
    if p.get("src"):
        P.image(p["src"], 0, by, 1920, bh)
    else:
        P.rect(0, by, 1920, bh, S["panel"])
        if not p.get("url"):
            P.glow(1300, by + bh * 0.5, 230, S["acc_big"], 0.22)
    P.rect(0, by, 1920, 2, S["line"]); P.rect(0, by + bh - 2, 1920, 2, S["line"])
    if p.get("url"):
        P.els.append({"video": {"url": p["url"], "at": [498, by + 6], "width": 924,
                                "height": bh - 12}})
    else:
        P.play(960, by + bh / 2, 96, S["fg"])
    if p.get("caption"):
        _mono(P, p["caption"], X0, by + bh + 22, 1300, S["muted"], size=14)
    if p.get("runtime"):
        _mono(P, p["runtime"], XR - 300, by + bh + 22, 300, S["acc_small"], size=14,
              align="right", tracking=1)
    return P.page()


def build_video_screening_room(p):
    """Centred 16:9 player, program line (title + runtime) below, nothing else."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p); _counter_top(P, p)
    _player(P, p, 400, 110, 1120, 630, 96)
    t = p["title"]
    P.text(t, 400, 768, 700, 34, S["fg"], role="display", bold=True)
    if p.get("meta"):
        _mono(P, p["meta"], 1520 - 400, 782, 400, S["muted"], size=15, align="right")
    return P.page()


def build_video_side_reel(p):
    """Title + reading + chapter list left, 16:9 player right, caption strip."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p); _counter_top(P, p)
    t = p["title"]
    size = fit_size(t, 544, [54, 50, 46, 42], FONTS["display"], max_lines=3)
    y = P.text(t, X0, 130, 544, size, S["fg"], role="display")
    if p.get("reading"):
        y = P.text(p["reading"], X0, y + 24, 500, 20, S["muted"])
    ch = p["chapters"]
    pitch = 76
    top = 812 - len(ch) * pitch
    top = max(top, int(y) + 30)
    for i, c in enumerate(ch):
        yy = top + i * pitch
        P.rect(X0, yy, 544, 2, S["line"])
        _mono(P, c["time"], X0, yy + 24, 120, S["acc_small"], size=15, tracking=1)
        P.text(c["beat"], X0 + 130, yy + 22, 414, 19, S["fg"])
    _player(P, p, 736, 150, 1084, 610, 88)
    if p.get("caption"):
        _mono(P, p["caption"], 736, 784, 1084, S["muted"], size=13, tracking=2)
    return P.page()


def build_circuit(p):
    """A real 4-station loop: rectangle, corner nodes, direction ticks, centre title."""
    P = _new(p, "light"); S = P.S
    _kicker(P, p); _counter_top(P, p)
    P.hline(X0, 104, CW, S["line"])
    L, R, T, Bt = 460, 1460, 330, 650
    P.rect(L, T, R - L, 2, S["line"]); P.rect(L, Bt, R - L, 2, S["line"])
    P.rect(L, T, 2, Bt - T, S["line"]); P.rect(R, T, 2, Bt - T + 2, S["line"])
    mx, my = (L + R) / 2, (T + Bt) / 2
    c = S["muted"]
    P.tri([(mx - 8, T - 9), (mx - 8, T + 11), (mx + 12, T + 1)], c)          # top  ->
    P.tri([(R - 8, my - 8), (R + 12, my - 8), (R + 2, my + 12)], c)          # right down
    P.tri([(mx + 8, Bt - 9), (mx + 8, Bt + 11), (mx - 12, Bt + 1)], c)       # bottom <-
    P.tri([(L - 8, my + 8), (L + 12, my + 8), (L + 2, my - 12)], c)          # left up
    st = p["stations"]
    corners = [(L, T), (R, T), (R, Bt), (L, Bt)]
    for i, (cx, cy) in enumerate(corners):
        P.dot(cx + 1, cy + 1, 24 if i == 0 else 16, S["acc_big"] if i == 0 else S["fg"])
    ct = p["title"]
    cs = fit_size(ct, 640, [48, 44, 40, 36], FONTS["display"], max_lines=2)
    h = text_h(ct, cs, 640, FONTS["display"])
    P.text(ct, 960 - 320, int(my) - h // 2, 640, cs, S["fg"], role="display",
           align="center")
    for i, sx in enumerate(st):
        right = i in (1, 2)
        top_side = i in (0, 1)
        cx, cy = corners[i]
        w = 420
        x = cx - w if right else cx
        al = "right" if right else "left"
        note = sx.get("note")
        nh = text_h(note, 19, w, FONTS["body"]) if note else 0
        th = text_h(sx["title"], 30, w, FONTS["display"], True)
        noff = 34 + int(th) + 6
        total = noff + nh
        y = cy - 34 - total if top_side else cy + 34
        _mono(P, f"{i + 1:02d}", x, y, w, S["acc_small"], size=18, align=al, tracking=2)
        P.text(sx["title"], x, y + 34, w, 30, S["fg"], role="display", bold=True, align=al)
        if note:
            P.text(note, x, y + noff, w, 19, S["muted"], align=al)
    _footer(P, p)
    return P.page()


def build_consortium(p):
    """Logo wall: 8 marks (or 6) in a hairline grid, equal footprint, monochrome."""
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    marks = p["marks"]; n = len(marks)
    cols = 4 if n == 8 else 3
    cw, ch = CW // cols, 232
    y0 = 262
    for i in range(1, cols):
        P.rect(X0 + i * cw - 1, y0, 2, 2 * ch, S["line"])
    P.hline(X0, y0 + ch - 1, CW, S["line"])
    for i, m in enumerate(marks):
        cx = X0 + (i % cols) * cw + cw // 2
        cy = y0 + (i // cols) * ch + ch // 2
        if isinstance(m, dict) and m.get("src"):
            w = int(m.get("w", 240)); h = int(m.get("h", 96))
            P.image(m["src"], cx - w // 2, cy - h // 2, w, h)
        else:
            name = m["name"] if isinstance(m, dict) else str(m)
            sz = fit_size(name, 360, [34, 30, 26, 22], FONTS["display"])
            hh = text_h(name, sz, 360, FONTS["display"])
            P.text(name, cx - 180, cy - hh // 2, 360, sz, S["fg"], role="display",
                   bold=True, align="center")
    if p.get("footnote"):
        _mono(P, p["footnote"], X0, y0 + 2 * ch + 40, 1400, S["muted"], size=16, tracking=2)
    _footer(P, p)
    return P.page()


def build_roster(p):
    """Core cast: 3-4 identical portrait frames, name + role under each."""
    P = _new(p, "light"); S = P.S
    P.chrome(p.get("eyebrow"), p["title"])
    ms = p["members"]; n = len(ms)
    gut = 64 if n == 4 else 96
    cw = (CW - gut * (n - 1)) // n
    ph = 400
    for i, m in enumerate(ms):
        x = X0 + i * (cw + gut)
        P.hline(x, 250, cw, S["line"])
        if m.get("src"):
            P.image(m["src"], x, 270, cw, ph)
        else:
            P.rect(x, 270, cw, ph, S["panel"])
            ini = "".join(w[0] for w in str(m["name"]).split()[:2]).upper()
            P.text(ini, x, 270 + ph // 2 - 80, cw, 100, S["ghost"] if False else _mix(S["fg"], S["bg"], 0.14),
                   role="display", align="center")
        P.text(m["name"], x, 686, cw, 28, S["fg"], role="display", bold=True)
        _mono(P, m["role"], x, 686 + int(text_h(m["name"], 28, cw,
              FONTS["display"], True)) + 8, cw, S["muted"], size=15)
    _footer(P, p)
    return P.page()


# ----------------------------------------------------------- validation -----
def _need_list(p, key, lo, hi, where, errs, item_keys=None):
    v = p.get(key)
    if not isinstance(v, list) or not (lo <= len(v) <= hi):
        errs.append(f"{where}: '{key}' must be a list of {lo}-{hi} items")
        return
    if item_keys:
        for i, it in enumerate(v, 1):
            if not isinstance(it, dict) or not set(item_keys) <= set(it):
                errs.append(f"{where}: '{key}' item {i} needs keys "
                            f"{list(item_keys)}")


def _v_cards(p, where):
    e = []
    _need_list(p, "cards", 1, 6, where, e)
    return e


def _v_stats(p, where):
    e = []
    _need_list(p, "stats", 2, 4, where, e, ("value", "caption"))
    return e


def _v_table(p, where):
    e = []
    _need_list(p, "headers", 2, 6, where, e)
    _need_list(p, "rows", 1, 8, where, e)
    if not e:
        n = len(p["headers"])
        for i, r in enumerate(p["rows"], 1):
            if not isinstance(r, list) or len(r) != n:
                e.append(f"{where}: row {i} must have {n} cells")
    return e


def _v_ledger(p, where):
    e = []
    _need_list(p, "rows", 1, 6, where, e, ("label", "text"))
    return e


def _v_agenda(p, where):
    e = []
    _need_list(p, "items", 2, 6, where, e, ("title",))
    return e


def _v_quiz(p, where):
    e = []
    _need_list(p, "options", 2, 5, where, e)
    return e


def _v_steps(p, where):
    e = []
    _need_list(p, "steps", 2, 5, where, e)
    return e


def _v_content(p, where):
    e = []
    if not (p.get("items") or p.get("panel")):
        e.append(f"{where}: give 'items' and/or 'panel'")
    return e


def _v_compare(p, where):
    e = []
    for key in ("left", "right"):
        col = p.get(key)
        if not isinstance(col, dict) or "heading" not in col:
            e.append(f"{where}: '{key}' needs {{heading, items}}")
            continue
        _need_list(col, "items", 1, 6, f"{where}.{key}", e)
    return e


def _v_timeline(p, where):
    e = []
    _need_list(p, "events", 3, 6, where, e, ("title",))
    cur = p.get("current")
    if cur is not None and not e and not (0 <= int(cur) < len(p["events"])):
        e.append(f"{where}: 'current' must be 0..{len(p['events']) - 1}")
    return e


def _v_exit(p, where):
    e = []
    n = p.get("lines")
    if n is not None and not (isinstance(n, int) and 1 <= n <= 6):
        e.append(f"{where}: 'lines' must be an integer 1-6")
    return e


def _v_checklist(p, where):
    e = []
    _need_list(p, "items", 1, 8, where, e)
    if not e:
        for i, it in enumerate(p["items"], 1):
            if isinstance(it, dict) and "text" not in it:
                e.append(f"{where}: item {i} needs 'text'")
    return e


# ------------------------------------------------------------- registry -----
_COMMON = {"theme": {"default": DEFAULT_PALETTE}, "eyebrow": {"default": ""}, "skin": {"default": ""},
           "palette": {"default": ""}, "style": {"default": ""}, "font": {"default": ""}}


def _v_keynote(p, where):
    e = []
    _need_list(p, "rail", 2, 3, where, e, ("value", "label"))
    return e


def _v_hanging(p, where):
    e = []
    _need_list(p, "items", 3, 3, where, e, ("title", "text"))
    return e


def _v_ratio(p, where):
    e = []
    for k in ("before", "after"):
        v = p.get(k)
        if not isinstance(v, dict) or not {"value", "label"} <= set(v):
            e.append(f"{where}: '{k}' needs keys ['value', 'label']")
    return e


def _v_bars(p, where):
    e = []
    _need_list(p, "items", 3, 4, where, e, ("label", "value"))
    for i, it in enumerate(p.get("items") or [], 1):
        try:
            float(it["value"])
        except (KeyError, TypeError, ValueError):
            e.append(f"{where}: items[{i}].value must be a number")
    return e


def _v_lexicon(p, where):
    e = []
    s = p.get("senses")
    if not isinstance(s, list) or len(s) != 2:
        e.append(f"{where}: 'senses' must be a list of exactly 2 strings")
    return e


def _v_spine(p, where):
    e = []
    lab = str(p.get("label", ""))
    if not lab or len(lab) > 24:
        e.append(f"{where}: 'label' must be 1-24 characters (the series name, "
                 f"not the deck title)")
    t = p.get("title")
    if t is not None:
        n = _lines(t, 88, 1030, FONTS["display"])
        if n > 3:
            e.append(f"{where}: 'title' wraps to {n} lines even at the "
                     f"smallest size; max 3 - shorten it")
    return e


def _v_gate(p, where):
    e = []
    try:
        int(p.get("number"))
    except (TypeError, ValueError):
        e.append(f"{where}: 'number' must be an integer (current part)")
    r = p.get("rail") or []
    if r and not 3 <= len(r) <= 6:
        e.append(f"{where}: 'rail' must have 3-6 items (or be empty)")
    if r and not 0 <= int(p.get("current", 0)) < len(r):
        e.append(f"{where}: 'current' must index into 'rail'")
    return e


def _v_index(p, where):
    e = []
    _need_list(p, "rows", 4, 6, where, e)
    rows = p.get("rows") or []
    if rows and not 0 <= int(p.get("current", 0)) < len(rows):
        e.append(f"{where}: 'current' must index into 'rows'")
    return e


def _v_stairs(p, where):
    e = []
    _need_list(p, "steps", 3, 4, where, e, ("title",))
    return e


def _v_annals(p, where):
    e = []
    _need_list(p, "events", 3, 4, where, e, ("year", "title"))
    return e


def _v_horizons(p, where):
    e = []
    n = {}
    for k in ("now", "next", "later"):
        c = p.get(k)
        if not isinstance(c, dict) or not isinstance(c.get("items"), list) \
                or not c["items"]:
            e.append(f"{where}: '{k}' needs {{range, items: [{{title, note?}}]}}")
        else:
            n[k] = len(c["items"])
            if n[k] > 3:
                e.append(f"{where}: '{k}' has more than 3 items")
    if len(n) == 3 and n["later"] > n["now"]:
        e.append(f"{where}: 'later' must not hold more items than 'now'")
    return e


def _v_colloquy(p, where):
    e = []
    _need_list(p, "pairs", 3, 3, where, e, ("q", "a"))
    return e


def _v_brief(p, where):
    e = []
    if not p.get("lead") or len(str(p["lead"])) > 90:
        e.append(f"{where}: 'lead' is required and max 90 characters")
    par = str(p.get("paragraph", ""))
    if not (350 <= len(par) <= 550):
        e.append(f"{where}: 'paragraph' must be 350-550 characters "
                 f"(now {len(par)})")
    nt = p.get("notes") or []
    if len(nt) > 3:
        e.append(f"{where}: 'notes' max 3 items")
    return e


def _v_settle(p, where):
    e = []
    _need_list(p, "rows", 3, 3, where, e, ("label", "text"))
    if len(str(p.get("line", ""))) > 40:
        e.append(f"{where}: 'line' is the spoken last sentence, max 40 characters")
    for i, r in enumerate(p.get("rows") or [], 1):
        if isinstance(r, dict) and len(str(r.get("text", ""))) > 42:
            e.append(f"{where}: rows[{i}].text max 42 characters")
    return e


def _v_night(p, where):
    e = []
    _need_list(p, "figures", 3, 3, where, e, ("value", "label"))
    if len(str(p.get("statement", ""))) > 60:
        e.append(f"{where}: 'statement' max 60 characters")
    return e


def _v_whisper(p, where):
    e = []
    st = str(p.get("statement", ""))
    if len(st) > 60 or "\n" in st:
        e.append(f"{where}: 'statement' must be one line, max 60 characters")
    return e


def _v_recap(p, where):
    e = []
    _need_list(p, "nodes", 3, 6, where, e)
    return e


def _numeric(rows, keys, where, errs, label):
    for i, r in enumerate(rows or [], 1):
        for k in keys:
            try:
                float(r[k])
            except (KeyError, TypeError, ValueError):
                errs.append(f"{where}: {label}[{i}].{k} must be a number")


def _v_skyline(p, where):
    e = []
    _need_list(p, "items", 6, 10, where, e, ("label", "value"))
    _numeric(p.get("items"), ("value",), where, e, "items")
    for i, it in enumerate(p.get("items") or [], 1):
        if isinstance(it, dict) and len(str(it.get("label", ""))) > 7:
            e.append(f"{where}: items[{i}].label max 7 characters")
        try:
            if float(it["value"]) < 0:
                e.append(f"{where}: items[{i}].value must be >= 0 (zero baseline)")
        except (KeyError, TypeError, ValueError):
            pass
    return e


def _v_tally(p, where):
    e = []
    try:
        v = float(p.get("percent"))
        if not 1 <= round(v) <= 99:
            e.append(f"{where}: 'percent' must be 1-99 (use big_number otherwise)")
    except (TypeError, ValueError):
        e.append(f"{where}: 'percent' must be a number")
    if len(str(p.get("sentence", ""))) > 90:
        e.append(f"{where}: 'sentence' max 90 characters")
    return e


def _v_bridge(p, where):
    e = []
    for k in ("start", "end"):
        v = p.get(k)
        if not isinstance(v, dict) or not {"label", "value"} <= set(v):
            e.append(f"{where}: '{k}' needs keys ['label', 'value']")
    _need_list(p, "steps", 2, 4, where, e, ("label", "value"))
    if not e:
        try:
            tot = float(p["start"]["value"]) + sum(float(x["value"]) for x in p["steps"])
            if abs(tot - float(p["end"]["value"])) > 1e-6:
                e.append(f"{where}: arithmetic does not close: start + steps = "
                         f"{_num(tot)} but end = {_num(p['end']['value'])}")
            if sum(1 for x in p["steps"] if float(x["value"]) < 0) > 1:
                e.append(f"{where}: at most one negative step")
        except (TypeError, ValueError):
            e.append(f"{where}: all values must be numbers")
    return e


def _v_caliper(p, where):
    e = []
    _need_list(p, "rows", 3, 5, where, e, ("label", "then", "now"))
    _numeric(p.get("rows"), ("then", "now"), where, e, "rows")
    return e


def _v_gamut(p, where):
    e = []
    _need_list(p, "rows", 3, 5, where, e, ("label", "min", "median", "max"))
    _numeric(p.get("rows"), ("min", "median", "max"), where, e, "rows")
    for i, r in enumerate(p.get("rows") or [], 1):
        try:
            if not float(r["min"]) <= float(r["median"]) <= float(r["max"]):
                e.append(f"{where}: rows[{i}] needs min <= median <= max")
        except (KeyError, TypeError, ValueError):
            pass
    return e


def _v_datum(p, where):
    e = []
    _need_list(p, "rows", 3, 3, where, e, ("label", "actual", "target"))
    _numeric(p.get("rows"), ("actual", "target"), where, e, "rows")
    for i, r in enumerate(p.get("rows") or [], 1):
        try:
            if float(r["target"]) <= 0:
                e.append(f"{where}: rows[{i}].target must be > 0")
        except (KeyError, TypeError, ValueError):
            pass
    return e


def _v_aperture(p, where):
    e = []
    _need_list(p, "segments", 3, 5, where, e, ("name", "value"))
    _numeric(p.get("segments"), ("value",), where, e, "segments")
    if not e:
        v = [float(x["value"]) for x in p["segments"]]
        if abs(sum(v) - 100) > 1e-6:
            e.append(f"{where}: segment values must sum to exactly 100 "
                     f"(now {sum(v):g}); fold anything under 5 into 'Other'")
        if v != sorted(v, reverse=True) and not p.get("keep_order"):
            e.append(f"{where}: sort segments descending (largest first, "
                     f"from 12 o'clock) or set keep_order: true")
        if not p.get("total"):
            e.append(f"{where}: 'total' (the denominator shown in the hole) is required")
    return e


def _v_tideline(p, where):
    e = []
    v = p.get("values")
    if not isinstance(v, list) or not 12 <= len(v) <= 36:
        e.append(f"{where}: 'values' must be a list of 12-36 numbers (fewer: use skyline)")
    else:
        try:
            if any(float(x) < 0 for x in v):
                e.append(f"{where}: values must be >= 0 (zero baseline)")
        except (TypeError, ValueError):
            e.append(f"{where}: values must be numbers")
    tk = p.get("ticks") or []
    if tk and not 3 <= len(tk) <= 5:
        e.append(f"{where}: 'ticks' must have 3-5 items (or be omitted)")
    return e


def _v_quartet(p, where):
    e = []
    _need_list(p, "series", 4, 4, where, e, ("name", "values"))
    ln = set()
    for i, sr in enumerate(p.get("series") or [], 1):
        if not isinstance(sr, dict):
            continue
        v = sr.get("values")
        if not isinstance(v, list) or not 8 <= len(v) <= 36:
            e.append(f"{where}: series[{i}].values needs 8-36 numbers")
            continue
        ln.add(len(v))
        try:
            [float(x) for x in v]
        except (TypeError, ValueError):
            e.append(f"{where}: series[{i}].values must be numbers")
        if len(str(sr.get("name", ""))) > 14:
            e.append(f"{where}: series[{i}].name max 14 characters")
    if len(ln) > 1:
        e.append(f"{where}: every series needs the same number of points")
    return e


def _v_lines(p, key, width, sizes, max_lines, where, errs, font="display"):
    t = p.get(key)
    if not t:
        errs.append(f"{where}: '{key}' is required")
        return
    if _lines(t, min(sizes), width, FONTS[font]) > max_lines:
        errs.append(f"{where}: '{key}' needs more than {max_lines} line(s) even at "
                    f"the smallest size; shorten it")


def _v_horizon(p, where):
    e = []
    _v_lines(p, "title", CW, [68], 2, where, e)
    m = p.get("meta") or []
    if m and not 2 <= len(m) <= 4:
        e.append(f"{where}: 'meta' needs 2-4 items (or omit)")
    return e


def _v_masthead(p, where):
    e = []
    _v_lines(p, "title", CW, [68], 1, where, e)
    if not (isinstance(p.get("meta"), list) and len(p["meta"]) == 3):
        e.append(f"{where}: 'meta' must have exactly 3 items (kicker / descriptor / date)")
    if not p.get("lead"):
        e.append(f"{where}: 'lead' is required (the bottom-right block is half the page)")
    elif len(str(p["lead"])) > 220:
        e.append(f"{where}: 'lead' max 220 characters")
    return e


def _v_dossier(p, where):
    e = []
    _v_lines(p, "title", 1500, [60], 2, where, e)
    c = p.get("cells")
    if not (isinstance(c, list) and len(c) == 4 and all(
            isinstance(x, dict) and "label" in x and "value" in x for x in c)):
        e.append(f"{where}: 'cells' needs exactly 4 items with label + value")
    else:
        for x in c:
            if len(str(x["value"])) > 20:
                e.append(f"{where}: cell value '{x['value']}' max 20 characters")
    if not p.get("chip") or len(str(p["chip"])) > 28:
        e.append(f"{where}: 'chip' is required, max 28 characters")
    return e


def _v_prologue(p, where):
    e = []
    _v_lines(p, "epigraph", 1100, [32], 3, where, e)
    _v_lines(p, "title", 1400, [56], 2, where, e)
    if len(str(p.get("epigraph", ""))) > 120:
        e.append(f"{where}: 'epigraph' max 120 characters")
    if not p.get("attribution") or len(str(p["attribution"])) > 50:
        e.append(f"{where}: 'attribution' is required, max 50 characters")
    return e


def _v_monolith(p, where):
    e = []
    _v_lines(p, "title", CW, [88], 2, where, e)
    c = p.get("corners")
    if not (isinstance(c, list) and len(c) == 4 and all(c)):
        e.append(f"{where}: 'corners' needs exactly 4 non-empty items "
                 "(top-left, top-right, bottom-left, bottom-right)")
    if len(str(p.get("inscription", ""))) > 60:
        e.append(f"{where}: 'inscription' max 60 characters")
    return e


def _v_corner_weight(p, where):
    e = []
    _v_lines(p, "title", 1100, [68], 3, where, e)
    if not p.get("name"):
        e.append(f"{where}: 'name' is required")
    cl = p.get("card_lines")
    if not (isinstance(cl, list) and 1 <= len(cl) <= 3):
        e.append(f"{where}: 'card_lines' needs 1-3 items")
    return e


def _v_atlas(p, where):
    e = []
    _v_lines(p, "title", 1250, [64], 2, where, e)
    r = p.get("refs")
    if not (isinstance(r, list) and len(r) == 4 and all(r)):
        e.append(f"{where}: 'refs' needs exactly 4 corner references")
    if not p.get("tag"):
        e.append(f"{where}: 'tag' (crosshair label) is required")
    if len(str(p.get("lead", ""))) > 160:
        e.append(f"{where}: 'lead' max 160 characters")
    return e


def _v_marquee(p, where):
    e = []
    _v_lines(p, "title", 1360, [68], 3, where, e)
    if not p.get("numeral") or len(str(p["numeral"])) > 2:
        e.append(f"{where}: 'numeral' is required, max 2 characters")
    if len(str(p.get("lead", ""))) > 120:
        e.append(f"{where}: 'lead' max 120 characters")
    return e


def _v_poster(p, where):
    e = []
    r = p.get("rows")
    if not (isinstance(r, list) and len(r) == 4):
        e.append(f"{where}: 'rows' needs exactly 4 fragments")
    else:
        for x in r:
            if len(str(x)) > 14:
                e.append(f"{where}: row '{x}' max 14 characters")
    return e


def _v_terrace(p, where):
    e = []
    b = p.get("bins"); ed = p.get("edges")
    if not (isinstance(b, list) and 8 <= len(b) <= 12):
        e.append(f"{where}: 'bins' needs 8-12 counts (equal-width bins)")
    else:
        try:
            if any(float(x) < 0 for x in b):
                e.append(f"{where}: counts must be >= 0")
        except (TypeError, ValueError):
            e.append(f"{where}: bins must be numbers")
        if not (isinstance(ed, list) and len(ed) == len(b) + 1):
            e.append(f"{where}: 'edges' needs bins+1 labels (every other one is shown)")
    return e


def _v_crossover(p, where):
    e = []
    _need_list(p, "series", 3, 5, where, e, ("name", "start", "end"))
    _numeric(p.get("series"), ("start", "end"), where, e, "series")
    po = p.get("poles")
    if not (isinstance(po, list) and len(po) == 2):
        e.append(f"{where}: 'poles' needs exactly 2 time-point captions")
    for sr in p.get("series") or []:
        if isinstance(sr, dict) and len(str(sr.get("name", ""))) > 14:
            e.append(f"{where}: series name '{sr['name']}' max 14 characters")
    return e


def _v_alloy(p, where):
    e = []
    _need_list(p, "segments", 4, 6, where, e, ("name", "value"))
    _numeric(p.get("segments"), ("value",), where, e, "segments")
    if not e:
        v = [float(x["value"]) for x in p["segments"]]
        if abs(sum(v) - 100) > 1e-6:
            e.append(f"{where}: segment values must sum to exactly 100 (now {sum(v):g})")
        body = v[:-1]
        if body != sorted(body, reverse=True):
            e.append(f"{where}: sort segments descending, with 'Other' last")
        if min(v) < 6 and p["segments"][-1]["name"] != "Other":
            e.append(f"{where}: fold anything under 6% into a last segment named 'Other'")
        for x in p["segments"]:
            if len(str(x["name"])) > 20:
                e.append(f"{where}: name '{x['name']}' max 20 characters")
    return e


def _v_ascent(p, where):
    e = []
    a = p.get("actual")
    if not (isinstance(a, list) and 8 <= len(a) <= 24):
        e.append(f"{where}: 'actual' needs 8-24 cumulative values (start to today)")
    else:
        try:
            v = [float(x) for x in a]
            if any(y < x for x, y in zip(v, v[1:])):
                e.append(f"{where}: 'actual' must be cumulative (never decreasing)")
        except (TypeError, ValueError):
            e.append(f"{where}: 'actual' must be numbers")
    for k in ("target", "today", "start", "end"):
        if p.get(k) in (None, ""):
            e.append(f"{where}: '{k}' is required")
    try:
        if not 0 < float(p.get("today", 0)) < 1:
            e.append(f"{where}: 'today' is the elapsed share of the programme, 0-1 exclusive")
        if float(p.get("target", 0)) <= 0:
            e.append(f"{where}: 'target' must be > 0")
    except (TypeError, ValueError):
        e.append(f"{where}: 'today' and 'target' must be numbers")
    return e


def _v_loom(p, where):
    e = []
    r = p.get("rows")
    if not (isinstance(r, list) and len(r) == 7 and all(isinstance(x, list) for x in r)):
        e.append(f"{where}: 'rows' needs exactly 7 lists (one per day)")
        return e
    n = len(r[0])
    if not 6 <= n <= 14 or any(len(x) != n for x in r):
        e.append(f"{where}: every row needs the same 6-14 columns (12 canonical)")
    try:
        [float(v) for x in r for v in x]
    except (TypeError, ValueError):
        e.append(f"{where}: cells must be numbers")
    return e


def _v_constellation(p, where):
    e = []
    _need_list(p, "points", 6, 10, where, e, ("name", "x", "y"))
    _numeric(p.get("points"), ("x", "y"), where, e, "points")
    for q in p.get("points") or []:
        if isinstance(q, dict) and len(str(q.get("name", ""))) > 12:
            e.append(f"{where}: point name '{q['name']}' max 12 characters")
    for k in ("x_name", "y_name", "reading"):
        if not p.get(k):
            e.append(f"{where}: '{k}' is required (reading must say rails span the data)")
    return e


def _v_wings(p, where):
    e = []
    _need_list(p, "rows", 4, 6, where, e, ("name", "left", "right"))
    _numeric(p.get("rows"), ("left", "right"), where, e, "rows")
    g = p.get("groups")
    if not (isinstance(g, list) and len(g) == 2):
        e.append(f"{where}: 'groups' needs exactly 2 names")
    for r in p.get("rows") or []:
        if isinstance(r, dict) and len(str(r.get("name", ""))) > 18:
            e.append(f"{where}: row name '{r['name']}' max 18 characters")
    return e


def _v_contacts(p, where, e, n=3):
    c = p.get("contacts")
    if not (isinstance(c, list) and len(c) == n and all(
            isinstance(x, dict) and "label" in x and "value" in x for x in c)):
        e.append(f"{where}: 'contacts' needs exactly {n} items with label + value")
    return e


def _v_terminal_frame(p, where):
    e = []
    _v_lines(p, "statement", 1500, [72], 2, where, e)
    return _v_contacts(p, where, e)


def _v_echo_stack(p, where):
    e = []
    if not p.get("phrase"):
        e.append(f"{where}: 'phrase' is required (the same words repeat on all 5 rows)")
    elif len(str(p["phrase"])) > 16:
        e.append(f"{where}: 'phrase' max 16 characters")
    c = p.get("contact")
    if isinstance(c, list) and not 2 <= len(c) <= 3:
        e.append(f"{where}: 'contact' needs 2-3 items")
    return e


def _v_split_curtain(p, where):
    e = []
    _v_lines(p, "statement", 1500, [76], 2, where, e)
    return _v_contacts(p, where, e)


def _v_center_seal(p, where):
    e = []
    _v_lines(p, "statement", CW, [76], 2, where, e)
    if len(str(p.get("monogram", ""))) > 3:
        e.append(f"{where}: 'monogram' max 3 characters")
    return e


def _v_credits_roll(p, where):
    e = []
    _v_lines(p, "statement", CW, [72], 1, where, e)
    _need_list(p, "credits", 4, 7, where, e, ("role", "name"))
    for r in p.get("credits") or []:
        if isinstance(r, dict):
            if len(str(r.get("role", ""))) > 22:
                e.append(f"{where}: role '{r['role']}' max 22 characters")
            if len(str(r.get("name", ""))) > 28:
                e.append(f"{where}: name '{r['name']}' max 28 characters")
    return e


def _v_postscript(p, where):
    e = []
    _v_lines(p, "statement", 1300, [62], 2, where, e)
    for k in ("name", "role"):
        if not p.get(k):
            e.append(f"{where}: '{k}' is required (one signatory)")
    if len(str(p.get("ps", ""))) > 90:
        e.append(f"{where}: 'ps' max 90 characters (one ask)")
    return e


def _v_counterpoise(p, where):
    e = []
    _v_lines(p, "statement", 1300, [66], 3, where, e)
    c = p.get("contacts")
    if not (isinstance(c, list) and 2 <= len(c) <= 3 and all(
            isinstance(x, dict) and "label" in x and "value" in x for x in c)):
        e.append(f"{where}: 'contacts' needs 2-3 items with label + value")
    return e


def _v_callback(p, where):
    e = []
    _v_lines(p, "claim", 1600, [40], 2, where, e)
    _v_lines(p, "landing", 1650, [56], 2, where, e)
    if len(str(p.get("claim", ""))) > 60:
        e.append(f"{where}: 'claim' max 60 characters (quote the opening slide)")
    if len(str(p.get("landing", ""))) > 50:
        e.append(f"{where}: 'landing' max 50 characters")
    return e


def _v_half_plate(p, where):
    e = []
    _v_lines(p, "title", 764, [60], 3, where, e)
    if p.get("src") and not p.get("caption"):
        e.append(f"{where}: a real photo needs a 'caption' chip (what/where/when)")
    if len(str(p.get("caption", ""))) > 48:
        e.append(f"{where}: 'caption' max 48 characters")
    if len(str(p.get("lead", ""))) > 140:
        e.append(f"{where}: 'lead' max 140 characters")
    return e


def _v_split_ledger(p, where):
    e = []
    _v_lines(p, "title", 1004, [64], 3, where, e)
    m = p.get("meta")
    if not (isinstance(m, list) and 2 <= len(m) <= 4):
        e.append(f"{where}: 'meta' needs 2-4 items")
    if not p.get("numeral") or len(str(p["numeral"])) > 2:
        e.append(f"{where}: 'numeral' is required, max 2 characters")
    return e


def _v_cover_caption(p, where):
    e = []
    _v_lines(p, "title", 1500, [68], 2, where, e)
    if len(str(p.get("caption", ""))) > 60:
        e.append(f"{where}: 'caption' max 60 characters")
    return e


def _v_cover_coda(p, where):
    e = []
    _v_lines(p, "statement", 1500, [68], 2, where, e)
    return e


def _v_waypoint(p, where):
    e = []
    _v_lines(p, "title", CW, [76], 2, where, e)
    try:
        n, c = int(p.get("total")), int(p.get("current"))
        if not 3 <= n <= 7:
            e.append(f"{where}: 'total' must be 3-7 (more: use chapter_gate)")
        if not 1 <= c <= n:
            e.append(f"{where}: 'current' must be 1..total")
    except (TypeError, ValueError):
        e.append(f"{where}: 'total' and 'current' must be integers")
    return e


def _v_tiers(p, where):
    e = []
    t = p.get("tiers")
    if not (isinstance(t, list) and len(t) == 3):
        e.append(f"{where}: 'tiers' needs exactly 3 items")
        return e
    for i, x in enumerate(t, 1):
        if not isinstance(x, dict):
            e.append(f"{where}: tiers[{i}] must be a mapping"); continue
        for k in ("name", "price", "cadence", "features"):
            if k not in x:
                e.append(f"{where}: tiers[{i}] needs '{k}'")
        if len(str(x.get("price", ""))) > 8:
            e.append(f"{where}: tiers[{i}].price max 8 characters")
        if len(str(x.get("cadence", ""))) > 22:
            e.append(f"{where}: tiers[{i}].cadence max 22 characters")
        f = x.get("features")
        if not (isinstance(f, list) and len(f) == 4):
            e.append(f"{where}: tiers[{i}].features needs exactly 4 lines")
        else:
            for ln in f:
                if len(str(ln)) > 26:
                    e.append(f"{where}: feature '{ln}' max 26 characters")
    return e


def _v_video_backdrop(p, where):
    e = []
    _v_lines(p, "statement", 1500, [68], 2, where, e)
    if not p.get("chip") or len(str(p["chip"])) > 40:
        e.append(f"{where}: 'chip' is required, max 40 characters (name the runtime)")
    return e


def _v_video_filmstrip(p, where):
    e = []
    _v_lines(p, "title", 1500, [48], 1, where, e)
    r = p.get("rail")
    if not (isinstance(r, list) and 2 <= len(r) <= 3):
        e.append(f"{where}: 'rail' needs 2-3 rows")
    else:
        import re as _re
        for x in r:
            if not (isinstance(x, dict) and "title" in x and "duration" in x):
                e.append(f"{where}: each rail row needs title + duration"); break
            if len(str(x["title"])) > 22:
                e.append(f"{where}: rail title '{x['title']}' max 22 characters")
            if not _re.fullmatch(r"\d{1,2}:\d{2}", str(x["duration"])):
                e.append(f"{where}: duration '{x['duration']}' must be MM:SS")
    return e


def _v_video_letterbox(p, where):
    e = []
    _v_lines(p, "title", CW, [56], 1, where, e)
    if len(str(p.get("caption", ""))) > 60:
        e.append(f"{where}: 'caption' max 60 characters")
    return e


def _v_video_screening_room(p, where):
    e = []
    if not p.get("title") or len(str(p["title"])) > 36:
        e.append(f"{where}: 'title' is required, max 36 characters")
    if len(str(p.get("meta", ""))) > 32:
        e.append(f"{where}: 'meta' max 32 characters")
    return e


def _v_video_side_reel(p, where):
    e = []
    _v_lines(p, "title", 544, [42], 3, where, e)
    c = p.get("chapters")
    if not (isinstance(c, list) and 3 <= len(c) <= 4 and all(
            isinstance(x, dict) and "time" in x and "beat" in x for x in c)):
        e.append(f"{where}: 'chapters' needs 3-4 rows with time + beat")
    else:
        for x in c:
            if len(str(x["beat"])) > 28:
                e.append(f"{where}: beat '{x['beat']}' max 28 characters")
    return e


def _v_circuit(p, where):
    e = []
    _v_lines(p, "title", 640, [36], 2, where, e)
    st = p.get("stations")
    if not (isinstance(st, list) and len(st) == 4 and all(
            isinstance(x, dict) and "title" in x for x in st)):
        e.append(f"{where}: 'stations' needs exactly 4 items with a title")
    else:
        for x in st:
            if len(str(x["title"])) > 12:
                e.append(f"{where}: station title '{x['title']}' max 12 characters")
            if len(str(x.get("note", ""))) > 44:
                e.append(f"{where}: station note max 44 characters")
    return e


def _v_consortium(p, where):
    e = []
    m = p.get("marks")
    if not (isinstance(m, list) and len(m) in (6, 8)):
        e.append(f"{where}: 'marks' needs exactly 8 (or 6) items")
    if len(str(p.get("footnote", ""))) > 60:
        e.append(f"{where}: 'footnote' max 60 characters")
    return e


def _v_roster(p, where):
    e = []
    m = p.get("members")
    if not (isinstance(m, list) and len(m) in (3, 4) and all(
            isinstance(x, dict) and "name" in x and "role" in x for x in m)):
        e.append(f"{where}: 'members' needs 3-4 items with name + role")
    else:
        for x in m:
            if len(str(x["name"])) > 20:
                e.append(f"{where}: name '{x['name']}' max 20 characters")
            if len(str(x["role"])) > 30:
                e.append(f"{where}: role '{x['role']}' max 30 characters")
    return e


def _t(description, builder, params, validate=None, variant="light"):
    ps = dict(_COMMON)
    ps["variant"] = {"default": variant}
    ps.update(params)
    if validate is not None:
        _inner = validate

        def validate(p, where, _inner=_inner):
            _set_fonts(_pal(p), p.get("font"))
            return _inner(p, where)
    return {"description": description, "params": ps, "builder": builder,
            "validate": validate}


TEMPLATES = {
    "claude_title": _t(
        "Claude style: dark title slide (title, subtitle, footer)",
        build_title, {"title": {"required": True}, "subtitle": {"default": ""},
                      "footer": {"default": ""}}, variant="dark"),
    "claude_content": _t(
        "Claude style: numbered steps left + code/side panel right",
        build_content, {"title": {"required": True},
                        "items": {"default": []}, "panel": {"default": []},
                        "note": {"default": ""}, "numbered": {"default": True}},
        _v_content),
    "claude_cards": _t(
        "Claude style: outline card grid (1-6 cards: label/value/text)",
        build_cards, {"title": {"required": True},
                      "cards": {"required": True}}, _v_cards),
    "claude_stats": _t(
        "Claude style: 2-4 big numbers with captions",
        build_stats, {"title": {"required": True},
                      "stats": {"required": True}}, _v_stats),
    "claude_table": _t(
        "Claude style: hairline table (headers, rows, optional mono columns)",
        build_table, {"title": {"required": True},
                      "headers": {"required": True}, "rows": {"required": True},
                      "widths": {"default": None}, "mono_cols": {"default": []}},
        _v_table),
    "claude_ledger": _t(
        "Claude style: label/value list (dark by default; also the closing slide)",
        build_ledger, {"title": {"required": True},
                       "rows": {"required": True}}, _v_ledger, variant="dark"),
    "claude_section": _t(
        "Claude style: section divider with ghost numeral and progress rail",
        build_section, {"number": {"required": True},
                        "title": {"required": True}, "lead": {"default": ""},
                        "rail": {"default": []}, "current": {"default": 0}}),
    "claude_agenda": _t(
        "Claude style: numbered agenda; items may carry page: N for links",
        build_agenda, {"title": {"required": True},
                       "items": {"required": True}}, _v_agenda),
    "claude_quiz": _t(
        "Claude style: multiple choice (question + lettered options)",
        build_quiz, {"question": {"required": True},
                     "options": {"required": True}}, _v_quiz),
    "claude_vocab": _t(
        "Claude style: vocabulary entry (term, pronunciation, definition, example)",
        build_vocab, {"term": {"required": True},
                      "pron": {"default": ""},
                      "definition": {"required": True},
                      "example": {"default": ""}}),
    "claude_quote": _t(
        "Claude style: pull quote with ghost quotation mark",
        build_quote, {"quote": {"required": True}, "by": {"default": ""},
                      "role": {"default": ""}}),
    "claude_steps": _t(
        "Claude style: 2-5 numbered step cards with optional notes below",
        build_steps, {"title": {"required": True},
                      "steps": {"required": True}, "notes": {"default": []}},
        _v_steps),
    "claude_compare": _t(
        "Claude style: two columns side by side (left/right: label, heading, 1-6 items)",
        build_compare, {"title": {"required": True},
                        "left": {"required": True},
                        "right": {"required": True}}, _v_compare),
    "claude_timeline": _t(
        "Claude style: horizontal timeline, 3-6 events (label, title, text)",
        build_timeline, {"title": {"required": True},
                         "events": {"required": True},
                         "current": {"default": None}}, _v_timeline),
    "claude_image": _t(
        "Claude style: framed picture with kicker, caption and credit",
        build_image, {"title": {"required": True}, "src": {"required": True},
                      "kicker": {"default": ""}, "caption": {"default": ""},
                      "credit": {"default": ""},
                      "image_w": {"default": IMG_W},
                      "image_h": {"default": IMG_H}}),
    "claude_exit_ticket": _t(
        "Claude style: closing prompt with writing lines and a name line",
        build_exit_ticket, {"prompt": {"required": True},
                            "hint": {"default": ""}, "lines": {"default": 4},
                            "name_line": {"default": True}}, _v_exit),
    "claude_checklist": _t(
        "Claude style: checkbox list, 1-8 items (str or {text, done})",
        build_checklist, {"title": {"required": True},
                          "items": {"required": True}}, _v_checklist),
    "claude_big_number": _t(
        "Claude style: one huge figure with caption and context line",
        build_big_number, {"value": {"required": True},
                           "caption": {"required": True},
                           "context": {"default": ""}}),
    "claude_keynote_figure": _t(
        "Claude style: one hero number + ruled rail of 2-3 supporting stats",
        build_keynote_figure, {"value": {"required": True},
                               "label": {"required": True},
                               "reading": {"default": ""},
                               "rail": {"required": True}}, _v_keynote),
    "claude_hanging_numerals": _t(
        "Claude style: exactly 3 items with giant faint numerals in the gutter",
        build_hanging_numerals, {"title": {"required": True},
                                 "items": {"required": True}}, _v_hanging),
    "claude_ratio_split": _t(
        "Claude style: before/after pair with delta chip (before muted, after accent)",
        build_ratio_split, {"title": {"required": True},
                            "before": {"required": True},
                            "after": {"required": True},
                            "delta": {"required": True},
                            "reading": {"default": ""}}, _v_ratio),
    "claude_bar_ledger": _t(
        "Claude style: 3-4 horizontal bars in true proportion, one highlighted",
        build_bar_ledger, {"title": {"required": True},
                           "items": {"required": True},
                           "highlight": {"default": 0},
                           "source": {"default": ""}}, _v_bars),
    "claude_lexicon": _t(
        "Claude style: dictionary entry (headword, pronunciation, 2 senses, usage)",
        build_lexicon, {"term": {"required": True}, "pron": {"default": ""},
                        "senses": {"required": True},
                        "usage": {"default": ""}}, _v_lexicon),
    "claude_spine": _t(
        "Claude style: series opening with a rotated, tracked spine label (label, title, kicker, lead, monogram, date, counter)",
        build_spine, {"label": {"required": True}, "title": {"required": True},
                      "kicker": {"default": ""}, "lead": {"default": ""},
                      "monogram": {"default": ""}, "date": {"default": ""},
                      "counter": {"default": ""}}, _v_spine),
    "claude_chapter_gate": _t(
        "Claude style: section gate - giant faint chapter numeral, title, numbered rail",
        build_chapter_gate, {"number": {"required": True},
                             "title": {"required": True},
                             "kicker": {"default": ""}, "framing": {"default": ""},
                             "rail": {"default": []}, "current": {"default": 0}},
        _v_gate),
    "claude_index_ledger": _t(
        "Claude style: contents at display scale, current part bright (rows may carry page: N)",
        build_index_ledger, {"rows": {"required": True},
                             "current": {"default": 0}, "kicker": {"default": ""},
                             "counter": {"default": ""}, "framing": {"default": ""}},
        _v_index),
    "claude_staircase": _t(
        "Claude style: 3-4 ordered steps descending to the right",
        build_staircase, {"title": {"required": True},
                          "steps": {"required": True}}, _v_stairs),
    "claude_annals": _t(
        "Claude style: vertical chronicle, 3-4 dated entries, last one is 'today'",
        build_annals, {"title": {"required": True},
                       "events": {"required": True}, "source": {"default": ""},
                       "counter": {"default": ""}}, _v_annals),
    "claude_horizons": _t(
        "Claude style: Now / Next / Later roadmap columns that fade with distance",
        build_horizons, {"title": {"required": True}, "now": {"required": True},
                         "next": {"required": True}, "later": {"required": True},
                         "source": {"default": ""}, "counter": {"default": ""}},
        _v_horizons),
    "claude_colloquy": _t(
        "Claude style: exactly 3 real questions answered across a vertical axis",
        build_colloquy, {"title": {"required": True},
                         "pairs": {"required": True}, "source": {"default": ""},
                         "counter": {"default": ""}}, _v_colloquy),
    "claude_brief": _t(
        "Claude style: reading slide - lead sentence, one paragraph, 2-3 margin notes",
        build_brief, {"lead": {"required": True}, "paragraph": {"required": True},
                      "eyebrow": {"default": ""}, "notes": {"default": []},
                      "source": {"default": ""}, "counter": {"default": ""}},
        _v_brief),
    "claude_settlement": _t(
        "Claude style: closing as a settled account - shown / asked / unlocked rows, double rule, final line",
        build_settlement, {"rows": {"required": True}, "line": {"required": True},
                           "eyebrow": {"default": ""}, "contact": {"default": ""},
                           "counter": {"default": ""}}, _v_settle),
    "claude_nightfall": _t(
        "Claude style: dark closing - final statement over a band of 3 proven figures",
        build_nightfall, {"statement": {"required": True},
                          "figures": {"required": True}, "accent": {"default": None},
                          "eyebrow": {"default": ""}, "contact": {"default": ""}},
        _v_night, variant="dark"),
    "claude_whisper": _t(
        "Claude style: quietest closing - one centred line, optional contact",
        build_whisper, {"statement": {"required": True},
                        "contact": {"default": ""}, "counter": {"default": ""}},
        _v_whisper),
    "claude_recap_rail": _t(
        "Claude style: closing with a rail of every part, last node an open ring",
        build_recap_rail, {"statement": {"required": True},
                           "nodes": {"required": True}, "coda": {"default": ""},
                           "eyebrow": {"default": ""}, "contact": {"default": ""},
                           "org": {"default": ""}, "counter": {"default": ""}},
        _v_recap),
    "claude_skyline": _t(
        "Claude style: 6-10 columns from a zero baseline, accent column labelled (title, items, accent, reading)",
        build_skyline, {"title": {"required": True}, "items": {"required": True},
                        "accent": {"default": None}, "eyebrow": {"default": ""}, "reading": {"default": ""}, "source": {"default": ""}, "counter": {"default": ""}}, _v_skyline),
    "claude_tally": _t(
        "Claude style: one share as a 10x10 waffle plus big percentage and sentence",
        build_tally, {"title": {"required": True}, "percent": {"required": True},
                      "sentence": {"required": True}, "footnote": {"default": ""},
                      "eyebrow": {"default": ""}, "reading": {"default": ""}, "source": {"default": ""}, "counter": {"default": ""}}, _v_tally),
    "claude_bridge": _t(
        "Claude style: waterfall - start, 2-4 signed steps, end (arithmetic must close)",
        build_bridge, {"title": {"required": True}, "start": {"required": True},
                       "steps": {"required": True}, "end": {"required": True},
                       "eyebrow": {"default": ""}, "reading": {"default": ""}, "source": {"default": ""}, "counter": {"default": ""}}, _v_bridge),
    "claude_caliper": _t(
        "Claude style: dumbbell rows, 'then' to 'now' on one zero-poled scale (3-5 rows)",
        build_caliper, {"title": {"required": True}, "rows": {"required": True},
                        "accent": {"default": 0}, "unit": {"default": "0"},
                        "then_tag": {"default": "then"}, "now_tag": {"default": "now"},
                        "eyebrow": {"default": ""}, "reading": {"default": ""}, "source": {"default": ""}, "counter": {"default": ""}}, _v_caliper),
    "claude_gamut": _t(
        "Claude style: range rows - band min..max with median tick (3-5 rows)",
        build_gamut, {"title": {"required": True}, "rows": {"required": True},
                      "accent": {"default": 0}, "unit": {"default": "0"},
                      "eyebrow": {"default": ""}, "reading": {"default": ""}, "source": {"default": ""}, "counter": {"default": ""}}, _v_gamut),
    "claude_datum": _t(
        "Claude style: exactly 3 KPI bars as % of target against one promise line",
        build_datum, {"title": {"required": True}, "rows": {"required": True},
                      "accent": {"default": 0}, "eyebrow": {"default": ""}, "reading": {"default": ""}, "source": {"default": ""}, "counter": {"default": ""}}, _v_datum),
    "claude_aperture": _t(
        "Claude style: thin-ring donut (total in the hole) with a ledger legend, 3-5 segments summing to 100",
        build_aperture, {"title": {"required": True}, "segments": {"required": True},
                         "total": {"default": ""}, "unit": {"default": ""},
                         "accent": {"default": 0}, "keep_order": {"default": False},
                         "eyebrow": {"default": ""}, "reading": {"default": ""}, "source": {"default": ""}, "counter": {"default": ""}}, _v_aperture),
    "claude_tideline": _t(
        "Claude style: one-series area chart, straight segments from a zero baseline, 12-36 points",
        build_tideline, {"title": {"required": True}, "values": {"required": True},
                         "start_label": {"default": ""}, "end_value": {"default": ""},
                         "end_label": {"default": ""}, "ticks": {"default": []},
                         "eyebrow": {"default": ""}, "reading": {"default": ""}, "source": {"default": ""}, "counter": {"default": ""}}, _v_tideline),
    "claude_quartet": _t(
        "Claude style: exactly 4 small-multiple area charts on one shared y-scale, one accent panel",
        build_quartet, {"title": {"required": True}, "series": {"required": True},
                        "accent": {"default": 0}, "eyebrow": {"default": ""}, "reading": {"default": ""}, "source": {"default": ""}, "counter": {"default": ""}}, _v_quartet),
    "claude_horizon": _t(
        "Claude style opening: full-width horizon rule with the title standing on it, lead + meta below",
        build_horizon, {"title": {"required": True}, "lead": {"default": ""}, "meta": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_horizon),
    "claude_masthead": _t(
        "Claude style opening: newspaper nameplate, thick-thin rules, 3-part meta row, ghost drop-cap, lead bottom-right",
        build_masthead, {"title": {"required": True}, "meta": {"required": True}, "lead": {"required": True}, "dropcap": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_masthead),
    "claude_dossier": _t(
        "Claude style opening: case-file grid of 4 metadata cells, outlined chip, subject-line title",
        build_dossier, {"title": {"required": True}, "cells": {"required": True}, "chip": {"required": True}, "lead": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_dossier),
    "claude_prologue": _t(
        "Claude style opening: centred epigraph + attribution above, left-anchored title and subtitle below",
        build_prologue, {"epigraph": {"required": True}, "attribution": {"required": True}, "title": {"required": True}, "subtitle": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_prologue),
    "claude_monolith": _t(
        "Claude style opening: symmetric, plumb line, centred 1-2 line title, tracked inscription, four corner labels",
        build_monolith, {"title": {"required": True}, "corners": {"required": True}, "inscription": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_monolith),
    "claude_corner_weight": _t(
        "Claude style opening: heavy top-left title, small presenter card bottom-right, empty diagonal",
        build_corner_weight, {"title": {"required": True}, "name": {"required": True}, "card_lines": {"required": True}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_corner_weight),
    "claude_atlas": _t(
        "Claude style opening: survey grid, corner references, crosshair + tag, lower-left title",
        build_atlas, {"title": {"required": True}, "refs": {"required": True}, "tag": {"required": True}, "lead": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_atlas),
    "claude_marquee": _t(
        "Claude style opening: ghost numeral, accent bar, large left title, short lead",
        build_marquee, {"title": {"required": True}, "numeral": {"required": True}, "lead": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_marquee),
    "claude_poster": _t(
        "Claude style opening: four stacked display rows (solid / soft / solid / accent), no lead",
        build_poster, {"rows": {"required": True}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_poster),
    "claude_terrace": _t(
        "Claude style chart: histogram of 8-12 equal bins from zero, modal bin accent",
        build_terrace, {"title": {"required": True}, "bins": {"required": True}, "edges": {"required": True}, "mode_label": {"default": ""}, "eyebrow": {"default": ""}, "reading": {"default": ""}, "source": {"default": ""}, "counter": {"default": ""}}, _v_terrace),
    "claude_crossover": _t(
        "Claude style chart: slope chart, two time points, 3-5 series on one scale, one accent mover",
        build_crossover, {"title": {"required": True}, "poles": {"required": True}, "series": {"required": True}, "accent": {"default": ""}, "eyebrow": {"default": ""}, "reading": {"default": ""}, "source": {"default": ""}, "counter": {"default": ""}}, _v_crossover),
    "claude_alloy": _t(
        "Claude style chart: one proportional band, 4-6 segments descending, Other last, label row below",
        build_alloy, {"title": {"required": True}, "segments": {"required": True}, "accent": {"default": ""}, "eyebrow": {"default": ""}, "reading": {"default": ""}, "source": {"default": ""}, "counter": {"default": ""}}, _v_alloy),
    "claude_ascent": _t(
        "Claude style chart: cumulative actual vs straight-line plan to a committed target, stops at today",
        build_ascent, {"title": {"required": True}, "target": {"required": True}, "today": {"required": True}, "actual": {"required": True}, "start": {"required": True}, "end": {"required": True}, "eyebrow": {"default": ""}, "reading": {"default": ""}, "source": {"default": ""}, "counter": {"default": ""}}, _v_ascent),
    "claude_loom": _t(
        "Claude style chart: 7x12 heat matrix in one ink, 5 depths, one ringed peak",
        build_loom, {"title": {"required": True}, "rows": {"required": True}, "row_labels": {"default": ""}, "col_marks": {"default": ""}, "eyebrow": {"default": ""}, "reading": {"default": ""}, "source": {"default": ""}, "counter": {"default": ""}}, _v_loom),
    "claude_constellation": _t(
        "Claude style chart: labelled scatter, 6-10 points, rails span the data, one accent point",
        build_constellation, {"title": {"required": True}, "points": {"required": True}, "x_name": {"required": True}, "y_name": {"required": True}, "accent": {"default": ""}, "eyebrow": {"default": ""}, "reading": {"default": ""}, "source": {"default": ""}, "counter": {"default": ""}}, _v_constellation),
    "claude_wings": _t(
        "Claude style chart: butterfly bars, 2 groups mirrored on one scale around a label gutter",
        build_wings, {"title": {"required": True}, "groups": {"required": True}, "rows": {"required": True}, "accent": {"default": ""}, "eyebrow": {"default": ""}, "reading": {"default": ""}, "source": {"default": ""}, "counter": {"default": ""}}, _v_wings),
    "claude_terminal_frame": _t(
        "Claude style closing (dark): hairline frame, one statement, coda, 3-cell contact strip",
        build_terminal_frame, {"statement": {"required": True}, "contacts": {"required": True}, "coda": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}}, _v_terminal_frame, variant="dark"),
    "claude_echo_stack": _t(
        "Claude style closing: one phrase echoed on 5 rows fading to solid, accent punctuation, contact footer",
        build_echo_stack, {"phrase": {"required": True}, "punct": {"default": ""}, "contact": {"default": ""}, "org": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}}, _v_echo_stack),
    "claude_split_curtain": _t(
        "Claude style closing: statement above an inverted ribbon with a 3-cell contact grid",
        build_split_curtain, {"statement": {"required": True}, "contacts": {"required": True}, "sub": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}}, _v_split_curtain),
    "claude_center_seal": _t(
        "Claude style closing: ring seal with monogram, one centred statement, coda, contact line",
        build_center_seal, {"statement": {"required": True}, "monogram": {"default": ""}, "coda": {"default": ""}, "contact": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}}, _v_center_seal),
    "claude_credits_roll": _t(
        "Claude style closing: centred statement then 4-7 role/name credits around a gutter",
        build_credits_roll, {"statement": {"required": True}, "credits": {"required": True}, "contact": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}}, _v_credits_roll),
    "claude_postscript": _t(
        "Claude style closing: first-person conclusion, one signature, one P.S. ask",
        build_postscript, {"statement": {"required": True}, "name": {"required": True}, "role": {"required": True}, "coda": {"default": ""}, "ps": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}}, _v_postscript),
    "claude_counterpoise": _t(
        "Claude style closing: right-aligned statement against a bottom-left contact stack",
        build_counterpoise, {"statement": {"required": True}, "contacts": {"required": True}, "eyebrow": {"default": ""}, "counter": {"default": ""}}, _v_counterpoise),
    "claude_callback": _t(
        "Claude style closing: struck-through opening claim then the larger landing line",
        build_callback, {"claim": {"required": True}, "landing": {"required": True}, "tag_from": {"default": ""}, "tag_to": {"default": ""}, "contact": {"default": ""}, "strike": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}}, _v_callback),
    "claude_half_plate": _t(
        "Claude style opening (full height): image/atmosphere plate left, title + lead right",
        build_half_plate, {"title": {"required": True}, "src": {"default": ""}, "caption": {"default": ""}, "lead": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_half_plate),
    "claude_split_ledger": _t(
        "Claude style opening (full height): inverted left panel with meta stack, seam numeral, title right",
        build_split_ledger, {"title": {"required": True}, "meta": {"required": True}, "numeral": {"required": True}, "lead": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_split_ledger),
    "claude_cover_caption": _t(
        "Claude style opening (full bleed): image or atmosphere, bottom scrim, title + caption line",
        build_cover_caption, {"title": {"required": True}, "src": {"default": ""}, "caption": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_cover_caption, variant="dark"),
    "claude_cover_coda": _t(
        "Claude style closing (full bleed): image or atmosphere, bottom scrim, statement + contact row",
        build_cover_coda, {"statement": {"required": True}, "src": {"default": ""}, "contact": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_cover_coda, variant="dark"),
    "claude_waypoint": _t(
        "Claude style section: centred title over a 3-7 stop journey line with the current stop labelled",
        build_waypoint, {"title": {"required": True}, "total": {"required": True}, "current": {"required": True}, "part": {"default": ""}, "label": {"default": ""}, "deck": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_waypoint),
    "claude_tiers": _t(
        "Claude style comparison: exactly 3 tiers with price, cadence and 4 row-aligned feature lines",
        build_tiers, {"title": {"required": True}, "tiers": {"required": True}, "recommended": {"default": ""}, "reading": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_tiers),
    "claude_video_backdrop": _t(
        "Claude style video: full-bleed poster/atmosphere under a scrim, statement + one watch chip (poster frame, no embedded video)",
        build_video_backdrop, {"statement": {"required": True}, "chip": {"required": True}, "src": {"default": ""}, "url": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_video_backdrop, variant="dark"),
    "claude_video_filmstrip": _t(
        "Claude style video: main poster frame + rail of 2-3 further clips with durations",
        build_video_filmstrip, {"title": {"required": True}, "rail": {"required": True}, "src": {"default": ""}, "url": {"default": ""}, "caption": {"default": ""}, "rail_label": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_video_filmstrip),
    "claude_video_letterbox": _t(
        "Claude style video: full-bleed cinemascope band with caption and runtime",
        build_video_letterbox, {"title": {"required": True}, "src": {"default": ""}, "url": {"default": ""}, "caption": {"default": ""}, "runtime": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_video_letterbox),
    "claude_video_screening_room": _t(
        "Claude style video: centred 16:9 poster frame with a program line, nothing else",
        build_video_screening_room, {"title": {"required": True}, "src": {"default": ""}, "url": {"default": ""}, "meta": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_video_screening_room),
    "claude_video_side_reel": _t(
        "Claude style video: title + reading + chapter list left, poster frame right",
        build_video_side_reel, {"title": {"required": True}, "chapters": {"required": True}, "src": {"default": ""}, "url": {"default": ""}, "reading": {"default": ""}, "caption": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_video_side_reel),
    "claude_circuit": _t(
        "Claude style process: a real 4-station loop with corner nodes, direction ticks and a centre title",
        build_circuit, {"title": {"required": True}, "stations": {"required": True}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_circuit),
    "claude_consortium": _t(
        "Claude style gallery: 8 (or 6) equal-footprint marks in a hairline grid, text wordmarks or images",
        build_consortium, {"title": {"required": True}, "marks": {"required": True}, "footnote": {"default": ""}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_consortium),
    "claude_roster": _t(
        "Claude style team: 3-4 identical portrait frames with name and role",
        build_roster, {"title": {"required": True}, "members": {"required": True}, "eyebrow": {"default": ""}, "counter": {"default": ""}, "source": {"default": ""}}, _v_roster),
}


# The 8-Bit Orbit (orbit_*), Cartesian (cartesian_*) and Raw Grid (rawgrid_*) families are
# not registered in this build: those templates are still being refined. Their modules
# (orbit_style.py, cartesian_style.py, rawgrid_style.py) are kept in the repository. To
# bring a family back, add the matching pair of lines below:
#     from . import orbit_style as _orbit;         TEMPLATES.update(_orbit.TEMPLATES)
#     from . import cartesian_style as _cartesian; TEMPLATES.update(_cartesian.TEMPLATES)
#     from . import rawgrid_style as _rawgrid;     TEMPLATES.update(_rawgrid.TEMPLATES)
