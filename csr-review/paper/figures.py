#!/usr/bin/env python3
"""Draws the figures of the CSR paper from the numbers of data.py: selection flow, years and domains, roles and stored items, attacks claimed and tested, techniques against verification, quality appraisal, and limitations.

One look for all: navy, one accent, text of at least 8 pt at the printed width (190 mm for full-width figures, 90 mm for one column). The problem diagram is drawn by tools/problem_figure.py and only copied.
Usage: scripts/.venv/bin/python csr-review/paper/figures.py      writes csr-review/paper/figures/*.png and .svg
"""
import json, pathlib, shutil, sys
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path[:0] = [str(HERE), str(ROOT / 'scripts/paper_ppml'), str(ROOT / 'scripts/review')]
import data as D, stats as ST  # noqa: E402
import figures_v122 as V, check_figures as CF  # noqa: E402
F = V.F; F.OUT = HERE / 'figures'; NAVY, MID, LIGHT, ACC, ACCL, INK2 = '#13365A', '#5B84B1', '#DCE7F3', '#B4552D', '#F3D9CC', '#444444'
T = lambda x, y, t, s=20, w='normal', a='start', c=F.INK, i=False: F.text(x, y, t if isinstance(t, list) else [t], s, w, a, c, italic=i)
box = lambda x, y, w, h, f, s, sw=1.4, rx=6: f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{rx}" fill="{f}" stroke="{s}" stroke-width="{sw}"/>'


def bars(x, y, w, rows, label_w, top, series, step=38, title=None):
    """horizontal bars: rows = [(label, v1[, v2])]; series = [(name, colour)]; the value stands at the end of each bar"""
    b = [T(x, y, title, 21, 'bold', c=NAVY)] if title else []; y0 = y + (34 if title else 0); n = len(series); h = (step - 10) / n if n > 1 else step - 14
    for k, r in enumerate(rows):
        yy = y0 + k * step; b.append(T(x + label_w - 10, yy + (step - 10) / 2, r[0], 20, a='end'))
        for j in range(n):
            v = r[1 + j]; L = (w - label_w - 60) * v / top; b += [box(x + label_w, yy + j * h, max(L, .1), h - (2 if n > 1 else 0), series[j][1], series[j][1], .5, 2), T(x + label_w + L + 8, yy + j * h + h / 2, str(v), 20 if n == 1 else 18.5)]
    return ''.join(b), y0 + len(rows) * step


def legend(x, y, items):
    b = []
    for t, c in items: b += [box(x, y - 9, 26, 18, c, '#9fb3c8' if c == '#fffffe' else c, 1 if c == '#fffffe' else .5, 2), T(x + 34, y, t, 20)]; x += 60 + len(t) * 10.2
    return ''.join(b)


def prisma(s):
    W, b = 1240, []; f = s['flow']; n = lambda v: f'{v:,}'
    def bx(x, y, w, h, lines, fill='#fff', bold=1): b.append(box(x, y, w, h, fill, NAVY)); [b.append(T(x + 14, y + (h - 27 * (len(lines) - 1)) / 2 + 27 * k, t, 20, 'bold' if k < bold else 'normal')) for k, t in enumerate(lines)]
    def arrow(x1, y1, x2, y2): b.append(V.bold_arrow(x1, y1, x2, y2, sw=2.4, head=12))
    L, RX, w1, w2 = 70, 660, 520, 560
    for y, h, t in ((10, 190, 'Identification'), (224, 330, 'Screening'), (578, 92, 'Included')): b += [box(10, y, 40, h, LIGHT, NAVY), f'<g transform="translate(30 {y + h / 2}) rotate(-90)">{T(0, 0, t, 20, "bold", "middle", NAVY)}</g>']
    bx(L, 10, w1, 190, ['Records identified', f'Scopus (n = {n(f["scopus"])})', f'IEEE Xplore (n = {n(f["ieee"])})', f'Web of Science (n = {n(f["wos"])})', f'Earlier searches of these databases (n = {n(f["earlier"])})', f'Total (n = {n(f["identified"])})'])
    bx(RX, 10, w2, 190, ['Records removed before screening', f'Duplicates (n = {n(f["duplicates"])})', f'Not a research paper (n = {n(f["not_paper"])})', 'IEEE Xplore records without the search terms in', f'title, abstract or keywords (n = {n(f["outside"])})'])
    bx(L, 224, w1, 64, ['Titles and abstracts screened', f'(n = {n(f["screened"])})']); bx(RX, 224, w2, 92, ['Records excluded', f'Reviews and other records without a design (n = {n(f["surveys"])})', f'Criteria not met by title and abstract (n = {n(f["abstract_out"])})'])
    bx(L, 330, w1, 64, ['Reports assessed for the publication venue', f'(n = {n(f["candidates"])})']); bx(RX, 330, w2, 64, ['Reports excluded', f'Criterion 4, publication venue, not met (n = {n(f["venue_out"])})'])
    bx(L, 410, w1, 64, ['Reports sought in full text', f'(n = {n(f["sought"])})']); bx(RX, 410, w2, 64, ['Reports not retrieved or not in English', f'(n = {n(f["not_retrieved"])})'])
    bx(L, 490, w1, 64, ['Reports assessed in full text', f'(n = {n(f["read"])})']); r = f['reasons']; bx(RX, 490, w2, 180, ['Reports excluded, by the first criterion not met', f'1 Blockchain as a part of the design (n = {r["1"]})', f'2 Update confidentiality (n = {r["2"]})', f'3 Update verification (n = {r["3"]})', f'4 Publication venue (n = {r["6"]})', f'Total (n = {n(sum(r.values()))})'])
    bx(L, 578, w1, 92, ['Studies included in the review', f'(n = {n(f["included"])})'], LIGHT)
    for y in (105, 256, 362, 442, 522): arrow(L + w1 + 4, y, RX - 4, y)
    for a, c in ((200, 224), (288, 330), (394, 410), (474, 490), (554, 578)): arrow(L + w1 / 2, a, L + w1 / 2, c)
    return F.render('prisma', W, 690, ''.join(b))


def studies(s):
    b = []; Y = s['years']; top = max(Y.values()); x0, y0, H = 60, 420, 330; b.append(T(20, 26, '(a)  Included studies by year of publication', 21, 'bold', c=NAVY)); bw = 58
    for k, (y, v) in enumerate(Y.items()):
        x = x0 + k * (bw + 16); h = H * v / top; b += [box(x, y0 - h, bw, h, MID, MID, .5, 2), T(x + bw / 2, y0 - h - 16, str(v), 20, a='middle'), T(x + bw / 2, y0 + 20, str(y), 20, a='middle')]
    b.append(f'<line x1="{x0 - 8}" y1="{y0}" x2="{x0 + len(Y) * (bw + 16)}" y2="{y0}" stroke="{NAVY}" stroke-width="1.6"/>')
    t, yb = bars(640, 26, 600, [(k, v) for k, v in s['domains']], 310, max(v for _, v in s['domains']), [('', MID)], 33, '(b)  Application domain'); b.append(t)
    return F.render('studies', 1240, int(max(yb, y0 + 40)) + 10, ''.join(b))


def ledger(s):
    a, y1 = bars(10, 26, 610, s['roles'], 330, s['n'], [('', MID)], 38, '(a)  Roles of the blockchain'); c, y2 = bars(630, 26, 610, s['on_chain'], 350, s['n'], [('', MID)], 38, '(b)  Items stored on the blockchain')
    return F.render('ledger', 1240, int(max(y1, y2)) + 10, a + c)


def attacks(s):
    a, y = bars(10, 60, 1220, s['attacks'], 420, max(v for _, v, _ in s['attacks']), [('claimed', LIGHT.replace('DCE7F3', 'A9C1DC')), ('tested', NAVY)], 54); return F.render('attacks', 1240, int(y) + 10, legend(430, 24, [('Mitigation claimed', '#A9C1DC'), ('Evaluated in an experiment', NAVY)]) + a)


def matrix(s):
    M = s['matrix']; R, Cc = M['rows'], M['cols']; lw, cw, ch, y0 = 330, (1240 - 330 - 10) / len(Cc), 58, 162; top = max(max(r) for r in M['v'][:-1]); b = []; x = lw
    for g, k in M['groups']:
        if g: b += [T(x + cw * k / 2, 18, g, 20, 'bold', 'middle', ACC if g.startswith('Update') else NAVY), f'<line x1="{x + 8:.0f}" y1="36" x2="{x + cw * k - 8:.0f}" y2="36" stroke="{ACC if g.startswith("Update") else NAVY}" stroke-width="2"/>']
        x += cw * k
    for j, c in enumerate(Cc): b.append(T(lw + cw * (j + .5), 96, c, 18.5, 'bold', 'middle', NAVY))
    for i, r in enumerate(R):
        b.append(T(lw - 12, y0 + ch * (i + .5), r, 20, a='end'))
        for j, v in enumerate(M['v'][i]):
            t = min(v / top, 1) if i < len(R) - 1 else 0; col = '#%02x%02x%02x' % tuple(int(255 + (p - 255) * (t ** .7)) for p in (19, 54, 90)); b += [box(lw + cw * j + 2, y0 + ch * i + 2, cw - 4, ch - 4, (col if v else '#ffffff') if i < len(R) - 1 else LIGHT, '#9fb3c8', 1, 3), T(lw + cw * (j + .5), y0 + ch * (i + .5), str(v), 21, 'bold', 'middle', '#ffffff' if t > .42 else F.INK)]
    return F.render('matrix', 1240, y0 + ch * len(R) + 14, ''.join(b))


def quality(s):
    b, y = [legend(430, 24, [('Yes', NAVY), ('Partly', '#8FAECB'), ('No', '#E3E9F0'), ('No such claim', '#fffffe')])], 56
    for q, v in s['quality']:
        b.append(T(420, y + 20, q, 20, a='end')); x = 432
        for c, col, k in zip(('yes', 'partly', 'no', 'na'), (NAVY, '#8FAECB', '#E3E9F0', '#ffffff'), v):
            w = 760 * k / s['n']; b.append(box(x, y, w, 40, col, '#ffffff' if c != 'na' else '#9fb3c8', 1, 0)); wide = w > 34; b.append(T(x + w / 2 if wide else x + w + 6, y + 20, str(k), 20, a='middle' if wide else 'start', c='#ffffff' if c == 'yes' and wide else F.INK) if k and (wide or c in ('no', 'na')) else T(x + w / 2, y - 1 + 21, str(k), 18.5, a='middle', c='#ffffff' if c == 'yes' else F.INK) if k else ''); x += w
        y += 56
    return F.render('quality', 1240, y + 6, ''.join(b))


def limits(s):
    a, y = bars(10, 60, 1220, s['limits'], 420, max(v + w for _, v, w in s['limits']) or 1, [('l', NAVY), ('f', '#A9C1DC')], 54); return F.render('limits', 1240, int(y) + 10, legend(430, 24, [('Limitation stated by the authors', NAVY), ('Future work proposed by the authors', '#A9C1DC')]) + a)


if __name__ == '__main__':
    F.OUT.mkdir(exist_ok=True); s = ST.stats(); [shutil.copy(ROOT / f'csr-review/figures/PROBLEM-V2.{e}', F.OUT / f'problem.{e}') for e in ('png', 'svg')]
    for f in (prisma, studies, ledger, attacks, matrix, quality, limits): p = f(s); print(p.name, CF.overflows(p.with_suffix('.svg').read_text()) or 'fits')
