"""AutoCare Streamlit frontend package."""

from pathlib import Path
import sys

FRONTEND_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = FRONTEND_DIR.parent
for _path_str in (str(FRONTEND_DIR), str(PROJECT_ROOT)):
    while _path_str in sys.path:
        sys.path.remove(_path_str)
sys.path.insert(0, str(PROJECT_ROOT))
