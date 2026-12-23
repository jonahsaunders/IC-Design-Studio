"""Let ``python -m unittest tests.test_x`` find the same siblings as discovery.

``unittest discover -s tests`` puts this folder on the import path. Naming one
module does not, so tests that share fixtures by their plain name failed there.
"""
import sys
from pathlib import Path

_folder = str(Path(__file__).resolve().parent)
if _folder not in sys.path:
    sys.path.append(_folder)
