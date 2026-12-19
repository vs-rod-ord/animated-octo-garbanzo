"""CLI: python -m olf_dsl build|check|templates"""
import argparse
import sys

from . import build_string, build_file, spec, templates


def cmd_build(args):
    try:
        warnings = build_file(args.spec, args.out, thumbnails=args.thumbnails,
                              thumb_width=args.thumb_width,
                              dialect=args.dialect, keep_rtf=args.keep_rtf,
                              path_points=args.path_points,
                              curve_form=args.curve_form,
                              p3d_form=args.p3d_form)
    except spec.SpecError as exc:
        print("Spec errors:", file=sys.stderr)
        for e in exc.errors:
            print(f"  - {e}", file=sys.stderr)
        return 1
    except (ValueError, FileNotFoundError, RuntimeError) as exc:
        print(f"Build error: {exc}", file=sys.stderr)
        return 1
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    print(f"OK: wrote {args.out}" + (f" ({len(warnings)} warning(s))"
                                     if warnings else ""))
    return 0


def cmd_check(args):
    try:
        with open(args.spec, encoding="utf-8") as f:
            text = f.read()
        import os
        _, _, warnings = build_string(
            text, spec_dir=os.path.dirname(os.path.abspath(args.spec)))
    except spec.SpecError as exc:
        print("Spec errors:", file=sys.stderr)
        for e in exc.errors:
            print(f"  - {e}", file=sys.stderr)
        return 1
    except (ValueError, FileNotFoundError) as exc:
        print(f"Build error: {exc}", file=sys.stderr)
        return 1
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)
    print("OK: spec is valid" + (f" ({len(warnings)} warning(s))"
                                 if warnings else ""))
    return 0


def cmd_inspect(args):
    """Run the OLF-level validator against an existing .olf file.

    Worth having separately from `check`, which only ever sees a spec: the
    table, animation and link rules exist to catch things produced OUTSIDE the
    engine -- a `raw:` passthrough, a post-processing script, or a file that has
    been through myViewBoard and come back. Those are exactly the files the
    engine never gets to see.
    """
    from . import core, validate
    try:
        content = core.read_olf(args.file)
    except (OSError, ValueError) as exc:
        print(f"Cannot read {args.file}: {exc}", file=sys.stderr)
        return 1

    olf = content.get("olf", {})
    if olf.get("schema-version") not in (None, 1, "1"):
        # vnext (.olfx or Mac-saved .olf): the legacy validator's rules (matrix,
        # wrapped backgrounds, ...) do not apply
        from . import vnext
        errors = vnext.check_vnext(content)
        n = sum(len(p["page"]["elements"]) for p in olf.get("pageset", []))
        print(f"{args.file}: vnext schema {olf.get('schema-version')!r}, "
              f"{len(olf.get('pageset', []))} page(s), {n} element(s)")
        for e in errors:
            print(f"  error: {e}", file=sys.stderr)
        if not errors:
            print("OK: vnext structurally consistent")
        return 1 if errors else 0
    errors = validate.validate_content(content)
    warnings = validate.check_element_warnings(content) + \
        validate.check_overlap(content)
    pages = olf.get("pageset", [])
    n_anim = sum(1 for a in olf.get("additional", [])
                 if "animation-container" in a.get("element", {}))
    n_tables = sum(1 for p in pages
                   for e in p.get("page", p).get("elements", [])
                   if "table" in e)
    print(f"{args.file}: {len(pages)} page(s), "
          f"{len(olf.get('links', []))} link(s), "
          f"{n_anim} animated element(s), {n_tables} table(s)")
    unit_lines, unit_info = validate.describe_font_size_units(content)
    for line in unit_lines:
        print("  " + line)
    for e in errors:
        print(f"  error: {e}", file=sys.stderr)
    for w in warnings:
        print(f"  warning: {w}", file=sys.stderr)
    if not errors:
        print("OK: structurally valid" + (f" ({len(warnings)} warning(s))"
                                         if warnings else ""))
    return 1 if errors else 0


def cmd_templates(_args):
    for name, tpl in templates.available().items():
        params = ", ".join(
            p + ("" if (d or {}).get("required") else "?")
            for p, d in tpl.get("params", {}).items())
        print(f"{name:16s} {tpl.get('description', '')}")
        print(f"{'':16s} params: {params}")
    return 0


def main():
    ap = argparse.ArgumentParser(prog="olf_dsl",
                                 description="YAML DSL -> myViewBoard .olf")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="build spec -> .olf (validates output)")
    b.add_argument("spec")
    b.add_argument("-o", "--out", required=True)
    b.add_argument("--thumbnails", action="store_true",
                   help="embed a rendered thumbnails/<page-id>.png per page")
    b.add_argument("--thumb-width", type=int, default=480,
                   help="thumbnail width in px (default 480)")
    b.add_argument("--dialect", choices=("auto", "legacy", "vnext"),
                   default="auto",
                   help="legacy .olf, or the macOS-only vnext shape. auto = "
                        "vnext when the output ends in .olfx (default)")
    b.add_argument("--keep-rtf", action="store_true",
                   help="vnext only: keep the RTF custom-data on text boxes "
                        "(test knob; native Mac files have none)")
    b.add_argument("--path-points", action="store_true",
                   help="vnext only: also write `points` on simple closed paths "
                        "(test knob)")
    b.add_argument("--curve-form", choices=("path", "arc", "auto"), default="path",
                   help="vnext only: curves as a quadratic path (confirmed, no "
                        "arrowheads), as Mac's own arc polyline (arrowheads, "
                        "unconfirmed) or auto (arc only when a curve has arrows)")
    b.add_argument("--p3d-form", choices=("baked", "corners"), default="baked",
                   help="vnext only: pseudo3D points = box corners with the legacy "
                        "half-stroke matrix folded in (baked) or the raw x,y box "
                        "(corners); unconfirmed, see examples/vnext t12")
    b.set_defaults(fn=cmd_build)
    c = sub.add_parser("check", help="parse + validate spec only")
    c.add_argument("spec")
    c.set_defaults(fn=cmd_check)
    i = sub.add_parser("inspect",
                       help="validate an existing .olf (incl. one myViewBoard "
                            "wrote)")
    i.add_argument("file")
    i.set_defaults(fn=cmd_inspect)
    t = sub.add_parser("templates", help="list templates and params")
    t.set_defaults(fn=cmd_templates)
    args = ap.parse_args()
    sys.exit(args.fn(args))


if __name__ == "__main__":
    main()
