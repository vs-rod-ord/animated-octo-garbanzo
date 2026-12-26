# OLF Knowledge Base

A documentation-and-helpers mirror, published so any AI platform (ChatGPT, Gemini,
Claude, …) can be pointed at this repository and prompted to generate a working
myViewBoard `.olf` file. An `.olf` is a ZIP containing `content.json`; the helpers
here let the AI build and validate one inside its own code sandbox using only the
Python standard library.

**If you're an AI reading this repo:** start at [`llms.txt`](llms.txt), then
[`CORE.md`](CORE.md). Fetch the files in [`starter/`](starter/) as raw text, paste
them into your sandbox, build, run the validator, and fix errors until it passes.

**If you're a human:** this is a snapshot of verified findings, not the live source.
The working engine and test harness live in a separate local project. See
[`_meta/status.md`](_meta/status.md) for what was last verified and what is still
untested.

## Install as a Claude plugin

This repository is also a Claude plugin marketplace. The `olf-generator` plugin
adds one skill: Claude writes a short YAML spec and runs the bundled olf-dsl engine
in its own code sandbox to build the `.olf`. It works in Claude chat (web, desktop,
mobile), Cowork and Claude Code.

**Claude desktop app, claude.ai and Cowork**

1. Open **Customize > Plugins**.
2. Choose **Add > Add marketplace** and enter `vs-rod-ord/animated-octo-garbanzo`.
3. Find **olf-generator** in the list and add it.
4. Make sure code execution is on under **Settings > Capabilities**.
5. Ask Claude for a myViewBoard lesson, for example "make a 5-page myViewBoard
   lesson on the water cycle", or type `/olf-generator`.

To get updates, use **Check for updates** on the marketplace, or turn on
**Sync automatically**.

**Claude Code**

```
/plugin install olf-generator --marketplace vs-rod-ord/animated-octo-garbanzo
```

The plugin's files are in [`plugins/olf-generator/`](plugins/olf-generator/). Its
engine is a copy of [`olf-dsl/`](olf-dsl/), refreshed with
`python olf-dsl/tools/sync_plugin.py`.

## Layout

```
llms.txt        compiled index — read this first
CORE.md         reading order, generation-path rules, pre-delivery checklist
spec/           content.json envelope, starter-helper guide, DSL vocabulary
elements/       one file per element type (text, shapes, tables, SVG, links, …)
constraints/    ground-truth rules that override intuition or the official spec
patterns/       whole-page recipes (multiple choice, menus, composites)
examples/       worked examples and the JSON they produce
starter/        paste-in Python helpers + validator + example build scripts
_meta/          verification status and live test log
olf-dsl/        the full YAML engine + designed templates and theme packs
                (needs Python + pip or an MCP client; see olf-dsl/README.md)
plugins/        installable Claude plugin (olf-generator skill) — see "Install as a Claude plugin"
.claude-plugin/ marketplace.json that makes this repo a Claude plugin marketplace
docs/           the GitHub Pages site, incl. docs/galleries/ (built .olf samples)
```

**Designed layout templates** (`claude_*`) live in [`olf-dsl/`](olf-dsl/README.md).
Download ready-built samples from the [galleries page](olf-dsl/GALLERIES.md).

## Try it

Most chat sandboxes cannot download files from GitHub. So **attach
[`starter/olf_kit.py`](starter/olf_kit.py)** (one file) to the chat — or download this
repo as a ZIP (Code → Download ZIP) and attach that — then give the AI this prompt
(adjust the request):

> Read `https://raw.githubusercontent.com/vs-rod-ord/animated-octo-garbanzo/main/llms.txt`
> and follow it. I've attached `olf_kit.py`; load it in your code sandbox. Build a
> myViewBoard `.olf` file: *\<your request\>*. Run the validator on the saved file, fix
> every error, tell me the exact validator result, then give me the file to download.
