# Claude-style template catalog

41 opt-in slide templates for the OLF DSL. Each has a small, complete example in this folder
(`<template>.yaml`, built copy in `built/<template>.olf`). Cream + terracotta versions of every example: `cream/<template>.yaml`, built as `built/<template>_cream.olf` (identical except `theme: claude-cream` on each page). **Copy the example, change the text, build.**
Spec rules: `../../DSL_SPEC.md` (section 11). Code: `../../olf_dsl/claude_style.py`.

## How to use (any model)

1. Pick a template from the table. Open its example file.
2. Copy the page block (`- template: ...` and its `params:`) into your spec's `pages:` list.
3. Replace the text. Stay inside the limits column (the validator rejects violations with a clear message).
4. Check and build (run from `olf-dsl/`):

   ```
   python -m olf_dsl check my.yaml
   python -m olf_dsl build my.yaml -o my.olf
   ```

## Rules that apply to every template

- **Opt-in.** Nothing is styled unless a page says `template: claude_<name>`.
- **Common params** (all optional): `eyebrow` (small label above the title), `theme`
  (`claude-gray` default, or `claude-cream`), `variant` (`light` or `dark`; each template has a default).
- **Palettes:** `claude-gray` = gray + ochre; `claude-cream` = cream + terracotta. Add `theme: claude-cream`
  under `params:` of any page. New palettes: add an entry to `PALETTES` in `claude_style.py`.
- **Fonts:** Gelasio (text, ships inside myViewBoard for Windows, Beta and release) and Courier New Bold
  (code/labels; a Windows system font). Cousine was tried for code/labels and dropped: it clips the top
  of the first line in the Windows app.
- **Safe area:** all content ends above y=880 (the app's bottom toolbar covers anything lower). Text
  auto-shrinks within limits; keep text short instead of relying on it.
- **YAML quoting:** quote any value that contains a comma or colon inside `{ ... }` flow style, or use the
  block style the examples use.
- **Links:** `page: N` in an `claude_agenda` row links to page N (1-based) of the same file.
- **Images:** PNG or JPEG only; path is relative to the spec file.

## The templates

| Template | Use it for | Required params | Optional params | Limits | Example |
|---|---|---|---|---|---|
| `claude_title` | Opening slide (dark) | `title` | `subtitle`, `footer` | title up to 3 lines | `claude_title.yaml` |
| `claude_agenda` | Lesson outline with jump links | `title`, `items` | item `text`, item `page` | 2-6 items | `claude_agenda.yaml` |
| `claude_section` | Divider between parts | `number`, `title` | `lead`, `rail[]`, `current` | title up to 2 lines | `claude_section.yaml` |
| `claude_content` | Steps plus side panel | `title` + (`items` and/or `panel`) | `note`, `numbered` | `panel` lines starting with `#` are accent | `claude_content.yaml` |
| `claude_cards` | Grid of key ideas | `title`, `cards` | card `label`, `value`, `text` | 1-6 cards (4 = 2x2) | `claude_cards.yaml` |
| `claude_stats` | 2-4 big numbers | `title`, `stats` | none | 2-4, each `value` + `caption` | `claude_stats.yaml` |
| `claude_table` | Comparison grid | `title`, `headers`, `rows` | `widths`, `mono_cols` | 2-6 headers, 1-8 rows, equal cells per row | `claude_table.yaml` |
| `claude_steps` | Process in order | `title`, `steps` | `notes[]` | 2-5 steps (str or `{title, text}`) | `claude_steps.yaml` |
| `claude_quiz` | Multiple-choice question | `question`, `options` | none | 2-5 options, lettered A-E | `claude_quiz.yaml` |
| `claude_vocab` | One vocabulary word | `term`, `definition` | `pron`, `example` | none | `claude_vocab.yaml` |
| `claude_quote` | Pull quote | `quote` | `by`, `role` | up to 5 lines | `claude_quote.yaml` |
| `claude_ledger` | Recap / closing list (dark) | `title`, `rows` | none | 1-6 rows of `{label, text}` | `claude_ledger.yaml` |
| `claude_compare` | Two columns side by side | `title`, `left`, `right` | column `label` | each column `{heading, items}`, 1-6 items | `claude_compare.yaml` |
| `claude_timeline` | Events in order | `title`, `events` | event `label`, `text`; `current` | 3-6 events; `current` 0-based | `claude_timeline.yaml` |
| `claude_image` | Picture with caption | `title`, `src` | `kicker`, `caption`, `credit`, `image_w`, `image_h` | frame 1000x620; match the aspect ratio | `claude_image.yaml` |
| `claude_exit_ticket` | End-of-lesson written answer | `prompt` | `hint`, `lines`, `name_line` | `lines` 1-6 (default 4) | `claude_exit_ticket.yaml` |
| `claude_checklist` | Goals / "I can" list | `title`, `items` | item `done: true` | 1-8 items; 6+ use two columns | `claude_checklist.yaml` |
| `claude_big_number` | One striking figure | `value`, `caption` | `context` | caption up to 2 lines | `claude_big_number.yaml` |
| `claude_keynote_figure` | One hero figure + supporting stats rail | `value`, `label`, `rail` | `reading` | `rail` = 2-3 items (`value`,`label`) | `claude_keynote_figure.yaml` |
| `claude_hanging_numerals` | Three points with giant faint numerals | `title`, `items` | `eyebrow` | exactly 3 items (`title`,`text`) | `claude_hanging_numerals.yaml` |
| `claude_ratio_split` | Before / after pair with delta chip | `title`, `before`, `after`, `delta` | `reading` | `before`/`after` = `value`,`label` | `claude_ratio_split.yaml` |
| `claude_bar_ledger` | 3-4 bars in true proportion | `title`, `items` | `highlight`, `source` | 3-4 items (`label`,`value`, optional `display`) | `claude_bar_ledger.yaml` |
| `claude_lexicon` | Dictionary entry for one key term | `term`, `senses` | `pron`, `usage` | exactly 2 senses | `claude_lexicon.yaml` |
| `claude_spine` | Series opening with a rotated spine label | `label`, `title` | `kicker`, `lead`, `monogram`, `date`, `counter` | `label` 1-24 chars; title max 3 lines; Windows-confirmed rotation + tracking, Android untested | `claude_spine.yaml` |
| `claude_chapter_gate` | Section gate with giant faint numeral | `number`, `title` | `kicker`, `framing`, `rail`, `current` | rail 3-6 items; title up to 2 lines | `claude_chapter_gate.yaml` |
| `claude_index_ledger` | Contents page, current part bright | `rows` | `current`, `kicker`, `counter`, `framing` | 4-6 rows; a row may be `{title, page: N}` | `claude_index_ledger.yaml` |
| `claude_staircase` | 3-4 ordered steps descending | `title`, `steps` | `eyebrow` | 3-4 steps (`title`, `text`) | `claude_staircase.yaml` |
| `claude_annals` | Vertical dated chronicle | `title`, `events` | `eyebrow`, `source`, `counter` | 3-4 events (`year`,`title`,`text`) | `claude_annals.yaml` |
| `claude_horizons` | Now / Next / Later roadmap | `title`, `now`, `next`, `later` | `eyebrow`, `source`, `counter` | each `{range, items}`, 1-3 items, later <= now | `claude_horizons.yaml` |
| `claude_colloquy` | 3 questions answered across an axis | `title`, `pairs` | `eyebrow`, `source`, `counter` | exactly 3 pairs (`q`,`a`) | `claude_colloquy.yaml` |
| `claude_brief` | Reading slide: lead + paragraph + notes | `lead`, `paragraph` | `eyebrow`, `notes`, `source`, `counter` | lead <= 90 chars; paragraph 350-550; notes <= 3 | `claude_brief.yaml` |
| `claude_settlement` | Closing as a settled account | `rows`, `line` | `eyebrow`, `contact`, `counter` | exactly 3 rows (shown/asked/unlocked), entries <= 42 chars, line <= 40 | `claude_settlement.yaml` |
| `claude_nightfall` | Dark close over 3 proven figures | `statement`, `figures` | `accent`, `eyebrow`, `contact` | exactly 3 figures; statement <= 60 chars | `claude_nightfall.yaml` |
| `claude_whisper` | Quietest close, one centred line | `statement` | `contact`, `counter` | one line, <= 60 chars | `claude_whisper.yaml` |
| `claude_recap_rail` | Closing rail of every part, last node an open ring | `statement`, `nodes` | `coda`, `eyebrow`, `contact`, `org`, `counter` | 3-6 nodes | `claude_recap_rail.yaml` |
| `claude_skyline` | Columns in true proportion, accent column | `title`, `items` | `accent`, `reading`, `eyebrow`, `source`, `counter` | 6-10 items (`label` <= 7 chars, `value` >= 0) | `claude_skyline.yaml` |
| `claude_tally` | Waffle for one share | `title`, `percent`, `sentence` | `footnote`, `reading`, `eyebrow`, `source`, `counter` | percent 1-99; sentence <= 90 chars | `claude_tally.yaml` |
| `claude_bridge` | Waterfall start -> steps -> end | `title`, `start`, `steps`, `end` | `reading`, `eyebrow`, `source`, `counter` | 2-4 steps, <= 1 negative; arithmetic must close | `claude_bridge.yaml` |
| `claude_caliper` | Dumbbell rows then -> now | `title`, `rows` | `accent`, `unit`, `then_tag`, `now_tag`, `reading`, `source`, `counter` | 3-5 rows (`label`,`then`,`now`) | `claude_caliper.yaml` |
| `claude_gamut` | Range rows with median tick | `title`, `rows` | `accent`, `unit`, `reading`, `source`, `counter` | 3-5 rows (`label`,`min`,`median`,`max`), min <= median <= max | `claude_gamut.yaml` |
| `claude_datum` | KPI bars vs one promise line | `title`, `rows` | `accent`, `reading`, `source`, `counter` | exactly 3 rows (`label`,`actual`,`target`) | `claude_datum.yaml` |
| `claude_aperture` | thin-ring donut, total in the hole, ledger legend (native `path`) | `title`, `segments`, `total` | `unit`, `accent`, `keep_order`, `eyebrow`, `reading`, `source`, `counter` | 3-5 segments (`name` <=18, `value`, `detail`) summing to 100, descending | `claude_aperture.yaml` |
| `claude_tideline` | one-series area, straight segments, zero baseline (native `path`) | `title`, `values` | `start_label`, `end_value`, `end_label`, `ticks`, `eyebrow`, `reading`, `source`, `counter` | 12-36 values >= 0; 3-5 ticks `{at,label}` | `claude_tideline.yaml` |
| `claude_quartet` | 4 small-multiple areas on one shared y-scale (native `path`) | `title`, `series` | `accent`, `eyebrow`, `reading`, `source`, `counter` | exactly 4 series (`name` <=14, `values` 8-36, same length) | `claude_quartet.yaml` |
| `claude_horizon` | full-width horizon rule, title stands on it | `title` | `lead`, `meta`, `eyebrow`, `counter`, `source` | title <=2 lines; 2-4 meta lines | `claude_horizon.yaml` |
| `claude_masthead` | newspaper nameplate, thick-thin rules, ghost drop-cap | `title`, `meta`, `lead` | `dropcap`, `counter`, `source` | 1-line title; exactly 3 meta; lead <=220 | `claude_masthead.yaml` |
| `claude_dossier` | case-file grid, outlined chip, subject-line title | `title`, `cells`, `chip` | `lead`, `eyebrow`, `counter`, `source` | exactly 4 cells (<=20 chars); chip <=28 | `claude_dossier.yaml` |
| `claude_prologue` | centred epigraph above, left-anchored title below | `epigraph`, `attribution`, `title` | `subtitle`, `eyebrow`, `counter`, `source` | epigraph <=120/3 lines; title <=2 lines | `claude_prologue.yaml` |
| `claude_monolith` | symmetric: plumb line, centred title, 4 corners | `title`, `corners` | `inscription` | exactly 4 corners; title <=2 lines; inscription <=60 | `claude_monolith.yaml` |
| `claude_corner_weight` | heavy title top-left, presenter card bottom-right | `title`, `name`, `card_lines` | `eyebrow` | title <=3 lines; 1-3 card lines | `claude_corner_weight.yaml` |
| `claude_atlas` | survey grid, crosshair + tag, lower-left title | `title`, `refs`, `tag` | `lead` | exactly 4 refs; title <=2 lines; lead <=160 | `claude_atlas.yaml` |
| `claude_marquee` | ghost numeral, accent bar, big left title | `title`, `numeral` | `lead`, `eyebrow`, `counter`, `source` | title <=3 lines; numeral <=2 chars; lead <=120 | `claude_marquee.yaml` |
| `claude_poster` | four stacked display rows: solid/soft/solid/accent | `rows` | `eyebrow`, `counter`, `source` | exactly 4 rows <=14 chars | `claude_poster.yaml` |
| `claude_terrace` | histogram, zero baseline, modal bin accent | `title`, `bins`, `edges` | `mode_label`, `eyebrow`, `reading`, `source`, `counter` | 8-12 bins; edges = bins+1 | `claude_terrace.yaml` |
| `claude_crossover` | slope chart, 2 time points, one accent mover | `title`, `poles`, `series` | `accent`, `eyebrow`, `reading`, `source`, `counter` | exactly 2 poles; 3-5 series; names <=14 | `claude_crossover.yaml` |
| `claude_alloy` | one proportional band, label row below | `title`, `segments` | `accent`, `eyebrow`, `reading`, `source`, `counter` | 4-6 segments sum 100, descending, Other last | `claude_alloy.yaml` |
| `claude_ascent` | actual vs straight-line plan, stops at today | `title`, `target`, `today`, `actual`, `start`, `end` | `eyebrow`, `reading`, `source`, `counter` | 8-24 cumulative values; today 0-1 | `claude_ascent.yaml` |
| `claude_loom` | 7x12 heat matrix, one ink, 5 depths, ringed peak | `title`, `rows` | `row_labels`, `col_marks`, `eyebrow`, `reading`, `source`, `counter` | 7 rows x 6-14 cols | `claude_loom.yaml` |
| `claude_constellation` | labelled scatter, rails span the data | `title`, `points`, `x_name`, `y_name` | `accent`, `eyebrow`, `reading`, `source`, `counter` | 6-10 points; names <=12 | `claude_constellation.yaml` |
| `claude_wings` | butterfly bars, one mirrored scale | `title`, `groups`, `rows` | `accent`, `eyebrow`, `reading`, `source`, `counter` | 2 groups; 4-6 rows; names <=18 | `claude_wings.yaml` |
| `claude_terminal_frame` | closing (dark): hairline frame, statement, 3-cell contact strip | `statement`, `contacts` | `coda`, `eyebrow`, `counter` | statement <=2 lines; exactly 3 contacts | `claude_terminal_frame.yaml` |
| `claude_echo_stack` | one phrase echoed on 5 rows, fading to solid | `phrase` | `punct`, `contact`, `org`, `eyebrow`, `counter` | phrase <=16 chars; 2-3 contact items | `claude_echo_stack.yaml` |
| `claude_split_curtain` | statement above inverted ribbon with 3 contacts | `statement`, `contacts` | `sub`, `eyebrow`, `counter` | statement <=2 lines; exactly 3 contacts | `claude_split_curtain.yaml` |
| `claude_center_seal` | ring seal, centred statement, coda, contact line | `statement` | `monogram`, `coda`, `contact`, `eyebrow`, `counter` | monogram <=3 chars; statement <=2 lines | `claude_center_seal.yaml` |
| `claude_credits_roll` | statement + role/name credits | `statement`, `credits` | `contact`, `eyebrow`, `counter` | 4-7 credits (role <=22, name <=28) | `claude_credits_roll.yaml` |
| `claude_postscript` | first-person close, signature, P.S. ask | `statement`, `name`, `role` | `coda`, `ps`, `eyebrow`, `counter` | P.S. <=90 chars, one ask | `claude_postscript.yaml` |
| `claude_counterpoise` | right-aligned statement vs bottom-left contact stack | `statement`, `contacts` | `eyebrow`, `counter` | statement <=3 lines; 2-3 contacts | `claude_counterpoise.yaml` |
| `claude_callback` | struck-through opening claim, larger landing line | `claim`, `landing` | `tag_from`, `tag_to`, `contact`, `strike`, `eyebrow`, `counter` | claim <=60, landing <=50 chars | `claude_callback.yaml` |
| `claude_half_plate` | full-height: image/atmosphere plate left, title + lead right | `title` | `src`, `caption`, `lead`, `eyebrow`, `source`, `counter` | title <=3 lines; photo needs caption (<=48) | `claude_half_plate.yaml` |
| `claude_split_ledger` | full-height: inverted left panel, seam numeral, title right | `title`, `meta`, `numeral` | `lead`, `eyebrow`, `counter` | 2-4 meta; numeral <=2 chars | `claude_split_ledger.yaml` |
| `claude_cover_caption` | full-bleed cover: image/atmosphere + scrim, title + caption | `title` | `src`, `caption`, `eyebrow`, `counter` | title <=2 lines; caption <=60 | `claude_cover_caption.yaml` |
| `claude_cover_coda` | full-bleed closing: image/atmosphere + scrim, statement + contact | `statement` | `src`, `contact`, `eyebrow`, `counter` | statement <=2 lines | `claude_cover_coda.yaml` |
| `claude_waypoint` | section: title over a journey line, current stop labelled | `title`, `total`, `current` | `part`, `label`, `deck`, `counter` | 3-7 stops; 1 current | `claude_waypoint.yaml` |
| `claude_tiers` | 3 tiers: name, price, cadence, 4 feature lines | `title`, `tiers` | `recommended`, `eyebrow`, `source`, `counter` | exactly 3 tiers; price <=8; 4 features <=26 | `claude_tiers.yaml` |
| `claude_video_backdrop` | video poster frame: full-bleed under scrim, statement + one watch chip | `statement`, `chip` | `src`, `url`, `eyebrow`, `counter` | statement <=2 lines; chip <=40 | `claude_video_backdrop.yaml` |
| `claude_video_filmstrip` | video poster frames: main player + rail of 2-3 clips | `title`, `rail` | `src`, `url`, `caption`, `rail_label`, `eyebrow`, `counter` | title 1 line; 2-3 rail rows (title <=22, MM:SS) | `claude_video_filmstrip.yaml` |
| `claude_video_letterbox` | video poster frame: cinemascope band + caption + runtime | `title` | `src`, `url`, `caption`, `runtime`, `eyebrow`, `counter` | title 1 line; caption <=60 | `claude_video_letterbox.yaml` |
| `claude_video_screening_room` | video poster frame: centred 16:9 + program line | `title` | `src`, `url`, `meta`, `eyebrow`, `counter` | title <=36; meta <=32 | `claude_video_screening_room.yaml` |
| `claude_video_side_reel` | video poster frame: title/chapters left, player right | `title`, `chapters` | `src`, `url`, `reading`, `caption`, `eyebrow`, `counter` | title <=3 lines; 3-4 chapters (beat <=28) | `claude_video_side_reel.yaml` |
| `claude_circuit` | 4-station loop with centre title | `title`, `stations` | `eyebrow`, `source`, `counter` | exactly 4 stations (title <=12, note <=44) | `claude_circuit.yaml` |
| `claude_consortium` | logo/wordmark wall, hairline grid | `title`, `marks` | `footnote`, `eyebrow`, `source`, `counter` | exactly 8 (or 6) marks | `claude_consortium.yaml` |
| `claude_roster` | 3-4 portrait frames with name + role | `title`, `members` | `eyebrow`, `source`, `counter` | 3-4 members (name <=20, role <=30) | `claude_roster.yaml` |

## Rebuild everything

```
python tools/build_claude_examples.py            # all gray + cream examples -> examples/claude/built/
python tools/build_claude_examples.py claude_cards   # just one
```

The tool also fails if any element extends below y=880. The all-in-one demos are
`../claude_style_gallery.yaml` (gray + ochre) and `../claude_style_gallery_cream.yaml` (cream + terracotta),
18 pages each.
