import duckdb, json, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
con=duckdb.connect('al.duckdb',read_only=True)
G=['High-income countries','Upper-middle-income countries','Lower-middle-income countries','Low-income countries']
share={'High-income countries':.15,'Upper-middle-income countries':.28,'Lower-middle-income countries':.53,'Low-income countries':.04}
rows=con.execute(f"select location, max(total_deaths) td, max(population) pop from owid where date='2021-12-31' and location in {tuple(G)} group by 1").fetchall()
d={r[0]:r for r in rows}; out=[]
wpop=con.execute("select max(population) from owid where location='World'").fetchone()[0]
for g in G:
    _,td,pop=d[g]; ex=share[g]*14.9e6
    out.append(dict(group=g.replace(' countries',''),pop_share=pop/wpop,confirmed_100k=1e5*td/pop,excess_100k=1e5*ex/pop,ratio=ex/td,confirmed=td,excess=ex,pop=pop))
for o in out: print({k:(round(v,3) if isinstance(v,float) else v) for k,v in o.items()})
json.dump(out,open('work_rates.json','w'))
lab=['High income','Upper-middle income','Lower-middle income','Low income']
BLUE,GRAY,INK,INK2="#257de0","#b9b9b9","#191919","#666666"
fig,ax=plt.subplots(figsize=(7.2,2.3),dpi=200); x=range(4); w=0.36
b1=ax.bar([i-w/2-0.01 for i in x],[o['confirmed_100k'] for o in out],w,color=GRAY,label='Confirmed COVID-19 deaths',zorder=2)
b2=ax.bar([i+w/2+0.01 for i in x],[o['excess_100k'] for o in out],w,color=BLUE,label='WHO estimated excess deaths',zorder=2)
for bars in (b1,b2):
    for b in bars: ax.text(b.get_x()+b.get_width()/2,b.get_height()+4,f"{b.get_height():.0f}",ha='center',fontsize=7,color=INK)
for i,o in enumerate(out): ax.text(i,-30,f"excess = {o['ratio']:.1f}× confirmed",ha='center',fontsize=6.5,color=INK2,va='top')
ax.set_xticks(list(x)); ax.set_xticklabels(lab,fontsize=7.5,color=INK); ax.set_ylim(0,265)
ax.tick_params(axis='y',labelsize=7,colors=INK2); ax.tick_params(axis='x',length=0,pad=2)
ax.set_ylabel('Deaths per 100,000 people',fontsize=7,color=INK2)
for s in ('top','right'): ax.spines[s].set_visible(False)
for s in ('left','bottom'): ax.spines[s].set_color('#bbbbbb')
ax.yaxis.grid(True,color='#eeeeee',zorder=0)
ax.legend(fontsize=7,frameon=False,loc='upper right')
ax.set_title('Deaths per 100,000 people, 2020–21, by World Bank income group (not age-standardised)',fontsize=8,color=INK,loc='left')
fig.tight_layout(); fig.subplots_adjust(bottom=0.2); fig.savefig('rates.png')
