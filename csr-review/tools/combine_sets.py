#!/usr/bin/env python3
"""Joins the records screened (the pool and the new search) into one set, `all`, designs only, and lists the candidates for full-text assessment.

Candidate: not excluded, conceals data or updates by cryptography or an enclave, and checks the updates (both as answered from the title, abstract and keywords; the full text confirms).
Records that share a DOI or a title are kept once; titles that are nearly the same are printed for a look. The author's saved decisions of the pool are carried over unchanged.

Writes csr-review/screening/{ALL.csv, RESULT4-all.csv, CLOSEST-all.json, AUTHOR-DECISIONS-all.csv, AUTHOR-DECISIONS-all-LOG.jsonl}.   Usage: python3 csr-review/tools/combine_sets.py
"""
import collections, csv, difflib, json, pathlib, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import screen4 as Q, search_strings as S, merge_search as M
O = Q.OUT; CR = ('homomorphic encryption', 'secret sharing or SMPC', 'secure aggregation or masking', 'trusted execution environment', 'zero-knowledge proofs')
core = lambda r: r['recommend'] != 'EXCLUDE' and any(m in r['mechanisms'] for m in CR) and 'checking the updates' in r['attacks']


def main():
    rec, res, seen = [], [], set()
    for n in ('pool', 'new'):
        full = {r['id']: r for r in Q.L.rows(O / f'{n.upper()}.csv')}
        for r in Q.L.rows(O / f'RESULT4-{n}.csv'):
            k = {x for x in (M.doi(r['doi']), S.norm(r['title'])) if x}
            if r['kind'] == 'survey' or k & seen: continue
            seen |= k; rec.append(full[r['id']]); res.append(r)
    C = [r for r in res if core(r)]; Q.L.write(O / 'ALL.csv', rec, list(rec[0])); Q.L.write(O / 'RESULT4-all.csv', res, Q.COLS); (O / 'CLOSEST-all.json').write_text(json.dumps([r['id'] for r in C]))
    for a in ('.csv', '-LOG.jsonl'):
        t = O / f'AUTHOR-DECISIONS-all{a}'
        if not t.exists(): shutil.copy(O / f'AUTHOR-DECISIONS-pool{a}', t)
    print(len(res), 'designs', dict(collections.Counter(r['recommend'] for r in res)), '| candidates for full-text assessment', len(C), dict(collections.Counter(r['recommend'] for r in C)))
    T = [(r['id'], S.norm(r['title'])) for r in C]
    for i, (a, t) in enumerate(T):
        for b, u in T[i + 1:]:
            if difflib.SequenceMatcher(None, t, u).ratio() > .82: print('  near the same:', a, b, '|', t[:90], '|', u[:90])


if __name__ == '__main__': main()
