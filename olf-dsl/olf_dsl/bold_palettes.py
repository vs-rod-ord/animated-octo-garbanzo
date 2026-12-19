"""Colour-only ports of the dreamid27/frontend-slides bold-template-pack design
systems (31 beyond the three hand-tuned ones in claude_style.PALETTES).

Each entry gives the two surfaces' anchor colours; every role the claude_*
builders need is derived here:
  soft = fg, line = fg@16% (light) / @20% (dark), ghost = fg@7%, panel = fg@5%
  (or given), muted = fg@62% pushed toward fg until >= 4.5:1, acc_small = acc
  pushed toward fg until >= 4.5:1 (acc_big stays pure: display sizes only).
Fonts are NOT ported (the pack's faces are not bundled in myViewBoard).

entry = slug: (light bg, light fg, light accent, dark bg, dark fg, dark accent[, light panel])
"""

SOURCES = {
    "8-bit-orbit": ("#E2D5F2", "#0A0E27", "#F0A6CA", "#0A0E27", "#FFFFFF", "#5EDCF4"),
    "biennale-yellow": ("#E9E5DB", "#1B2566", "#E26B4A", "#1B2566", "#E9E5DB", "#F1EE2E"),
    "block-frame": ("#FFFDF5", "#000000", "#FE90E8", "#000000", "#FFFDF5", "#F7CB46", "#C0F7FE"),
    "blue-professional": ("#FDFAE7", "#111111", "#1E2BFA", "#10123A", "#FDFAE7", "#7C86FF"),
    "bold-poster": ("#F5F2EF", "#1C1410", "#D8000F", "#1C1410", "#F5F2EF", "#E8323F"),
    "broadside": ("#F0ECE5", "#111111", "#E85D26", "#111111", "#F0ECE5", "#E85D26"),
    "capsule": ("#F5F5F0", "#1A1A1A", "#E85D4E", "#1A1A1A", "#F5F5F0", "#C4D94E", "#E8E2F4"),
    "cartesian": ("#EDE8E0", "#1A1A1A", "#8A8178", "#24211D", "#EDE8E0", "#B8B0A4"),
    "cobalt-grid": ("#F0EBDE", "#1F2BE0", "#5560E5", "#1520B8", "#F0EBDE", "#B9BEFF"),
    "coral": ("#F5F0E8", "#1A1A1A", "#E85D5D", "#1A1A1A", "#F5F0E8", "#E85D5D"),
    "creative-mode": ("#EFE9D9", "#0F0F0F", "#E85A1F", "#0F0F0F", "#EFE9D9", "#F5C518"),
    "daisy-days": ("#F5F0E6", "#2D2D2D", "#7ECDC0", "#24403B", "#F5F0E6", "#F7C8D4"),
    "editorial-tri-tone": ("#F8EFD2", "#7A1F35", "#F2B6C6", "#7A1F35", "#F6EBD0", "#F2B6C6"),
    "emerald-editorial": ("#F1E9D6", "#0F1A5C", "#25B377", "#0F1A5C", "#F1E9D6", "#3CD896"),
    "grove": ("#E8E4D6", "#192B1B", "#C8524A", "#192B1B", "#D4CFBF", "#E0786F"),
    "long-table": ("#FAF1E2", "#8E2D1F", "#B53D2A", "#3A1510", "#FAF1E2", "#E8845F"),
    "mat": ("#EDE6D0", "#1E2820", "#C07030", "#232E26", "#F0E8D2", "#D98A4A"),
    "monochrome": ("#FAFADF", "#1A1A16", "#8A8A80", "#1A1A16", "#FAFADF", "#B5B5A5"),
    "neo-grid-bold": ("#F5F4EF", "#0A0A0A", "#E6FF3D", "#1A1A1A", "#F5F4EF", "#E6FF3D"),
    "peoples-platform": ("#F4E9D6", "#0E0E14", "#E83A2A", "#2C2CDC", "#F4E9D6", "#F2A03A"),
    "pin-and-paper": ("#EFE56A", "#1F3A8A", "#C2342B", "#0E1430", "#F8F1D6", "#EFE56A"),
    "pink-script": ("#F5EDF1", "#0F0D11", "#ED3D8C", "#0F0D11", "#F5EDF1", "#FF66A8"),
    "playful": ("#F7DEC6", "#1A1A1A", "#C4622D", "#1A1A1A", "#F7DEC6", "#F0C8A0"),
    "raw-grid": ("#F5F5F5", "#0A0A0A", "#F2D4CF", "#0A0A0A", "#F5F5F5", "#F2D4CF", "#E5EDD6"),
    "retro-windows": ("#D4D0C8", "#000000", "#000080", "#000080", "#FFFFFF", "#5CB8FF", "#C0C0C0"),
    "retro-zine": ("#C8B99A", "#1A1A1A", "#008F4D", "#1A1A1A", "#F4EFE6", "#00A85D"),
    "sakura-chroma": ("#F1E6CB", "#3A2516", "#E5392A", "#3A2516", "#F1E6CB", "#F09131"),
    "scatterbrain": ("#FAF8F3", "#2D2A26", "#FFD43B", "#2D2A26", "#FAF8F3", "#FFE066"),
    "stencil-tablet": ("#E2DCC9", "#0A0A0A", "#EE7A2E", "#0A0A0A", "#F4EFE0", "#D8A93B"),
    "studio": ("#F5D200", "#1C1C1C", "#FFFFFF", "#1C1C1C", "#F5D200", "#FFFFFF"),
    "vellum": ("#F5F0D6", "#2A3870", "#3A7878", "#1F2858", "#E8D85C", "#6FC0C0"),
}


#: slug: (display, body) from the 20 families bundled with myViewBoard (Windows render
#: test 2026-10-12 confirmed all 20; on Android several are NOT bundled and fall back).
#: Mono stays Courier New for every palette. Open Sans / Roboto avoided (narrow wdth).
FONT_PAIRS = {
    "8-bit-orbit": ("Montserrat", "Inter"),
    "biennale-yellow": ("Playfair Display", "Inter"),
    "block-frame": ("Montserrat", "Inter"),
    "blue-professional": ("Inter", "Inter"),
    "bold-poster": ("Playfair Display", "Merriweather"),
    "broadside": ("Oswald", "Inter"),
    "capsule": ("Playfair Display", "Poppins"),
    "cartesian": ("Playfair Display", "Inter"),
    "cobalt-grid": ("Gelasio", "Inter"),
    "coral": ("Oswald", "Inter"),
    "creative-mode": ("Montserrat", "Inter"),
    "daisy-days": ("Nunito", "Nunito"),
    "editorial-tri-tone": ("Playfair Display", "Inter"),
    "emerald-editorial": ("Playfair Display", "Montserrat"),
    "grove": ("Playfair Display", "Raleway"),
    "long-table": ("Merriweather", "Poppins"),
    "mat": ("Poppins", "Lato"),
    "monochrome": ("Gelasio", "Raleway"),
    "neo-grid-bold": ("Montserrat", "Inter"),
    "peoples-platform": ("Merriweather", "Oswald"),
    "pin-and-paper": ("Comic Relief", "Nunito"),
    "pink-script": ("Playfair Display", "Inter"),
    "playful": ("Poppins", "Poppins"),
    "raw-grid": ("Noto Sans", "Noto Sans"),
    "retro-windows": ("Arimo", "Arimo"),
    "retro-zine": ("Oswald", "Inter"),
    "sakura-chroma": ("Oswald", "Raleway"),
    "scatterbrain": ("Comic Relief", "Merriweather"),
    "stencil-tablet": ("Oswald", "Inter"),
    "studio": ("Montserrat", "Inter"),
    "vellum": ("Playfair Display", "Lato"),
}


def _rgb(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def _hex(c):
    return "#%02X%02X%02X" % tuple(max(0, min(255, round(v))) for v in c)


def mix(fg, bg, a):
    return _hex([a * x + (1 - a) * y for x, y in zip(_rgb(fg), _rgb(bg))])


def _lum(h):
    f = lambda c: c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = [f(v / 255) for v in _rgb(h)]
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = sorted((_lum(a), _lum(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def _push(color, toward, bg, need=4.5):
    """Move `color` toward `toward` until it reaches `need`:1 on `bg`."""
    for i in range(41):
        c = mix(toward, color, i / 40)
        if contrast(c, bg) >= need:
            return c
    return toward


def _surface(bg, fg, acc, dark, panel=None):
    muted = _push(mix(fg, bg, 0.62), fg, bg)
    return {"bg": bg, "fg": fg, "soft": fg, "muted": muted,
            "line": mix(fg, bg, 0.20 if dark else 0.16),
            "panel": panel or mix(fg, bg, 0.07 if dark else 0.05),
            "ghost": mix(fg, bg, 0.08), "acc_big": acc,
            "acc_small": _push(acc, fg, bg), "rule": acc}


def build():
    out = {}
    for slug, v in SOURCES.items():
        lb, lf, la, db, df, da = v[:6]
        panel = v[6] if len(v) > 6 else None
        d, bd = FONT_PAIRS[slug]
        out[slug] = {"fonts": {"display": d, "body": bd},
                     "light": _surface(lb, lf, la, False, panel),
                     "dark": _surface(db, df, da, True)}
    return out
