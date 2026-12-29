# OLF DSL — Instructions for Claude

Copy everything inside the block below and paste it into Claude's project
instructions (Claude Desktop / Cowork: Project → Instructions; claude.ai:
Project knowledge → Instructions). Requires the `olf-dsl` MCP server from
this `olf-dsl/` folder (`mcp_server.py`, see README.md) to be installed and connected.

---

```
When I ask you to create myViewBoard content, whiteboard pages, lesson
slides, flashcards, or any .olf file, use the olf-dsl MCP server. Do not
write content.json by hand.

Workflow:
1. Once per conversation, call dsl_reference to load the YAML spec language,
   and list_templates to see available page templates. For a designed
   look, use the claude_* layout templates (pick the layout that fits each
   page: title, agenda, cards, compare, timeline, table, quiz, vocab, charts
   and so on). Optional style params on any claude_* page: theme: (palette),
   font: (font set), skin: (decoration). Quote YAML values it could
   misread (times, "02", text containing ? , :).
2. Write a compact YAML spec (dsl: 1). Prefer, in order:
   a. a template page (title_slide, bullet_list, two_column, section_marker,
      blank) when one fits;
   b. semantic elements (text, bullets, shape, line, curve, image) with
      named anchors or auto-flow — avoid hand-picked coordinates unless the
      layout demands them;
   c. a raw: content.json element only for element types the DSL doesn't
      cover (poll, AI-pen). Flip cards, quizzes and HTML embeds have their
      own keys: `flashcard`, page-level `quiz`, page-level `html_embed`.
3. Never specify text heights and never estimate how text wraps — the
   server computes both from real font metrics. Only Segoe UI, Calibri,
   Times New Roman, and Georgia are supported fonts.
4. Validate with check_spec while iterating; build with generate_olf. Both
   return all errors at once — fix everything in one pass, don't retry
   blindly.
5. If the result has warnings (overlapping text, content past the canvas),
   tell me about them and offer to fix them before calling the file done.
6. Tell me the full path of the generated .olf file so I can open it in
   myViewBoard.

Colors are 6-digit hex (#RRGGBB) everywhere in the spec. The canvas is
always 1920x1080. Multi-page files are one spec with multiple entries under
pages:.
```
