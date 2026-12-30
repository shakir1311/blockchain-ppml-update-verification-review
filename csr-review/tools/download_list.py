#!/usr/bin/env python3
"""Writes a printable HTML list of papers that still have to be downloaded by hand, by publisher, with the title, the venue and the link through Abertay. Titles and DOIs come from VENUE-RANKS.csv.

Never overwrites a document. Usage: python3 csr-review/tools/download_list.py OUT.html ID [...]
"""
import collections, csv, html, pathlib, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; E = html.escape
CSS = """body{font:15px/1.5 "Helvetica Neue",Arial,sans-serif;color:#1a1a1a;background:#fff;max-width:60rem;margin:2rem auto;padding:0 1rem}h1{font-size:1.5rem}h2{font-size:1.15rem;margin-top:2rem}table{border-collapse:collapse;width:100%}
th,td{border-bottom:1px solid #ccc;padding:.45rem .5rem;text-align:left;vertical-align:top;overflow-wrap:anywhere}td:first-child{width:2rem;text-align:right}td:last-child{width:9.5rem;overflow-wrap:normal}small{color:#555}a{color:#0b4f8a}
@page{size:auto;margin:14mm}@media print{body{max-width:none;margin:0;padding:0;font-size:10pt}tr{break-inside:avoid}thead{display:table-header-group}h2{break-after:avoid}}"""

if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    out = pathlib.Path(sys.argv[1]); assert not out.exists(), f'{out} exists; a revision is a new file'
    N = {r['id']: r for r in csv.DictReader(open(ROOT / 'csr-review/screening/VENUE-RANKS.csv', encoding='utf-8-sig'))}; by = collections.defaultdict(list)
    for i in sys.argv[2:]: d = N[i]['doi']; by['Elsevier (ScienceDirect)' if d.startswith('10.1016') else 'Springer' if d.startswith(('10.1007', '10.1186')) else N[i]['publisher']].append(N[i])
    n = 0; h = [f'<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><title>Papers to download</title><style>{CSS}</style></head><body><h1>Papers to download</h1><p>These {len(sys.argv) - 2} papers stand in high-ranked venues, and their abstracts leave open whether they qualify for the review; the full text is needed for the decision. '
                'The PDFs are to be saved in ~/Downloads under any name. They are matched by title and filed from there.</p>']
    for k, L in sorted(by.items()):
        h.append(f'<h2>{E(k)}: {len(L)} papers</h2><table><thead><tr><th></th><th>Paper</th><th>Link</th></tr></thead><tbody>')
        for r in sorted(L, key=lambda r: r['title'].lower()):
            n += 1; u = 'https://doi.org/' + r['doi']; h.append(f'<tr><td>{n}</td><td>{E(r["title"])}<br><small>{E(html.unescape(r["venue"] or r["event"]))}, {r["year"]}; record {r["id"]}</small></td><td><a href="https://libproxy.abertay.ac.uk/login?url={u}">through Abertay</a><br><a href="{u}">publisher</a></td></tr>')
        h.append('</tbody></table>')
    out.write_text(''.join(h) + '</body></html>', encoding='utf-8'); print(out, {k: len(v) for k, v in by.items()})
