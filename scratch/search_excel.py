import os
import pandas as pd

def search_excel_files(directory):
    for root, _, files in os.walk(directory):
        if "venv" in root or "archive" in root:
            continue
        for f in files:
            if f.endswith('.xls') or f.endswith('.xlsx'):
                path = os.path.join(root, f)
                try:
                    df = pd.read_excel(path, nrows=5, header=None)
                    found = False
                    for i in range(len(df)):
                        row_vals = df.iloc[i].dropna().astype(str).tolist()
                        for val in row_vals:
                            if "Manufacturing" in val or "Banking" in val:
                                print(f"\n--- MATCH FOUND IN {path} ---")
                                print(f"Row {i}: {row_vals}")
                                found = True
                                break
                        if found: break
                except Exception as e:
                    pass

search_excel_files(".")
