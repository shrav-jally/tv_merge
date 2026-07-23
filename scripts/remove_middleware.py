from pathlib import Path

root = Path(r"c:\Users\jalle\VSC\tv_merge")

for fname in ["api/routers/valuation.py", "api/routers/extraction.py"]:
    p = root / fname
    lines = p.read_text(encoding="utf-8").splitlines()
    new_lines = []
    skip = False
    for line in lines:
        if "app.add_middleware(" in line or "router.add_middleware(" in line:
            skip = True
            continue
        if skip:
            if line.strip() == ")" or line.strip() == "),":
                skip = False
            continue
        new_lines.append(line)
    p.write_text("\n".join(new_lines), encoding="utf-8")

print("Removed middleware from routers.")
