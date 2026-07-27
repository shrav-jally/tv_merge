"""etl.py - rebuild realdata.db from the five Capitaline .xls sources in New_Data/.

The valuation universe is sourced from the following workbooks in New_Data/:
- basic compnay info.xls
- Finance data.xls
- cash and bank.xls
- segment capital.xls
- valuation ratios.xls

This ETL flattens them into SQLite with provenance so the runtime client can
serve the same interface as before.
"""

import hashlib
import json
import os
import sqlite3
import sys
from collections import defaultdict
from datetime import datetime, timezone
from typing import Any, Dict, Iterable, List, Optional, Tuple

import xlrd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

BASE = os.path.dirname(os.path.abspath(__file__))
NEW_DATA_DIR = os.path.join(BASE, "New_Data")
DB_PATH = os.path.join(BASE, "realdata.db")

BASIC_FILE = "basic compnay info.xls"
FINANCE_FILE = "Finance data.xls"
CASH_FILE = "cash and bank.xls"
SEGMENT_FILE = "segment capital.xls"
RATIOS_FILE = "valuation ratios.xls"
SOURCE_FILES = (BASIC_FILE, FINANCE_FILE, CASH_FILE, SEGMENT_FILE, RATIOS_FILE)

# ── Finance data.xls has 7 time periods, each 26 columns wide (columns 2-27 = latest)
# Block offsets within each period (relative to start of period block):
# 0: Equity Paid Up, 1: Networth, 2: Capital Employed, 3: Total Debt, 4: Net Debt
# 5: Net Working Capital, 6: Current Assets, 7: Total Assets
# 8: Gross Sales, 9: Net Sales (Revenue), 10: Other Income, 11: Value Of Output
# 12: Cost of Production, 13: Selling Cost, 14: PBIDT, 15: PBIDT Excl OI
# 16: PBDT, 17: PBIT, 18: PBT, 19: PAT
# 20: Revenue forex earnings, 21: Revenue forex expenses
# 22: Market Cap, 23: Avg Market Cap, 24: Enterprise Value
# ---- then 8 ratio columns ----
# 25: Debt-Equity Ratio, 26: LT Debt-Equity Ratio
# 27: PBIDTM%, 28: PBIDTM Excl OI%, 29: PBITM%, 30: PBDTM%, 31: CPM%, 32: APATM%
# Each block is 33 columns. First block starts at col 2.
FIN_BLOCK_SIZE = 33
FIN_FIRST_BLOCK = 2   # col index of first block start
FIN_NUM_BLOCKS  = 7

# valuation ratios.xls: col 0=code, col 1=name, then 7 periods of 9 columns each
# Within each period: YearEnd, P/E, P/BV, P/CEPS, EV/EBITDA, MCap/Sales, P/FCFE, P/FCFF, MODE
# (note: first period has MODE at col 8, subsequent periods have different ordering)
# Actually the structure is: period 0 at col 2-10, period 1 at col 11-19, etc.
# Within period: [YearEnd, PE, PBV, PCEPS, EV_EBITDA, MCap_Sales, MODE, P_FCFE, P_FCFF]
# But period > 0 has MODE last (col offset 8 = MODE in period 0, but 18 in period 1?)
# Let's define block offsets by inspecting the column names:
# Period 0: cols 2-10 -> [YearEnd, PE, PBV, PCEPS, EV_EBITDA, MCap_Sales, MODE, P_FCFE, P_FCFF]
# Period 1: cols 11-19 -> [YearEnd, PE, PBV, PCEPS, EV_EBITDA, MCap_Sales, P_FCFE, P_FCFF, MODE]
# So MODE alternates position. We'll handle by position in each block.
RATIO_BLOCK_SIZE = 9
RATIO_FIRST_BLOCK = 2
RATIO_NUM_BLOCKS  = 7


def _clean(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _num(value: Any) -> Optional[float]:
    if value in (None, ""):
        return None
    try:
        f = float(value)
        return f if f != 0.0 else None  # treat 0.0 as None for missing data
    except (TypeError, ValueError):
        return None


def _num_zero(value: Any) -> Optional[float]:
    """Like _num but keeps zeros (for ratios that can legitimately be 0)."""
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _code(value: Any) -> Optional[int]:
    number = _num_zero(value)
    if number is None:
        return None
    try:
        return int(number)
    except (TypeError, ValueError):
        return None


def _first(*values: Any) -> Optional[str]:
    for value in values:
        text = _clean(value)
        if text:
            return text
    return None


def _sheet(path: str):
    workbook = xlrd.open_workbook(path)
    return workbook.sheet_by_index(0)


def _sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()[:16]


def _source_path(name: str) -> str:
    return os.path.join(NEW_DATA_DIR, name)


# ─────────────────────────────────────────────────────────────
# Loaders
# ─────────────────────────────────────────────────────────────

def _load_basic(path: str) -> Dict[int, Dict[str, Any]]:
    sheet = _sheet(path)
    companies: Dict[int, Dict[str, Any]] = {}
    for rownum in range(1, sheet.nrows):
        row = sheet.row_values(rownum)
        code = _code(row[0] if len(row) > 0 else None)
        if code is None:
            continue
        short_name   = _clean(row[1] if len(row) > 1 else None)
        long_name    = _clean(row[2] if len(row) > 2 else None)
        sector       = _clean(row[3] if len(row) > 3 else None)
        industry     = _clean(row[4] if len(row) > 4 else None)
        macro_sector = _clean(row[5] if len(row) > 5 else None)
        bse_sector   = _clean(row[6] if len(row) > 6 else None)
        bse_industry = _clean(row[7] if len(row) > 7 else None)
        basic_industry = _clean(row[8] if len(row) > 8 else None)
        industry_label = _first(basic_industry, bse_industry, industry, bse_sector, sector)
        activities = " | ".join(
            text for text in [sector, industry, bse_sector, bse_industry, basic_industry]
            if text
        )
        companies[code] = {
            "accord":         code,
            "short_name":     short_name,
            "name":           long_name or short_name or f"Company {code}",
            "sector":         sector,
            "industry":       industry_label or "Unclassified",
            "macro_sector":   macro_sector,
            "bse_sector":     bse_sector,
            "bse_industry":   bse_industry,
            "basic_industry": basic_industry,
            "activities":     activities or (industry_label or "Unclassified"),
            "src_row_basic":  rownum + 1,
        }
    return companies


def _load_cash(path: str) -> Dict[int, Dict[str, Any]]:
    sheet = _sheet(path)
    cash_map: Dict[int, Dict[str, Any]] = {}
    for rownum in range(1, sheet.nrows):
        row = sheet.row_values(rownum)
        code = _code(row[0] if len(row) > 0 else None)
        if code is None:
            continue
        cash_map[code] = {
            "cash_bank":    _num_zero(row[2] if len(row) > 2 else None),
            "src_row_cash": rownum + 1,
        }
    return cash_map


def _load_finance(path: str) -> Dict[int, Dict[str, Any]]:
    """
    Finance data.xls has 7 rolling time periods. Each period block starts at:
      col = FIN_FIRST_BLOCK + period_index * FIN_BLOCK_SIZE
    Within each block (offsets):
      0: equity_paid_up,  1: net_worth,          2: capital_employed,  3: total_debt
      4: net_debt,        5: working_capital,     6: current_assets,    7: total_assets
      8: gross_sales,     9: revenue (net_sales), 10: other_income,     11: value_of_output
      12: cost_of_prod,   13: selling_cost,       14: pbidt,            15: pbidt_excl_oi
      16: pbdt,           17: pbit,               18: pbt,              19: pat
      20: forex_earn,     21: forex_exp,
      22: market_cap,     23: market_cap_avg,     24: market_ev
      (25-32: ratio metrics, not extracted here)
    
    For the latest period we also grab banking-specific columns at block offsets 35-37
    for Interest Earned, Total Income, Net Interest Income.
    """
    sheet = _sheet(path)
    finance: Dict[int, Dict[str, Any]] = {}

    for rownum in range(1, sheet.nrows):
        row = sheet.row_values(rownum)
        code = _code(row[0] if len(row) > 0 else None)
        if code is None:
            continue

        def g(block: int, offset: int) -> Optional[float]:
            idx = FIN_FIRST_BLOCK + block * FIN_BLOCK_SIZE + offset
            return _num_zero(row[idx] if len(row) > idx else None)

        # Latest period (block 0)
        rec: Dict[str, Any] = {
            "equity_paid_up":    g(0, 0),
            "net_worth":         g(0, 1),
            "capital_employed":  g(0, 2),
            "total_debt":        g(0, 3),
            "net_debt":          g(0, 4),
            "working_capital":   g(0, 5),
            "current_assets":    g(0, 6),
            "total_assets":      g(0, 7),
            "gross_sales":       g(0, 8),
            "revenue":           g(0, 9),
            "other_income":      g(0, 10),
            "value_of_output":   g(0, 11),
            "cost_of_production":g(0, 12),
            "ebitda":            g(0, 14),   # PBIDT
            "pbidt":             g(0, 14),
            "pbdt":              g(0, 16),
            "pbit":              g(0, 17),
            "pbt":               g(0, 18),
            "pat":               g(0, 19),
            "export_forex":      g(0, 20),
            "market_cap":        g(0, 22),
            "market_cap_avg":    g(0, 23),
            "market_ev":         g(0, 24),
            "src_row_fin":       rownum + 1,
        }

        # Prior year revenue for growth calc (block 1 = latest-1)
        rec["sales_prior"]   = g(1, 9)
        # 2 years prior (block 2)
        rec["sales_prior_2"] = g(2, 9)

        # Banking-specific: Interest Earned / Total Income / Net Interest Income
        # These appear in the "Latest1" block columns (offsets 35-37 in absolute terms
        # for the original layout). In our block layout they sit at the very end of block 0
        # beyond standard metrics – grab by absolute index if available.
        abs_interest_earned  = 35 + FIN_FIRST_BLOCK  # legacy absolute fallback
        abs_total_income     = 36 + FIN_FIRST_BLOCK
        abs_net_int_income   = 37 + FIN_FIRST_BLOCK
        rec["interest_earned"]   = _num_zero(row[abs_interest_earned]  if len(row) > abs_interest_earned  else None)
        rec["total_income"]      = _num_zero(row[abs_total_income]     if len(row) > abs_total_income     else None)
        rec["net_int_income"]    = _num_zero(row[abs_net_int_income]   if len(row) > abs_net_int_income   else None)

        finance[code] = rec
    return finance


def _load_segments(path: str) -> Tuple[Dict[int, Dict[str, Any]], List[Tuple[Any, ...]]]:
    sheet = _sheet(path)
    totals: Dict[int, Dict[str, Any]] = {}
    details: List[Tuple[Any, ...]] = []
    fallback_totals: Dict[int, float] = defaultdict(float)
    segment_names: Dict[int, List[str]] = defaultdict(list)
    fallback_rows: Dict[int, int] = {}

    for rownum in range(1, sheet.nrows):
        row = sheet.row_values(rownum)
        code = _code(row[0] if len(row) > 0 else None)
        if code is None:
            continue
        company_name         = _clean(row[1] if len(row) > 1 else None)
        cash_bank_hint       = _num_zero(row[2] if len(row) > 2 else None)
        segment_name         = _clean(row[3] if len(row) > 3 else None)
        segment_assets       = _num_zero(row[4] if len(row) > 4 else None)
        segment_liabilities  = _num_zero(row[5] if len(row) > 5 else None)
        segment_capital_employed = None
        if segment_assets is not None or segment_liabilities is not None:
            segment_capital_employed = (segment_assets or 0.0) - (segment_liabilities or 0.0)
        is_total = bool(segment_name and segment_name.upper() == "TOTAL")
        details.append((
            code, company_name, cash_bank_hint, segment_name, segment_assets,
            segment_liabilities, segment_capital_employed, 1 if is_total else 0,
            rownum + 1,
        ))
        if segment_name and not is_total:
            segment_names[code].append(segment_name)
        if segment_capital_employed is not None:
            if is_total:
                totals[code] = {
                    "seg_ce":          segment_capital_employed,
                    "src_row_seg":     rownum + 1,
                    "segment_count":   len(segment_names[code]),
                    "segment_summary": ", ".join(sorted(dict.fromkeys(segment_names[code]))[:3]),
                }
            else:
                fallback_totals[code] += segment_capital_employed
                fallback_rows[code] = rownum + 1

    for code, total in fallback_totals.items():
        if code not in totals and total:
            totals[code] = {
                "seg_ce":          total,
                "src_row_seg":     fallback_rows.get(code),
                "segment_count":   len(segment_names[code]),
                "segment_summary": ", ".join(sorted(dict.fromkeys(segment_names[code]))[:3]),
            }
    return totals, details


def _load_ratios(path: str) -> Dict[int, Dict[str, Any]]:
    """
    valuation ratios.xls: 7 periods of 9 columns each, starting at col 2.
    Period 0 layout: [YearEnd, PE, PBV, PCEPS, EV_EBITDA, MCap_Sales, MODE, P_FCFE, P_FCFF]
    Period 1+ layout: [YearEnd, PE, PBV, PCEPS, EV_EBITDA, MCap_Sales, P_FCFE, P_FCFF, MODE]
    """
    sheet = _sheet(path)
    ratios: Dict[int, Dict[str, Any]] = {}

    for rownum in range(1, sheet.nrows):
        row = sheet.row_values(rownum)
        code = _code(row[0] if len(row) > 0 else None)
        if code is None:
            continue

        blocks: List[Dict[str, Any]] = []
        for period_rank in range(RATIO_NUM_BLOCKS):
            start = RATIO_FIRST_BLOCK + period_rank * RATIO_BLOCK_SIZE
            if start >= len(row):
                continue

            def gr(offset: int) -> Any:
                idx = start + offset
                return row[idx] if len(row) > idx else None

            if period_rank == 0:
                # [YearEnd, PE, PBV, PCEPS, EV_EBITDA, MCap_Sales, MODE, P_FCFE, P_FCFF]
                block = {
                    "period_rank":  period_rank,
                    "year_end":     _num_zero(gr(0)),
                    "pe":           _num_zero(gr(1)),
                    "pbv":          _num_zero(gr(2)),
                    "pceps":        _num_zero(gr(3)),
                    "ev_ebitda":    _num_zero(gr(4)),
                    "mcap_sales":   _num_zero(gr(5)),
                    "mode":         _clean(gr(6)),
                    "p_fcfe":       _num_zero(gr(7)),
                    "p_fcff":       _num_zero(gr(8)),
                    "src_row_ratio": rownum + 1,
                }
            else:
                # [YearEnd, PE, PBV, PCEPS, EV_EBITDA, MCap_Sales, P_FCFE, P_FCFF, MODE]
                block = {
                    "period_rank":  period_rank,
                    "year_end":     _num_zero(gr(0)),
                    "pe":           _num_zero(gr(1)),
                    "pbv":          _num_zero(gr(2)),
                    "pceps":        _num_zero(gr(3)),
                    "ev_ebitda":    _num_zero(gr(4)),
                    "mcap_sales":   _num_zero(gr(5)),
                    "p_fcfe":       _num_zero(gr(6)),
                    "p_fcff":       _num_zero(gr(7)),
                    "mode":         _clean(gr(8)),
                    "src_row_ratio": rownum + 1,
                }
            blocks.append(block)

        latest = blocks[0] if blocks else {}
        prior  = blocks[1] if len(blocks) > 1 else {}
        ratios[code] = {
            "blocks":           blocks,
            "year_end":         latest.get("year_end"),
            "prior_year_end":   prior.get("year_end"),
            "pe_ratio":         latest.get("pe"),
            "pbv_ratio":        latest.get("pbv"),
            "pceps_ratio":      latest.get("pceps"),
            "ev_ebitda_ratio":  latest.get("ev_ebitda"),
            "mcap_sales_ratio": latest.get("mcap_sales"),
            "mode":             latest.get("mode"),
            "p_fcfe_ratio":     latest.get("p_fcfe"),
            "p_fcff_ratio":     latest.get("p_fcff"),
            "listed_hint":      1 if (latest.get("mode") in {"S", "L"}) else 0,
            "src_row_ratio":    latest.get("src_row_ratio"),
        }
    return ratios


# ─────────────────────────────────────────────────────────────
# Merge
# ─────────────────────────────────────────────────────────────

def _merge_records(basic, finance, cash_map, seg_totals, ratios):
    records: Dict[int, Dict[str, Any]] = {}
    all_codes = sorted(set(basic) | set(finance) | set(cash_map) | set(seg_totals) | set(ratios))
    for code in all_codes:
        base  = dict(basic.get(code, {}))
        fin   = finance.get(code, {})
        cash  = cash_map.get(code, {})
        seg   = seg_totals.get(code, {})
        ratio = ratios.get(code, {})

        market_cap = fin.get("market_cap")
        market_ev  = fin.get("market_ev")
        listed     = bool((market_cap or 0) > 0 or (market_ev or 0) > 0 or ratio.get("listed_hint"))
        export_forex = fin.get("export_forex")

        rec = {
            **base,
            **fin,
            **cash,
            **seg,
            "year_end":         ratio.get("year_end"),
            "prior_year_end":   ratio.get("prior_year_end"),
            "pe_ratio":         ratio.get("pe_ratio"),
            "pbv_ratio":        ratio.get("pbv_ratio"),
            "pceps_ratio":      ratio.get("pceps_ratio"),
            "ev_ebitda_ratio":  ratio.get("ev_ebitda_ratio"),
            "mcap_sales_ratio": ratio.get("mcap_sales_ratio"),
            "p_fcfe_ratio":     ratio.get("p_fcfe_ratio"),
            "p_fcff_ratio":     ratio.get("p_fcff_ratio"),
            "ratio_mode":       ratio.get("mode"),
            "listed":           1 if listed else 0,
            "is_exporter":      1 if (export_forex or 0) > 0 else 0,
        }

        if rec.get("name") is None:
            rec["name"] = f"Company {code}"
        if rec.get("short_name") is None:
            rec["short_name"] = f"Co{code}"
        if rec.get("industry") is None:
            rec["industry"] = "Unclassified"
        if rec.get("activities") is None:
            rec["activities"] = "Unclassified"

        # Derive depreciation if not directly available
        if rec.get("depreciation") is None and rec.get("pbdt") is not None and rec.get("pbt") is not None:
            diff = rec["pbdt"] - rec["pbt"]
            if diff != 0:
                rec["depreciation"] = round(diff, 4)

        # EV reconciliation check
        if rec.get("market_cap") is not None and rec.get("market_ev") is not None and rec.get("net_debt") is not None:
            gap = abs(rec["market_ev"] - (rec["market_cap"] + rec["net_debt"]))
            tol = max(0.02 * abs(rec["market_ev"]), 0.5)
            rec["recon_ok"]  = 1 if gap <= tol else 0
            rec["recon_gap"] = round(gap, 4)
        else:
            rec["recon_ok"]  = None
            rec["recon_gap"] = None

        records[code] = rec
    return records


# ─────────────────────────────────────────────────────────────
# Build
# ─────────────────────────────────────────────────────────────

def build(db_path: str = DB_PATH):
    source_paths = {name: _source_path(name) for name in SOURCE_FILES}
    for name, path in source_paths.items():
        if not os.path.exists(path):
            raise SystemExit(f"ETL ABORT: missing source file New_Data/{name}")

    if os.path.exists(db_path):
        os.remove(db_path)

    print("Loading basic company info ...")
    basic = _load_basic(source_paths[BASIC_FILE])
    print(f"  → {len(basic)} companies")

    print("Loading finance data ...")
    finance = _load_finance(source_paths[FINANCE_FILE])
    print(f"  → {len(finance)} companies")

    print("Loading cash & bank ...")
    cash_map = _load_cash(source_paths[CASH_FILE])
    print(f"  → {len(cash_map)} companies")

    print("Loading segment capital ...")
    seg_totals, segment_rows = _load_segments(source_paths[SEGMENT_FILE])
    print(f"  → {len(seg_totals)} companies with segments, {len(segment_rows)} segment rows")

    print("Loading valuation ratios ...")
    ratios = _load_ratios(source_paths[RATIOS_FILE])
    print(f"  → {len(ratios)} companies")

    print("Merging ...")
    records = _merge_records(basic, finance, cash_map, seg_totals, ratios)
    print(f"  → {len(records)} total companies")

    con = sqlite3.connect(db_path)
    cur = con.cursor()
    cur.execute("PRAGMA journal_mode=WAL")
    cur.executescript("""
        CREATE TABLE companies(
          accord INTEGER PRIMARY KEY,
          short_name TEXT,
          name TEXT NOT NULL,
          sector TEXT,
          industry TEXT,
          macro_sector TEXT,
          bse_sector TEXT,
          bse_industry TEXT,
          basic_industry TEXT,
          activities TEXT,
          src_row_basic INTEGER
        );
        CREATE TABLE cash_bank(
          accord INTEGER PRIMARY KEY,
          cash_bank REAL,
          src_row_cash INTEGER
        );
        CREATE TABLE segment_details(
          accord INTEGER,
          company_name TEXT,
          cash_bank_hint REAL,
          segment_name TEXT,
          segment_assets REAL,
          segment_liabilities REAL,
          segment_capital_employed REAL,
          is_total INTEGER,
          src_row_seg INTEGER
        );
        CREATE TABLE valuation_ratios(
          accord INTEGER,
          period_rank INTEGER,
          year_end REAL,
          pe REAL,
          pbv REAL,
          pceps REAL,
          ev_ebitda REAL,
          mcap_sales REAL,
          mode TEXT,
          p_fcfe REAL,
          p_fcff REAL,
          src_row_ratio INTEGER,
          PRIMARY KEY(accord, period_rank)
        );
        CREATE TABLE fin(
          accord INTEGER PRIMARY KEY,
          year_end REAL,
          prior_year_end REAL,
          revenue REAL,
          revenue_prior REAL,
          gross_sales REAL,
          other_income REAL,
          value_of_output REAL,
          cost_of_production REAL,
          ebitda REAL,
          pbidt REAL,
          pbdt REAL,
          depreciation REAL,
          pbit REAL,
          pbt REAL,
          pat REAL,
          equity_paid_up REAL,
          net_worth REAL,
          capital_employed REAL,
          total_debt REAL,
          net_debt REAL,
          working_capital REAL,
          current_assets REAL,
          total_assets REAL,
          market_cap REAL,
          market_cap_avg REAL,
          market_ev REAL,
          export_forex REAL,
          interest_earned REAL,
          total_income REAL,
          net_int_income REAL,
          seg_ce REAL,
          listed INTEGER,
          is_exporter INTEGER,
          pe_ratio REAL,
          pbv_ratio REAL,
          pceps_ratio REAL,
          ev_ebitda_ratio REAL,
          mcap_sales_ratio REAL,
          p_fcfe_ratio REAL,
          p_fcff_ratio REAL,
          ratio_mode TEXT,
          src_row_fin INTEGER,
          src_row_cash INTEGER,
          src_row_seg INTEGER,
          src_row_ratio INTEGER,
          recon_ok INTEGER,
          recon_gap REAL
        );
        CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT);
        CREATE INDEX idx_companies_name      ON companies(name);
        CREATE INDEX idx_companies_industry  ON companies(industry);
        CREATE INDEX idx_segment_details_accord ON segment_details(accord);
        CREATE INDEX idx_ratios_accord       ON valuation_ratios(accord);
        CREATE INDEX idx_fin_listed          ON fin(listed);
        CREATE INDEX idx_fin_revenue         ON fin(revenue);
    """)

    report = {
        "started":      datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_dir":   NEW_DATA_DIR,
        "source_files": {},
    }
    for name, path in source_paths.items():
        report["source_files"][name] = {
            "sha256":   _sha256(path),
            "size_mb":  round(os.path.getsize(path) / 1e6, 2),
        }

    company_rows = []
    cash_rows    = []
    ratio_rows   = []
    fin_rows     = []

    for code in sorted(records):
        rec = records[code]

        company_rows.append((
            code,
            rec.get("short_name"),
            rec.get("name"),
            rec.get("sector"),
            rec.get("industry"),
            rec.get("macro_sector"),
            rec.get("bse_sector"),
            rec.get("bse_industry"),
            rec.get("basic_industry"),
            rec.get("activities"),
            rec.get("src_row_basic"),
        ))

        cash_rows.append((code, rec.get("cash_bank"), rec.get("src_row_cash")))

        fin_rows.append((
            code,
            rec.get("year_end"),
            rec.get("prior_year_end"),
            rec.get("revenue"),
            rec.get("sales_prior") or rec.get("sales_prior_2"),
            rec.get("gross_sales"),
            rec.get("other_income"),
            rec.get("value_of_output"),
            rec.get("cost_of_production"),
            rec.get("ebitda"),
            rec.get("pbidt"),
            rec.get("pbdt"),
            rec.get("depreciation"),
            rec.get("pbit"),
            rec.get("pbt"),
            rec.get("pat"),
            rec.get("equity_paid_up"),
            rec.get("net_worth"),
            rec.get("capital_employed"),
            rec.get("total_debt"),
            rec.get("net_debt"),
            rec.get("working_capital"),
            rec.get("current_assets"),
            rec.get("total_assets"),
            rec.get("market_cap"),
            rec.get("market_cap_avg"),
            rec.get("market_ev"),
            rec.get("export_forex"),
            rec.get("interest_earned"),
            rec.get("total_income"),
            rec.get("net_int_income"),
            rec.get("seg_ce"),
            rec.get("listed"),
            rec.get("is_exporter"),
            rec.get("pe_ratio"),
            rec.get("pbv_ratio"),
            rec.get("pceps_ratio"),
            rec.get("ev_ebitda_ratio"),
            rec.get("mcap_sales_ratio"),
            rec.get("p_fcfe_ratio"),
            rec.get("p_fcff_ratio"),
            rec.get("ratio_mode"),
            rec.get("src_row_fin"),
            rec.get("src_row_cash"),
            rec.get("src_row_seg"),
            rec.get("src_row_ratio"),
            rec.get("recon_ok"),
            rec.get("recon_gap"),
        ))

        for block in ratios.get(code, {}).get("blocks", []):
            ratio_rows.append((
                code,
                block.get("period_rank"),
                block.get("year_end"),
                block.get("pe"),
                block.get("pbv"),
                block.get("pceps"),
                block.get("ev_ebitda"),
                block.get("mcap_sales"),
                block.get("mode"),
                block.get("p_fcfe"),
                block.get("p_fcff"),
                block.get("src_row_ratio"),
            ))

    cur.executemany("INSERT OR REPLACE INTO companies VALUES(?,?,?,?,?,?,?,?,?,?,?)", company_rows)
    cur.executemany("INSERT OR REPLACE INTO cash_bank VALUES(?,?,?)",                 cash_rows)
    cur.executemany(
        "INSERT OR REPLACE INTO fin VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
        fin_rows,
    )
    cur.executemany(
        "INSERT OR REPLACE INTO valuation_ratios VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
        ratio_rows,
    )
    cur.executemany(
        "INSERT INTO segment_details VALUES(?,?,?,?,?,?,?,?,?)",
        segment_rows,
    )

    report["companies"]              = len(company_rows)
    report["cash_rows"]              = len(cash_rows)
    report["segment_rows"]           = len(segment_rows)
    report["ratio_rows"]             = len(ratio_rows)
    report["finance_rows"]           = len(fin_rows)
    report["listed_companies"]       = sum(1 for rec in records.values() if rec.get("listed"))
    report["cash_covered"]           = sum(1 for rec in records.values() if rec.get("cash_bank") is not None)
    report["market_covered"]         = sum(1 for rec in records.values() if (rec.get("market_cap") or 0) > 0 or (rec.get("market_ev") or 0) > 0)
    report["segment_covered"]        = sum(1 for rec in records.values() if rec.get("seg_ce") is not None)
    report["valuation_grade_companies"] = sum(
        1 for rec in records.values()
        if (rec.get("revenue") or 0) > 0
        and rec.get("net_worth") is not None
        and (rec.get("capital_employed") is not None or rec.get("seg_ce") is not None)
    )
    report["finished"] = datetime.now(timezone.utc).isoformat(timespec="seconds")

    cur.execute("INSERT OR REPLACE INTO meta VALUES('etl_report',    ?)", (json.dumps(report),))
    cur.execute("INSERT OR REPLACE INTO meta VALUES('etl_timestamp', ?)", (report["finished"],))
    cur.execute("ANALYZE")
    con.commit()
    con.close()

    print()
    print(f"companies:                 {report['companies']}")
    print(f"listed companies:          {report['listed_companies']}")
    print(f"cash rows:                 {report['cash_rows']}")
    print(f"segment rows:              {report['segment_rows']}")
    print(f"ratio rows:                {report['ratio_rows']}")
    print(f"market data covered:       {report['market_covered']}")
    print(f"valuation-grade companies: {report['valuation_grade_companies']}")
    print(f"\nwrote {db_path}")
    return report


def show_report(db_path: str = DB_PATH):
    con = sqlite3.connect(db_path)
    row = con.execute("SELECT value FROM meta WHERE key='etl_report'").fetchone()
    con.close()
    print(json.dumps(json.loads(row[0]), indent=2) if row else "no report stored")


if __name__ == "__main__":
    if "--report" in sys.argv:
        show_report()
    else:
        build()
