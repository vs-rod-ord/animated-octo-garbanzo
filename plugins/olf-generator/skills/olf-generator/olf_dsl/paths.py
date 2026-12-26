"""Native `path` element helpers (confirmed on Windows 3.4.18, see
MD/Frontend_Slides_Study.md and memory `olf-path-element`).

A `path` is a top-level element with SVG-style `data` in absolute canvas
coordinates and an identity matrix.  Confirmed: M/L/C/Z and the `A` arc command
render; fills use an even-odd style rule (a second subpath cuts a hole, either
winding); `fill-opacity`/`stroke-opacity` work; `width`/`height` are ignored;
`stroke-dasharray` and non-round caps/joins are ignored (use `line` for dashes).
Everything here emits cubic Beziers only (no `A`), the safest data for other
platforms.
"""
import math
import re
import uuid

ALLOWED_CMDS = set("MLHVCZA")
_TOKEN = re.compile(r"[A-Za-z]|-?\d*\.?\d+(?:[eE]-?\d+)?")


def f(v):
    return f"{v:.3f}".rstrip("0").rstrip(".")


def arc_pt(cx, cy, r, deg):
    """Point on a circle; deg clockwise from 12 o'clock."""
    t = math.radians(deg - 90.0)
    return cx + r * math.cos(t), cy + r * math.sin(t)


def arc_cubics(cx, cy, r, a0, a1):
    """Cubic Bezier pieces (<= 90 deg each) from deg a0 to a1 (clockwise from 12
    o'clock; a1 < a0 runs counter-clockwise). Returns [(c1, c2, end), ...]."""
    out = []
    n = max(1, math.ceil(abs(a1 - a0) / 90.0))
    d = (a1 - a0) / n
    for i in range(n):
        t0 = math.radians(a0 + i * d - 90.0)
        t1 = math.radians(a0 + (i + 1) * d - 90.0)
        k = 4 / 3 * math.tan((t1 - t0) / 4)
        p3 = (cx + r * math.cos(t1), cy + r * math.sin(t1))
        c1 = (cx + r * math.cos(t0) - k * r * math.sin(t0),
              cy + r * math.sin(t0) + k * r * math.cos(t0))
        c2 = (p3[0] + k * r * math.sin(t1), p3[1] - k * r * math.cos(t1))
        out.append((c1, c2, p3))
    return out


def _c(cs):
    return " ".join(f"C{f(a[0])},{f(a[1])} {f(b[0])},{f(b[1])} "
                    f"{f(c[0])},{f(c[1])}" for a, b, c in cs)


def circle_d(cx, cy, r, ccw=False):
    p = arc_pt(cx, cy, r, 0)
    return (f"M{f(p[0])},{f(p[1])} "
            + _c(arc_cubics(cx, cy, r, 0, -360 if ccw else 360)) + " Z")


def sector_d(cx, cy, r_out, r_in, start, end):
    """Annular sector (r_in = 0 gives a pie wedge). Angles in degrees clockwise
    from 12 o'clock; a span of 360 or more gives a full ring/disc."""
    if abs(end - start) >= 359.999:
        d = circle_d(cx, cy, r_out)
        if r_in > 0:
            d += " " + circle_d(cx, cy, r_in, ccw=True)
        return d
    o0 = arc_pt(cx, cy, r_out, start)
    d = f"M{f(o0[0])},{f(o0[1])} " + _c(arc_cubics(cx, cy, r_out, start, end))
    if r_in > 0:
        i1 = arc_pt(cx, cy, r_in, end)
        d += f" L{f(i1[0])},{f(i1[1])} " + _c(arc_cubics(cx, cy, r_in, end, start))
    else:
        d += f" L{f(cx)},{f(cy)}"
    return d + " Z"


def area_d(points, baseline, smooth=False):
    """Filled area under a polyline (or a Catmull-Rom smoothed curve) down to a
    horizontal baseline."""
    pts = [(float(x), float(y)) for x, y in points]
    d = f"M{f(pts[0][0])},{f(pts[0][1])}"
    if smooth and len(pts) > 2:
        for i in range(len(pts) - 1):
            p0 = pts[i - 1] if i > 0 else pts[i]
            p1, p2 = pts[i], pts[i + 1]
            p3 = pts[i + 2] if i + 2 < len(pts) else pts[i + 1]
            c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
            c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
            d += (f" C{f(c1[0])},{f(c1[1])} {f(c2[0])},{f(c2[1])} "
                  f"{f(p2[0])},{f(p2[1])}")
    else:
        for x, y in pts[1:]:
            d += f" L{f(x)},{f(y)}"
    return d + f" L{f(pts[-1][0])},{f(baseline)} L{f(pts[0][0])},{f(baseline)} Z"


def check_d(d):
    """Return an error string or None. Only absolute M L H V C Z A are allowed."""
    toks = _TOKEN.findall(d)
    if not toks or toks[0] != "M":
        return "path data must start with M"
    for t in toks:
        if t.isalpha():
            if t not in ALLOWED_CMDS:
                return (f"unsupported path command {t!r} (use absolute "
                        f"M L H V C Z A only)")
    return None


def bbox_of_d(d):
    """Approximate bounds of absolute M/L/H/V/C/Z data (A: endpoints only)."""
    toks = _TOKEN.findall(d)
    xs, ys = [], []
    cmd, nums = None, []

    def flush():
        if cmd in ("M", "L", "C"):
            for i in range(0, len(nums) - 1, 2):
                xs.append(nums[i]); ys.append(nums[i + 1])
        elif cmd == "H":
            xs.extend(nums)
        elif cmd == "V":
            ys.extend(nums)
        elif cmd == "A":
            for i in range(0, len(nums) - 6, 7):
                xs.append(nums[i + 5]); ys.append(nums[i + 6])
    for t in toks:
        if t.isalpha():
            flush(); cmd, nums = t, []
        else:
            nums.append(float(t))
    flush()
    if not xs or not ys:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def path_element(d, fill="#4C6FFF", fill_opacity=1.0, stroke=None,
                 stroke_width=0.0, stroke_opacity=1.0):
    """Returns (element, additional_entry) in the app's own layout."""
    from . import core
    bb = bbox_of_d(d) or (0, 0, 0, 0)
    sw = float(stroke_width)
    pid = str(uuid.uuid4())
    el = {"path": {
        "id": pid, "x": 0.0, "y": 0.0,
        "width": round(bb[2] + sw / 2, 3), "height": round(bb[3] + sw / 2, 3),
        "stroke": stroke or fill, "stroke-width": sw,
        "stroke-opacity": float(stroke_opacity) if sw > 0 else 0.0,
        "stroke-miter-limit": 10.0,
        "lineshape-start": "round", "lineshape-end": "round",
        "lineshape-join": "round",
        "fill": fill, "fill-opacity": float(fill_opacity),
        "data": d, "matrix": "1,0,0,0,1,0,0,0,1"}}
    return el, core._add(pid)
