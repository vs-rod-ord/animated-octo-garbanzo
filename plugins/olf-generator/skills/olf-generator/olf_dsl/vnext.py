"""vnext (OLFX) dialect writer: legacy-dialect content -> myViewBoard-for-Mac shape.

STATUS (2026-10-20): generated files confirmed to open + re-save on Mac. OLFX is not public. Only myViewBoard for macOS can open and
save it; Windows and Android do not list .olfx files in their file pickers at all.
So an .olfx from this module is a Mac-only test artefact until further notice.

The target shape was derived from three real Mac saves -- macOS.olf, first_test.olf
(both created natively on Mac) and studio.olfx (our own legacy-dialect build,
re-saved by Mac; see MD/OLFX_vnext_findings.md). It is NOT derived from the
olfparser contract (docs/olf-vnext/contract.md), which we have not seen, so
anything the three files do not show is deliberately refused, not guessed.

What is mapped (all observed in a real Mac save):
  root        schema-version "1.1.0", integer width/height, no `groups`
  page        no matrix, `tools: []`, space-separated viewbox
  background  flat {fill:#AARRGGBB, id, type:"color"}, opacity folded into alpha
  textarea    x/y/width/height, rotation-angle, JSON runs only (no RTF by default)
  polygon     points + fill/stroke (#AARRGGBB) + stroke-width, no x/y/w/h/matrix
  ellipse     x/y/width/height (geometric box), angle-start/end, is-pie
  polyline    lines/arrows/dashes (legacy `polyline`); shape read off a Mac upgrade
              of a legacy file + native Mac lines (round 3). 3 points = elbow,
              4+ points = a `path` with mvb-line-kind elbow, as Mac did.
  curve       legacy `curve` -> a vnext `path` with quadratic data "M s Q c e" plus
              start-point/second-point/end-point (absolute), read off a Mac upgrade
              (round 4). Mac's OWN arc tool is a different thing (3-pt polyline,
              mvb-line-kind "arc"); that form is not generated.
  image       {id, x, y, width, height, mime-type, source, rotation-angle}; media
              bytes are carried through unchanged (Mac keeps images/<name> as is).
  path        (confirmed on Mac 2026-10-20) id, data, fill, stroke, stroke-width, rotation-angle,
              is-show-incircle/outcircle [+ points]; modelled on the one path Mac
              itself wrote (a 6-point polygon it upgraded). See examples/vnext.
  additional  {id, ref, is-locked, is-moveable-locked, is-replicate}, one per element

Everything else (table, quadrant, pseudo3D, video,
animations, links, rotated or scaled elements) raises VNextError. The DSL's rule is
"fail fast, never silently drop"; a wrong guess here would look like a Mac bug.
"""
import uuid

SCHEMA_VERSION = "1.1.0"
MAPPED_TYPES = ("textarea", "polygon", "ellipse", "path", "polyline", "curve", "image", "table", "quadrant", "pseudo3Dshape",
                "widget-player")

_ADD_KEYS = ("id", "ref", "is-locked", "is-moveable-locked", "is-replicate")
_ADD_DROP = ("flip",)          # Mac dropped it on re-save (studio.olfx)

_RUN_KEEP = ("baseline-align", "fill", "font-family", "font-size", "font-style",
             "font-weight", "id", "text", "text-decoration")
_RUN_DROP = ("fill-opacity", "font-stretch", "background")
_PARA_KEEP = ("id", "text-align", "text-list-container")
_PARA_DROP = ("font-size",)
_TA_KEEP = ("id", "x", "y", "width", "height", "text-blocks-container")
_TA_DROP = ("matrix", "custom-data", "custom-data-tag")


class VNextError(ValueError):
    """Content cannot be expressed in the observed vnext shape."""


def _uid():
    return str(uuid.uuid4())


# ---- colour ---------------------------------------------------------------

def _argb(color, opacity=1.0):
    """'#RRGGBB' or '#AARRGGBB' + opacity -> '#AARRGGBB' (opacity folded in)."""
    c = color.lstrip("#").upper()
    if len(c) == 6:
        a = 255
    elif len(c) == 8:
        a, c = int(c[:2], 16), c[2:]
    else:
        raise VNextError(f"unsupported colour {color!r}")
    a = max(0, min(255, round(a * float(opacity))))
    return "#%02X%s" % (a, c)


# ---- matrix ---------------------------------------------------------------

def _matrix(m):
    """'a,b,tx,c,d,ty,0,0,1' -> (a, b, tx, c, d, ty)."""
    v = [float(s) for s in (m or "1,0,0,0,1,0,0,0,1").split(",")]
    return v[0], v[1], v[2], v[3], v[4], v[5]


def _is_identity_linear(a, b, c, d):
    return all(abs(x - y) < 1e-9 for x, y in ((a, 1), (b, 0), (c, 0), (d, 1)))


def _num(v):
    """Whole floats -> int, as Mac writes them; others rounded to 4 dp."""
    v = float(v)
    return int(v) if abs(v - round(v)) < 1e-9 else round(v, 4)


# ---- element mappers ------------------------------------------------------

def _text_of(ta):
    return "".join(r["text"]["text"]
                   for blk in ta["text-blocks-container"]
                   for r in blk["paragraph"]["text-list-container"] if "text" in r)


def _map_textarea(ta, where, keep_rtf, notes):
    a, b, tx, c, d, ty = _matrix(ta.get("matrix"))
    angle = 0.0
    shift = (0.0, 0.0)
    if not _is_identity_linear(a, b, c, d) or tx or ty:
        # Rotated textarea. vnext = UNROTATED box x/y/width/height + rotation-angle
        # (degrees clockwise, about the box centre; Mac upgrade of probe_rotation_legacy,
        # 2026-10-20). Legacy rotates about a pivot 18px up-left of the box corner and
        # moves x,y so the unrotated box centre stays put (DSL_SPEC 4.1, Windows-confirmed),
        # so recover that centre and write the box around it. (Mac's OWN reading of the
        # legacy matrix ignores the pivot and lands (R-I)p = up to 36px away.)
        import math
        if tx or ty or abs(a * d - b * c - 1) > 1e-3 or abs(a - d) > 1e-3 or abs(b + c) > 1e-3:
            raise VNextError(f"{where}: textarea matrix is not a pure rotation")
        angle = math.degrees(math.atan2(c, a))
        w, h = float(ta["width"]), float(ta["height"])
        px = py = -18.0
        dx, dy = w / 2 - px, h / 2 - py
        cx = float(ta["x"]) + px + a * dx + b * dy
        cy = float(ta["y"]) + py + c * dx + d * dy
        shift = (cx - w / 2, cy - h / 2)
    extra = set(ta) - set(_TA_KEEP) - set(_TA_DROP) - {"rotation-angle"}
    if extra:
        notes.add(f"textarea keys dropped: {sorted(extra)}")
    out = {k: ta[k] for k in _TA_KEEP if k != "text-blocks-container"}
    if angle:
        out["x"], out["y"] = round(shift[0], 4), round(shift[1], 4)
    for k in ("x", "y", "width", "height"):
        out[k] = _num(out[k])
    out["rotation-angle"] = _num(round(angle, 6))
    if keep_rtf:
        for k in ("custom-data", "custom-data-tag"):
            if k in ta:
                out[k] = ta[k]
    blocks = []
    for blk in ta["text-blocks-container"]:
        para = blk["paragraph"]
        pextra = set(para) - set(_PARA_KEEP) - set(_PARA_DROP)
        if pextra:
            notes.add(f"paragraph keys dropped: {sorted(pextra)}")
        runs = []
        for r in para["text-list-container"]:
            t = r["text"]
            rextra = set(t) - set(_RUN_KEEP) - set(_RUN_DROP)
            if rextra:
                notes.add(f"run keys dropped: {sorted(rextra)}")
            nt = {k: t[k] for k in _RUN_KEEP if k in t}
            nt["fill"] = _argb(t["fill"], t.get("fill-opacity", 1.0))
            nt["background"] = "#00FFFFFF"
            nt["font-size"] = _num(t["font-size"])
            runs.append({"text": nt})
        blocks.append({"paragraph": {
            "id": para["id"], "text-align": para.get("text-align", "left"),
            "text-list-container": runs}})
    out["text-blocks-container"] = blocks
    return {"textarea": out}


def _map_polygon(p, where, notes):
    a, b, tx, c, d, ty = _matrix(p.get("matrix"))
    pts = []
    for pair in p["points"].split():
        x, y = (float(s) for s in pair.split(","))
        pts.append((a * x + b * y + tx, c * x + d * y + ty))
    out = {
        "id": p["id"],
        "points": " ".join(f"{round(x, 3)},{round(y, 3)}" for x, y in pts),
        "rotation-angle": 0,
        "stroke": _argb(p["stroke"], p.get("stroke-opacity", 1.0)),
        "stroke-width": _num(p.get("stroke-width", 0)),
        "is-show-incircle": bool(p.get("is-show-incircle", False)),
        "is-show-outcircle": bool(p.get("is-show-outcircle", False)),
    }
    if p.get("fill"):
        out["fill"] = _argb(p["fill"], p.get("fill-opacity", 1.0))
    return {"polygon": out}


def _map_ellipse(e, where, notes):
    a, b, tx, c, d, ty = _matrix(e.get("matrix"))
    if not _is_identity_linear(a, b, c, d):
        raise VNextError(f"{where}: rotated/scaled ellipse is unobserved in vnext")
    sw = float(e.get("stroke-width", 0))
    rx = float(e["rx"]) if "rx" in e else (float(e["width"]) - sw) / 2
    ry = float(e["ry"]) if "ry" in e else (float(e["height"]) - sw) / 2
    # x/y/width/height = geometric box, stroke centred on the edge (confirmed on
    # Mac 2026-10-20: unchanged on re-save, stroke-10 circle draws 10 units larger)
    return {"ellipse": {
        "id": e["id"],
        "x": _num(float(e.get("x", 0)) + tx), "y": _num(float(e.get("y", 0)) + ty),
        "width": _num(2 * rx), "height": _num(2 * ry),
        "angle-start": _num(e.get("angle-start", 0)),
        "angle-end": _num(e.get("angle-end", 359.9)),
        "is-pie": bool(e.get("is-pie", False)),
        "rotation-angle": 0,
        "fill": _argb(e["fill"], e.get("fill-opacity", 1.0)),
        "stroke": _argb(e["stroke"], e.get("stroke-opacity", 1.0)),
        "stroke-width": _num(sw),
    }}


_D_TOKEN = None
_ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "Z": 0, "A": 7}


def _fmt(v):
    return ("%.3f" % v).rstrip("0").rstrip(".")


def _arc_to_cubics(x0, y0, rx, ry, phi_deg, large, sweep, x1, y1):
    """SVG endpoint arc -> list of cubic segments [(c1, c2, end), ...]
    (W3C SVG 1.1 implementation notes F.6.5/F.6.6)."""
    import math
    if (x0, y0) == (x1, y1):
        return []
    rx, ry = abs(rx), abs(ry)
    if rx == 0 or ry == 0:
        return [((x0, y0), (x1, y1), (x1, y1))]          # straight line
    phi = math.radians(phi_deg)
    cp, sp = math.cos(phi), math.sin(phi)
    dx, dy = (x0 - x1) / 2, (y0 - y1) / 2
    x1p, y1p = cp * dx + sp * dy, -sp * dx + cp * dy
    lam = x1p ** 2 / rx ** 2 + y1p ** 2 / ry ** 2
    if lam > 1:
        rx, ry = rx * math.sqrt(lam), ry * math.sqrt(lam)
    num = rx ** 2 * ry ** 2 - rx ** 2 * y1p ** 2 - ry ** 2 * x1p ** 2
    den = rx ** 2 * y1p ** 2 + ry ** 2 * x1p ** 2
    co = math.sqrt(max(0.0, num / den)) * (-1 if large == sweep else 1)
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx = cp * cxp - sp * cyp + (x0 + x1) / 2
    cy = sp * cxp + cp * cyp + (y0 + y1) / 2

    def ang(ux, uy, vx, vy):
        a = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        return a
    th1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dth = ang((x1p - cxp) / rx, (y1p - cyp) / ry, (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not sweep and dth > 0:
        dth -= 2 * math.pi
    elif sweep and dth < 0:
        dth += 2 * math.pi
    n = max(1, math.ceil(abs(dth) / (math.pi / 2) - 1e-9))
    step = dth / n
    k = 4 / 3 * math.tan(step / 4)
    out = []
    t = th1

    def pt(t):
        return (cx + rx * math.cos(t) * cp - ry * math.sin(t) * sp,
                cy + rx * math.cos(t) * sp + ry * math.sin(t) * cp)

    def dv(t):
        return (-rx * math.sin(t) * cp - ry * math.cos(t) * sp,
                -rx * math.sin(t) * sp + ry * math.cos(t) * cp)
    for _ in range(n):
        p0, p3 = pt(t), pt(t + step)
        d0, d3 = dv(t), dv(t + step)
        c1 = (p0[0] + k * d0[0], p0[1] + k * d0[1])
        c2 = (p3[0] - k * d3[0], p3[1] - k * d3[1])
        out.append((c1, c2, p3))
        t += step
    out[-1] = (out[-1][0], out[-1][1], (x1, y1))          # land exactly
    return out


def _norm_d(d):
    """Path data -> the serialisation Mac wrote ('M1590 420 L1685.26 455 ... Z':
    command glued to its first number, numbers space-separated, no commas).

    Only commands a Mac save has been seen to keep verbatim are written (M L C Z).
    Mac FLATTENS `A` into ~16 short L segments (t4 test, 2026-10-20), so arcs are
    converted to cubic Beziers here, and H/V become L. Absolute commands only
    (the engine's own check_d enforces that)."""
    import re
    global _D_TOKEN
    if _D_TOKEN is None:
        _D_TOKEN = re.compile(r"[A-Za-z]|-?\d*\.?\d+(?:[eE]-?\d+)?")
    toks = _D_TOKEN.findall(d)
    segs, i, cur, start = [], 0, (0.0, 0.0), (0.0, 0.0)
    while i < len(toks):
        c = toks[i]
        if not c.isalpha() or c not in _ARGS:
            raise VNextError(f"path data: unsupported command {c!r}")
        i += 1
        n = _ARGS[c]
        first = True
        while True:
            args = [float(t) for t in toks[i:i + n]] if n else []
            if n and (len(args) < n or any(t.isalpha() for t in toks[i:i + n])):
                raise VNextError(f"path data: {c} needs {n} numbers")
            i += n
            if c == "M":
                cmd = "M" if first else "L"
                segs.append((cmd, args)); cur = (args[0], args[1])
                if first:
                    start = cur
            elif c == "L":
                segs.append(("L", args)); cur = (args[0], args[1])
            elif c == "H":
                segs.append(("L", [args[0], cur[1]])); cur = (args[0], cur[1])
            elif c == "V":
                segs.append(("L", [cur[0], args[0]])); cur = (cur[0], args[0])
            elif c == "C":
                segs.append(("C", args)); cur = (args[4], args[5])
            elif c == "Z":
                segs.append(("Z", [])); cur = start
            elif c == "A":
                rx, ry, rot, large, sweep, x, y = args
                cubics = _arc_to_cubics(cur[0], cur[1], rx, ry, rot,
                                        bool(large), bool(sweep), x, y)
                if not cubics:
                    pass                       # zero-length arc: omitted, as in SVG
                for c1, c2, e in cubics:
                    if c1 == (cur[0], cur[1]) and c2 == e:      # degenerate -> line
                        segs.append(("L", [e[0], e[1]]))
                    else:
                        segs.append(("C", [c1[0], c1[1], c2[0], c2[1], e[0], e[1]]))
                cur = (x, y)
            first = False
            if not n or i >= len(toks) or toks[i].isalpha():
                break
    return " ".join(cmd + " ".join(_fmt(v) for v in a) for cmd, a in segs)


def _d_points(d):
    """'x,y x,y ...' for data that is ONE closed M/L/Z subpath, else None."""
    import re
    toks = re.findall(r"[A-Za-z]|-?\d*\.?\d+(?:[eE]-?\d+)?", d)
    cmds = [t for t in toks if t.isalpha()]
    if not cmds or cmds[0] != "M" or cmds.count("M") != 1 \
            or any(c not in "MLZ" for c in cmds):
        return None
    nums = [float(t) for t in toks if not t.isalpha()]
    pts = list(zip(nums[0::2], nums[1::2]))
    return " ".join(f"{round(x, 3)},{round(y, 3)}" for x, y in pts)


def _map_path(p, where, path_points, notes):
    a, b, tx, c, d_, ty = _matrix(p.get("matrix"))
    if not _is_identity_linear(a, b, c, d_) or tx or ty or p.get("x") or p.get("y"):
        raise VNextError(f"{where}: path with a non-identity matrix/offset")
    sw = float(p.get("stroke-width", 0))
    out = {
        "id": p["id"],
        "data": _norm_d(p["data"]),
        "fill": _argb(p["fill"], p.get("fill-opacity", 1.0)),
        "stroke": _argb(p["stroke"], p.get("stroke-opacity", 1.0 if sw else 0.0)),
        "stroke-width": _num(sw),
        "rotation-angle": 0,
        "is-show-incircle": False,
        "is-show-outcircle": False,
    }
    if path_points:
        pts = _d_points(p["data"])
        if pts is None:
            notes.add("path `points` skipped for data that is not a single "
                      "closed M/L/Z subpath")
        else:
            out["points"] = pts
    return {"path": out}


_PL_DROP = ("x", "y", "width", "height", "matrix", "show-length-measurement",
            "stroke-opacity", "stroke-dasharray")


def _map_polyline(p, where, notes):
    """Legacy `polyline` -> vnext, following what Mac wrote for the same input
    (probe_lines_legacy.olf -> .olfx, 2026-10-20) and for its own line tool."""
    a, b, tx, c, d_, ty = _matrix(p.get("matrix"))
    if not _is_identity_linear(a, b, c, d_) or tx or ty:
        raise VNextError(f"{where}: line with a non-identity matrix")
    known = set(_PL_DROP) | {"id", "points", "stroke", "stroke-width",
                             "lineshape-start", "lineshape-end", "stroke-linecap"}
    if set(p) - known:
        notes.add(f"polyline keys dropped: {sorted(set(p) - known)}")
    for k in ("lineshape-start", "lineshape-end"):
        if p.get(k, "normal") not in ("normal", "arrow"):
            raise VNextError(f"{where}: {k}={p[k]!r} unobserved in vnext "
                             f"(only normal|arrow)")
    if p.get("stroke-linecap", "round") != "round":
        raise VNextError(f"{where}: stroke-linecap={p['stroke-linecap']!r} unobserved")
    pts = [tuple(float(v) for v in pair.split(",")) for pair in p["points"].split()]
    sw = float(p.get("stroke-width", 4))
    out = {
        "id": p["id"],
        "lineshape-end": p.get("lineshape-end", "normal"),
        "lineshape-start": p.get("lineshape-start", "normal"),
        # Mac re-writes line points as floats ("520.0,150.0"); match it
        "points": " ".join(f"{round(x, 4)!r},{round(y, 4)!r}" for x, y in pts),
        "rotation-angle": 0,
        "stroke": _argb(p["stroke"], p.get("stroke-opacity", 1.0)),
        "stroke-linecap": "round",
        "stroke-width": _num(sw),
    }
    if p.get("stroke-dasharray"):
        out["is-dashed"] = True
        notes.add("dashed lines: only `is-dashed: true` exists in vnext; the custom "
                  "dash pattern is replaced by Mac's default")
    kind = "polyline"
    if len(pts) >= 3:
        out["mvb-line-kind"] = "elbow"
        out["measurement"] = {"show": False}
    if len(pts) >= 4:
        kind = "path"
        out["data"] = "M" + _fmt(pts[0][0]) + " " + _fmt(pts[0][1]) + " " + \
            " ".join("L" + _fmt(x) + " " + _fmt(y) for x, y in pts[1:])
        if len(pts) == 4:
            notes.add("4-point line written as a `path` like the observed 5-point "
                      "one; the 4-point case itself is unobserved")
    return {kind: out}


def _map_curve(c, where, notes, curve_form="path"):
    """Legacy `curve` (start/second/end point relative to x,y) -> vnext `path`
    with a quadratic `Q` data string, exactly what Mac wrote when it upgraded
    probe_curves_legacy.olf (2026-10-20). `second-point` stays the Q control point."""
    a, b, tx, cc, d_, ty = _matrix(c.get("matrix"))
    if not _is_identity_linear(a, b, cc, d_) or tx or ty:
        raise VNextError(f"{where}: curve with a non-identity matrix")
    for k in ("stroke-linecap-start", "stroke-linecap-end"):
        if c.get(k, "round") not in ("round", "arrow"):
            raise VNextError(f"{where}: {k}={c[k]!r} unobserved (round|arrow)")
    arrows = "arrow" in (c.get("stroke-linecap-start"), c.get("stroke-linecap-end"))
    if curve_form == "arc" or (curve_form == "auto" and arrows):
        return _map_curve_arc(c, where, notes)
    if arrows:
        notes.add("curve arrowheads are NOT drawn when a curve is written as a "
                  "`path` (confirmed on Mac); use --curve-form arc or auto")
    x0, y0 = float(c.get("x", 0)), float(c.get("y", 0))

    def pt(key):
        rx, ry = (float(v) for v in c[key].split(","))
        return rx + x0, ry + y0
    (sx, sy), (qx, qy), (ex, ey) = pt("start-point"), pt("second-point"), pt("end-point")
    f = _fmt
    return {"path": {
        "id": c["id"],
        "data": f"M{f(sx)} {f(sy)} Q{f(qx)} {f(qy)} {f(ex)} {f(ey)}",
        "end-point": f"{f(ex)},{f(ey)}",
        "rotation-angle": 0,
        "second-point": f"{f(qx)},{f(qy)}",
        "start-point": f"{f(sx)},{f(sy)}",
        "stroke": _argb(c["stroke"], c.get("stroke-opacity", 1.0)),
        "stroke-linecap-end": c.get("stroke-linecap-end", "round"),
        "stroke-linecap-start": c.get("stroke-linecap-start", "round"),
        "stroke-width": _num(c.get("stroke-width", 6)),
    }}


def _map_image(im, where, notes):
    """Legacy `image` -> vnext (Mac upgrade of probe_images_legacy.olf, 2026-10-20):
    matrix dropped, rotation-angle added, whole numbers as ints, media untouched."""
    a, b, tx, c, d_, ty = _matrix(im.get("matrix"))
    if not _is_identity_linear(a, b, c, d_) or tx or ty:
        raise VNextError(f"{where}: image with a non-identity matrix")
    if im.get("mime-type") not in ("image/png", "image/jpeg"):
        raise VNextError(f"{where}: image mime-type {im.get('mime-type')!r} "
                         f"unobserved in vnext (png/jpeg only)")
    extra = set(im) - {"id", "x", "y", "width", "height", "mime-type", "source",
                       "matrix"}
    if extra:
        notes.add(f"image keys dropped: {sorted(extra)}")
    return {"image": {
        "id": im["id"], "x": _num(im["x"]), "y": _num(im["y"]),
        "width": _num(im["width"]), "height": _num(im["height"]),
        "mime-type": im["mime-type"], "source": im["source"],
        "rotation-angle": 0}}


def _map_curve_arc(c, where, notes):
    """Mac's OWN curve form: a 3-point `polyline`, mvb-line-kind "arc", arrowheads
    via lineshape-start/end (nativeLines.olfx). MEASURED (t8, 2026-10-20): the
    middle point is the quadratic CONTROL point, not a point on the curve -- the
    curve's apex sat at (start_y + control_y)/2, exactly as with the `path` Q form
    -- so the legacy control point is written unchanged."""
    x0, y0 = float(c.get("x", 0)), float(c.get("y", 0))

    def pt(key):
        rx, ry = (float(v) for v in c[key].split(","))
        return rx + x0, ry + y0
    s, q, e = pt("start-point"), pt("second-point"), pt("end-point")
    out = {
        "id": c["id"],
        "mvb-line-kind": "arc",
        "points": " ".join(f"{round(x, 4)!r},{round(y, 4)!r}" for x, y in (s, q, e)),
        "rotation-angle": 0,
        "stroke": _argb(c["stroke"], c.get("stroke-opacity", 1.0)),
        "stroke-width": _num(c.get("stroke-width", 6)),
    }
    if c.get("stroke-linecap-start") == "arrow":
        out["lineshape-start"] = "arrow"
    if c.get("stroke-linecap-end") == "arrow":
        out["lineshape-end"] = "arrow"
    return {"polyline": out}


def _map_table(t, where, notes):
    """Legacy `table` -> vnext, shape read from Mac's own table tool (nativeTable.olfx,
    2026-10-20). Differences from legacy: x/y/width/height on the element (matrix
    dropped), stroke #AARRGGBB, cell backgrounds #AARRGGBB (opacity folded in), and
    ALL THREE containers use ONE dense row-major index space with spans as CELL COUNTS:
      cell-content: cell (r,c) at (r,c), swallowed cells omitted
      merge-cell:   one entry per cell, row-major; anchor = start-from "col,row" with the
                    real rows/cols span; swallowed = anchor's start-from with 1x1;
                    plain = "-1,-1" 1x1
    Width/height = sum(lengths) + count*stroke-width (Mac's formula; legacy builder uses
    count+1). Min-length arrays: 30.0 each (Mac's value for empty cells; it recomputes
    from content). CONFIRMED 2026-10-20 (t10 re-save identical; matches Mac's upgrade of the legacy probe
    apart from row-major cell-background order, now sorted, and min-lengths, which Mac recomputes) until the Mac opens it."""
    a, b, tx, c, d_, ty = _matrix(t.get("matrix"))
    if not _is_identity_linear(a, b, c, d_):
        raise VNextError(f"{where}: table with a non-identity matrix")
    rows, cols = int(t["rows"]), int(t["columns"])
    sw = float(t.get("stroke-width", 3))
    clen = [float(v) for v in t["column-lengths-array"].split()]
    rlen = [float(v) for v in t["row-lengths-array"].split()]
    # legacy merges: even index space, column-major, one entry per dense cell
    mc = [m["merge-cell"] for m in t.get("merge-cell-container", [])]
    if len(mc) != rows * cols:
        raise VNextError(f"{where}: {len(mc)} merge entries for a {rows}x{cols} table")
    merge = {}                                    # (r,c) -> (start col,row, rows, cols)
    swallowed = set()
    for i, m in enumerate(mc):
        c_, r_ = divmod(i, rows)                  # column-major dense index
        sc, sr = (int(v) for v in m["start-from"].split(","))
        if sc < 0:
            merge[(r_, c_)] = (-1, -1, 1, 1)
            continue
        ac, ar = sc // 2, sr // 2
        if (ar, ac) == (r_, c_):
            merge[(r_, c_)] = (ac, ar, (m["merge-cell-rows"] + 1) // 2,
                               (m["merge-cell-columns"] + 1) // 2)
        else:
            merge[(r_, c_)] = (ac, ar, 1, 1)
            swallowed.add((r_, c_))
    merge_out = [{"merge-cell": {
        "id": _uid(), "merge-cell-columns": merge[(r, c)][3],
        "merge-cell-rows": merge[(r, c)][2],
        "start-from": f"{merge[(r, c)][0]},{merge[(r, c)][1]}"}}
        for r in range(rows) for c in range(cols)]
    content = []
    for cc in t.get("cell-content-container", []):
        cc = cc["cell-content"]
        r_, c_ = cc["cell-row"] // 2, cc["cell-column"] // 2
        if (r_, c_) in swallowed:
            notes.add("text in a merged-over table cell dropped")
            continue
        content.append({"cell-content": {"cell-column": c_, "cell-row": r_,
                                         "id": cc["id"], "ref": cc["ref"]}})
    bgs = []
    for cb in t.get("cell-background-container", []):
        cb = cb["cell-background"]
        bgs.append({"cell-background": {
            "background": _argb(cb["background"], cb.get("background-opacity", 1.0)),
            "cell-column": cb["cell-column"], "cell-row": cb["cell-row"],
            "id": cb["id"]}})
    bgs.sort(key=lambda b: (b["cell-background"]["cell-row"],
                            b["cell-background"]["cell-column"]))   # Mac: row-major
    return {"table": {
        "cell-background-container": bgs,
        "cell-content-container": content,
        "column-lengths-array": " ".join(f"{v:.1f}" for v in clen),
        "column-min-lengths-array": " ".join("30.0" for _ in clen),
        "columns": cols,
        "height": _num(sum(rlen) + rows * sw),
        "id": t["id"],
        "merge-cell-container": merge_out,
        "rotation-angle": 0,
        "row-lengths-array": " ".join(f"{v:.1f}" for v in rlen),
        "row-min-lengths-array": " ".join("30.0" for _ in rlen),
        "rows": rows,
        "stroke": _argb(t["stroke"], t.get("stroke-opacity", 1.0)),
        "stroke-width": _num(sw),
        "width": _num(sum(clen) + cols * sw),
        "x": _num(float(t.get("x", 0)) + tx), "y": _num(float(t.get("y", 0)) + ty),
    }}


def _map_quadrant(q, where, notes):
    """Legacy `quadrant` -> vnext `path` (Mac upgrade of probe_p10_quadrant, 2026-10-20):
    the quadrant element does not exist in vnext; it becomes a 12-point outline path
    (outer rect + the two mid lines), fill alpha from fill-opacity (the DSL's quadrant is
    unfilled, so #00RRGGBB), no x/y/width/height."""
    a, b, tx, c, d_, ty = _matrix(q.get("matrix"))
    if not _is_identity_linear(a, b, c, d_) or tx or ty:
        raise VNextError(f"{where}: quadrant with a non-identity matrix")
    pts = [tuple(float(v) for v in t.split(",")) for t in q["points"].split()]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    xm, ym = (x0 + x1) / 2, (y0 + y1) / 2
    ring = [(x1, y0), (x1, y1), (x0, y1), (x0, y0), (x1, y0), (x1, ym),
            (xm, ym), (xm, y1), (x0, y1), (x0, ym), (xm, ym), (xm, y0)]
    f = lambda v: _fmt(v)
    data = "M" + " L".join(f"{f(x)} {f(y)}" for x, y in ring).replace(" L", " L", 1) + " Z"
    pts_s = " ".join(f"{f(x)},{f(y)}" for x, y in ring)
    return {"path": {
        "id": q["id"], "data": data, "points": pts_s, "rotation-angle": 0,
        "fill": _argb(q.get("fill", "#FFFFFF"), q.get("fill-opacity", 0.0)),
        "stroke": _argb(q["stroke"], q.get("stroke-opacity", 1.0)),
        "stroke-width": _num(q.get("stroke-width", 3)),
    }}


def _map_pseudo3d(p, where, notes, form="baked"):
    """Legacy `pseudo3Dshape` -> vnext (Mac upgrade of probe_p11_3d, 2026-10-20):
    {id, 3Dtype, fill, stroke, stroke-width, points (2 absolute corners), rotation-angle};
    no x/y/width/height/boundary/matrix. CAVEAT: Mac's own reading of the DSL's legacy
    form IGNORES x/y (the cube landed at the matrix offset, 2,2), so the upgrade's
    points are NOT a trustworthy position oracle. form: "baked" = corners at
    (x+h, y+h)..(x+h+w, y+h+w) i.e. legacy matrix (half-stroke) folded in; "corners" =
    (x,y)..(x+w,y+h). Which one draws at the intended spot is the t12 test."""
    a, b, tx, c, d_, ty = _matrix(p.get("matrix"))
    if not _is_identity_linear(a, b, c, d_):
        raise VNextError(f"{where}: rotated/scaled pseudo3Dshape")
    x, y = float(p.get("x", 0)), float(p.get("y", 0))
    w, h = float(p["width"]), float(p["height"])
    ox, oy = (tx, ty) if form == "baked" else (0.0, 0.0)
    pts = f"{_fmt1(x + ox)},{_fmt1(y + oy)} {_fmt1(x + ox + w)},{_fmt1(y + oy + h)}"
    return {"pseudo3Dshape": {
        "id": p["id"], "3Dtype": p["3Dtype"], "points": pts, "rotation-angle": 0,
        "fill": _argb(p["fill"], p.get("fill-opacity", 1.0)),
        "stroke": _argb(p["stroke"], p.get("stroke-opacity", 1.0)),
        "stroke-width": _num(p.get("stroke-width", 6)),
    }}


def _fmt1(v):
    return f"{float(v):.1f}"


def _map_widget_player(w, where, notes):
    """Legacy `widget-player` -> vnext (Mac upgrade of probe_p12_video): matrix and
    min-width/min-height dropped, x/y/width/height as ints, rotation-angle added."""
    a, b, tx, c, d_, ty = _matrix(w.get("matrix"))
    if not _is_identity_linear(a, b, c, d_) or tx or ty:
        raise VNextError(f"{where}: widget-player with a non-identity matrix")
    extra = set(w) - {"id", "category", "source", "x", "y", "width", "height",
                      "min-width", "min-height", "is-sandbox", "matrix"}
    if extra:
        raise VNextError(f"{where}: widget-player keys {sorted(extra)} unobserved in vnext")
    out = {"id": w["id"], "category": w["category"], "source": w["source"],
           "x": _num(w["x"]), "y": _num(w["y"]),
           "width": _num(w["width"]), "height": _num(w["height"]),
           "rotation-angle": 0}
    if "is-sandbox" in w:
        out["is-sandbox"] = w["is-sandbox"]
    return {"widget-player": out}


def _map_background(bg, where):
    b = bg.get("background", bg)
    if b.get("type") != "color":
        raise VNextError(f"{where}: background type {b.get('type')!r} is unobserved "
                         f"in vnext (only flat colour is mapped)")
    return {"fill": _argb(b["fill"], b.get("opacity", 1.0)),
            "id": b.get("id") or _uid(), "type": "color"}


# ---- top level ------------------------------------------------------------

def to_vnext(content, keep_rtf=False, path_points=False, curve_form="path",
             p3d_form="baked"):
    """Legacy-dialect content dict -> (vnext content dict, notes list).

    keep_rtf: leave each textarea's RTF `custom-data` in place. Native Mac files
    carry none, but studio.olfx shows Mac passes it through untouched, and it is
    unknown whether Mac draws from the RTF or the JSON when both are present --
    that is the one thing the second test file exists to answer.

    curve_form: "path" (quadratic path, confirmed; arrowheads are NOT drawn),
    "arc" (Mac's own 3-point arc polyline: draws arrowheads, middle point = the
    quadratic control point, confirmed by t8) or "auto" (arc only for curves that
    have arrowheads).

    path_points: also write `points` on a path whose data is one closed M/L/Z
    subpath. Mac's own upgraded hexagon carried both `data` and `points`; whether
    `points` is needed on a generated path is a test question (examples/vnext).
    """
    olf = content["olf"]
    notes, problems = set(), []

    links = []
    for ln in olf.get("links", []):
        lk = ln["link"]
        extra = set(lk) - {"id", "ref", "link-type", "page-id", "url", "text", "tool-type"}
        if extra:
            problems.append(f"link {lk.get('id')}: keys {sorted(extra)} unobserved in vnext")
        links.append({"link": {k: lk[k] for k in lk if k not in extra}})

    pages, elem_ids = [], set()
    unmapped = {}
    for pi, wrap in enumerate(olf["pageset"], 1):
        pg = wrap["page"]
        if len(pg.get("backgrounds", [])) != 1:
            problems.append(f"page {pi}: expected exactly one background")
        elements = []
        for ei, el in enumerate(pg["elements"], 1):
            (kind, body), = el.items()
            where = f"page {pi} element {ei} ({kind})"
            try:
                if kind == "textarea":
                    new = _map_textarea(body, where, keep_rtf, notes)
                elif kind == "polygon":
                    new = _map_polygon(body, where, notes)
                elif kind == "ellipse":
                    new = _map_ellipse(body, where, notes)
                elif kind == "path":
                    new = _map_path(body, where, path_points, notes)
                elif kind == "polyline":
                    new = _map_polyline(body, where, notes)
                elif kind == "curve":
                    new = _map_curve(body, where, notes, curve_form)
                elif kind == "image":
                    new = _map_image(body, where, notes)
                elif kind == "table":
                    new = _map_table(body, where, notes)
                elif kind == "quadrant":
                    new = _map_quadrant(body, where, notes)
                elif kind == "pseudo3Dshape":
                    new = _map_pseudo3d(body, where, notes, p3d_form)
                elif kind == "widget-player":
                    new = _map_widget_player(body, where, notes)
                else:
                    unmapped.setdefault(kind, []).append(f"page {pi}")
                    continue
            except VNextError as exc:
                msg = str(exc)
                problems.append(msg if msg.startswith("page ") else f"{where}: {msg}")
                continue
            elements.append(new)
            elem_ids.add(body["id"])
        bgs = []
        for b in pg.get("backgrounds", []):
            try:
                bgs.append(_map_background(b, f"page {pi}"))
            except VNextError as exc:
                problems.append(str(exc))
        pages.append({"page": {
            "backgrounds": bgs,
            "elements": elements,
            "id": pg["id"],
            "is-hidden": bool(pg.get("is-hidden", False)),
            "tools": [],
            "viewbox": "0 0 1920 1080",
        }})

    for kind, where in unmapped.items():
        problems.append(f"{kind}: {len(where)} element(s) ({', '.join(sorted(set(where)))}) "
                        f"-- no observed vnext shape")

    additional = []
    for entry in olf.get("additional", []):
        e = entry["element"]
        if e["ref"] not in elem_ids:
            continue                      # belongs to an element we refused
        extra = set(e) - set(_ADD_KEYS) - set(_ADD_DROP) - {"animation-container"}
        if extra:
            problems.append(f"additional for {e['ref']}: {sorted(extra)} "
                            f"have no observed vnext shape")
            continue
        ent = {k: e[k] for k in _ADD_KEYS}
        if "animation-container" in e:       # Mac keeps it verbatim (probe_p13, 2026-10-20)
            ent["animation-container"] = e["animation-container"]
        additional.append({"element": ent})
    have = {a["element"]["ref"] for a in additional}
    for wrap in pages:                    # native Mac files list every element
        for el in wrap["page"]["elements"]:
            (kind, body), = el.items()
            if body["id"] not in have:
                additional.append({"element": {
                    "id": _uid(), "is-locked": False, "is-moveable-locked": False,
                    "is-replicate": False, "ref": body["id"]}})

    if problems:
        raise VNextError("cannot express in vnext:\n  - " + "\n  - ".join(problems))

    meta = dict(olf["meta"])
    return {"olf": {
        "additional": additional,
        "height": 1080,
        "links": links,
        "meta": meta,
        "pageset": pages,
        "schema-version": SCHEMA_VERSION,
        "viewbox": "0 0 1920 1080",
        "width": 1920,
    }}, sorted(notes)


# ---- self-check -----------------------------------------------------------

def check_vnext(content):
    """Structural sanity of a vnext dict (ours or a Mac save). Returns errors."""
    errs = []
    o = content.get("olf")
    if not isinstance(o, dict):
        return ["no `olf` root"]
    if o.get("schema-version") != SCHEMA_VERSION:
        errs.append(f"schema-version is {o.get('schema-version')!r}, "
                    f"expected {SCHEMA_VERSION!r}")
    ids, refs = [], []
    for pi, wrap in enumerate(o.get("pageset", []), 1):
        pg = wrap["page"]
        ids.append(pg["id"])
        if "matrix" in pg:
            errs.append(f"page {pi}: legacy `matrix` present")
        for bg in pg.get("backgrounds", []):
            if "background" in bg:
                errs.append(f"page {pi}: wrapped (legacy) background")
            elif len(bg.get("fill", "")) != 9:
                errs.append(f"page {pi}: background fill not #AARRGGBB")
        for ei, el in enumerate(pg["elements"], 1):
            (kind, b), = el.items()
            ids.append(b["id"])
            refs.append(b["id"])
            if "matrix" in b:
                errs.append(f"page {pi} element {ei} ({kind}): legacy `matrix` present")
            for k in ("fill", "stroke"):
                if k in b and len(b[k]) != 9:
                    errs.append(f"page {pi} element {ei} ({kind}): {k} not #AARRGGBB")
    if len(ids) != len(set(ids)):
        errs.append("duplicate ids")
    for a in o.get("additional", []):
        if a["element"]["ref"] not in refs:
            errs.append(f"additional ref {a['element']['ref']} has no element")
    return errs
