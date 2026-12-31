"""The link check of the whole project is ../../_tools/links.py. This starts it, so the old command still works."""
import runpy
from pathlib import Path

runpy.run_path(str(Path(__file__).resolve().parents[2] / "_tools/links.py"), run_name="__main__")
