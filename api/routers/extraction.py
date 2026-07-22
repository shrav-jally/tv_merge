"""FastAPI application for the Enterprise Annual Report Extraction Framework.

Endpoints
---------
- ``POST /extract/full``               — full 9-layer extraction pipeline (taxonomy, tables, validation)
- ``POST /extract``                    — legacy VLM-only financial statement extraction as JSON
- ``POST /extract/excel``              — legacy VLM-only extraction as Excel download
- ``POST /extract/zip``                — legacy VLM-only extraction as ZIP (JSON + Excel)
- ``GET  /``                           — web UI for upload + download
- ``GET  /health``                     — health check

Run::

    uvicorn app:app --reload --port 8080
"""

import asyncio
import io
import json
import logging
import tempfile
from pathlib import Path
from typing import Any

from fastapi import APIRouter, File, Query, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse

import sys as _sys
_graph_root = str(Path(__file__).resolve().parent.parent)
# removed sys.path hack
from extraction.vlm_extractor import vlm_extract_all
from extraction.excel_builder import build_excel
from extraction.extraction_pipeline import run_full_extraction

# Database auto-save
import sys as _sys
_db_root = str(Path(__file__).resolve().parent.parent.parent / "db")
if _db_root not in _sys.path:
    _sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
try:
    from db import get_db
except ImportError:
    get_db = None

import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    handlers=[logging.StreamHandler()]
)

logger = logging.getLogger(__name__)

# ===================================================================
# App setup
# ===================================================================

app = APIRouter()


# ===================================================================
# Helpers
# ===================================================================

async def _save_upload(tmp_dir: Path, upload: UploadFile) -> Path:
    """Persist an uploaded file to tmp_dir and return the path."""
    dest = tmp_dir / (upload.filename or "report.pdf")
    with open(dest, "wb") as f:
        content = await upload.read()
        f.write(content)
    return dest


def _auto_save_to_db(result: dict[str, Any]) -> None:
    """Persist extraction result to the local database if available."""
    if not get_db:
        return
    try:
        db = get_db()
        entry = db.save(result)
        logger.info(
            "Auto-saved to db: company=%s fy=%s id=%s",
            entry.get("company"), entry.get("financial_year"), entry.get("id"),
        )
    except Exception:
        logger.warning("Auto-save to db failed", exc_info=True)


# ===================================================================
# Endpoints
# ===================================================================

@app.post("/extract", summary="Extract all financial statements as JSON")
async def extract_all(
    file: UploadFile = File(...),
    dpi: int = Query(150, description="Image resolution in DPI for VLM"),
) -> JSONResponse:
    """Extract standalone and consolidated statements into structured JSON using the VLM pipeline."""
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)
        pdf_path = await _save_upload(tmp_dir, file)
        
        # Run extraction in thread pool to avoid blocking async loop
        result = await asyncio.to_thread(
            vlm_extract_all,
            pdf_path=pdf_path,
            dpi=dpi
        )
        
        # Save to DB asynchronously (fire and forget via thread)
        asyncio.create_task(asyncio.to_thread(_auto_save_to_db, result))
        
        return JSONResponse(content=result)


@app.post("/extract/excel", summary="Extract all financial statements as Excel")
async def extract_excel(
    file: UploadFile = File(...),
    dpi: int = Query(150, description="Image resolution in DPI for VLM"),
) -> StreamingResponse:
    """Extract statements and return an Excel file directly."""
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)
        pdf_path = await _save_upload(tmp_dir, file)
        
        # Run extraction
        result = await asyncio.to_thread(
            vlm_extract_all,
            pdf_path=pdf_path,
            dpi=dpi
        )
        
        # Save to DB
        asyncio.create_task(asyncio.to_thread(_auto_save_to_db, result))
        
        # Build Excel
        excel_bytes = build_excel(result)
        
        # Determine filename
        out_name = f"{pdf_path.stem}_vlm_output.xlsx"
        
        return StreamingResponse(
            io.BytesIO(excel_bytes),
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{out_name}"'}
        )


@app.get("/health", summary="Health Check")
async def health() -> dict[str, str]:
    """Check if the API is running."""
    return {
        "status": "ok",
        "engine": "hybrid_framework",
        "version": "2.0.0",
        "layers": "ingestion → sqlite → taxonomy → table_detect → vlm_fallback → validation",
    }


@app.post("/extract/zip", summary="Extract all and return ZIP of JSON and Excel")
async def extract_zip(
    file: UploadFile = File(...),
    dpi: int = Query(150, description="Image resolution in DPI for VLM"),
) -> StreamingResponse:
    """Extract statements and return a ZIP containing both JSON and Excel."""
    import zipfile
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)
        pdf_path = await _save_upload(tmp_dir, file)
        
        # Run extraction
        result = await asyncio.to_thread(
            vlm_extract_all,
            pdf_path=pdf_path,
            dpi=dpi
        )
        
        # Save to DB
        asyncio.create_task(asyncio.to_thread(_auto_save_to_db, result))
        
        # Build Excel and JSON
        excel_bytes = build_excel(result)
        json_bytes = json.dumps(result, indent=2).encode('utf-8')
        
        # Create ZIP in memory
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
            zf.writestr(f"{pdf_path.stem}_extracted.json", json_bytes)
            zf.writestr(f"{pdf_path.stem}_extracted.xlsx", excel_bytes)
        
        zip_buffer.seek(0)
        out_name = f"{pdf_path.stem}_extracted.zip"
        
        return StreamingResponse(
            zip_buffer,
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{out_name}"'}
        )

@app.post("/extract/full", summary="Full 9-layer extraction pipeline")
async def extract_full(
    file: UploadFile = File(...),
    dpi: int = Query(150, description="Image resolution in DPI for VLM"),
    use_llm_taxonomy: bool = Query(True, description="Use LLM for taxonomy classification"),
) -> StreamingResponse:
    """Run the full enterprise extraction pipeline and return a ZIP containing JSON and Excel.

    This endpoint runs all 9 layers:
      1. PDF Ingestion (pdfplumber)
      2. Master Data Layer (SQLite)
      3. Taxonomy Classification (Hybrid LLM + keyword/regex)
      4. Table Detection
      5/6. Extraction Strategy + VLM Workflow
      7. Financial Statement Engine
      8. Output Schema
      9. Validation

    Returns structured JSON with taxonomy mappings, text extractions,
    table extractions, and a validation/completeness report.
    """
    with tempfile.TemporaryDirectory() as tmp_str:
        tmp_dir = Path(tmp_str)
        pdf_path = await _save_upload(tmp_dir, file)

        # Run the full pipeline in a thread pool
        result = await asyncio.to_thread(
            run_full_extraction,
            pdf_path=pdf_path,
            dpi=dpi,
            use_llm_taxonomy=use_llm_taxonomy,
        )

        # Save to DB asynchronously
        asyncio.create_task(asyncio.to_thread(_auto_save_to_db, result))

        # Build Excel from the result
        excel_bytes = build_excel(result)
        
        import zipfile
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, "a", zipfile.ZIP_DEFLATED, False) as zf:
            zf.writestr(f"{pdf_path.stem}_full_extraction.json", json.dumps(result, indent=2))
            zf.writestr(f"{pdf_path.stem}_full_extraction.xlsx", excel_bytes)
            
        zip_buffer.seek(0)
        out_name = f"{pdf_path.stem}_full_extraction.zip"
        
        return StreamingResponse(
            zip_buffer,
            media_type="application/zip",
            headers={"Content-Disposition": f'attachment; filename="{out_name}"'}
        )


from fastapi.responses import FileResponse
import os
from pathlib import Path

@app.get("/", include_in_schema=False)
async def serve_ui():
    """Serve the single-page HTML interface."""
    ui_path = os.path.join(str(Path(__file__).resolve().parent.parent.parent), "ui", "extraction.html")
    if not os.path.exists(ui_path):
        return HTMLResponse(content="ui/extraction.html not found", status_code=404)
    return FileResponse(ui_path, media_type="text/html")