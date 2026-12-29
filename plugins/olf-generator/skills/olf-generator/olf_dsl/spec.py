"""Spec parsing, schema validation, and defaults resolution.

Returns a normalized spec dict, or raises SpecError with every problem
found (not just the first). Unknown keys are errors by design — myViewBoard
drops unknown JSON silently, so the DSL layer must not.
"""
import re

import yaml

from .font_metrics import KNOWN_FONTS as FONTS, SAFE_FONTS, BUNDLED_FONTS
ANCHORS = ("top-left", "top", "top-right", "left", "center", "right",
           "bottom-left", "bottom", "bottom-right")
ALIGNS = ("left", "center", "right", "justify")
BULLET_STYLES = ("circle", "square", "dash", "number")
COLOR6 = re.compile(r"^#[0-9A-Fa-f]{6}$")

ROLE_PRESETS = {
    #  role:     (size, bold, width or None=fit-to-text)
    "title":    (64, True, 1760),
    "heading":  (48, True, 1760),
    "body":     (34, False, 1500),
    "caption":  (24, False, 1200),
    "label":    (28, False, None),
}

#: Valid on every element type except `bullets` (which has no single primary
#: element to attach them to).
_ATTRS = {"animate", "link"}

_KEYS = {
    "root":    {"dsl", "meta", "defaults", "pages"},
    "meta":    {"title"},
    "defaults": {"font", "color"},
    "tpl_page": {"template", "params"},
    "el_page": {"elements", "background", "html_embed", "quiz"},
    "html_embed": {"html", "file", "at", "width", "height", "category",
                   "poster"},
    "web_widget": {"url", "at", "width", "height"},
    "text":    {"content", "role", "size", "font", "bold", "color", "align",
                "at", "width", "rotate", "tracking", "font_android", "subscript"} | _ATTRS,
    "bullets": {"items", "bullet", "size", "font", "color", "bullet_color",
                "at", "width", "gap"},
    "shape":   {"kind", "points", "at", "width", "height", "fill", "stroke",
                "stroke_width", "label", "label_size", "label_color",
                "label_bold", "radius", "corner_radius"} | _ATTRS,
    "table":   {"cells", "at", "rows", "columns", "merges", "size", "font",
                "bold", "color", "align", "stroke", "stroke_width",
                "cell_fill", "cell_fill_opacity"} | _ATTRS,
    "line":    {"from", "to", "points", "arrow", "dashed", "color",
                "width"} | _ATTRS,
    "curve":   {"from", "via", "to", "arrow", "color", "width"} | _ATTRS,
    "image":   {"src", "at", "width", "height"} | _ATTRS,
    "video":   {"url", "at", "width", "height"} | _ATTRS,
    "flashcard": {"question", "answer", "title", "explanation", "at", "width",
                  "height"},
    "raw":     {"element", "additional"} | _ATTRS,
    "path":    {"d", "sector", "area", "fill", "fill_opacity", "stroke",
                "stroke_width", "stroke_opacity"} | _ATTRS,
}
ELEMENT_TYPES = ("text", "bullets", "shape", "table", "line", "curve",
                 "image", "raw", "path", "video", "flashcard", "web_widget")

ANIM_TYPES = ("fade-in", "fade-out")
#: A STRING enum, not the float the official spec claims. See _check_animate.
ANIM_DURATIONS = ("0", "1", "2", "3")
LINK_KEYS = ("to_page", "url", "text", "tool")


class SpecError(Exception):
    def __init__(self, errors):
        self.errors = errors
        super().__init__("\n".join(errors))


def _check_keys(obj, allowed_key, where, errors):
    extra = set(obj) - _KEYS[allowed_key]
    if extra:
        errors.append(f"{where}: unknown key(s) {sorted(extra)} "
                      f"(allowed: {sorted(_KEYS[allowed_key])})")


def _check_color(value, where, errors):
    if value is not None and not (isinstance(value, str) and COLOR6.match(value)):
        errors.append(f"{where}: color must be '#RRGGBB', got {value!r}")


def _check_at(value, where, errors):
    if value is None:
        return
    if isinstance(value, str):
        if value not in ANCHORS:
            errors.append(f"{where}: 'at' anchor must be one of {ANCHORS}, "
                          f"got {value!r}")
    elif not (isinstance(value, (list, tuple)) and len(value) == 2
              and all(isinstance(v, (int, float)) for v in value)):
        errors.append(f"{where}: 'at' must be an anchor name or [x, y]")


def _check_point(value, where, errors, required=True):
    if value is None:
        if required:
            errors.append(f"{where}: missing required point")
        return
    if not (isinstance(value, (list, tuple)) and len(value) == 2
            and all(isinstance(v, (int, float)) for v in value)):
        errors.append(f"{where}: point must be [x, y]")


def _check_duration(value, where, errors):
    """Duration must be the STRING "0".."3".

    Measured 2026-07-30: the official spec documents `duration` as a float in
    0.1-60.0, but myViewBoard treats it as a 4-state string enum and silently
    rewrites a float to "0" on save. A bare YAML `1` parses as an int and would
    be written as a number, so it is rejected rather than coerced.
    """
    if isinstance(value, str) and value in ANIM_DURATIONS:
        return
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        errors.append(
            f"{where}: animate duration must be a quoted string, one of "
            f"{ANIM_DURATIONS} -- got the number {value!r}. myViewBoard stores "
            f'duration as a string enum ("0" instant, "1" slow, "2" medium, '
            f'"3" fast) and silently rewrites a number to "0".')
    else:
        errors.append(f"{where}: animate duration must be one of "
                      f"{ANIM_DURATIONS}, got {value!r}")


def _check_animate(value, where, errors):
    types = None
    if isinstance(value, str):
        types = [value]
    elif isinstance(value, list):
        types = value
    elif isinstance(value, dict):
        extra = set(value) - {"type", "duration", "toggle"}
        if extra:
            errors.append(f"{where} (animate): unknown key(s) {sorted(extra)} "
                          f"(allowed: ['duration', 'toggle', 'type'])")
        if "duration" in value:
            _check_duration(value["duration"], where, errors)
        if value.get("toggle"):
            if "type" in value:
                errors.append(f"{where}: animate cannot set both 'toggle' and "
                              f"'type' -- toggle means both fade-in and "
                              f"fade-out")
            types = []
        elif "type" not in value:
            errors.append(f"{where}: animate needs 'type' or 'toggle: true'")
            types = []
        else:
            types = [value["type"]]
    else:
        errors.append(f"{where}: animate must be a type name, a list of type "
                      f"names, or a mapping")
        return

    for t in types:
        if t not in ANIM_TYPES:
            errors.append(f"{where}: animate type must be one of {ANIM_TYPES}, "
                          f"got {t!r}")
    if len(types) > len(set(types)):
        errors.append(f"{where}: animate lists a type twice")


def _check_link(value, where, errors):
    if not isinstance(value, dict):
        errors.append(f"{where}: link must be a mapping, e.g. "
                      f"'link: {{to_page: 2}}'")
        return
    keys = [k for k in value if k in LINK_KEYS]
    extra = set(value) - set(LINK_KEYS)
    if extra:
        errors.append(f"{where} (link): unknown key(s) {sorted(extra)} "
                      f"(allowed: {sorted(LINK_KEYS)})")
    if len(keys) != 1:
        errors.append(f"{where}: link needs exactly one of "
                      f"{sorted(LINK_KEYS)}, got {sorted(keys)}")
        return
    if "to_page" in value:
        n = value["to_page"]
        if not isinstance(n, int) or isinstance(n, bool) or n < 1:
            errors.append(f"{where}: link to_page must be a 1-based page "
                          f"number, got {n!r}")


def _check_table(body, where, errors):
    cells = body.get("cells")
    if not (isinstance(cells, list) and cells
            and all(isinstance(row, list) and row for row in cells)):
        errors.append(f"{where}: table requires 'cells' as a non-empty list of "
                      f"non-empty rows")
        return
    n_rows = len(cells)
    n_cols = max(len(r) for r in cells)
    if len({len(r) for r in cells}) != 1:
        errors.append(f"{where}: every table row must have the same number of "
                      f"cells (got {sorted({len(r) for r in cells})})")

    for key, n in (("columns", n_cols), ("rows", n_rows)):
        v = body.get(key)
        if v is None or isinstance(v, (int, float)):
            continue
        if not isinstance(v, list):
            errors.append(f"{where}: table '{key}' must be a single length or "
                          f"a list of {n} lengths")
        elif len(v) != n:
            errors.append(f"{where}: table '{key}' has {len(v)} lengths but "
                          f"the table has {n}")

    # Merge geometry. myViewBoard neither validates nor repairs these -- a bad
    # span silently renders a half-erased border, so catch it here instead.
    covered = {}
    for i, m in enumerate(body.get("merges") or []):
        mw = f"{where} merges[{i}]"
        if not (isinstance(m, list) and len(m) == 4
                and all(isinstance(v, int) and not isinstance(v, bool)
                        for v in m)):
            errors.append(f"{mw}: must be [row, col, row_span, col_span] of "
                          f"integers, in plain cell counts")
            continue
        r, c, kr, kc = m
        if kr < 1 or kc < 1 or (kr == 1 and kc == 1):
            errors.append(f"{mw}: spans must be >= 1 and merge more than one "
                          f"cell, got {kr}x{kc}")
            continue
        if not (0 <= r and r + kr <= n_rows and 0 <= c and c + kc <= n_cols):
            errors.append(f"{mw}: block ({r},{c}) {kr}x{kc} falls outside the "
                          f"{n_rows}x{n_cols} table")
            continue
        for dr in range(kr):
            for dc in range(kc):
                key = (r + dr, c + dc)
                if key in covered:
                    errors.append(f"{mw}: cell {key} is already covered by "
                                  f"merges[{covered[key]}]")
                covered[key] = i


HTML_CATEGORIES = {"game": "Activity_HTML_GAME", "quiz": "Activity_HTML_QUIZ",
                   "phet": "Activity_HTML_PHET"}


def _check_html_embed(body, where, errors):
    """Page-level HTML activity layer (page.activity-layer.html-activity)."""
    if not isinstance(body, dict):
        errors.append(f"{where}: must be a mapping")
        return
    _check_keys(body, "html_embed", where, errors)
    has_html, has_file = bool(body.get("html")), bool(body.get("file"))
    if has_html == has_file:
        errors.append(f"{where}: give exactly one of 'html' (inline string) "
                      f"or 'file' (path to a self-contained .html)")
    if body.get("category", "game") not in HTML_CATEGORIES:
        errors.append(f"{where}: category must be one of "
                      f"{sorted(HTML_CATEGORIES)} (default game; 'quiz' shows "
                      f"an Android 'Start Question(s)' button)")
    for k in ("width", "height"):
        v = body.get(k)
        if v is not None and (isinstance(v, bool)
                              or not isinstance(v, (int, float)) or v <= 0):
            errors.append(f"{where}: '{k}' must be a positive number")
    at = body.get("at")
    if at is not None and not (isinstance(at, (list, tuple)) and len(at) == 2
                               and all(isinstance(v, (int, float))
                                       for v in at)):
        errors.append(f"{where}: 'at' must be [x, y]")


def _validate_element(el, where, errors):
    if not isinstance(el, dict) or len(el) != 1:
        errors.append(f"{where}: each element must be a single-key mapping "
                      f"like '- text: {{...}}'")
        return
    etype = next(iter(el))
    body = el[etype]
    if etype not in ELEMENT_TYPES:
        errors.append(f"{where}: unknown element type {etype!r} "
                      f"(valid: {ELEMENT_TYPES})")
        return
    if not isinstance(body, dict):
        errors.append(f"{where}: {etype} body must be a mapping")
        return
    _check_keys(body, etype, f"{where} ({etype})", errors)

    if "animate" in body:
        if etype == "bullets":
            errors.append(f"{where}: 'animate' is not supported on bullets -- "
                          f"it expands to a shape and a textarea per item with "
                          f"no single element to animate")
        else:
            _check_animate(body["animate"], where, errors)
    if "link" in body:
        if etype == "bullets":
            errors.append(f"{where}: 'link' is not supported on bullets")
        else:
            _check_link(body["link"], where, errors)

    if etype == "text":
        if not body.get("content"):
            errors.append(f"{where}: text requires 'content'")
        role = body.get("role", "body")
        if role not in ROLE_PRESETS:
            errors.append(f"{where}: unknown role {role!r} "
                          f"(valid: {sorted(ROLE_PRESETS)})")
        if body.get("align", "left") not in ALIGNS:
            errors.append(f"{where}: align must be one of {ALIGNS}")
        if body.get("font") is not None and body["font"] not in FONTS:
            errors.append(f"{where}: unknown font {body['font']!r}. "
                          f"Renders anywhere: {', '.join(SAFE_FONTS)}. "
                          f"Bundled with myViewBoard but renders only if "
                          f"separately installed in Windows: "
                          f"{', '.join(BUNDLED_FONTS)}")
        _check_color(body.get("color"), where, errors)
        _check_at(body.get("at"), where, errors)
        rot = body.get("rotate")
        if rot is not None and (isinstance(rot, bool)
                                or not isinstance(rot, (int, float))
                                or not -360 <= rot <= 360):
            errors.append(f"{where}: rotate must be a number of degrees "
                          f"(clockwise, -360..360)")
        fa = body.get("font_android")
        if fa is not None and not (isinstance(fa, str) and fa.strip()):
            errors.append(f"{where}: font_android must be a font family name")
        sub = body.get("subscript")
        if sub is not None and not (sub is True or (isinstance(sub, (int, float)) and not isinstance(sub, bool)
                                                      and 1 <= sub <= 3)):
            errors.append(f"{where}: subscript must be true or a size multiplier (1..3)")
        trk = body.get("tracking")
        if trk is not None and (isinstance(trk, bool)
                                or not isinstance(trk, (int, float))
                                or not -5 <= trk <= 30):
            errors.append(f"{where}: tracking must be extra letter-spacing "
                          f"in points (-5..30)")

    elif etype == "bullets":
        items = body.get("items")
        if not (isinstance(items, list) and items
                and all(isinstance(i, str) for i in items)):
            errors.append(f"{where}: bullets requires 'items' as a non-empty "
                          f"list of strings")
        if body.get("bullet", "circle") not in BULLET_STYLES:
            errors.append(f"{where}: bullet must be one of {BULLET_STYLES}")
        _check_color(body.get("color"), where, errors)
        _check_color(body.get("bullet_color"), where, errors)
        _check_at(body.get("at"), where, errors)

    elif etype == "shape":
        from . import shapes
        kind = body.get("kind")
        pts = body.get("points")
        if kind is None and pts is None:
            errors.append(f"{where}: shape requires 'kind' or 'points'")
        if kind is not None and pts is None:
            try:
                shapes.build_shape(kind, 0, 0, 100, 100, "#FFFFFF",
                                   "#000000", 1.0)
            except ValueError as exc:
                errors.append(f"{where}: {exc}")
        if pts is not None:
            if not (isinstance(pts, list) and len(pts) >= 3):
                errors.append(f"{where}: shape points needs >= 3 [x,y] pairs")
            else:
                for i, p in enumerate(pts):
                    _check_point(p, f"{where} points[{i}]", errors)
        _check_color(body.get("fill"), where, errors)
        _check_color(body.get("stroke"), where, errors)
        _check_color(body.get("label_color"), where, errors)
        _check_at(body.get("at"), where, errors)

    elif etype == "flashcard":
        for k in ("question", "answer"):
            if not isinstance(body.get(k), (str, int, float)) or not str(body[k]).strip():
                errors.append(f"{where}: flashcard needs a non-empty '{k}'")
        for k in ("title", "explanation"):
            if body.get(k) is not None and not isinstance(body[k], (str, int, float)):
                errors.append(f"{where}: flashcard '{k}' must be text")
        for k in ("width", "height"):
            v = body.get(k)
            if v is not None and (isinstance(v, bool) or not isinstance(v, (int, float)) or v <= 0):
                errors.append(f"{where}: flashcard '{k}' must be a positive number")
        _check_at(body.get("at"), where, errors)

    elif etype == "web_widget":
        url = str(body.get("url", ""))
        if not url.startswith(("https://", "http://")):
            errors.append(f"{where}: web_widget 'url' must be an http(s) URL")
        for k in ("width", "height"):
            try:
                if float(body.get(k)) <= 0:
                    raise ValueError
            except (TypeError, ValueError):
                errors.append(f"{where}: web_widget needs a positive '{k}'")
        _check_at(body.get("at"), where, errors)

    elif etype == "video":
        from .expand import youtube_id
        if not youtube_id(str(body.get("url", ""))):
            errors.append(f"{where}: video 'url' must be a YouTube link "
                          f"(watch?v=ID, youtu.be/ID or embed/ID)")
        for k in ("width", "height"):
            try:
                if float(body.get(k)) <= 0:
                    raise ValueError
            except (TypeError, ValueError):
                errors.append(f"{where}: video needs a positive '{k}'")
        _check_at(body.get("at"), where, errors)

    elif etype == "path":
        from . import paths
        given = [k for k in ("d", "sector", "area") if body.get(k) is not None]
        if len(given) != 1:
            errors.append(f"{where}: path needs exactly one of 'd', 'sector', "
                          f"'area'")
        if "d" in given:
            msg = paths.check_d(str(body["d"]))
            if msg:
                errors.append(f"{where}: {msg}")
        if "sector" in given:
            sc = body["sector"]
            need = ("at", "r", "start", "end")
            if not isinstance(sc, dict) or not all(k in sc for k in need):
                errors.append(f"{where}: sector needs {list(need)} "
                              f"(optional r_inner; angles clockwise from 12 o'clock)")
            else:
                _check_point(sc["at"], f"{where} sector.at", errors)
                if float(sc["r"]) <= float(sc.get("r_inner", 0)):
                    errors.append(f"{where}: sector r must be > r_inner")
        if "area" in given:
            ar = body["area"]
            if (not isinstance(ar, dict) or "points" not in ar
                    or "baseline" not in ar
                    or not isinstance(ar["points"], list)
                    or len(ar["points"]) < 2):
                errors.append(f"{where}: area needs 'points' (>= 2 [x,y]) and "
                              f"'baseline' (y)")
            else:
                for i, p in enumerate(ar["points"]):
                    _check_point(p, f"{where} area.points[{i}]", errors)
        _check_color(body.get("fill"), where, errors)
        _check_color(body.get("stroke"), where, errors)
        for k in ("fill_opacity", "stroke_opacity"):
            v = body.get(k)
            if v is not None and (isinstance(v, bool)
                                  or not isinstance(v, (int, float))
                                  or not 0 <= v <= 1):
                errors.append(f"{where}: {k} must be a number 0..1")

    elif etype == "table":
        _check_table(body, where, errors)
        if body.get("align", "center") not in ALIGNS:
            errors.append(f"{where}: align must be one of {ALIGNS}")
        if body.get("font") is not None and body["font"] not in FONTS:
            errors.append(f"{where}: unknown font {body['font']!r}. "
                          f"Renders anywhere: {', '.join(SAFE_FONTS)}")
        _check_color(body.get("color"), where, errors)
        _check_color(body.get("stroke"), where, errors)
        _check_color(body.get("cell_fill"), where, errors)
        _check_at(body.get("at"), where, errors)

    elif etype == "line":
        pts = body.get("points")
        if pts is not None:
            if not (isinstance(pts, list) and len(pts) >= 2):
                errors.append(f"{where}: line points needs >= 2 [x,y] pairs")
            else:
                for i, p in enumerate(pts):
                    _check_point(p, f"{where} points[{i}]", errors)
        else:
            _check_point(body.get("from"), f"{where} 'from'", errors)
            _check_point(body.get("to"), f"{where} 'to'", errors)
        if body.get("arrow", "none") not in ("none", "end", "both", "start"):
            errors.append(f"{where}: arrow must be none|start|end|both")
        _check_color(body.get("color"), where, errors)

    elif etype == "curve":
        for key in ("from", "via", "to"):
            _check_point(body.get(key), f"{where} '{key}'", errors)
        if body.get("arrow", "none") not in ("none", "end", "both", "start"):
            errors.append(f"{where}: arrow must be none|start|end|both")
        _check_color(body.get("color"), where, errors)

    elif etype == "image":
        if not body.get("src"):
            errors.append(f"{where}: image requires 'src'")
        _check_at(body.get("at"), where, errors)

    elif etype == "raw":
        elem = body.get("element")
        if not (isinstance(elem, dict) and len(elem) == 1):
            errors.append(f"{where}: raw requires 'element' as a single-key "
                          f"content.json object")
        else:
            # `raw:` bypasses every layout and schema decision the engine makes,
            # so the mechanical checks are the only thing standing between a
            # hand-written element and a file that opens wrong (or, with a 2x
            # measurement separator, does not open at all on Android).
            from . import validate
            kind = next(iter(elem))
            errors.extend(validate.check_element_mechanics(
                kind, elem[kind], f"{where} (raw {kind})")[0])
        addm = body.get("additional", "auto")
        if addm not in ("auto", "none") and not isinstance(addm, dict):
            errors.append(f"{where}: raw 'additional' must be auto|none|object")


def load_spec(text):
    """Parse + validate YAML text. Returns normalized spec dict."""
    errors = []
    try:
        doc = yaml.safe_load(text)
    except yaml.YAMLError as exc:
        raise SpecError([f"YAML parse error: {exc}"])
    if not isinstance(doc, dict):
        raise SpecError(["Spec must be a YAML mapping"])

    _check_keys(doc, "root", "root", errors)
    if doc.get("dsl") != 1:
        errors.append("Spec must declare 'dsl: 1'")

    meta = doc.get("meta") or {}
    if isinstance(meta, dict):
        _check_keys(meta, "meta", "meta", errors)
    else:
        errors.append("'meta' must be a mapping")
        meta = {}

    defaults = doc.get("defaults") or {}
    if isinstance(defaults, dict):
        _check_keys(defaults, "defaults", "defaults", errors)
        if defaults.get("font") is not None and defaults["font"] not in FONTS:
            errors.append(f"defaults.font: unknown font "
                          f"{defaults['font']!r}. Renders anywhere: "
                          f"{', '.join(SAFE_FONTS)}. Bundled but "
                          f"install-dependent: {', '.join(BUNDLED_FONTS)}")
        _check_color(defaults.get("color"), "defaults.color", errors)
    else:
        errors.append("'defaults' must be a mapping")
        defaults = {}

    pages = doc.get("pages")
    if not (isinstance(pages, list) and pages):
        errors.append("'pages' must be a non-empty list")
        raise SpecError(errors)

    from . import templates
    for pi, page in enumerate(pages, 1):
        where = f"page {pi}"
        if not isinstance(page, dict):
            errors.append(f"{where}: must be a mapping")
            continue
        if "template" in page:
            _check_keys(page, "tpl_page", where, errors)
            tpl_errors = templates.check(page.get("template"),
                                         page.get("params") or {}, where)
            errors.extend(tpl_errors)
        elif "elements" in page:
            _check_keys(page, "el_page", where, errors)
            _check_color(page.get("background"), f"{where} background", errors)
            if page.get("html_embed") is not None:
                _check_html_embed(page["html_embed"], f"{where} html_embed",
                                  errors)
            if page.get("quiz") is not None:
                from . import quiz as _quiz
                if page.get("html_embed") is not None:
                    errors.append(f"{where}: 'quiz' and 'html_embed' both use "
                                  f"the page's one activity layer; pick one")
                _quiz.check(page["quiz"], f"{where} quiz", errors)
            els = page.get("elements")
            if not isinstance(els, list):
                errors.append(f"{where}: 'elements' must be a list")
                continue
            for ei, el in enumerate(els, 1):
                _validate_element(el, f"{where} element {ei}", errors)
        else:
            errors.append(f"{where}: needs either 'template' or 'elements'")

    if errors:
        raise SpecError(errors)

    return {
        "title": meta.get("title", "Generated OLF"),
        "defaults": {"font": defaults.get("font", "Segoe UI"),
                     "color": defaults.get("color", "#1A1A2E")},
        "pages": pages,
    }
