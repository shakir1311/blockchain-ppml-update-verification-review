#!/usr/bin/env python3
"""The text of the CSR paper for reading, without rendering anything: build/NAME.md as the full build writes it, and build/NAME.read.md, in which every table and figure marker is replaced by its caption, its note and its cells, so that readers see the tables.

Usage: scripts/.venv/bin/python csr-review/tools/read_text.py NAME"""
import io, contextlib, pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / 'csr-review/paper')); sys.dont_write_bytecode = True
with contextlib.redirect_stdout(io.StringIO()): import make_paper as MP, render as RD, docx_out as DO
P = MP.load(); B = ROOT / 'csr-review/paper/build'; name = sys.argv[1]
assert not P['bad'], P['bad']
body = RD.plain(P['front'] + '\n\n' + P['text'], P); refs = '\n\n# References\n\n' + '\n\n'.join(f'[{n}] {MP.reference(k)}' for n, k in enumerate(P['order'], 1))
(B / f'{name}.md').write_text(body + refs)
def table(m):
    k = m[1]; t = P['tables'][k]; n = P['label']['tab:' + k]; c = lambda x: RD.plain(x, P).replace('|', '/').replace('\n', ' ')
    rows = ['| ' + ' | '.join(c(h) for h, _ in t['cols']) + ' |', '|' + '---|' * len(t['cols'])] + ['| ' + ' | '.join(c(x) for x in r) + ' |' for r in t['rows']]
    return f"**Table {n}.** {c(t['caption'])}\n\n" + '\n'.join(rows) + (f"\n\n*{c(t['note'])}*" if t.get('note') else '')
def figure(m): k = m[1]; return f"**Fig. {P['label']['fig:' + k]}.** {RD.plain(P['figures'][k]['caption'], P)}"
read = re.sub(r'^:::figure (\S+)$', figure, re.sub(r'^:::table (\S+)$', table, body, flags=re.M), flags=re.M)
(B / f'{name}.read.md').write_text(read + refs); print(B / f'{name}.md', len(body.split()), 'words;', B / f'{name}.read.md')
