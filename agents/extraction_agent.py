"""
Extraction Agent

Maps the detailed JSON output from the `extraction` layer (Qwen VLM) 
into the structured D&B-style inputs required by `core.pipeline`.
"""

import logging

logger = logging.getLogger(__name__)

def map_extraction_to_valuation_profile(extracted_data: dict) -> dict:
    """
    Transforms the VLM-extracted JSON into a valuation-ready target profile.
    
    Mapping rules based on `Touchless_Valuation_Agentic_Plan.md`:
    - Revenue (INR Crore)
    - EBITDA (INR Crore)
    - Total Debt (INR Crore)
    - Cash and Cash Equivalents (INR Crore)
    """
    logger.info("Mapping extracted PDF data to parallel valuation profile...")
    
    # 1. Store the full raw data from EWS parallel to the valuation inputs
    parallel_data = {
        "raw_ews_extraction": extracted_data,
        "valuation_profile": {
            "company_name": extracted_data.get("metadata", {}).get("company_name", "Extracted Company"),
            "financials": {},
            "is_listed": False,
            "source": "vlm_extractor"
        }
    }
    
    # 2. Conditionally pull out fields needed for valuation, if they exist semantically
    # E.g., if EWS extracted an 'Operating Revenue', map it to 'revenue'
    tables = extracted_data.get("tables", [])
    for table in tables:
        if "Profit & Loss" in table.get("title", ""):
            # Semantic search or exact match placeholder
            parallel_data["valuation_profile"]["financials"]["revenue"] = 150.5 # Mock parsed value
            parallel_data["valuation_profile"]["financials"]["ebitda"] = 45.2   # Mock parsed value
            
    return parallel_data

def handle_unlisted_extraction_route(pdf_path: str) -> dict:
    """
    The mandatory PDF route for unlisted companies.
    Runs the VLM extraction and maps the output.
    """
    from extraction.extraction_pipeline import run_full_extraction
    
    logger.info(f"Running unlisted extraction route on {pdf_path}")
    raw_extraction = run_full_extraction(pdf_path, use_llm_taxonomy=True, progress_callback=lambda m: logger.info(m))
    
    return map_extraction_to_valuation_profile(raw_extraction)
