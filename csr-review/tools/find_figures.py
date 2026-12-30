#!/usr/bin/env python3
"""Finds figures and tables on a subject in every paper held, so that cues are taken from reputed literature before anything of our own is drawn or composed.

 Searches the captions in the verified text of all collections for every pattern given,
and prints the paper, the page and the caption. With --show N the page of the Nth result is rendered to scratch/figure-cues/, where the figure itself is looked at; a caption alone is not enough to judge a figure.
Usage: scripts/.venv/bin/python csr-review/tools/find_figures.py [--show N] PATTERN [PATTERN ...]      (regular expressions; a caption must match all of them)
"""
import pathlib, re, sys
ROOT = pathlib.Path(__file__).resolve().parents[2]
BASES = ['corpus', 'csr-review/papers', 'csr-review/journal-papers', 'design-evaluation', 'supervisorcorpus']
CAPTION = re.compile(r'^\s*((?:Fig|FIG|Figure|FIGURE|Table|TABLE)\.?\s*(?:\d+|[IVX]+)[.:]?\s[^\n]{8,200}(?:\n[^\n]{3,200})?)', re.M)


def find(patterns):
    P = [re.compile(p, re.I) for p in patterns]; seen = set(); out = []
    for base in BASES:
        for f in sorted((ROOT / base).rglob('text/pages/page_*.txt')):
            if '_excluded' in f.parts: continue
            for m in CAPTION.finditer(f.read_text(errors='ignore')):
                c = ' '.join(m.group(1).split()); k = c[:90].lower()
                if k not in seen and all(p.search(c) for p in P): seen.add(k); out.append((f.parents[2], int(re.search(r'\d+', f.stem).group()), c[:230]))
    return out


def show(folder, page):
    import pymupdf
    for pdf in sorted(folder.rglob('*.pdf')):
        with pymupdf.open(pdf) as d:
            if len(d) == len(list((folder / 'text/pages').glob('page_*.txt'))):
                out = ROOT / 'scratch/figure-cues'; out.mkdir(parents=True, exist_ok=True); png = out / f'{re.sub(r"[^A-Za-z0-9-]+", "-", folder.name)[:50]}-p{page}.png'
                d[page - 1].get_pixmap(dpi=130).save(png); return png
    return 'no PDF with the same number of pages'


if __name__ == '__main__':
    a = sys.argv[1:]; n = None
    if a[:1] == ['--show']: n = int(a[1]); a = a[2:]
    if not a: sys.exit(__doc__)
    R = find(a)
    if n: print(show(*R[n - 1][:2]))
    else:
        for i, (d, p, c) in enumerate(R, 1): print(f'{i:3} {d.name[:58]} p{p} | {c}')
        print(len(R), 'captions')
