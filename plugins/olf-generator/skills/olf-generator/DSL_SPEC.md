# OLF DSL Specification (v1)

A compact YAML language for generating myViewBoard `.olf` files. The AI (or a human)
writes a small declarative spec; a Python engine expands it into a full, validated
`content.json` and zips it. All layout math — font metrics, RTF, element IDs,
`additional` entries, boundary fields, color-format conversion — lives in the engine,
never in the spec.

**Target implementation:** Python first (building on `olf_core.py`, `font_metrics.py`,
`olf_toolkit.py`). End goal: shipped inside a zipped MCP bundle exposing a
`generate_olf(spec)` tool.

---

## 1. Design principles

1. **Semantic, not geometric.** Say `bullets`, not "textarea + 7 ellipses with -8 offsets."
2. **Everything optional except content.** Every position, size, color, and font has a
   default; a valid spec can be 5 lines.
3. **Escape hatch at every level.** Any element may be `raw:` — a literal content.json
   fragment — so the DSL never blocks an unusual request.
4. **Fail fast.** Unknown keys, unknown shape kinds, and out-of-range values are build
   errors with clear messages — never silently dropped (myViewBoard itself drops
   unknown JSON silently; the DSL layer must not).

## 2. Document structure

```yaml
dsl: 1                      # spec version, required
meta:
  title: Water Cycle Lesson # → olf.meta description; default "Generated OLF"
defaults:                   # optional, overrides built-in defaults for whole file
  font: Segoe UI
  color: "#1A1A2E"
pages:
  - template: title_slide   # Layer 1: a page from a template
    params: {title: The Water Cycle, subtitle: Grade 5 Science}
  - background: "#FFFFFF"   # Layer 2: a page from semantic elements
    elements:
      - text: {content: Evaporation, role: heading}
      - bullets: {items: [Heat from the sun, Water turns to vapor]}
```

`pages` is a list; each entry is either a **template page** (`template:` + `params:`)
or an **elements page** (`elements:` + optional `background:`). Multi-page files are
first-class — the engine emits one `pageset` entry per page.

Canvas is fixed at 1920×1080 (root `viewbox` `"0 0 1920 1080"` space-separated, page
viewbox comma-separated — engine handles both). The DSL does not expose canvas size;
myViewBoard requires these values.

## 3. Layer 1 — Templates

```yaml
- template: bullet_list
  params:
    title: Days of the Week
    items: [Monday, Tuesday, Wednesday]
    theme: dark
```

Templates are **parameterized Layer-2 specs** (YAML files with `{{placeholder}}`
slots), not parameterized OLF files. One expansion path: template → Layer-2 spec →
engine. This keeps a single source of truth and lets a template user override any
element afterward via `overrides:` (future, v2).

Initial template set, ported from the proven `layouts/templates/` OLF library:

| Template            | Params                                     | Source of truth                  |
|---------------------|--------------------------------------------|----------------------------------|
| `title_slide`       | title, subtitle?, theme?                   | title_01…title_05 layouts        |
| `bullet_list`       | title, items[], bullet?, theme?            | bullet_01…bullet_05 + days_of_week |
| `two_column`        | title, left[], right[]                     | bullet_04_two_column             |
| `section_marker`    | number, title                              | title_03_section_marker          |
| `blank`             | background?                                | —                                |

Unknown template name → build error listing available templates.

## 4. Layer 2 — Semantic elements

### 4.1 Positioning (shared by all elements)

```yaml
at: top-left | top | top-right | left | center | right |
    bottom-left | bottom | bottom-right    # named anchor
at: [120, 340]                             # absolute x,y
# omitted → auto-flow
```

- **Named anchors** place the element inside the content region (canvas minus margins;
  default margin 80, matching `olf_core.MARGIN`).
- **Auto-flow** (no `at`): elements stack top-to-bottom from the content origin,
  separated by a gutter (default 40, matching `olf_core.GUTTER`). Flow uses the
  element's *computed* height — for text that means `font_metrics.count_lines()` +
  `block_height()`, never a guess. This is the single biggest overlap-bug killer.
- `width:` optional everywhere; role-based default (see 4.2).

### 4.2 `text`

```yaml
- text:
    content: Photosynthesis           # required
    role: title | heading | body | caption | label   # default body
    size: 40          # pt, overrides role default
    font: Poppins     # any of 28 known families — see "Fonts" below
    bold: true        # role may default this (title/heading → bold)
    color: "#1A1A2E"  # 6-digit RGB; engine converts to 8-digit ARGB for text fill
    align: left | center | right | justify   # default left
    at: top
    width: 1500       # wrap width; height is ALWAYS computed, never specified
    rotate: -90       # optional, degrees clockwise about the box centre (-360..360)
    tracking: 4       # optional, extra letter-spacing in pt (-5..30), Windows only
    font_android: Lato  # optional: font Android draws (JSON run); `font` stays the RTF font Windows draws
    subscript: true     # optional: RTF \sub at 1.5x size (drawn size = `size`); lowers the baseline, avoids top-clipping of tall-ascent fonts (Cousine)
```

`font_android` (confirmed 2026-10-13, `template-study/Font_Split_Test.olf`): Windows draws the
RTF font table, Android draws the JSON run `font-family`, and a Windows open/save keeps both.
Use it to give Android a font it has while Windows keeps another (e.g. `font: Segoe UI`,
`font_android: Lato`). Unknown names on Android fall back to Open Sans. Wrap/height maths use
`font` only. Text elements only (not bullets or templates yet).

`rotate` (confirmed in the app, `template-study/rotation_text_test_v3.olf`): the engine
writes the rotation into the textarea `matrix` and moves x,y so the unrotated box centre
stays put (the app's pivot is 18 px up-left of the box corner). `additional.rotation-angle`
is ignored by the app. Placement `at:` refers to the UNROTATED box; the rotated text may
extend beyond it. Android handling of a rotated textarea matrix is untested.
`tracking` writes RTF `\expndtw` (confirmed in `letter_spacing_test.olf`; the app keeps it on
save, drops `\expnd`). RTF only: the JSON mirror has no key for it, so Android shows
normal spacing; the wrap measurement ignores it, so leave spare width. A portable
alternative is U+200A hair spaces between letters.

Role presets (tunable in engine config):

| Role    | Size | Bold | Default width |
|---------|------|------|---------------|
| title   | 64   | yes  | 1760 (full content width) |
| heading | 48   | yes  | 1760 |
| body    | 34   | no   | 1500 |
| caption | 24   | no   | 1200 |
| label   | 28   | no   | fit-to-text |

Engine responsibilities: RTF generation with `\qc`/`\qr`/`\qj` (the RTF codes — not
the JSON `text-align` field — drive actual rendering), `fs` doubling in RTF, colortbl,
font-size-aware height via `font_metrics.block_height()`.

**No inline mixed formatting** (one bold word mid-sentence). The DSL rejects rich
inline markup by design; myViewBoard textareas can't flow multiple styles inline.
Use separate `text` elements or accept uniform styling per block.

### 4.3 `bullets` (compound)

```yaml
- bullets:
    items: [Intro, Demo, Q&A]         # required; strings only in v1
    bullet: circle | square | dash | number   # default circle
    size: 34                          # item font size
    color: "#1A1A2E"                  # text color
    bullet_color: "#4F46E5"           # shape fill; default = accent color
    at: left
    width: 1200
```

Expands to one textarea per item plus one shape per item. Gap is 35 between bullet
right edge and text left edge; row pitch computed from `font_metrics` (items may
wrap to multiple lines; pitch adapts per item, not fixed). `number` bullets are
label textareas centered via `badge_y()`.

**Corrected 2026-07-17 — bullet diameter and center formula, both wrong before:**
Original assumption was bullet diameter ≈ 1× font size, centered at
`row_y + first_line_h/2 - 8*(fs/53)**2`. Both were disproven by isolated testing
in real myViewBoard (`Bullet_Size_Test.olf`, `Bullet_TopAnchor_Test.olf`,
`Bullet_Nudge_Test.olf`): a 1×fs-diameter circle is visibly larger than the
text's actual cap-height, so it overshoots top and bottom regardless of where
its center is placed — no center-offset constant could have fixed a size
problem. Confirmed correct instead: **diameter ≈ 0.70×fs** (matches cap-height,
per `OLF_Text_Grid_System.md`), centered at `row_y + first_line_h/2 - offset`
where `offset ≈ 17.44` is exact at fs=53 (quadratic-scaled for other sizes,
same unconfirmed-below-53 caveat as the old constant — see `expand.py`
docstring). This exact offset value was derived analytically from the
myViewBoard-confirmed result (fixed-height-75 test rig) translated into this
formula's `first_line_h` (70, not 75, at fs=53) — the DIAMETER fix is
myViewBoard-confirmed directly; the translated OFFSET has not yet been
independently verified by generating actual `bullets:` YAML through this
code path and opening it in myViewBoard. Do that before fully trusting it.

### 4.4 `shape`

```yaml
- shape:
    kind: rect        # see catalog below
    at: [400, 300]
    width: 400
    height: 300
    fill: "#FFE600"   # 6-digit RGB (shapes are RGB, text is ARGB — engine enforces)
    stroke: "#FF9077"
    stroke_width: 3
    label: "Step 1"   # optional; centered text via badge_y() formula
    label_size: 28
    label_color: "#1A1A2E"
```

Shape kind catalog (validated; unknown kind → build error). Grounded in
`shapes_study/shapes_tool.olf` — everything the native shape tool produces:

| DSL kind | OLF element | Notes |
|----------|-------------|-------|
| `rect`, `square` | `polygon` (4 pts) | |
| `triangle`, `right-triangle` | `polygon` (3 pts) | |
| `trapezoid`, `parallelogram` | `polygon` (4 pts) | |
| `circle` | `ellipse` (rx=ry) | requires `boundary` — engine computes |
| `oval` | `ellipse` (rx≠ry) | " |
| `polygon-N` (N=3–12) | `polygon` (N pts) | regular N-gon, engine generates points |
| `star` | `polygon` (11 pts) | 5-pointed |
| `quadrant` | `quadrant` | fixed 2×2 grid (myViewBoard offers no other split) |
| `points: [[x,y], …]` | `polygon` | freeform outline, straight segments only |
| `cube`, `sphere`, `hemisphere`, `cylinder`, `cone`, `truncated-cone`, `dihedral`, `rectangular-pyramid`, `triangular-pyramid` | `pseudo3Dshape` + `3Dtype` | flat fill only; stroke draws internal construction lines |
| `rounded-rect` | `AI-pen` (foreground/background path pair) | no native corner-radius on `polygon`, so this is a flat-fill AI-pen path using the confirmed icon-template pattern (real-size local coords, scale/translate matrix, populated background container — see `OLF_Rounded_Rectangle_Guide.md`). Optional `radius`/`corner_radius` (canvas units, default 15% of the shorter side, clamped to `min(width,height)/2`) |

```yaml
- shape: {kind: rounded-rect, at: [400, 300], width: 400, height: 250,
          radius: 32, fill: "#4C6FFF"}
```

Every shape gets its top-level `additional` entry automatically (this rule covers
`polygon`, `ellipse`, `polyline`, `curve`, `quadrant`, `pseudo3Dshape`, `AI-pen`).

### 4.4b `path` (native vector path; confirmed on Windows 3.4.18, Android untested)

```yaml
- path: {sector: {at: [330, 400], r: 200, r_inner: 120, start: 0, end: 180},
         fill: "#B68235"}                       # ring sector; r_inner omitted = pie wedge
- path: {area: {points: [[1200,560],[1320,420],[1440,480]], baseline: 600, smooth: true},
         fill: "#B68235", fill_opacity: 0.45, stroke: "#7D5411", stroke_width: 4}
- path: {d: "M300,720 L700,720 L760,900 L240,900 Z M420,770 L580,770 L600,850 L400,850 Z",
         fill: "#1A1A2E"}                       # free data; a 2nd subpath cuts a hole
```

Exactly one of `d`, `sector`, `area`. Angles are degrees **clockwise from 12 o'clock**
(a span of 360 gives a full ring/disc). `d` accepts absolute `M L H V C Z A` only
(relative commands are rejected). `fill_opacity` / `stroke_opacity` (0..1) are REAL
transparency: both work on `path` and `polygon` (`Path_Element_Tests.olf`). Emits
the app's own layout: one top-level `path` element, identity matrix, absolute data,
plus its `additional` entry; helpers in `olf_dsl/paths.py` emit cubic Beziers only.

Confirmed rendering rules (Windows): fills are even-odd style, so a second closed
subpath is a hole whatever its winding, and the hole is truly see-through
(`Path_Element_Tests_2.olf`); `width`/`height` are ignored (set to the data extent);
`x`,`y` and the matrix translate/scale are honoured; `stroke-dasharray` is ignored
(use `line` with `dashed`), and cap/join variants other than round were not
distinguishable, so only round is emitted.

### 4.5 `line` and `curve`

```yaml
- line:  {from: [100, 500], to: [800, 500], arrow: none|end|both, dashed: true,
          color: "#CBD5E1", width: 4}
- line:  {points: [[100,100],[100,400],[500,400]], arrow: end}   # multi-segment
- curve: {from: [100,100], via: [400,50], to: [700,100], arrow: both}
```

`line` → `polyline` (`lineshape-start`/`lineshape-end: "arrow"`, `stroke-dasharray:
"18,12"` for dashed). `curve` → `curve` element (`start-point`/`second-point`/
`end-point`, `stroke-linecap-start`/`-end` for arrows).

### 4.6 `image`

```yaml
- image: {src: diagram.png, at: top-right, width: 400}   # height auto from aspect ratio
```

`src` resolves relative to the spec file. Engine embeds the file in the OLF zip and
wires the element reference per `OLF_Image_Insertion_Guide.md`.

### 4.6b `video` (YouTube widget)

```yaml
- video: {url: 'https://www.youtube.com/watch?v=WnylmTBSlD0', at: [402, 112], width: 1116, height: 626}
```

Emits the app's own video widget: a `widget-player` with `category: Tool_VIDEO_WIDGET`,
`source` = `https://www.youtube.com/embed/<id>`, `min-width` 285, `min-height` 160,
`is-sandbox: true`, identity matrix and no `additional` entry (shape taken from the
attested widget-player instances in `MD/OLF_html_tools_links_custom.md`). `url` must be a
YouTube link (`watch?v=`, `youtu.be/`, `embed/`, `shorts/`); `width`/`height` are required.
**Confirmed 2026-10-13 in myViewBoard for Windows 3.4.18.1101:** opened and saved
`YouTube_Widget_Test.olf` and both galleries; the app's thumbnails show the live YouTube player
(poster, play button, channel strip) and every field survived the save verbatim. Android untested. The `claude_video_*` templates use it over their poster frame when `url` is given.

### 4.6c `flashcard` (flip card)

```yaml
- flashcard: {title: Chinese, question: 書, answer: English, explanation: Book, at: [260, 280]}
- flashcard: {question: 'Capital of France?', answer: Paris, width: 500, height: 260, at: center}
```

Emits the app's native flip card (`flashcard`, `category: Tool_FLASH_CARD`). Required: `question`,
`answer`. Optional: `title` (-> `question-title`, the front label), `explanation` (back-side text),
`width`/`height` (default 400x200), `at` (anchor, `[x, y]`, or omitted = flow). Field names map 1:1
to the proven `Traditional_Chinese_Flashcards_5_v2.olf`. **Position is written only into the matrix
translation slot** (`1,0,x,0,1,y,0,0,1`); no `x`/`y` keys (myViewBoard ignores them, which stacks cards
at the origin) and no `additional` entry. Images (`question-image`/`answer-image`) are left blank, and
`animate`/`link` are not supported on flashcards. One flashcard per element: loop in YAML or
generate the list for grids (see `examples/flashcards.yaml`). **Status: confirmed in myViewBoard on
Windows (2026-12-27): all four cards in `examples/flashcards.olf` place correctly and flip.**

### 4.6d `html_embed` (page-level HTML activity layer) and `web_widget`

```yaml
- elements: []
  html_embed: {file: my_activity.html}                      # self-contained .html next to the spec
- elements: [...]
  html_embed: {html: "<!DOCTYPE html>...", at: [200, 150], width: 900, height: 500}
- elements:
    - web_widget: {url: "https://example.com", at: [160, 90], width: 1600, height: 900}
```

**`html_embed` is a PAGE key, not an element** (sibling of `elements`/`background`), because the format
puts it in `page.activity-layer.html-activity`, not in `elements`. At most one per page. Exactly one of
`html` (inline string) or `file` (path, relative to the spec). Optional: `at` ([x, y], default centred),
`width`/`height` (default 1280x720), `category` (`game` default / `phet` / `quiz`), `poster` (PNG path ->
`thumbnails/<id>.png`). The HTML is written to `html-activities/<uuid>/index.html` in the ZIP and MUST be
self-contained (all JS/CSS inline, no external assets). Decisions: default `Activity_HTML_GAME` because `Activity_HTML_QUIZ` shows
an "Start Question(s)" button and needs a valid `manifest.json` (use the `quiz` page key, 4.6e, for that); `fallback-element-id`
and the upgrade-prompt text are **not** written (page-level keys are lost on re-save if unrecognised, so
nothing else should depend on them); `locale`/`load-behavior`/`sandbox`/`is-locked` are not written.
Behaviour: a layer between background and elements (not selectable/movable); state is never saved.
Beta feature. **Status: confirmed on Windows (2026-12-27): `examples/HTML_Embed_Test.olf`
opens, the embedded page responds to mouse clicks, and `web_widget` shows its URL. Save-and-reopen and Android
are untested.**

`web_widget` is the other, simpler mechanism: a remote URL in an embedded browser (`widget-player`,
`Tool_WEB_WIDGET`, `is-sandbox: true`, identity matrix, same shape as `video`). It IS a normal element
(selectable/movable) and needs network at view time. Required: `url` (http/https), `width`, `height`.
Keep it distinct from `html_embed` (offline, packaged in the file).

### 4.6e `quiz` (page-level interactive pop quiz)

```yaml
- elements: []
  quiz:
    title: Pop Quiz
    at: [160, 90]; width: 1600; height: 900   # optional, default centred 1280x720
    shuffle: false          # -> html-activity.config.shuffle (also shuffles in the HTML)
    time_limit: 0           # minutes, 0 = none -> config.time-limit
    theme: light            # light | dark
    questions:
      - {q: "Capital of France?", options: [London, Paris, Berlin], answer: Paris, explanation: "..."}
      - {q: "Red Planet?", options: [Venus, Mars], answer: B}        # option text, letter, or 1-based number
      - {q: "The Sun is a star.", answer: true}                       # bool answer => TRUE_FALSE
      - {q: "H2O = hydrogen and ...?", answer: [oxygen]}              # no options => SHORT_ANSWER (case-insensitive, list = accepted)
```

A PAGE key like `html_embed` (do not combine them; one activity layer per page). Writes
`html-activity` with category `Activity_HTML_QUIZ`, a generated self-contained `index.html` (one question at a
time, instant right/wrong feedback, explanation, score screen), `html-activities/<id>/manifest.json`
(`{title, quizzes[]}` with SINGLE_SELECT / TRUE_FALSE / SHORT_ANSWER, option_type ALPHABET) and
`html-activity.config {total-items, shuffle, time-limit}`. No fallback-element-id / upgrade prompt.
Type is inferred (options -> single, bool answer -> true_false, else short) or set via `type`. Code: `olf_dsl/quiz.py`.
**Status: confirmed on Windows (2026-12-27): `examples/Quiz_Test.olf` works, including the "Start Question(s)"
button. Save-and-reopen and Android are untested.**

### 4.7 `table`

```yaml
- table:
    at: [585, 469]
    cells:                        # required; every row must be the same length
      - ['A1', 'A2', 'A3']
      - ['',   'B2', '']          # '' = no textarea for that cell
      - ['C1', 'C2', 'C3']
    merges:                       # [row, col, row_span, col_span] in CELL counts
      - [0, 0, 2, 1]              # A1+B1 merged downward
      - [1, 1, 1, 2]              # B2+B3 merged across
    columns: 160                  # one length for all, or a list of per-column
    rows: [95, 100, 95]           # widths/heights. Omitted → fit to content.
    size: 53
    align: center                 # default center, unlike text's left
    stroke: "#000000"
    stroke_width: 3
    cell_fill: "#FFFFFF"
    cell_fill_opacity: 0.2        # the app's own default for an untouched cell
```

Cell text lives in ordinary page textareas referenced by id from the table —
that is how myViewBoard stores it, not as children of the table element.

Write merges in plain cell counts and let the engine encode them. **Three index
spaces coexist inside one table element** and the engine keeps them straight:

| container | index space |
|---|---|
| `cell-content` | **even** — cell *(r, c)* is at *(2r, 2c)*; odd indices are borders |
| `cell-background` | **dense** — cell *(r, c)* is at *(r, c)* |
| `merge-cell` | **even**, and the spans are an index **extent** of `2k−1`, not a cell count |

`merge-cell-container` and `cell-background-container` are both **column-major**.
Confirmed 2026-07-31 against the hand-built table in `Merge_Probe.olf`: a
row-major merge container puts the swallowed cells at the wrong indices.

A merged-over cell keeps any text it had, re-pointed at the anchor's
coordinates (matching the app), and the engine warns because it will then
overlap the anchor's own text. Prefer `''`.

myViewBoard **neither validates nor repairs merge geometry** — an even span
silently renders a table with a half-erased border that still opens and still
saves. So the DSL rejects it instead. Verified by
`tools/check_table_against_app.py`, which reproduces the app's own table field
by field.

### 4.8 `animate:` and `link:` (attributes, not elements)

Both attach to a single element and are valid on every element type except
`bullets` (which expands to a shape plus a textarea per item, with no one thing
to target). On a compound element they attach to the primary object — the shape
for `shape:`, the table for `table:`.

```yaml
- shape: {kind: rect, …, animate: fade-in}                    # starts hidden, tap reveals
- shape: {kind: rect, …, animate: fade-out}                   # starts visible, tap hides
- shape: {kind: rect, …, animate: {toggle: true}}             # tap toggles visibility
- shape: {kind: rect, …, animate: [fade-in, fade-out]}        # same thing, explicit
- shape: {kind: rect, …, animate: {type: fade-in, duration: "2"}}
```

`duration` is **a quoted string**, one of `"0"` instant, `"1"` slow, `"2"`
medium, `"3"` fast. The official spec documents a float in 0.1–60.0; that is
wrong — myViewBoard silently rewrites a number to `"0"`. A bare YAML `1` parses
as an int, so the DSL rejects it rather than coercing it.

`"0"` is **not** "animation off": the element still starts hidden (fade-in) or
visible (fade-out) and still toggles on tap. Only the transition is removed.
Toggle is confirmed working on both Windows and Android.

```yaml
- shape: {kind: rect, …, link: {to_page: 2}}      # 1-based page number
- text:  {content: …,   link: {url: 'https://example.com'}}
- shape: {kind: rect, …, link: {text: 'a popup message'}}
- shape: {kind: rect, …, link: {tool: Protractor}}
```

Exactly one payload key per link. `to_page` is written as the **ordinal string**
the app itself uses (`"2"`), never a page UUID — myViewBoard regenerates every
id in the file on save, so a UUID could not survive even if it resolved.

**One link per visual target.** Given a link on a shape and another on the label
sitting on top of it, the app keeps the shape's and deletes the label's. The
engine warns when two linked elements overlap.

**Confirmed working 2026-07-31** in myViewBoard for Windows: page links, a `text`
link, animations and a merged table all behaved correctly in a
generator-written file (`font_study/Tables_Animation_Links.olf`, built from
`examples/tables_animation_links.yaml`). Independently confirmed the same day by
`Major_Earth_Epochs.olf`, whose 5-button TOC navigates correctly.

So the ordinal `page-id` is the fix, and the earlier "links only activate on
elements the app itself created" hypothesis is **wrong** — every element in this
file was generator-written.

Two refinements over the earlier TOC result, which concluded that a link's `ref`
must point at a shape rather than a text label:

- **A `page` link on a plain textarea does fire.** Both `BACK TO MENU` links here
  are on bare `text:` elements with no shape beneath them, and both work. The
  "put it on the shape" rule is really about *overlap pruning* — when a shape and
  the label on top of it both carry a link, the app deletes the label's. A
  textarea with nothing under it is fine.
- **`web` links remain unverified from a generator.** The one in
  `Nav_Tools_Custom_Probe.olf` did not fire, and no file since has included one.
  That failure is still unexplained: it has no `page-id`, so the ordinal fix
  cannot account for it. The open suspect is the `custom-element` that sat on
  page 3 of that same file — an unknown element type, silently deleted on save.
  If it threw during a post-load pass it would have taken every link in the
  document with it.

Until that is settled, treat **an unknown element type as potentially able to
disable every link in the document.** This matters for `raw:`, the one place the
DSL will write an element type it has never seen.

### 4.9 Deferred to v2 (use `raw:` meanwhile)

`flashcard` (matrix-translation positioning quirk), `poll`, `ai-pen` / SVG icon
import, `group`, per-element rotation, and `page.tools` (Calculator and the other
12 tools — writable, but `measure-text` rather than `input-expression` carries a
calculator's display value). Listed here so v1 scope is explicit.

## 5. Layer 3 — Raw passthrough

```yaml
- raw:
    element: { "AI-pen": { ... } }    # literal content.json element object
    additional: auto                  # auto (default) | none | literal object
```

Mixable with Layer-2 elements on the same page. `additional: auto` generates the
standard `{element: {id, ref, flip, is-locked, …}}` entry. Raw elements are excluded
from auto-flow height computation (they don't shift subsequent flowed elements) but
still pass ID-uniqueness and schema validation.

### 5.1 Mechanical checks on `raw:` payloads

`raw:` bypasses every layout and schema decision the engine makes, so these are
the only thing between a hand-written element and a broken file. Each one is a
failure mode **myViewBoard accepts in silence** — before 2026-08-03 all of them
built with zero errors and zero warnings.

**Errors:**

| check | why |
|---|---|
| `id` present and non-empty | an id-less element is invisible to the uniqueness check and yields an `additional` entry with `ref: null` |
| `matrix` has exactly 9 numeric components | |
| measurement strings use the **3×** `U+300E` separator | a 2× separator opens fine on Windows and fails on **Android with error 9999** |
| shape `fill`/`stroke` are 6-digit `#RRGGBB` | 8-digit `#AARRGGBB` is for text runs only |
| `points` tokens parse as `x,y` | |

**Warnings:** an unrecognised element type (it survives in the file and does not
break links, but is dropped the moment its page is re-serialised), a
`custom-element` (same, and so unusable for durable metadata), and extending past
the canvas — which `raw:` alone never used to warn about.

The same checks run over every element in `python -m olf_dsl inspect`, so they
also cover post-processed files and files that have been through the app.

**Validated against ViewSonic-authored files:** zero false positives across real
Windows saves, Sparrow output, `olfparser`/pptx2olf output, Android saves, and the
app's own hand-built table. They did, however, find **3,432 wrong-separator
elements and 26 eight-digit shape colours across 58 files of our own older
output** — pre-dating the 2026-07-15 separator fix. Those files are the reason
this check exists.

## 6. Engine contract

The engine (single Python package, `olf_dsl/`) owns, invisibly to the spec:

- Text measurement: `font_metrics.count_lines()` / `block_height()` against real
  font metrics for 28 families (regular / bold / italic / bold-italic), including
  the 0.75 width factor and per-family pitch. See "Fonts" below.
- RTF generation (alignment via `\qc`/`\qr`/`\qj`, escaping via `rtf_escape`).
- UUIDs for every element; ID uniqueness across the whole file.
- `additional` entries for every element type that needs one.
- `boundary` computation for ellipses/3D shapes: `[tx−s/2, ty−s/2, tx+w−s/2, ty+h−s/2]`.
- Color format enforcement: shapes 6-digit `#RRGGBB`, text fill 8-digit `#FFRRGGBB`.
- Shape-label centering (`badge_y`), bullet alignment (−8 offset, gap 35).
- Required meta block, matrices, viewbox formats, zip packaging.
- Validation pass (structure via `olf_toolkit.validate`, plus pairwise textarea
  bounding-box overlap check) — a spec that builds is a spec that opens cleanly.

## 6a. Fonts

28 families, metrics generated from real font files into
`olf_dsl/data/font_metrics.json` by `tools/build_font_metrics.py`. The engine
reads that table and needs no fontTools at runtime.

**Portable (20)** — bundled inside myViewBoard's own `Assets/FontFamily`, and the
exact set its font picker offers. These render identically on any machine with
myViewBoard installed, so prefer them for anything you intend to share:

Arimo, Caladea, Carlito, Comic Relief, Cousine, Gelasio, Inter, Lato,
Merriweather, Montserrat, Noto Sans, Nunito, Open Sans, Oswald, PT Sans,
Playfair Display, Poppins, Raleway, Roboto, Tinos

**Windows-only (4)** — Segoe UI (myViewBoard's default), Calibri,
Times New Roman, Georgia. These resolve against locally-installed system fonts
and will substitute on a machine that lacks them.

**Real-render verification (2026-10-12, myViewBoard for Windows 3.4.18.1101,
`examples/diagnostics/bundled_fonts_render_test.olf`).** All 20 portable families
render in their own typeface, and widths match the metrics table for all 20
(rendered/predicted = 1.29-1.33). Two corrections came out of it, both in
`tools/build_font_metrics.py` and `font_metrics.py`:

- **Open Sans and Roboto are measured at `wdth=75`** (`AXIS_PINS`): the app renders
  them as the condensed instance of their variable font (72% / 86% of the
  `wdth=100` width). This was observed on a machine running the Store package and
  is NOT a general rule (Noto Sans and Merriweather also have a `wdth` axis but
  render normally). Android's Open Sans is expected to be normal width, so a
  cross-platform OLF in Open Sans will wrap differently on the two.
- **Cousine uses its OS/2 typo metrics** (it sets USE_TYPO_METRICS), so its line
  height is 0.80 em and the app clips the top of its first line; the Claude-style
  templates use Courier New Bold instead. `Courier New` keeps its own 1.133 em
  height (`PROXY_NATURAL_RATIO`) while borrowing Cousine's identical widths.

Re-verify after any app update: open and save the render-test OLF in the app, then
run `python tools/check_bundled_widths.py <saved.olf>` (every family must land in
1.27-1.35).

### Metric-compatible swaps

Some portable families are metric clones of Windows fonts, so swapping them
changes nothing about where lines break:

| Windows font | Portable swap | Verified here |
|---|---|---|
| Calibri | Carlito | yes — 0.0000 width delta, identical hhea ratio |
| Times New Roman | Tinos | yes — 0.0000 width delta, identical hhea ratio |
| Georgia | Gelasio | widths only — hhea ratio differs (1.2695 vs 1.1362), so block heights shift |
| Arial | Arimo | by design, no local original to measure against |
| Courier New | Cousine | by design, no local original to measure against |
| Cambria | Caladea | by design, no local original to measure against |

`font_metrics.portable_equivalent()` returns these;
`font_catalog.resolve()` applies them and reports `reflows: False`.

### JSON font-size is written in PIXELS (corrected 2026-08-03)

`size:` in a spec is always **points** — that does not change, and all layout
maths continues in points via `font_metrics`. But the value written into
`content.json` is **`round(pt × 4/3)`**, i.e. pixels, with the RTF keeping
`\fs = pt × 2`. So `size: 48` produces JSON `64` and RTF `\fs96`.

The engine wrote points until 2026-08-03, and it looked correct forever because
**Windows renders from the RTF and ignores the JSON number.** Proof: a save
rewrote JSON 48 → 64 while leaving `\fs96` alone, and nothing moved on screen.
Android has no RTF to fall back on — it renders from the JSON number — so every
DSL-generated file showed text about 25% small there.

Confirmed on both platforms with `font_study/FontSize_Unit_Test.olf`: two rows
authored at 48pt with identical `\fs96`, differing only in the JSON number.
Windows drew them identically; Android drew the 64 row visibly larger.

Writing pixels also makes font-size consistent with every other field in the file
— `x`, `y`, `width`, `height` and `points` are all canvas units — and matches
what myViewBoard itself writes. `olf_android.py` already did this; `olf_dsl` was
the outlier.

Toggle: `core.JSON_FONT_SIZE_IN_PX`. `python -m olf_dsl inspect` reports which
convention any file uses, so pre-2026-08-03 output is identifiable and can be
rebuilt.

> Unexplained: Android's own size box reports **42** for a 64px font (a ratio of
> 0.65625, which is neither 3/4 nor 1). It is a UI display unit and does not
> affect rendering, but nobody has decoded it.

### One scale behind everything: 4/3

myViewBoard lays text out at **4/3 × the nominal font size** — `font-size` is
points, the canvas is 96-DPI pixels. That single fact drives the width factor,
the line pitch, and the glyph size. ViewSonic's own converter exposes it as
`--font-size-strategy {preserve_pt,scale_to_px}` with `--canvas-dpi`.

Three measurements from one real render at fs=44 all agree:

| quantity | measured | 4/3 model predicts |
|---|---|---|
| wrap width | see the discriminator table below | advances × 4/3 |
| line pitch | 78.0px = 1.7727 × fs | 4/3 × 1.3301 = 1.7734 |
| ascender ink | 41–45px | em of 44 × 4/3 = 58.7px → ~44px |

**This overturned the old `CONFIRMED_PITCH` values** (Segoe UI 0.88, Calibri
0.81, Times New Roman 0.75, Georgia 0.76). Each was almost exactly *half* of
`4/3 × natural_ratio`, and each was geometrically impossible — 0.88 × 44 =
38.7px cannot stack lines whose own boxes are 59px tall. A uniform 2× error
across four independent points is what reading distances off a half-size
(960×540) export and never rescaling looks like.

**Impact:** text box heights grow by ~1.33× and auto-flow positions shift by up
to ~75px. This is a correction, not a regression: the old values under-reserved
vertical space, which is the likely root cause of the original "heading overlaps
the content below it" bug. Horizontal behaviour is untouched — 4800 width and
wrap comparisons against the previous implementation show zero differences.

### Line pitch confidence

Pitch is now **derived for every family** as `4/3 × natural_ratio`, so there is
no per-family measurement to be missing. `pitch_provenance(family)` returns
`validated` for families confirmed against a real render (currently Segoe UI
only, matching to 0.0007) and `derived` for the rest — the formula is identical
either way.

To promote more families, build the calibration set and render it:

```
python tools/build_pitch_calibration.py        # 24 one-page OLFs, regular + bold
olfparser.exe thumbnail-render "<dir>\*.olf" -o "<dir>\png"
python tools/measure_pitch.py                  # reads pitch off the pixels
```

For a blank-line paragraph break, budget ~2× the pitch
(`font_metrics.paragraph_gap()`); calibrated on Segoe UI only.

### The 0.75 width factor — resolved

`EFFECTIVE_WIDTH_FACTOR` is exactly **72/96**: a points-to-pixels conversion
applied to the horizontal axis only. It is *not* per-character tracking.

Confirmed 2026-07-29 against a real myViewBoard render.
`tools/check_width_factor.py` searches for a case where the two competing
hypotheses predict *inverted* line counts — tracking scales with character
count, a unit-scale error scales with total advance width, so strings of equal
advance width but very different character counts separate them:

| Segoe UI, fs=44, box 1750 | tracking predicts | unit-scale predicts | observed |
|---|---|---|---|
| narrow glyphs (`illtilli` ×25) | 3 lines | 2 lines | **2** |
| wide glyphs (`WMW` ×19) | 2 lines | 3 lines | **3** |

Unit scale won both, and matched the per-line word counts exactly
(`[13, 12]` and `[9, 9, 1]`). Because the correction is strictly proportional to
advance width it is font-size independent, so this one measurement generalises.

Observations live in `tools/ground_truth_wraps.json` and are re-checked by
`tools/check_ground_truth.py` (non-zero exit on failure — wire it into CI). Add
every new render measurement to that file as **data**; the original 23
calibration cases were only ever written up in prose, which is why this took
weeks to settle.

### Font-name resolution

`font_catalog.resolve(name)` maps an arbitrary font name — from a PPTX, say — to
something that will actually render, returning the chosen `family`, whether it is
`portable`, whether the swap `reflows` the text, and a human-readable `reason`.
It draws on myViewBoard's own `google_fonts_catalog.json` (1937 families, lifted
from the app package) plus a hand-maintained list of common non-Google system
fonts. Note the catalog is a naming/classification index, **not** an availability
list: only the 20 portable families render. Its PANOSE data is also patchy — 937
of the 1937 entries had an all-zero vector — so `category` is the field to trust.

## 7. Errors and warnings

Build **errors** (exit non-zero, no file written): unknown key/kind/template, missing
required param, malformed color, `raw` element with duplicate ID, a numeric
animation `duration`, a link with no or several payload keys, `to_page` outside
the document, and any invalid merge geometry (single-cell, off-edge or
overlapping blocks).
Build **warnings** (file written): text block taller than remaining page space,
element extending past canvas, missing glyphs for chosen font (via
`font_metrics.missing_glyphs`), a font that will fall back to Segoe UI, text in a
merged-over cell, and two linked elements overlapping.

The OLF-level validator additionally rejects things only reachable by
post-processing or `raw:` — odd `cell-content` / `merge-cell` indices, an even
merge span, a dense-space `cell-background` out of range, a container whose
length is not `rows × cols`, a non-string animation duration, more than two
animations on one element, a link `ref` that resolves to nothing, a `page-id`
that is not an ordinal numeral, and a `meta` field on a link. Every one of these
is something **myViewBoard accepts silently** while producing a broken file, which
is why the DSL has to be the thing that says no.

Two harnesses guard this, both mutation-tested:

| script | what it proves |
|---|---|
| `tools/check_table_against_app.py` | the `table:` encoding matches the table the app itself wrote, field by field |
| `tools/check_new_features.py` | 14 rejects, 9 accepts, 10 hand-corrupted files and every example still building |

## 8. CLI (Python phase)

```
python -m olf_dsl build  spec.yaml -o out.olf     # build + validate
python -m olf_dsl check  spec.yaml                # parse + validate spec only, no output
python -m olf_dsl templates                       # list templates + params
```

## 9. MCP bundle (end state)

The same package exposed as MCP tools (implemented in `mcp_server.py`):

- `dsl_reference()` — returns this document; clients read it once per session
- `list_templates()` — names + params + one-line descriptions
- `check_spec(spec_yaml)` — validate a spec without writing (for iterating)
- `generate_olf(spec_yaml, filename, output_path?)` — YAML in, .olf path out
- `validate_olf(path)` — structural validation + overlap scan, any .olf
- `measure_text(...)` — glyph-metric measurement, for raw-layer hand-placement

Note the known MCP gotcha from the distribution bundle work: the server must write
into an explicitly configured output directory, not its cwd. Bundle layout mirrors
`for-distribution-v2/` (SKILL.md + engine + fonts + references), with SKILL.md
rewritten to teach the DSL fast path first and raw content.json as the escape hatch.

## 10. Minimal examples

**Smallest valid file:**

```yaml
dsl: 1
pages:
  - template: title_slide
    params: {title: Hello myViewBoard}
```

**Typical lesson page, no coordinates anywhere:**

```yaml
dsl: 1
meta: {title: Water Cycle}
pages:
  - elements:
      - text: {content: The Water Cycle, role: title, align: center}
      - bullets:
          items: [Evaporation, Condensation, Precipitation, Collection]
          bullet: number
      - text: {content: "Source: NOAA", role: caption, at: bottom-right}
```

**Mixed layers:**

```yaml
dsl: 1
pages:
  - elements:
      - text: {content: Geometry, role: heading}
      - shape: {kind: sphere, at: [300, 400], width: 300, height: 300,
                fill: "#FFE600", stroke: "#FF9077", label: "3D"}
      - raw:
          element: {"AI-pen": {"...": "hand-drawn brace glyph"}}
```

## 11. Opt-in styles: Claude style (`claude_*` templates)

A second family of 18 templates, built in Python (`olf_dsl/claude_style.py`) because
they need arithmetic (card grids, table rows, auto-fit sizes) that the YAML
template language cannot express. They return ordinary Layer-2 pages, so
measurement, RTF, IDs and validation are the normal engine path.

**Opt-in only.** Nothing changes unless a page names one of these templates.
`theme:` for the old YAML templates still defaults to `light`; the `claude_*`
templates default to the `claude-gray` palette.

Source: the Claude Design export in `template-study/` (1920x1080), measured from
its XML, then compressed so content stays above y=880 (the app's bottom toolbar
covers anything lower). Design notes: `MD/Claude_Design_Style_Reference.md`.

| Template | Params (besides `eyebrow?`, `variant?: light\|dark`, `theme?`) |
|---|---|
| `claude_title` (dark) | title, subtitle?, footer? |
| `claude_agenda` | title, items[{title, text?, page?}] (2-6; `page` adds a link) |
| `claude_section` | number, title, lead?, rail[], current? |
| `claude_cards` | title, cards[{label?, value?, text?}] (1-6; 4 = 2x2, else 3 columns) |
| `claude_stats` | title, stats[{value, caption}] (2-4) |
| `claude_content` | title, items[], panel[] (code/side panel; `#` lines in accent), note?, numbered? |
| `claude_table` | title, headers[], rows[][], widths[]?, mono_cols[]? (1-8 rows) |
| `claude_steps` | title, steps[str or {title, text}] (2-5), notes[]? |
| `claude_quiz` | question, options[] (2-5, lettered A-E) |
| `claude_vocab` | term, pron?, definition, example? |
| `claude_quote` | quote, by?, role? |
| `claude_ledger` (dark) | title, rows[{label, text}] (1-6); also the closing slide |
| `claude_compare` | title, left{label?, heading, items[1-6]}, right{...same} |
| `claude_timeline` | title, events[{label?, title, text?}] (3-6), current? (0-based) |
| `claude_image` | title, src (PNG/JPEG, relative to spec), kicker?, caption?, credit?, image_w?/image_h? (frame 1000x620, match aspect) |
| `claude_exit_ticket` | prompt, hint?, lines? (1-6, default 4), name_line? (default true) |
| `claude_checklist` | title, items[str or {text, done}] (1-8; 6+ = two columns) |
| `claude_big_number` | value, caption, context? |
| `claude_keynote_figure` | value, label, rail (2-3: value,label), reading? |
| `claude_hanging_numerals` | title, items (exactly 3: title,text) |
| `claude_ratio_split` | title, before, after (value,label), delta, reading? |
| `claude_bar_ledger` | title, items (3-4: label,value,display?), highlight?, source? |
| `claude_lexicon` | term, senses (exactly 2), pron?, usage? |
| `claude_spine` | label (<=24 chars), title, kicker?, lead?, monogram?, date?, counter? |
| `claude_chapter_gate` | number, title; optional kicker, framing, rail, current |
| `claude_index_ledger` | rows; optional current, kicker, counter, framing |
| `claude_staircase` | title, steps; optional eyebrow |
| `claude_annals` | title, events; optional eyebrow, source, counter |
| `claude_horizons` | title, now, next, later; optional eyebrow, source, counter |
| `claude_colloquy` | title, pairs; optional eyebrow, source, counter |
| `claude_brief` | lead, paragraph; optional eyebrow, notes, source, counter |
| `claude_settlement` | rows, line; optional eyebrow, contact, counter |
| `claude_nightfall` | statement, figures; optional accent, eyebrow, contact |
| `claude_whisper` | statement; optional contact, counter |
| `claude_recap_rail` | statement, nodes; optional coda, eyebrow, contact, org, counter |
| `claude_skyline` | title, items; optional accent, reading, eyebrow, source, counter |
| `claude_tally` | title, percent, sentence; optional footnote, reading, eyebrow, source, counter |
| `claude_bridge` | title, start, steps, end; optional reading, eyebrow, source, counter |
| `claude_caliper` | title, rows; optional accent, unit, then_tag, now_tag, reading, source, counter |
| `claude_gamut` | title, rows; optional accent, unit, reading, source, counter |
| `claude_datum` | title, rows; optional accent, reading, source, counter |
| `claude_aperture` | title, segments (3-5, sum 100), total; optional unit, accent, keep_order, reading, source, counter (uses `path:` sectors) |
| `claude_tideline` | title, values (12-36); optional start_label, end_value, end_label, ticks, reading, source, counter (uses `path:` area) |
| `claude_quartet` | title, series (exactly 4); optional accent, reading, source, counter (uses `path:` areas) |
| `claude_horizon` | title; optional lead, meta, eyebrow, counter, source (opening) |
| `claude_masthead` | title, meta, lead; optional dropcap, counter, source (opening) |
| `claude_dossier` | title, cells, chip; optional lead, eyebrow, counter, source (opening) |
| `claude_prologue` | epigraph, attribution, title; optional subtitle, eyebrow, counter, source (opening) |
| `claude_monolith` | title, corners; optional inscription (opening) |
| `claude_corner_weight` | title, name, card_lines; optional eyebrow (opening) |
| `claude_atlas` | title, refs, tag; optional lead (opening) |
| `claude_marquee` | title, numeral; optional lead, eyebrow, counter, source (opening) |
| `claude_poster` | rows; optional eyebrow, counter, source (opening) |
| `claude_terrace` | title, bins, edges; optional mode_label, eyebrow, reading, source, counter |
| `claude_crossover` | title, poles, series; optional accent, eyebrow, reading, source, counter |
| `claude_alloy` | title, segments; optional accent, eyebrow, reading, source, counter |
| `claude_ascent` | title, target, today, actual, start, end; optional eyebrow, reading, source, counter |
| `claude_loom` | title, rows; optional row_labels, col_marks, eyebrow, reading, source, counter |
| `claude_constellation` | title, points, x_name, y_name; optional accent, eyebrow, reading, source, counter |
| `claude_wings` | title, groups, rows; optional accent, eyebrow, reading, source, counter |
| `claude_terminal_frame` | statement, contacts; optional coda, eyebrow, counter |
| `claude_echo_stack` | phrase; optional punct, contact, org, eyebrow, counter |
| `claude_split_curtain` | statement, contacts; optional sub, eyebrow, counter |
| `claude_center_seal` | statement; optional monogram, coda, contact, eyebrow, counter |
| `claude_credits_roll` | statement, credits; optional contact, eyebrow, counter |
| `claude_postscript` | statement, name, role; optional coda, ps, eyebrow, counter |
| `claude_counterpoise` | statement, contacts; optional eyebrow, counter |
| `claude_callback` | claim, landing; optional tag_from, tag_to, contact, strike, eyebrow, counter |
| `claude_half_plate` | title; optional src, caption, lead, eyebrow, source, counter |
| `claude_split_ledger` | title, meta, numeral; optional lead, eyebrow, counter |
| `claude_cover_caption` | title; optional src, caption, eyebrow, counter |
| `claude_cover_coda` | statement; optional src, contact, eyebrow, counter |
| `claude_waypoint` | title, total, current; optional part, label, deck, counter |
| `claude_tiers` | title, tiers; optional recommended, eyebrow, source, counter |
| `claude_video_backdrop` | statement, chip; optional src, url, eyebrow, counter |
| `claude_video_filmstrip` | title, rail; optional src, url, caption, rail_label, eyebrow, counter |
| `claude_video_letterbox` | title; optional src, url, caption, runtime, eyebrow, counter |
| `claude_video_screening_room` | title; optional src, url, meta, eyebrow, counter |
| `claude_video_side_reel` | title, chapters; optional src, url, reading, caption, eyebrow, counter |
| `claude_circuit` | title, stations; optional eyebrow, source, counter |
| `claude_consortium` | title, marks; optional footnote, eyebrow, source, counter |
| `claude_roster` | title, members; optional eyebrow, source, counter |

**82 templates in all** (the 5 `claude_video_*` templates render a poster frame + play glyph, not playable video; `url` becomes a text link) (half_plate, split_ledger, cover_caption and cover_coda deliberately let plates/panels/scrims run to y=1080; all text stays above y=880) (last 23 ported; the 16 chart templates draw every mark from the data in true proportion from a zero baseline, one accent mark per chart from dreamid27/frontend-slides layout presets; see `MD/Frontend_Slides_Study.md`). Per-template examples (one small YAML + built `.olf` each) and a
one-page index for other LLMs live in `examples/claude/` (start at `CATALOG.md`; cream variants in `examples/claude/cream/`, built as `*_cream.olf`; rebuild with
`python tools/build_claude_examples.py`, which also fails on content below y=880).
All-in-one demos: `examples/claude_style_gallery.yaml` (18 pages, one per template).
Quote any YAML flow-mapping value that contains a comma.

**Bold-pack palettes (added 2026-10-13):** `signal` (navy + cream, antique gold), `editorial-forest` (oat cream + forest green, dusty rose) and `soft-editorial` (warm paper, pastel pink; its dark surface is derived, the source pack is light-only). Colours only; fonts stay Gelasio + Courier New because the pack's faces are not bundled in myViewBoard. `examples/claude_palette_sampler.yaml` shows 8 templates in each; `python tools/build_palette_gallery.py <name>` builds the full 82-page gallery in any palette.

**All 31 remaining bold-pack systems** are available as colour-only palettes by slug, generated in `olf_dsl/bold_palettes.py` (`8-bit-orbit`, `biennale-yellow`, `block-frame`, `blue-professional`, `bold-poster`, `broadside`, `capsule`, `cartesian`, `cobalt-grid`, `coral`, `creative-mode`, `daisy-days`, `editorial-tri-tone`, `emerald-editorial`, `grove`, `long-table`, `mat`, `monochrome`, `neo-grid-bold`, `peoples-platform`, `pin-and-paper`, `pink-script`, `playful`, `raw-grid`, `retro-windows`, `retro-zine`, `sakura-chroma`, `scatterbrain`, `stencil-tablet`, `studio`, `vellum`). Each gives two surfaces' anchor colours; hairline/ghost/panel are derived and muted/small-accent are pushed to >= 4.5:1. `python tools/build_palette_index.py` builds `examples/claude_palette_index.olf` (36 palettes x title/stats/skyline). Layout, decoration and fonts of the source systems are not ported.

**Per-palette font pairings (added 2026-10-13):** every bold-pack palette (and signal / editorial-forest / soft-editorial) carries `"fonts": {"display", "body", "mono"}` in `PALETTES`; `claude_style._set_fonts(theme)` swaps `FONTS` at `Page` creation and around every validator. Pairings (display / body) live in `bold_palettes.FONT_PAIRS`, drawn only from the 20 myViewBoard-bundled families (e.g. broadside Oswald/Inter, bold-poster Playfair Display/Merriweather, playful Poppins/Poppins, pin-and-paper Comic Relief/Nunito, raw-grid Noto Sans, retro-windows Arimo); mono stays Courier New; `claude-gray`/`claude-cream` keep Gelasio. All 82 templates were re-laid-out so no text boxes overlap under any of the 24 distinct pairs (stack heights come from `text_h`, sizes step down when a font is tall) and text stays <= y=880. **Caveat:** Comic Relief, Inter, Merriweather, Nunito, Oswald, Playfair Display and Raleway are not bundled on Android, so these pairings are Windows-portable only. Thumbnails from the Pillow renderer do not show the paired fonts accurately; judge in the app.

**Wrap safety (2026-10-13):** the app wraps at the whole-px font size (`round(pt*4/3)`, e.g. 26 pt -> 35 px = +1%) and slightly before the metric limit (lines >= ~0.985 of width*0.75 wrapped in Inter/Merriweather saves). `claude_style._lines` now measures at the rounded size, and `Page.text` widens a box up to 12% (shifting x for right/center; `grow=False` opts out) when a line is borderline (>0.975) or an orphan word could be avoided. App-saved copies from the first font run are in `template-study/_app_saved_fonts_v1/`.

**Palettes available:** `claude-gray` (default; gray + ochre, measured from the Claude Design export) and `claude-cream` (claude.com brand look: cream `#FAF9F5`, terracotta `#CC785C`; verified by rebuilding the whole gallery with only `theme: claude-cream` added, see `examples/claude_style_gallery_cream.yaml`).

**Changing the colour scheme later:** add an entry to `claude_style.PALETTES`
(a `light` and a `dark` surface with the same role names) and pass
`theme: <name>` on a page. No layout code names a hex value. Fonts live in
`claude_style.FONTS` (display / body / mono); the current set uses **Gelasio**
(bundled; metric clone of Georgia) for text and **Courier New Bold** for the mono
role (`MONO_BOLD`). Cousine was dropped for mono on 2026-10-12: it sets
USE_TYPO_METRICS, so myViewBoard places its baseline about 0.2 em too high and
clips the first line's glyph tops (real render; see
`MD/OLF_Font_Behavior_Atlassian_Research.md` 5d). Courier New has identical
advance widths, so layout is unchanged. Android/macOS handling of Courier New is
unverified.

**Known approximations vs the Claude Design export:**
- `text:` now has `tracking` (Windows) but no line-height control; the templates do
  not use tracking yet.
- Hairlines/ghost tints are pre-composited solids (OLF alpha unconfirmed):
  light `#D1D0D0`, dark `#454443`.
- Cards are surface-filled rects with a hairline stroke (outline-only is not
  available); square corners.
- `thumbnails.py` previews Gelasio with Georgia and Courier New with Segoe UI
  (no mono face available there); real rendering is by the app.
- Not yet opened in myViewBoard on Windows or Android.

## 12. vnext / OLFX dialect (2026-10-20, EXPERIMENTAL, macOS-only)

`python -m olf_dsl build spec.yaml -o out.olfx` writes the **vnext** shape instead of
legacy. `--dialect auto|legacy|vnext` (default `auto` = vnext iff the output ends in
`.olfx`). `--keep-rtf` keeps the RTF `custom-data` on text boxes (test knob).

**OLFX is not public.** Only myViewBoard for macOS opens and saves it; Windows and
Android do not list `.olfx` in their file pickers (Windows/Flutter/Hub support is
planned for 2027 Q1). An `.olfx` from the DSL is a Mac-only test artefact. Legacy
`.olf` remains the default and is untouched.

Implementation: `olf_dsl/vnext.py` converts the finished legacy content dict (so every
template and expander is unchanged), then `check_vnext()` self-checks. Shape derived
from real Mac saves, details in `MD/OLFX_vnext_findings.md`. Mapped: textarea,
image = `image:` (png/jpeg, media untouched; generated test pending), curve = `curve:` (quadratic `path`, confirmed, but arrowheads are NOT drawn; `--curve-form arc|auto` writes Mac's arc polyline instead, test pending), polyline = `line:` (shape read off a Mac upgrade, generated test pending; 3 pts elbow, 4+ pts path), path (confirmed on Mac 2026-10-20; `A` arcs are written as cubics, H/V as L; `--path-points` is only a test knob),
polygon (all `shape:` kinds that are flat polygons), ellipse (`circle`/`oval`, bullets),
flat-colour backgrounds. **Everything else is a build error** (table,
quadrant, 3D shapes, video, animations, links, rotated text/ellipses):
no Mac save of those has been observed, and a wrong guess would look like a Mac bug.
`inspect` understands vnext files (it skips the legacy-only rules).

Confirmed 2026-10-20: the generated text/polygon/ellipse files open and re-save on Mac
without RTF (see `examples/vnext/README.md` results). Open points are listed there.

## 13. Theme packs and design families (not published yet)

The engine has a loader for theme packs (`olf_dsl/themepack.py`, `olf_dsl/themes/<name>/`), and
Python modules for three design families (`orbit_*`, `cartesian_*`, `rawgrid_*`). None of these templates are published
in this repository yet: they are still being refined. Only the `claude_*` layouts (section 11) and the five
basic templates (section 3) are supported.
