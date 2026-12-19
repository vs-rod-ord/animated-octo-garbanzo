#!/usr/bin/env python3
"""OLF DSL MCP server — YAML spec in, validated .olf file out.

Replaces the v2 element-by-element server: clients now send a compact YAML
DSL spec (see DSL_SPEC.md / the dsl_reference tool) instead of full element
JSON. All layout math (font metrics, RTF, alignment, additional entries)
happens server-side.

Output directory rules (the v1 install-dir bug stays fixed):
  1. explicit output_path argument, if given
  2. $OLF_OUTPUT_DIR, if set
  3. ./generated_olf/ under the server process's cwd

Setup:
  pip install -r requirements.txt

Claude Desktop / Cowork config (absolute path):
  {
    "mcpServers": {
      "olf-dsl": {
        "command": "python",
        "args": ["/absolute/path/to/olf-dsl/mcp_server.py"],
        "env": {"OLF_OUTPUT_DIR": "/absolute/path/for/output"}
      }
    }
  }
"""
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

try:
    from fastmcp import FastMCP
except ImportError:
    print("ERROR: fastmcp not installed. Run: pip install -r requirements.txt",
          file=sys.stderr)
    sys.exit(1)

import olf_dsl
from olf_dsl import core, spec as dsl_spec, templates, validate
from olf_dsl import font_metrics as fm

BUNDLE_DIR = Path(__file__).parent


def _output_dir():
    env = os.environ.get("OLF_OUTPUT_DIR")
    return Path(env) if env else Path.cwd() / "generated_olf"


mcp = FastMCP(
    "OLF DSL",
    instructions="""Generate myViewBoard canvas files (.olf) from a compact
YAML DSL spec.

Typical flow:
1. Call dsl_reference once to learn the spec language (three layers:
   templates, semantic elements, raw passthrough). Call list_templates for
   the template catalog (the claude_* layouts are the designed templates).
2. Write a YAML spec. Prefer templates for standard slides; use semantic
   elements (text/bullets/shape/line/curve/image) for custom pages; drop to
   a raw content.json element only when nothing else fits.
3. Never specify text heights — the server computes them from real font
   glyph metrics. Prefer named anchors or auto-flow over hand-picked
   coordinates.
4. Call check_spec while iterating; call generate_olf when ready. Both
   return every error at once, with exact locations.
5. Report any warnings (overlaps, off-canvas content) to the user.""",
)


@mcp.tool()
def dsl_reference() -> str:
    """Return the full OLF DSL specification (markdown). Read this before
    writing your first spec in a session."""
    return (BUNDLE_DIR / "DSL_SPEC.md").read_text(encoding="utf-8")


def _template_info(tpl):
    return {
        "description": tpl.get("description", ""),
        "params": {
            p: ("required" if (d or {}).get("required")
                else f"default: {(d or {}).get('default')!r}")
            for p, d in tpl.get("params", {}).items()
        },
    }


@mcp.tool()
def list_templates(theme: str = "") -> dict:
    """List available Layer-1 templates with their parameters.

    With no argument: the general templates (title_slide, claude_* ...). Theme packs are not
    published yet, so list_themes returns an empty result.
    """
    packs = templates.packs()
    avail = templates.available()
    if theme:
        if theme not in packs:
            return {"error": f"unknown theme {theme!r}", "themes": sorted(packs)}
        return {n: _template_info(avail[n]) for n in sorted(packs[theme]["templates"])}
    in_pack = {t for p in packs.values() for t in p["templates"]}
    return {n: _template_info(t) for n, t in avail.items() if n not in in_pack}


@mcp.tool()
def list_themes() -> dict:
    """List the design theme packs. A pack is a complete set of page templates drawn in one design's own
    composition (not just colours): pick ONE pack for a whole deck so every page matches.

    Per pack: description, default palette and fonts, accepted `surface:` values, and template names.
    Use list_templates(theme="<pack>") for each template's parameters. Any template also accepts
    `palette:` (swap colours, see swap_palettes), `font:` (swap fonts) and `surface:` params."""
    from olf_dsl import themepack
    return {name: themepack.describe(name) for name in sorted(templates.packs())}


@mcp.tool()
def check_spec(spec_yaml: str) -> dict:
    """Parse and validate a YAML spec WITHOUT writing a file. Returns all
    errors and warnings at once. Use while iterating on a spec."""
    try:
        _, _, warnings = olf_dsl.build_string(spec_yaml,
                                              spec_dir=str(_output_dir()))
        return {"ok": True, "errors": [], "warnings": warnings}
    except dsl_spec.SpecError as exc:
        return {"ok": False, "errors": exc.errors, "warnings": []}
    except (ValueError, FileNotFoundError) as exc:
        return {"ok": False, "errors": [str(exc)], "warnings": []}


@mcp.tool()
def generate_olf(spec_yaml: str, filename: str = "output.olf",
                 output_path: str = None) -> dict:
    """Build a .olf file from a YAML DSL spec. Validates the spec AND the
    generated OLF structure; no file is written if there are errors.

    spec_yaml: the YAML spec (see dsl_reference).
    filename: output name; used when output_path is not given.
    output_path: full absolute path to write instead.
    Relative image src paths in the spec resolve against the output dir."""
    if output_path:
        out = Path(output_path)
    else:
        out = _output_dir() / (filename if filename.endswith(".olf")
                               else filename + ".olf")
    out.parent.mkdir(parents=True, exist_ok=True)
    try:
        content, extra, warnings = olf_dsl.build_string(
            spec_yaml, spec_dir=str(out.parent))
    except dsl_spec.SpecError as exc:
        return {"ok": False, "errors": exc.errors, "warnings": []}
    except (ValueError, FileNotFoundError) as exc:
        return {"ok": False, "errors": [str(exc)], "warnings": []}

    errors = validate.validate_content(content)
    if errors:
        return {"ok": False,
                "errors": ["internal validation failed (engine bug):"] + errors,
                "warnings": warnings}
    warnings = warnings + validate.check_overlap(content)
    core.write_olf(content, out, extra_files=extra)
    pages = len(content["olf"]["pageset"])
    return {"ok": True, "path": str(out.resolve()), "pages": pages,
            "errors": [], "warnings": warnings}


@mcp.tool()
def validate_olf(path: str) -> dict:
    """Structurally validate an existing .olf file and scan for textarea
    overlaps. Works on files from any source, not just this server."""
    try:
        content = core.read_olf(path)
    except Exception as exc:
        return {"ok": False, "errors": [f"cannot read {path}: {exc}"]}
    errors = validate.validate_content(content)
    return {"ok": not errors, "errors": errors,
            "overlap_warnings": validate.check_overlap(content)}


@mcp.tool()
def measure_text(text: str, font_size: float, width: float,
                 family: str = "Segoe UI", bold: bool = False) -> dict:
    """Measure wrapped line count and box height for a string. Only needed
    when hand-placing raw elements — DSL text elements auto-measure."""
    n = fm.count_lines(text, font_size, width, family=family, bold=bold)
    return {"lines": n,
            "height": fm.block_height(font_size, n, family=family),
            "single_line_height": fm.single_line_height(font_size, family),
            "line_pitch_ratio": fm.line_pitch_ratio(family)}


if __name__ == "__main__":
    mcp.run()
