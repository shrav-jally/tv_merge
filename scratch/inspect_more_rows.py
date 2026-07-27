import pandas as pd
f = "New_Data/Finance data.xls"
print("First 15 rows of Finance data.xls")
df = pd.read_excel(f, nrows=15, header=None)
for i in range(len(df)):
    print(f"Row {i}:", df.iloc[i].dropna().tolist()[:15])

f2 = "New_Data/valuation ratios.xls"
print("\nFirst 15 rows of valuation ratios.xls")
df2 = pd.read_excel(f2, nrows=15, header=None)
for i in range(len(df2)):
    print(f"Row {i}:", df2.iloc[i].dropna().tolist()[:15])

