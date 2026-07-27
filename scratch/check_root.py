import pandas as pd

files = [
    "PL data.xlsx",
    "BS data.xlsx",
    "Basic Data.xlsx"
]

for f in files:
    try:
        print(f"\n--- {f} ---")
        df = pd.read_excel(f, nrows=5)
        print(df.columns[:20].tolist())
    except Exception as e:
        print("Error:", e)
