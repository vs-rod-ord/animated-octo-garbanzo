# olf-dsl: claude_* layout templates for myViewBoard `.olf` files

A YAML-to-`.olf` compiler with 87 ready-made page templates: 82 designed
`claude_*` layouts (title, agenda, cards, compare, timeline, table, charts,
quiz, vocab, closings and more) and 5 basic templates (`title_slide`,
`bullet_list`, `two_column`, `section_marker`, `blank`). Write a short YAML
spec, and the engine lays out the text with real font metrics, builds
`content.json`, validates it and zips it into an `.olf` you open in
myViewBoard.

This folder is for setups that can **run Python**: Claude Code, an MCP
client (Claude Desktop, Cowork), or your own machine. If you only have a
plain chat window (ChatGPT, Gemini, claude.ai without tools), use the
stdlib-only starter kit at the [repository root](../README.md) instead.

**See the layouts first:** download the built galleries from the
[Pages site](https://vs-rod-ord.github.io/animated-octo-garbanzo/#/olf-dsl/GALLERIES.md)
and open them in myViewBoard.

## Install

Python 3.9 or newer.

```
cd olf-dsl
pip install -r requirements.txt
```

`requirements.txt` lists `pyyaml`, `fonttools`, `pillow` and `fastmcp`.
`fastmcp` is only needed for the MCP server, and `pillow` only for images
without an explicit width and height, so the minimum for the CLI is
`pip install pyyaml fonttools`.

## CLI quick start

```
python -m olf_dsl templates                                    # list every template + its params
python -m olf_dsl check examples/water_cycle.yaml              # validate a spec, no file written
python -m olf_dsl build examples/water_cycle.yaml -o out.olf   # build the .olf
python -m olf_dsl build examples/claude-tests/weather_seasons_us.yaml -o weather.olf
```

From Python:

```python
from olf_dsl import build_file
warnings = build_file("spec.yaml", "out.olf")
```

A minimal spec:

```yaml
dsl: 1
pages:
  - template: claude_title
    params:
      eyebrow: "Grade 4 Science"
      title: "Weather and Seasons"
      subtitle: "Why the US has four seasons"
```

Run `python -m olf_dsl templates` for the exact parameter names of each
template; the full language is in [`DSL_SPEC.md`](DSL_SPEC.md).

## MCP server

`mcp_server.py` exposes the engine as MCP tools: `dsl_reference`,
`list_templates`, `check_spec`,
`generate_olf`, `validate_olf`, `measure_text`. Output goes to the explicit
`output_path`, else `$OLF_OUTPUT_DIR`, else `./generated_olf/`.

```json
{
  "mcpServers": {
    "olf-dsl": {
      "command": "python",
      "args": ["/absolute/path/to/olf-dsl/mcp_server.py"],
      "env": {"OLF_OUTPUT_DIR": "/absolute/path/for/output"}
    }
  }
}
```

Paste [`CLAUDE_INSTRUCTIONS.md`](CLAUDE_INSTRUCTIONS.md) into your Claude
project instructions so Claude uses the server instead of writing JSON by hand.

## The claude_* layouts

Each layout decides what sits where on the page, so pick the one that fits
the content. `examples/claude/CATALOG.md` lists all 82 with parameters; every
layout has a ready YAML in `examples/claude/` (gray) and `examples/claude/cream/`.

| Role | Layouts |
|---|---|
| Opening | `title`, `atlas`, `corner_weight`, `cover_caption`, `dossier`, `half_plate`, `horizon`, `marquee`, `masthead`, `monolith`, `poster`, `prologue`, `spine`, `split_ledger` |
| Section / navigation | `agenda`, `section`, `chapter_gate`, `index_ledger`, `waypoint` |
| Text and content | `brief`, `cards`, `compare`, `content`, `colloquy`, `hanging_numerals`, `ledger`, `quote`, `table`, `tiers` |
| Process and time | `steps`, `staircase`, `circuit`, `timeline`, `annals`, `horizons` |
| Data and charts | `big_number`, `stats`, `keynote_figure`, `bar_ledger`, `skyline`, `terrace`, `tideline`, `quartet`, `ascent`, `bridge`, `alloy`, `aperture`, `tally`, `caliper`, `crossover`, `gamut`, `datum`, `constellation`, `loom`, `wings`, `ratio_split` |
| Classroom | `quiz`, `vocab`, `lexicon`, `checklist`, `exit_ticket` |
| Images, people, video | `image`, `roster`, `consortium`, `video_backdrop`, `video_filmstrip`, `video_letterbox`, `video_screening_room`, `video_side_reel` |
| Closing | `callback`, `center_seal`, `counterpoise`, `cover_coda`, `credits_roll`, `echo_stack`, `nightfall`, `postscript`, `recap_rail`, `settlement`, `split_curtain`, `terminal_frame`, `whisper` |

(Template names are `claude_` plus the name above.)

**Style options** change the look without moving anything. Add them to any
`claude_*` page: `theme:` (51 colour palettes, default `claude-gray`, also
`claude-cream`), `font:` (30 font sets), `skin:` (15 decoration skins).
Skins only affect the layouts that have skin hooks.

Not published yet: the theme packs and the Orbit, Cartesian and Raw Grid
families (still being refined).

## Interactive elements

Beyond the layouts, the engine builds three interactive pieces (details in
[DSL_SPEC.md](DSL_SPEC.md) sections 4.6c to 4.6e, confirmed on Windows myViewBoard):

| Key | What it is | Example |
|---|---|---|
| `flashcard` (element) | Flip card: question on the front, answer on the back | [flashcards.yaml](examples/flashcards.yaml) |
| `quiz` (page key) | Interactive pop quiz (single choice, true/false, short answer) | [quiz.yaml](examples/quiz.yaml) |
| `html_embed` (page key) and `web_widget` (element) | A self-contained HTML activity, or a remote URL in an embedded browser | [html_embed.yaml](examples/html_embed.yaml) |

Save-and-reopen and Android are not tested yet for the `html_embed` and `quiz` pages.

## Things to know

- **Fonts on Windows.** Fonts such as Oswald, Inter and Nunito (via `font:`)
  fall back to Segoe UI on Windows machines that don't have them; Android
  bundles them. Layout still holds.
- **Toolbar safe area.** Keep text above y = 880; myViewBoard's bottom
  toolbars cover the rest of the 1920 x 1080 canvas.
- **YAML gotchas.** Quote times (`"8:30"`, otherwise a number), don't name a
  parameter `no` (it parses as `false`), and quote values that contain `?`,
  `,` or `:` inside `{...}` maps.
- **App testing:** a 10-page weather deck built from these layouts opens
  fine in myViewBoard on Windows. Android is untested.

## Checks

```
python tools/build_claude_examples.py                      # expect no non-OK lines
```

## Layout

```
olf_dsl/            the engine (spec, templates, layout, font metrics, validator)
  templates/        the 5 basic templates
  data/             font metrics and the app's Google font catalogue
mcp_server.py       MCP server
DSL_SPEC.md         the YAML language
examples/           base examples, claude_* examples, claude-tests/ (10-page weather deck)
tools/              claude_* regression check
```

Font files are not included. The engine measures text from the saved metrics
in `olf_dsl/data/font_metrics.json`, so it needs no `.ttf` files to run.
