"""Layer-1 templates: parameterized Layer-2 specs stored as YAML files.

One expansion path: template -> Layer-2 page spec -> engine. Substitution
rules:
- a string that is exactly "{{name}}" is replaced by the param value
  (any type — lists pass through intact, e.g. bullets items)
- strings containing "{{name}}" get string substitution
- an element carrying "_if": "name" is dropped when the param is falsy
- "theme: dark|light" resolves to theme_bg / theme_fg / theme_accent /
  theme_muted params usable inside templates
"""
import os
import re

import yaml

TEMPLATES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                             "templates")

THEMES = {
    "light": {"theme_bg": "#FFFFFF", "theme_fg": "#1A1A2E",
              "theme_accent": "#4F46E5", "theme_muted": "#666666"},
    "dark":  {"theme_bg": "#101827", "theme_fg": "#F3F4F6",
              "theme_accent": "#818CF8", "theme_muted": "#9CA3AF"},
    # Opt-in Claude-style palette (see claude_style.py). Listed so a YAML
    # template may also say `theme: claude-gray`; the claude_* builders read
    # their full palette from claude_style.PALETTES instead.
    "claude-gray": {"theme_bg": "#F3F2F2", "theme_fg": "#201F1D",
                    "theme_accent": "#B68235", "theme_muted": "#605D5D"},
    "claude-cream": {"theme_bg": "#FAF9F5", "theme_fg": "#141413",
                     "theme_accent": "#CC785C", "theme_muted": "#6B6A64"},
}

# Bold-pack palettes (signal, editorial-forest, soft-editorial): same treatment.
THEMES.update({
    "signal": {"theme_bg": "#F0ECE3", "theme_fg": "#1A2030",
               "theme_accent": "#C8A870", "theme_muted": "#5A6270"},
    "editorial-forest": {"theme_bg": "#EFE7D4", "theme_fg": "#1A1A17",
                         "theme_accent": "#D27E96", "theme_muted": "#5C5A4A"},
    "soft-editorial": {"theme_bg": "#F2EEDF", "theme_fg": "#2A241B",
                       "theme_accent": "#E1A4C2", "theme_muted": "#5C5345"},
})


def _register_bold():
    from . import claude_style
    for name, surf in claude_style.PALETTES.items():
        THEMES.setdefault(name, {"theme_bg": surf["light"]["bg"],
                                 "theme_fg": surf["light"]["fg"],
                                 "theme_accent": surf["light"]["acc_big"],
                                 "theme_muted": surf["light"]["muted"]})


_register_bold()
_PLACEHOLDER = re.compile(r"\{\{(\w+)\}\}")
_cache = {}


_PACKS = None

#: Params every theme-pack template accepts, on top of its own (see themepack.py).
PACK_COMMON = {"palette": {"default": ""}, "theme": {"default": ""}, "font": {"default": ""},
               "surface": {"default": ""}, "num": {"default": ""}, "counter": {"default": ""}}


def packs():
    global _PACKS
    if _PACKS is None:
        from . import themepack
        _PACKS = themepack.load_packs()
    return _PACKS


def _pack_of(name):
    for pname, pack in packs().items():
        if name in pack["templates"]:
            return pname, pack
    return None, None


def _load(name):
    # Python-built templates (opt-in styles) take no part in the YAML cache.
    from . import claude_style
    if name in claude_style.TEMPLATES:
        return claude_style.TEMPLATES[name]
    pname, pack = _pack_of(name)
    if pack is not None:
        if name not in _cache:
            with open(pack["templates"][name], encoding="utf-8") as f:
                tpl = yaml.safe_load(f)
            tpl["pack"] = pname
            params = dict(PACK_COMMON)
            params.update(tpl.get("params") or {})
            tpl["params"] = params
            _cache[name] = tpl
        return _cache[name]
    if name not in _cache:
        path = os.path.join(TEMPLATES_DIR, name + ".yaml")
        if not os.path.isfile(path):
            raise KeyError(name)
        with open(path, encoding="utf-8") as f:
            _cache[name] = yaml.safe_load(f)
    return _cache[name]


def available():
    from . import claude_style
    pack_names = [t for p in packs().values() for t in p["templates"]]
    names = sorted([f[:-5] for f in os.listdir(TEMPLATES_DIR)
                    if f.endswith(".yaml")] + list(claude_style.TEMPLATES) + pack_names)
    return {n: _load(n) for n in names}


def _resolve_params(tpl, params, where):
    errors = []
    resolved = {}
    declared = tpl.get("params", {})
    unknown = set(params) - set(declared)
    if unknown:
        errors.append(f"{where}: unknown param(s) {sorted(unknown)} "
                      f"(template accepts: {sorted(declared)})")
    for pname, pdef in declared.items():
        pdef = pdef or {}
        if pname in params:
            resolved[pname] = params[pname]
        elif "default" in pdef:
            resolved[pname] = pdef["default"]
        elif pdef.get("required"):
            errors.append(f"{where}: missing required param '{pname}'")
    if tpl.get("pack"):
        # theme-pack template: roles/fonts derive from the palette inside themepack.pack_params
        from . import themepack
        try:
            resolved = themepack.pack_params(packs()[tpl["pack"]], resolved, where)
        except ValueError as e:
            errors.append(str(e))
        return resolved, errors
    theme = resolved.get("theme", "light")
    if theme not in THEMES:
        errors.append(f"{where}: theme must be one of {sorted(THEMES)}")
    else:
        resolved.update(THEMES[theme])
    return resolved, errors


def _calc(expr):
    """Evaluate a template arithmetic string ("=715-200"): + - * / // %, min/max/round/abs, numbers
    and True/False (0/1).  Nothing else is allowed, so a template cannot run code."""
    import ast
    import operator as op
    bin_ops = {ast.Add: op.add, ast.Sub: op.sub, ast.Mult: op.mul, ast.Div: op.truediv,
               ast.FloorDiv: op.floordiv, ast.Mod: op.mod}
    funcs = {"min": min, "max": max, "round": round, "abs": abs}

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float, bool)):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in bin_ops:
            return bin_ops[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.USub, ast.UAdd)):
            v = ev(n.operand)
            return -v if isinstance(n.op, ast.USub) else +v
        if (isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id in funcs
                and not n.keywords):
            return funcs[n.func.id](*[ev(a) for a in n.args])
        raise ValueError(f"unsupported expression {expr!r}")

    try:
        v = ev(ast.parse(expr[1:].strip(), mode="eval"))
    except SyntaxError as e:
        raise ValueError(f"bad expression {expr!r}: {e}")
    if isinstance(v, float):
        v = round(v, 2)
        if v == int(v):
            v = int(v)
    return v


def _substitute(node, params):
    if isinstance(node, str):
        exact = _PLACEHOLDER.fullmatch(node)
        if exact:
            return params.get(exact.group(1), "")
        out = _PLACEHOLDER.sub(lambda m: str(params.get(m.group(1), "")), node)
        if out.startswith("="):
            return _calc(out)
        return out
    if isinstance(node, list):
        return [_substitute(item, params) for item in node]
    if isinstance(node, dict):
        return {k: _substitute(v, params) for k, v in node.items()}
    return node


def check(name, params, where):
    """Spec-validation hook: returns a list of error strings."""
    if not isinstance(name, str):
        return [f"{where}: 'template' must be a string"]
    try:
        tpl = _load(name)
    except KeyError:
        return [f"{where}: unknown template {name!r} "
                f"(available: {sorted(available())})"]
    if not isinstance(params, dict):
        return [f"{where}: 'params' must be a mapping"]
    resolved, errors = _resolve_params(tpl, params, where)
    if not errors and tpl.get("validate"):
        errors = tpl["validate"](resolved, where)
    return errors


def expand(name, params):
    """Template name + params -> Layer-2 page spec dict."""
    tpl = _load(name)
    resolved, errors = _resolve_params(tpl, params, f"template {name}")
    if errors:
        raise ValueError("\n".join(errors))
    if tpl.get("builder"):
        page = tpl["builder"](resolved)
    else:
        page = _substitute(tpl["page"], resolved)
    page["elements"] = [
        {k: v for k, v in el.items() if k != "_if"}
        for el in page.get("elements", [])
        if "_if" not in el or resolved.get(el["_if"])
    ]
    return page
