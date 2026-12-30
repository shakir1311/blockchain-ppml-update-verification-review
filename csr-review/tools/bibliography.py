#!/usr/bin/env python3
"""Fetches the publication details of the designs recommended for inclusion (authors, venue, volume, issue, pages, year) from Crossref by DOI, for the fact sheets and the reference list.

Bibliographic data only; the request carries the DOI and a generic client name. Writes csr-review/screening/BIBLIOGRAPHY.json and fetches only what is not yet there.
Usage: python3 csr-review/tools/bibliography.py [ID …]      default: every design recommended for inclusion
"""
import concurrent.futures as cf, csv, html, json, pathlib, re, sys, time, urllib.parse, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent)); import reading as R
OUT = R.ROOT / 'csr-review/screening/BIBLIOGRAPHY.json'

CORRECT = {'C3746': {'year': 2021, 'volume': '18', 'issue': '5', 'pages': '2438-2455'},      # Crossref holds the early-access record only; the PDF and IEEE Xplore give the issue
           'n3102': {'year': 2026}, 'C0035': {'year': 2026}}      # volume 16 of Scientific Reports is the volume of 2026


def included():
    import fulltext_eligibility as F
    res = F.results(); return [s['id'] for s in (json.loads(f.read_text(encoding='utf-8')) for f in sorted(R.OUT.glob('*.json')) if f.name != 'AUTHOR-READING.json') if s['kind'] == 'design' and F.recommend(s, res)[0] == 'include']


def fetch(doi):
    for n in range(4):
        try:
            m = json.load(urllib.request.urlopen(urllib.request.Request('https://api.crossref.org/works/' + urllib.parse.quote(doi), headers={'User-Agent': 'bibliography-check/1.0'}), timeout=40))['message']; t = lambda x: html.unescape(re.sub(r'<[^>]+>', '', x or '')).strip()
            y = next((m[k]['date-parts'][0][0] for k in ('published-print', 'issued', 'published-online') if m.get(k, {}).get('date-parts', [[None]])[0][0]), None)
            return {'doi': doi, 'title': t((m.get('title') or [''])[0]), 'authors': [{'given': t(a.get('given')), 'family': t(a.get('family') or a.get('name'))} for a in m.get('author', [])], 'venue': t((m.get('container-title') or [''])[-1]), 'event': t((m.get('event') or {}).get('name')),
                    'volume': m.get('volume', ''), 'issue': m.get('issue', ''), 'pages': m.get('page') or m.get('article-number', ''), 'year': y, 'type': m.get('type', ''), 'publisher': t(m.get('publisher'))}
        except Exception as e:
            err = str(e); time.sleep(2 * (n + 1))
    return {'doi': doi, 'error': err}


if __name__ == '__main__':
    d = json.loads(OUT.read_text(encoding='utf-8')) if OUT.exists() else {}; v = {r['id']: r['doi'] for r in csv.DictReader(open(R.ROOT / 'csr-review/screening/VENUE-RANKS.csv', encoding='utf-8-sig'))}
    todo = [i for i in (sys.argv[1:] or included()) if i not in d or 'error' in d[i]]
    with cf.ThreadPoolExecutor(4) as x: d.update(zip(todo, x.map(lambda i: fetch(v[i]), todo)))
    for i, c in CORRECT.items():
        if i in d: d[i].update(c)
    OUT.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding='utf-8'); print(len(todo), 'fetched;', 'errors:', [i for i in todo if 'error' in d[i]], '; without authors:', [i for i in todo if not d[i].get('authors')])
