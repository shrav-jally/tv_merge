"""
Test script to verify all imports and unified paths work without exceptions.
"""

import sys
import traceback

def main():
    try:
        print("Testing core pipeline import...")
        from core.pipeline import build_profile, compute_valuation
        
        print("Testing dashboard import...")
        from dashboard.build_dashboard import build_dashboard
        
        print("Testing agents import...")
        from agents.intake import IntakeSession
        from agents.extraction_agent import map_extraction_to_valuation_profile
        
        print("Testing extraction import...")
        from extraction.extraction_pipeline import run_full_extraction
        
        print("Testing unified API import...")
        from app import app
        
        print("\nAll imports successful! The unified architecture is properly linked.")
        sys.exit(0)
    except Exception as e:
        print("\nImport failed:")
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
