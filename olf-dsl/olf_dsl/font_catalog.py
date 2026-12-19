#!/usr/bin/env python3
"""Font-name resolution and substitution, using myViewBoard's own font catalog.

`data/google_fonts_catalog.json` is lifted verbatim from the app package
(`olfparser/_internal/data/google_fonts_catalog.json`, myViewBoard 3.4.10.768),
which its PPTX importer uses to reason about font names. 1937 Google families,
each with a category (sans-serif / serif / display / handwriting / monospace),
an italic-available flag, and a PANOSE vector.

Scope, so nobody over-trusts this:

* Being in the catalog does NOT mean the font renders. Neither does being
  bundled with myViewBoard -- measured 2026-07-29, 18 of its 20 bundled families
  fall back to Segoe UI. Fonts resolve against the locally installed Windows font
  collection. The catalog is a naming and classification index only.
* PANOSE is patchy. 937 of the 1937 entries had an all-zero vector and were
  dropped on import, so 995 remain with usable data. `category` is populated for
  every entry and is the reliable field.

The useful job this does is answering "a PPTX asked for Futura Bold -- what
should I actually set?" without guessing: look up the requested name, get its
category, and pick the nearest font in that category that will actually render,
preferring a PANOSE match when both sides have one.
"""
import json
import os

from . import font_metrics as fm

_DATA_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                          "data", "google_fonts_catalog.json")

with open(_DATA_PATH, "r", encoding="utf-8") as _fh:
    _CATALOG = json.load(_fh)["families"]

CATEGORIES = ("sans-serif", "serif", "display", "handwriting", "monospace")

#: Where to land when we know the category but have no better signal.
#: Rewritten 2026-07-29 to target Windows fonts, since bundled ones do not
#: render. Of our 24 families only 4 are Windows fonts, and by catalog category
#: they are 1 sans-serif (Segoe UI), 3 serif (Calibri is classed sans-serif;
#: Georgia and Times New Roman are serif) and nothing monospace, display or
#: handwriting. So monospace/display/handwriting requests cannot be honoured
#: from the safe set at all and land on Segoe UI -- a real loss of intent, but an
#: honest one, versus picking a bundled font that renders as Segoe UI anyway.
CATEGORY_FALLBACK = {
    "sans-serif": "Segoe UI",
    "serif": "Georgia",
    "monospace": "Segoe UI",
    "display": "Segoe UI",
    "handwriting": "Segoe UI",
}

#: Widely-used fonts that are not in the Google catalog at all. Without these a
#: PPTX asking for Consolas would fall all the way through to the non-portable
#: default instead of landing on the portable monospace.
NON_GOOGLE_CATEGORY = {
    "consolas": "monospace", "monaco": "monospace", "menlo": "monospace",
    "lucida console": "monospace", "andale mono": "monospace",
    "helvetica": "sans-serif", "helvetica neue": "sans-serif",
    "futura": "sans-serif", "avenir": "sans-serif", "gill sans": "sans-serif",
    "tahoma": "sans-serif", "verdana": "sans-serif", "segoe ui": "sans-serif",
    "trebuchet ms": "sans-serif", "franklin gothic": "sans-serif",
    "century gothic": "sans-serif", "candara": "sans-serif",
    "corbel": "sans-serif", "optima": "sans-serif",
    "garamond": "serif", "book antiqua": "serif", "palatino": "serif",
    "baskerville": "serif", "didot": "serif", "rockwell": "serif",
    "constantia": "serif", "bookman old style": "serif",
    "comic sans ms": "handwriting", "bradley hand": "handwriting",
    "brush script mt": "handwriting", "segoe script": "handwriting",
    "papyrus": "display", "impact": "display", "copperplate": "display",
    "wingdings": "display", "webdings": "display",
}

#: Metric-compatible clone pairs. NOTE the direction: this used to run
#: Calibri -> Carlito, on the theory that bundling made Carlito more reliable.
#: Measurement killed that -- bundled fonts do not render, so the swap turned a
#: font that works into one that silently falls back. Reversed 2026-07-29.
#: Metric-compatible clone pairs, as bundled-name -> Windows-name. Applied in
#: this direction a substitution both preserves line breaks AND moves to a font
#: that actually renders.
#:
#: Verified to 0.0000 advance-width difference because we hold both originals:
#: Carlito/Calibri and Tinos/Times New Roman. Documented but unverified locally
#: (no original to measure): Arimo/Arial, Cousine/Courier New, Caladea/Cambria.
#: Gelasio/Georgia matches horizontally only -- its hhea natural ratio differs
#: (1.2695 vs 1.1362), so line breaks hold but block heights shift.
METRIC_UPGRADES = {
    "Carlito": "Calibri",
    "Tinos": "Times New Roman",
    "Arimo": "Arial",
    "Cousine": "Courier New",
    "Caladea": "Cambria",
    "Gelasio": "Georgia",          # widths match; vertical metrics do not
}

_lookup = {}
for _name in _CATALOG:
    _lookup[_name.lower()] = _name
    _lookup[_name.lower().replace(" ", "")] = _name


def _strip_style(name):
    """Drop trailing weight/style words PPTX likes to bake into font names."""
    words = ("thin", "extralight", "ultralight", "light", "regular", "book",
             "medium", "semibold", "demibold", "bold", "extrabold", "black",
             "heavy", "italic", "oblique", "condensed", "narrow", "expanded",
             "mt", "ms")
    parts = name.replace("-", " ").split()
    while len(parts) > 1 and parts[-1].lower() in words:
        parts.pop()
    return " ".join(parts)


def catalog_entry(name):
    """Catalog record for a font name, tolerating case/spacing/style suffixes."""
    if not name:
        return None
    for candidate in (name, name.strip(), _strip_style(name.strip())):
        key = candidate.lower()
        hit = _lookup.get(key) or _lookup.get(key.replace(" ", ""))
        if hit:
            return dict(_CATALOG[hit], name=hit)
    return None


def category_of(name):
    """Category for a font name, or None if we have never heard of it.

    Checks the Google catalog first, then the hand-maintained list of common
    non-Google system fonts.
    """
    entry = catalog_entry(name)
    if entry:
        return entry["category"]
    if not name:
        return None
    for candidate in (name.strip(), _strip_style(name.strip())):
        cat = NON_GOOGLE_CATEGORY.get(candidate.lower())
        if cat:
            return cat
    return None


def _panose_distance(a, b):
    """Crude PANOSE distance, ignoring digits either side has left as 0."""
    pairs = [(x, y) for x, y in zip(a, b) if x and y]
    if not pairs:
        return None
    return sum(abs(x - y) for x, y in pairs) / len(pairs)


def resolve(name, safe_only=True):
    """Decide what font-family to actually write for a requested `name`.

    Returns a dict:
        family      -- the family to use
        will_render -- 'yes' | 'only-if-installed' | 'no'
        reason      -- how the decision was reached
        reflows     -- True if the substitution changes line breaks

    Rewritten 2026-07-29. The previous version preferred myViewBoard's *bundled*
    families on the assumption that shipping with the app made them reliable.
    Measurement showed the opposite -- bundled fonts do not render -- so it was
    downgrading fonts that worked (Calibri) to ones that silently fell back
    (Carlito). Now the preference runs the other way: land on a Windows/Office
    font wherever possible, using a metric-compatible clone when one exists so
    the swap does not reflow.

    Pass `safe_only=False` to keep the requested family even when it will only
    render on machines that have it installed.
    """
    base = _strip_style(name.strip()) if name else ""

    # Full name first, then with a weight/style suffix removed, so
    # "Poppins SemiBold" resolves to Poppins rather than falling to category
    # matching.
    known = fm.resolve_family(name) or (fm.resolve_family(base) if base else None)

    if known and fm.will_render(known) == "yes":
        return {"family": known, "will_render": "yes",
                "reason": "requested font ships with Windows", "reflows": False}

    if known and not safe_only:
        return {"family": known, "will_render": fm.will_render(known),
                "reason": "requested font kept (safe_only=False)",
                "reflows": False}

    # A bundled family with a metric-identical Windows twin: free upgrade.
    if known and known in METRIC_UPGRADES:
        twin = METRIC_UPGRADES[known]
        if twin in fm.ALL_FONTS and fm.will_render(twin) == "yes":
            return {"family": twin, "will_render": "yes",
                    "reason": "metric-compatible Windows twin of %s" % known,
                    "reflows": False}

    # A Windows font we lack a file for but can measure via a clone.
    proxy = fm.metrics_family(name)
    if proxy and fm.will_render(name) == "yes" and not known:
        return {"family": name.strip(), "will_render": "yes",
                "reason": "Windows font, metrics via %s" % proxy,
                "reflows": False}

    cat = category_of(name) or (category_of(known) if known else None)
    if cat is None:
        return {"family": fm.DEFAULT_FAMILY, "will_render": "yes",
                "reason": "unknown font, fell back to default", "reflows": True}

    entry = catalog_entry(name)
    candidates = [f for f in fm.SAFE_FONTS if category_of(f) == cat]

    best, best_d = None, None
    if entry and "panose" in entry:
        for cand in candidates:
            cand_entry = catalog_entry(cand)
            if cand_entry and "panose" in cand_entry:
                d = _panose_distance(entry["panose"], cand_entry["panose"])
                if d is not None and (best_d is None or d < best_d):
                    best, best_d = cand, d
    if best:
        return {"family": best, "will_render": "yes",
                "reason": "nearest %s by PANOSE among Windows fonts "
                          "(distance %.2f)" % (cat, best_d),
                "reflows": True}

    fallback = CATEGORY_FALLBACK.get(cat)
    if fallback and fallback in fm.ALL_FONTS:
        return {"family": fallback, "will_render": fm.will_render(fallback),
                "reason": "category default for %s" % cat, "reflows": True}

    return {"family": fm.DEFAULT_FAMILY, "will_render": "yes",
            "reason": "no safe match for %s" % cat, "reflows": True}


def has_italic(name):
    """Whether the catalog lists an italic for this family.

    Falls back to what the metrics table actually has, which is authoritative
    for the portable families.
    """
    known = fm.resolve_family(name)
    if known:
        return any("italic" in v for v in fm.variants(known))
    entry = catalog_entry(name)
    return bool(entry and entry["italic"])


def catalog_size():
    return len(_CATALOG)
