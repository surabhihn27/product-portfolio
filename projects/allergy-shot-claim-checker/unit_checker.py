"""95165 unit guard prototype. Synthetic patients only; payer rules from public policies (verify before use)."""
import random, datetime as dt
from collections import Counter, defaultdict
random.seed(11)
TODAY = dt.date(2026, 12, 23)
# payer: (rule type, limit, window days, unit definition note)
RULES = {
 'Medicare':          dict(daily=30, per_vial=10, cap=None, window=None),
 'Anthem (BCBS)':     dict(daily=None, per_vial=None, cap=150, window=365, maint_cap=120),
 'Premera':           dict(daily=150, per_vial=None, cap=250, window=365),
 'Texas Medicaid':    dict(daily=None, per_vial=None, cap=160, window=365),
 'BCBS Texas':        dict(daily=None, per_vial=None, cap=60, window=61),
 'UnitedHealthcare':  dict(daily=None, per_vial=None, cap=None, window=None, docs=True),
}
payers = list(RULES); weights = [0.25, 0.2, 0.1, 0.1, 0.15, 0.2]
patients = []
for i in range(320):
    p = dict(id=f'PT{1000+i}', payer=random.choices(payers, weights)[0],
             phase=random.choices(['build-up', 'maintenance'], [0.35, 0.65])[0])
    # units already billed in current window
    p['billed'] = random.randint(20, 150) if p['phase']=='maintenance' else random.randint(40, 200)
    if p['payer']=='BCBS Texas': p['billed'] = random.randint(10, 50)  # window is 2 months
    # next mix: units planned for the claim about to go out
    p['next_units'] = random.choice([10, 10, 20, 20, 30, 40])
    p['vials'] = max(1, p['next_units']//10)
    p['mix_log'] = random.random() > 0.12   # mixing log and signed order on file
    patients.append(p)
flags = []
for p in patients:
    r = RULES[p['payer']]; reasons = []
    if r.get('daily') and p['next_units'] > r['daily']: reasons.append('Over daily limit (MUE)')
    if r.get('per_vial') and p['next_units'] > r['per_vial']*p['vials']: reasons.append('Over 10 units per vial (Medicare cc rule)')
    cap = r.get('cap')
    if p['payer']=='Anthem (BCBS)' and p['phase']=='maintenance': cap = r['maint_cap']
    if cap and p['billed'] + p['next_units'] > cap: reasons.append('Would exceed period cap')
    if (r.get('docs') or True) and not p['mix_log']: reasons.append('Missing mixing log / signed order')
    if reasons: flags.append((p, reasons))
by_reason = Counter(r for _, rs in flags for r in rs)
by_payer = Counter(p['payer'] for p, _ in flags)
units_at_risk = sum(p['next_units'] for p, _ in flags)
print(f'Patients on shots: {len(patients)} | Claims flagged before submission: {len(flags)} ({len(flags)/len(patients):.0%}) | Units at risk: {units_at_risk}')
for k, v in by_reason.most_common(): print(f'  {k}: {v}')
print('By payer:', dict(by_payer.most_common()))
ex = [f for f in flags if 'Would exceed period cap' in f[1]][:1] + [f for f in flags if 'Missing' in f[1][0]][:1]
for p, rs in ex: print('Example:', p['id'], p['payer'], p['phase'], f"billed {p['billed']} + next {p['next_units']}", rs)
