import xlrd
import sys

def inspect_sheet(path):
    print(f"--- Inspecting {path} ---")
    try:
        workbook = xlrd.open_workbook(path)
        sheet = workbook.sheet_by_index(0)
        print(f"Rows: {sheet.nrows}, Cols: {sheet.ncols}")
        for r in range(min(5, sheet.nrows)):
            print(f"Row {r}: {sheet.row_values(r)[:10]}")
    except Exception as e:
        print(f"Error: {e}")

inspect_sheet("New_Data/Finance data.xls")
inspect_sheet("New_Data/valuation ratios.xls")
