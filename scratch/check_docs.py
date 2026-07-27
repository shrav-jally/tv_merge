import pandas as pd
import sys

f = "docs/Touchless_Valuation_Data_Parameter_Ratios_Homework.xlsx"
try:
    print(f"\n--- {f} ---")
    xl = pd.ExcelFile(f)
    print("Sheets:", xl.sheet_names)
    for s in xl.sheet_names:
        df = pd.read_excel(f, sheet_name=s, nrows=5)
        print(f"Sheet {s} Columns: {df.columns[:20].tolist()}")
except Exception as e:
    print("Error:", e)
