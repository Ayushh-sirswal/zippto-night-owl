"""Run from the repo root: python analysis.py"""
import duckdb, numpy as np, pandas as pd, re
from scipy import stats
db=duckdb.connect()
db.execute(open('sql/01_clean.sql').read())
for q in re.split(r'(?=^-- Q\d)',open('sql/02_questions.sql').read(),flags=re.M):
    if q.strip(): print('\n'+q.split('\n')[0]); print(db.execute(q).df().to_string(index=False))
def show(t,q): print('\n##',t); print(db.execute(q).df().to_string(index=False))
show('funnel',"""SELECT (SELECT count(*) FROM raw) raw_rows,(SELECT count(*) FROM dedup) dedup,
(SELECT count(*) FROM dedup WHERE is_test) test,(SELECT count(*) FROM dedup WHERE status='CANCELLED' AND NOT is_test) cancelled,
(SELECT count(*) FROM dedup WHERE status='REFUNDED' AND NOT is_test) refund_rows,(SELECT count(*) FROM orders) delivered,
(SELECT count(*) FROM std WHERE is_test) raw_test,(SELECT count(*) FROM std WHERE status='REFUNDED') raw_refund,
(SELECT count(*) FROM std WHERE status='CANCELLED') raw_cancel,
(SELECT count(*) FROM raw WHERE city NOT IN ('Mumbai','Bengaluru','Gurugram','Hyderabad')) bad_city""")
show('band x city',"""SELECT band,city,count(*) n,round(avg(gmv),1) aov,round(avg(net_rev),2) net_rev,round(avg(rider_cost),2) rider,
7 pack,round(avg(store_cost),2) store,round(avg(cm),2) cm,round(sum(cm)) total FROM econ WHERE since_launch GROUP BY ALL ORDER BY 1,2""")
show('night build-up',"""SELECT night,round(avg(gmv),2) gmv,round(avg(discount),2) disc,round(avg(net_rev),2) net_rev,round(avg(fee),2) fee,round(avg(rider_cost),2) rider,
round(avg(store_cost),2) store,round(avg(cm),2) cm,round(avg(cm-refund),2) cm_full_refund,round(avg(cm-0.22*refund),2) cm_margin_refund,
round(sum(cm)) total, round(avg(cm+store_cost),2) cm_before_store FROM econ WHERE since_launch GROUP BY 1""")
show('night by group',"""SELECT grp,count(*) n,round(avg(gmv),2) aov,round(avg(fee),2) fee,round(avg(cm),2) cm,round(sum(cm)) total FROM econ WHERE night AND since_launch GROUP BY 1 ORDER BY 1""")
# ---- experiment: one row per assigned user (zeros included)
u=db.execute("""SELECT a.customer_id,a.experiment_group grp,c.city,c.signup_date,
 count(o.order_id) FILTER (since_launch AND night) n_night,
 count(o.order_id) FILTER (since_launch AND NOT night) n_day,
 count(o.order_id) FILTER (since_launch) n_all,
 count(o.order_id) FILTER (NOT since_launch) pre_n,
 coalesce(sum(cm) FILTER (since_launch),0) cm_all,
 coalesce(sum(cm) FILTER (since_launch AND night),0) cm_night,
 avg(gmv) FILTER (since_launch AND night) aov_night,
 avg(cm) FILTER (since_launch AND night) cm_per_night
 FROM assign a JOIN read_csv('raw/customers.csv',header=true) c USING(customer_id)
 LEFT JOIN econ o USING(customer_id) GROUP BY ALL""").df()
u['converted']=(u.n_night>0).astype(float)
T,C=u[u.grp=='free_delivery'],u[u.grp=='control']
print('\nSRM p',stats.chisquare([len(T),len(C)]).pvalue,len(T),len(C))
print('city balance p',stats.chi2_contingency(pd.crosstab(u.grp,u.city)).pvalue)
rows=[]
for m in ['pre_n','converted','n_night','aov_night','cm_per_night','cm_night','n_day','n_all','cm_all']:
    a,b=T[m].dropna(),C[m].dropna(); d=a.mean()-b.mean()
    se=np.sqrt(a.var()/len(a)+b.var()/len(b)); p=stats.ttest_ind(a,b,equal_var=False).pvalue
    rows.append((m,a.mean(),b.mean(),d,d-1.96*se,d+1.96*se,100*d/b.mean(),p))
res=pd.DataFrame(rows,columns='metric free control diff lo hi lift_pct p'.split()); print(res.to_string(index=False))
res.to_csv('data/experiment_results.csv',index=False)
w=db.execute("""SELECT week,a.experiment_group grp,o.customer_id,count(*) n FROM orders o JOIN assign a USING(customer_id)
 WHERE night AND since_launch GROUP BY ALL""").df()
m=w.pivot_table(index='customer_id',columns='week',values='n',fill_value=0).reindex(u.customer_id,fill_value=0)
g=u.grp.values=='free_delivery'; wk=[]
for k in m.columns:
    a,b=m[k].values[g],m[k].values[~g]; r=a.mean()/b.mean()
    se=np.sqrt(a.var()/len(a)/a.mean()**2+b.var()/len(b)/b.mean()**2)
    wk.append((str(k)[:10],a.mean(),b.mean(),100*(r-1),100*(r*np.exp(-1.96*se)-1),100*(r*np.exp(1.96*se)-1)))
wk=pd.DataFrame(wk,columns='week free control lift lo hi'.split()); print(wk.to_string(index=False)); wk.to_csv('data/experiment_weekly.csv',index=False)
# ---- bonus: daytime behaviour of night users (pre vs post), and 4-week forecast
u['night_user']=u.converted
print(u.groupby('night_user')[['pre_n','n_day']].mean())
s=db.execute("SELECT CAST(ts AS DATE) d,count(*) n FROM orders WHERE night AND since_launch GROUP BY 1 ORDER BY 1").df().set_index('d').n
print('\nweekly night orders',[int(s.iloc[i:i+7].sum()) for i in range(0,56,7)])
def fc(tr,h):  # last-4-week level x day-of-week index
    r=tr.iloc[-28:]; dow=r.groupby(pd.to_datetime(r.index).dayofweek).mean()/r.mean()
    idx=pd.date_range(pd.Timestamp(tr.index[-1])+pd.Timedelta(days=1),periods=h)
    return pd.Series(r.iloc[-14:].mean()*dow.reindex(idx.dayofweek).values,index=idx)
p=fc(s.iloc[:-14],14); mape=np.mean(np.abs(p.values/s.iloc[-14:].values-1))*100
f=fc(s,28); print('backtest MAPE',mape,'forecast weeks',[round(f.iloc[i:i+7].sum()) for i in range(0,28,7)])
f.round().rename('night_orders').rename_axis('date').to_csv('data/forecast.csv')
db.execute("""COPY (SELECT order_id,customer_id,store_id,city,ts,week,hr,band,night,since_launch,grp,gmv,refund,promised,mins,cm FROM econ) TO 'data/orders_clean.parquet' (FORMAT parquet, COMPRESSION zstd)""")
db.execute("COPY store_nights TO 'data/store_nights.parquet' (FORMAT parquet)")
# ---- decision inputs
show('city x group night CM',"""WITH f AS (SELECT city,sum(cost) cost FROM store_nights GROUP BY 1),
x AS (SELECT city,count(*) n,sum(net_rev-rider_cost-pack) pre,avg(net_rev-rider_cost-pack) unit,avg(net_rev-fee-rider_cost-pack) unit_nofee FROM econ WHERE night AND since_launch GROUP BY 1),
c AS (SELECT city,avg(net_rev-rider_cost-pack) unit25,count(*) n_ctl FROM econ WHERE night AND since_launch AND grp='control' GROUP BY 1)
SELECT city,n,round(n/(cost/2300),1) per_store_night,round(pre) before_store,cost,round(pre-cost) actual,
 round(unit25,2) unit_at_25,round(2300/unit25,1) breakeven_per_store_night,
 round(n_ctl*(SELECT count(*) FROM assign)*1.0/(SELECT count(*) FROM assign WHERE experiment_group='control')*unit25-cost) scenario_all_pay_25
FROM x JOIN f USING(city) JOIN c USING(city) ORDER BY actual""")
for a,b in [('2026-09-28','2026-10-19'),('2026-10-26','2026-11-16'),('2026-11-09','2026-11-16')]:
    x=m[[k for k in m.columns if a<=str(k)[:10]<=b]].sum(axis=1).values; t,c=x[g],x[~g]; d=t.mean()-c.mean(); se=np.sqrt(t.var()/len(t)+c.var()/len(c))
    print(f'lift weeks {a}..{b}: {100*d/c.mean():.1f}% CI {100*(d-1.96*se)/c.mean():.1f} to {100*(d+1.96*se)/c.mean():.1f}')
