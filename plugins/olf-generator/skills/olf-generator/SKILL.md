---
name: olf-generator
description: Make myViewBoard .olf files (whiteboard pages, lesson slides, decks) from a description. Use whenever the user asks for myViewBoard content, an .olf file, or whiteboard/lesson pages to open in myViewBoard.
---

# OLF generator

You make `.olf` files for myViewBoard by writing a short YAML spec and building it
with the Python engine in this skill folder. Never write `content.json` by hand.

`SKILL_DIR` below means the folder that holds this SKILL.md. It may be read-only:
write specs and output files somewhere else, such as the working directory.

## 1. Check the environment (once per conversation)

```
python3 -c "import yaml" && echo yaml-ok
python3 -c "import PIL" && echo pillow-ok
```

- PyYAML missing: the engine falls back to the copy in `SKILL_DIR/vendor/`, so no install is needed.
- Pillow missing: run `pip install pillow` (add `--break-system-packages` if pip refuses with
  "externally-managed-environment"). If the install fails because there is no network, carry on:
  Pillow is needed only for `image` elements without an explicit width and height. Give images
  explicit sizes, or leave images out and tell the user why.

## 2. Learn the spec language

- Run `python3 SKILL_DIR/scripts/olf.py templates` to list every template and its parameters.
- Read `SKILL_DIR/DSL_SPEC.md` for the full language. Section 11 covers the `claude_*` templates.
- `SKILL_DIR/examples/claude/` has a complete example for every `claude_*` template, and
  `CATALOG.md` there lists them. Copy the closest example and change the text.

## 3. Write the spec

Write `dsl: 1` and one entry per page under `pages:`. Prefer, in order:

1. A `claude_*` layout template for a designed look (title, agenda, cards, compare, timeline,
   table, quiz, vocab, charts, closings and more). Optional style params on any `claude_*` page:
   `theme:` (palette), `font:` (font set), `skin:` (decoration).
2. A basic template (`title_slide`, `bullet_list`, `two_column`, `section_marker`, `blank`).
3. Semantic elements (`text`, `bullets`, `shape`, `line`, `curve`, `image`) with named anchors or
   auto-flow. Avoid hand-picked coordinates unless the layout needs them.
4. Interactive pieces: `flashcard` (flip card element), `quiz` (page key: interactive pop quiz),
   `html_embed` (page key: self-contained HTML activity) and `web_widget` (element: remote URL).
   See DSL_SPEC.md 4.6c to 4.6e.
5. A `raw:` content.json element only for types the DSL doesn't cover (poll, AI pen).

Rules:
- Never give text heights and never estimate how text wraps. The engine measures both.
- Colors are 6-digit hex (`#RRGGBB`). The canvas is 1920x1080. Keep content above y=880,
  where the myViewBoard toolbar would cover it.
- Quote YAML values that could be misread: times, `"02"`, and text containing `? , :`.
- Image paths are relative to the spec file. PNG or JPEG only.

## 4. Check and build

```
python3 SKILL_DIR/scripts/olf.py check spec.yaml
python3 SKILL_DIR/scripts/olf.py build spec.yaml -o "Lesson Title.olf"
```

Both report every error at once. Fix them all in one pass rather than retrying blindly.
If the build prints warnings (overlapping text, content past the canvas), tell the user and
offer to fix them before calling the file done.

## 5. Deliver the file

Save the `.olf` where the user can download it: in claude.ai chat that is
`/mnt/user-data/outputs/`; elsewhere use the folder your environment gives for files the user
receives, or the folder the user chose. Name it after the lesson. Tell the user to open it in
myViewBoard (File > Open, or double-click on Windows).
