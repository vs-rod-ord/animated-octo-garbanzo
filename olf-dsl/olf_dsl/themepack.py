"""Theme packs: whole sets of YAML templates drawn in one design's own composition.

A pack is a folder `olf_dsl/themes/<name>/` holding `theme.yaml` plus any number of
`<template>.yaml` files.  Unlike a skin (colour/surface hooks on the shared claude_* layouts),
a pack's templates are written from scratch, so composition, scale, alignment, chrome and
ornament belong to the design.  Opt in by naming a pack template; nothing else changes.

theme.yaml
  name, description
  palette: default claude_style palette (name or alias) the pack's colours derive from
  fonts:   {display, body}  the design's own pair; the `font:` param may swap them
  algorithm: how roles are derived from a palette (only `two_surface` so far)
  mix_a / mix_b: optional overrides of the tint ratios (see TWO_SURFACE)

Every pack template receives (in addition to its own params):
  palette / theme   palette name or alias; empty = the pack default.   font   font set name.
  surface           a | b           which of the pack's two surfaces this page sits on.
  colour roles      c_bg c_display c_head c_body c_cap c_sub c_chrome c_label c_numeral c_rule c_foot
                    c_hi c_fill c_fill_dim (current surface); ca_<role> / cb_<role> = the same set
                    for surface A / B (for split pages)
  pnum ("07" or the `num` param), pcount ("07 / 16" or the `counter` param)
  font_display, font_body
  is_a / is_b, has_<param> / no_<param> for every param
  num_auto ("07"), counter_auto ("07 / 16") from the page's position in the deck
"""
import os

THEMES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "themes")

#: Tint ratios: fraction of the *ink* colour mixed into the surface (surface A), or of the cream
#: text colour mixed into the dark surface (surface B).  Measured from the original Broadside.
TWO_SURFACE = {
    "mix_a": {"body": 0.72, "cap": 0.62, "sub": 0.50, "chrome": 0.45, "label": 0.45,
              "num": 0.20, "rule": 0.14, "foot": 0.30},
    "mix_b": {"cap": 0.52, "sub": 0.28, "rule": 0.065},
}


def _rgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def mix(fg, bg, a):
    """Pre-composited tint: `fg` at opacity `a` over `bg` (OLF alpha is unconfirmed)."""
    f, b = _rgb(fg), _rgb(bg)
    return "#" + "".join(f"{round(x * a + y * (1 - a)):02X}" for x, y in zip(f, b))


def _lum(h):
    def ch(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(c) for c in _rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def load_packs():
    """-> {pack_name: {"meta": dict, "dir": path, "templates": {template_name: path}}}"""
    import yaml
    packs = {}
    if not os.path.isdir(THEMES_DIR):
        return packs
    for name in sorted(os.listdir(THEMES_DIR)):
        d = os.path.join(THEMES_DIR, name)
        meta_path = os.path.join(d, "theme.yaml")
        if not os.path.isfile(meta_path):
            continue
        with open(meta_path, encoding="utf-8") as f:
            meta = yaml.safe_load(f) or {}
        tpls = {fn[:-5]: os.path.join(d, fn) for fn in sorted(os.listdir(d))
                if fn.endswith(".yaml") and fn != "theme.yaml"}
        packs[name] = {"meta": meta, "dir": d, "templates": tpls}
    return packs


def _surface_roles(prefix_roles, ink, cream, a, b, meta):
    ma = dict(TWO_SURFACE["mix_a"]); ma.update(meta.get("mix_a") or {})
    mb = dict(TWO_SURFACE["mix_b"]); mb.update(meta.get("mix_b") or {})
    A = {"bg": a, "display": ink, "head": ink,
         "body": mix(ink, a, ma["body"]), "cap": mix(ink, a, ma["cap"]), "sub": mix(ink, a, ma["sub"]),
         "chrome": mix(ink, a, ma["chrome"]), "label": mix(ink, a, ma["label"]),
         "numeral": mix(ink, a, ma["num"]), "rule": mix(ink, a, ma["rule"]),
         "foot": mix(ink, a, ma["foot"]), "hi": ink, "fill": ink, "fill_dim": mix(ink, a, 0.8)}
    B = {"bg": b, "display": a, "head": cream, "body": cream,
         "cap": mix(cream, b, mb["cap"]), "sub": mix(cream, b, mb["sub"]),
         "chrome": mix(cream, b, mb["cap"]), "label": a, "numeral": a,
         "rule": mix(cream, b, mb["rule"]), "foot": mix(cream, b, mb["cap"]), "hi": a, "fill": a,
         "fill_dim": mix(cream, b, 0.14)}
    return A, B


def _common(out, resolved, meta):
    """Fonts (font_<role> for every role the pack names), page numbers, has_/no_/up_ helpers."""
    from . import claude_style as cs
    fonts = dict(meta.get("fonts") or {})
    fonts.update(cs.resolve_font(resolved.get("font")))
    for k, v in fonts.items():
        out["font_" + k] = v
    out.setdefault("font_display", "Segoe UI")
    out.setdefault("font_body", out["font_display"])
    out.setdefault("font_hand", out["font_body"])
    n, total = cs.PAGE_CTX.get("n", 1), cs.PAGE_CTX.get("total", 1)
    out["num_auto"] = f"{n:02d}"
    out["counter_auto"] = f"{n:02d} / {total:02d}"
    out["pnum"] = str(resolved.get("num") or out["num_auto"])
    out["pcount"] = str(resolved.get("counter") or out["counter_auto"])
    for k in list(resolved):
        v = resolved[k]
        out["has_" + k] = bool(v)
        out["no_" + k] = not v
        if isinstance(v, str):
            out["up_" + k] = v.upper()
    for i in range(1, 9):                           # checklist rows: item i present and open / done
        has_it = bool(resolved.get(f"i{i}"))
        out[f"it_open_{i}"] = has_it and not resolved.get(f"d{i}")
        out[f"it_done_{i}"] = has_it and bool(resolved.get(f"d{i}"))


def _hls_note(base_hex, k):
    import colorsys
    r, g, b = (c / 255 for c in _rgb(base_hex))
    h, l, sat = colorsys.rgb_to_hls(r, g, b)
    r, g, b = colorsys.hls_to_rgb((h + 0.19 * k) % 1.0, 0.78, 0.85)
    return "#%02X%02X%02X" % (round(r * 255), round(g * 255), round(b * 255))


def _scatter_params(meta, resolved, tpl_name):
    """Scatterbrain-style packs: three page backgrounds (desk / cream / warm), paper, ink, pins and five
    note colours.  The pack's own palette uses the exact colours in theme.yaml `colors`; any other palette
    derives them (ink/paper from its light variant, notes by rotating its accent hue)."""
    from . import claude_style as cs
    pal_name = cs.resolve_palette(resolved.get("palette") or resolved.get("theme") or meta.get("palette"))
    if pal_name not in cs.PALETTES:
        raise ValueError(f"template {tpl_name}: unknown palette {pal_name!r}")
    col = dict(meta["colors"])
    notes = dict(col.pop("notes"))
    if pal_name != cs.resolve_palette(meta.get("palette")):
        lt = cs.PALETTES[pal_name]["light"]
        acc = lt["acc_big"]
        col.update(cream=lt["bg"], warm=mix(lt["fg"], lt["bg"], 0.05), desk=mix(lt["fg"], lt["bg"], 0.16),
                   paper="#FFFFFF", ink=lt["fg"], muted=lt["muted"], line=lt["line"],
                   gray=mix(lt["fg"], lt["bg"], 0.10))
        notes = {"yellow": _hls_note(acc, 0), "blue": _hls_note(acc, 1), "pink": _hls_note(acc, 2), "green": _hls_note(acc, 3),
                 "orange": _hls_note(acc, 4)}
    surface = str(resolved.get("surface") or "cream").lower()
    if surface not in ("desk", "cream", "warm"):
        raise ValueError(f"template {tpl_name}: surface must be desk, cream or warm")
    out = dict(resolved)
    out["c_bg"] = col[surface]
    for k, v in col.items():
        out["c_" + k] = v
    for k, v in notes.items():
        out["c_" + k + "_note"] = v
    out["c_note_text"] = col["ink"]
    _common(out, resolved, meta)
    return out


def _pastel_params(meta, resolved, tpl_name):
    """Daisy-days-style packs: pastel page colours (`surface:` names one), white outlined cards, an accent set.
    Own palette: exact colours from theme.yaml.  Other palettes: accents by rotating the palette accent hue,
    page colours as pastel tints of those accents, ink/cream from its light variant."""
    from . import claude_style as cs
    pal_name = cs.resolve_palette(resolved.get("palette") or resolved.get("theme") or meta.get("palette"))
    if pal_name not in cs.PALETTES:
        raise ValueError(f"template {tpl_name}: unknown palette {pal_name!r}")
    col = dict(meta["colors"])
    bgs = dict(col.pop("bgs"))
    accents = dict(col.pop("accents"))
    if pal_name != cs.resolve_palette(meta.get("palette")):
        lt = cs.PALETTES[pal_name]["light"]
        acc = lt["acc_big"]
        names = list(accents)
        accents = {n: _hls_note(acc, k) for k, n in enumerate(names)}
        col.update(ink=lt["fg"], muted=lt["muted"], paper="#FFFFFF")
        bgs = {n: mix(accents.get(n if n in accents else "red"), "#FFFFFF", 0.45) for n in bgs}
        bgs["cream"] = lt["bg"]
    surface = str(resolved.get("surface") or "cream").lower()
    if surface not in bgs:
        raise ValueError(f"template {tpl_name}: surface must be one of {sorted(bgs)}")
    out = dict(resolved)
    out["c_bg"] = bgs[surface]
    for k, v in col.items():
        out["c_" + k] = v
    for k, v in accents.items():
        out["c_" + k] = v
    for k, v in bgs.items():
        out["c_bg_" + k] = v
    _common(out, resolved, meta)
    return out


def _hls_sat(base_hex, k):
    """Saturated rainbow colour k steps (60 degrees each) around the hue wheel from base_hex."""
    import colorsys
    r, g, b = (c / 255 for c in _rgb(base_hex))
    h, l, sat = colorsys.rgb_to_hls(r, g, b)
    r, g, b = colorsys.hls_to_rgb((h + k / 6.0) % 1.0, 0.52, 0.68)
    return "#%02X%02X%02X" % (round(r * 255), round(g * 255), round(b * 255))


def _chroma_params(meta, resolved, tpl_name):
    """Sakura-chroma-style packs: cream page, brown ink, six saturated rainbow colours (red orange yellow green
    blue pink) used for stripe bundles, circle clusters and chart cells.  `surface:` is cream | paper | dark.
    Own palette: exact colours.  Other palette: rainbow by hue rotation from its accent, ink/cream from it."""
    from . import claude_style as cs
    pal_name = cs.resolve_palette(resolved.get("palette") or resolved.get("theme") or meta.get("palette"))
    if pal_name not in cs.PALETTES:
        raise ValueError(f"template {tpl_name}: unknown palette {pal_name!r}")
    col = dict(meta["colors"])
    rainbow = dict(col.pop("rainbow"))
    if pal_name != cs.resolve_palette(meta.get("palette")):
        lt = cs.PALETTES[pal_name]["light"]
        rainbow = {n: _hls_sat(lt["acc_big"], k) for k, n in enumerate(rainbow)}
        col.update(ink=lt["fg"], muted=lt["muted"], cream=lt["bg"], paper=mix("#FFFFFF", lt["bg"], 0.5))
    surface = str(resolved.get("surface") or "cream").lower()
    if surface not in ("cream", "paper", "dark"):
        raise ValueError(f"template {tpl_name}: surface must be cream, paper or dark")
    out = dict(resolved)
    ink, cream = col["ink"], col["cream"]
    if surface == "dark":
        out.update(c_bg=ink, c_ink=cream, c_muted=mix(cream, ink, 0.65), c_paper=ink, c_cream=ink)
    else:
        out.update(c_bg=cream if surface == "cream" else col["paper"], c_ink=ink, c_muted=col["muted"],
                   c_paper=col["paper"], c_cream=cream)
    for k, v in rainbow.items():
        out["c_" + k] = v
    _common(out, resolved, meta)
    out["font_mono"] = dict(meta.get("fonts") or {}).get("mono", out["font_body"])
    return out


def _tiles_params(meta, resolved, tpl_name):
    """Neo-grid-bold-style packs: bento tiles (paper / dark / hi-vis accent) on a light or dark page.
    `surface:` is light | dark (page colour only).  Roles c_page c_ink c_paper c_dark c_hi c_muted.
    Own palette: exact colours.  Other palette: ink/paper from its light variant, accent = its accent
    (lightened until ink text on it reaches contrast 4.5)."""
    from . import claude_style as cs
    pal_name = cs.resolve_palette(resolved.get("palette") or resolved.get("theme") or meta.get("palette"))
    if pal_name not in cs.PALETTES:
        raise ValueError(f"template {tpl_name}: unknown palette {pal_name!r}")
    col = dict(meta["colors"])
    if pal_name != cs.resolve_palette(meta.get("palette")):
        lt = cs.PALETTES[pal_name]["light"]
        ink = lt["fg"]
        hi = lt["acc_big"]
        for _ in range(8):
            if contrast(ink, hi) >= 4.5:
                break
            hi = mix("#FFFFFF", hi, 0.25)
        paper = mix("#FFFFFF", lt["bg"], 0.55)
        col.update(ink=ink, hi=hi, paper=paper, dark=mix("#FFFFFF", ink, 0.08), muted=lt["muted"],
                   page=mix(ink, lt["bg"], 0.07))
    surface = str(resolved.get("surface") or "light").lower()
    if surface not in ("light", "dark"):
        raise ValueError(f"template {tpl_name}: surface must be light or dark")
    out = dict(resolved)
    for k, v in col.items():
        out["c_" + k] = v
    if surface == "dark":
        out["c_page"] = col["ink"]
    _common(out, resolved, meta)
    out["font_mono"] = dict(meta.get("fonts") or {}).get("mono", out["font_body"])
    return out


def surfaces(meta):
    """The `surface:` values a pack accepts (what each algorithm's params function checks)."""
    alg = meta.get("algorithm")
    if alg == "scatter":
        return ["desk", "cream", "warm"]
    if alg == "pastel":
        return list((meta.get("colors") or {}).get("bgs") or {})
    if alg == "chroma":
        return ["cream", "paper", "dark"]
    if alg == "tiles":
        return ["light", "dark"]
    return ["a", "b"]


def describe(name):
    """Summary of one pack for the MCP `list_themes` tool (None if unknown)."""
    from . import claude_style as cs
    pack = load_packs().get(name)
    if not pack:
        return None
    meta = pack["meta"]
    fonts = dict(meta.get("fonts") or {})
    return {"description": " ".join(str(meta.get("description", "")).split()),
            "default_palette": meta.get("palette"), "fonts": fonts, "surfaces": surfaces(meta),
            "template_count": len(pack["templates"]), "templates": sorted(pack["templates"]),
            "swap_palettes": sorted(cs.PALETTES)}


def pack_params(pack, resolved, tpl_name):
    """Add the pack's palette roles, fonts and helper booleans to a template's resolved params."""
    from . import claude_style as cs
    meta = pack["meta"]
    if meta.get("algorithm") == "scatter":
        return _scatter_params(meta, resolved, tpl_name)
    if meta.get("algorithm") == "pastel":
        return _pastel_params(meta, resolved, tpl_name)
    if meta.get("algorithm") == "chroma":
        return _chroma_params(meta, resolved, tpl_name)
    if meta.get("algorithm") == "tiles":
        return _tiles_params(meta, resolved, tpl_name)
    pal_name = resolved.get("palette") or resolved.get("theme") or meta.get("palette")
    pal_name = cs.resolve_palette(pal_name)
    if pal_name not in cs.PALETTES:
        raise ValueError(f"template {tpl_name}: unknown palette {pal_name!r}")
    dark = cs.PALETTES[pal_name]["dark"]
    a, b, cream = dark["acc_big"], dark["bg"], dark["fg"]
    ink = b if contrast(b, a) >= 3.0 else cream
    A, B = _surface_roles(None, ink, cream, a, b, meta)

    surface = str(resolved.get("surface") or "a").lower()
    if surface not in ("a", "b"):
        raise ValueError(f"template {tpl_name}: surface must be 'a' or 'b'")
    cur = A if surface == "a" else B
    out = dict(resolved)
    for k, v in cur.items():
        out["c_" + k] = v
    for k, v in A.items():
        out["ca_" + k] = v
    for k, v in B.items():
        out["cb_" + k] = v
    out["is_a"] = surface == "a"
    out["is_b"] = surface == "b"

    _common(out, resolved, meta)
    ch = resolved.get("chrome", True)
    ch = ch not in (False, 0, None, "", "false", "False", "no", "off", "0")
    out["chrome_a"] = ch and out["is_a"]
    out["chrome_b"] = ch and out["is_b"]
    for p in ("label", "brand", "author"):
        has = bool(resolved.get(p))
        out[f"chrome_a_{p}"] = out["chrome_a"] and has
        out[f"chrome_b_{p}"] = out["chrome_b"] and has
    for i in range(1, 9):                           # checklist rows: item i present and open / done
        has_it = bool(resolved.get(f"i{i}"))
        out[f"it_open_{i}"] = has_it and not resolved.get(f"d{i}")
        out[f"it_done_{i}"] = has_it and bool(resolved.get(f"d{i}"))
    hi = str(resolved.get("hi", ""))
    for i in range(1, 9):
        hv = bool(resolved.get(f"v{i}"))
        out[f"hi_{i}"] = hi == str(i)
        out[f"nhi_{i}"] = hi != str(i)
        out[f"hi_v{i}"] = hv and hi == str(i)       # value i present and highlighted
        out[f"nhi_v{i}"] = hv and hi != str(i)      # value i present, not highlighted
    # the other surface's colours (for split pages: this page's side vs the panel)
    other = B if surface == "a" else A
    for k, v in other.items():
        out["co_" + k] = v
    return out
