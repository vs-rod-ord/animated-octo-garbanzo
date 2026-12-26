"""Page thumbnails: content.json -> small PNG per page, pure Pillow.

Why Pillow: it is already an engine dependency, ships wheels with no native
libraries (works on Azure Functions / any pip host), and is deterministic.

Design (kept portable for the Azure/PHP ports):

  1. `_collect(el)`  -- element dict -> list of neutral primitives
        ("poly", pts, fill, stroke, sw)     closed polygon
        ("line", pts, stroke, sw, dash, arrow_end)
        ("ellipse", cx, cy, rx, ry, fill, stroke, sw, pie)
        ("text", x, y, w, h, paragraphs, theta)
        ("image", x, y, w, h, arcname)
        ("box", x, y, w, h, label)          placeholder for unsupported types
     All coordinates are final canvas coordinates (1920x1080), matrix applied.
  2. `_paint(...)`   -- primitives -> Pillow. The ONLY Pillow-specific part; a
     PHP (GD/Imagick) or JS-canvas backend only has to reimplement this.

Fidelity is intentionally "good enough for a 480px preview": shapes, images and
AI-pen paths are geometrically exact; text is wrapped with the bundled TTFs at
the confirmed 4/3 rendering scale but is not pixel-matched to myViewBoard
(RTF-only formatting is ignored, the JSON text mirror is used).

myViewBoard does not require thumbnails, so every failure here degrades to
"no thumbnail for that page" rather than a build error.
"""
import io
import math
import os
import re

from PIL import Image, ImageDraw, ImageFont

CANVAS_W, CANVAS_H = 1920, 1080
TEXT_SCALE = 1.0                  # font-size is drawn 1:1 in px (calibrated vs app render 2026-10-07)
TEXT_PITCH = 1.33                 # line pitch, multiple of font-size (fitted vs app renders 2026-10-07)
TEXT_TOP = -0.1                   # first-line offset, multiple of font-size (fitted)
TEXT_LEFT = 4.0                   # left inset, canvas px (fitted)
_SS = 3                           # supersampling factor for antialiasing

_FONT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts")
# family -> (regular, bold). Anything else falls back to Segoe UI.
_FONT_FILES = {
    "segoe ui": ("segoeui.ttf", "segoeuib.ttf"),
    "calibri": ("calibri.ttf", "calibrib.ttf"),
    "georgia": ("georgia.ttf", "georgiab.ttf"),
    # Preview-only stand-in: Gelasio is Georgia's metric clone (same advances).
    "gelasio": ("georgia.ttf", "georgiab.ttf"),
    "times new roman": ("times.ttf", "timesbd.ttf"),
}
_font_cache = {}


# ---------------------------------------------------------------- helpers ---
def _color(value, opacity=1.0, default=None):
    """'#AARRGGBB' | '#RRGGBB' | None -> (r, g, b, a) or default."""
    if not value or not isinstance(value, str) or not value.startswith("#"):
        return default
    h = value[1:]
    try:
        if len(h) == 8:
            a, r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4, 6))
        elif len(h) == 6:
            a = 255
            r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        else:
            return default
    except ValueError:
        return default
    return (r, g, b, int(round(a * max(0.0, min(1.0, opacity)))))


def _matrix(el):
    try:
        v = [float(s) for s in str(el.get("matrix", "")).split(",")]
        if len(v) == 9:
            return v[0], v[1], v[2], v[3], v[4], v[5]
    except ValueError:
        pass
    return 1.0, 0.0, 0.0, 0.0, 1.0, 0.0


def _apply(m, x, y):
    a, b, tx, c, d, ty = m
    return a * x + b * y + tx, c * x + d * y + ty


def _pts(s):
    out = []
    for pair in str(s or "").split():
        try:
            x, y = pair.split(",")
            out.append((float(x), float(y)))
        except ValueError:
            pass
    return out


def _f(el, key, default=0.0):
    try:
        return float(el.get(key, default))
    except (TypeError, ValueError):
        return default


def _font(family, bold, size_px):
    key = (str(family).lower(), bool(bold), round(size_px, 1))
    if key in _font_cache:
        return _font_cache[key]
    reg, bld = _FONT_FILES.get(str(family).lower(), _FONT_FILES["segoe ui"])
    path = os.path.join(_FONT_DIR, bld if bold else reg)
    try:
        f = ImageFont.truetype(path, max(1, int(round(size_px))))
    except OSError:
        f = ImageFont.load_default()
    _font_cache[key] = f
    return f


# ------------------------------------------------------- SVG path flattening -
_TOK = re.compile(r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?")


def _arc_pts(x1, y1, rx, ry, phi, fa, fs, x2, y2, n=24):
    if rx == 0 or ry == 0 or (x1, y1) == (x2, y2):
        return [(x2, y2)]
    rx, ry = abs(rx), abs(ry)
    cp, sp = math.cos(math.radians(phi)), math.sin(math.radians(phi))
    dx, dy = (x1 - x2) / 2, (y1 - y2) / 2
    x1p, y1p = cp * dx + sp * dy, -sp * dx + cp * dy
    lam = x1p ** 2 / rx ** 2 + y1p ** 2 / ry ** 2
    if lam > 1:
        s = math.sqrt(lam)
        rx, ry = rx * s, ry * s
    num = rx ** 2 * ry ** 2 - rx ** 2 * y1p ** 2 - ry ** 2 * x1p ** 2
    den = rx ** 2 * y1p ** 2 + ry ** 2 * x1p ** 2
    co = math.sqrt(max(0.0, num / den)) if den else 0.0
    if fa == fs:
        co = -co
    cxp, cyp = co * rx * y1p / ry, -co * ry * x1p / rx
    cx = cp * cxp - sp * cyp + (x1 + x2) / 2
    cy = sp * cxp + cp * cyp + (y1 + y2) / 2

    def ang(ux, uy, vx, vy):
        a = math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)
        return a

    t1 = ang(1, 0, (x1p - cxp) / rx, (y1p - cyp) / ry)
    dt = ang((x1p - cxp) / rx, (y1p - cyp) / ry,
             (-x1p - cxp) / rx, (-y1p - cyp) / ry)
    if not fs and dt > 0:
        dt -= 2 * math.pi
    elif fs and dt < 0:
        dt += 2 * math.pi
    pts = []
    for i in range(1, n + 1):
        t = t1 + dt * i / n
        px, py = rx * math.cos(t), ry * math.sin(t)
        pts.append((cp * px - sp * py + cx, sp * px + cp * py + cy))
    return pts


def _bez(p0, p1, p2, p3, n=16):
    out = []
    for i in range(1, n + 1):
        t = i / n
        u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def flatten_path(d):
    """SVG path data -> list of subpaths [(points, closed)]."""
    toks = _TOK.findall(d or "")
    subs, cur, closed = [], [], False
    i, cmd = 0, None
    x = y = sx = sy = 0.0
    last_c = None

    def num():
        nonlocal i
        v = float(toks[i])
        i += 1
        return v

    while i < len(toks):
        if re.match(r"[A-Za-z]", toks[i]):
            cmd = toks[i]
            i += 1
            if cmd in "Zz":
                if cur:
                    subs.append((cur, True))
                cur, x, y = [], sx, sy
                continue
        try:
            rel = cmd.islower()
            c = cmd.upper()
            if c == "M":
                nx, ny = num(), num()
                if rel:
                    nx, ny = x + nx, y + ny
                if cur:
                    subs.append((cur, False))
                x, y = sx, sy = nx, ny
                cur = [(x, y)]
                cmd = "l" if rel else "L"
            elif c == "L":
                nx, ny = num(), num()
                if rel:
                    nx, ny = x + nx, y + ny
                x, y = nx, ny
                cur.append((x, y))
            elif c == "H":
                nx = num()
                x = x + nx if rel else nx
                cur.append((x, y))
            elif c == "V":
                ny = num()
                y = y + ny if rel else ny
                cur.append((x, y))
            elif c == "C":
                v = [num() for _ in range(6)]
                if rel:
                    v = [v[0] + x, v[1] + y, v[2] + x, v[3] + y, v[4] + x, v[5] + y]
                cur += _bez((x, y), (v[0], v[1]), (v[2], v[3]), (v[4], v[5]))
                last_c = (v[2], v[3])
                x, y = v[4], v[5]
                continue
            elif c == "S":
                v = [num() for _ in range(4)]
                if rel:
                    v = [v[0] + x, v[1] + y, v[2] + x, v[3] + y]
                c1 = (2 * x - last_c[0], 2 * y - last_c[1]) if last_c else (x, y)
                cur += _bez((x, y), c1, (v[0], v[1]), (v[2], v[3]))
                last_c = (v[0], v[1])
                x, y = v[2], v[3]
                continue
            elif c == "Q":
                v = [num() for _ in range(4)]
                if rel:
                    v = [v[0] + x, v[1] + y, v[2] + x, v[3] + y]
                c1 = (x + 2 / 3 * (v[0] - x), y + 2 / 3 * (v[1] - y))
                c2 = (v[2] + 2 / 3 * (v[0] - v[2]), v[3] + 2 / 3 * (v[1] - v[3]))
                cur += _bez((x, y), c1, c2, (v[2], v[3]))
                x, y = v[2], v[3]
            elif c == "A":
                rx, ry, rot, fa, fs_ = num(), num(), num(), num(), num()
                nx, ny = num(), num()
                if rel:
                    nx, ny = x + nx, y + ny
                cur += _arc_pts(x, y, rx, ry, rot, int(fa), int(fs_), nx, ny)
                x, y = nx, ny
            else:
                i += 1
            last_c = None
        except (IndexError, ValueError):
            break
    if cur:
        subs.append((cur, False))
    return subs


# --------------------------------------------------------- primitive builder -
def _xf(m, pts):
    return [_apply(m, px, py) for px, py in pts]


def _collect(kind, el, prims):
    m = _matrix(el)
    fo = _f(el, "fill-opacity", 1.0)
    so = _f(el, "stroke-opacity", 1.0)
    fill = _color(el.get("fill"), fo)
    stroke = _color(el.get("stroke"), so)
    sw = _f(el, "stroke-width", 0.0)
    if stroke is None or stroke[3] == 0:
        sw = 0.0

    if kind in ("polygon", "quadrant"):
        pts = _xf(m, _pts(el.get("points")))
        if len(pts) >= 2:
            prims.append(("poly", pts, fill, stroke, sw))
    elif kind == "polyline":
        pts = _xf(m, _pts(el.get("points")))
        if len(pts) >= 2:
            prims.append(("line", pts, stroke, max(sw, 1.0),
                          el.get("stroke-dasharray"),
                          el.get("lineshape-end") == "arrow"))
    elif kind == "curve":
        x0, y0 = _f(el, "x"), _f(el, "y")
        p = [(x0 + a, y0 + b) for a, b in
             (_pts(el.get("start-point")) + _pts(el.get("second-point"))
              + _pts(el.get("end-point")))]
        if len(p) == 3:
            c = (2 * p[1][0] - (p[0][0] + p[2][0]) / 2,
                 2 * p[1][1] - (p[0][1] + p[2][1]) / 2)
            poly = [((1 - t) ** 2 * p[0][0] + 2 * (1 - t) * t * c[0] + t * t * p[2][0],
                     (1 - t) ** 2 * p[0][1] + 2 * (1 - t) * t * c[1] + t * t * p[2][1])
                    for t in [i / 40 for i in range(41)]]
            prims.append(("line", _xf(m, poly), stroke, max(sw, 1.0), None,
                          el.get("stroke-linecap-end") == "arrow"))
    elif kind == "ellipse":
        cx, cy = _apply(m, _f(el, "cx"), _f(el, "cy"))
        a, d = m[0], m[4]
        pie = (_f(el, "angle-start"), _f(el, "angle-end")) if el.get("is-pie") else None
        prims.append(("ellipse", cx, cy, _f(el, "rx") * a, _f(el, "ry") * d,
                      fill, stroke, sw, pie))
    elif kind == "pseudo3Dshape":
        x, y = _apply(m, _f(el, "x"), _f(el, "y"))
        w, h = _f(el, "width") * m[0], _f(el, "height") * m[4]
        if str(el.get("3Dtype", "")).lower() == "sphere":
            prims.append(("ellipse", x + w / 2, y + h / 2, w / 2, h / 2,
                          fill, stroke, sw, None))
        else:
            prims.append(("poly", [(x, y), (x + w, y), (x + w, y + h), (x, y + h)],
                          fill, stroke, sw))
    elif kind == "textarea":
        theta = 0.0
        if abs(m[1]) > 1e-9 or abs(m[3]) > 1e-9:      # rotated textarea
            theta = math.degrees(math.atan2(m[3], m[0]))  # clockwise degrees
            x, y = _f(el, "x") + m[2], _f(el, "y") + m[5]
            w, h = _f(el, "width"), _f(el, "height")
        else:
            x, y = _apply(m, _f(el, "x"), _f(el, "y"))
            w, h = _f(el, "width") * m[0], _f(el, "height") * m[4]
        prims.append(("text", x, y, w, h, _paragraphs(el), theta))
    elif kind == "image":
        x, y = _apply(m, _f(el, "x"), _f(el, "y"))
        prims.append(("image", x, y, _f(el, "width") * m[0], _f(el, "height") * m[4],
                      el.get("source")))
    elif kind == "AI-pen":
        for cont in ("background-objects-container", "foreground-objects-container"):
            if cont == "background-objects-container":
                continue  # translucent duplicate of the foreground; skip
            for item in el.get(cont, []) or []:
                path = item.get("path") if isinstance(item, dict) else None
                if not path:
                    continue
                pm = _matrix(path)
                pf = _color(path.get("fill"), _f(path, "fill-opacity", 1.0))
                ps = _color(path.get("stroke"), _f(path, "stroke-opacity", 1.0))
                psw = _f(path, "stroke-width") if ps and ps[3] else 0.0
                for pts, closed in flatten_path(path.get("data")):
                    pts = _xf(pm, pts)
                    if len(pts) < 2:
                        continue
                    if closed or pf:
                        prims.append(("poly", pts, pf, ps, psw))
                    else:
                        prims.append(("line", pts, ps, max(psw, 1.0), None, False))
    elif kind == "path":
        pm = m
        pf = _color(el.get("fill"), _f(el, "fill-opacity", 1.0))
        ps = _color(el.get("stroke"), _f(el, "stroke-opacity", 1.0))
        psw = _f(el, "stroke-width") if ps and ps[3] else 0.0
        subs = [(_xf(pm, pts), closed) for pts, closed in flatten_path(el.get("data"))]
        subs = [(p_, c_) for p_, c_ in subs if len(p_) >= 2]
        if len([1 for p_, c_ in subs if c_]) > 1 and pf and pf[3]:
            # several closed subpaths: the app fills even-odd (holes)
            prims.append(("evenodd", [p_ for p_, c_ in subs if c_], pf, ps, psw))
        else:
            for pts, closed in subs:
                if closed or (pf and pf[3]):
                    prims.append(("poly", pts, pf, ps, psw))
                else:
                    prims.append(("line", pts, ps, max(psw, 1.0), None, False))
    elif kind in ("table", "stickynote2", "stickynote", "htmlactivity",
                  "html-activity", "widget-player"):
        x, y = _apply(m, _f(el, "x"), _f(el, "y"))
        prims.append(("box", x, y, _f(el, "width") * m[0], _f(el, "height") * m[4], kind))
    else:
        w, h = _f(el, "width"), _f(el, "height")
        if w > 0 and h > 0:
            x, y = _apply(m, _f(el, "x"), _f(el, "y"))
            prims.append(("box", x, y, w * m[0], h * m[4], kind))


def _paragraphs(el):
    """JSON text mirror -> [(align, [(text, family, size, bold, italic, rgba)])]."""
    out = []
    for blk in el.get("text-blocks-container", []) or []:
        p = blk.get("paragraph") or {}
        runs = []
        for t in p.get("text-list-container", []) or []:
            r = t.get("text") or {}
            if not r.get("text"):
                continue
            runs.append((
                r["text"], r.get("font-family") or "Segoe UI",
                _f(r, "font-size", _f(p, "font-size", 28.0)) * (2.0 / 3.0 if r.get("baseline-align") == "subscript" else 1.0),
                r.get("font-weight") == "bold",
                r.get("font-style") == "italic",
                _color(r.get("fill"), _f(r, "fill-opacity", 1.0), (0, 0, 0, 255)),
            ))
        out.append((p.get("text-align", "left"), runs))
    return out


# ------------------------------------------------------------------ painter -
def _dash(pts, on, off):
    """Split a polyline into dash segments."""
    segs, drawing, remain = [], True, on
    cur = [pts[0]]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        L = math.hypot(x1 - x0, y1 - y0)
        pos = 0.0
        while L - pos > 1e-6:
            step = min(remain, L - pos)
            pos += step
            remain -= step
            px, py = x0 + (x1 - x0) * pos / L, y0 + (y1 - y0) * pos / L
            if drawing:
                cur.append((px, py))
            if remain <= 1e-6:
                if drawing and len(cur) > 1:
                    segs.append(cur)
                drawing = not drawing
                remain = on if drawing else off
                cur = [(px, py)] if drawing else []
    if drawing and len(cur) > 1:
        segs.append(cur)
    return segs


def _wrap_runs(runs, width, scale):
    """Greedy word wrap across styled runs -> list of lines of (word, run)."""
    lines, cur, cur_w = [], [], 0.0
    for run in runs:
        text, fam, fs, bold, _it, _c = run
        f = _font(fam, bold, fs * TEXT_SCALE * scale)
        for tok in re.findall(r"\S+\s*|\s+", text):
            w = f.getlength(tok)
            if cur and cur_w + f.getlength(tok.rstrip()) > width:
                lines.append(cur)
                cur, cur_w = [], 0.0
            cur.append((tok, run))
            cur_w += w
    lines.append(cur)
    return lines


def _paint(prims, scale, assets, bg):
    W, H = int(CANVAS_W * scale), int(CANVAS_H * scale)
    img = Image.new("RGBA", (W, H), bg)

    def S(pts):
        return [(x * scale, y * scale) for x, y in pts]

    for p in prims:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        k = p[0]
        if k == "poly":
            _, pts, fill, stroke, sw = p
            sp = S(pts)
            if fill and fill[3] and len(sp) >= 3:
                d.polygon(sp, fill=fill)
            if sw > 0 and stroke:
                d.line(sp + [sp[0]], fill=stroke, width=max(1, int(round(sw * scale))),
                       joint="curve")
        elif k == "evenodd":
            _, polys, fill, stroke, sw = p
            from PIL import ImageChops
            mask = Image.new("L", (W, H), 0)
            for pp in polys:
                m1 = Image.new("L", (W, H), 0)
                ImageDraw.Draw(m1).polygon(S(pp), fill=255)
                mask = ImageChops.logical_xor(mask.convert("1"), m1.convert("1")).convert("L")
            solid = Image.new("RGBA", (W, H), fill)
            ov.paste(solid, (0, 0), mask.point(lambda v: int(v * fill[3] / 255)))
            if sw > 0 and stroke:
                for pp in polys:
                    sp = S(pp)
                    d.line(sp + [sp[0]], fill=stroke, width=max(1, int(round(sw * scale))), joint="curve")
        elif k == "line":
            _, pts, stroke, sw, dash, arrow = p
            if stroke:
                sp = S(pts)
                wpx = max(1, int(round(sw * scale)))
                segs = [sp]
                if dash:
                    try:
                        a, b = [float(v) for v in str(dash).replace(" ", ",").split(",")[:2]]
                        segs = _dash(sp, a * scale, b * scale)
                    except ValueError:
                        pass
                for s in segs:
                    d.line(s, fill=stroke, width=wpx, joint="curve")
                if arrow and len(sp) >= 2:
                    (x0, y0), (x1, y1) = sp[-2], sp[-1]
                    ang = math.atan2(y1 - y0, x1 - x0)
                    L = max(8.0 * scale, wpx * 3.0)
                    d.polygon([(x1, y1),
                               (x1 - L * math.cos(ang - 0.45), y1 - L * math.sin(ang - 0.45)),
                               (x1 - L * math.cos(ang + 0.45), y1 - L * math.sin(ang + 0.45))],
                              fill=stroke)
        elif k == "ellipse":
            _, cx, cy, rx, ry, fill, stroke, sw, pie = p
            box = [(cx - rx) * scale, (cy - ry) * scale, (cx + rx) * scale, (cy + ry) * scale]
            if pie:
                if fill:
                    d.pieslice(box, pie[0], pie[1], fill=fill)
            else:
                if fill and fill[3]:
                    d.ellipse(box, fill=fill)
                if sw > 0 and stroke:
                    d.ellipse(box, outline=stroke, width=max(1, int(round(sw * scale))))
        elif k == "box":
            _, x, y, w, h, label = p
            box = [x * scale, y * scale, (x + w) * scale, (y + h) * scale]
            d.rectangle(box, fill=(226, 232, 240, 140), outline=(100, 116, 139, 220),
                        width=max(1, int(2 * scale)))
            d.line([box[0], box[1], box[2], box[3]], fill=(100, 116, 139, 120), width=1)
            d.line([box[0], box[3], box[2], box[1]], fill=(100, 116, 139, 120), width=1)
        elif k == "image":
            _, x, y, w, h, src = p
            data = assets.get(src) if src else None
            done = False
            if data and w > 0 and h > 0:
                try:
                    im = Image.open(io.BytesIO(data)).convert("RGBA")
                    im = im.resize((max(1, int(w * scale)), max(1, int(h * scale))),
                                   Image.LANCZOS)
                    ov.paste(im, (int(x * scale), int(y * scale)))
                    done = True
                except Exception:
                    pass
            if not done:
                d.rectangle([x * scale, y * scale, (x + w) * scale, (y + h) * scale],
                            fill=(203, 213, 225, 200), outline=(100, 116, 139, 255))
        elif k == "text":
            _, x, y, w, h, paras, theta = p
            cy = (y + TEXT_TOP * max([r[2] for _a, rs in paras for r in rs] or [0])) * scale
            for align, runs in paras:
                if not runs:
                    cy += 28 * TEXT_SCALE * 0.9 * scale
                    continue
                maxfs = max(r[2] for r in runs)
                pitch = maxfs * TEXT_SCALE * 1.0 * scale
                for line in _wrap_runs(runs, w * scale, scale):
                    lw = sum(_font(r[1], r[3], r[2] * TEXT_SCALE * scale).getlength(t)
                             for t, r in line)
                    if align == "center":
                        cx = x * scale + (w * scale - lw) / 2
                    elif align == "right":
                        cx = x * scale + w * scale - lw
                    else:
                        cx = (x + TEXT_LEFT) * scale
                    for t, r in line:
                        f = _font(r[1], r[3], r[2] * TEXT_SCALE * scale)
                        d.text((cx, cy), t.rstrip("\n"), font=f, fill=r[5], anchor="la")
                        cx += f.getlength(t)
                    cy += pitch * TEXT_PITCH
            if theta:
                # app pivot: 18 px up-left of the box corner (see expand._rotate_textarea)
                ov = ov.rotate(-theta, resample=Image.BICUBIC,
                               center=((x - 18) * scale, (y - 18) * scale))
        img = Image.alpha_composite(img, ov)
    return img


# ------------------------------------------------------------------- public -
def render_page(page, assets=None, width=480):
    """Render one page dict (the inner `page` object) -> PNG bytes."""
    prims = []
    for wrapper in page.get("elements", []) or []:
        if not isinstance(wrapper, dict) or not wrapper:
            continue
        kind = next(iter(wrapper))
        try:
            _collect(kind, wrapper[kind], prims)
        except Exception:
            continue  # one bad element must not lose the whole page
    bg = (255, 255, 255, 255)
    for b in page.get("backgrounds", []) or []:
        b = b.get("background", {})
        c = _color(b.get("fill"), _f(b, "opacity", 1.0))
        if b.get("type", "color") == "color" and c:
            bg = c[:3] + (255,)
            break
    scale = (width / CANVAS_W) * _SS
    big = _paint(prims, scale, assets or {}, bg)
    out = big.resize((width, int(round(width * CANVAS_H / CANVAS_W))), Image.LANCZOS)
    buf = io.BytesIO()
    out.convert("RGB").save(buf, "PNG", optimize=True)
    return buf.getvalue()


def render_thumbnails(content, extra_files=None, width=480):
    """content dict (+ asset bytes) -> {'thumbnails/<page-id>.png': bytes}.

    Failures are swallowed per page: no thumbnail is always acceptable.
    """
    out = {}
    for pg in content.get("olf", {}).get("pageset", []):
        page = pg.get("page", {})
        try:
            out["thumbnails/%s.png" % page["id"]] = render_page(page, extra_files, width)
        except Exception:
            continue
    return out
