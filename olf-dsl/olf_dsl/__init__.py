"""olf_dsl — YAML DSL to myViewBoard .olf compiler.

Usage:
    from olf_dsl import build_file
    warnings = build_file("spec.yaml", "out.olf")
"""
import os

from . import core, expand, spec, templates, validate

__version__ = "0.1.0"


def build_string(yaml_text, spec_dir="."):
    """YAML text -> (content_dict, extra_files, warnings). Raises
    spec.SpecError / ValueError / FileNotFoundError on build errors."""
    normalized = spec.load_spec(yaml_text)
    return expand.build(normalized, spec_dir=spec_dir)


def pick_dialect(out_path, dialect=None):
    """None/'auto' -> 'vnext' for an .olfx path, else 'legacy'."""
    if dialect in (None, "auto"):
        return "vnext" if str(out_path).lower().endswith(".olfx") else "legacy"
    if dialect not in ("legacy", "vnext"):
        raise ValueError(f"unknown dialect {dialect!r} (legacy | vnext | auto)")
    return dialect


def build_file(spec_path, out_path, thumbnails=False, thumb_width=480,
               dialect=None, keep_rtf=False, path_points=False,
               curve_form="path", p3d_form="baked"):
    """Build spec file -> .olf / .olfx. Returns list of warnings. Raises on error;
    no file is written when a build error occurs.

    thumbnails=True adds thumbnails/<page-id>.png per page (optional --
    myViewBoard does not require them; see olf_dsl/thumbnails.py).

    dialect: 'legacy' | 'vnext' | None/'auto' (vnext when out_path ends .olfx).
    vnext is the myViewBoard-for-macOS shape (olf_dsl/vnext.py). OLFX is NOT
    public: only the Mac app opens it; Windows and Android do not list it.
    keep_rtf: vnext only -- keep the RTF custom-data on text boxes (test knob).
    path_points: vnext only -- also write `points` on simple closed paths (test knob)."""
    with open(spec_path, encoding="utf-8") as f:
        text = f.read()
    content, extra, warnings = build_string(
        text, spec_dir=os.path.dirname(os.path.abspath(spec_path)))
    errors = validate.validate_content(content)
    if errors:
        raise RuntimeError("Internal validation failed (engine bug):\n"
                           + "\n".join(errors))
    warnings = warnings + validate.check_overlap(content)
    extra = dict(extra or {})
    if thumbnails:
        from . import thumbnails as _thumbs   # renders from the legacy dict
        extra.update(_thumbs.render_thumbnails(content, extra, width=thumb_width))
    if pick_dialect(out_path, dialect) == "vnext":
        from . import vnext
        content, notes = vnext.to_vnext(content, keep_rtf=keep_rtf,
                                         path_points=path_points,
                                         curve_form=curve_form,
                                         p3d_form=p3d_form)
        bad = vnext.check_vnext(content)
        if bad:
            raise RuntimeError("Internal vnext check failed (engine bug):\n"
                               + "\n".join(bad))
        warnings = warnings + ["vnext: " + n for n in notes]
    core.write_olf(content, out_path, extra_files=extra)
    return warnings
