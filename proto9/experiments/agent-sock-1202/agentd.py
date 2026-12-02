#!/usr/bin/env python3
"""agentd.py - a minimal resident agent; the program is in core/ (fixed) and parts/ (features). See 架構.md."""
import os
import sys

sys.dont_write_bytecode = True                        # no __pycache__ next to the program
sys.path.insert(0, os.path.dirname(os.path.realpath(__file__)))
from core.main import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
