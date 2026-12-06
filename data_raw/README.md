# data_raw: Thai energy data for the Ft-charge project

All CSVs are UTF-8 with BOM. Every file has `year_be` (B.E. = C.E. + 543), `year_ce`, and either `month` (1-12) or a period label, plus source URL column(s).
Raw downloads are in `downloads/` (`erc_ft/` holds the ERC Ft PDFs and `urls.txt`, which maps each NN.pdf to its URL). Scripts are in `scripts/`:
- `python -I scripts/build_datasets.py` builds generation_mix_monthly, lng_monthly and backfill_2017
- `python -I scripts/build_ft_policy.py` builds ft_policy_by_period and ft_policy_monthly_expanded

`C:/Probstat_Shiphai/data ค่าไฟ.xlsx` was not modified.

## 1. ft_policy_by_period.csv (and ft_policy_monthly_expanded.csv)
There is one row per Ft billing period, Jan-Apr 2560 to Sep-Dec 2569 (30 periods). The expanded file repeats each period's row for each of its months (120 rows).

| column | meaning |
|---|---|
| ft_charged_satang_per_unit | Retail Ft actually charged (ERC statistics page). For Jan-Apr 2566 this is the residential rate (93.43); other users paid 154.92. |
| ft_calculated_full_satang_per_unit | Ft from the Ft formula (FAC + AF/EU), meaning full cost recovery including repayment of EGAT's accumulated burden. From EGAT/ERC calculation in the ERC publication. |
| ft_fac_only_satang_per_unit | FAC component only: the current-period fuel/purchase cost change vs base, without arrears. This is the "cost of this period" Ft. For 2562 May-Aug it is derived as calc minus AF. |
| egat_accumulated_AF_million_baht | Accumulated Factor (AF) stated in that period's document. From 2565 onward this is the cost burden EGAT carried for consumers (ภาระคงค้าง). For 2562-2563 it is the small AF carried from the prior period (can be negative). The cut-off month differs by document; see `note`. |
| policy_dummy | 1 = charged Ft held below the formula value by policy (a freeze funded by ERC money, EGAT absorbing costs, or a cabinet measure); 0 = otherwise. |
| policy_type | Short type label. |
| gap_full_minus_charged, gap_fac_minus_charged | Computed gaps in satang/unit. |
| source_url_charged / source_url_calc | ERC stats page / the specific ERC PDF. |

Sources: https://www.erc.or.th/th/automatic/1355 and https://www.erc.or.th/th/document-ft/

**Gaps and uncertainty**
- 2560 (all 3 periods), 2561 (all 3) and May-Aug 2564: the ERC documents are on the dead legacy host www2.erc.or.th, and the Wayback Machine had none except May-Aug 2560 (`erc_ft/29.pdf`). That file is a scanned image, so no text could be extracted. The calculated Ft is blank for these periods.
- The policy_dummy values for 2561 (freeze at -15.90) and May-Aug 2564 (COVID freeze) come from the run of unchanged charged values and the ERC footnotes, not from a calculated-vs-charged comparison. Check them if they matter for your model.
- 2565 Jan-Apr and May-Aug: the burden at the time of each document was not stated in a parseable form. Later documents give the AF that accumulated in those periods: 38,943 MB (Sep-Dec 2564), 44,067 MB (Jan-Apr 2565) and 42,866 MB (May-Aug 2565). These are in the notes.
- The AF definitions shift between documents (as-calculated vs restated balances). Treat the series as approximate.

## 2. lng_monthly.csv (Jan 2017 to Nov 2026)
| column | unit | source |
|---|---|---|
| thai_lng_price_THB_per_MMBtu | THB/MMBtu, LNG import price into the Thai gas pool | EPPO `Price_Pool_Oct28.xlsx` (data from ERC); https://www.eppo.go.th/wp-content/uploads/2026/10/Price_Pool_Oct28.xlsx |
| pool_gas_price_THB_per_MMBtu, gulf_of_thailand_gas_..., myanmar_gas_... | THB/MMBtu | same file |
| energy_pool_price_THB_per_MMBtu | THB/MMBtu, ERC Energy Pool Price (only from about 2024) | same file |
| lng_japan_import_USD_per_MMBtu | USD/MMBtu, World Bank "Liquefied natural gas, Japan" (average import price, not JKM spot) | World Bank Pink Sheet monthly xlsx |
| natgas_europe_TTF_USD_per_MMBtu | USD/MMBtu | World Bank Pink Sheet |
| usdthb_mid | THB/USD, average of BOT buying and selling rates | EPPO table P03 (Bank of Thailand rates) |
| lng_japan_import_THB_per_MMBtu | computed as the USD price times usdthb_mid | |

The pool file stores dates as 19yy, meaning B.E. 25yy (for example 1960 = 2560); the script converts them. Thai pool and LNG prices run to Sep 2026; Oct and Nov 2026 are blank.
**JKM spot is not included.** Platts JKM is proprietary and has no free official monthly series. The World Bank Japan LNG import price is used as the international proxy.

## 3. generation_mix_monthly.csv (Jan 2017 to Sep 2026)
EPPO Table 5.2-2, "Power Generation Classified by Fuel Type" (GWh, EGAT system).
- 2017-2023: historical monthly file https://www.eppo.go.th/wp-content/uploads/2026/04/T05_02_02-1.xls
- 2024-2026: current file https://www.eppo.go.th/wp-content/uploads/2026/04/T05_02_02.xls. This file supersedes the historical one for overlapping months. Its remark says "VSPP (JAN 2010)", which probably means VSPP generation is included.

Columns: GWh by fuel (natural gas, coal and lignite, hydro, imported electricity, renewable, fuel oil, diesel), total GWh, and shares in %.
**Natural gas is not split into domestic gas and LNG in EPPO power statistics.** As a proxy, `lng_share_of_gas_supply_pct` is LNG imports as a share of total national gas supply (MMSCFD), from EPPO Table 3.1-1 (T03_01_01-1.xls / T03_01_01.xls). This share covers all gas use, not only power. Demand (consumption) tables were downloaded (`eppo_T05_03_04*.xls`) but not processed.

## 4. backfill_2017.csv (Jan 2017 to Dec 2026, monthly)
| column | unit | source |
|---|---|---|
| pool_gas_price_THB_per_MMBtu | THB/MMBtu | EPPO/ERC pool file (to Sep 2026) |
| coal_australia_USD_per_tonne | USD/t, Newcastle benchmark | World Bank Pink Sheet. Used as the imported-coal price; Thai customs coal import prices (EPPO T04_02_01) are only published monthly for the last 12 months. |
| crude_dubai_USD_per_bbl | USD/bbl | World Bank Pink Sheet |
| diesel_HSD_B7_retail_BKK_THB_per_litre | THB/L, monthly weighted average, Bangkok | EPPO P09 (column "HSD B7"; before Oct 2020 this was the standard HSD) |
| diesel_HSD_exB10_retail_BKK_THB_per_litre | THB/L | EPPO P09 column "HSD" (named B10 until 1 Oct 2020; blank before B10 existed) |
| usdthb_buying / selling / mid | THB per USD, monthly average | EPPO P03, "Rates of Exchange in Bangkok" (BOT) |

December 2026 is in the World Bank and FX rows but has blanks where the data is not yet published.

## Not obtained / skipped
- No credentials, CAPTCHAs or accounts were used. FRED download attempts timed out, so the World Bank data was used instead.
- The ERC Ft calculation values for 2560-2561 could not be recovered (see section 1).
