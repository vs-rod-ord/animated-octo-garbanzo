#!/usr/bin/env python3
"""Run the OLF engine from this skill folder.

Same commands as `python -m olf_dsl`:
    python scripts/olf.py templates
    python scripts/olf.py check  spec.yaml
    python scripts/olf.py build  spec.yaml -o out.olf
    python scripts/olf.py inspect file.olf

The skill folder may be read-only, so this never writes inside it. PyYAML is
used from the environment when installed, otherwise from vendor/ (pure Python).
"""
import os
import sys

sys.dont_write_bytecode = True
SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, SKILL_DIR)                          # olf_dsl package
try:
    import yaml  # noqa: F401  (installed copy wins)
except ImportError:
    sys.path.append(os.path.join(SKILL_DIR, "vendor"))  # bundled fallback

from olf_dsl.__main__ import main  # noqa: E402

if __name__ == "__main__":
    main()
