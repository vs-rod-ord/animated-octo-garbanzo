"""Expand a normalized spec into OLF pages: layout + element expanders.

All the empirical layout facts live here:
- text heights from font_metrics (count_lines + block_height), never guessed
- bullet diameter: 0.70*fs (matches text cap-height). CORRECTED 2026-07-17 --
  previously ~1.0*fs, which was never actually confirmed in myViewBoard
  ("proven" in an earlier code comment was aspirational, not tested) and was
  disproven by `Bullet_Size_Test.olf`: a 1x-fs circle is visibly bigger than
  the text's cap-height, so it overshoots top and bottom regardless of where
  its center sits -- no center-offset constant could ever have fixed that.
- bullet centering: center_y = row_y + first_line_h/2 - offset, offset=17.44
  exact at fs=53 (CORRECTED 2026-07-17, was 8.0). Ground truth: a fixed-
  height-75 test rig (`Bullet_Nudge_Test.olf`, olf_lib.py-based, NOT this
  module) confirmed diameter=0.70*fs circles look correctly centered when
  top-anchored at (box_y + 0.17*fs - 10). Translated into THIS formula's
  first_line_h (70 at fs=53, not the test rig's fixed 75): offset = 70/2 -
  17.56 = 17.44. The diameter fix is myViewBoard-confirmed directly; this
  translated offset has NOT yet been independently verified by generating
  actual `bullets:` YAML through this exact code path and opening it in
  myViewBoard -- do that before fully trusting it. Quadratic scaling for
  fs != 53 (exact at fs=53, pulls down faster below it -- changed from an
  earlier linear-scaling attempt after fs=34 visual feedback showed the old
  circle sitting too high) is carried over unchanged and is STILL an
  unconfirmed assumption below fs=53, now doubly so since the base offset
  it scales from also just changed at fs=53. Re-verify against a real
  render if it looks off, ideally via a hand-placed-shape reverse-engineer
  like the original fs=53 calibration.
- bullet gap 35 between shape right edge and text left edge
- shape labels centered via core.badge_y
"""
import json
import mimetypes
import os
import re

from . import core, shapes, font_metrics as fm
from .spec import ROLE_PRESETS

CONTENT_X0, CONTENT_Y0 = core.MARGIN, core.MARGIN
CONTENT_X1, CONTENT_Y1 = core.W - core.MARGIN, core.H - core.MARGIN
CONTENT_W = CONTENT_X1 - CONTENT_X0

ACCENT = "#4F46E5"


class BuildContext:
    def __init__(self, defaults, spec_dir, page_count=0):
        self.defaults = defaults
        self.spec_dir = spec_dir
        self.extra_files = {}   # arcname -> bytes
        self.warnings = []
        self.links = []         # root-level links array
        self.link_sites = []    # (where, element_id) for the overlap check
        self.page_count = page_count


class _Flow:
    """Auto-flow cursor: stacks un-positioned elements top to bottom."""
    def __init__(self):
        self.y = CONTENT_Y0

    def place(self, h):
        y = self.y
        self.y = y + h + core.GUTTER
        return y


def _anchor_xy(at, w, h):
    """Resolve a named anchor to (x, y) inside the content region."""
    x = {"left": CONTENT_X0, "center": (core.W - w) / 2,
         "right": CONTENT_X1 - w}
    y = {"top": CONTENT_Y0, "middle": (core.H - h) / 2,
         "bottom": CONTENT_Y1 - h}
    parts = at.split("-")
    if at in ("top", "bottom"):
        return x["center"], y[at]
    if at in ("left", "right"):
        return x[at], y["middle"]
    if at == "center":
        return x["center"], y["middle"]
    return x[parts[1]], y[parts[0]]   # e.g. "top-left"


def _resolve_xy(at, w, h, flow):
    if at is None:
        return CONTENT_X0, flow.place(h), True
    if isinstance(at, str):
        x, y = _anchor_xy(at, w, h)
        return x, y, False
    return float(at[0]), float(at[1]), False


def _fit_width(text, fs, font, bold):
    """Width for a single-line textarea (inverse of the wrap check)."""
    return round(fm.text_width(text, fs, font, bold) / fm.EFFECTIVE_WIDTH_FACTOR) + 20


def _measure_text(text, fs, width, font, bold):
    n = fm.count_lines(text, fs, width, font, bold)
    return n, fm.block_height(fs, n, font)


def _fonts_used(normalized, ctx):
    """Every font family named anywhere in the spec, plus the default."""
    used = {ctx.defaults["font"]}

    def scan(node):
        if isinstance(node, dict):
            if "template" in node:
                # a template's `font` param picks a font SET (claude_style.resolve_font), not a family name
                prm = dict(node.get("params") or {})
                fs = prm.pop("font", None)
                if fs:
                    try:
                        from . import claude_style as _cs
                        used.update(v for v in _cs.resolve_font(fs).values() if v)
                    except Exception:
                        pass
                scan(prm)
                return
            if isinstance(node.get("font"), str):
                used.add(node["font"])
            for v in node.values():
                scan(v)
        elif isinstance(node, list):
            for v in node:
                scan(v)

    scan(normalized.get("pages") or [])
    return {f for f in used if f}


# ---- cross-cutting attributes: animate / link ------------------------------
#
# These are the one canonical implementation. Five scripts under font_study/
# each grew their own copy of the animate() helper while animation was only
# reachable by post-processing content.json; they should now call through here.

#: `flip` appears on shape additional entries and NOT on textarea or table
#: ones -- measured across Merge_Probe / Toggle_Test / Nav_Tools_Custom_Probe.
_FLIP_KINDS = {"polygon", "ellipse", "polyline", "curve", "quadrant",
               "pseudo3Dshape"}


def _ensure_add(additional, ref, kind):
    """Find or create the `additional` entry for an element id.

    Appending a second entry for the same ref would be ambiguous, so an
    existing one is amended in place. Shapes already have an entry from their
    builder; textareas, images and tables do not.
    """
    for a in additional:
        el = a.get("element") or {}
        if el.get("ref") == ref:
            return el
    el = {"id": core.uid(), "ref": ref, "is-locked": False,
          "is-moveable-locked": False, "is-replicate": False}
    if kind in _FLIP_KINDS:
        el["flip"] = "none"
    additional.append({"element": el})
    return el


def _apply_animate(body, ctx, where, elem, additional):
    """`animate:` -> an animation-container on the element's additional entry.

    Accepted forms:
        animate: fade-in
        animate: [fade-in, fade-out]        # tap toggles visibility
        animate: {type: fade-in, duration: "2"}
        animate: {toggle: true, duration: "0"}
    """
    spec_val = body.get("animate")
    if spec_val is None:
        return
    duration = "0"
    if isinstance(spec_val, str):
        types = [spec_val]
    elif isinstance(spec_val, list):
        types = list(spec_val)
    else:
        duration = str(spec_val.get("duration", "0"))
        if spec_val.get("toggle"):
            types = list(core.ANIM_TYPES)
        else:
            types = [spec_val["type"]]

    kind = next(iter(elem))
    entry = _ensure_add(additional, elem[kind]["id"], kind)
    entry["animation-container"] = [core.animation(t, duration) for t in types]


def _apply_link(body, ctx, where, elem):
    """`link:` -> an entry in the root-level links array.

    `to_page` is a 1-based page number and is written as the ordinal STRING
    the app itself uses. See core.link().
    """
    spec_val = body.get("link")
    if spec_val is None:
        return
    kind = next(iter(elem))
    ref = elem[kind]["id"]

    if "to_page" in spec_val:
        n = int(spec_val["to_page"])
        if ctx.page_count and not 1 <= n <= ctx.page_count:
            raise ValueError(f"{where}: link to_page {n} is out of range "
                             f"(1..{ctx.page_count})")
        ctx.links.append(core.link(ref, "page", {"page-id": str(n)}))
    elif "url" in spec_val:
        ctx.links.append(core.link(ref, "web", {"url": spec_val["url"]}))
    elif "text" in spec_val:
        ctx.links.append(core.link(ref, "text", {"text": spec_val["text"]}))
    elif "tool" in spec_val:
        ctx.links.append(core.link(ref, "tool",
                                   {"tool-type": spec_val["tool"]}))

    ctx.link_sites.append((where, ref))


def _warn_bounds(ctx, where, x, y, w, h):
    if x < 0 or y < 0 or x + w > core.W or y + h > core.H:
        ctx.warnings.append(
            f"{where}: element extends past canvas "
            f"(x={round(x)}, y={round(y)}, w={round(w)}, h={round(h)})")


# ---- element expanders -----------------------------------------------------

def _expand_text(body, ctx, flow, where, elements, additional):
    role = body.get("role", "body")
    r_size, r_bold, r_width = ROLE_PRESETS[role]
    fs = body.get("size", r_size)
    bold = body.get("bold", r_bold)
    font = body.get("font", ctx.defaults["font"])
    color = body.get("color", ctx.defaults["color"])
    align = body.get("align", "left")
    text = str(body["content"])

    width = body.get("width") or r_width or _fit_width(text, fs, font, bold)
    n, h = _measure_text(text, fs, width, font, bold)
    sub = body.get("subscript")
    fs_draw = fs
    if sub:                                    # draw at fs*scale as \sub: the app shrinks it back, lowers the baseline
        fs_draw = round(fs * (SUBSCRIPT_SCALE if sub is True else float(sub)), 2)
        h = max(h, n * _measure_text(text, fs_draw, 10 ** 6, font, bold)[1])
    x, y, _ = _resolve_xy(body.get("at"), width, h, flow)
    _warn_bounds(ctx, where, x, y, width, h)
    el = core.textarea(x, y, width, h, text, fs_draw, font=font,
                       bold=bold, color=color, align=align)
    if sub:
        _set_subscript(el["textarea"])
    if body.get("font_android"):
        _set_json_font(el["textarea"], str(body["font_android"]))
    if body.get("tracking"):
        _track_textarea(el["textarea"], float(body["tracking"]), fs_draw)
    if body.get("rotate"):
        _rotate_textarea(el["textarea"], float(body["rotate"]))
    elements.append(el)


#: Subscript text (confirmed shape: font_formatting_samples.olf, app-saved): RTF `\\sub ...\\nosupersub`, JSON run
#: `baseline-align: subscript`, both at the NOMINAL size; the app draws it at roughly 2/3 of that and lowers it.
#: `subscript: true` therefore writes fs * 1.5 so the drawn size equals the requested `size`.
SUBSCRIPT_SCALE = 1.5


def _set_subscript(ta):
    cd = ta["custom-data"]
    i = cd.index("\\fs")
    j = cd.index(" ", i) + 1                    # text starts after "\\fsNN "
    k = cd.rindex("\\par")
    ta["custom-data"] = cd[:j] + "\\sub " + cd[j:k] + "\\nosupersub" + cd[k:]
    for blk in ta.get("text-blocks-container", []):
        for t in blk.get("paragraph", {}).get("text-list-container", []):
            if "text" in t:
                t["text"]["baseline-align"] = "subscript"


def _set_json_font(ta, family):
    """Per-platform font: the RTF (drawn by Windows) keeps `font`; the JSON runs
    (drawn by Android) get `family`. Confirmed 2026-10-13, Font_Split_Test.olf."""
    for blk in ta.get("text-blocks-container", []):
        for t in blk.get("paragraph", {}).get("text-list-container", []):
            if "text" in t:
                t["text"]["font-family"] = family


#: Rotated textareas (confirmed in the app 2026-10-12, rotation_text_test_v3):
#: rotation lives in the textarea matrix [[cos,-sin,0],[sin,cos,0]] (theta
#: clockwise), NOT in `additional.rotation-angle` (ignored).  The app rotates
#: about a pivot 18 px up-left of the box's top-left corner, so x,y are moved
#: such that the box centre stays where the unrotated box centre was.
_ROT_PIVOT = (-18.0, -18.0)


def _track_textarea(ta, pts, fs):
    """Letter-spacing: RTF \\expndtw (twentieths of a point) after the font size.
    Confirmed on Windows 3.4.18 (letter_spacing_test.olf; the app keeps
    \\expndtw and drops \\expnd).  RTF only: the JSON mirror has no key for it,
    so Android shows normal spacing.  The wrap measurement does NOT include
    the extra width: leave ~ (chars x tracking) of spare width."""
    tag = "\\fs" + str(int(fs * 2)) + " "
    cd = ta["custom-data"]
    assert tag in cd
    ta["custom-data"] = cd.replace(tag, tag + "\\expndtw%d " % round(pts * 20), 1)


def _rotate_textarea(ta, deg):
    import math
    t = math.radians(deg)
    co, si = math.cos(t), math.sin(t)
    a, b, c, d = co, -si, si, co
    w, h = ta["width"], ta["height"]
    cx, cy = ta["x"] + w / 2, ta["y"] + h / 2
    px, py = _ROT_PIVOT
    dx, dy = w / 2 - px, h / 2 - py
    ta["x"] = round(cx - px - (a * dx + b * dy), 4)
    ta["y"] = round(cy - py - (c * dx + d * dy), 4)
    ta["matrix"] = ",".join(f"{v:.9f}".rstrip("0").rstrip(".") if abs(v) > 1e-9
                            else "0" for v in (a, b, 0, c, d, 0)) + ",0,0,1"


def _expand_bullets(body, ctx, flow, where, elements, additional):
    items = body["items"]
    fs = body.get("size", 34)
    font = body.get("font", ctx.defaults["font"])
    color = body.get("color", ctx.defaults["color"])
    bcolor = body.get("bullet_color", ACCENT)
    style = body.get("bullet", "circle")
    gap = body.get("gap", 35)

    diameter = 0.70 * float(fs)   # cap-height-matched (confirmed 2026-07-17;
                                   # see module docstring -- was ~1x fs)
    indent = diameter + gap       # text starts right of the bullet
    width = body.get("width", 1200)
    text_w = width - indent

    # measure all rows first so the whole block can be anchor-positioned
    rows = []
    total_h = 0
    row_gap = round(fs * 0.94)    # matches the proven 125 pitch at fs=53/h=75
    for item in items:
        n, h = _measure_text(item, fs, text_w, font, False)
        rows.append((item, h))
        total_h += h + row_gap
    total_h -= row_gap

    x0, y0, _ = _resolve_xy(body.get("at"), width, total_h, flow)
    _warn_bounds(ctx, where, x0, y0, width, total_h)

    first_line_h = fm.single_line_height(fs, font)
    offset = 17.44 * (fs / 53.0) ** 2  # exact at fs=53 (confirmed 2026-07-17,
                                        # was 8.0 -- see module docstring);
                                        # quadratic scaling below fs=53 still
                                        # provisional/unconfirmed
    y = y0
    for i, (item, h) in enumerate(rows, 1):
        text_x = x0 + indent
        center_y = y + first_line_h / 2 - offset
        if style == "circle":
            el, add = core.ellipse(x0 + diameter / 2, center_y,
                                   diameter / 2 - 3, fill=bcolor,
                                   stroke=bcolor, stroke_width=6.0)
            elements.append(el); additional.append(add)
        elif style == "square":
            side = diameter * 0.72
            el, add = core.rect(x0 + (diameter - side) / 2,
                                center_y - side / 2, side, side, fill=bcolor)
            elements.append(el); additional.append(add)
        elif style == "dash":
            el, add = core.rect(x0, center_y - 3, diameter * 0.7, 6,
                                fill=bcolor)
            elements.append(el); additional.append(add)
        elif style == "number":
            num = f"{i}."
            nw = _fit_width(num, fs, font, True)
            elements.append(core.textarea(x0, y, nw, first_line_h, num, fs,
                                          font=font, bold=True, color=bcolor))
        elements.append(core.textarea(text_x, y, text_w, h, item, fs,
                                      font=font, color=color))
        y += h + row_gap


def _expand_shape(body, ctx, flow, where, elements, additional):
    fill = body.get("fill", "#FFFFFF")
    stroke = body.get("stroke", fill)
    sw = float(body.get("stroke_width", 0.0 if body.get("fill") else 3.0))
    pts = body.get("points")

    if pts is not None:
        el, add = shapes.build_shape(None, 0, 0, 0, 0, fill, stroke, sw,
                                     custom_points=pts)
        elements.append(el); additional.append(add)
        return

    w = float(body.get("width", 300))
    h = float(body.get("height", 300))
    x, y, _ = _resolve_xy(body.get("at"), w, h, flow)
    _warn_bounds(ctx, where, x, y, w, h)
    radius = body.get("radius", body.get("corner_radius"))
    el, add = shapes.build_shape(body["kind"], x, y, w, h, fill, stroke, sw,
                                 radius=radius)
    elements.append(el); additional.append(add)

    label = body.get("label")
    if label:
        fs = body.get("label_size", 28)
        elements.append(core.textarea(
            x, core.badge_y(y, h, fs), w, fm.single_line_height(fs),
            str(label), fs, font=ctx.defaults["font"],
            bold=body.get("label_bold", False),
            color=body.get("label_color", ctx.defaults["color"]),
            align="center"))


def _expand_line(body, ctx, flow, where, elements, additional):
    pts = body.get("points") or [body["from"], body["to"]]
    arrow = body.get("arrow", "none")
    el, add = core.polyline(
        [(float(p[0]), float(p[1])) for p in pts],
        color=body.get("color", "#CBD5E1"),
        width=float(body.get("width", 4)),
        arrow_start=arrow in ("start", "both"),
        arrow_end=arrow in ("end", "both"),
        dashed=bool(body.get("dashed", False)))
    elements.append(el); additional.append(add)


def _expand_curve(body, ctx, flow, where, elements, additional):
    arrow = body.get("arrow", "none")
    el, add = core.curve(
        tuple(body["from"]), tuple(body["via"]), tuple(body["to"]),
        color=body.get("color", "#000000"),
        width=float(body.get("width", 6)),
        arrow_start=arrow in ("start", "both"),
        arrow_end=arrow in ("end", "both"))
    elements.append(el); additional.append(add)


def _expand_image(body, ctx, flow, where, elements, additional):
    src = body["src"]
    path = src if os.path.isabs(src) else os.path.join(ctx.spec_dir, src)
    if not os.path.isfile(path):
        raise FileNotFoundError(f"{where}: image file not found: {path}")
    mime = mimetypes.guess_type(path)[0]
    if mime not in ("image/png", "image/jpeg"):
        raise ValueError(f"{where}: only PNG/JPEG supported, got {mime}")
    with open(path, "rb") as f:
        data = f.read()

    w, h = body.get("width"), body.get("height")
    if w is None or h is None:
        try:
            from PIL import Image
            with Image.open(path) as im:
                nw, nh = im.size
        except ImportError:
            raise ValueError(f"{where}: Pillow not available — specify both "
                             f"width and height for images")
        if w is None and h is None:
            w, h = nw, nh
        elif w is None:
            w = h * nw / nh
        else:
            h = w * nh / nw

    arcname = f"images/{os.path.basename(path)}"
    ctx.extra_files[arcname] = data
    x, y, _ = _resolve_xy(body.get("at"), float(w), float(h), flow)
    _warn_bounds(ctx, where, x, y, w, h)
    elements.append(core.image(arcname, mime, x, y, float(w), float(h)))


def _expand_table(body, ctx, flow, where, elements, additional):
    """A table plus one textarea per non-empty cell.

    Cell textareas are ordinary page elements referenced by id from
    `cell-content-container`, not children of the table -- that is how the app
    itself stores them.
    """
    cells = body["cells"]
    n_rows, n_cols = len(cells), max(len(row) for row in cells)
    fs = body.get("size", 34)
    font = body.get("font", ctx.defaults["font"])
    color = body.get("color", ctx.defaults["color"])
    align = body.get("align", "center")
    bold = body.get("bold", False)
    sw = float(body.get("stroke_width", 3.0))
    pad = core.TABLE_PAD

    line_h = fm.single_line_height(fs, font)
    col_w = body.get("columns")
    if col_w is None:
        # Widest cell in each column decides the width, with room for the inset.
        col_w = []
        for c in range(n_cols):
            widest = max(
                (fm.text_width(str(cells[r][c]), fs, font, bold)
                 for r in range(n_rows) if c < len(cells[r])), default=0.0)
            col_w.append(round(widest / fm.EFFECTIVE_WIDTH_FACTOR + 2 * pad))
    elif isinstance(col_w, (int, float)):
        col_w = [float(col_w)] * n_cols

    row_h = body.get("rows")
    if row_h is None:
        # pad on both sides of a single line -- keeps text vertically centred,
        # since the app insets cell text by exactly `pad` from the top.
        row_h = [line_h + 2 * pad] * n_rows
    elif isinstance(row_h, (int, float)):
        row_h = [float(row_h)] * n_rows

    total_w = sum(col_w) + (n_cols + 1) * sw
    total_h = sum(row_h) + (n_rows + 1) * sw
    x, y, _ = _resolve_xy(body.get("at"), total_w, total_h, flow)
    _warn_bounds(ctx, where, x, y, total_w, total_h)

    tbl, add = core.table(x, y, col_w, row_h, stroke=body.get("stroke", "#000000"),
                          stroke_width=sw,
                          cell_bg=body.get("cell_fill", core.CELL_BG),
                          cell_bg_opacity=body.get("cell_fill_opacity",
                                                   core.CELL_BG_OPACITY))
    elements.append(tbl); additional.append(add)

    merges = [tuple(m) for m in (body.get("merges") or [])]
    swallowed = core.table_set_merges(tbl, merges)

    for r in range(n_rows):
        for c in range(len(cells[r])):
            text = str(cells[r][c])
            if not text:
                continue
            if (r, c) in swallowed:
                ctx.warnings.append(
                    f"{where}: cell ({r},{c}) is covered by a merge, so its "
                    f"text {text!r} is re-pointed at the anchor cell and will "
                    f"overlap the anchor's own text.")
            cx, cy = core.table_cell_interior(tbl, r, c)
            elements.append(core.textarea(
                cx + pad, cy + pad, col_w[c] - 2 * pad, line_h,
                text, fs, font=font, bold=bold, color=color, align=align))
            core.table_add_content(tbl, r, c, elements[-1]["textarea"]["id"],
                                   swallowed)


def _expand_raw(body, ctx, flow, where, elements, additional):
    from . import validate
    elem = body["element"]
    kind = next(iter(elem))
    # Every other expander bounds-checks; raw never did, so an off-canvas raw
    # element was the one kind of invisible content that drew no warning.
    for warn in validate.check_element_mechanics(kind, elem[kind], where)[1]:
        ctx.warnings.append(warn)
    bound = validate.element_bounds_warning(kind, elem[kind], where)
    if bound:
        ctx.warnings.append(bound)

    elements.append(elem)
    mode = body.get("additional", "auto")
    needs_add = kind in ("polygon", "ellipse", "polyline", "curve",
                         "quadrant", "pseudo3Dshape", "AI-pen", "path")
    if mode == "auto" and needs_add:
        additional.append(core._add(elem[kind].get("id")))
    elif isinstance(mode, dict):
        additional.append(mode)


_YT = re.compile(r"(?:youtube\.com/(?:watch\?(?:.*&)?v=|embed/|shorts/)|youtu\.be/)([A-Za-z0-9_-]{11})")


def youtube_id(url):
    m = _YT.search(url or "")
    return m.group(1) if m else None


def _expand_video(body, ctx, flow, where, elements, additional):
    """YouTube link -> the app's own video widget (`widget-player`,
    category Tool_VIDEO_WIDGET, source = the /embed/ URL). Matrix is identity and
    there is no `additional` entry, as in app-saved files."""
    w, h = float(body["width"]), float(body["height"])
    x, y, _ = _resolve_xy(body.get("at"), w, h, flow)
    _warn_bounds(ctx, where, x, y, w, h)
    elements.append({"widget-player": {
        "id": core.uid(), "category": "Tool_VIDEO_WIDGET",
        "source": "https://www.youtube.com/embed/" + youtube_id(body["url"]),
        "x": float(x), "y": float(y), "width": w, "height": h,
        "min-width": 285.0, "min-height": 160.0, "is-sandbox": True,
        "matrix": "1,0,0,0,1,0,0,0,1"}})


def _expand_web_widget(body, ctx, flow, where, elements, additional):
    """Remote URL in an embedded browser (`widget-player`, Tool_WEB_WIDGET).
    Selectable/movable like any element; needs network at view time. Distinct
    from `html_embed` (offline, packaged in the ZIP)."""
    w, h = float(body["width"]), float(body["height"])
    x, y, _ = _resolve_xy(body.get("at"), w, h, flow)
    _warn_bounds(ctx, where, x, y, w, h)
    elements.append({"widget-player": {
        "id": core.uid(), "category": "Tool_WEB_WIDGET",
        "source": str(body["url"]),
        "x": float(x), "y": float(y), "width": w, "height": h,
        "min-width": 285.0, "min-height": 160.0, "is-sandbox": True,
        "matrix": "1,0,0,0,1,0,0,0,1"}})


def _apply_html_embed(page, body, ctx, page_no):
    """Page-level `html_embed` -> page.activity-layer.html-activity plus
    html-activities/<uuid>/index.html in the ZIP. One per page. Deliberately
    writes NO fallback-element-id / upgrade prompt and no locale/sandbox/etc."""
    from .spec import HTML_CATEGORIES
    where = f"page {page_no} html_embed"
    if body.get("file"):
        path = body["file"]
        path = path if os.path.isabs(path) else os.path.join(ctx.spec_dir, path)
        if not os.path.isfile(path):
            raise FileNotFoundError(f"{where}: html file not found: {path}")
        with open(path, "rb") as f:
            data = f.read()
    else:
        data = str(body["html"]).encode("utf-8")
    w = float(body.get("width", 1280))
    h = float(body.get("height", 720))
    x, y, _ = _resolve_xy(body.get("at"), w, h, _Flow()) if body.get("at") \
        else ((1920 - w) / 2, (1080 - h) / 2, None)
    _warn_bounds(ctx, where, x, y, w, h)
    aid = core.uid()
    src = f"html-activities/{aid}/index.html"
    ctx.extra_files[src] = data
    act = {"id": aid, "x": float(x), "y": float(y), "width": w, "height": h,
           "matrix": "1,0,0,0,1,0,0,0,1",
           "category": HTML_CATEGORIES[body.get("category", "game")],
           "source": src}
    if body.get("poster"):
        ppath = body["poster"]
        ppath = ppath if os.path.isabs(ppath) else os.path.join(ctx.spec_dir, ppath)
        if not os.path.isfile(ppath):
            raise FileNotFoundError(f"{where}: poster file not found: {ppath}")
        with open(ppath, "rb") as f:
            ctx.extra_files[f"thumbnails/{aid}.png"] = f.read()
        act["poster"] = f"thumbnails/{aid}.png"
    page["page"]["activity-layer"] = {"html-activity": act}


def _apply_quiz(page, body, ctx, page_no):
    """Page-level `quiz` -> html_embed (category quiz) with a generated
    self-contained index.html, plus html-activities/<id>/manifest.json and
    html-activity.config so Android's 'Start Question(s)' works."""
    from . import quiz
    qs = quiz.normalize(body)
    emb = {"html": quiz.html(body, qs), "category": "quiz"}
    for k in ("at", "width", "height", "poster"):
        if body.get(k) is not None:
            emb[k] = body[k]
    _apply_html_embed(page, emb, ctx, page_no)
    act = page["page"]["activity-layer"]["html-activity"]
    ctx.extra_files[f"html-activities/{act['id']}/manifest.json"] = json.dumps(
        quiz.manifest(body, qs), ensure_ascii=False, indent=1).encode("utf-8")
    act["config"] = quiz.config(body, qs)


def _expand_flashcard(body, ctx, flow, where, elements, additional):
    """Native flip card (`flashcard`, category Tool_FLASH_CARD). Position lives
    ONLY in the matrix translation slot: x/y keys are ignored by myViewBoard, so
    none are written. No `additional` entry (as in app-saved files).
    Field mapping: title -> question-title, question -> question,
    answer -> answer, explanation -> explanation (as in the proven
    Traditional_Chinese_Flashcards_5_v2.olf)."""
    w = float(body.get("width", 400))
    h = float(body.get("height", 200))
    x, y, _ = _resolve_xy(body.get("at"), w, h, flow)
    _warn_bounds(ctx, where, x, y, w, h)
    def num(v):
        return str(int(v)) if float(v) == int(v) else str(v)
    elements.append({"flashcard": {
        "id": core.uid(), "category": "Tool_FLASH_CARD",
        "question-title": str(body.get("title", "")),
        "question": str(body["question"]),
        "answer": str(body["answer"]),
        "explanation": str(body.get("explanation", "")),
        "question-image": "", "question-image-display-mode": "fit",
        "answer-image": "", "answer-image-display-mode": "fit",
        "width": w, "height": h,
        "matrix": f"1,0,{num(x)},0,1,{num(y)},0,0,1"}})


def _expand_path(body, ctx, flow, where, elements, additional):
    from . import paths
    if body.get("d") is not None:
        d = str(body["d"])
    elif body.get("sector") is not None:
        s = body["sector"]
        cx, cy = s["at"]
        d = paths.sector_d(float(cx), float(cy), float(s["r"]),
                           float(s.get("r_inner", 0)), float(s["start"]),
                           float(s["end"]))
    else:
        a = body["area"]
        d = paths.area_d(a["points"], float(a["baseline"]),
                         bool(a.get("smooth", False)))
    fill = body.get("fill", "#4C6FFF")
    sw = float(body.get("stroke_width", 0.0))
    el, add = paths.path_element(
        d, fill, body.get("fill_opacity", 1.0), body.get("stroke"), sw,
        body.get("stroke_opacity", 1.0))
    bb = paths.bbox_of_d(d)
    if bb:
        _warn_bounds(ctx, where, bb[0], bb[1], bb[2] - bb[0], bb[3] - bb[1])
    elements.append(el); additional.append(add)


_EXPANDERS = {
    "path": _expand_path,
    "text": _expand_text,
    "bullets": _expand_bullets,
    "shape": _expand_shape,
    "table": _expand_table,
    "line": _expand_line,
    "curve": _expand_curve,
    "image": _expand_image,
    "video": _expand_video,
    "flashcard": _expand_flashcard,
    "web_widget": _expand_web_widget,
    "raw": _expand_raw,
}

#: `animate:` and `link:` attach to a single element id, so they are only
#: meaningful where the expander produces one obvious primary element. `bullets`
#: expands to a shape plus a textarea per item, with no single thing to target.
_NO_ATTRS = {"bullets", "video", "flashcard", "web_widget"}


def expand_page(page_spec, ctx, page_no):
    """One elements-page spec -> (page_dict, additional_entries)."""
    elements, additional = [], []
    flow = _Flow()
    for ei, el in enumerate(page_spec.get("elements", []), 1):
        etype = next(iter(el))
        where = f"page {page_no} element {ei}"
        before = len(elements)
        _EXPANDERS[etype](el[etype], ctx, flow, where, elements, additional)
        body = el[etype]
        if (body.get("animate") or body.get("link")) and etype not in _NO_ATTRS:
            # The primary element is the first one the expander produced: the
            # shape for `shape:`, the table for `table:`, the textarea for
            # `text:`. Labels and cell contents come after it.
            primary = elements[before]
            _apply_animate(body, ctx, where, primary, additional)
            _apply_link(body, ctx, where, primary)
    if flow.y - core.GUTTER > CONTENT_Y1:
        ctx.warnings.append(
            f"page {page_no}: flowed content ends at y={round(flow.y - core.GUTTER)}, "
            f"past the content region ({CONTENT_Y1})")
    page = core.make_page(elements, bg=page_spec.get("background", "#FFFFFF"))
    if page_spec.get("html_embed"):
        _apply_html_embed(page, page_spec["html_embed"], ctx, page_no)
    if page_spec.get("quiz"):
        _apply_quiz(page, page_spec["quiz"], ctx, page_no)
    return page, additional


def _bbox(kind, obj):
    """Absolute bounding box, or None if the shape stores geometry we do not
    bother to decode here."""
    if kind in ("polygon", "polyline", "quadrant"):
        pts = [tuple(float(v) for v in p.split(","))
               for p in obj.get("points", "").split() if "," in p]
        if not pts:
            return None
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        return min(xs), min(ys), max(xs), max(ys)
    if kind == "ellipse":
        m = obj["matrix"].split(",")
        tx, ty = float(m[2]), float(m[5])
        return tx, ty, tx + obj["width"], ty + obj["height"]
    if "width" in obj and "height" in obj:
        x, y = obj.get("x", 0.0), obj.get("y", 0.0)
        return x, y, x + obj["width"], y + obj["height"]
    return None


def _warn_link_overlaps(pages, ctx):
    """Warn when two linked elements overlap on the same page.

    Measured 2026-07-31 (Nav_Tools_Custom_Probe.olf): we linked both a tile
    rectangle and the label textarea sitting on top of it, on three tiles.
    myViewBoard kept the shape's link and silently deleted the label's, every
    time. So overlapping links are not additive -- one of them is thrown away.
    """
    linked = {ref: where for where, ref in ctx.link_sites}
    for pi, page in enumerate(pages, 1):
        boxes = []
        for el in page["page"]["elements"]:
            kind = next(iter(el))
            eid = el[kind].get("id")
            if eid in linked:
                box = _bbox(kind, el[kind])
                if box:
                    boxes.append((linked[eid], box))
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                (wa, a), (wb, b) = boxes[i], boxes[j]
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    ctx.warnings.append(
                        f"page {pi}: linked elements overlap ({wa} and {wb}). "
                        f"myViewBoard keeps one link and deletes the other on "
                        f"save -- link the shape, not the label on top of it.")


def build(normalized, spec_dir="."):
    """Normalized spec -> (content_dict, extra_files, warnings)."""
    from . import templates
    ctx = BuildContext(normalized["defaults"], spec_dir,
                       page_count=len(normalized["pages"]))
    pages, additional = [], []
    for pi, page_spec in enumerate(normalized["pages"], 1):
        if "template" in page_spec:
            from . import claude_style as _cs
            _cs.PAGE_CTX.update(n=pi, total=len(normalized["pages"]))
            page_spec = templates.expand(page_spec["template"],
                                         page_spec.get("params") or {})
        page, adds = expand_page(page_spec, ctx, pi)
        pages.append(page)
        additional.extend(adds)

    _warn_link_overlaps(pages, ctx)

    for family in {ctx.defaults["font"]}:
        missing = fm.missing_glyphs(family)
        if missing:
            ctx.warnings.append(
                f"font {family}: no glyph for {sorted(missing)!r} "
                f"(width estimated from space width)")

    # Warn about fonts that will silently fall back to Segoe UI on machines that
    # do not have them installed. Deliberately warn-only: the requested font is
    # written to the file unchanged, because a silent substitution would hide the
    # problem rather than surface it. See font_metrics.will_render().
    for family in sorted(_fonts_used(normalized, ctx)):
        if fm.will_render(family) != "yes":
            swap = fm.portable_equivalent(family)
            hint = (f" A metric-identical swap that does render is "
                    f"{swap}." if swap else
                    f" Fonts that always render: "
                    f"{', '.join(fm.SAFE_FONTS)}.")
            ctx.warnings.append(
                f"font {family!r} is bundled with myViewBoard but is not "
                f"installed into Windows, so it renders as Segoe UI on most "
                f"machines (18 of 20 bundled families were measured falling "
                f"back). Left as requested.{hint}")

    content = core.build_olf(pages, additional, description=normalized["title"],
                             links=ctx.links)
    return content, ctx.extra_files, ctx.warnings
