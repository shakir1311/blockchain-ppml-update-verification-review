#!/usr/bin/env python3
"""Lists the designs whose abstracts do not settle criterion 2 or 3 (criteria version 12), so that the full text must be read before they are excluded.

Group 1: the abstract names a concealment method and an attack on the learning, but no check of the updates. Group 2: it names a concealment method and leaves open whether anything is checked or attacked.
Group 3: it names a check of the updates and claims privacy without naming a method. A record whose abstract settles a criterion with a no is not listed, nor one whose full text was already sought.
Writes csr-review/screening/{FULLTEXT-TO-ASSESS.csv, OPEN-all.json (group 1), DOWNLOADS4-open.csv (group 1, with the copies already held)}.   Usage: python3 csr-review/tools/fulltext_to_assess.py
"""
import collections, json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import combine_sets as C, screen4 as Q
O = Q.OUT; ROOT = O.parent.parent; norm = lambda t: re.sub(r'[^a-z0-9]', '', (t or '').lower())


def main():
    seen = {i for n in ('CLOSEST', 'GENERAL', 'EXTRA') for i in json.loads((O / f'{n}-all.json').read_text())}; out = []
    for r in Q.L.rows(O / 'RESULT4-all.csv'):
        if r['kind'] != 'design' or r['id'] in seen or 'no' in (r['q2'], r['q3']): continue
        hid = any(m in r['mechanisms'] for m in C.CR); chk = 'checking the updates' in r['attacks']
        g = 1 if hid and r['q4'] == 'yes' and not chk else 2 if hid and r['q4'] in ('unsure', '') else 3 if not hid and chk and r['q2'] == 'unsure' else 0
        if g: out.append({'group': g, **{k: r[k] for k in ('id', 'title', 'year', 'venue', 'doi', 'cited', 'q1', 'q2', 'q3', 'q4', 'mechanisms', 'attacks')}})
    out.sort(key=lambda r: (r['group'], r['id'])); Q.L.write(O / 'FULLTEXT-TO-ASSESS.csv', out, list(out[0])); G = [r for r in out if r['group'] == 1]
    pdfs = {norm(p.stem): p for d in ('corpus', 'design-evaluation', 'supervisorcorpus') for p in (ROOT / d).rglob('*.pdf')}
    held = lambda t: next((str(p.relative_to(ROOT)) for k, p in pdfs.items() if len(norm(t)) > 30 and norm(t)[:45] in k), '')
    D = [{'id': r['id'], 'kind': 'design', 'recommend': 'OPEN', 'held': held(r['title']), 'free': '', 'free_link': '', 'publisher_link': f'https://doi.org/{r["doi"]}' if r['doi'] else '', 'title': r['title'], 'year': r['year'], 'venue': r['venue']} for r in G]
    (O / 'OPEN-all.json').write_text(json.dumps([r['id'] for r in G])); Q.L.write(O / 'DOWNLOADS4-open.csv', D, list(D[0]))
    print(dict(collections.Counter(r['group'] for r in out)), '| held:', [(r['id'], r['held'][-80:]) for r in D if r['held']])


if __name__ == '__main__': main()
