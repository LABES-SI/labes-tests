import sys
from pathlib import Path

SUPPORT_DIR = str(Path(__file__).resolve().parent)

if SUPPORT_DIR not in sys.path:
    sys.path.insert(0, SUPPORT_DIR)

from support import banco  # noqa: F401
