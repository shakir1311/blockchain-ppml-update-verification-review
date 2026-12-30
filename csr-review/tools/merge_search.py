#!/usr/bin/env python3
"""Merges the exports of the CSR search into one list of unique records, and separates the records never screened before from those already held.

Reads every CSV of csr-review/search/exports/{scopus,ieee,wos}/. Records are matched by DOI, else by title. A record is tested against the search string (search_strings.py, version G), because
IEEE Xplore also matches text outside the title, abstract and keywords. Compared with: the search, the search S-ZK, the pool screened and the 75 studies of V131.

Writes csr-review/search/RECORDS.csv (all unique records, with `held`), csr-review/screening/NEW.csv (records to screen, columns of POOL.csv) and csr-review/search/COUNTS.json.
Usage: python3 csr-review/tools/merge_search.py
"""
import collections, csv, json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import search_strings as S
ROOT = S.ROOT; OUT = S.OUT; doi = lambda d: re.sub(r'^https?://(dx\.)?doi\.org/', '', (d or '').strip().lower())
NOT_PAPER = re.compile(r'^(editorial|guest editorial|preface|erratum|corrigendum|correction( to)?\b|retract|withdrawn|foreword|proceedings of|keynote|\d+(st|nd|rd|th) .*(conference|workshop|symposium).*\d{4}$)', re.I)
SURVEY = re.compile(r'\b(survey|review|overview|tutorial|sok|taxonomy|state[- ]of[- ]the[- ]art|roadmap|systematic|bibliometric)\b', re.I)


def read(p, src):
    R = S.rows(p) if src != 'wos' else list(csv.DictReader(open(p, encoding='utf-8-sig'), delimiter='\t', quoting=csv.QUOTE_NONE))
    for r in R:
        g = lambda *k: next((r[x].strip() for x in k if r.get(x)), '')
        yield {'title': g('Title', 'Document Title', 'TI'), 'year': g('Year', 'Publication Year', 'PY') or g('EA')[-4:], 'venue': g('Source title', 'Publication Title', 'SO'), 'doi': doi(g('DOI', 'DI')), 'cited': g('Cited by', 'Article Citation Count', 'TC') or '0',
               'keywords': '; '.join(x for x in (g('Author Keywords', 'DE'), g('Index Keywords', 'IEEE Terms', 'ID')) if x), 'abstract': re.sub(r'^\[No abstract available\]$', '', g('Abstract', 'AB')), 'type': g('Document Type', 'Document Identifier', 'DT'), 'source': src}


def held():
    out = collections.defaultdict(set)
    for name, p in (('search', 'search-ppml/MERGED-RECORDS-2026-10-04.csv'), ('search S-ZK', 'search-ppml/evidence/szk-search/SZK-RECORDS-2026-10-12.csv'), ('pool screened', 'csr-review/screening/POOL.csv'), ('V131', 'search-ppml/FINAL-STUDIES-2026-10-05.csv')):
        for r in S.rows(ROOT / p):
            for k in (doi(r.get('doi')), S.norm(r['title'])):
                if k: out[k].add(name)
    return out


def main():
    C = collections.OrderedDict(); U = {}; by = {}
    for src in ('scopus', 'ieee', 'wos'):
        R = [r for p in sorted((OUT / 'exports' / src).glob('*.*')) for r in read(p, src)]; C[f'{src}: exported'] = len(R); dup = 0
        for r in R:
            k = next((by[x] for x in (r['doi'], S.norm(r['title'])) if x and x in by), None)
            if k is None: k = len(U); U[k] = r
            else: dup += 1; o = U[k]; o['source'] = '; '.join(sorted(set(o['source'].split('; ')) | {src})); [o.__setitem__(f, o[f] or r[f]) for f in ('abstract', 'doi', 'keywords')]
            for x in (r['doi'], S.norm(r['title'])):
                if x: by[x] = k
        C[f'{src}: duplicates'] = dup
    H = held(); C['unique records'] = len(U); keep = []
    for r in U.values():
        r['held'] = '; '.join(sorted(H.get(r['doi'], set()) | H.get(S.norm(r['title']), set()))); t = ' '.join((r['title'], r['abstract'], r['keywords'])); r['set_aside'] = 'not a paper' if NOT_PAPER.search(r['title']) else 'outside the string' if r['source'] == 'ieee' and not S.ok(t, 'A or D') else ''
        r['kind'] = 'survey' if SURVEY.search(r['title']) or r['type'] == 'Review' else 'design'
        if not r['set_aside']: keep.append(r)
    C['set aside: not a paper'] = sum(r['set_aside'] == 'not a paper' for r in U.values()); C['set aside: IEEE Xplore records that do not match the string in title, abstract or keywords'] = sum(r['set_aside'] == 'outside the string' for r in U.values())
    C['to screen'] = len(keep); C['  already held'] = sum(bool(r['held']) for r in keep); C['  already in the pool screened'] = sum('pool' in r['held'] for r in keep); new = [r for r in keep if 'pool' not in r['held'] and 'V131' not in r['held']]
    C['  not in that pool'] = len(new); C['    of these held from October, not in the pool'] = sum(bool(r['held']) for r in new); C['    of these never seen before'] = sum(not r['held'] for r in new); C['    of these surveys by title or type (related work)'] = sum(r['kind'] == 'survey' for r in new); C['    designs to screen'] = sum(r['kind'] == 'design' for r in new)
    F = ['title', 'year', 'venue', 'doi', 'cited', 'type', 'source', 'held', 'set_aside', 'kind', 'keywords', 'abstract']
    with open(OUT / 'RECORDS.csv', 'w', newline='', encoding='utf-8-sig') as f: w = csv.DictWriter(f, F, extrasaction='ignore'); w.writeheader(); w.writerows(U.values())
    np = ROOT / 'csr-review/screening/NEW.csv'; old = S.rows(np) if np.exists() else []; ID = {}
    for r in old: ID.update({x: r['id'] for x in (doi(r['doi']), S.norm(r['title'])) if x})
    n = max([int(r['id'][1:]) for r in old], default=0); C['records already in NEW.csv'] = len(old)
    with open(np, 'w', newline='', encoding='utf-8-sig') as f:
        w = csv.DictWriter(f, ['id', 'title', 'year', 'venue', 'doi', 'cited', 'keywords', 'abstract', 'stratum', 'known'], extrasaction='ignore'); w.writeheader(); done = set()
        for r in new:
            i = ID.get(r['doi']) or ID.get(S.norm(r['title']))
            if r['kind'] != 'design' or i in done: continue
            if not i: n += 1; i = f'C{n:04d}'
            done.add(i); w.writerow({**r, 'id': i, 'stratum': 'held, not screened again' if r['held'] else 'new', 'known': ''})
    lost = {r['id'] for r in old} - done; C['ids of NEW.csv no longer present'] = len(lost); C['added to NEW.csv'] = len(done) - len(old) + len(lost)
    (OUT / 'COUNTS.json').write_text(json.dumps(C, indent=1)); [print(f'{v:6d}  {k}') for k, v in C.items()]; print('no abstract:', sum(not r['abstract'] for r in new)); print('years', dict(sorted(collections.Counter(r['year'] for r in new).items())))


if __name__ == '__main__': main()
