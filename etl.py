"""etl.py - rebuild realdata.db from the five Capitaline .xls sources.

The new valuation universe is sourced from the following workbooks in the repo
root:
- basic compnay info.xls
- Finance data.xls
- cash and bank.xls
- segment capital.xls
- valuation ratios.xls

This ETL flattens them into SQLite with provenance so the runtime client can
serve the same D&B-style interface as before, but without depending on the old
Excel set.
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
DB_PATH = os.path.join(BASE, "realdata.db")

BASIC_FILE = "basic compnay info.xls"
FINANCE_FILE = "Finance data.xls"
CASH_FILE = "cash and bank.xls"
SEGMENT_FILE = "segment capital.xls"
RATIOS_FILE = "valuation ratios.xls"
SOURCE_FILES = (BASIC_FILE, FINANCE_FILE, CASH_FILE, SEGMENT_FILE, RATIOS_FILE)

RATIO_BLOCK_STARTS = (2, 11, 20, 29, 38, 47, 56)


def _clean(value: Any) -> Optional[str]:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _num(value: Any) -> Optional[float]:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _code(value: Any) -> Optional[int]:
    number = _num(value)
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


def _load_basic(path: str) -> Dict[int, Dict[str, Any]]:
    sheet = _sheet(path)
    companies: Dict[int, Dict[str, Any]] = {}
    for rownum in range(1, sheet.nrows):
        row = sheet.row_values(rownum)
        code = _code(row[0] if len(row) > 0 else None)
        if code is None:
            continue
        short_name = _clean(row[1] if len(row) > 1 else None)
        long_name = _clean(row[2] if len(row) > 2 else None)
        sector = _clean(row[3] if len(row) > 3 else None)
        industry = _clean(row[4] if len(row) > 4 else None)
        macro_sector = _clean(row[5] if len(row) > 5 else None)
        bse_sector = _clean(row[6] if len(row) > 6 else None)
        bse_industry = _clean(row[7] if len(row) > 7 else None)
        basic_industry = _clean(row[8] if len(row) > 8 else None)
        industry_label = _first(basic_industry, bse_industry, industry, bse_sector, sector)
        activities = " | ".join(
            text for text in [sector, industry, bse_sector, bse_industry, basic_industry]
            if text
        )
        companies[code] = {
            "accord": code,
            "short_name": short_name,
            "name": long_name or short_name or f"Company {code}",
            "sector": sector,
            "industry": industry_label or "Unclassified",
            "macro_sector": macro_sector,
            "bse_sector": bse_sector,
            "bse_industry": bse_industry,
            "basic_industry": basic_industry,
            "activities": activities or (industry_label or "Unclassified"),
            "src_row_basic": rownum + 1,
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
            "cash_bank": _num(row[2] if len(row) > 2 else None),
            "src_row_cash": rownum + 1,
        }
    return cash_map


def _load_finance(path: str) -> Dict[int, Dict[str, Any]]:
    sheet = _sheet(path)
    finance: Dict[int, Dict[str, Any]] = {}
    for rownum in range(1, sheet.nrows):
        row = sheet.row_values(rownum)
        code = _code(row[0] if len(row) > 0 else None)
        if code is None:
            continue
        finance[code] = {
            "revenue": _num(row[11] if len(row) > 11 else None),
            "gross_sales": _num(row[10] if len(row) > 10 else None),
            "other_income": _num(row[12] if len(row) > 12 else None),
            "value_of_output": _num(row[13] if len(row) > 13 else None),
            "cost_of_production": _num(row[14] if len(row) > 14 else None),
            "ebitda": _num(row[17] if len(row) > 17 else None),
            "pbidt": _num(row[16] if len(row) > 16 else None),
            "pbdt": _num(row[18] if len(row) > 18 else None),
            "pbit": _num(row[19] if len(row) > 19 else None),
            "pbt": _num(row[20] if len(row) > 20 else None),
            "pat": _num(row[21] if len(row) > 21 else None),
            "equity_paid_up": _num(row[2] if len(row) > 2 else None),
            "net_worth": _num(row[3] if len(row) > 3 else None),
            "capital_employed": _num(row[4] if len(row) > 4 else None),
            "total_debt": _num(row[5] if len(row) > 5 else None),
            "net_debt": _num(row[6] if len(row) > 6 else None),
            "working_capital": _num(row[7] if len(row) > 7 else None),
            "current_assets": _num(row[8] if len(row) > 8 else None),
            "total_assets": _num(row[9] if len(row) > 9 else None),
            "market_cap": _num(row[24] if len(row) > 24 else None),
            "market_cap_avg": _num(row[25] if len(row) > 25 else None),
            "market_ev": _num(row[26] if len(row) > 26 else None),
            "export_forex": _num(row[50] if len(row) > 50 else None),
            "sales_prior": _num(row[61] if len(row) > 61 else None),
            "sales_prior_2": _num(row[87] if len(row) > 87 else None),
            "src_row_fin": rownum + 1,
        }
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
        company_name = _clean(row[1] if len(row) > 1 else None)
        cash_bank_hint = _num(row[2] if len(row) > 2 else None)
        segment_name = _clean(row[3] if len(row) > 3 else None)
        segment_assets = _num(row[4] if len(row) > 4 else None)
        segment_liabilities = _num(row[5] if len(row) > 5 else None)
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
                    "seg_ce": segment_capital_employed,
                    "src_row_seg": rownum + 1,
                    "segment_count": len(segment_names[code]),
                    "segment_summary": ", ".join(sorted(dict.fromkeys(segment_names[code]))[:3]),
                }
            else:
                fallback_totals[code] += segment_capital_employed
                fallback_rows[code] = rownum + 1

    for code, total in fallback_totals.items():
        if code not in totals and total:
            totals[code] = {
                "seg_ce": total,
                "src_row_seg": fallback_rows.get(code),
                "segment_count": len(segment_names[code]),
                "segment_summary": ", ".join(sorted(dict.fromkeys(segment_names[code]))[:3]),
            }
    return totals, details


def _load_ratios(path: str) -> Dict[int, Dict[str, Any]]:
    sheet = _sheet(path)
    ratios: Dict[int, Dict[str, Any]] = {}
    for rownum in range(1, sheet.nrows):
        row = sheet.row_values(rownum)
        code = _code(row[0] if len(row) > 0 else None)
        if code is None:
            continue
        blocks: List[Dict[str, Any]] = []
        for period_rank, start in enumerate(RATIO_BLOCK_STARTS):
            if start >= len(row):
                continue
            blocks.append({
                "period_rank": period_rank,
                "year_end": _num(row[start] if len(row) > start else None),
                "pe": _num(row[start + 1] if len(row) > start + 1 else None),
                "pbv": _num(row[start + 2] if len(row) > start + 2 else None),
                "pceps": _num(row[start + 3] if len(row) > start + 3 else None),
                "ev_ebitda": _num(row[start + 4] if len(row) > start + 4 else None),
                "mcap_sales": _num(row[start + 5] if len(row) > start + 5 else None),
                "mode": _clean(row[start + 6] if len(row) > start + 6 else None),
                "p_fcfe": _num(row[start + 7] if len(row) > start + 7 else None),
                "p_fcff": _num(row[start + 8] if len(row) > start + 8 else None),
                "src_row_ratio": rownum + 1,
            })
        latest = blocks[0] if blocks else {}
        prior = blocks[1] if len(blocks) > 1 else {}
        ratios[code] = {
            "blocks": blocks,
            "year_end": latest.get("year_end"),
            "prior_year_end": prior.get("year_end"),
            "pe_ratio": latest.get("pe"),
            "pbv_ratio": latest.get("pbv"),
            "pceps_ratio": latest.get("pceps"),
            "ev_ebitda_ratio": latest.get("ev_ebitda"),
            "mcap_sales_ratio": latest.get("mcap_sales"),
            "mode": latest.get("mode"),
            "p_fcfe_ratio": latest.get("p_fcfe"),
            "p_fcff_ratio": latest.get("p_fcff"),
            "listed_hint": 1 if (latest.get("mode") in {"S", "L"}) else 0,
            "src_row_ratio": latest.get("src_row_ratio"),
        }
    return ratios


def _merge_records(basic, finance, cash_map, seg_totals, ratios):
    records: Dict[int, Dict[str, Any]] = {}
    all_codes = sorted(set(basic) | set(finance) | set(cash_map) | set(seg_totals) | set(ratios))
    for code in all_codes:
        base = dict(basic.get(code, {}))
        fin = finance.get(code, {})
        cash = cash_map.get(code, {})
        seg = seg_totals.get(code, {})
        ratio = ratios.get(code, {})
        market_cap = fin.get("market_cap")
        market_ev = fin.get("market_ev")
        if market_cap is None or market_ev is None:
            ratio_mode = ratio.get("mode")
        else:
            ratio_mode = ratio.get("mode")
        listed = bool((market_cap or 0) > 0 or (market_ev or 0) > 0 or ratio.get("listed_hint"))
        export_forex = fin.get("export_forex")
        rec = {
            **base,
            **fin,
            **cash,
            **seg,
            "year_end": ratio.get("year_end"),
            "prior_year_end": ratio.get("prior_year_end"),
            "pe_ratio": ratio.get("pe_ratio"),
            "pbv_ratio": ratio.get("pbv_ratio"),
            "pceps_ratio": ratio.get("pceps_ratio"),
            "ev_ebitda_ratio": ratio.get("ev_ebitda_ratio"),
            "mcap_sales_ratio": ratio.get("mcap_sales_ratio"),
            "p_fcfe_ratio": ratio.get("p_fcfe_ratio"),
            "p_fcff_ratio": ratio.get("p_fcff_ratio"),
            "ratio_mode": ratio_mode,
            "listed": 1 if listed else 0,
            "is_exporter": 1 if (export_forex or 0) > 0 else 0,
        }
        if rec.get("name") is None:
            rec["name"] = f"Company {code}"
        if rec.get("short_name") is None:
            rec["short_name"] = f"Co{code}"
        if rec.get("industry") is None:
            rec["industry"] = "Unclassified"
        if rec.get("activities") is None:
            rec["activities"] = "Unclassified"
        if rec.get("cash_bank") is None and seg.get("seg_ce") is not None:
            rec["cash_bank"] = None
        if rec.get("revenue") is None:
            rec["revenue"] = None
        if rec.get("depreciation") is None and rec.get("pbdt") is not None and rec.get("pbt") is not None:
            rec["depreciation"] = round(rec["pbdt"] - rec["pbt"], 4)
        if rec.get("market_cap") is not None and rec.get("market_ev") is not None and rec.get("net_debt") is not None:
            gap = abs(rec["market_ev"] - (rec["market_cap"] + rec["net_debt"]))
            tol = max(0.02 * abs(rec["market_ev"]), 0.5)
            rec["recon_ok"] = 1 if gap <= tol else 0
            rec["recon_gap"] = round(gap, 4)
        else:
            rec["recon_ok"] = None
            rec["recon_gap"] = None
        records[code] = rec
    return records


def build(db_path: str = DB_PATH):
    source_paths = {name: os.path.join(BASE, name) for name in SOURCE_FILES}
    for name, path in source_paths.items():
        if not os.path.exists(path):
            raise SystemExit(f"ETL ABORT: missing source file {name}")

    if os.path.exists(db_path):
        os.remove(db_path)

    basic = _load_basic(source_paths[BASIC_FILE])
    finance = _load_finance(source_paths[FINANCE_FILE])
    cash_map = _load_cash(source_paths[CASH_FILE])
    seg_totals, segment_rows = _load_segments(source_paths[SEGMENT_FILE])
    ratios = _load_ratios(source_paths[RATIOS_FILE])
    records = _merge_records(basic, finance, cash_map, seg_totals, ratios)

    con = sqlite3.connect(db_path)
    cur = con.cursor()
    cur.execute("PRAGMA journal_mode=WAL")
    cur.executescript(
        """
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
        CREATE INDEX idx_companies_name ON companies(name);
        CREATE INDEX idx_segment_details_accord ON segment_details(accord);
        CREATE INDEX idx_ratios_accord ON valuation_ratios(accord);
        """
    )

    report = {
        "started": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "source_files": {},
    }
    for name, path in source_paths.items():
        report["source_files"][name] = {
            "sha256": _sha256(path),
            "size_mb": round(os.path.getsize(path) / 1e6, 2),
        }

    company_rows = []
    cash_rows = []
    ratio_rows = []
    fin_rows = []
    for code in sorted(records):
        rec = records[code]
        company_rows.append(
            (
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
            )
        )
        cash_rows.append((code, rec.get("cash_bank"), rec.get("src_row_cash")))
        fin_rows.append(
            (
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
            )
        )
        for block in ratios.get(code, {}).get("blocks", []):
            ratio_rows.append(
                (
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
                )
            )

    cur.executemany("INSERT OR REPLACE INTO companies VALUES(?,?,?,?,?,?,?,?,?,?,?)", company_rows)
    cur.executemany("INSERT OR REPLACE INTO cash_bank VALUES(?,?,?)", cash_rows)
    cur.executemany(
        "INSERT OR REPLACE INTO fin VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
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

    report["companies"] = len(company_rows)
    report["cash_rows"] = len(cash_rows)
    report["segment_rows"] = len(segment_rows)
    report["ratio_rows"] = len(ratio_rows)
    report["finance_rows"] = len(fin_rows)
    report["listed_companies"] = sum(1 for rec in records.values() if rec.get("listed"))
    report["cash_covered"] = sum(1 for rec in records.values() if rec.get("cash_bank") is not None)
    report["market_covered"] = sum(1 for rec in records.values() if (rec.get("market_cap") or 0) > 0 or (rec.get("market_ev") or 0) > 0)
    report["segment_covered"] = sum(1 for rec in records.values() if rec.get("seg_ce") is not None)
    report["valuation_grade_companies"] = sum(
        1
        for rec in records.values()
        if (rec.get("revenue") or 0) > 0
        and rec.get("net_worth") is not None
        and rec.get("net_worth") > 0
        and (rec.get("capital_employed") is not None or rec.get("seg_ce") is not None)
    )
    report["finished"] = datetime.now(timezone.utc).isoformat(timespec="seconds")

    cur.execute("INSERT OR REPLACE INTO meta VALUES('etl_report', ?)", (json.dumps(report),))
    cur.execute("INSERT OR REPLACE INTO meta VALUES('etl_timestamp', ?)", (report["finished"],))
    cur.execute("ANALYZE")
    con.commit()
    con.close()

    print(f"companies: {report['companies']}")
    print(f"cash rows: {report['cash_rows']}")
    print(f"segment rows: {report['segment_rows']}")
    print(f"ratio rows: {report['ratio_rows']}")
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
