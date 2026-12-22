"""Demand-supply forecast with backtest. Usage: python3 forecast.py <data.duckdb> <outdir>
Bottom-up (one model per segment) vs top-down (model the total, split by seasonal share),
rolling-origin backtest over 25 origins, 1-6 month horizon."""
import sys, warnings, json
import numpy as np, pandas as pd, duckdb
from statsmodels.tsa.holtwinters import ExponentialSmoothing
warnings.filterwarnings("ignore")

con = duckdb.connect(sys.argv[1], read_only=True)
out = sys.argv[2]
p = con.execute("select segment, month, openings, unemployed from panel order by month").df()
p["month"] = pd.to_datetime(p["month"])
D = p.pivot(index="month", columns="segment", values="openings").asfreq("MS")
S = p.pivot(index="month", columns="segment", values="unemployed").asfreq("MS")
SEGS = list(D.columns)
H = 6

def f_sn(y, h):        # seasonal naive
    return np.array([y.iloc[-12 + (i % 12)] for i in range(h)])

def f_yoy(y, h):       # same month last year x recent 3-month growth
    g = y.iloc[-3:].sum() / y.iloc[-15:-12].sum()
    return f_sn(y, h) * g

def f_ets(y, h, start=None):
    yy = y if start is None else y[y.index >= start]
    m = ExponentialSmoothing(yy, trend="add", damped_trend=True, seasonal="mul",
                             seasonal_periods=12, initialization_method="estimated").fit()
    return np.asarray(m.forecast(h))

METHODS = {
    "Seasonal naive": f_sn,
    "Last year x recent growth": f_yoy,
    "Holt-Winters, all history (2001-)": lambda y, h: f_ets(y, h),
    "Holt-Winters, post-COVID (2022-)": lambda y, h: f_ets(y, h, "2022-01-01"),
}

def backtest(df, origins):
    rows = []
    for o in origins:
        hist = df[df.index <= o]
        tot = hist.sum(axis=1)
        for mname, f in METHODS.items():
            # bottom-up
            bu = {s: f(hist[s], H) for s in SEGS}
            # top-down: forecast total, split by each segment's share of the same months last year
            tf = f(tot, H)
            last = hist.iloc[-12:]
            share = last.div(last.sum(axis=1), axis=0)
            for i in range(H):
                t = o + pd.DateOffset(months=i + 1)
                if t not in df.index or df.loc[t].isna().any():
                    continue
                act = df.loc[t]
                for s in SEGS:
                    td = tf[i] * share[s].iloc[i]
                    rows.append(dict(origin=o, h=i + 1, method=mname, segment=s, actual=act[s],
                                     bottom_up=bu[s][i], top_down=td))
                rows.append(dict(origin=o, h=i + 1, method=mname, segment="TOTAL", actual=act.sum(),
                                 bottom_up=sum(bu[s][i] for s in SEGS), top_down=tf[i]))
    r = pd.DataFrame(rows)
    r["ape_bu"] = (r.bottom_up - r.actual).abs() / r.actual
    r["ape_td"] = (r.top_down - r.actual).abs() / r.actual
    return r

origins = pd.date_range("2024-04-01", "2026-04-01", freq="MS")
res = {}
for name, df in [("demand", D.loc[:"2026-10-01"]), ("supply", S)]:
    r = backtest(df, origins)
    r.to_csv(f"{out}/backtest_{name}.csv", index=False)
    seg = r.groupby(["method", "segment"])[["ape_bu", "ape_td"]].mean().unstack("segment")
    summ = r[r.segment != "TOTAL"].groupby("method")[["ape_bu", "ape_td"]].mean().mul(100).round(1)
    summ["total_bu"] = r[r.segment == "TOTAL"].groupby("method").ape_bu.mean().mul(100).round(1)
    summ["total_td"] = r[r.segment == "TOTAL"].groupby("method").ape_td.mean().mul(100).round(1)
    print(f"\n=== {name}: mean absolute % error, 1-6 months ahead, {len(origins)} origins")
    print(summ.to_string())
    res[name] = r

import pickle
pickle.dump(res, open(f"{out}/bt.pkl", "wb"))
"""Final 6-month forecast with the methods the backtest picked, plus error bands and flags.
Usage: python3 final_forecast.py <data.duckdb> <workdir>"""
import sys, warnings, pickle
import numpy as np, pandas as pd, duckdb
from statsmodels.tsa.holtwinters import ExponentialSmoothing
warnings.filterwarnings("ignore")
con = duckdb.connect(sys.argv[1], read_only=True); wd = sys.argv[2]
p = con.execute("select segment, month, openings, unemployed from panel order by month").df()
p["month"] = pd.to_datetime(p["month"])
D = p.pivot(index="month", columns="segment", values="openings").asfreq("MS").loc[:"2026-10-01"]
S = p.pivot(index="month", columns="segment", values="unemployed").asfreq("MS")
SEGS = list(D.columns)
bt = pickle.load(open(f"{wd}/bt.pkl", "rb"))
DM, SM = "Holt-Winters, all history (2001-)", "Holt-Winters, post-COVID (2022-)"

def hw(y, h, start=None):
    yy = y if start is None else y[y.index >= start]
    return np.asarray(ExponentialSmoothing(yy, trend="add", damped_trend=True, seasonal="mul",
        seasonal_periods=12, initialization_method="estimated").fit().forecast(h))

# per-segment backtest error of the chosen methods, and of the ratio
d = bt["demand"]; s = bt["supply"]
d = d[(d.method == DM)][["origin", "h", "segment", "actual", "bottom_up"]].rename(columns={"actual": "o_act", "bottom_up": "o_fc"})
s = s[(s.method == SM)][["origin", "h", "segment", "actual", "bottom_up"]].rename(columns={"actual": "u_act", "bottom_up": "u_fc"})
# align on target month
for x in (d, s): x["target"] = x.origin + x.h.apply(lambda k: pd.DateOffset(months=int(k)))
m = d.merge(s, on=["origin", "h", "segment", "target"])
m = m[m.segment != "TOTAL"]
m["r_act"] = m.o_act / m.u_act; m["r_fc"] = m.o_fc / m.u_fc
m["ape_o"] = (m.o_fc - m.o_act).abs() / m.o_act
m["ape_u"] = (m.u_fc - m.u_act).abs() / m.u_act
m["ape_r"] = (m.r_fc - m.r_act).abs() / m.r_act
err = m.groupby("segment")[["ape_o", "ape_u", "ape_r"]].mean().mul(100).round(1)
print("backtest error by segment (%):\n", err.to_string())

# final forecasts: openings Nov-26..Apr-27, unemployed Dec-26..Apr-27 (Nov-26 is actual)
months = pd.date_range("2026-11-01", "2027-04-01", freq="MS")
rows = []
for sg in SEGS:
    of = hw(D[sg], 6)
    uf = np.r_[S.loc["2026-11-01", sg], hw(S[sg], 5, "2022-01-01")]
    for i, t in enumerate(months):
        ly = t - pd.DateOffset(years=1)
        rows.append(dict(segment=sg, month=t, openings_fc=of[i], unemployed_fc=uf[i],
                         unemployed_is_actual=(i == 0),
                         openings_ly=D.loc[ly, sg], unemployed_ly=S.loc[ly, sg]))
f = pd.DataFrame(rows)
f["ratio_fc"] = f.openings_fc / f.unemployed_fc
f["ratio_ly"] = f.openings_ly / f.unemployed_ly
# pre-COVID same-month baseline (2017-19)
pre = p[(p.month >= "2017-01-01") & (p.month <= "2019-12-01")].copy(); pre["mo"] = pre.month.dt.month
preb = pre.groupby(["segment", "mo"]).apply(lambda g: g.openings.sum() / g.unemployed.sum()).rename("ratio_pre").reset_index()
f["mo"] = f.month.dt.month
f = f.merge(preb, on=["segment", "mo"]).drop(columns="mo")
f.to_csv(f"{wd}/forecast_monthly.csv", index=False)

g = f.groupby("segment").agg(open_fc=("openings_fc", "sum"), open_ly=("openings_ly", "sum"),
                             un_fc=("unemployed_fc", "sum"), un_ly=("unemployed_ly", "sum"))
g["ratio_fc"] = g.open_fc / g.un_fc; g["ratio_ly"] = g.open_ly / g.un_ly
g["open_chg"] = 100 * (g.open_fc / g.open_ly - 1); g["un_chg"] = 100 * (g.un_fc / g.un_ly - 1)
g["ratio_chg"] = 100 * (g.ratio_fc / g.ratio_ly - 1)
pre6 = f.groupby("segment").apply(lambda x: (x.ratio_pre * 1).mean()).rename("ratio_pre6")
g = g.join(pre6).join(err)
def flag(r):
    if abs(r.ratio_chg) <= r.ape_r: return "Within forecast error: watch"
    return "Tightening: supply deficit risk" if r.ratio_chg > 0 else "Loosening: candidate surplus"
g["flag"] = g.apply(flag, axis=1)
pd.set_option("display.width", 250)
print("\nNov-26..Apr-27 vs same months a year earlier:\n", g.round(2).to_string())
g.to_csv(f"{wd}/forecast_summary.csv")
m.to_csv(f"{wd}/backtest_ratio.csv", index=False)
