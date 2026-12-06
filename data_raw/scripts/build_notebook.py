import sys, nbformat as nbf
out = sys.argv[1]
nb = nbf.v4.new_notebook()
C = []
md = lambda s: C.append(nbf.v4.new_markdown_cell(s))
code = lambda s: C.append(nbf.v4.new_code_cell(s))

md("""# การทำนายและหาปัจจัยสำคัญที่ส่งผลต่ออัตราค่าไฟ (ค่า Ft) ภายใต้นโยบายของรัฐ
ข้อมูล: ชีต **รายงวด** ในไฟล์ `data ค่าไฟ.xlsx` (งวดละ 4 เดือน, ม.ค.–เม.ย. 2560 ถึง พ.ค.–ส.ค. 2569 = 29 งวด)

ขั้นตอน: 5) EDA → 6) Correlation → 7) Hypothesis testing → 8) VIF + Regression (ไม่มี/มี lag) → residual → 9) Forecasting (Naive / ARIMA / Regression+lag)""")

code("""import warnings; warnings.filterwarnings("ignore")
import numpy as np, pandas as pd, matplotlib.pyplot as plt, seaborn as sns
from scipy import stats
import statsmodels.api as sm
from statsmodels.stats.outliers_influence import variance_inflation_factor
from statsmodels.tsa.arima.model import ARIMA
pd.set_option("display.width", 200); pd.set_option("display.max_columns", 50)
sns.set_theme(style="whitegrid")

df = pd.read_excel("data ค่าไฟ.xlsx", sheet_name="รายงวด")
df = df[~((df.year_be == 2569) & (df.period == "Sep-Dec"))].reset_index(drop=True)   # งวดยังไม่จบ ตัดทิ้ง
df["label"] = df.year_be.astype(str) + " " + df.period
Y = "ft_charged_satang_per_unit"
print(df.shape)""")

code("""# ตัวแปรต้นที่เป็นผู้สมัคร (ชื่อสั้น -> คอลัมน์)
CAND = {
    "PoolGas": "pool_gas_price_THB_per_MMBtu",
    "LNG_TH": "thai_lng_price_THB_per_MMBtu",
    "LNG_JP": "lng_japan_import_THB_per_MMBtu",
    "Coal": "coal_THB_per_tonne",
    "Dubai": "crude_dubai_USD_per_bbl",
    "Diesel": "diesel_THB_per_litre",
    "FX": "usdthb_mid",
    "Lignite": "lignite_THB",
    "Share_Gas": "share_natural_gas_pct",
    "Share_Coal": "share_coal_lignite_pct",
    "Share_Import": "share_imported_elec_pct",
    "Share_RE": "share_renewable_pct",
    "LNG_in_Gas": "lng_share_of_gas_supply_pct",
    "Gen_GWh": "gen_total_GWh",
    "Policy": "policy_dummy",
}
d = df[[Y] + list(CAND.values())].rename(columns={v: k for k, v in CAND.items()}).rename(columns={Y: "Ft"})""")

md("## 5) Exploratory Data Analysis")
code("""desc = d.describe().T
desc["variance"] = d.var(); desc["median"] = d.median()
desc.round(2)""")

code("""fig, ax = plt.subplots(figsize=(13, 4.5))
ax.plot(df.label, df[Y], marker="o", color="tab:blue", label="Ft charged")
if df["ft_calculated_full_satang_per_unit"].notna().any():
    ax.plot(df.label, df["ft_calculated_full_satang_per_unit"], marker="s", ls="--", color="tab:red", label="Ft cost-reflective (ERC)")
for i, p in enumerate(df.policy_dummy):
    if p == 1: ax.axvspan(i - .5, i + .5, color="orange", alpha=.15, lw=0)
ax.set_title("Ft per period (shaded = government intervention, policy_dummy = 1)")
ax.set_ylabel("satang / unit"); ax.tick_params(axis="x", rotation=75); ax.legend()
plt.tight_layout(); plt.show()""")

code("""fig, axes = plt.subplots(2, 3, figsize=(14, 7))
for ax, c in zip(axes.flat, ["PoolGas", "LNG_TH", "Coal", "Diesel", "FX", "Share_Gas"]):
    ax2 = ax.twinx()
    ax.plot(d.index, d.Ft, color="tab:blue"); ax2.plot(d.index, d[c], color="tab:green")
    ax.set_title(f"Ft (blue) vs {c} (green)"); ax.set_xlabel("period no.")
plt.tight_layout(); plt.show()""")

code("""fig, axes = plt.subplots(1, 3, figsize=(14, 4))
sns.histplot(d.Ft, kde=True, ax=axes[0]); axes[0].set_title("Histogram of Ft")
sns.scatterplot(x=d.PoolGas, y=d.Ft, hue=d.Policy, ax=axes[1]); axes[1].set_title("Ft vs Pool gas")
sns.boxplot(x=d.Policy, y=d.Ft, ax=axes[2]); axes[2].set_title("Ft by policy_dummy")
plt.tight_layout(); plt.show()""")

md("## 6) Correlation Matrix Heatmap")
code("""corr = d.corr()
plt.figure(figsize=(12, 10))
sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", vmin=-1, vmax=1, annot_kws={"size": 8})
plt.title("Correlation heatmap (per period)"); plt.tight_layout(); plt.show()""")

md("""## 7) Hypothesis Testing (Pearson correlation กับ Ft)
H₀: ρ = 0 &nbsp;&nbsp; H₁: ρ ≠ 0 &nbsp;&nbsp; t = r·√(n−2)/√(1−r²), df = n−2, α = 0.05 &nbsp;→ ถ้า |t| > t_critical ปฏิเสธ H₀""")
code("""alpha = 0.05
rows = []
for c in CAND:
    s = d[["Ft", c]].dropna(); n = len(s)
    r, p = stats.pearsonr(s.Ft, s[c])
    t = r * np.sqrt(n - 2) / np.sqrt(1 - r**2)
    tcrit = stats.t.ppf(1 - alpha / 2, n - 2)
    rows.append([c, n, r, t, tcrit, p, "Reject H0 (significant)" if abs(t) > tcrit else "Fail to reject"])
ttab = pd.DataFrame(rows, columns=["variable", "n", "r", "t", "t_critical", "p_value", "result"]).sort_values("p_value")
ttab.round(4)""")

md("""## 8) คัดตัวแปรด้วย VIF แล้วทำ Multiple Linear Regression
1. เอาเฉพาะตัวแปรต้นทุนที่มีนัยสำคัญในข้อ 7
1.5 **กลุ่มก๊าซ/LNG เก็บไว้ตัวเดียวคือ `PoolGas`** — เพราะ Pool gas เป็นราคาเฉลี่ยของก๊าซทุกแหล่ง (อ่าวไทย + เมียนมา + LNG) ที่ใช้ผลิตไฟ จึงมี LNG อยู่ในตัวแล้ว (VIF ≈ 121), มี |r| สูงสุด, และเป็นต้นทุนที่ กกพ. ใช้ในสูตร Ft โดยตรง → ตัด `LNG_TH`, `LNG_JP`, `LNG_in_Gas` ออกก่อนเข้า VIF
2. ตัดตัวที่ VIF > 10 ทีละตัว (ตัวที่ VIF สูงสุดก่อน)
3. เหลือไม่เกิน 3 ตัว (เลือกตัวที่ |r| สูงสุด) + `Policy` (dummy) → รวมไม่เกิน 4 ตัวแปรต้น เพราะมีข้อมูลแค่ 29 งวด""")
code("""def vif_table(X):
    Xc = sm.add_constant(X)
    return pd.Series([variance_inflation_factor(Xc.values, i) for i in range(1, Xc.shape[1])], index=X.columns, name="VIF")

sig = [c for c in ttab[ttab.p_value < alpha].variable if c != "Policy"]
print("Significant cost/mix variables:", sig)
GAS_GROUP_DROP = ["LNG_TH", "LNG_JP", "LNG_in_Gas"]   # เก็บ PoolGas เป็นตัวแทนกลุ่มก๊าซ
keep = [c for c in sig if c not in GAS_GROUP_DROP]
print("After keeping only PoolGas from gas/LNG group:", keep)
while len(keep) > 1:
    v = vif_table(d[keep].dropna())
    print(v.round(2).to_dict())
    if v.max() <= 10: break
    drop = v.idxmax(); print("  drop ->", drop); keep.remove(drop)
rank = ttab.set_index("variable").loc[keep, "r"].abs().sort_values(ascending=False)
SELECTED = list(rank.index[:3])
print("\\nSELECTED cost variables:", SELECTED)
vif_table(d[SELECTED + ["Policy"]].dropna()).round(2)""")

md("### Model A: ไม่มี lag — Ft(t) ~ ต้นทุน(t) + Policy(t)")
code("""XA = d[SELECTED + ["Policy"]]
mA = sm.OLS(d.Ft, sm.add_constant(XA), missing="drop").fit()
print(mA.summary())""")

md("### Model B: มี lag — Ft(t) ~ ต้นทุน(t−1) + Policy(t)")
code("""dB = pd.DataFrame({"Ft": d.Ft, "Policy": d.Policy})
for c in SELECTED:
    dB[c + "_lag1"] = d[c].shift(1)
dB = dB.dropna()
XB_cols = [c + "_lag1" for c in SELECTED] + ["Policy"]
mB = sm.OLS(dB.Ft, sm.add_constant(dB[XB_cols])).fit()
print(mB.summary())""")

code("""cmp = pd.DataFrame({
    "Model A (no lag)": [mA.nobs, mA.rsquared, mA.rsquared_adj, mA.f_pvalue, mA.aic, np.sqrt(mA.mse_resid)],
    "Model B (lag 1)":  [mB.nobs, mB.rsquared, mB.rsquared_adj, mB.f_pvalue, mB.aic, np.sqrt(mB.mse_resid)],
}, index=["n", "R2", "Adj R2", "F p-value", "AIC", "Std error"])
coef = pd.concat({"A_coef": mA.params, "A_p": mA.pvalues, "B_coef": mB.params, "B_p": mB.pvalues}, axis=1)
display(cmp.round(4)); display(coef.round(4))""")

md("""### เทียบชุดตัวแปร: Set 1 (ใช้ PoolGas — ชุดหลัก) vs Set 2 (ให้ VIF ตัดอัตโนมัติล้วน ๆ → Diesel, LNG_TH, FX)""")
code("""def fit_pair(cost_vars):
    a = sm.OLS(d.Ft, sm.add_constant(d[cost_vars + ["Policy"]]), missing="drop").fit()
    t = pd.DataFrame({"Ft": d.Ft, "Policy": d.Policy, **{c + "_lag1": d[c].shift(1) for c in cost_vars}}).dropna()
    b = sm.OLS(t.Ft, sm.add_constant(t.drop(columns="Ft"))).fit()
    return a, b
SET2 = ["Diesel", "LNG_TH", "FX"]
rows = {}
for name, vars_ in [("Set 1: " + ", ".join(SELECTED), SELECTED), ("Set 2: " + ", ".join(SET2), SET2)]:
    a, b = fit_pair(vars_)
    sigB = [k for k, p in b.pvalues.items() if k != "const" and p < .05]
    rows[name] = {"A Adj R2": a.rsquared_adj, "B R2": b.rsquared, "B Adj R2": b.rsquared_adj, "B AIC": b.aic,
                  "B significant (p<.05)": ", ".join(sigB) or "-",
                  "max VIF": vif_table(d[vars_ + ["Policy"]].dropna()).max()}
pd.DataFrame(rows).T.round(3)""")

md("### ตรวจ residual (normality + pattern ตามเวลา)")
code("""fig, axes = plt.subplots(2, 3, figsize=(15, 8))
for row, (name, m) in enumerate([("A", mA), ("B", mB)]):
    r = m.resid
    axes[row, 0].plot(r.values, marker="o"); axes[row, 0].axhline(0, color="k"); axes[row, 0].set_title(f"Model {name}: residual over time")
    sm.qqplot(r, line="s", ax=axes[row, 1]); axes[row, 1].set_title(f"Model {name}: Q-Q plot")
    axes[row, 2].scatter(m.fittedvalues, r); axes[row, 2].axhline(0, color="k"); axes[row, 2].set_title(f"Model {name}: residual vs fitted")
    sw = stats.shapiro(r); dw = sm.stats.durbin_watson(r)
    print(f"Model {name}: Shapiro-Wilk p = {sw.pvalue:.4f} ({'normal' if sw.pvalue > .05 else 'NOT normal'}), Durbin-Watson = {dw:.2f} (≈2 = no autocorrelation)")
plt.tight_layout(); plt.show()""")

md("""## 9) Forecasting — เทียบ 3 โมเดล
Train = 26 งวดแรก, Test = 3 งวดสุดท้าย (ม.ค.–เม.ย. 2568 ... ตามข้อมูลจริง) · วัดผลด้วย MAE / RMSE
- **Naive**: Ft(t) = Ft(t−1)
- **ARIMA**: เลือก (p,d,q) จาก AIC ในช่วง 0–2
- **Regression + lag**: Model B ที่ fit ใหม่บน train""")
code("""H = 3
n = len(d); tr, te = d.iloc[: n - H], d.iloc[n - H :]
labels_te = df.label.iloc[n - H :].tolist()
pred = {}

pred["Naive"] = d.Ft.shift(1).iloc[n - H :].values   # one-step-ahead: ใช้ค่าจริงงวดก่อน

best = None
for p in range(3):
    for q_ in range(3):
        for dd in range(2):
            try:
                f = ARIMA(tr.Ft.values, order=(p, dd, q_)).fit()
                if best is None or f.aic < best[1]: best = ((p, dd, q_), f.aic)
            except Exception: pass
print("ARIMA order (by AIC):", best[0])
# one-step-ahead rolling: เพิ่มค่าจริงทีละงวด แล้วทำนายงวดถัดไป
ar = []
for k in range(H):
    f = ARIMA(d.Ft.iloc[: n - H + k].values, order=best[0]).fit()
    ar.append(f.forecast(1)[0])
pred["ARIMA" + str(best[0])] = np.array(ar)

trB = dB.loc[dB.index < n - H]; teB = dB.loc[dB.index >= n - H]
mBt = sm.OLS(trB.Ft, sm.add_constant(trB[XB_cols])).fit()
pred["Regression+lag"] = mBt.predict(sm.add_constant(teB[XB_cols], has_constant="add")).values

actual = te.Ft.values
res = pd.DataFrame({k: {"MAE": np.mean(np.abs(actual - v)), "RMSE": np.sqrt(np.mean((actual - v) ** 2))} for k, v in pred.items()}).T
show = pd.DataFrame({"period": labels_te, "actual": actual, **{k: np.round(v, 2) for k, v in pred.items()}})
display(show); display(res.round(3).sort_values("RMSE"))""")

code("""fig, ax = plt.subplots(figsize=(13, 4.5))
ax.plot(df.label, d.Ft, marker="o", color="k", label="Actual Ft")
for k, v in pred.items():
    ax.plot(labels_te, v, marker="x", ls="--", label=k)
ax.axvline(n - H - .5, color="grey", ls=":"); ax.text(n - H - .4, ax.get_ylim()[1] * .9, "test")
ax.set_title("Forecast comparison (test = last 3 periods)"); ax.set_ylabel("satang / unit")
ax.tick_params(axis="x", rotation=75); ax.legend(); plt.tight_layout(); plt.show()""")

code("""# พยากรณ์งวดถัดไป (ก.ย.–ธ.ค. 2569) ด้วยข้อมูลทั้งหมด
last = d.iloc[-1]
x_next = pd.DataFrame([[1.0] + [last[c] for c in SELECTED] + [1]], columns=["const"] + XB_cols)
print("Regression+lag  ->", round(float(mB.predict(x_next)[0]), 2), "satang/unit (assume policy_dummy = 1)")
print("ARIMA" + str(best[0]), "->", round(float(ARIMA(d.Ft.values, order=best[0]).fit().forecast(1)[0]), 2), "satang/unit")
print("Naive           ->", d.Ft.iloc[-1])
print("Actual announced Ft for Sep-Dec 2569 (from ERC):", df_full_next := pd.read_excel('data ค่าไฟ.xlsx', sheet_name='รายงวด').ft_charged_satang_per_unit.iloc[-1])""")

md("""## (เสริม) ขนาดของการแทรกแซง: ส่วนต่าง Ft ต้นทุนจริง − Ft ที่เก็บ
ใช้เฉพาะงวดที่มีข้อมูล (ประมาณปี 2562 เป็นต้นไป)""")
code("""g = df[["label", "ft_charged_satang_per_unit", "ft_calculated_full_satang_per_unit", "gap_full_minus_charged"]].dropna()
print("n =", len(g)); display(g.describe().round(2))
fig, ax = plt.subplots(figsize=(12, 4)); ax.bar(g.label, g.gap_full_minus_charged, color="tab:red")
ax.set_title("Gap: cost-reflective Ft - charged Ft (satang/unit)"); ax.tick_params(axis="x", rotation=75)
plt.tight_layout(); plt.show()""")

md("""## 10) Discussion
> ตัวเลขในส่วนนี้พิมพ์จากผลการรันล่าสุด (29 งวด, ม.ค.–เม.ย. 2560 ถึง พ.ค.–ส.ค. 2569) — ถ้าแก้ข้อมูลแล้วรันใหม่ ต้องอัปเดตตัวเลขด้วยมือ

**1. ต้นทุนเชื้อเพลิงสัมพันธ์กับค่า Ft อย่างมีนัยสำคัญ**
จาก Pearson correlation + t-test (α = 0.05, df = 27) ตัวแปรต้น 13 จาก 15 ตัวปฏิเสธ H₀: ρ = 0 โดย Pool gas มีความสัมพันธ์สูงสุด (r = 0.80) ตามด้วยราคา LNG (r = 0.68–0.76) ขณะที่สัดส่วนการผลิตไฟจากก๊าซและไฟนำเข้าไม่มีนัยสำคัญ

**2. ค่า Ft ตอบสนองต่อต้นทุนของงวดก่อนหน้า (lag 1 งวด)**
Model B (ใช้ต้นทุนงวดก่อน) อธิบายค่า Ft ได้ดีกว่า Model A (ใช้ต้นทุนงวดเดียวกัน) อย่างชัดเจน: Adj R² 0.87 เทียบกับ 0.60, AIC 226 เทียบกับ 267 และ residual ของ Model B ไม่มี autocorrelation (Durbin-Watson = 2.03) และแจกแจงปกติ (Shapiro-Wilk p = 0.92) สอดคล้องกับกลไกที่ กกพ. คำนวณ Ft จากต้นทุนจริงที่เกิดขึ้นแล้วในงวดก่อน

**3. ราคาก๊าซ (Pool gas) เป็นปัจจัยหลัก**
ใน Model B มีเพียง Pool gas (งวดก่อน) ที่มีนัยสำคัญ (b = 0.31, p < 0.001) คือราคา Pool gas สูงขึ้น 1 บาท/MMBtu ทำให้ Ft งวดถัดไปสูงขึ้นประมาณ 0.31 สตางค์/หน่วย ส่วนดีเซลและอัตราแลกเปลี่ยนไม่มีนัยสำคัญเมื่อควบคุม Pool gas แล้ว เพราะไทยผลิตไฟจากก๊าซเป็นหลัก และผลของอัตราแลกเปลี่ยนส่วนใหญ่สะท้อนอยู่ในราคา Pool gas (บาท) แล้ว
การเลือก Pool gas แทน LNG: ทั้งสองมี VIF ≈ 121 (ซ้ำกันเพราะ LNG เป็นส่วนหนึ่งของ Pool gas) จึงเก็บไว้ตัวเดียว ชุดที่ใช้ Pool gas ให้ Adj R² 0.87 สูงกว่าชุดที่ใช้ LNG (0.79)

**4. ผลของนโยบายรัฐ**
Policy dummy ไม่มีนัยสำคัญใน regression (p = 0.40) แต่ไม่ได้แปลว่านโยบายไม่มีผล — dummy เป็น 1 ใน 25 จาก 30 งวด จึงแทบไม่มีความแปรปรวนให้โมเดลแยกผลได้
หลักฐานที่ชัดกว่าคือส่วนต่างระหว่าง Ft ตามต้นทุนจริงที่ กกพ. คำนวณกับ Ft ที่เรียกเก็บจริง (22 งวด ตั้งแต่ปี 2562): ส่วนต่างเฉลี่ย 89 สตางค์/หน่วย สูงสุด 278 สตางค์ (ม.ค.–เม.ย. 2566) ส่วนต่างนี้คือภาระที่ กฟผ./รัฐแบกแทนผู้ใช้ไฟ
นอกจากนี้ โมเดลที่คิดตามต้นทุนพยากรณ์ Ft งวด ก.ย.–ธ.ค. 2569 ไว้ราว 54 สตางค์ แต่ กกพ. ประกาศจริง 16.23 สตางค์ ยืนยันว่าค่าไฟยังถูกกดไว้ต่ำกว่าต้นทุน

**5. การพยากรณ์**
บนข้อมูลทดสอบ 3 งวดสุดท้าย Regression + lag ทำนายได้ดีที่สุด (RMSE 4.4) ดีกว่า Naive (5.6) และ ARIMA (18.3) ARIMA ทำได้แย่เพราะใช้เพียงค่า Ft ในอดีต จึงตามการเปลี่ยนนโยบายและต้นทุนไม่ทัน

**ข้อจำกัด**
- ข้อมูลมีเพียง 29 งวด จึงใช้ตัวแปรต้นได้ไม่เกิน 3–4 ตัว และชุดทดสอบมีแค่ 3 งวด
- Policy dummy เป็น 1 เกือบทุกงวด และบางงวด (ปี 2561 และ พ.ค.–ส.ค. 2564) เป็นค่าที่อนุมาน
- ข้อมูล Ft ตามต้นทุนจริงขาดช่วงปี 2560–2561
- การตัดสินใจเชิงนโยบาย (ตรึงราคา / ให้ กฟผ. แบกภาระ) คาดเดาล่วงหน้าไม่ได้ ทำให้การพยากรณ์ระยะยาวไม่แน่นอน""")

md("""## Conclusion
การศึกษานี้วิเคราะห์ปัจจัยที่มีผลต่อค่า Ft ของไทยช่วงปี 2560–2569 พบว่า **ราคาก๊าซธรรมชาติ (Pool gas) ของงวดก่อนหน้าเป็นปัจจัยหลัก** ที่กำหนดค่า Ft โดย Multiple Linear Regression แบบมี lag อธิบายความแปรปรวนของค่า Ft ได้ 87% (Adj R²) และให้ผลพยากรณ์ดีกว่า Naive และ ARIMA
อย่างไรก็ตาม ค่า Ft ที่เรียกเก็บจริงต่ำกว่าต้นทุนจริงเฉลี่ย 89 สตางค์/หน่วย แสดงว่า **นโยบายรัฐมีบทบาทสำคัญในการกดค่าไฟ** โดยให้ กฟผ. แบกภาระส่วนต่างไว้ ซึ่งภาระนี้ต้องถูกเรียกคืนจากผู้ใช้ไฟในอนาคต

## Recommendation
- ใช้ข้อมูลรายงวดที่ยาวขึ้น หรือหาข้อมูล Ft ตามต้นทุนจริงช่วงปี 2560–2561 มาเติม เพื่อเพิ่มความน่าเชื่อถือ
- ใช้ส่วนต่าง Ft (ตัวแปรต่อเนื่อง) แทน dummy เพื่อวัดขนาดของการแทรกแซงได้ละเอียดกว่า
- ทำพยากรณ์แบบ scenario (ตรึงราคา vs ไม่ตรึงราคา) เพื่อประเมินผลของนโยบายต่อค่าไฟในอนาคต""")

nb["cells"] = C
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, out)
