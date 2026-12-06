"""Build ft_policy_by_period.csv from values transcribed from ERC (กกพ.) Ft documents.

Charged retail Ft: ERC statistics page https://www.erc.or.th/th/automatic/1355
Calculated Ft / FAC / AF: per-period ERC "เอกสารเผยแพร่" PDFs listed at https://www.erc.or.th/th/document-ft/
(local copies in ../downloads/erc_ft/NN.pdf, URL list in ../downloads/erc_ft/urls.txt).
Values were read from the PDF text by hand (see README for definitions).
"""
from pathlib import Path

import pandas as pd

ROOT = Path("C:/Probstat_Shiphai/data_raw")
STAT = "https://www.erc.or.th/th/automatic/1355"
urls = dict(l.split("\t") for l in (ROOT / "downloads/erc_ft/urls.txt").read_text(encoding="utf-8").split("\n") if "\t" in l)


def u(n):
    return urls.get("%02d.pdf" % n, STAT) if n is not None else STAT


# (year_be, period, start_month, end_month, ft_charged, ft_calc_full, ft_fac_only, af_mbaht, policy_dummy,
#  policy_type, doc_no, note)
R = [
    (2560, "Jan-Apr", 1, 4, -37.29, None, None, None, 0, "regulator_decision", None,
     "ERC decision (-4.00 vs prior). ERC calc document link dead (www2.erc.or.th); calculated value not recovered."),
    (2560, "May-Aug", 5, 8, -24.77, None, None, None, 0, "none", 29,
     "Ft raised +12.52. ERC PDF retrieved via Wayback but is a scanned image; calc value not extracted."),
    (2560, "Sep-Dec", 9, 12, -15.90, None, None, None, 0, "none", None,
     "Ft raised +8.87. ERC calc document link dead."),
    (2561, "Jan-Apr", 1, 4, -15.90, None, None, None, 1, "freeze_regulator_fund", None,
     "Ft held at -15.90 through 2561 (freeze). Calc value not recovered (dead link) - verify dummy."),
    (2561, "May-Aug", 5, 8, -15.90, None, None, None, 1, "freeze_regulator_fund", None,
     "Ft held at -15.90 (freeze). Calc value not recovered (dead link) - verify dummy."),
    (2561, "Sep-Dec", 9, 12, -15.90, None, None, None, 1, "freeze_regulator_fund", None,
     "Ft held at -15.90 (freeze). Calc value not recovered (dead link) - verify dummy."),
    (2562, "Jan-Apr", 1, 4, -11.60, 0.85, 6.66, -3298.47, 1, "freeze_regulator_fund", 24,
     "Calc retail Ft 0.85 (FAC 6.66 + AF -5.81 st/unit); ERC charged -11.60 using funds. af_mbaht = AF carried (Sep-Dec 2561)."),
    (2562, "May-Aug", 5, 8, -11.60, -4.20, -4.13, -42.32, 1, "freeze_regulator_fund", 23,
     "Calc -4.20 (FAC derived = calc - AF(-0.07)); ERC kept -11.60 using funds."),
    (2562, "Sep-Dec", 9, 12, -11.60, 5.22, 1.54, 2160.67, 1, "freeze_regulator_fund", 22,
     "Calc 5.22 (FAC 1.54 + AF 3.68); ERC kept -11.60 using funds."),
    (2563, "Jan-Apr", 1, 4, -11.60, -3.73, -5.80, 1240.70, 1, "freeze_regulator_fund", 21,
     "Calc = FAC -5.80 + AF 2.07; ERC used 4,710.37 MB of fines/financial-oversight funds to keep -11.60."),
    (2563, "May-Aug", 5, 8, -11.60, -3.57, -4.57, 638.82, 1, "freeze_regulator_fund_covid", 20,
     "Calc = FAC -4.57 + AF 1.00; ERC used 5,121 MB to freeze at -11.60 (COVID-19)."),
    (2563, "Sep-Dec", 9, 12, -12.43, -12.43, -18.03, 3002.10, 0, "none", 19,
     "Calc = FAC -18.03 + AF 5.60 = -12.43 = charged."),
    (2564, "Jan-Apr", 1, 4, -15.32, -19.11, None, None, 0, "smoothing", 18,
     "Calc -19.11; ERC charged -15.32 (smoothing; charged ABOVE calc so not a subsidy)."),
    (2564, "May-Aug", 5, 8, -15.32, None, None, None, 1, "freeze_covid", None,
     "Frozen at -15.32 (COVID-19 relief). Document 17 link dead; calc value not recovered - verify dummy."),
    (2564, "Sep-Dec", 9, 12, -15.32, -15.30, None, None, 1, "freeze_egat_absorbs", 16,
     "Calc -15.30 frozen at -15.32; actual costs later exceeded estimate -> EGAT absorbed 38,943 MB (AF Sep-Dec 2564)."),
    (2565, "Jan-Apr", 1, 4, 1.39, 48.01, None, None, 1, "egat_absorbs", 15,
     "Calc 48.01; ERC charged 1.39; EGAT absorbs gap (AF Jan-Apr 2565 = 44,067 MB per later docs)."),
    (2565, "May-Aug", 5, 8, 24.77, 129.91, None, None, 1, "egat_absorbs", 14,
     "Calc 129.91; ERC charged 24.77; EGAT absorbs (AF May-Aug 2565 = 42,866 MB per later docs)."),
    (2565, "Sep-Dec", 9, 12, 93.43, 236.97, 93.43, 83010, 1, "egat_absorbs", 13,
     "EGAT calc 236.97 (FAC 93.43 + AF recovery); charged 93.43; AF owed to EGAT through Apr 2565 = 83,010 MB."),
    (2566, "Jan-Apr", 1, 4, 93.43, 371.57, 158.31, 125880, 1, "egat_absorbs_gas_allocation", 12,
     "Residential 93.43 / other users 154.92 (avg about 137.60). EGAT calc 371.57; ERC-adjusted FAC 158.31; AF through Aug 2565 = 125,880 MB. ft_charged = residential."),
    (2566, "May-Aug", 5, 8, 91.19, 293.60, 63.37, 150268, 1, "egat_absorbs", 11,
     "Full recovery 293.60 (FAC 63.37 + AF 230.23); hearing approved 98.27 then revised to 91.19 (doc 10). AF through Dec 2565 = 150,268 MB."),
    (2566, "Sep-Dec", 9, 12, 20.48, 249.81, 28.58, 135297, 1, "cabinet_subsidy", 9,
     "Cabinet (18 Sep 2566) measure set Ft at 20.48 (ERC page footnote **). ERC-adjusted AF 135,297 MB."),
    (2567, "Jan-Apr", 1, 4, 39.72, 216.42, 64.18, 95777, 1, "cabinet_subsidy", 8,
     "Cabinet (19 Dec 2566) measure: 39.72. AF ~95,777 MB (balance after 2566 reductions as restated in later ERC doc)."),
    (2567, "May-Aug", 5, 8, 39.72, 165.24, 19.21, 99689, 1, "egat_absorbs", 7,
     "Kept 39.72. AF to Dec 2566 = 99,689 MB (as restated in later ERC doc)."),
    (2567, "Sep-Dec", 9, 12, 39.72, 197.69, 34.30, 98495, 1, "egat_absorbs", 6,
     "Kept 39.72. AF to be recovered at calc time = 98,495 MB."),
    (2568, "Jan-Apr", 1, 4, 36.72, 147.53, 16.52, 85236, 1, "egat_absorbs", 5,
     "AF through Aug 2567 = 85,236 MB."),
    (2568, "May-Aug", 5, 8, 19.72, 116.37, 16.39, 71740, 1, "government_target_price", 4,
     "Cabinet 1 Apr 2568 target tariff <= 3.99 THB/unit. AF through Dec 2567 = 71,740 MB."),
    (2568, "Sep-Dec", 9, 12, 15.72, 109.09, 9.01, 66072, 1, "egat_absorbs", 3,
     "EGAT calc 110.34, ERC 109.09 after deferring 821 MB. AF through Apr 2568 = 66,072 MB."),
    (2569, "Jan-Apr", 1, 4, 9.72, 79.75, 6.11, 47058, 1, "egat_absorbs", 2,
     "AF through Aug 2568 = 47,058 MB."),
    (2569, "May-Aug", 5, 8, 16.23, 80.60, 29.66, 35928, 1, "egat_absorbs", 1,
     "Middle-East energy crisis. AF through Dec 2568 = 35,928 MB."),
    (2569, "Sep-Dec", 9, 12, 16.23, 94.82, 46.27, 31268, 1, "egat_absorbs", 0,
     "Middle-East energy crisis; FAC alone 46.27 > charged 16.23. AF through Apr 2569 = 31,268 MB."),
]

cols = ["year_be", "period", "month_start", "month_end", "ft_charged_satang_per_unit",
        "ft_calculated_full_satang_per_unit", "ft_fac_only_satang_per_unit", "egat_accumulated_AF_million_baht",
        "policy_dummy", "policy_type", "doc_no", "note"]
df = pd.DataFrame(R, columns=cols)
df.insert(1, "year_ce", df.year_be - 543)
df["gap_full_minus_charged"] = (df.ft_calculated_full_satang_per_unit - df.ft_charged_satang_per_unit).round(2)
df["gap_fac_minus_charged"] = (df.ft_fac_only_satang_per_unit - df.ft_charged_satang_per_unit).round(2)
df["source_url_charged"] = STAT
df["source_url_calc"] = [u(int(n)) if pd.notna(n) else None for n in df.doc_no]
df = df.drop(columns="doc_no")
df.to_csv(ROOT / "ft_policy_by_period.csv", index=False, encoding="utf-8-sig")

# monthly expansion for joining with monthly series
m = []
for _, r in df.iterrows():
    for mo in range(r.month_start, r.month_end + 1):
        d = r.to_dict(); d["month"] = mo; m.append(d)
mm = pd.DataFrame(m)
mm = mm[["year_be", "year_ce", "month"] + [c for c in mm.columns if c not in ("year_be", "year_ce", "month")]]
mm.to_csv(ROOT / "ft_policy_monthly_expanded.csv", index=False, encoding="utf-8-sig")
print(df.shape, mm.shape)
