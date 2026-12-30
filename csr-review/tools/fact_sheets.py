#!/usr/bin/env python3
"""Writes the fact sheets of every design recommended for inclusion, and the list of designs recommended for exclusion with the criterion not met, as one printable HTML document (portrait and landscape).

Everything is read from the records (csr-review/reading/<ID>.json, BIBLIOGRAPHY.json, VENUE-RANKS.csv, FULLTEXT-DECISIONS.json, CITATIONS.csv); nothing is typed in here, and an existing document is never overwritten.
Usage: python3 csr-review/tools/fact_sheets.py csr-review/FACT-SHEETS-<date>.html
"""
import collections, csv, html, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import reading as R, fulltext_eligibility as F, venue_rank as V

S = R.ROOT / 'csr-review/screening'; E = lambda x: html.escape(str(x if x not in (None, '') else '–'))
CSS = """@page{size:auto;margin:12mm}*{box-sizing:border-box}body{font:14px/1.45 -apple-system,"Helvetica Neue",Arial,sans-serif;color:#1b2430;background:#fff;max-width:1100px;margin:0 auto;padding:24px}
h1{font-size:25px;margin:0 0 6px}h2{font-size:19px;margin:30px 0 8px;border-bottom:2px solid #1f3a5f;padding-bottom:4px}h3{font-size:16px;margin:0 0 2px;color:#1f3a5f}h4{font-size:13px;margin:12px 0 3px;color:#1f3a5f}p{margin:4px 0 8px}
table{border-collapse:collapse;width:100%;font-size:12px;margin:4px 0 8px;table-layout:auto}th,td{border:1px solid #c5ced9;padding:3px 6px;text-align:left;vertical-align:top;overflow-wrap:break-word}ul{margin:3px 0 8px;padding-left:18px;font-size:12.5px}li{margin:1px 0}p.l{font-size:12.5px;margin:2px 0}th{background:#eaf0f6}td.n,th.n{text-align:right;white-space:nowrap}
.sheet{border-top:3px solid #1f3a5f;padding-top:10px;margin-top:28px}.bib{font-size:12.5px;color:#46535f}.why{background:#f3f7fb;border-left:4px solid #1f3a5f;padding:6px 10px;margin:8px 0}.gap{border-left-color:#b0661a;background:#fdf6ee}a{color:#1f3a5f}
@media print{body{max-width:none;padding:0;font-size:9pt;line-height:1.32;color:#000}table{font-size:7.8pt}th,td{padding:2px 4px}ul,p.l{font-size:8.6pt}.bib{font-size:8.6pt;color:#000}h3{font-size:12.5pt}h4{font-size:9.4pt;margin-top:7px}.sheet{break-before:page;margin-top:0}h2,h3,h4{break-after:avoid}tr,.why{break-inside:avoid}thead{display:table-header-group}th,.why{background:#fff}a{color:#000;text-decoration:none}}"""


def table(cols, rows, num=()):
    return '<table><thead><tr>' + ''.join(f'<th{" class=n" if c in num else ""}>{E(c[:1].upper() + c[1:])}</th>' for c in cols) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td{" class=n" if c in num else ""}>{x}</td>' for c, x in zip(cols, r)) + '</tr>' for r in rows) + '</tbody></table>'


def pg(*r):
    """The pages of one or more rows, in brackets."""
    n = sorted({int(x.get('page') or 0) for x in r} - {0}); return f' (p. {", ".join(map(str, n))})' if n else ''


def group(rows, key):
    d = {}; [d.setdefault(r[key], []).append(r) for r in rows]; return d.items()


def lines(name, items, own=False):
    """A labelled line of items, or a list with one line per item."""
    if not items: return []
    return ['<ul>' + ''.join(f'<li>{x}</li>' for x in items) + '</ul>'] if own else [f'<p class="l"><b>{E(name)}:</b> {"; ".join(items)}.</p>']


def rows(spec, data):
    c = [x for x, _ in spec[1]]; return table(c + ['page'], [[E(r.get(x)) for x in c] + [E(r.get('page') or '–')] for r in data], ('page',))


def reference(b):
    names = [f"{a['given']} {a['family']}".strip() for a in b['authors']]; who = names[0] + ' et al.' if len(names) > 3 else ', '.join(names); place = [b['venue'] or b['event']] + [f'{k} {b[f]}' for k, f in (('vol.', 'volume'), ('no.', 'issue'), ('pp.', 'pages')) if b.get(f)]
    return f"{E(who)}, {', '.join(E(x) for x in place)}, {b['year']}. DOI <a href=\"https://doi.org/{E(b['doi'])}\">{E(b['doi'])}</a>"


def sheet(n, s, b, rank, why, gap, cites):
    h = [f'<section class="sheet" id="{s["id"]}"><h3>{n}. {E(s["title"])}</h3><p class="bib">{reference(b)}. Venue: {E(rank)}. Citations per year: {cites:.1f}. Record {s["id"]}.</p>', f'<p class="why"><b>Recommendation: include.</b> {E(why)}.</p>']
    if gap: h.append(f'<p class="why gap"><b>Left open by the paper:</b> {E(gap)}.</p>')
    h.append('<p>' + ' '.join(f'<b>{E(k[:1].upper() + k[1:])}:</b> {E(s["facts"].get(k))}.' for k in R.FACTS) + '</p>')
    for q, name, _, tables in R.FORM['design']:
        a = s['answers'][q]; h.append(f'<h4>{E(name)}</h4><p>{E(a["answer"])}</p>'); T = {t: a['tables'].get(t, []) for t, *_ in tables}
        if q == 'r1': h += lines('Methods', [f'<b>{E(r["method"])}</b> of {E(r["what"])}, from {E(r["from whom"])}; hidden from the party that combines the updates: {E(r["hidden from the party that combines the updates"])}; key held by: {E(r["who holds the key"])}{pg(r)}' for r in T['Hidden']], True)
        if q == 'r2': h += lines('Tasks of the ledger', [f'{E(k)}{pg(*g)}' for k, g in group(T['Its jobs'], 'job')]) + lines('Stored on the ledger (personal data in brackets)', [f'{E(r["item"])} [{E(r["personal data"])}]{pg(r)}' for r in T['Stored on it']])
        if q == 'r3': h += lines('Trusted parties', [f'{E(r["party"])}, for {E(r["for what"] if r["for what"] != "both" else "privacy and correctness")}{pg(r)}' for r in T['Trusted']])
        if q == 'r4' and T['Checks']: h.append(rows(tables[0], T['Checks']))
        if q == 'r5': h += lines('Adversaries', [f'{E(r["who"])}: {E(r["behaviour"])}; number: {E(r["how many"])}{pg(r)}' for r in T['Adversary model']]) + ([rows(tables[1], T['Attacks'])] if T['Attacks'] else [])
        if q == 'r6': h += [x for k, g in group(T['The test'], 'detail') for x in lines(k[:1].upper() + k[1:], [f'{E(r["value"])}{pg(r)}' for r in g])] + lines('Measured overhead', [f'{E(r["cost"])}: {E(r["value"])} [{E(r["measured on"])}]{pg(r)}' for r in T['Costs']], True)
        if q == 'r7': h += lines('Points', [f'<b>{E(r["aspect"])}</b>: {E(r["what"])} ({E(r["who says so"])}){pg(r)}' for r in T['Limitations and future work']], True)
    ap = R.appraise(s); h.append('<h4>Quality appraisal</h4>' + table(['question', 'answer', 'reason'], [[E(q), E(ap[k][0]), E(ap[k][1])] for k, q in R.APPRAISAL])); return ''.join(h) + '</section>'


def main(out):
    out = pathlib.Path(out); assert not out.exists(), f'{out} exists; a revision is a new file'
    res = F.results(); dec = json.loads((S / 'FULLTEXT-DECISIONS.json').read_text(encoding='utf-8')); bib = json.loads((S / 'BIBLIOGRAPHY.json').read_text(encoding='utf-8')); cites = F.per_year(); inc, exc = [], []
    for f in sorted(R.OUT.glob('*.json')):
        if f.name == 'AUTHOR-READING.json': continue
        s = json.loads(f.read_text(encoding='utf-8'))
        if s['kind'] != 'design': continue
        k, _, why = F.recommend(s, res); d = dec.get(s['id'], {}); (inc if k == 'include' else exc).append((s, d.get('why') or why, d.get('gap', '') if k == 'include' else '', why, d.get('close', False)))
    miss = [s['id'] for s, *_ in inc if s['id'] not in bib]; assert not miss, f'run bibliography.py for {miss}'
    inc.sort(key=lambda x: (-(bib[x[0]['id']]['year'] or 0), x[0]['title'].lower())); crit = collections.Counter(w.split(' (')[0] for _, _, _, w, _ in exc); y = collections.Counter(bib[s['id']]['year'] for s, *_ in inc); C = F.CRITERION
    ap = {k: collections.Counter(R.appraise(s)[k][0] for s, *_ in inc) for k, _ in R.APPRAISAL}; strip = lambda w: w.rstrip('. ')
    h = [f'<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Fact sheets of the included designs</title><style>{CSS}</style><h1>Fact sheets of the included designs</h1>',
         f'<p>This document records what each design recommended for inclusion in the systematic review reports, in answer to the seven questions of the review. {len(inc) + len(exc)} designs were read in full; {len(inc)} are recommended for inclusion and {len(exc)} for exclusion. The author takes the final decision on every design in the application PPML Reading, in which every statement below stands beside its quotation and the page of the paper.</p>',
         '<h2>How the sheets were prepared</h2><p>A first reader (Claude Sonnet 5.6, or Sonnet 5.5 for the papers added) answered the questions from the verified text of the whole paper, with a quotation and a page for every statement. A script located the quotations. A second, independent reader (Claude Sonnet 5.5) judged every statement against the paper. A third pass compared the numbers with the pages or their pictures and applied one definition of the place of measurement and one rule for personal data to all papers. Claude Opus judged every difference against the page before a correction was made. The number of a page refers to the file of the paper.</p>',
         '<h2>Included designs</h2>' + table(['no.', 'design', 'authors', 'year', 'venue'], [[str(n), f'<a href="#{s["id"]}">{E(s["title"])}</a>', E(bib[s['id']]['authors'][0]['family'] + (' et al.' if len(bib[s['id']]['authors']) > 1 else '')), str(bib[s['id']]['year']), E(bib[s['id']]['venue'])] for n, (s, *_) in enumerate(inc, 1)], ('no.', 'year')),
         '<h4>Year of publication</h4>' + table(['year', 'designs'], [[str(k), str(v)] for k, v in sorted(y.items())], ('year', 'designs')),
         '<h4>Quality appraisal of the included designs</h4>' + table(['question', 'yes', 'partly', 'no'], [[E(q), *(str(ap[k][v]) for v in R.YPN)] for k, q in R.APPRAISAL], ('yes', 'partly', 'no'))]
    for n, (s, why, gap, _, _) in enumerate(inc, 1): h.append(sheet(n, s, bib[s['id']], V.venue(s['id'])[1], strip(why), strip(gap), cites.get(s['id'], 0)))
    h.append('<section class="sheet"><h2>Excluded designs</h2><p>Each design is listed with the first criterion that it does not meet.</p>' + table(['criterion not met', 'designs'], [[E(k), str(v)] for k, v in sorted(crit.items())], ('designs',)))
    for k in sorted(crit):
        L = sorted((x for x in exc if x[3].split(' (')[0] == k), key=lambda x: x[0]['title'].lower()); h.append(f'<h4>{E(next(c for c in C.values() if c.startswith(k)))}: {len(L)} designs</h4>' + table(['design', 'reason'], [[E(s['title']) + f' ({s["id"]})', E(strip(w.partition(': ')[2] or w)) + ('. <b>Close to inclusion</b>' if c else '')] for s, _, _, w, c in L]))
    out.write_text(''.join(h) + '</section></html>', encoding='utf-8'); print(out, len(inc), 'included,', len(exc), 'excluded,', dict(crit), f'{out.stat().st_size / 1e6:.1f} MB')


if __name__ == '__main__':
    main(sys.argv[1]) if len(sys.argv) == 2 else sys.exit(__doc__)
