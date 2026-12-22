"""Fraud data read on PaySim: runs the checks and draws the hour-of-day chart.
Usage: python3 analysis.py <duckdb file with table tx> <chart.png>"""
import sys
import duckdb
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

con = duckdb.connect(sys.argv[1], read_only=True)
con.execute("""create temp view tc as select *, step%24 as hr,
  (oldbalanceOrg>0 and amount=oldbalanceOrg) as xdrain
  from tx where type in ('TRANSFER','CASH_OUT')""")
one = lambda s: con.execute(s).fetchone()

n, fraud, fval = one("select count(*), sum(isFraud), sum(amount*isFraud) from tx")
print(f"rows {n:,}  fraud {fraud:,.0f} ({100*fraud/n:.2f}%)  fraud value {fval/1e9:.2f}bn")
print("flagged", one("select sum(isFlaggedFraud*isFraud) from tx"))

night = one("""select sum(isFraud) filter (where hr<8), count(*) filter (where hr<8) - sum(isFraud) filter (where hr<8),
  sum(isFraud) filter (where hr>=8), count(*) filter (where hr>=8) - sum(isFraud) filter (where hr>=8) from tc""")
nf, ng, df_, dg = night
G = ng + dg
print(f"night fraud {nf:.0f} ({100*nf/fraud:.1f}% of fraud), night genuine {ng:.0f} ({100*ng/G:.2f}% of genuine)")
print(f"fraud rate night {100*nf/(nf+ng):.1f}%  day {100*df_/(df_+dg):.2f}%")
print("drain:", con.execute("select isFraud, avg(xdrain::int) from tc group by 1 order by 1").fetchall())

# stress test: assume p of genuine transactions in each bucket are full drains
for p in (0.01, 0.001):
    for name, f, g in [("night", one("select sum(isFraud) from tc where xdrain and hr<8")[0], ng),
                       ("day", one("select sum(isFraud) from tc where xdrain and hr>=8")[0], dg),
                       ("any", one("select sum(isFraud) from tc where xdrain")[0], G)]:
        fp = g * p
        print(f"p={p} {name:5s} fraud {f:.0f} ({100*f/fraud:.1f}%)  assumed genuine hit {fp:,.0f}  precision {100*f/(f+fp):.0f}%")

# chart: fraud share of transfers + cash-outs, by hour of day
rows = con.execute("select hr, avg(isFraud)*100, sum(isFraud) from tc group by hr order by hr").fetchall()
hrs = [r[0] for r in rows]; pct = [r[1] for r in rows]
BLUE, GRAY, INK, INK2 = "#257de0", "#c4c4c4", "#191919", "#666666"
fig, ax = plt.subplots(figsize=(7.2, 2.0), dpi=200)
ax.bar(hrs, pct, width=0.8, color=[BLUE if h < 8 else GRAY for h in hrs], zorder=2)
for h, v in zip(hrs, pct):
    if h in (2, 3, 4, 5, 6) or h in (12, 19):
        ax.text(h, v + 1.2, f"{v:.1f}%" if v >= 1 else f"{v:.2f}%", ha="center", fontsize=6.5, color=INK)
ax.set_xticks(range(0, 24, 2)); ax.set_xticklabels([f"{h:02d}:00" for h in range(0, 24, 2)], fontsize=7, color=INK2)
ax.tick_params(axis="y", labelsize=7, colors=INK2); ax.set_ylim(0, 66)
ax.set_ylabel("% that is fraud", fontsize=7, color=INK2)
for s in ("top", "right"): ax.spines[s].set_visible(False)
for s in ("left", "bottom"): ax.spines[s].set_color("#bbbbbb")
ax.yaxis.grid(True, color="#eeeeee", zorder=0)
ax.set_title("Share of transfers and cash-outs that are fraud, by hour of day (blue = 12am–8am)",
             fontsize=8, color=INK, loc="left")
ax.text(23.4, 60, "Fraud stays at ~340 cases every hour;\ngenuine volume collapses at night",
        ha="right", va="top", fontsize=7, color=INK2)
fig.tight_layout(); fig.savefig(sys.argv[2])
