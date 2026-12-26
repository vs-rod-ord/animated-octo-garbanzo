"""OLF-level validation: structure checks (extended from the v2 toolkit to
cover quadrant/pseudo3Dshape/curve) plus pairwise textarea overlap check."""
import re

W, H = 1920, 1080
SHAPE_KINDS = {"polygon", "ellipse", "AI-pen", "polyline", "curve",
               "quadrant", "pseudo3Dshape"}


def iter_elements(content):
    for page_index, page_wrap in enumerate(
            content.get("olf", {}).get("pageset", []), 1):
        for element in page_wrap.get("page", {}).get("elements", []):
            kind = next(iter(element))
            yield page_index, kind, element[kind]


def collect_ids(content):
    ids = []

    def grab(obj):
        if isinstance(obj, dict) and "id" in obj:
            ids.append(obj["id"])

    for page_wrap in content.get("olf", {}).get("pageset", []):
        page = page_wrap.get("page", {})
        grab(page)
        for bg in page.get("backgrounds", []):
            grab(bg.get("background", {}))
        for el in page.get("elements", []):
            kind = next(iter(el))
            obj = el[kind]
            grab(obj)
            if kind == "textarea":
                for par in obj.get("text-blocks-container", []):
                    p = par.get("paragraph", {})
                    grab(p)
                    for t in p.get("text-list-container", []):
                        grab(t.get("text", {}))
            if kind == "AI-pen":
                for c in ("foreground-objects-container",
                          "background-objects-container"):
                    for item in obj.get(c, []):
                        grab(item.get("path", {}))
            if kind == "table":
                for c in ("cell-background-container", "merge-cell-container",
                          "cell-content-container"):
                    for item in obj.get(c, []):
                        grab(next(iter(item.values()), {}))
    for add in content.get("olf", {}).get("additional", []):
        el = add.get("element", {})
        grab(el)
        for item in el.get("animation-container") or []:
            grab(item.get("animation", {}))
    for wrap in content.get("olf", {}).get("links", []):
        grab(wrap.get("link", {}))
    return ids


def validate_textarea(page_index, ta):
    errors = []
    if ta.get("custom-data-tag") != "RTFxamlStr_UWP":
        errors.append(f"page {page_index}: textarea {ta.get('id')} has wrong "
                      f"custom-data-tag")
    rtf = ta.get("custom-data", "")
    if "\\cf1" not in rtf or "\\colortbl" not in rtf:
        errors.append(f"page {page_index}: textarea {ta.get('id')} missing "
                      f"RTF color table/cf1")
    for par in ta.get("text-blocks-container", []):
        for item in par.get("paragraph", {}).get("text-list-container", []):
            fill = item.get("text", {}).get("fill", "")
            if not re.fullmatch(r"#[0-9A-Fa-f]{8}", fill):
                errors.append(f"page {page_index}: text fill must be "
                              f"#AARRGGBB, got {fill!r}")
                continue
            r, g, b = (int(fill[i:i + 2], 16) for i in (3, 5, 7))
            if f"\\red{r}\\green{g}\\blue{b};" not in rtf:
                errors.append(f"page {page_index}: RTF color does not match "
                              f"JSON fill {fill}")
    return errors


def validate_content(content):
    errors = []
    olf = content.get("olf")
    if not isinstance(olf, dict):
        return ["Missing top-level olf object"]
    if olf.get("width") != W or olf.get("height") != H:
        errors.append("Root width/height must be 1920/1080")
    if olf.get("viewbox") != "0 0 1920 1080":
        errors.append('Root viewbox must be "0 0 1920 1080"')

    ids = collect_ids(content)
    dupes = {i for i in ids if ids.count(i) > 1}
    if dupes:
        errors.append(f"Duplicate IDs found: {sorted(dupes)[:5]}")

    errors.extend(validate_tables(content))

    shape_ids = set()
    for page_index, kind, obj in iter_elements(content):
        errors.extend(check_element_mechanics(
            kind, obj, f"page {page_index} {kind}")[0])
        if kind in SHAPE_KINDS:
            shape_ids.add(obj.get("id"))
        if kind == "ellipse":
            if "boundary" not in obj:
                errors.append(f"page {page_index}: ellipse {obj.get('id')} "
                              f"missing boundary")
            if obj.get("angle-end") == 360.0:
                errors.append(f"page {page_index}: ellipse {obj.get('id')} "
                              f"should use angle-end 359.9")
        if kind == "pseudo3Dshape" and "boundary" not in obj:
            errors.append(f"page {page_index}: pseudo3Dshape "
                          f"{obj.get('id')} missing boundary")
        if kind == "textarea":
            errors.extend(validate_textarea(page_index, obj))

    # Every shape needs an additional entry. The reverse is NOT true: the app
    # writes one for every element, and an animation on a textarea or table
    # requires one, so extra entries are fine as long as they resolve.
    all_ids = {obj.get("id") for _, _, obj in iter_elements(content)}
    refs = [a.get("element", {}).get("ref") for a in olf.get("additional", [])]
    missing = shape_ids - set(refs)
    if missing:
        errors.append(f"Shapes with no additional entry: {sorted(missing)[:5]}")
    dangling = set(refs) - all_ids
    if dangling:
        errors.append(f"additional entries referencing no element: "
                      f"{sorted(dangling)[:5]}")
    dupe_refs = {r for r in refs if refs.count(r) > 1}
    if dupe_refs:
        errors.append(f"More than one additional entry for the same element "
                      f"(ambiguous): {sorted(dupe_refs)[:5]}")

    errors.extend(validate_animations(olf, all_ids))
    errors.extend(validate_links(olf, all_ids, len(olf.get("pageset", []))))
    return errors


ANIM_TYPES = {"fade-in", "fade-out"}
ANIM_DURATIONS = {"0", "1", "2", "3"}
LINK_PAYLOAD = {"web": "url", "page": "page-id", "text": "text",
                "tool": "tool-type", "file": "file", "audio": "file"}


def validate_animations(olf, all_ids):
    errors = []
    for add in olf.get("additional", []):
        el = add.get("element", {})
        container = el.get("animation-container")
        if container is None:
            continue
        types = []
        for item in container:
            anim = item.get("animation", {})
            t = anim.get("type")
            if t not in ANIM_TYPES:
                errors.append(f"animation on {el.get('ref')}: type must be one "
                              f"of {sorted(ANIM_TYPES)}, got {t!r}")
            types.append(t)
            d = anim.get("duration")
            if not isinstance(d, str):
                errors.append(
                    f"animation on {el.get('ref')}: duration must be a STRING "
                    f'("0"/"1"/"2"/"3"), got {d!r} ({type(d).__name__}). '
                    f"myViewBoard silently rewrites a number to \"0\".")
            elif d not in ANIM_DURATIONS:
                errors.append(f"animation on {el.get('ref')}: duration must be "
                              f"one of {sorted(ANIM_DURATIONS)}, got {d!r}")
        if len(types) > len(set(types)):
            errors.append(f"animation on {el.get('ref')}: the same type is "
                          f"listed twice")
        if len(types) > 2:
            errors.append(f"animation on {el.get('ref')}: more than two "
                          f"animations; only fade-in + fade-out (toggle) is "
                          f"known to work")
    return errors


def validate_links(olf, all_ids, page_count):
    """Link checks, including the ordinal page-id form.

    `page-id` must be a 1-based ordinal page number as a string. Measured
    2026-07-31: page UUIDs written into page-id were rewritten to ordinals by
    the app on save, and a page UUID cannot survive anyway because myViewBoard
    regenerates every id in the file.
    """
    errors = []
    refs = []
    for wrap in olf.get("links", []):
        link = wrap.get("link", {})
        lt = link.get("link-type")
        if lt not in LINK_PAYLOAD:
            errors.append(f"link {link.get('id')}: unknown link-type {lt!r}")
            continue
        if link.get("ref") not in all_ids:
            errors.append(f"link {link.get('id')}: ref does not resolve to any "
                          f"element")
        field = LINK_PAYLOAD[lt]
        if field not in link:
            errors.append(f"link {link.get('id')}: link-type {lt!r} needs a "
                          f"{field!r} field")
        if "meta" in link:
            errors.append(f"link {link.get('id')}: 'meta' is not natively "
                          f"supported on links -- remove it")
        if lt == "page":
            pid = link.get("page-id")
            if not (isinstance(pid, str) and pid.isdigit()):
                errors.append(
                    f"link {link.get('id')}: page-id must be a 1-based page "
                    f"NUMBER as a string (\"1\", \"2\", ...), got {pid!r}. A "
                    f"page UUID cannot work -- the app regenerates page ids on "
                    f"every save.")
            elif not 1 <= int(pid) <= page_count:
                errors.append(f"link {link.get('id')}: page-id {pid!r} is "
                              f"outside 1..{page_count}")
        refs.append(link.get("ref"))
    dupes = {r for r in refs if refs.count(r) > 1}
    if dupes:
        errors.append(f"More than one link on the same element; myViewBoard "
                      f"keeps one and deletes the rest: {sorted(dupes)[:5]}")
    return errors


def validate_tables(content):
    """Merge-geometry rules from font_study/TABLE_MERGE_ENCODING.md.

    The app neither validates nor repairs these: a wrong span silently renders
    a table with a half-erased border that still opens and still saves.
    """
    errors = []
    for page_index, kind, obj in iter_elements(content):
        if kind != "table":
            continue
        rows, cols = obj.get("rows", 0), obj.get("columns", 0)
        where = f"page {page_index} table {obj.get('id')}"

        for key, n in (("column-lengths-array", cols),
                       ("row-lengths-array", rows)):
            got = len((obj.get(key) or "").split())
            if got != n:
                errors.append(f"{where}: {key} has {got} entries, expected {n}")

        bgs = obj.get("cell-background-container", [])
        if len(bgs) != rows * cols:
            errors.append(f"{where}: cell-background-container has {len(bgs)} "
                          f"entries, expected rows*cols = {rows * cols}")
        for bg in bgs:
            b = bg.get("cell-background", {})
            r, c = b.get("cell-row"), b.get("cell-column")
            # cell-background is DENSE, unlike cell-content.
            if not (isinstance(r, int) and isinstance(c, int)
                    and 0 <= r < rows and 0 <= c < cols):
                errors.append(f"{where}: cell-background ({r},{c}) is outside "
                              f"the dense {rows}x{cols} index space")

        merges = obj.get("merge-cell-container", [])
        if merges and len(merges) != rows * cols:
            errors.append(f"{where}: merge-cell-container has {len(merges)} "
                          f"entries, expected one per cell "
                          f"({rows * cols}) -- swallowed cells keep an entry "
                          f"pointing at their anchor")
        anchors = set()
        for m in merges:
            e = m.get("merge-cell", {})
            sf = e.get("start-from")
            mr, mc = e.get("merge-cell-rows"), e.get("merge-cell-columns")
            for name, v in (("merge-cell-rows", mr), ("merge-cell-columns", mc)):
                if not isinstance(v, int) or v < 1 or v % 2 == 0:
                    errors.append(
                        f"{where}: {name} must be an ODD integer >= 1 (an "
                        f"index extent, 2k-1 for k cells), got {v!r}. An even "
                        f"value stops the merge inside a border.")
            if sf == "-1,-1":
                continue
            try:
                sr, sc = (int(v) for v in str(sf).split(","))
            except ValueError:
                errors.append(f"{where}: start-from must be '-1,-1' or "
                              f"'even,even', got {sf!r}")
                continue
            if sr % 2 or sc % 2:
                errors.append(f"{where}: start-from {sf!r} must use EVEN "
                              f"indices -- cell (r,c) sits at (2r,2c) and odd "
                              f"indices are borders")
            elif not (0 <= sr < 2 * rows and 0 <= sc < 2 * cols):
                errors.append(f"{where}: start-from {sf!r} is outside the "
                              f"table")
            if isinstance(mr, int) and isinstance(mc, int) and (mr > 1 or mc > 1):
                anchors.add(sf)

        contents = obj.get("cell-content-container", [])
        for cc in contents:
            e = cc.get("cell-content", {})
            r, c = e.get("cell-row"), e.get("cell-column")
            if not (isinstance(r, int) and isinstance(c, int)):
                errors.append(f"{where}: cell-content has non-integer "
                              f"coordinates ({r},{c})")
                continue
            # cell-content is EVEN, unlike cell-background.
            if r % 2 or c % 2:
                errors.append(f"{where}: cell-content ({r},{c}) must use EVEN "
                              f"indices -- odd indices are borders, not cells")
            elif not (0 <= r < 2 * rows and 0 <= c < 2 * cols):
                errors.append(f"{where}: cell-content ({r},{c}) is outside the "
                              f"even index space of a {rows}x{cols} table")
    return errors


#: JSON font-size is POINTS in a file we generate and PIXELS in one myViewBoard
#: saved. The field itself is ambiguous; the RTF disambiguates it.
#:
#: Measured 2026-08-03. A Windows save rewrote JSON font-size 48 -> 64 on the one
#: page it re-serialised while leaving RTF `\fs` at 96 (= 48pt), and nothing moved
#: on screen -- so Windows renders from the RTF. On Android the same file's
#: re-serialised page renders visibly larger than its untouched pages, so Android
#: renders from the JSON number. Because re-serialisation is PER PAGE, a real file
#: can genuinely be half-converted, which is what makes this worth detecting.
PT_TO_PX = 4.0 / 3.0

#: height / font-size for a SINGLE-LINE textarea. Height is always canvas pixels,
#: so the ratio reveals the font-size unit. ~1.35 over a px font-size, ~1.35*4/3
#: over a pt one. Multi-line blocks land above both bands and stay unclassified,
#: which is the safe outcome.
_PX_BAND = (1.15, 1.55)
_PT_BAND = (1.60, 2.05)


def rtf_points(ta):
    """The point size recorded in a textarea's RTF, or None if it has no RTF."""
    m = re.search(r"\\fs(\d+)", ta.get("custom-data") or "")
    return int(m.group(1)) / 2.0 if m else None


def _classify(json_fs, rtf_pt, height):
    """-> ('px'|'pt'|'?', 'rtf'|'geometry')"""
    if rtf_pt:
        if abs(json_fs - rtf_pt) <= 1.0:
            return "pt", "rtf"
        if abs(json_fs - rtf_pt * PT_TO_PX) <= 1.0:
            return "px", "rtf"
        return "?", "rtf"
    if json_fs and height:
        ratio = height / json_fs
        if _PX_BAND[0] <= ratio <= _PX_BAND[1]:
            return "px", "geometry"
        if _PT_BAND[0] <= ratio <= _PT_BAND[1]:
            return "pt", "geometry"
    return "?", "geometry"


def font_size_units(content):
    """Work out whether a file's JSON font-size is in points or pixels.

    Returns {verdict, counts, by_page, mismatches} where verdict is one of
    'pt', 'px', 'mixed' or 'unknown'.
    """
    counts = {"pt": 0, "px": 0, "?": 0}
    sources = {"rtf": 0, "geometry": 0}
    by_page = {}
    mismatches = []

    # RTF is authoritative; geometry is a fallback used ONLY when the file has no
    # RTF at all (i.e. it came from Android, which writes none). The geometry
    # heuristic assumes height was derived from the font size, and that is false
    # whenever an author hardcoded a height -- Merge_Probe's table cells, written
    # with a fixed height of 40, were being misread as pixels and dragging the
    # whole file to a bogus "mixed" verdict.
    have_rtf = any(rtf_points(obj) for _p, kind, obj in iter_elements(content)
                   if kind == "textarea")

    for page_index, kind, obj in iter_elements(content):
        if kind != "textarea":
            continue
        rtf_pt = rtf_points(obj)
        if have_rtf and not rtf_pt:
            continue        # do not let a height guess override RTF evidence
        height = obj.get("height")
        for par in obj.get("text-blocks-container", []):
            para = par.get("paragraph", {})
            json_fs = para.get("font-size")
            if not json_fs:
                continue
            verdict, source = _classify(json_fs, rtf_pt, height)
            counts[verdict] += 1
            if verdict != "?":
                sources[source] += 1
                by_page.setdefault(page_index, set()).add(verdict)
            if verdict == "?" and rtf_pt:
                mismatches.append(
                    "page %d: textarea %s has JSON font-size %g but RTF says "
                    "%gpt -- neither points (%g) nor pixels (%g)"
                    % (page_index, obj.get("id"), json_fs, rtf_pt,
                       rtf_pt, round(rtf_pt * PT_TO_PX)))
            for item in para.get("text-list-container", []):
                run_fs = item.get("text", {}).get("font-size")
                if run_fs is not None and abs(run_fs - json_fs) > 0.01:
                    mismatches.append(
                        "page %d: textarea %s paragraph font-size %g != run "
                        "font-size %g" % (page_index, obj.get("id"),
                                          json_fs, run_fs))

    seen = {v for vs in by_page.values() for v in vs}
    if not seen:
        verdict = "unknown"
    elif seen == {"pt"}:
        verdict = "pt"
    elif seen == {"px"}:
        verdict = "px"
    else:
        verdict = "mixed"
    return {"verdict": verdict, "counts": counts, "sources": sources,
            "by_page": {p: sorted(v) for p, v in sorted(by_page.items())},
            "mismatches": mismatches}


def describe_font_size_units(content):
    """Human-readable lines for `inspect`."""
    info = font_size_units(content)
    v, c, s = info["verdict"], info["counts"], info["sources"]
    label = {
        "px": "PIXELS -- matches myViewBoard's own convention",
        "pt": "POINTS -- pre-2026-08-03 olf_dsl output; renders ~25% small on "
              "Android, which reads this number while Windows reads the RTF. "
              "Rebuild it.",
        "mixed": "MIXED -- some pages in points, some in pixels",
        "unknown": "could not be determined",
    }[v]
    out = ["font-size units: %s" % label,
           "  %d classified as px, %d as pt, %d undetermined "
           "(%d via RTF, %d via geometry)"
           % (c["px"], c["pt"], c["?"], s["rtf"], s["geometry"])]
    if s["geometry"] and not s["rtf"]:
        out.append("  no RTF in this file, so the verdict is inferred from "
                   "height/font-size ratios -- weaker evidence, and wrong if "
                   "the author hardcoded heights")
    if v == "mixed":
        out.append("  per page: " + ", ".join(
            "p%d=%s" % (p, "/".join(vs))
            for p, vs in info["by_page"].items()))
        out.append("  a save re-serialises only the pages it touches, so a "
                   "half-converted file is expected, not corrupt -- but the pt "
                   "pages will render small on Android")
    for m in info["mismatches"][:6]:
        out.append("  " + m)
    return out, info


# ---- mechanical element checks ---------------------------------------------
#
# These exist for `raw:` and for post-processed files. Every one of them is a
# failure mode myViewBoard accepts in silence, so nothing else will catch them.
# Demonstrated 2026-08-03: seven deliberately broken raw elements -- an invented
# type, a 2x measurement separator, an 8-digit shape colour, a 4-component
# matrix, a missing id, and off-canvas coordinates -- all built with zero errors
# and zero warnings.

#: Element types attested in files produced by ViewSonic software. `stroke` and
#: `text` come from real myViewBoard for Windows saves, `path` from olfparser
#: (their own pptx2olf). NOT included: `rectangle`, which appears only in output
#: from one of our own early "Python Generator" scripts and is not a real type.
KNOWN_ELEMENTS = {
    "textarea", "polygon", "ellipse", "polyline", "curve", "quadrant",
    "pseudo3Dshape", "AI-pen", "image", "table", "stroke", "text", "path",
    "flashcard", "widget-player",
    # in the native schema, no attested instance in our corpus
    "custom-element", "html-activity", "group", "video", "audio", "poll",
}

#: Measurement strings are split on U+300E repeated exactly THREE times. A 2x
#: separator makes the file fail to open on Android with error 9999 while Windows
#: tolerates it, so it is invisible unless you test on a panel.
_MSEP_CHAR = "『"
_MEASURE_KEYS = ("show-length-measurement", "show-angle-measurement")

_HEX6 = re.compile(r"^#[0-9A-Fa-f]{6}$")
_HEX8 = re.compile(r"^#[0-9A-Fa-f]{8}$")


def _check_matrix(value, where, errors):
    parts = str(value).split(",")
    if len(parts) != 9:
        errors.append(f"{where}: matrix must have 9 comma-separated components, "
                      f"got {len(parts)} ({value!r})")
        return
    for p in parts:
        try:
            float(p)
        except ValueError:
            errors.append(f"{where}: matrix component {p!r} is not a number")
            return


def _check_separators(obj, where, errors):
    for key in _MEASURE_KEYS:
        value = obj.get(key)
        if not isinstance(value, str) or _MSEP_CHAR not in value:
            continue
        for run in re.findall(_MSEP_CHAR + "+", value):
            if len(run) != 3:
                errors.append(
                    f"{where}: {key} uses a {len(run)}x U+300E separator; it "
                    f"must be exactly 3x. A wrong count opens fine on Windows "
                    f"but fails on Android with error 9999.")
                break


def _check_points(obj, where, errors):
    value = obj.get("points")
    if not isinstance(value, str) or not value.strip():
        return
    for token in value.split():
        bits = token.split(",")
        if len(bits) != 2:
            errors.append(f"{where}: points token {token!r} is not 'x,y'")
            return
        for b in bits:
            try:
                float(b)
            except ValueError:
                errors.append(f"{where}: points token {token!r} is not numeric")
                return


def check_element_mechanics(kind, obj, where):
    """Format-level checks that apply to any element. -> (errors, warnings)."""
    errors, warnings = [], []
    if not isinstance(obj, dict):
        return [f"{where}: element body must be an object"], warnings

    eid = obj.get("id")
    if not (isinstance(eid, str) and eid.strip()):
        errors.append(f"{where}: element has no usable 'id' "
                      f"(got {eid!r}) — id-less elements are invisible to the "
                      f"uniqueness check and produce a null additional ref")

    if "matrix" in obj:
        _check_matrix(obj["matrix"], where, errors)
    _check_separators(obj, where, errors)
    _check_points(obj, where, errors)

    # Shapes take 6-digit #RRGGBB; only text runs take 8-digit #AARRGGBB.
    if kind != "textarea":
        for key in ("fill", "stroke"):
            v = obj.get(key)
            if isinstance(v, str) and v.startswith("#") and not _HEX6.match(v):
                errors.append(
                    f"{where}: {key} must be 6-digit #RRGGBB on a {kind}, got "
                    f"{v!r}" + (" (8-digit #AARRGGBB is for text runs only)"
                                if _HEX8.match(v) else ""))

    if kind not in KNOWN_ELEMENTS:
        warnings.append(
            f"{where}: unrecognised element type {kind!r}. It survives in the "
            f"file and does not break links, but myViewBoard drops it the "
            f"moment that page is re-serialised — so it cannot survive editing.")
    elif kind == "custom-element":
        warnings.append(
            f"{where}: custom-element is in the schema but is discarded when its "
            f"page is re-serialised, so it cannot carry durable metadata.")

    return errors, warnings


def element_bounds_warning(kind, obj, where, canvas=None):
    """`canvas` defaults to 1920x1080 but should be the file's own root size —
    pptx2olf writes a 960x540 canvas, where hardcoded bounds would be wrong."""
    cw, ch = canvas or (W, H)
    box = None
    if kind in ("polygon", "polyline", "quadrant"):
        pts = [tuple(float(v) for v in p.split(","))
               for p in str(obj.get("points", "")).split() if "," in p]
        if pts:
            xs, ys = [p[0] for p in pts], [p[1] for p in pts]
            box = (min(xs), min(ys), max(xs), max(ys))
    elif "width" in obj and "height" in obj:
        try:
            x, y = float(obj.get("x", 0)), float(obj.get("y", 0))
            if kind == "ellipse" and "matrix" in obj:
                m = str(obj["matrix"]).split(",")
                if len(m) == 9:
                    x, y = float(m[2]), float(m[5])
            box = (x, y, x + float(obj["width"]), y + float(obj["height"]))
        except (TypeError, ValueError):
            box = None
    if box and (box[0] < 0 or box[1] < 0 or box[2] > cw or box[3] > ch):
        return (f"{where}: extends past the {cw:g}x{ch:g} canvas "
                f"(x={round(box[0])}, y={round(box[1])}, "
                f"to x={round(box[2])}, y={round(box[3])})")
    return None


def check_element_warnings(content):
    """Mechanical warnings for every element in a file (used by `inspect`)."""
    olf = content.get("olf", {})
    canvas = (olf.get("width") or W, olf.get("height") or H)
    warnings = []
    for page_index, kind, obj in iter_elements(content):
        where = f"page {page_index} {kind}"
        _errs, warns = check_element_mechanics(kind, obj, where)
        warnings.extend(warns)
        bound = element_bounds_warning(kind, obj, where, canvas)
        if bound:
            warnings.append(bound)
    return warnings


def _ta_bbox(obj):
    try:
        m = [float(v) for v in str(obj.get("matrix", "")).split(",")]
    except ValueError:
        m = []
    if len(m) == 9 and (abs(m[1]) > 1e-9 or abs(m[3]) > 1e-9):
        # rotated textarea: screen = (x,y) + P + R(l - P), pivot P = (-18,-18)
        x0, y0 = obj.get("x", 0), obj.get("y", 0)
        w, h = obj.get("width", 0), obj.get("height", 0)
        pts = []
        for lx, ly in ((0, 0), (w, 0), (0, h), (w, h)):
            dx, dy = lx + 18, ly + 18
            pts.append((x0 - 18 + m[0] * dx + m[1] * dy,
                        y0 - 18 + m[3] * dx + m[4] * dy))
        return (min(p[0] for p in pts), min(p[1] for p in pts),
                max(p[0] for p in pts), max(p[1] for p in pts))
    return (obj.get("x", 0), obj.get("y", 0),
            obj.get("x", 0) + obj.get("width", 0),
            obj.get("y", 0) + obj.get("height", 0))


def _ta_text(obj):
    try:
        return "".join(r["text"]["text"]
                       for p in obj["text-blocks-container"]
                       for r in p["paragraph"]["text-list-container"])
    except (KeyError, TypeError):
        return ""


def check_overlap(content):
    """Pairwise textarea bounding-box overlap per page -> warnings."""
    warnings = []
    by_page = {}
    for page_index, kind, obj in iter_elements(content):
        if kind == "textarea":
            by_page.setdefault(page_index, []).append(obj)
    for page_index, tas in by_page.items():
        for i in range(len(tas)):
            for j in range(i + 1, len(tas)):
                a, b = _ta_bbox(tas[i]), _ta_bbox(tas[j])
                # identical text = deliberate stacked copy (hard text-shadow)
                if _ta_text(tas[i]) and _ta_text(tas[i]) == _ta_text(tas[j]):
                    continue
                if a[0] < b[2] and b[0] < a[2] and a[1] < b[3] and b[1] < a[3]:
                    warnings.append(
                        f"page {page_index}: textareas overlap at "
                        f"({round(a[0])},{round(a[1])}) and "
                        f"({round(b[0])},{round(b[1])})")
    return warnings
