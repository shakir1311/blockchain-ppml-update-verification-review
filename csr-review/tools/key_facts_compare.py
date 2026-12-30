#!/usr/bin/env python3
"""Compares the two independent readings (O and B) of the key facts with each other and with the fact sheet, field by field, and lists every difference for a decision on the page.

  Agreed: readings O and B give the same value (and the sheet, where it holds the fact, does not contradict it).
  Open:   O and B differ, or both contradict the sheet. Open items go to csr-review/reading/keyfacts/OPEN.json.
Usage: python3 csr-review/tools/key_facts_compare.py [ID ...]      prints the counts per field and writes OPEN.json
"""
import collections, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import key_facts as K; R = K.R
SINGLE = ['domain', 'iot', 'arrangement', 'combiner', 'access', 'platform', 'consensus', 'clients', 'code']
norm = lambda s: ''.join(c for c in str(s).lower() if c.isalnum())


def sheet(i):
    """The facts of the sheet in the terms of the key facts."""
    a = json.loads((R.OUT / f'{i}.json').read_text())['answers']; T = lambda q, t: a[q]['tables'].get(t, [])
    H = [r for r in T('r1', 'Hidden') if r['method'] in K.METHOD and r['what'] in ('updates', 'raw data')]
    return {'methods': {r['method'] for r in H}, 'concealing': {r['method'] for r in H if r['hidden from the party that combines the updates'] == 'yes'}, 'roles': {r['job'] for r in T('r2', 'Its jobs')} & set(K.ROLE), 'checks': {r['kind'] for r in T('r4', 'Checks')} & set(R.CHECKS[:4]),
            'attacks_tested': {r['attack'] for r in T('r5', 'Attacks') if r['tested'] == 'yes'} - {'single point of failure'}}


def sets(f):
    """The list fields of a reading as sets of controlled terms."""
    return {'methods': {r['method'] for r in f['methods']}, 'concealing': {r['method'] for r in f['methods'] if r['concealed_from_combiner'] == 'yes'}, 'roles': {r['role'] for r in f['roles']}, 'checks': {r['kind'] for r in f['checks']}, 'attacks_tested': {r['attack'] for r in f['attacks_tested']}, 'on_chain': {r['item'] for r in f['on_chain']},
            'costs': {r['cost'] for r in f['costs']}, 'key_holder': {(r['method'], r['key_holder']) for r in f['methods'] if r['concealed_from_combiner'] == 'yes'}, 'data_sets': {norm(r['name'])[:12] for r in f['data_sets']}}


def compare(i):
    A, B = (json.loads((K.OUT / w / f'{i}.json').read_text())['facts'] for w in 'OB'); S = sheet(i); out = []; ok = collections.Counter()
    for k in SINGLE:
        c = 'largest' if k == 'clients' else 'value'; a, b = A[k][c], B[k][c]
        same = (norm(a) == norm(b) or k == 'consensus' and norm(a) and norm(b) and (norm(a) in norm(b) or norm(b) in norm(a)))
        if same: ok[k] += 1
        else: out.append({'id': i, 'field': k, 'item': '', 'A': A[k], 'B': B[k]})
    a, b = sets(A), sets(B)
    for k in a:
        for t in a[k] | b[k] | S.get(k, set()):
            v = [t in a[k], t in b[k]] + ([t in S[k]] if k in S else [])
            if k == 'data_sets': continue
            if all(v): ok[k] += 1
            else: out.append({'id': i, 'field': k, 'item': t if isinstance(t, str) else list(t), 'A': v[0], 'B': v[1], 'sheet': v[2] if len(v) > 2 else None})
    return out, ok


if __name__ == '__main__':
    ids = sys.argv[1:] or sorted({f.stem for f in (K.OUT / 'O').glob('*.json')} & {f.stem for f in (K.OUT / 'B').glob('*.json')}); O, C, D = [], collections.Counter(), collections.Counter()
    for i in ids:
        o, ok = compare(i); O += o; C += ok
        for x in o: D[x['field']] += 1
    if not sys.argv[1:]: (K.OUT / 'OPEN.json').write_text(json.dumps(O, ensure_ascii=False, indent=1))
    print(len(ids), 'designs'); [print(f'{k:16} agreed {C[k]:4}  open {D[k]:4}') for k in SINGLE + ['methods', 'concealing', 'key_holder', 'roles', 'on_chain', 'checks', 'attacks_tested', 'costs']]; print('open in all', len(O))
