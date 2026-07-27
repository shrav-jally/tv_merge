import pandas as pd
import os

folder = "New_Data"
files = ["Finance data.xls", "valuation ratios.xls", "basic compnay info.xls", "cash and bank.xls", "segment capital.xls"]

for f in files:
    path = os.path.join(folder, f)
    if not os.path.exists(path):
        print(f"File {f} not found!")
        continue
    print(f"\n--- {f} ---")
    try:
        df = pd.read_excel(path, nrows=5)
        print(f"Shape: {df.shape}")
        print("Columns:")
        for i, col in enumerate(df.columns):
            print(f"  {i}: {col}")
        print("First row data:")
        if len(df) > 0:
            print(df.iloc[0].to_dict())
    except Exception as e:
        print(f"Error reading {f}: {e}")
