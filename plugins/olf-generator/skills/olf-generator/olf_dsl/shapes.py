"""Shape-kind catalog: DSL kind name -> geometry generator.

Every kind here was observed in shapes_study/*.olf (native shape-tool
output); unknown kinds are build errors, never silently dropped.
"""
import math
import re

from . import core

# ---- flat polygon geometries (absolute points from a bounding box) --------

def _rect_pts(x, y, w, h):
    return [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]


def _triangle_pts(x, y, w, h):
    return [(x + w / 2, y), (x + w, y + h), (x, y + h)]


def _right_triangle_pts(x, y, w, h):
    return [(x, y), (x + w, y + h), (x, y + h)]


def _trapezoid_pts(x, y, w, h):
    inset = w * 0.25
    return [(x + inset, y), (x + w - inset, y), (x + w, y + h), (x, y + h)]


def _parallelogram_pts(x, y, w, h):
    skew = w * 0.25
    return [(x + skew, y), (x + w, y), (x + w - skew, y + h), (x, y + h)]


def _regular_polygon_pts(n, x, y, w, h):
    """Regular n-gon inscribed in the bbox, first vertex pointing up."""
    cx, cy, rx, ry = x + w / 2, y + h / 2, w / 2, h / 2
    return [(cx + rx * math.sin(2 * math.pi * i / n),
             cy - ry * math.cos(2 * math.pi * i / n)) for i in range(n)]


def _star_pts(x, y, w, h):
    """5-pointed star, 10 vertices + closing point (11 pairs, matching the
    native shape-tool export)."""
    cx, cy, rx, ry = x + w / 2, y + h / 2, w / 2, h / 2
    inner = 0.382
    pts = []
    for i in range(10):
        r = 1.0 if i % 2 == 0 else inner
        a = math.pi * i / 5
        pts.append((cx + rx * r * math.sin(a), cy - ry * r * math.cos(a)))
    pts.append(pts[0])
    return pts


_POLYGON_KINDS = {
    "rect": _rect_pts,
    "square": _rect_pts,
    "triangle": _triangle_pts,
    "right-triangle": _right_triangle_pts,
    "trapezoid": _trapezoid_pts,
    "parallelogram": _parallelogram_pts,
    "star": _star_pts,
}

_POLYGON_N = re.compile(r"^polygon-(\d+)$")

ALL_KINDS = (sorted(_POLYGON_KINDS) + ["circle", "oval", "quadrant",
             "rounded-rect", "polygon-N (N=3-12)"] + sorted(core.PSEUDO3D_TYPES))


def build_shape(kind, x, y, w, h, fill, stroke, stroke_width, custom_points=None,
                radius=None):
    """Returns (element, additional). Raises ValueError on unknown kind."""
    if custom_points is not None:
        return core.polygon([(float(px), float(py)) for px, py in custom_points],
                            fill=fill, stroke=stroke, stroke_width=stroke_width)

    if kind in _POLYGON_KINDS:
        return core.polygon(_POLYGON_KINDS[kind](x, y, w, h),
                            fill=fill, stroke=stroke, stroke_width=stroke_width)

    m = _POLYGON_N.match(kind or "")
    if m:
        n = int(m.group(1))
        if not 3 <= n <= 12:
            raise ValueError(f"polygon-N supports N=3..12, got {n}")
        return core.polygon(_regular_polygon_pts(n, x, y, w, h),
                            fill=fill, stroke=stroke, stroke_width=stroke_width)

    if kind == "circle":
        r = min(w, h) / 2
        return core.ellipse(x + w / 2, y + h / 2, r, r, fill=fill,
                            stroke=stroke, stroke_width=max(stroke_width, 1.0))
    if kind == "oval":
        return core.ellipse(x + w / 2, y + h / 2, w / 2, h / 2, fill=fill,
                            stroke=stroke, stroke_width=max(stroke_width, 1.0))
    if kind == "quadrant":
        return core.quadrant(x, y, w, h, fill=fill, stroke=stroke,
                             stroke_width=max(stroke_width, 1.0))
    if kind == "rounded-rect":
        # Default radius: 15% of the shorter side if the caller didn't ask
        # for a specific one. See core.make_rounded_rect() for the confirmed
        # AI-pen technique this uses (ported from root olf_core.py).
        r = radius if radius is not None else min(w, h) * 0.15
        return core.make_rounded_rect(x, y, w, h, r, fill=fill, stroke=stroke,
                                      stroke_width=stroke_width)
    if kind in core.PSEUDO3D_TYPES:
        return core.pseudo3dshape(kind, x, y, w, h, fill=fill, stroke=stroke,
                                  stroke_width=max(stroke_width, 1.0))

    raise ValueError(
        f"Unknown shape kind {kind!r}. Valid kinds: {', '.join(ALL_KINDS)}")
