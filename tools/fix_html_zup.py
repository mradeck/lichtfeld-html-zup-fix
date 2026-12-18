"""Patch a LichtFeld Studio HTML viewer export so Z points up, without LichtFeld Studio.

Usage:  python fix_html_zup.py export.html [out.html] [--up=+z|--up=-z]

--up=+z (default): the scene looks like LichtFeld with Up axis = +Z.
--up=-z:           for data whose "up" points to -Z (behaviour of version v26.12.1.0).
Default output: export_zup.html next to the input. An already patched file can
be switched to the other direction.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from zup_patch import main  # noqa: E402

if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
