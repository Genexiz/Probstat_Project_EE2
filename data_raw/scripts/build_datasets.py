"""Build CSV datasets for the Thai Ft-charge project from files in ../downloads.

Run:  python -I C:/Probstat_Shiphai/data_raw/scripts/build_datasets.py
Outputs (UTF-8 with BOM) are written to C:/Probstat_Shiphai/data_raw/.
"""
import re
import sys
from pathlib import Path

import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
ROOT = Path("C:/Probstat_Shiphai/data_raw")
DL = ROOT / "downloads"
MON = {m: i + 1 for i, m in enumerate("JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split())}
START_CE, END_CE = 2017, 2026

EPPO = "https://www.eppo.go.th/wp-content/uploads/2026/04/"
URL_GEN_HIST = EPPO + "T05_02_02-1.xls"
URL_GEN_CUR = EPPO + "T05_02_02.xls"
URL_GAS_HIST = EPPO + "T03_01_01-1.xls"
URL_GAS_CUR = EPPO + "T03_01_01.xls"
URL_FX = EPPO + "P03.xls"
URL_RETAIL = EPPO + "P09.xls"
URL_POOL = "https://www.eppo.go.th/wp-content/uploads/2026/10/Price_Pool_Oct28.xlsx"
URL_WB = ("https://thedocs.worldbank.org/en/doc/74e8be41ceb20fa0da750cda2f6b9e4e-0050012026/"
          "related/CMO-Historical-Data-Monthly.xlsx")


def save(df, name):
    df.to_csv(ROOT / name, index=False, encoding="utf-8-sig")
    print(name, df.shape)


def num(x):
    try:
        return float(x)
    except (TypeError, ValueError):
        return None


def year_month_blocks(df, col_year=0, col_month=0):
    """Iterate (year, month, row) for EPPO tables where a year row precedes month rows."""
    year = None
    for _, r in df.iterrows():
        a = str(r[col_year]).strip()
        if re.fullmatch(r"\d{4}(\.0)?", a):
            year = int(float(a))
        m = str(r[col_month]).strip().upper()[:3]
        if year and m in MON:
            yield year, MON[m], r


# ---------------- generation mix ----------------
def generation():
    cols = ["hydro", "fuel_oil", "coal_lignite", "natural_gas", "diesel", "imported", "renewable", "total"]
    rows = {}
    h = pd.read_excel(DL / "eppo_T05_02_02-1.xls", header=None)
    for y, m, r in year_month_blocks(h):
        rows[(y, m)] = dict(zip(cols, [num(r[i]) for i in range(1, 9)]), source_url=URL_GEN_HIST)
    c = pd.read_excel(DL / "eppo_T05_02_02.xls", header=None)
    year = None
    for _, r in c.iterrows():
        a = str(r[0]).strip()
        if re.fullmatch(r"\d{4}(\.0)?", a):
            year = int(float(a))
        if "share" in " ".join(str(v) for v in r.tolist()).lower():
            break  # the percentage-share block below the GWh block
        m = str(r[1]).strip().upper()[:3]
        if year and m in MON and num(r[9]) is not None:
            # current-year file overrides (latest revision, includes VSPP from Jan 2010 per remark)
            rows[(year, MON[m])] = dict(zip(cols, [num(r[i]) for i in range(2, 10)]), source_url=URL_GEN_CUR)
    out = []
    for (y, m), v in sorted(rows.items()):
        if not (START_CE <= y <= END_CE) or v["total"] in (None, 0):
            continue
        t = v["total"]
        out.append({
            "year_ce": y, "year_be": y + 543, "month": m,
            "gen_total_GWh": round(t, 3),
            "gen_natural_gas_GWh": v["natural_gas"], "gen_coal_lignite_GWh": v["coal_lignite"],
            "gen_hydro_GWh": v["hydro"], "gen_imported_GWh": v["imported"],
            "gen_renewable_GWh": v["renewable"], "gen_fuel_oil_GWh": v["fuel_oil"], "gen_diesel_GWh": v["diesel"],
            "share_natural_gas_pct": round(100 * (v["natural_gas"] or 0) / t, 3),
            "share_coal_lignite_pct": round(100 * (v["coal_lignite"] or 0) / t, 3),
            "share_hydro_pct": round(100 * (v["hydro"] or 0) / t, 3),
            "share_imported_elec_pct": round(100 * (v["imported"] or 0) / t, 3),
            "share_renewable_pct": round(100 * (v["renewable"] or 0) / t, 3),
            "share_oil_diesel_pct": round(100 * ((v["fuel_oil"] or 0) + (v["diesel"] or 0)) / t, 3),
            "source_url": v["source_url"],
        })
    g = pd.DataFrame(out)
    # LNG share of total natural-gas supply (proxy for LNG exposure; not power-only)
    gas = {}
    for f, url in [("eppo_T03_01_01-1.xls", URL_GAS_HIST), ("eppo_T03_01_01.xls", URL_GAS_CUR)]:
        d = pd.read_excel(DL / f, header=None)
        for y, m, r in year_month_blocks(d):
            lng, tot = num(r[19]), num(r[21])
            if tot:
                gas[(y, m)] = (lng or 0.0, tot, url)
    g["gas_supply_total_MMSCFD"] = [gas.get((y, m), (None, None, None))[1] for y, m in zip(g.year_ce, g.month)]
    g["lng_import_MMSCFD"] = [gas.get((y, m), (None, None, None))[0] for y, m in zip(g.year_ce, g.month)]
    g["lng_share_of_gas_supply_pct"] = (100 * g.lng_import_MMSCFD / g.gas_supply_total_MMSCFD).round(3)
    g["gas_source_url"] = [gas.get((y, m), (None, None, None))[2] for y, m in zip(g.year_ce, g.month)]
    save(g, "generation_mix_monthly.csv")


# ---------------- pool gas / LNG (EPPO-ERC file) ----------------
def pool_prices():
    d = pd.read_excel(DL / "eppo_Price_Pool_Oct28.xlsx", header=None)
    out = {}
    for _, r in d.iterrows():
        dt = r[1]
        if not hasattr(dt, "year") or pd.isna(dt):
            continue
        # file stores Thai 2-digit B.E. years as 19yy (e.g. 1969 = B.E. 2569)
        y_be = 2500 + (dt.year - 1900)
        out[(y_be - 543, dt.month)] = dict(gulf=num(r[2]), myanmar=num(r[3]), lng=num(r[4]),
                                           pool=num(r[5]), epp=num(r[6]))
    return out


def worldbank():
    d = pd.read_excel(DL / "WB_CMO-Historical-Data-Monthly.xlsx", sheet_name="Monthly Prices", header=None)
    hdr = d.iloc[4].tolist()
    idx = {k: hdr.index(k) for k in ["Liquefied natural gas, Japan", "Natural gas, Europe",
                                     "Coal, Australian", "Crude oil, Dubai"]}
    out = {}
    for _, r in d.iloc[6:].iterrows():
        s = str(r[0])
        mm = re.fullmatch(r"(\d{4})M(\d{2})", s)
        if mm:
            out[(int(mm[1]), int(mm[2]))] = {k: num(r[i]) for k, i in idx.items()}
    return out


def fx():
    d = pd.read_excel(DL / "eppo_P03.xls", header=None)
    out = {}
    year = None
    for _, r in d.iterrows():
        a = str(r[0]).strip()
        if re.fullmatch(r"\d{4}(\.0)?", a):
            year = int(float(a))
        m = str(r[1]).strip().upper()[:3]
        if year and m in MON and num(r[4]) and num(r[5]):
            out[(year, MON[m])] = (num(r[4]), num(r[5]))
    return out


def lng():
    pool, wb, rates = pool_prices(), worldbank(), fx()
    out = []
    for y in range(START_CE, END_CE + 1):
        for m in range(1, 13):
            p, w, x = pool.get((y, m), {}), wb.get((y, m), {}), rates.get((y, m))
            if not p.get("lng") and not w.get("Liquefied natural gas, Japan"):
                continue
            usdthb = round((x[0] + x[1]) / 2, 4) if x else None
            jp = w.get("Liquefied natural gas, Japan")
            out.append({
                "year_ce": y, "year_be": y + 543, "month": m,
                "thai_lng_price_THB_per_MMBtu": p.get("lng"),
                "pool_gas_price_THB_per_MMBtu": p.get("pool"),
                "gulf_of_thailand_gas_THB_per_MMBtu": p.get("gulf"),
                "myanmar_gas_THB_per_MMBtu": p.get("myanmar"),
                "energy_pool_price_THB_per_MMBtu": p.get("epp"),
                "lng_japan_import_USD_per_MMBtu": jp,
                "natgas_europe_TTF_USD_per_MMBtu": w.get("Natural gas, Europe"),
                "usdthb_mid": usdthb,
                "lng_japan_import_THB_per_MMBtu": round(jp * usdthb, 3) if jp and usdthb else None,
                "source_url_thai": URL_POOL if p else None,
                "source_url_world": URL_WB,
                "source_url_fx": URL_FX,
            })
    save(pd.DataFrame(out), "lng_monthly.csv")


# ---------------- backfill ----------------
def retail():
    d = pd.read_excel(DL / "eppo_P09.xls", header=None)
    out = {}
    year = month = None
    for _, r in d.iterrows():
        a = str(r[0])
        ym = re.match(r"\s*(\d{4})\s*\(", a)
        if ym:
            year, month = int(ym[1]), None
        mm = re.match(r"\s*-([A-Z]{3})", a)
        if mm and mm[1] in MON:
            month = MON[mm[1]]
        if "WT.AVG" in a and year and month:
            out[(year, month)] = (num(r[8]), num(r[11]))
    return out


def backfill():
    pool, wb, rates, ret = pool_prices(), worldbank(), fx(), retail()
    out = []
    for y in range(START_CE, END_CE + 1):
        for m in range(1, 13):
            if (y, m) not in wb and (y, m) not in pool:
                continue
            x = rates.get((y, m))
            r = ret.get((y, m), (None, None))
            p = pool.get((y, m), {})
            w = wb.get((y, m), {})
            out.append({
                "year_ce": y, "year_be": y + 543, "month": m,
                "pool_gas_price_THB_per_MMBtu": p.get("pool"),
                "coal_australia_USD_per_tonne": w.get("Coal, Australian"),
                "crude_dubai_USD_per_bbl": w.get("Crude oil, Dubai"),
                "diesel_HSD_B7_retail_BKK_THB_per_litre": r[0],
                "diesel_HSD_exB10_retail_BKK_THB_per_litre": r[1],
                "usdthb_buying": x[0] if x else None,
                "usdthb_selling": x[1] if x else None,
                "usdthb_mid": round((x[0] + x[1]) / 2, 4) if x else None,
                "source_url_pool": URL_POOL, "source_url_coal_crude": URL_WB,
                "source_url_diesel": URL_RETAIL, "source_url_fx": URL_FX,
            })
    save(pd.DataFrame(out), "backfill_2017.csv")


if __name__ == "__main__":
    generation()
    lng()
    backfill()
