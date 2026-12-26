#!/usr/bin/env python3
"""Copy the live engine into the installable Claude plugin.

The plugin's skill needs its own copy of the engine, because a skill only
sees its own folder when it runs in a Claude sandbox. Run this after any
change to olf_dsl/, DSL_SPEC.md or the examples, then bump "version" in
plugins/olf-generator/.claude-plugin/plugin.json so installed copies update.

Usage (from the repository root or olf-dsl/):  python olf-dsl/tools/sync_plugin.py
"""
import glob
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.dirname(HERE)                                   # olf-dsl/
REPO = os.path.dirname(SRC)
SKILL = os.path.join(REPO, "plugins", "olf-generator", "skills", "olf-generator")

IGNORE = shutil.ignore_patterns("__pycache__", "*.pyc", "fonts", "built")


def replace_tree(src, dst):
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(src, dst, ignore=IGNORE)


def main():
    replace_tree(os.path.join(SRC, "olf_dsl"), os.path.join(SKILL, "olf_dsl"))
    shutil.copy2(os.path.join(SRC, "DSL_SPEC.md"), os.path.join(SKILL, "DSL_SPEC.md"))

    ex_dst = os.path.join(SKILL, "examples")
    if os.path.isdir(ex_dst):
        shutil.rmtree(ex_dst)
    os.makedirs(os.path.join(ex_dst, "claude"))
    for f in glob.glob(os.path.join(SRC, "examples", "*.yaml")):
        shutil.copy2(f, ex_dst)
    for f in glob.glob(os.path.join(SRC, "examples", "claude-tests", "*.yaml")):
        shutil.copy2(f, ex_dst)
    claude_src = os.path.join(SRC, "examples", "claude")
    for f in glob.glob(os.path.join(claude_src, "*.yaml")) + [os.path.join(claude_src, "CATALOG.md")]:
        shutil.copy2(f, os.path.join(ex_dst, "claude"))
    shutil.copytree(os.path.join(claude_src, "assets"), os.path.join(ex_dst, "claude", "assets"))
    print(f"Synced engine, DSL_SPEC.md and examples into {os.path.relpath(SKILL, REPO)}")


if __name__ == "__main__":
    main()
