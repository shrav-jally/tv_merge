"""realdata/client.py - RealDnBClient backed by the new five-workbook extract.

The runtime still exposes the same request()/universe_duns() interface expected by
core/pipeline.py, but the SQLite database is now built from:
- basic compnay info.xls
- Finance data.xls
- cash and bank.xls
- segment capital.xls
- valuation ratios.xls

Compared with the old extract, this source has direct cash, debt, market cap and
enterprise value fields, so the valuation engine can use market EV for listed
comparables and bridge equity with a real net-debt number instead of assuming
missing cash or borrowings.
"""

import os
import sqlite3
from typing import Any, Dict, List, Tuple

DB_DEFAULT = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))),
    "realdata.db",
)

_GROUP_RULES = [
    ("TRADE", ["dealers & distributors", "trading"]),
    ("RETAIL", ["retail"]),
    ("FIN", ["bank", "finance", "insurance", "broking", "investment", "nbfc",
             "financial", "asset management", "ratings"]),
    ("IT", ["it -", "software", "bpo", "ites", "e-commerce", "internet"]),
    ("AUTO", ["auto", "automobile", "tyres"]),
    ("PHARMA", ["pharma", "healthcare", "hospital", "diagnostics", "biotech"]),
    ("CHEM", ["chemical", "petrochem", "paints", "fertilizer", "pesticide",
              "agrochemical", "dyes", "gases"]),
    ("METAL", ["steel", "metal", "aluminium", "copper", "zinc", "iron",
               "castings", "forgings", "wire", "pipes", "tubes"]),
    ("TEXTILE", ["textile", "apparel", "garment", "yarn", "denim", "leather"]),
    ("BUILDMAT", ["cement", "ceramic", "glass", "granite", "marble",
                  "refractor", "tiles", "wood", "laminates"]),
    ("MACH", ["engineering", "machinery", "pumps", "compressor", "bearing",
              "abrasive", "tools", "electrode", "boiler", "fastener",
              "capital goods", "defence"]),
    ("ELEC", ["electronic", "electric", "cable", "transformer",
              "telecom equipment", "batteries", "air condition",
              "consumer durables", "appliances"]),
    ("FOOD", ["food", "fmcg", "sugar", "tea", "coffee", "dairy", "edible",
              "breweries", "beverage", "poultry", "marine", "agriculture",
              "aqua", "solvent", "tobacco", "cigarettes", "animal feed"]),
    ("POLYPAPER", ["paper", "plastic", "packaging", "rubber"]),
    ("MINING", ["mining", "mineral", "coal"]),
    ("ENERGY", ["power", "energy", "oil", "gas", "refiner", "solar",
                "petroleum", "lubricant"]),
    ("CONSTR", ["construction", "infrastructure", "realty", "real estate",
                "housing", "roads"]),
    ("LOGIST", ["logistics", "shipping", "transport", "courier", "port",
                "airline", "travel", "aviation"]),
    ("MEDIA", ["media", "entertainment", "advertis", "animation", "printing",
               "publishing", "film", "broadcast"]),
    ("HOTEL", ["hotel", "restaurant", "amusement", "recreation", "club",
               "gaming"]),
    ("SERVICES", ["business support", "consultancy", "education", "training",
                  "telecom", "services", "miscellaneous", "diversified"]),
]
_GROUP_MAJOR = {
    "TRADE": "F", "RETAIL": "G",
    "FIN": "N", "IT": "I", "MEDIA": "I", "HOTEL": "I", "SERVICES": "I",
    "LOGIST": "T", "CONSTR": "C", "ENERGY": "U",
    "AUTO": "D", "PHARMA": "D", "CHEM": "D", "METAL": "D", "TEXTILE": "D",
    "BUILDMAT": "D", "MACH": "D", "ELEC": "D", "FOOD": "D",
    "POLYPAPER": "D", "MINING": "D",
}
_MAJOR_DESC = {
    "D": "Manufacturing", "F": "Wholesale Trade", "G": "Retail Trade",
    "I": "Services", "N": "Finance", "T": "Transport",
    "C": "Construction", "U": "Utilities/Energy",
}


def _group_of(industry):
    low = (industry or "").lower()
    for grp, kws in _GROUP_RULES:
        if any(k in low for k in kws):
            return grp
    return "OTHER"


def _th(x):
    return None if x is None else round(float(x) * 10000.0, 2)


class RealDnBClient:
    """D&B-style adapter over the new realdata.db."""

    DATA_SOURCE_LABEL = "Capitaline five-workbook extract (via realdata.db)"

    source_caveats = [
        "Cash, debt, market cap and enterprise value are sourced directly from the finance workbook, so net-debt bridging is no longer an assumption.",
        "Market EV is available for many listed rows; when it is missing, the engine falls back to book capital employed and flags the gap in lineage.",
        "Segment capital is ingested as a separate workbook and can be used as a fallback capital-employed proxy when the finance workbook is incomplete.",
    ]

    def __init__(self, db_path=DB_DEFAULT, audit=None):
        if not os.path.exists(db_path):
            raise FileNotFoundError(
                f"{db_path} not found - run `python etl.py` first to build it from the five Excel sources."
            )
        self._audit = audit
        self._db_path = db_path
        con = sqlite3.connect(db_path)
        self._etl_ts = (con.execute(
            "SELECT value FROM meta WHERE key='etl_timestamp'").fetchone() or ["?"])[0]

        self._co = {}
        for row in con.execute(
            "SELECT accord, short_name, name, sector, industry, macro_sector, bse_sector, "
            "bse_industry, basic_industry, activities, src_row_basic FROM companies"
        ):
            a, short_name, name, sector, industry, macro_sector, bse_sector, bse_industry,
            basic_industry, activities, src_row = row
            self._co[a] = {
                "accord": a,
                "short_name": short_name,
                "name": name,
                "sector": sector or "",
                "industry": industry or "",
                "macro_sector": macro_sector or "",
                "bse_sector": bse_sector or "",
                "bse_industry": bse_industry or "",
                "basic_industry": basic_industry or "",
                "activities": activities or industry or "",
                "src_row": src_row,
            }

        self._fin = {}
        cur = con.execute("SELECT * FROM fin")
        cols = [d[0] for d in cur.description]
        for row in cur:
            rec = dict(zip(cols, row))
            self._fin[rec["accord"]] = rec
        con.close()

        cats = sorted({c["industry"] for c in self._co.values() if c["industry"]})
        self._naics = {cat: f"{100 + i}0" for i, cat in enumerate(cats)}

        self._universe = []
        for a, rec in self._fin.items():
            revenue = rec.get("revenue") or 0.0
            capital = rec.get("capital_employed") or 0.0
            segment_capital = rec.get("seg_ce") or 0.0
            net_worth = rec.get("net_worth") or 0.0
            if a in self._co and revenue > 0 and (capital > 0 or segment_capital > 0 or net_worth > 0):
                self._universe.append(a)
        self._universe.sort()

        self._search_entries = []
        for a, co in self._co.items():
            for candidate in (co.get("name"), co.get("short_name")):
                if candidate:
                    self._search_entries.append((candidate, a, co.get("name")))
        self._search_entries.sort(key=lambda item: (item[0].lower(), item[2].lower() if item[2] else ""))
        self._names = sorted({display for _candidate, _a, display in self._search_entries if display})

    @property
    def cache_key(self):
        return f"real:{self._db_path}:{self._etl_ts}"

    def set_audit(self, audit):
        self._audit = audit

    def _log(self, datasource, detail, data=None):
        if self._audit is None:
            return
        if hasattr(self._audit, "log"):
            self._audit.log("dnb", "INFO", "DNB_" + datasource.upper(), detail, data)
        else:
            self._audit.append({"source": f"dnb:{datasource}", "detail": detail})

    def universe_duns(self):
        return [str(a) for a in self._universe]

    def industry_catalog(self):
        return dict(self._naics)

    def search_names(self, q, limit=20):
        ql = (q or "").strip().lower()
        if not ql:
            return []
        seen = set()
        matches = []
        for candidate, _a, display in self._search_entries:
            if ql not in candidate.lower():
                continue
            if display in seen:
                continue
            seen.add(display)
            matches.append(display)
            if len(matches) >= limit:
                break
        return matches

    def lineage(self, duns):
        a = int(duns)
        co = self._co.get(a)
        rec = self._fin.get(a)
        if not co or not rec:
            return {}
        fy = rec.get("year_end")
        lin = {
            "identity/industry/description": {
                "file": "basic compnay info.xls",
                "row": co["src_row"],
                "fy": None,
            },
            "revenue/EBITDA/interest/depreciation/PBT/PAT": {
                "file": "Finance data.xls",
                "row": rec.get("src_row_fin"),
                "fy": fy,
            },
            "cash and bank": {
                "file": "cash and bank.xls",
                "row": rec.get("src_row_cash"),
                "fy": fy,
            },
            "capital employed (finance)": {
                "file": "Finance data.xls",
                "row": rec.get("src_row_fin"),
                "fy": fy,
            },
        }
        if rec.get("src_row_seg"):
            lin["capital employed (segment fallback)"] = {
                "file": "segment capital.xls",
                "row": rec.get("src_row_seg"),
                "fy": fy,
            }
        if rec.get("src_row_ratio"):
            lin["market ratios"] = {
                "file": "valuation ratios.xls",
                "row": rec.get("src_row_ratio"),
                "fy": fy,
            }
        if rec.get("revenue_prior") is not None:
            lin["prior-year revenue"] = {
                "file": "Finance data.xls",
                "row": rec.get("src_row_fin"),
                "fy": rec.get("prior_year_end"),
            }
        lin["market cap / enterprise value"] = {
            "file": "Finance data.xls",
            "row": rec.get("src_row_fin"),
            "fy": fy,
        }
        if rec.get("recon_ok") is not None:
            lin["market EV bridge"] = {
                "file": "Finance data.xls",
                "row": rec.get("src_row_fin"),
                "fy": fy,
                "status": "ok" if rec.get("recon_ok") else "FAIL",
            }
        return lin

    def _industry_codes(self, co):
        cat = co["industry"] or "Unclassified"
        grp = _group_of(cat)
        major = _GROUP_MAJOR.get(grp, "I")
        return [
            {
                "typeDescription": "North American Industry Classification System 2022",
                "code": self._naics.get(cat, "9990"),
                "description": cat,
            },
            {
                "typeDescription": "D&B Hoovers Industry Classification",
                "code": f"GRP_{grp}",
                "description": grp,
            },
            {
                "typeDescription": "D&B Standard Major Industry Code",
                "code": major,
                "description": _MAJOR_DESC.get(major, major),
            },
        ]

    def _info_env(self, a):
        co = self._co[a]
        rec = self._fin.get(a, {})
        return {"data": {"organization": {
            "duns": str(a),
            "primaryName": co["name"],
            "industryCodes": self._industry_codes(co),
            "activities": [{"description": co.get("activities") or co.get("industry")}],
            "isExporter": bool((rec.get("is_exporter") or 0) > 0 or (rec.get("export_forex") or 0) > 0),
            "numberOfEmployees": [],
            "incorporatedDate": None,
            "primaryAddress": {
                "addressCountry": {"isoAlpha2Code": "IN"}
            },
            "registrationNumbers": [],
        }}}

    def _fin_env(self, a):
        rec = self._fin.get(a)
        if not rec:
            return {"data": {"organization": {"duns": str(a)}}}
        ce = rec.get("seg_ce") if (rec.get("seg_ce") or 0) > 0 else rec.get("capital_employed")
        if ce is None or ce <= 0:
            ce = rec.get("net_worth")
        market_data = {}
        if (rec.get("market_cap") or 0) > 0 or (rec.get("market_ev") or 0) > 0:
            market_data = {
                "marketCapitalization": _th(rec.get("market_cap")),
                "enterpriseValue": _th(rec.get("market_ev")),
                "isPubliclyTraded": bool(rec.get("listed")),
            }
        overview = {
            "salesRevenue": _th(rec.get("revenue")),
            "ebitda": _th(rec.get("ebitda")),
            "grossProfit": None,
            "operatingProfit": _th(rec.get("pbit")),
            "profitAfterTax": _th(rec.get("pat")),
            "netIncome": _th(rec.get("pat")),
            "profitBeforeTaxes": _th(rec.get("pbt")),
            "costOfSales": None,
            "cashAndLiquidAssets": _th(rec.get("cash_bank")),
            "longTermDebt": _th(rec.get("total_debt")),
            "capitalEmployed": _th(ce),
            "netWorth": _th(rec.get("net_worth")),
            "tangibleFixedAssets": None,
            "depreciation": _th(rec.get("depreciation")),
            "interestExpense": None,
            "totalAssets": _th(rec.get("total_assets")),
            "accountsReceivable": None,
            "accountsPayable": None,
            "inventory": None,
            "workingCapital": _th(rec.get("working_capital")),
            "intangibleAssets": None,
        }
        other = []
        if rec.get("year_end") is not None and rec.get("revenue") is not None:
            other.append({
                "financialStatementToDate": str(int(rec["year_end"])),
                "salesRevenue": _th(rec.get("revenue")),
            })
        if rec.get("revenue_prior") is not None:
            other.append({
                "financialStatementToDate": str(int(rec["prior_year_end"])) if rec.get("prior_year_end") is not None else None,
                "salesRevenue": _th(rec.get("revenue_prior")),
            })
        organization = {
            "duns": str(a),
            "latestFiscalFinancials": {
                "units": "Thousand",
                "currency": "INR",
                "financialStatementToDate": str(int(rec["year_end"])) if rec.get("year_end") is not None else None,
                "overview": overview,
            },
            "otherFinancials": other,
        }
        if market_data:
            organization["marketData"] = market_data
        return {"data": {"organization": organization}}

    def request(self, datasource, body):
        body = body or {}
        if datasource == "company_search":
            name = (body.get("name") or "").strip().lower()
            self._log(datasource, f"search name='{body.get('name')}'")
            if not name:
                return {"data": {"matchCandidates": []}}
            best = {}
            for candidate, code, display in self._search_entries:
                candidate_lower = candidate.lower()
                if name == candidate_lower:
                    conf = 10
                elif candidate_lower.startswith(name):
                    conf = 9
                elif name in candidate_lower:
                    conf = 8
                elif all(token in candidate_lower for token in name.split() if token):
                    conf = 6
                else:
                    continue
                current = best.get(code)
                if current is None or conf > current[0]:
                    best[code] = (conf, display or candidate, code)
            ranked = sorted(best.values(), key=lambda item: (-item[0], item[1].lower()))
            return {"data": {"matchCandidates": [
                {
                    "organization": {
                        "duns": str(code),
                        "primaryName": display,
                        "registrationNumbers": [],
                        "primaryAddress": {"addressCountry": {"isoAlpha2Code": "IN"}},
                    },
                    "matchQualityInformation": {"confidenceCode": conf},
                }
                for conf, display, code in ranked[:25]
            ]}}

        if datasource in ("company_information", "company_financials", "company_management"):
            try:
                a = int(body.get("duns"))
            except (TypeError, ValueError):
                a = None
            found = a in self._co if a is not None else False
            self._log(datasource, f"duns={body.get('duns')} found={found}")
            if not found:
                return {"data": {"organization": {}}}
            if datasource == "company_information":
                return self._info_env(a)
            if datasource == "company_financials":
                return self._fin_env(a)
            return {"data": {"organization": {"duns": str(a), "currentPrincipals": []}}}

        self._log(datasource, "unknown datasource")
        return {"data": {"organization": {}}}
