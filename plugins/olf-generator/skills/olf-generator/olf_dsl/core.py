"""Low-level OLF element builders + file writer.

Consolidates the two proven builders (for-distribution-v2/olf_core.py and
scripts/olf_toolkit.py) and adds the element types cataloged from
shapes_study/shapes_tool.olf: quadrant, pseudo3Dshape, curve, multi-point
polyline. Field layouts mirror real myViewBoard exports exactly.

Conventions enforced here (see DSL_SPEC.md section 6):
- Shape fill/stroke: 6-digit #RRGGBB. Text fill: 8-digit #AARRGGBB.
- RTF \\fs value is HALF-POINTS (fs*2) — the olf_core-proven form.
- Every shape returns (element, additional_entry).
"""
import json
import os
import re
import shutil
import tempfile
import uuid
import zipfile
from datetime import datetime

W, H = 1920, 1080
MATRIX = "1,0,0,0,1,0,0,0,1"
MARGIN = 80
GUTTER = 40

# Measurement strings are split by the renderer on a THREE-character separator
# U+300E ×3 ("『『『"), one entry per vertex/side. A wrong separator count makes the
# file fail to open on Android (Error 9999); Windows tolerates it. Do NOT change _MSEP.
_MSEP = "『『『"

def show_angle(n_points):
    return _MSEP.join(["true,"] * n_points)

def show_length(n_points):
    return _MSEP.join(["false"] + ["true,False,"] * n_points)

POLY_LEN = show_length(4)     # rectangle: 4 sides
POLY_ANG = show_angle(4)      # rectangle: 4 vertices
LINE_LEN = show_length(1)     # line: 1 segment
ELLIPSE_LEN = show_length(2)  # ellipse: 2 axes


def uid():
    return str(uuid.uuid4())


def rtf_escape(value):
    return value.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def argb(color6):
    """'#RRGGBB' -> '#FFRRGGBB' (text fill format)."""
    return "#FF" + color6.lstrip("#").upper()


def rgb_tuple(color6):
    c = color6.lstrip("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def badge_y(y_shape, shape_h, fs):
    """Textarea y so text appears visually centered inside a shape.
    C scales linearly with font size (calibrated 2026-06-24)."""
    fs_c = max(20, min(64, fs))
    C = 0.40 + (fs_c - 20) / 44.0 * 0.16
    return y_shape + round(shape_h / 2 - C * fs)


def make_rtf(value, fs, font="Segoe UI", align="left", bold=False, color="#000000"):
    r, g, b = rgb_tuple(color)
    align_word = {"left": "\\ql", "center": "\\qc", "right": "\\qr",
                  "justify": "\\qj"}.get(align, "\\ql")
    bold_word = "\\b" if bold else ""
    return (
        "{\\rtf1\\fbidis\\ansi\\ansicpg1252\\deff0\\nouicompat\\deflang1033"
        "{\\fonttbl{\\f0\\fnil\\fcharset0 " + font + ";}}\r\n"
        "{\\colortbl ;\\red" + str(r) + "\\green" + str(g) + "\\blue" + str(b) + ";}\r\n"
        "{\\*\\generator Riched20 10.0.26100}\\viewkind4\\uc1 \r\n"
        "\\pard" + align_word + "\\tx720\\cf1" + bold_word +
        "\\f0\\fs" + str(int(fs * 2)) + " " + rtf_escape(value) + "\\par\r\n}\r\n"
    )


#: JSON `font-size` is written in PIXELS; the RTF keeps the size in points.
#:
#: CORRECTED 2026-08-03. The engine used to write points into JSON, which looked
#: fine forever because **Windows renders from the RTF and ignores the JSON
#: number** -- proven when a save rewrote JSON 48 -> 64 while leaving `\fs96`
#: alone and nothing moved on screen. Android has no such luck: it renders from
#: the JSON number, so every DSL file showed text ~25% small there.
#:
#: Confirmed on both platforms with `font_study/FontSize_Unit_Test.olf`, two rows
#: authored at 48pt with identical `\fs96` differing only in the JSON number:
#: Windows drew them identically, Android drew the 64 row visibly larger.
#:
#: Writing px also makes font-size consistent with every other field in the file
#: (x, y, width, height, points are all canvas units) and matches what myViewBoard
#: itself writes. `olf_android.py` already did this; olf_dsl was the outlier.
#:
#: The DSL's `size:` stays in POINTS -- this is a serialisation detail only, and
#: all layout maths continues to work in points via font_metrics.
JSON_FONT_SIZE_IN_PX = True


def json_font_size(fs_pt):
    """Points -> the value to write into JSON `font-size`."""
    if not JSON_FONT_SIZE_IN_PX:
        return float(fs_pt)
    # round, not truncate: the app writes 34pt as 45 (34*4/3 = 45.33)
    return float(round(fs_pt * 4.0 / 3.0))


def textarea(x, y, w, h, text, fs, font="Segoe UI", bold=False,
             color="#1A1A2E", align="left"):
    json_align = {"center": "center", "right": "right",
                  "justify": "justify"}.get(align, "left")
    fs_json = json_font_size(fs)
    return {"textarea": {
        "id": uid(), "x": float(x), "y": float(y),
        "width": float(w), "height": float(h),
        "custom-data": make_rtf(text, fs, font=font, align=align,
                                bold=bold, color=color),
        "custom-data-tag": "RTFxamlStr_UWP",
        "matrix": MATRIX,
        "text-blocks-container": [{"paragraph": {
            "id": uid(), "font-size": fs_json, "text-align": json_align,
            "text-list-container": [{"text": {
                "id": uid(), "text": text, "font-family": font,
                "font-size": fs_json, "fill": argb(color),
                "font-style": "normal", "font-stretch": "normal",
                "font-weight": "bold" if bold else "normal",
                "text-decoration": "normal",
                "baseline-align": "baseline", "fill-opacity": 1.0,
            }}],
        }}],
    }}


def _add(ref):
    return {"element": {"id": uid(), "ref": ref, "flip": "none",
                        "is-locked": False, "is-moveable-locked": False,
                        "is-replicate": False}}


def polygon(points, fill="#FFFFFF", stroke=None, stroke_width=0.0):
    """points: list of (x, y) absolute canvas coordinates."""
    pid = uid()
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    stroke = stroke or fill
    elem = {"polygon": {
        "id": pid, "x": 0.0, "y": 0.0,
        "width": float(max(xs) - min(xs)), "height": float(max(ys) - min(ys)),
        "matrix": MATRIX,
        "fill": fill, "stroke": stroke,
        "stroke-width": float(stroke_width),
        "fill-opacity": 1.0,
        "stroke-opacity": 1.0 if stroke_width else 0.0,
        "is-show-incircle": False, "is-show-outcircle": False,
        "show-length-measurement": POLY_LEN,
        "show-angle-measurement": POLY_ANG,
        "points": " ".join(f"{round(x, 3)},{round(y, 3)}" for x, y in points),
    }}
    return elem, _add(pid)


def rect(x, y, w, h, **kw):
    return polygon([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], **kw)


def ellipse(cx, cy, rx, ry=None, fill="#FFFFFF", stroke="#000000",
            stroke_width=3.0):
    if ry is None:
        ry = rx
    eid = uid()
    tx, ty = cx - rx, cy - ry
    half = stroke_width / 2
    elem = {"ellipse": {
        "id": eid, "is-pie": False, "x": 0.0, "y": 0.0,
        "width": float(rx * 2 + stroke_width),
        "height": float(ry * 2 + stroke_width),
        "rx": float(rx), "ry": float(ry), "cx": float(rx), "cy": float(ry),
        "angle-start": 0.0, "angle-end": 359.9,
        "fill": fill, "stroke": stroke,
        "stroke-width": float(stroke_width),
        "fill-opacity": 1.0, "stroke-opacity": 1.0,
        "show-length-measurement": ELLIPSE_LEN,
        "show-angle-measurement": "",
        "matrix": f"1,0,{tx},0,1,{ty},0,0,1",
        "boundary": f"{tx - half} {ty - half} {tx + 2 * rx + half} {ty + 2 * ry + half}",
    }}
    return elem, _add(eid)


def polyline(points, color="#CBD5E1", width=4.0, arrow_start=False,
             arrow_end=False, dashed=False):
    """points: list of (x, y) absolute; 2 for a line, 3+ for corners."""
    pid = uid()
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    elem = {"polyline": {
        "id": pid, "x": 0.0, "y": 0.0,
        "width": float(max(max(xs) - min(xs), 1)),
        "height": float(max(max(ys) - min(ys), 1)),
        "stroke-opacity": 1.0, "stroke-width": float(width),
        "stroke": color,
        "lineshape-start": "arrow" if arrow_start else "normal",
        "lineshape-end": "arrow" if arrow_end else "normal",
        "stroke-linecap": "round",
        "matrix": MATRIX,
        "show-length-measurement": LINE_LEN,
        "points": " ".join(f"{round(x, 3)},{round(y, 3)}" for x, y in points),
    }}
    if dashed:
        elem["polyline"]["stroke-dasharray"] = "18,12"
    return elem, _add(pid)


def curve(p_start, p_via, p_end, color="#000000", width=6.0,
          arrow_start=False, arrow_end=False):
    """Quadratic-style curve. Points absolute; stored relative to the bbox
    origin offset by stroke/2, mirroring shapes_tool.olf exports."""
    cid = uid()
    half = width / 2
    pts = [p_start, p_via, p_end]
    x0 = min(p[0] for p in pts) - half
    y0 = min(p[1] for p in pts) - half
    rel = [(p[0] - x0, p[1] - y0) for p in pts]
    elem = {"curve": {
        "id": cid,
        "x": float(x0), "y": float(y0),
        "width": float(max(p[0] for p in pts) - min(p[0] for p in pts) + width),
        "height": float(max(p[1] for p in pts) - min(p[1] for p in pts) + width),
        "stroke-width": float(width), "stroke-opacity": 1.0,
        "stroke-linecap-start": "arrow" if arrow_start else "round",
        "stroke-linecap-end": "arrow" if arrow_end else "round",
        "start-point": f"{round(rel[0][0], 4)},{round(rel[0][1], 4)}",
        "second-point": f"{round(rel[1][0], 4)},{round(rel[1][1], 4)}",
        "end-point": f"{round(rel[2][0], 4)},{round(rel[2][1], 4)}",
        "stroke": color, "matrix": MATRIX,
    }}
    return elem, _add(cid)


def quadrant(x, y, w, h, fill="#FFFFFF", stroke="#000000", stroke_width=6.0,
             fill_opacity=0.0):
    """2x2 grid square (the only split myViewBoard offers). Point pattern
    replicated from shapes_tool.olf: 4 corners, then the two dividers."""
    qid = uid()
    x1, y1 = x + w, y + h
    xm, ym = x + w / 2, y + h / 2
    pts = [(x, y), (x1, y), (x1, y1), (x, y1),
           (x, ym), (x1, ym), (x1, y), (xm, y), (xm, y1), (x, y1)]
    elem = {"quadrant": {
        "id": qid, "x": 0.0, "y": 0.0,
        "width": float(w + stroke_width), "height": float(h + stroke_width),
        "stroke-width": float(stroke_width),
        "fill-opacity": float(fill_opacity), "stroke-opacity": 1.0,
        "points": " ".join(f"{round(px, 3)},{round(py, 3)}" for px, py in pts),
        "matrix": MATRIX, "stroke": stroke, "fill": fill,
    }}
    return elem, _add(qid)


PSEUDO3D_TYPES = {"cube", "sphere", "hemisphere", "dihedral", "cylinder",
                  "cone", "truncated-cone", "rectangular-pyramid",
                  "triangular-pyramid"}


def pseudo3dshape(kind, x, y, w, h, fill="#FFFFFF", stroke="#000000",
                  stroke_width=6.0, fill_opacity=1.0):
    if kind not in PSEUDO3D_TYPES:
        raise ValueError(f"Unknown 3Dtype {kind!r}")
    sid = uid()
    half = stroke_width / 2
    elem = {"pseudo3Dshape": {
        "id": sid, "x": float(x), "y": float(y),
        "width": float(w), "height": float(h),
        "fill-opacity": float(fill_opacity),
        "stroke-width": float(stroke_width), "stroke-opacity": 1.0,
        "boundary": f"{x - half} {y - half} {x + w + half} {y + h + half}",
        "points": f"0,0 {round(w, 3)},{round(h, 3)}",
        "3Dtype": kind,
        "stroke": stroke, "fill": fill,
        "matrix": f"1,0,{half},0,1,{half},0,0,1",
    }}
    return elem, _add(sid)


def _rounded_rect_path(x, y, w, h, r):
    """SVG path data for a rounded rectangle (arc corners). r<=0 falls back to
    a plain sharp-corner rectangle (avoids a degenerate zero-radius arc)."""
    if r <= 0:
        return f"M{x},{y} L{x+w},{y} L{x+w},{y+h} L{x},{y+h} Z"
    return (
        f"M{x+r},{y} "
        f"L{x+w-r},{y} "
        f"A{r},{r} 0 0 1 {x+w},{y+r} "
        f"L{x+w},{y+h-r} "
        f"A{r},{r} 0 0 1 {x+w-r},{y+h} "
        f"L{x+r},{y+h} "
        f"A{r},{r} 0 0 1 {x},{y+h-r} "
        f"L{x},{y+r} "
        f"A{r},{r} 0 0 1 {x+r},{y} "
        f"Z"
    )


def make_rounded_rect(x, y, w, h, r, fill, stroke=None, stroke_width=0.0):
    """Rounded-rectangle 'card' shape via AI-pen. Ported 2026-07-17 from the
    confirmed-working root olf_core.py implementation -- this DSL engine had
    no rounded-rect support (see project_olf_study_audit memory item 4).

    Confirmed 2026-07-16 (SVG_Methods_Compare_3page.olf, page 1): an AI-pen
    path renders correctly for a flat rounded-rect fill when built with the
    SAME pattern already proven for Iconify icon embedding -- a genuine
    scale/translate matrix (NOT identity) + a POPULATED
    background-objects-container (mirroring foreground at fill-opacity 0.3,
    not left empty). An identity-matrix + empty-background variant rendered
    as an invisible/empty box in real myViewBoard.

    v2 fix (same day): keep local path coordinates equal to the real
    on-canvas size (scale=1.0) rather than shrinking into a tiny local space
    (e.g. dividing by 10) -- small/fractional local arc coordinates showed
    sharp (unrounded) corners on first open in real myViewBoard, only fixed
    after re-touching a property and re-saving. This implementation already
    uses scale=1.0 (path data equals real width/height), matching the fix.

    r is clamped to min(w, h) / 2 (r == that value yields a full stadium/
    circle -- e.g. a square with r = w/2 becomes a circle).
    """
    r = max(0.0, min(r, min(w, h) / 2.0))
    stroke = stroke or fill
    lw, lh, lr = float(w), float(h), float(r)
    data = _rounded_rect_path(0.0, 0.0, lw, lh, lr)
    matrix = f"1,0,{x},0,1,{y},0,0,1"

    fg_path = {
        "id": uid(), "x": 0.0, "y": 0.0, "width": lw, "height": lh,
        "fill-opacity": 1.0, "fill": fill,
        "stroke-width": float(stroke_width),
        "stroke-opacity": 1.0 if stroke_width > 0 else 0.0,
        "stroke-miter-limit": 10.0,
        "lineshape-start": "round", "lineshape-end": "round", "lineshape-join": "round",
        "stroke": stroke, "data": data, "matrix": matrix,
    }
    bg_path = dict(fg_path)
    bg_path["id"] = uid()
    bg_path["fill-opacity"] = 0.3
    bg_path["stroke-width"] = 0.5
    bg_path["stroke-opacity"] = 0.3 if stroke_width > 0 else 0.0

    pid = uid()
    elem = {"AI-pen": {
        "id": pid, "matrix": matrix,
        "foreground-objects-container": [{"path": fg_path}],
        "background-objects-container": [{"path": bg_path}],
    }}
    # AI-pen additional entries have NO "flip" field, unlike polygon/ellipse/
    # polyline/quadrant/pseudo3Dshape's _add() helper above.
    add = {"element": {"id": uid(), "ref": pid, "is-locked": False,
                        "is-moveable-locked": False, "is-replicate": False}}
    return elem, add


def image(src_arcname, mime, x, y, w, h):
    """No additional entry needed for image elements."""
    return {"image": {
        "id": uid(), "x": float(x), "y": float(y),
        "width": float(w), "height": float(h),
        "mime-type": mime, "source": src_arcname,
        "matrix": MATRIX,
    }}


# ---- tables ---------------------------------------------------------------
#
# Everything about the table encoding below was measured off `Merge_Probe.olf`
# page 1 -- a 3x3 table with two merges built BY HAND in myViewBoard for
# Windows 3.4.10.768. See font_study/TABLE_MERGE_ENCODING.md.
#
# Three separate index spaces coexist in one element, which is the whole trap:
#
#   cell-content     EVEN indices  -- cell (r, c) is at (2r, 2c); odd = borders
#   cell-background  DENSE indices -- cell (r, c) is at (r, c)
#   merge-cell       EVEN indices, and spans are an index EXTENT (2k-1), not a
#                    cell count
#
# Geometry, all confirmed against the app's own numbers:
#   width  = sum(column_lengths) + (cols + 1) * stroke_width
#   height = sum(row_lengths)    + (rows + 1) * stroke_width
#   cell interior origin = table origin + stroke + sum(preceding length+stroke)
#   the app then insets cell text by TABLE_PAD on both axes
#
#: Cell-text inset from the cell interior, both axes. Exactly 18 in the app's
#: own output (585.0147 + 3 stroke + 18 = 606.0147, and the same vertically).
TABLE_PAD = 18.0

#: What the app writes for an untouched cell background: white at 0.2.
CELL_BG = "#FFFFFF"
CELL_BG_OPACITY = 0.2


def merge_entries(rows, cols, merges):
    """0-based cell merges -> one merge-cell entry per cell, COLUMN-major.

    `merges` is a list of (row, col, row_span, col_span) in plain CELL counts;
    the even-index space and the 2k-1 extent are applied here so no caller has
    to think about them.

    Returns a list of (start_from, merge_rows, merge_cols) tuples, always
    exactly rows*cols long -- the app keeps an entry per original cell, with
    swallowed cells pointing back at their anchor.

    Ordering is COLUMN-major (all rows of column 0, then column 1, ...), the
    same as cell-background-container. Confirmed 2026-07-31 by diffing against
    the hand-built table in Merge_Probe.olf: a row-major container put the two
    swallowed cells at indices 3 and 5 where the app has them at 1 and 7.
    """
    anchors, swallowed = {}, {}
    for r, c, kr, kc in merges:
        anchors[(r, c)] = (2 * kr - 1, 2 * kc - 1)
        for dr in range(kr):
            for dc in range(kc):
                if (dr, dc) != (0, 0):
                    swallowed[(r + dr, c + dc)] = (r, c)

    out = []
    for c in range(cols):
        for r in range(rows):
            if (r, c) in anchors:
                mr, mc = anchors[(r, c)]
                out.append((f"{2 * r},{2 * c}", mr, mc))
            elif (r, c) in swallowed:
                ar, ac = swallowed[(r, c)]
                out.append((f"{2 * ar},{2 * ac}", 1, 1))
            else:
                out.append(("-1,-1", 1, 1))
    return out, swallowed


def table(x, y, col_lengths, row_lengths, stroke="#000000", stroke_width=3.0,
          cell_bg=CELL_BG, cell_bg_opacity=CELL_BG_OPACITY):
    """Empty table shell. Returns (element, additional_entry).

    Cell content is added separately with `table_cell_origin` + `textarea`,
    then registered via `table_add_content` -- because cell textareas are
    ordinary page elements referenced by id, not children of the table.
    """
    tid = uid()
    cols, rows = len(col_lengths), len(row_lengths)
    backgrounds = []
    for c in range(cols):           # NOTE: the app writes column-major here
        for r in range(rows):
            backgrounds.append({"cell-background": {
                "id": uid(), "background": cell_bg,
                "background-opacity": float(cell_bg_opacity),
                "cell-column": c, "cell-row": r}})   # DENSE indices
    elem = {"table": {
        "id": tid,
        "x": float(x), "y": float(y),
        "width": float(sum(col_lengths) + (cols + 1) * stroke_width),
        "height": float(sum(row_lengths) + (rows + 1) * stroke_width),
        "rows": rows, "columns": cols,
        "matrix": MATRIX,
        "stroke": stroke, "stroke-width": float(stroke_width),
        "stroke-opacity": 1.0,
        "column-lengths-array": " ".join(str(v) for v in col_lengths),
        "row-lengths-array": " ".join(str(v) for v in row_lengths),
        "column-min-lengths-array": " ".join(["1"] * cols),
        "row-min-lengths-array": " ".join(["1"] * rows),
        "cell-background-container": backgrounds,
        "merge-cell-container": [],
        "cell-content-container": [],
    }}
    return elem, _add(tid)


def table_cell_interior(tbl, r, c):
    """Top-left of cell (r, c)'s interior, in absolute canvas coordinates."""
    t = tbl["table"]
    sw = t["stroke-width"]
    cols = [float(v) for v in t["column-lengths-array"].split()]
    rows = [float(v) for v in t["row-lengths-array"].split()]
    return (t["x"] + sw + sum(w + sw for w in cols[:c]),
            t["y"] + sw + sum(h + sw for h in rows[:r]))


def table_set_merges(tbl, merges):
    """Write the merge container. Returns the swallowed-cell -> anchor map."""
    t = tbl["table"]
    entries, swallowed = merge_entries(t["rows"], t["columns"], merges)
    t["merge-cell-container"] = [
        {"merge-cell": {"id": uid(), "start-from": sf,
                        "merge-cell-rows": mr, "merge-cell-columns": mc}}
        for sf, mr, mc in entries]
    return swallowed


def table_add_content(tbl, r, c, ref, swallowed=None):
    """Point cell (r, c) at a textarea id, in the EVEN index space.

    A swallowed cell's content is re-pointed at its anchor's coordinates --
    that is what the app itself does, and both textareas keep existing.
    """
    if swallowed and (r, c) in swallowed:
        r, c = swallowed[(r, c)]
    tbl["table"]["cell-content-container"].append({"cell-content": {
        "id": uid(), "cell-row": 2 * r, "cell-column": 2 * c, "ref": ref}})


# ---- animation -------------------------------------------------------------
#
# Measured 2026-07-30 across Tap_Reveal_Test / Toggle_Test / Alphabet_Cover_Grid
# (see MD/OLF_next_investigations.md and the ANIMATION_FINDINGS write-up):
#
# * `duration` is a STRING enum, not the float the spec claims. A float is
#   silently rewritten to "0" on save.
# * "0" is not "animation off" -- the element still starts hidden (fade-in) or
#   visible (fade-out) and still toggles on tap. Only the transition is gone.
# * Attaching BOTH fade-in and fade-out to one element makes a tap toggle its
#   visibility. Confirmed working on Windows and Android.
ANIM_TYPES = ("fade-in", "fade-out")
#: "0" instant, "1" slow, "2" medium, "3" fast.
ANIM_DURATIONS = ("0", "1", "2", "3")


def animation(anim_type, duration="0"):
    return {"animation": {"id": uid(), "type": anim_type,
                          "duration": str(duration)}}


# ---- links -----------------------------------------------------------------
#
# `page-id` is a 1-BASED ORDINAL PAGE NUMBER AS A STRING ("1", "2", ...), not a
# page UUID. Measured 2026-07-31 from Nav_Tools_Custom_Probe.olf: we wrote page
# UUIDs and the app rewrote every one of them to an ordinal on save. That is
# also the only form that can survive a save, because myViewBoard regenerates
# every id in the file (0 of 16 element ids, 0 of 4 page ids and 0 of 10 link
# ids were preserved).
LINK_TYPES = ("web", "page", "text", "tool", "file", "audio")


def link(ref, link_type, payload):
    """payload: the single type-specific field, e.g. {"url": ...}."""
    entry = {"id": uid(), "ref": ref, "link-type": link_type}
    entry.update(payload)
    return {"link": entry}


def make_page(elements, bg="#FFFFFF"):
    return {"page": {
        "id": uid(), "matrix": MATRIX,
        "viewbox": "0,0,1920,1080",  # page viewbox is comma-separated
        "is-hidden": False,
        "elements": elements,
        "backgrounds": [{"background": {
            "id": uid(), "type": "color", "fill": bg, "opacity": 1.0}}],
    }}


def build_olf(pages, additional, description="Generated OLF", links=None):
    now = datetime.now().strftime("%m/%d/%Y %I:%M:%S %p").lstrip("0").replace("/0", "/")
    return {"olf": {
        "width": 1920.0, "height": 1080.0,
        "viewbox": "0 0 1920 1080",  # root viewbox is space-separated
        "meta": {
            "id": uid(),
            "create-platform": "myViewBoard for Windows",
            "create-by-library": "Viewsonic Open Learning Format library",
            "create-time": now, "modify-time": now,
            "create-library-version": "0.0.1.50",
            "create-version": "3.4.9.603 [64 bits]",
            "modify-version": "3.4.9.603 [64 bits]",
            "modify-platform": "myViewBoard for Windows",
            "description": description,
        },
        "pageset": pages,
        "additional": additional,
        "links": list(links or []), "groups": [],
    }}


def write_olf(content, out_path, extra_files=None):
    """extra_files: dict of {arcname: bytes} (e.g. images/foo.png)."""
    with tempfile.NamedTemporaryFile(suffix=".zip", delete=False) as tmp:
        tmp_zip = tmp.name
    try:
        with zipfile.ZipFile(tmp_zip, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr("content.json", json.dumps(content, ensure_ascii=False))
            for arcname, data in (extra_files or {}).items():
                zf.writestr(arcname, data)
        shutil.copy(tmp_zip, str(out_path))
    finally:
        if os.path.exists(tmp_zip):
            os.unlink(tmp_zip)


def read_olf(path):
    with zipfile.ZipFile(path) as zf:
        return json.loads(zf.read("content.json"))
