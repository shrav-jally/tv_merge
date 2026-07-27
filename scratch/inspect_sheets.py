import pandas as pd
import os

path = "New_Data/Finance data.xls"
print("Sheets in Finance data.xls:")
try:
    xl = pd.ExcelFile(path)
    print(xl.sheet_names)
    for sheet in xl.sheet_names:
        print(f"\n--- Sheet: {sheet} ---")
        df = pd.read_excel(path, sheet_name=sheet, nrows=5)
        print("Columns:")
        for i, col in enumerate(df.columns[:20]): # print first 20 cols
            print(f"  {i}: {col}")
except Exception as e:
    print("Error:", e)

path2 = "New_Data/valuation ratios.xls"
print("\nSheets in valuation ratios.xls:")
try:
    xl = pd.ExcelFile(path2)
    print(xl.sheet_names)
    for sheet in xl.sheet_names:
        print(f"\n--- Sheet: {sheet} ---")
        df = pd.read_excel(path2, sheet_name=sheet, nrows=5)
        print("Columns:")
        for i, col in enumerate(df.columns[:20]):
            print(f"  {i}: {col}")
except Exception as e:
    print("Error:", e)

