#!/usr/bin/env python3
"""Builds the CSR paper from parts/*.md: resolves counts, names, citations and cross-references, and writes the text (build/paper.md), the LaTeX version in Elsevier's class with its PDF, and the Word version.

Markup: {{path}} a count in words up to nine, {{#path}} in digits; {{au:ID}} the authors of a study, {{su:key}} of a survey or source, {{sy:key}} its year; [@id; @id] citations; [@sec:x], [@fig:x], [@tab:x] references; ":::table key" and ":::figure key" displays.
Usage: scripts/.venv/bin/python csr-review/paper/make_paper.py [--check] [--name NAME]      --check resolves and checks the text without rendering"""
import html, json, pathlib, re, subprocess, sys
sys.dont_write_bytecode = True
import data as D, stats as ST, displays as DP
HERE, B = D.HERE, D.HERE / 'build'; WORDS = 'no one two three four five six seven eight nine'.split()
SRC = {**json.loads((HERE / 'sources-crossref.json').read_text()), **json.loads((HERE / 'surveys-crossref.json').read_text())}; MANUAL = json.loads((HERE / 'sources-manual.json').read_text()); ALIAS = {'mckeen2013': 'costan-sgx'}
FIG = json.loads((HERE / 'figures.json').read_text()); ARCHIVE = json.loads((HERE / 'archive.json').read_text())      # DOI and repository of the deposited data and scripts
sub = lambda a, b, s: s.replace(a, b)


def numbers():
    s = dict(ST.stats()); f = s['flow']; f['db'] = f['scopus'] + f['ieee'] + f['wos']; f['excluded'] = sum(f['reasons'].values()); s['roles'] = dict(s['roles']); s['on_chain'] = dict(s['on_chain']); s['domains'] = dict(s['domains']); s['claimed'] = {a: c for a, c, _ in s['attacks']}; s['tested'] = {a: t for a, _, t in s['attacks']}
    s['lim'] = {a: l for a, l, _ in s['limits']}; s['fut'] = {a: w for a, _, w in s['limits']}; s['qa'] = {f'q{k + 1}': dict(zip(('yes', 'partly', 'no', 'na'), v)) for k, (_, v) in enumerate(s['quality'])}; extra = HERE / 'extra.py'
    if extra.exists(): ns = {'D': D, 'ST': ST, 's': s}; exec(extra.read_text(), ns); s['x'] = ns['x']; s['_pick'] = ns['pick']; s['_sets'] = ns['SETS']
    return s


def lookup(N, path):
    v = N
    for k in path.split('.'): v = v[k] if k in v else v[int(k)] if k.isdigit() and int(k) in v else (_ for _ in ()).throw(KeyError(path))
    return v
FIXED = json.loads((HERE / 'reference-corrections.json').read_text())      # details that Crossref holds incompletely, each checked at the publication
def rec(k): r = D.BIB.get(k) or MANUAL.get(k) or SRC.get(ALIAS.get(k, k)); return {**r, **FIXED[k]} if r and k in FIXED else r
def auth(r): return r.get('authors') or r.get('author') or []
def yr(r): return r.get('year') or r['issued']['date-parts'][0][0]
NAME = {'sameera2024': 'Sameera et al.'}      # the record gives the initials of the family as the family name
def au(k):
    if k in NAME: return NAME[k]
    r = rec(k); n = [D.surname(a) for a in auth(r)]; return n[0] if len(n) == 1 else f'{n[0]} and {n[1]}' if len(n) == 2 else f'{n[0]} et al.'


def resolve(t, N, bad):
    def num(m):
        p = m.group(1)
        try:
            if p.startswith(('au:', 'su:')): return au(p[3:])
            if p.startswith('sy:'): return str(yr(rec(p[3:])))
            if p in ARCHIVE: return ARCHIVE[p]
            if p.endswith('|cap'): p = p[:-4]; v = len(N['_pick'](p[1:])) if p.startswith('=') else lookup(N, p); return (WORDS + 'ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty'.split())[v].capitalize() if v < 21 else str(v)
            if '|none' in p: v = lookup(N, p.split('|')[0]); return 'None' if v == 0 else WORDS[v].capitalize() if v < 10 else str(v)
            v = len(N['_pick'](p.lstrip('#')[1:])) if p.lstrip('#').startswith('=') else lookup(N, p.lstrip('#'))
            return f'{v:,}' if p.startswith('#') or not isinstance(v, int) or v > 9 else WORDS[v]
        except Exception as e: bad.append(f'token {p}: {type(e).__name__} {e}'); return '??'
    def listed(m):
        try: v = sorted(N['_pick'](m.group(1)), key=lambda i: (D.year(i), D.cite_name(i))); return '[' + '; '.join('@' + i for i in v) + ']' if v else bad.append(f'empty set {m.group(1)}') or ''
        except Exception as e: bad.append(f'set {m.group(1)}: {e}'); return ''
    return re.sub(r'\{\{([^}]+)\}\}', num, re.sub(r'\[@=([^\]]+)\]', listed, t))


def initials(g): return ' '.join('-'.join(x[0] + '.' for x in w.split('-') if x) for w in (g or '').replace('.', ' ').split())
def reference(k):
    """One reference in the numbered style of the journal (authors, title, journal volume (year) pages, DOI)."""
    r = rec(k)
    if 'text' in r: return r['text']
    A = ', '.join((f'{a["given"]} {a["family"]}' if D.INITIALS.match((a.get('family') or '').strip()) and a.get('given') else f'{initials(a.get("given"))} {D.surname(a)}').strip() for a in auth(r)); c = lambda x: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', x or ''))).strip()
    ti = c(r['title'] if isinstance(r['title'], str) else r['title'][0]).rstrip('.'); st = r.get('subtitle') or []; ti += (': ' + c(st[0])) if st and c(st[0]).lower() not in ti.lower() else ''; v = c(r.get('venue') or (r.get('container-title') or [''])[0] or r.get('event') or r.get('publisher')); vol, iss, pg, y = r.get('volume'), r.get('issue'), (r.get('pages') or r.get('page') or r.get('article-number') or ''), yr(r); doi = r.get('doi') or r.get('DOI'); pg = re.sub(r'\s*-\s*', '–', pg)
    j = r.get('type') == 'journal-article'; s = f'{A}, {ti}, ' + (f'{v}{" " + str(vol) if vol else ""}{f" ({iss})" if iss and vol else ""} ({y}){" " + pg if pg else ""}' if j else f'in: {v}, {y}{", pp. " + pg if "–" in pg else ", p. " + pg if pg else ""}')
    return f'{s}. https://doi.org/{doi}.'


CITE = re.compile(r'\[(@[^\]]+)\]'); SEC = re.compile(r'^(#+) (.+?) \{#(sec:[\w-]+)\}\s*$', re.M)
def load():
    """The parts in order, with counts and names resolved; returns text blocks, numbers of the displays, sections and references."""
    N, bad = numbers(), []; T = DP.tables(); raw = '\n\n'.join(p.read_text() for p in sorted((HERE / 'parts').glob('*.md'))); front, raw = raw.split('\n<<<BODY>>>\n', 1) if '<<<BODY>>>' in raw else ('', raw); txt = resolve(raw, N, bad); front = resolve(front, N, bad)
    for t in T.values(): t['caption'] = resolve(t['caption'], N, bad); t['note'] = resolve(t.get('note', ''), N, bad); t['rows'] = [[resolve(c, N, bad) for c in r] for r in t['rows']]
    F = {k: {**v, 'caption': resolve(v['caption'], N, bad)} for k, v in FIG.items()}; lab, cnt, app = {}, [0, 0, 0], 0; out = []
    for m in SEC.finditer(txt):
        d = len(m.group(1)); a = 'Appendix' in m.group(2) or app
        if d == 1 and m.group(2).startswith('Appendix'): app += 1; cnt = [0, 0, 0]; lab[m.group(3)] = f'Appendix {chr(64 + app)}'; continue
        cnt[d - 1] += 1; cnt[d:] = [0] * (3 - d); lab[m.group(3)] = '.'.join([chr(64 + app)] * bool(app) + [str(c) for c in (cnt[1:d] if app else cnt[:d])])
    shows = re.findall(r'^:::(table|figure) (\S+)', txt, re.M); nt = nf = 0
    for kind, k in shows:
        if kind == 'table': nt += 1; lab['tab:' + k] = str(nt); bad += [] if k in T else [f'no table {k}']
        else: nf += 1; lab['fig:' + k] = str(nf); bad += [] if k in F else [f'no figure {k}']
    order = []
    def see(s):
        for m in CITE.finditer(s):
            for k in re.findall(r'@([^;\]\s]+)', m.group(1)):
                if ':' in k: bad.extend([] if k in lab else [f'no target {k}'])
                elif k not in order: order.append(k); bad.extend([] if rec(k) else [f'no reference {k}'])
    for blk in re.split(r'(^:::(?:table|figure) \S+$)', txt, flags=re.M):
        m = re.match(r':::(table|figure) (\S+)', blk)
        if not m: see(blk)
        elif m.group(1) == 'table' and m.group(2) in T: see(' '.join(' '.join(r) for r in T[m.group(2)]['rows']))
    for m in re.finditer(r'(?:Section|Sections|Table|Fig\.) \d[\d.]*(?!\w)|(?<![\w.,])\d{2,3} (?:of the |further )?designs', raw): bad += [f'written out instead of linked to the data: {raw[max(0, m.start() - 40):m.end()]!r}'] if 'supplement' not in raw[max(0, m.start() - 60):m.end() + 20] else []
    for m in re.finditer(r'\{\{(?:au|su):([\w-]+)\}\} \[@([\w-]+)\]', raw): bad += [f'the name of {m[1]} stands before the reference {m[2]}'] if m[1] != m[2] else []
    for m in re.finditer(r'((?:[A-ZÀ-Ž][\w\'’-]+ (?:et al\.|and [A-ZÀ-Ž][\w\'’-]+))) \[@([\w-]+)\]', raw): bad += [f'{m[1]} stands before a work of {au(m[2])}'] if rec(m[2]) and au(m[2]) != m[1] else []      # every name against the reference beside it
    seen = {}
    for k in order:      # one work under two keys: an included design that is also named as background
        d = re.search(r'doi\.org/(\S+?)\.?$', reference(k)) if rec(k) else None
        if d: seen.setdefault(d.group(1).lower(), []).append(k)
    bad += [f'one work under two reference numbers: {v}' for v in seen.values() if len(v) > 1]
    return {'text': txt, 'front': front, 'tables': T, 'figures': F, 'label': lab, 'order': order, 'bad': bad, 'numbers': N}


if __name__ == '__main__':
    P = load(); B.mkdir(exist_ok=True); [print('PROBLEM', b) for b in dict.fromkeys(P['bad'])]; cited = set(P['order']); print(len(P['order']), 'references;', len(set(D.FACT) - cited), 'included studies not cited', [i for i in D.FACT if i not in cited][:8])
    body = re.sub(r'\[@(?!sec|fig|tab)[^\]]+\]|\{#[^}]+\}|^:::.*$', '', P['text'], flags=re.M); print('words of the running text', len(body.split()))
    if '--check' not in sys.argv: import render; render.all(P, sys.argv[sys.argv.index('--name') + 1] if '--name' in sys.argv else 'CSR-DRAFT')
