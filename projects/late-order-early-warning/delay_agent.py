"""Prototype: morning at-risk order report (synthetic data only)."""
import random, datetime as dt
from collections import Counter, defaultdict
random.seed(7)
TODAY = dt.date(2026, 12, 18)
hubs = {'Bengaluru': 'Metro', 'Chennai': 'Metro', 'Guwahati': 'Tier 2'}
orders = []
for i in range(420):
    city_tier = random.choices(['Metro', 'Tier 2', 'Tier 3+'], [0.45, 0.30, 0.25])[0]
    o = dict(id=f'MM{40100+i}', hub=random.choice(list(hubs)), tier=city_tier,
             promised=TODAY + dt.timedelta(days=random.choice([0, 1, 1, 2, 3])),
             rx_pending_h=random.choice([0]*9 + [random.randint(1, 30)]),
             stock=random.choices(['in', 'supplier', 'out'], [0.85, 0.1, 0.05])[0],
             cold=random.random() < 0.18,
             last_scan_h=random.choice([random.randint(0, 10)]*8 + [random.randint(11, 40)]*2))
    orders.append(o)
RULES = [
 ('Prescription not verified', 'Pharmacist team', lambda o: o['rx_pending_h'] > 4),
 ('Out of stock, due within 1 day', 'Procurement', lambda o: o['stock'] == 'out' and (o['promised'] - TODAY).days <= 1),
 ('Waiting on supplier, due today', 'Procurement', lambda o: o['stock'] == 'supplier' and o['promised'] == TODAY),
 ('Cold-chain parcel, no scan in 12h', 'Hub ops', lambda o: o['cold'] and o['last_scan_h'] > 12),
 ('Tier 3+ pincode promised next-day', 'Logistics', lambda o: o['tier'] == 'Tier 3+' and (o['promised'] - TODAY).days <= 1 and o['last_scan_h'] > 10),
]
flags = defaultdict(list)
for o in orders:
    for name, owner, rule in RULES:
        if rule(o):
            flags[o['id']].append((name, owner)); break
by_reason = Counter(v[0][0] for v in flags.values())
by_owner = Counter(v[0][1] for v in flags.values())
print(f'Orders open: {len(orders)} | At risk of missing promised date: {len(flags)} ({len(flags)/len(orders):.0%})')
for r, c in by_reason.most_common(): print(f'  {r}: {c}')
print('By owner:', dict(by_owner))
cold = [oid for oid, v in flags.items() if 'Cold' in v[0][0]]
print('Cold-chain at risk:', len(cold))
