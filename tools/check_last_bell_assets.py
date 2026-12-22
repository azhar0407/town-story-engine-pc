"""Focused checks for the last-bell story props and reach gesture."""
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bounce/core"))
import propinfo
import performance

assert propinfo.PROPS["bell"]["hand"]
assert propinfo.PROPS["napkin"]["hand"]
assert "reach" in performance.GESTURES
import ast

source = (ROOT / "bounce/render/proplib.py").read_text(encoding="utf8")
functions = {node.name for node in ast.parse(source).body if isinstance(node, ast.FunctionDef)}
assert {"bell", "napkin", "tray"} <= functions
assert 'off_switch bell napkin").split()}' in source
print("last-bell props and reach gesture: ok")
