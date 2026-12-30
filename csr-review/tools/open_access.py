#!/usr/bin/env python3
"""Which wanted papers of a screening set are free to download: asks OpenAlex by DOI (bibliographic data only) and writes the links beside the list of held papers.

Reads RESULT4-<set>.csv (recommended include or full text; with --decided the author's decisions) and held papers; writes DOWNLOADS4-<set>.csv in
csr-review/screening/. Nothing is downloaded. Usage: python3 csr-review/tools/open_access.py [pool] [--designs] [--decided]
"""
import collections, concurrent.futures as cf, csv, json, pathlib, sys, urllib.parse, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import ledger_rescreen as L
name = next((a for a in sys.argv[1:] if not a.startswith('--')), 'pool'); R = L.rows(L.OUT / f'RESULT4-{name}.csv')
if '--decided' in sys.argv: ok = {r['id'] for r in L.rows(L.OUT / f'AUTHOR-DECISIONS-{name}.csv') if r['decision'] != 'EXCLUDE'}; want = [r for r in R if r['id'] in ok]
else: want = [r for r in R if r['recommend'] != 'EXCLUDE']
if '--designs' in sys.argv: want = [r for r in want if r['kind'] == 'design']
held = {}
for f in list(L.ROOT.glob('search-ppml/CORPUS-INDEX-*.csv')) + list(L.ROOT.glob('corpus/**/INDEX.csv')):
    for r in L.rows(f): held.update({k.lower().strip(): r.get('pdf') or r.get('folder') or '' for k in (r.get('doi'), L.norm(r.get('title'))) if k})
dois = sorted({r['doi'].lower().strip() for r in want if r['doi']}); chunks = [dois[i:i + 40] for i in range(0, len(dois), 40)]
def ask(c):
    u = 'https://api.openalex.org/works?per-page=100&select=doi,open_access,best_oa_location&filter=doi:' + urllib.parse.quote('|'.join(c), safe='|/:.()')
    for _ in range(3):
        try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'literature-review-script'}), timeout=40).read())['results']
        except Exception as e: err = e
    print('not answered', err); return []
with cf.ThreadPoolExecutor(4) as ex: oa = {w['doi'].lower().replace('https://doi.org/', ''): w for x in ex.map(ask, chunks) for w in x if w.get('doi')}
out = []
for r in want:
    d = r['doi'].lower().strip(); w = oa.get(d, {}); b = w.get('best_oa_location') or {}; h = held.get(d) or held.get(L.norm(r['title'])) or ''
    out.append({'id': r['id'], 'kind': r['kind'], 'recommend': r['recommend'], 'held': h, 'free': 'yes' if (w.get('open_access') or {}).get('is_oa') else 'no' if w else 'unknown', 'free_link': b.get('pdf_url') or b.get('landing_page_url') or '', 'publisher_link': f'https://doi.org/{r["doi"]}' if r['doi'] else '', 'title': r['title'], 'year': r['year'], 'venue': r['venue']})
L.write(L.OUT / f'DOWNLOADS4-{name}.csv', out, list(out[0]))
for (k, a), g in sorted(collections.Counter((x['kind'], x['recommend']) for x in out).items()):
    s = [x for x in out if (x['kind'], x['recommend']) == (k, a)]; print(k, a, g, '| held', sum(bool(x['held']) for x in s), '| free', sum(x['free'] == 'yes' and not x['held'] for x in s), '| through Abertay', sum(x['free'] != 'yes' and not x['held'] for x in s))
pub = collections.Counter(x['publisher_link'].split('/')[3] for x in out if x['free'] != 'yes' and x['publisher_link']); print('publishers of the rest (DOI prefix)', pub.most_common(6))
