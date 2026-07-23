import os
from pathlib import Path

root = Path(r"c:\Users\jalle\VSC\tv_merge")

for py_file in root.rglob("*.py"):
    if py_file.name == "fix_imports2.py": continue
    text = py_file.read_text(encoding="utf-8")
    new_text = text.replace("from realdata", "from data.realdata")
    new_text = new_text.replace("import realdata", "import data.realdata as realdata")
    if new_text != text:
        py_file.write_text(new_text, encoding="utf-8")

print("Fixed realdata imports.")
