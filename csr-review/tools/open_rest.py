#!/usr/bin/env python3
"""The designs that the abstract screening left open and that fulltext_to_assess.py passed over, because their abstracts name none of five techniques (found by the second referee read): the rank of their venues and the copies already held.

Noise or pseudonyms as the only protection settle criterion 2 with a no; every other open design in a high-ranked venue is read in full. Writes csr-review/screening/OPEN-REST.csv; the ranks of the papers read earlier (VENUE-RANKS.csv) are not changed.
Usage: python3 csr-review/tools/open_rest.py"""
import collections, csv, json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import venue_rank as V, merge_search as M
O, ROOT = V.O, V.ROOT; CR = ('homomorphic encryption', 'secret sharing or SMPC', 'secure aggregation or masking', 'trusted execution environment', 'zero-knowledge proofs'); norm = lambda t: re.sub(r'[^a-z0-9]', '', (t or '').lower())


def named(a):
    m = {x.strip() for x in a['mechanisms'].split(';') if x.strip()}
    return 'five techniques named' if m & set(CR) else 'other encryption' if any('encryption' in x for x in m) else 'noise or pseudonyms only' if m and m <= {'differential privacy', 'anonymity or pseudonyms'} else 'other mechanism' if m else 'privacy claimed, no method'


if __name__ == '__main__':
    A = V.rows(O / 'RESULT4-all.csv'); VR = {x['id'] for x in V.rows(O / 'VENUE-RANKS.csv')}; read = {p.stem for p in (O.parent / 'reading').glob('*.json')}; aside = set(json.loads((O.parent / 'papers/SET-ASIDE.json').read_text()))
    L = [a for a in A if a['recommend'] != 'EXCLUDE' and a['id'] not in read | VR | aside]; P = {a['id']: (M.doi(a['doi']), a['venue'], a['year'], a['title'], named(a)) for a in L if named(a) != 'noise or pseudonyms only'}
    V.papers = lambda: P; V.fetch(); J, T, K = V.lists(); CRD = json.loads(V.CR.read_text()); R = {a['id']: a for a in L}
    pdfs = {norm(p.stem): p for d in ('corpus', 'design-evaluation', 'supervisorcorpus', 'csr-review/papers') for p in (ROOT / d).rglob('*.pdf')}; held = lambda t: next((str(p.relative_to(ROOT)) for k, p in pdfs.items() if len(norm(t)) > 30 and norm(t)[:45] in k), ''); out = []
    for i, p in P.items(): kind, g, src = V.grade(p, J, T, K, CRD); c = CRD.get(p[0], {}); out.append({'id': i, 'named': p[4], 'kind': kind, 'rank': g, 'high': 'yes' if g in V.HIGH[kind] else 'no', 'attacks': R[i]['attacks'], 'recommend': R[i]['recommend'], 'mechanisms': R[i]['mechanisms'], 'held': held(p[3]), 'venue': p[1] or ' / '.join(c.get('container', [])), 'event': c.get('event', ''), 'publisher': c.get('publisher', ''), 'year': p[2], 'doi': p[0], 'cited': R[i].get('cited', ''), 'title': p[3]})
    with open(O / 'OPEN-REST.csv', 'w', encoding='utf-8-sig', newline='') as f: w = csv.DictWriter(f, out[0].keys()); w.writeheader(); w.writerows(out)
    C = collections.Counter; H = [r for r in out if r['high'] == 'yes']; print(len(L), 'left open;', len(out), 'not settled;', len(H), 'in a high-ranked venue', dict(C(r['named'] for r in H)), '| naming an attack or a check', sum(bool(r['attacks']) for r in H), '| naming a check', sum('checking the updates' in r['attacks'] for r in H), '| held', sum(bool(r['held']) for r in H)); print(C(r['publisher'][:40] for r in H).most_common(12))
