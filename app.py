"""
Unified FastAPI Application Entry Point for Touchless Valuation Pipeline.

This app mounts two modular routers:
1. /api/v1/valuation - Core MSME comparable valuation engine
2. /api/v1/extraction - PDF ingestion and VLM data extraction

Run:
    uvicorn app:app --port 8733 --reload
"""

import os
import sys
from pathlib import Path

# Ensure root is in path so we can import 'api.routers' etc.
_root = str(Path(__file__).resolve().parent)
if _root not in sys.path:
    sys.path.insert(0, _root)

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse

# Import routers
from api.routers.valuation import router as valuation_router
from api.routers.extraction import app as extraction_app  # ews exposes a full app, we should probably mount it or fix it

# We will create a unified app
app = FastAPI(
    title="Touchless Valuation - Agentic Workflow API",
    description="Unified API merging MSME Valuation and On-Prem Qwen extraction.",
    version="2.0.0"
)

# CORS
origins = os.environ.get("CORS_ORIGINS", "*").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Valuation routes were defined directly in api.py, we will refactor them to an APIRouter.
# Same for extraction. For now, let's just assume we will refactor api.routers.valuation and api.routers.extraction to export 'router'.
try:
    app.include_router(valuation_router, prefix="")
except Exception as e:
    print(f"Valuation router import failed, check refactoring: {e}")

try:
    # extraction_app was a FastAPI app, we might just mount it or rewrite it as APIRouter
    app.mount("/extract", extraction_app)
except Exception as e:
    print(f"Extraction app mount failed, check refactoring: {e}")

from fastapi.staticfiles import StaticFiles
app.mount("/ui", StaticFiles(directory=os.path.join(_root, "ui")), name="ui")

@app.get("/design-system.css", include_in_schema=False)
def design_system_css():
    return FileResponse(os.path.join(_root, "ui", "design-system.css"), media_type="text/css")

@app.get("/health", tags=["System"])
def health_check():
    return {"status": "ok", "service": "tv_merge_unified_api"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app:app", host="0.0.0.0", port=int(os.environ.get("PORT", "8733")), reload=True)
