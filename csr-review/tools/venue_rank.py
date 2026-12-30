#!/usr/bin/env python3
"""The rank of the venue of every paper: a journal by its best quartile in SCImago (SJR 2025, or 2024 where the title is not in the 2025 list), a conference by its rank in ICORE 2026.

  fetch   the publication details of every paper read, missing or open at the abstract stage (Crossref, by DOI, bibliographic data only); writes csr-review/screening/VENUES-CROSSREF.json
  rank    writes csr-review/screening/VENUE-RANKS.csv and prints the counts; a venue in neither list is "not ranked"
Sources on file: search/quality/scimagojr-2025.csv and -2024.csv; Docs/data/ICORE2026-conference-rankings-2026-11-27.csv.
Usage: python3 csr-review/tools/venue_rank.py fetch | rank
"""
import collections, concurrent.futures as cf, csv, json, pathlib, re, sys, time, urllib.parse, urllib.request
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import get_fulltexts as G, merge_search as M
O = G.Q.OUT; ROOT = O.parent.parent; CR = O / 'VENUES-CROSSREF.json'
rows = lambda p: list(csv.DictReader(open(p, encoding='utf-8-sig')))
words = lambda t: re.sub(r'[^a-z0-9]+', ' ', (t or '').lower().replace('&amp;', '&').replace('&', ' and ')).split()
GENERIC = set('ieee acm the a an of on and in for to with international conference conf annual symposium proceedings proceeding workshop workshops national european world asia pacific joint its their applications '.split())


def papers():
    """Every paper concerned: id -> (doi, venue in the export, year, title, state)."""
    out = {}; C = {r['id']: r for r in rows(O / 'CITATIONS.csv')}; F = {r['id']: r for r in G.candidates()}
    for r in rows(O.parent / 'reading/RECOMMENDATIONS.csv'):
        f = F.get(r['id'], {}); out[r['id']] = (M.doi(f.get('publisher_link') or '') or C.get(r['id'], {}).get('doi', ''), f.get('venue', ''), f.get('year') or C.get(r['id'], {}).get('year', ''), r['title'], f"{r['recommendation']}, {'clear' if r['sure'] == 'yes' else 'look closely'}")
    for i, f in F.items():
        if i not in out and i not in G.aside(): out[i] = (M.doi(f['publisher_link'] or ''), f['venue'], f['year'], f['title'], 'missing')
    for r in rows(O / 'FULLTEXT-TO-ASSESS.csv'):
        if r['id'] not in out and r['group'] != '1': out[r['id']] = (M.doi(r['doi']), r['venue'], r['year'], r['title'], f"abstract open, group {r['group']}")
    A = {r['id']: r for r in rows(O / 'OPEN-REST.csv')}; L = json.loads((O / 'OPEN-REST-60.json').read_text())
    for i in set(json.loads((O / 'OPEN3-all.json').read_text())) - set(L): out.pop(i, None)      # excluded on title and abstract; no full text sought
    for i in L:      # the papers whose full text was sought after the second reading of the open abstracts
        r = A[i]; out[i] = (M.doi(r['doi']), r.get('venue', ''), r.get('year', ''), r['title'], 'abstract open, full text sought')
    return out


def fetch():
    P = papers(); D = sorted({p[0] for p in P.values() if p[0]}); have = json.loads(CR.read_text()) if CR.exists() else {}; D = [d for d in D if d not in have]
    def ask(c):
        u = 'https://api.crossref.org/works?rows=100&select=DOI,container-title,ISSN,type,event,publisher&filter=' + ','.join('doi:' + urllib.parse.quote(d, safe='/.()') for d in c)
        for wait in (1, 3, 6):          # one request at a time: Crossref refuses parallel ones
            time.sleep(wait)
            try: return json.loads(urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'literature-review-script'}), timeout=40).read())['message']['items']
            except Exception as e: err = e
        print('not answered:', err, c[0]); return []
    with cf.ThreadPoolExecutor(1) as ex:
        for L in ex.map(ask, [D[i:i + 40] for i in range(0, len(D), 40)]):
            for w in L: have[w['DOI'].lower()] = {'type': w.get('type'), 'container': w.get('container-title') or [], 'issn': w.get('ISSN') or [], 'event': (w.get('event') or {}).get('name', ''), 'publisher': w.get('publisher', '')}
    CR.write_text(json.dumps(have, indent=0)); print(len(P), 'papers;', len(have), 'found; without details:', len([1 for p in P.values() if p[0] not in have]))


def lists():
    J = {}; T = {}
    for y in ('2024', '2025'):       # 2025 is read last and stands where a title is in both
        for r in csv.DictReader(open(ROOT / f'search/quality/scimagojr-{y}.csv', encoding='utf-8-sig'), delimiter=';'):
            x = (r['SJR Best Quartile'], r['Type'], r['Title'], y); T[' '.join(words(r['Title']))] = x
            for s in re.findall(r'[\dX]{8}', r['Issn']): J[s] = x
    K = [(r[1], r[2], r[4]) for r in csv.reader(open(ROOT / 'Docs/data/ICORE2026-conference-rankings-2026-11-27.csv', encoding='utf-8-sig')) if len(r) > 4]
    return J, T, K


def conference(texts, K):
    """The ICORE entry whose acronym stands in the name of the event together with at least half of its title words, or whose title words are exactly those of the event. A workshop does not take the rank of its conference."""
    stem = lambda w: w[:-1] if w.endswith('s') and len(w) > 4 else w; core = lambda t: {stem(w) for w in words(re.sub(r'\(.*?\)', ' ', t or '')) if w not in GENERIC and len(w) > 2 and not re.fullmatch(r"\d+(st|nd|rd|th)?|x[ivx]+|first|second|third|fourth|fifth|sixth|seventh|eighth", w)}
    order = lambda t: [stem(w) for w in words(re.sub(r'\(.*?\)', ' ', t or '')) if stem(w) in core(t)]      # Pattern Recognition and Computer Vision is not Computer Vision and Pattern Recognition
    own = {re.sub(r"[\W_]*(19|20)?\d{2}.*$", '', x).upper() for x in re.findall(r"(?<!\w)[A-Za-z][\w']*(?:[-\s]?(?:19|20)\d{2}[\w-]*)?", ' ; '.join(x or '' for x in texts)) if sum(c.isupper() for c in x) > 1} | {re.sub(r'\W', '', x).upper() for x in re.findall(r'\(([^)]{2,20})\)', ' ; '.join(x or '' for x in texts))}; own -= {'IEEE', 'ACM', 'IFIP', 'USENIX', 'INTERNATIONAL', ''}
    best = None
    for t in texts:
        if re.search(r'workshop', t or '', re.I): return None
        W = core(t)
        for title, acr, rank in K:
            k = core(title)
            if not k: continue
            share = len(k & W) / len(k); same = k == W and len(k) > 1 and (not own or acr.upper() in own) and order(title) == order(t); named = bool(acr) and len(acr) > 1 and acr.upper() in own and share >= .5
            if (same or named) and (best is None or (same, share) > best[0]): best = ((same, share), title, acr, rank)
    return best and best[1:]


def grade(p, J, T, K, CRD):
    d, venue, *_ = p; c = CRD.get(d, {}); names = [venue, *c.get('container', []), c.get('event', '')]
    series = re.compile(r'lecture notes|communications in computer|studies in|advances in intelligent|procedia|ceur|proceedings|conference|symposium|workshop|congress|proceeding series', re.I)
    j = next((J[s.replace('-', '')] for s in c.get('issn', []) if s.replace('-', '') in J), None) or next((T[' '.join(words(n))] for n in names if ' '.join(words(n)) in T), None)
    proc = c.get('type') in ('proceedings-article', 'book-chapter') or any(series.search(n or '') for n in names) or bool(j and j[1] != 'journal')
    if not proc and j: return 'journal', j[0] if j[0] in ('Q1', 'Q2', 'Q3', 'Q4') else 'not ranked', f'{j[2]} (SJR {j[3]})'
    if proc:
        k = conference(names, K); return 'conference', (k[2] if k and k[2] in ('A*', 'A', 'B', 'C') else 'not ranked'), f'{k[0]} [{k[1]}] {k[2]} (ICORE 2026)' if k else ''
    return 'journal', 'not ranked', ''


HIGH = {'journal': {'Q1'}, 'conference': {'A*', 'A', 'B'}}      # criterion 6 of the criteria, version 13


def venue(i, cache={}):
    """(meets criterion 6, the rank in words) for one paper; None where its venue has not been looked up."""
    if not cache: cache.update({r['id']: r for r in rows(O / 'VENUE-RANKS.csv')})
    r = cache.get(i)
    if not r: return None, 'the rank of the venue has not been looked up'
    name = r['event'] if r['kind'] == 'conference' and r['event'] else r['venue']; lst = 'SCImago quartile' if r['kind'] == 'journal' else 'ICORE rank'
    return r['rank'] in HIGH[r['kind']], f"{name}: " + (f"in neither ranking list" if r['rank'] == 'not ranked' else f"{lst} {r['rank']}")


def rank():
    P = papers(); J, T, K = lists(); CRD = json.loads(CR.read_text()); out = []
    for i, p in P.items():
        kind, g, src = grade(p, J, T, K, CRD); c = CRD.get(p[0], {}); out.append({'id': i, 'state': p[4], 'kind': kind, 'rank': g, 'matched': src, 'venue': p[1] or ' / '.join(c.get('container', [])), 'event': c.get('event', ''), 'publisher': c.get('publisher', ''), 'year': p[2], 'doi': p[0], 'title': p[3]})
    with open(O / 'VENUE-RANKS.csv', 'w', encoding='utf-8-sig', newline='') as f: w = csv.DictWriter(f, out[0].keys()); w.writeheader(); w.writerows(out)
    for s in sorted({r['state'] for r in out}): print(s, len([1 for r in out if r['state'] == s]), dict(collections.Counter(f"{r['kind']} {r['rank']}" for r in out if r['state'] == s).most_common()))


if __name__ == '__main__': {'fetch': fetch, 'rank': rank}.get(''.join(sys.argv[1:]), lambda: sys.exit(__doc__))()
