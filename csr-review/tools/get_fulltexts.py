#!/usr/bin/env python3
"""Obtains and files the full texts of the candidates: open-access published versions by their link, the others from the download folder after they were saved in the browser.

  list            the state of every candidate, written to csr-review/papers/FULLTEXTS.csv (route: held, open access, IEEE, other publisher)
  free            downloads the published versions that are open access (preprints and repository copies are never used) and files them
  file            looks at PDFs saved in ~/Downloads, and files each under the candidate whose title stands on its first two pages; IEEE zip files are opened too
  add ID PDF URL  files one PDF fetched from the journal's own page, if it carries the title
  verify          checks again that every filed PDF carries its title
Every PDF is filed as csr-review/papers/<id>/<id>.pdf with PROVENANCE.json (source, date, SHA-256). A file whose first pages do not carry the title is not filed.
A candidate whose full text cannot be used is named with its reason in csr-review/papers/SET-ASIDE.json.
Usage: python3 csr-review/tools/get_fulltexts.py list | free | file | add ID PDF URL | verify
"""
import collections, concurrent.futures as cf, csv, datetime, difflib, hashlib, json, pathlib, re, shutil, subprocess, sys, tempfile, zipfile
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import screen4 as Q, search_strings as S, merge_search as M
OUT = S.ROOT / 'csr-review/papers'; DL = pathlib.Path('~/Downloads'); SINCE = datetime.datetime(2026, 12, 27, 16, 30).timestamp()
PREPRINT = re.compile(r'arxiv|researchsquare|ssrn|repository|depositonce|dr\.ntu|_reference\.pdf|doaj\.org', re.I); flat = lambda t: re.sub(r'[^a-z0-9]', '', (t or '').lower())


def candidates():
    core = [i for n in ('CLOSEST', 'GENERAL', 'EXTRA', 'OPEN', 'OPEN2', 'OPEN3') for i in json.loads((Q.OUT / f'{n}-all.json').read_text())]; D = {r['id']: r for n in ('all', 'general', 'open', 'open2', 'open3') for r in Q.L.rows(Q.OUT / f'DOWNLOADS4-{n}.csv')}; return [D[i] for i in core]


def aside(): f = OUT / 'SET-ASIDE.json'; return json.loads(f.read_text()) if f.exists() else {}


def have(i): return (OUT / i / f'{i}.pdf').exists()


def route(r):
    d = M.doi(r['publisher_link'])
    return 'held' if r['held'] else 'IEEE' if d.startswith(('10.1109', '10.23919')) else 'open access' if r['free'] == 'yes' and r['free_link'] and not PREPRINT.search(r['free_link']) else 'other publisher'


def first_pages(pdf):
    """Letters and digits of the first two pages."""
    try: return flat(subprocess.run(['pdftotext', '-l', '2', '-q', str(pdf), '-'], capture_output=True, text=True, timeout=60).stdout)[:9000]
    except subprocess.TimeoutExpired: return ''


def likeness(t, title):
    """How well the title matches a run of the text t: 1 for exact, else the best likeness of a window of the same length, if at least 0.93."""
    k = flat(re.sub(r'\[.*?\]', '', title.split('; [')[0])); best = 0
    if not k or not t: return 0
    if k in t: return 1
    for i in range(0, max(1, len(t) - len(k)), 6):
        w = t[i:i + len(k)]
        if len(set(k[j:j + 4] for j in range(0, len(k) - 4, 4)) & set(w[j:j + 4] for j in range(len(w) - 3))) * 4 > .6 * len(k): best = max(best, difflib.SequenceMatcher(None, k, w, False).ratio())
    return best if best >= .93 else 0


def title_on(pdf, title): return likeness(first_pages(pdf), title)


def verify():
    for r in candidates():
        if have(r['id']):
            m = title_on(OUT / r['id'] / f"{r['id']}.pdf", r['title'])
            if m < 1: print('exact title not found', r['id'], round(m, 2), r['title'][:100], '|', json.loads((OUT / r['id'] / 'PROVENANCE.json').read_text())['source'][:90])


def put(pdf, r, source):
    d = OUT / r['id']; d.mkdir(exist_ok=True); shutil.copy(pdf, d / f"{r['id']}.pdf")
    (d / 'PROVENANCE.json').write_text(json.dumps({'id': r['id'], 'title': r['title'], 'year': r['year'], 'venue': r['venue'], 'doi': M.doi(r['publisher_link']), 'source': source, 'filed': datetime.datetime.now().isoformat(timespec='seconds'), 'sha256': hashlib.sha256(pathlib.Path(pdf).read_bytes()).hexdigest()}, indent=1, ensure_ascii=False))


def listing():
    A = aside(); L = [{'id': r['id'], 'route': 'set aside: ' + A[r['id']]['reason'] if r['id'] in A else route(r), 'filed': 'yes' if have(r['id']) else '', 'held': r['held'], 'doi': M.doi(r['publisher_link']), 'year': r['year'], 'venue': r['venue'], 'title': r['title'], 'free_link': r['free_link']} for r in candidates()]
    Q.L.write(OUT / 'FULLTEXTS.csv', L, list(L[0])); C = collections.Counter((x['route'], x['filed'] or ('' if x['id'] in A else 'to get')) for x in L); print(len(L), 'candidates'); [print(' ', *k, v) for k, v in sorted(C.items())]; return L


def free():
    def one(r):
        with tempfile.TemporaryDirectory(dir=S.ROOT / 'csr-review/papers') as t:
            f = pathlib.Path(t) / 'x.pdf'; subprocess.run(['curl', '-sL', '-m', '60', '-A', 'Mozilla/5.0 (Macintosh) literature-review-script', '-o', str(f), r['free_link']])
            if not f.exists() or f.read_bytes()[:5] != b'%PDF-': return r['id'], 'no PDF returned', r['free_link']
            if not title_on(f, r['title']): return r['id'], 'title not on the first pages', r['free_link']
            put(f, r, r['free_link']); return r['id'], 'filed', ''
    todo = [r for r in candidates() if route(r) == 'open access' and not have(r['id'])]
    for r in candidates():      # the copies already held are placed beside the others
        if route(r) == 'held' and not have(r['id']):
            p = S.ROOT / r['held']; print(r['id'], 'held copy', 'filed' if p.exists() and title_on(p, r['title']) and not put(p, r, 'held: ' + r['held']) else 'NOT filed: ' + r['held'][:90])
    with cf.ThreadPoolExecutor(4) as ex: [print(*x) for x in ex.map(one, todo)]


def add(i, pdf, url):
    r = next(r for r in candidates() if r['id'] == i); m = title_on(pdf, r['title']); print(i, 'title', round(m, 2), 'filed' if m and not put(pdf, r, url) else 'NOT filed')


def matches(a):
    p, todo = a; t = first_pages(p); L = [(1, i) for i, k in todo if likeness(t, k) == 1] or [(m, i) for i, k in todo if (m := likeness(t, k))]; top = max((m for m, _ in L), default=0)
    return str(p), [i for m, i in L if m == top], len(t)


def file():
    """Files already handled are remembered in csr-review/papers/SEEN.json by name, size and time, so that a run reads only what is new."""
    seen_f = OUT / 'SEEN.json'; seen = json.loads(seen_f.read_text()) if seen_f.exists() else {}; key = lambda p: f'{p.name}|{p.stat().st_size}|{int(p.stat().st_mtime)}'
    new = [p for p in [*DL.glob('*.pdf'), *DL.glob('*.zip')] if p.stat().st_mtime > SINCE and key(p) not in seen]; by = {r['id']: r for r in candidates() if not have(r['id'])}
    with tempfile.TemporaryDirectory(dir=OUT) as t:
        for z in [p for p in new if p.suffix == '.zip']:
            with zipfile.ZipFile(z) as Z: [Z.extract(n, pathlib.Path(t) / z.stem) for n in Z.namelist() if n.lower().endswith('.pdf')]
        P = [p for p in new if p.suffix == '.pdf'] + sorted(pathlib.Path(t).rglob('*.pdf')); todo = [(i, r['title']) for i, r in by.items()]
        with cf.ProcessPoolExecutor(10) as ex: R = list(ex.map(matches, [(p, todo) for p in P]))
        for p, ids, n in R:
            p = pathlib.Path(p); ids = [i for i in ids if i in by]
            if len(ids) == 1: put(p, by.pop(ids[0]), 'saved in the browser: ' + p.name); print('filed', ids[0], p.name[:80])
            elif ids: print('SEVERAL titles fit', p.name[:80], ids)
            else: print('no open candidate fits', p.name[:90], '' if n else '(no text on the first pages)')
    for p in new: seen[key(p)] = datetime.datetime.now().isoformat(timespec='seconds')
    seen_f.write_text(json.dumps(seen, indent=1))


if __name__ == '__main__' and sys.argv[1:2] == ['add'] and len(sys.argv) == 5: add(*sys.argv[2:])
elif __name__ == '__main__': {'list': listing, 'free': free, 'file': file, 'verify': verify}.get(''.join(sys.argv[1:]), lambda: sys.exit(__doc__))(); sys.argv[1:] != ['list'] and listing()
