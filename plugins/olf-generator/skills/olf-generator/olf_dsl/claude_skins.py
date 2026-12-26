"""Optional design SKINS for the claude_* layouts (pilot: creative-mode, block-frame, capsule).

A skin changes how a layout's surfaces are drawn (borders, corner radius, hard offset shadows, coloured
swatch cards, pill/tag labels, heavy rules, uppercase titles).  Colours and fonts still come from the palette of
the same name (bold_palettes.py); the layouts themselves are untouched.  Opt in per page with `skin: <name>`
(or `skin: true` = the page's own theme).  Without it every layout renders exactly as before.

Skin fields
  ink        text/border colour used on swatch cards (cards are light, so ink is always dark)
  border     card border width in px (0 = none)
  radius     card corner radius in px (0 = square)
  shadow     list of (dx, dy, spread, colour) hard shadows in PAINT order (bottom first)
  swatches   fill colours cycled across cards that opt in (cards, steps, stats)
  neutral    fill for cards that do not take a swatch ("bg" = page background, or a hex)
  eyebrow    "pill" | "tag" | "plain"  - how eyebrows and card labels are drawn
  eyebrow_fill  fill of the pill/tag (hex)
  upper_titles  uppercase page titles
  title_bold    bold display titles
  rule       (width, colour) of the heavy rule under the title (None = keep the hairline)
  head_band  table header drawn as a solid ink band with paper-coloured text
  style      card look: "fill" (whole card is a swatch), "tab" (white card + swatch header band),
             "badge" (white rounded card; swatch only on the label pill / numeral circle)
  token      index token look: "square" (swatch square, hard shadow) | "circle"
  sep        (width, dashed) row separators drawn in ink
  decor      title-page art: "stack" | "blocks" | "pills" | None
  -- editorial / flat skins (studio) --
  style "flat"       no card box: cards are just a 2px top rule; tokens are plain mono numerals
  eyebrow_font       "mono" -> eyebrows drawn in the mono face with tracking (plain style only)
  meta_rule          hairline under the eyebrow strip at the top of every content slide
  rule_under         False -> no rule under the title (default True)
  title_track        letter-spacing in pt applied to display titles (negative = tight)
  fg_accents         numerals/labels use the page foreground instead of the palette's accent colours
  sep None           row separators stay the page hairline
  flat_rule          flat cards only: draw the 2px top rule (default True); False = no rule at all
  eyebrow_wrap       "[]" -> eyebrows drawn as [LABEL]
  dark_bg, dark_panel  override the palette's dark-variant background / panel (design uses a different navy)
  variant            "dark"|"light": gallery builds every page in this variant (default: alternate)
  variant_start      "dark"|"light": first page's variant when alternating (default dark)
  light_bg, light_fg override the light variant's background / foreground
  fg_accents         True | "light" | "dark" (only on that variant)
  dark_acc, dark_muted, light_muted   override acc_big+acc_small / muted of that variant (contrast on a coloured page)
  title_acc          "light" | "dark" | "always": display titles use the palette accent colour
  fonts              {"display":..., "body":...} overrides the palette fonts
  comp               Tier 1.5 composition dict (see COMP below): align, title_sizes, title_y, chrome_sizes,
                     section_y, header_counter, footer ("strip" | "counter-left"), footer_text, no_title_rule
  title_case         "lower" -> lower-case display titles
"""

SKINS = {
    "creative-mode": {
        "ink": "#0F0F0F", "paper": "#EFE9D9", "border": 4, "radius": 0,
        "shadow": [(12, 12, 3, "#0F0F0F"), (12, 12, 0, "#E85A1F")],
        "swatches": ["#1F8A4C", "#F06CA8", "#F5C518", "#E85A1F"],
        "neutral": "#FFFFFF", "eyebrow": "pill", "eyebrow_fill": "#EFE9D9",
        "upper_titles": True, "title_bold": True, "rule": (4, "#0F0F0F"), "head_band": True,
        "style": "fill", "token": "square", "sep": (3, False), "decor": "stack",
    },
    "block-frame": {
        "ink": "#000000", "paper": "#FFFDF5", "border": 4, "radius": 0,
        "shadow": [(8, 8, 0, "#000000")],
        "swatches": ["#FE90E8", "#C0F7FE", "#99E885", "#F7CB46"],
        "neutral": "#FFFFFF", "eyebrow": "tag", "eyebrow_fill": "#F7CB46",
        "upper_titles": False, "title_bold": True, "rule": (4, "#000000"), "head_band": True,
        "style": "tab", "token": "square", "sep": (4, False), "decor": "blocks",
    },
    "capsule": {
        "ink": "#1E1E1E", "paper": "#F5F5F0", "border": 2, "radius": 44,
        "shadow": [(6, 6, 0, "#E0E0DB")],
        "swatches": ["#F5B895", "#C4D94E", "#C5B5E0", "#8BB4F7", "#A8E6CF", "#F2D160"],
        "neutral": "#FFFFFF", "eyebrow": "pill", "eyebrow_fill": "#C4D94E",
        "upper_titles": False, "title_bold": True, "rule": (2, "#1E1E1E"), "head_band": False,
        "style": "badge", "token": "circle", "sep": (2, True), "decor": "pills",
    },
    "studio": {
        "ink": "#1C1C1C", "paper": "#F5D200", "border": 0, "radius": 0, "shadow": [],
        "swatches": ["#1C1C1C", "#1C1C1C"], "neutral": "bg", "eyebrow": "plain", "eyebrow_fill": "#1C1C1C",
        "eyebrow_font": "mono", "meta_rule": True, "rule_under": False, "title_track": -2,
        "fg_accents": True, "upper_titles": True, "title_bold": True, "rule": None, "head_band": False,
        "style": "flat", "token": "plain", "sep": None, "decor": None,
    },
    "vellum": {
        "ink": "#2A3870", "paper": "#2A3870", "border": 0, "radius": 0, "shadow": [],
        "swatches": ["#E8D85C", "#6FC0C0"], "neutral": "bg", "eyebrow": "plain", "eyebrow_fill": "#2A3870",
        "eyebrow_font": "mono", "eyebrow_wrap": "[]", "meta_rule": False, "rule_under": False, "title_track": None,
        "fg_accents": True, "upper_titles": False, "title_bold": False, "rule": None, "head_band": False,
        "style": "flat", "flat_rule": False, "token": "plain", "sep": None, "decor": None,
        "dark_bg": "#2A3870", "dark_panel": "#34428A", "variant": "dark",
    },
    "grove": {
        "ink": "#192B1B", "paper": "#E8E4D6", "border": 0, "radius": 0, "shadow": [],
        "swatches": ["#C8524A", "#192B1B"], "neutral": "bg", "eyebrow": "plain", "eyebrow_fill": "#192B1B",
        "eyebrow_font": "mono", "meta_rule": True, "rule_under": False, "title_track": None,
        "fg_accents": False, "upper_titles": False, "title_bold": False, "rule": None, "head_band": False,
        "style": "flat", "flat_rule": False, "token": "plain", "sep": None, "decor": None,
    },
}

_FLAT = {"border": 0, "radius": 0, "shadow": [], "neutral": "#FFFFFF", "eyebrow": "plain", "rule_under": False,
         "title_track": None, "upper_titles": False, "title_bold": False, "rule": None, "head_band": False,
         "style": "flat", "flat_rule": False, "token": "plain", "sep": None, "decor": None, "meta_rule": False,
         "fg_accents": False}


def _flat(**kw):
    d = dict(_FLAT); d.update(kw); return d


SKINS.update({
    "retro-zine": _flat(ink="#1A1A1A", paper="#C8B99A", swatches=["#008F4D", "#1A1A1A"], eyebrow_fill="#008F4D",
                        upper_titles=True, title_acc="light", dark_bg="#00904C", dark_panel="#0A9C56",
                        dark_acc="#F4EFE6", dark_muted="#D6E9DC",
                        variant_start="light"),
    "broadside": _flat(ink="#111111", paper="#E85D26", swatches=["#E85D26", "#111111"], eyebrow_fill="#111111",
                       eyebrow_font="mono", meta_rule=True, title_bold=True, title_acc="dark", fg_accents="light",
                       light_bg="#E85D26", light_fg="#111111", light_muted="#3E1E0D", variant_start="light"),
    "monochrome": _flat(ink="#1A1A16", paper="#FAFADF", swatches=["#1A1A16", "#8A8A80"], eyebrow_fill="#1A1A16",
                        eyebrow_font="mono", meta_rule=True, fg_accents=True, variant="light",
                        fonts={"display": "Montserrat", "body": "Raleway"}),
    "signal": _flat(ink="#1A2030", paper="#F0ECE3", swatches=["#C8A870", "#1A2030"], eyebrow_fill="#C8A870",
                    eyebrow_font="mono", eyebrow_wrap="[]", meta_rule=True, title_bold=True),
    "playful": _flat(ink="#1A1A1A", paper="#F7DEC6", swatches=["#F7DEC6", "#1A1A1A"], eyebrow_fill="#1A1A1A",
                     border=2, shadow=[(4, 4, 0, "#1A1A1A")], neutral="#F7DEC6", style="badge", title_bold=True,
                     fg_accents=True, variant="light"),
    "editorial-forest": _flat(ink="#2E4A2A", paper="#EFE7D4", swatches=["#E89CB1", "#E6DCC4"], eyebrow_fill="#E89CB1", neutral="#E6DCC4",
                              eyebrow_font="mono", style="fill", variant_start="dark"),
    "biennale-yellow": _flat(ink="#1B2566", paper="#E9E5DB", swatches=["#F1EE2E", "#E9E5DB"], eyebrow_fill="#F1EE2E",
                             title_bold=True, fg_accents=True, variant_start="light"),
    "mat": _flat(ink="#232E26", paper="#EDE6D0", swatches=["#D98A4A", "#EDE6D0"], eyebrow_fill="#D98A4A",
                 eyebrow_font="mono", meta_rule=True, title_bold=True, variant_start="dark"),
    "long-table": _flat(ink="#B53D2A", paper="#FAF1E2", swatches=["#B53D2A", "#FAF1E2"], eyebrow_fill="#B53D2A",
                        border=2, neutral="#FAF1E2", style="badge", upper_titles=True, title_bold=True,
                        variant_start="light"),
})


#: Tier 1.5 composition (geometry the shared layouts read through Page.comp()).
COMP = {
    "studio": {"title_sizes": [130, 120, 108, 96, 88, 80], "title_y": 110, "chrome_sizes": [76, 70, 64, 58, 52, 46],
               "header_counter": True, "footer": "strip", "no_title_rule": True},
    "broadside": {"title_sizes": [130, 120, 112, 104, 96, 88], "title_y": 170, "section_y": 470,
                  "chrome_sizes": [80, 72, 66, 60, 54, 48], "header_counter": True, "footer": "strip",
                  "no_title_rule": True},
    "vellum": {"align": "center", "title_sizes": [110, 100, 92, 84, 76, 68], "title_y": 300, "section_y": 400,
               "chrome_sizes": [64, 58, 52, 48, 44, 40], "footer": "counter-left", "no_title_rule": True},
}
for _n, _c in COMP.items():
    SKINS[_n]["comp"] = _c
SKINS["broadside"]["title_case"] = "lower"


def get(skin, theme):
    """-> skin dict or None.  `skin` may be a name, True/'true' (= the page theme) or empty."""
    if not skin or skin in ("none", "false", "off"):
        return None
    name = theme if skin is True or str(skin).lower() == "true" else skin
    if name not in SKINS:
        raise ValueError(f"unknown skin {name!r} (available: {sorted(SKINS)})")
    return SKINS[name]
