#!/usr/bin/env python3
"""Designs without an IoT setting: lists the designs that the abstract screening excluded only because they name no IoT, edge or next-generation network setting, although they conceal the updates by cryptography or an enclave and check them.

  select     the same rule as the other candidates (combine_sets.py) apart from question 1; writes csr-review/screening/GENERAL-all.json and DOWNLOADS4-general.csv (copies already held are named)
  citations  citation counts of every candidate and every design read, from one source on one day (OpenAlex, by DOI, bibliographic data only); writes csr-review/screening/CITATIONS.csv
Citations per year (count divided by the years since publication, the current year counted as one) order designs of equal merit; they never include or exclude a design by themselves.
Usage: python3 csr-review/tools/general_designs.py select | citations
"""
import concurrent.futures as cf, csv, datetime, json, pathlib, re, sys, urllib.parse, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import combine_sets as C, screen4 as Q, merge_search as M
O = Q.OUT; ROOT = O.parent.parent; norm = lambda t: re.sub(r'[^a-z0-9]', '', (t or '').lower())


def select():
    G = [r for r in Q.L.rows(O / 'RESULT4-all.csv') if r['kind'] == 'design' and r['q1'] == 'no' and r['q2'] != 'no' and r['q3'] != 'no' and r['q4'] == 'yes' and any(m in r['mechanisms'] for m in C.CR) and 'checking the updates' in r['attacks']]
    pdfs = {norm(p.stem): p for d in ('corpus', 'design-evaluation/new-designs') for p in (ROOT / d).rglob('*.pdf')}
    held = lambda t: next((str(p.relative_to(ROOT)) for k, p in pdfs.items() if len(norm(t)) > 30 and norm(t)[:45] in k), '')
    rows = [{'id': r['id'], 'kind': r['kind'], 'recommend': 'GENERAL', 'held': held(r['title']), 'free': '', 'free_link': '', 'publisher_link': f'https://doi.org/{r["doi"]}' if r['doi'] else '', 'title': r['title'], 'year': r['year'], 'venue': r['venue']} for r in G]
    (O / 'GENERAL-all.json').write_text(json.dumps([r['id'] for r in G])); Q.L.write(O / 'DOWNLOADS4-general.csv', rows, list(rows[0])); print(len(G), 'general designs; held:', [(r['id'], r['held'][-70:]) for r in rows if r['held']])


def citations():
    import reading, check_sheets as CS      # reading sets the path to check_sheets
    ids = {}; res = {r['id']: r for r in Q.L.rows(O / 'RESULT4-all.csv')}
    for i in [*json.loads((O / 'CLOSEST-all.json').read_text()), *json.loads((O / 'GENERAL-all.json').read_text()), *json.loads((O / 'EXTRA-all.json').read_text()), *json.loads((O / 'OPEN-all.json').read_text()), *json.loads((O / 'OPEN2-all.json').read_text())]: ids[i] = (M.doi(res[i]['doi']), res[i]['year'], res[i]['title'])
    for i, x in CS.studies().items():
        if x['kind'] == 'primary': ids[i] = (M.doi(x.get('doi') or ''), str(x.get('year') or ''), x.get('title', ''))
    dois = sorted({d for d, _, _ in ids.values() if d})
    def ask(c):
        u = 'https://api.openalex.org/works?per-page=100&select=doi,cited_by_count,publication_year&filter=doi:' + urllib.parse.quote('|'.join(c), safe='|/:.()')
        for _ in range(3):
            try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'literature-review-script'}), timeout=20).read())['results']
            except Exception as e: err = e
        print('not answered:', err); return []
    with cf.ThreadPoolExecutor(4) as ex: W = {w['doi'].lower().replace('https://doi.org/', ''): w for r in ex.map(ask, [dois[i:i + 40] for i in range(0, len(dois), 40)]) for w in r if w.get('doi')}
    now = datetime.date.today(); out = []
    for i, (d, y, t) in ids.items():
        w = W.get(d, {}); y = y or str(w.get('publication_year') or ''); n = w.get('cited_by_count'); out.append({'id': i, 'year': y, 'citations': '' if n is None else n, 'per year': '' if n is None or not y else round(n / max(1, now.year - int(y) + 1), 1), 'source': f'OpenAlex, {now}', 'doi': d, 'title': t})
    Q.L.write(O / 'CITATIONS.csv', out, list(out[0])); print(len(out), 'papers; no count for', sum(r['citations'] == '' for r in out), [r['id'] for r in out if r['citations'] == ''])


if __name__ == '__main__': {'select': select, 'citations': citations}.get(''.join(sys.argv[1:]), lambda: sys.exit(__doc__))()
