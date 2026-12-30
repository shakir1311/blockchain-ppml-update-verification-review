#!/usr/bin/env python3
"""The numbers, groups, tables and citations of the CSR paper, computed from the settled facts (reading/keyfacts/FINAL) and the records of the selection. Nothing is typed by hand.

Imported by figures.py and make_paper.py; run alone it prints every number.  Usage: scripts/.venv/bin/python csr-review/paper/data.py
"""
import collections, csv, html, json, pathlib, re, sys
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[1]; CSR = ROOT / 'csr-review'; sys.path.insert(0, str(CSR / 'tools'))
import key_facts as K  # noqa: E402
import fulltext_eligibility as F, venue_rank as V  # noqa: E402
R = K.R; C = collections.Counter; NS = K.NS
IDS = (ROOT / 'scratch/2026-12-29-csr-paper/ids.txt').read_text().split() if not (HERE / 'INCLUDED.txt').exists() else (HERE / 'INCLUDED.txt').read_text().split()
FACT = {i: json.loads((K.OUT / 'FINAL' / f'{i}.json').read_text())['facts'] for i in IDS if (K.OUT / 'FINAL' / f'{i}.json').exists()}
# Attacks: the double reading by categories that do not overlap (attacks.py); it replaces the attack rows of the first reading.
ATK = {'poisoning': 'poisoning', 'backdoor': 'backdoor', 'inference or inversion': 'privacy attack (inference, inversion)', 'Sybil or unauthorised participants': 'fake or malicious participants', 'free riding': 'free riding', 'collusion': 'collusion', 'dishonest aggregator': 'dishonest server', 'tampering with updates or records': 'tampering with records', 'denial of service': 'denial of service', 'other': 'other'}
ATT_DEC = json.loads((R.OUT / 'attacks/DECISIONS.json').read_text())      # decisions after the check, each with its reason and page
for i, f in FACT.items():
    r_ = json.loads((R.OUT / 'attacks/FINAL' / f'{i}.json').read_text())['facts']['rows']
    for r in r_: [r.update(claimed=x['claimed'], evaluated=x['evaluated'], page=r['page'] or x['page']) for x in ATT_DEC if (x['id'], x['attack']) == (i, r['attack'])]
    f['attacks_claimed'] = [{**r, 'attack': ATK[r['attack']]} for r in r_ if r['claimed'] == 'yes']; f['attacks_tested'] = [{**r, 'attack': ATK[r['attack']], 'attackers': r['adversaries']} for r in r_ if r['evaluated'] == 'yes']
# Setting, blockchain, roles, stored items and verification apart from the content: the double reading by definitions that do not overlap (settings.py), with the decisions on the values that changed (settings/DECISIONS.json).
SET = {i: json.loads((R.OUT / 'settings/FINAL' / f'{i}.json').read_text())['facts'] for i in FACT}; SETD = json.loads((R.OUT / 'settings/DECISIONS.json').read_text()); SETDEC = {(d['category'], d['id']): d['value'] for d in SETD}; SETROW = {(d['category'], d['id']): {k: d[k] for k in ('how', 'who', 'what', 'page')} for d in SETD if 'how' in d}; SETROW.update({(d['category'], d['id']): {'page': d['page'], 'quote': d['quote'], 'detail': d['reason'].split(': ', 1)[-1]} for d in SETD if 'quote' in d and 'how' not in d})      # decisions with a quotation (apply_fable.py): their page and reason replace those of the reading that had said no
for i, f in FACT.items():
    n_ = SET[i]
    for k in ('domain', 'iot', 'arrangement', 'combiner', 'access', 'platform', 'code'):
        v_ = SETDEC.get((k, i), f[k]['value'])
        if v_ != f[k]['value']: f[k] = {**f[k], 'detail': '', **n_[k], 'value': v_}
    f['clients'] = {**f['clients'], 'largest': SETDEC.get(('clients', i), f['clients']['largest'])}
    for kind, field, name in (('role', 'roles', 'role'), ('item', 'on_chain', 'item'), ('verification', 'checks', 'kind')):
        for r in n_['verification' if kind == 'verification' else field]:
            had = [x for x in f[field] if x[name] == r[name]]; v_ = SETDEC.get((f'{kind}: {r[name]}', i), 'yes' if had else 'no')
            if v_ == 'yes' and not had: f[field] = f[field] + [{**{k: x for k, x in r.items() if k != 'value'}, **SETROW.get((f'{kind}: {r[name]}', i), {}), **({'update_stays_concealed': 'does not apply'} if kind == 'verification' else {})}]
            if v_ == 'no' and had: f[field] = [x for x in f[field] if x[name] != r[name]]
# The role "combines the updates" follows from the party that combines them, so that figure, table and supplement count alike.
for i, f in FACT.items(): c_ = f['combiner']; f['roles'] = [r for r in f['roles'] if r['role'] != 'combines the updates'] + ([{'role': 'combines the updates', 'page': c_['page'], 'quote': c_['quote']}] if c_['value'] in ('smart contract or all blockchain nodes', 'elected leader, miner or committee of the blockchain') else [])
BIB = json.loads((CSR / 'screening/BIBLIOGRAPHY.json').read_text())
GROUPS = [('he', 'homomorphic encryption', 'Homomorphic encryption'), ('mask', 'masking or secure aggregation', 'Masking and secure aggregation'), ('share', 'secret sharing or SMPC', 'Secret sharing and multi-party computation'), ('tee', 'trusted execution environment', 'Trusted execution environments'), ('other', 'other encryption', 'Other encryption'), ('comb', None, 'Combined techniques')]
CONCEAL = [g[1] for g in GROUPS[:5]] + ['zero-knowledge proof']


# Who could read an update, and what each technique acts on: the settled double readings of who_can_read.py and technique_object.py.
_ld = lambda p: json.loads(p.read_text())
KEYS = {i: _ld(R.OUT / 'keys/FINAL' / f'{i}.json')['facts'] for i in FACT}; OVERALL = {i: k['overall']['value'] for i, k in KEYS.items()}
DEC = _ld(R.OUT / 'keyfacts/DECISIONS.json')      # decisions on single values after the sentence check, each with its reason and page
for d in DEC:
    if d['field'] == 'overall reader': OVERALL[d['id']] = d['value']
    if d['field'] == 'scheme': KEYS[d['id']]['techniques'][0].update(scheme=d['value'])
    if d['field'] == 'technique': [t.update(technique=d['value']) for t in KEYS[d['id']]['techniques'] if t['technique'] == d['from']]
FAM = {'homomorphic encryption': 'homomorphic encryption', 'masking': 'masking or secure aggregation', 'secure aggregation, protocol not specified': 'masking or secure aggregation', 'secret sharing': 'secret sharing or SMPC', 'multi-party computation, protocol not specified': 'secret sharing or SMPC', 'trusted execution environment': 'trusted execution environment', 'functional encryption': 'other encryption', 'other encryption': 'other encryption'}
OBJ = {}
for i in FACT:
    p = R.OUT / 'objects/FINAL' / f'{i}.json'
    if p.exists(): OBJ[i] = {{'masking': 'masking or secure aggregation', 'secret sharing or multi-party computation': 'secret sharing or SMPC'}.get(r['technique'], r['technique']) for r in _ld(p)['facts']['rows'] if r['acts_on'].startswith('the update')}
for d in DEC:
    if d['field'] == 'object' and d['id'] in OBJ: OBJ[d['id']] = {d['value']}
if '2677' in OBJ: OBJ['2677'] = {'secret sharing or SMPC', 'other encryption'}
def techniques(i):
    """The techniques that act on the update itself: [(family, technique, scheme)]."""
    T = [(FAM[t['technique']], t['technique'], t['scheme']) for t in KEYS[i]['techniques']]; keep = OBJ.get(i) or {f for f, _, _ in T}; T = [t for t in T if t[0] in keep]
    return T + [(m['method'], m['method'], m['scheme']) for m in FACT[i]['methods'] if m['method'] in keep - {t[0] for t in T} and m['concealed_from_combiner'] == 'yes']
for i, f in FACT.items(): f['id'] = i
for d in DEC:
    if d['field'] == 'no differential privacy': FACT[d['id']]['methods'] = [m for m in FACT[d['id']]['methods'] if m['method'] != 'differential privacy']      # the procedure makes the noise sum to zero, so it is a mask (fact check csr-v4-fable1, apply_fable.py)


def concealing(f): return {t[0] for t in techniques(f['id'])}


# How the content of the updates is examined (examination.py), and the evidence of each design (evidence.py).
EXAM = {i: _ld(R.OUT / 'exam/FINAL' / f'{i}.json')['facts'] for i in FACT}; EVID = {i: _ld(p)['facts'] for i in FACT if (p := R.OUT / 'evidence/FINAL' / f'{i}.json').exists()}
for (k_, i), v_ in SETDEC.items():
    if k_ == 'consensus' and EVID[i]['consensus']['value'] != v_: EVID[i]['consensus'] = {**EVID[i]['consensus'], 'value': v_, 'name': ''}
    if k_ == 'confidentiality_basis': EVID[i]['confidentiality'] = {**EVID[i]['confidentiality'], 'value': v_}
COMP = 'correct computation of the training'
FORM = [('the protected update itself', 'Protected update'), ('a proof about the concealed update', 'Proof'), ('the update inside an enclave', 'Enclave'), ('a projection, hash, sign or selected part of the update', 'Reduced version'), ('a copy of the update with noise', 'Copy with noise'), ('sums of several updates', 'Group sums'), ('the readable update', 'Readable update'), ('the update before its concealment, at the participant', 'Before concealment'), ('information other than the update', 'Other information'), ('not explained', 'Not explained')]
CONC = [f for f, _ in FORM[:4]]
for t in EXAM['C0908']['tests'][:1]: EXAM['C0908']['tests'].append({**t, 'test': 'accuracy or loss of the model'})      # one proof attests a training step and the accuracy on a validation subset (p. 8)
for d in DEC:
    if d['field'] == 'add test': EXAM[d['id']]['tests'].append({**EXAM[d['id']]['tests'][0], 'test': d['value']})      # a test that the explanation of the same record names (record_fix_3570.py)
for d in DEC:
    if d['field'] == 'form': [t.update(form=d['value']) for t in EXAM[d['id']]['tests'] if t['form'] == d['from']]
    if d['field'] == 'distribution' and d['id'] in EVID: [r.update(distribution=d['value']) for r in EVID[d['id']]['poisoning']]
for d in DEC:
    if d['field'] == 'description': [t.update(description=d['value'], missing_step=d['missing']) for t in EXAM[d['id']]['tests'] if t['test'] != COMP]
    if d['field'] == 'no examination': EXAM[d['id']]['tests'] = [t for t in EXAM[d['id']]['tests'] if t['test'] == COMP]
def content(i): return [t for t in EXAM[i]['tests'] if t['test'] != COMP]
def whole(t): return t['description'] == 'complete' and t['in_procedure'] == 'yes'
CLASS = [('A', 'Update remains concealed, completely described'), ('B', 'Update remains concealed, described in part'), ('N', 'Noise-perturbed copy'), ('S', 'Sums of several updates'), ('O', 'Conflict avoided'), ('E', 'Not explained'), ('F', 'No examination')]
def exam_class(i):
    """One class for each design: the best of its tests of the content."""
    k = {('A' if whole(t) else 'B') if t['form'] in CONC else 'N' if 'noise' in t['form'] else 'S' if 'sums' in t['form'] else 'E' if t['form'] == 'not explained' else 'O' for t in content(i)}; return next((c for c, _ in CLASS if c in k), 'F')
XCLASS = {i: exam_class(i) for i in FACT}
def group(f):
    m = concealing(f)
    if len(m) > 1: return 'comb'
    return next((k for k, n, _ in GROUPS if n in m), 'other')


GROUP = {i: group(f) for i, f in FACT.items()}; MEMBERS = {k: [i for i in FACT if GROUP[i] == k] for k, _, _ in GROUPS}
def having(test): return [i for i, f in FACT.items() if test(f)]
def kinds(f): return {c['kind'] for c in f['checks']}
def attacks(f): return {a['attack'] for a in f['attacks_tested']}
def year(i): return BIB[i]['year']
INITIALS = re.compile(r'^[A-Z]\.?([ .]*[A-Z]\.?)*$')
def surname(a):
    """The name by which an author is cited; where the record holds only initials as the family name, the given name."""
    f = html.unescape(a.get('family') or a.get('name') or '').strip(); return a['given'].strip() if INITIALS.match(f) and a.get('given') else f
def cite_name(i, B=None):
    A = (B or BIB)[i].get('authors') or (B or BIB)[i].get('author') or []; n = [surname(a) for a in A]
    return n[0] if len(n) == 1 else f'{n[0]} and {n[1]}' if len(n) == 2 else f'{n[0]} et al.'


if __name__ == '__main__':
    print(len(FACT), 'of', len(IDS), 'settled'); print({k: len(v) for k, v in MEMBERS.items()}); f = FACT.values()
    for k in ('domain', 'iot', 'arrangement', 'combiner', 'access', 'platform'): print(k, C(x[k]['value'] for x in f).most_common())
    print('concealing', C(m for x in f for m in concealing(x)).most_common()); print('none', [i for i in FACT if not concealing(FACT[i])]); print('kinds', C(m for x in f for m in kinds(x)).most_common()); print('no check', [i for i in FACT if not kinds(FACT[i])])
    print('attacks', C(m for x in f for m in attacks(x)).most_common(), 'none', sum(not attacks(x) for x in f)); print('costs', C(m for x in f for m in {c['cost'] for c in x['costs']}).most_common(), 'none', sum(not x['costs'] for x in f)); print('years', sorted(C(year(i) for i in FACT if i in BIB).items())); print('no bibliography', [i for i in FACT if i not in BIB])
