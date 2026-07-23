import re
from pathlib import Path

# Fix valuation.py
orig = Path("c:/Users/jalle/VSC/tv_merge/temp_val_repo/api.py").read_text(encoding="utf-8")

# Apply the same transformations as refactor_apis.py
text = orig.replace("from fastapi import FastAPI, Query", "from fastapi import APIRouter, Query, Request")
text = text.replace("app = FastAPI(", "router = APIRouter(")
text = text.replace("@app.", "@router.")
text = text.replace("BASE = os.path.dirname(os.path.abspath(__file__))", "BASE = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))")
text = text.replace('from run import', 'from core.valuation_run import') # Wait, in original refactor_apis.py it was `from valuation_run import`
text = text.replace('from intake import', 'from agents.intake import')
text = text.replace('from dashboard import', 'from dashboard.build_dashboard import')

# Now carefully remove the middleware definition instead of blind stripping
# Find 'router.add_middleware'
import ast
lines = text.split('\n')
new_lines = []
skip = False
for line in lines:
    if "router.add_middleware(CORSMiddleware" in line:
        skip = True
        continue
    if skip:
        if "allow_headers=" in line and ")" in line:
            skip = False
        continue
    
    # Also remove title, description, version from router = APIRouter(
    if 'title="MSME Comparable Valuation API",' in line: continue
    if 'version=f"{METHODOLOGY_VERSION}+api{API_VERSION}",' in line: continue
    if 'description="Deterministic' in line:
        skip = True
        continue
    if skip and 'lineage.",' in line:
        skip = False
        continue
    
    new_lines.append(line)

# Let's write it to api/routers/valuation.py
Path("c:/Users/jalle/VSC/tv_merge/api/routers/valuation.py").write_text("\n".join(new_lines), encoding="utf-8")

print("Restored valuation.py")
