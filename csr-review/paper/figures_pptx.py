#!/usr/bin/env python3
"""The figures and the tables of the CSR paper as one editable PowerPoint file, made from the same scripts and numbers as the paper.

Part 1: every figure as drawn; each drawing of figures/*.svg becomes PowerPoint shapes at its true size (boxes keep their text, arrows are lines with heads, icons are groups of shapes).
Part 2: every table as a PowerPoint table; a long table continues on the next slide with its header repeated. Part 3: every chart as a PowerPoint chart with its data sheet
(right-click, Edit Data), and the table of techniques against forms of examination with coloured cells. The numbers come from stats.py. An existing file is never overwritten.
The shapes of boxes, lines and tables are made by scripts/paper_ppml/figures_pptx.py; icons, circles, arcs, rotated labels and the charts are added here.

Usage: scripts/.venv/bin/python csr-review/paper/figures_pptx.py NAME [--out FILE]      e.g. CSR-V3; writes build/NAME/Figures-and-tables.pptx
"""
import math, pathlib, re, sys
import xml.etree.ElementTree as ET
sys.dont_write_bytecode = True
HERE = pathlib.Path(__file__).resolve().parent; ROOT = HERE.parents[1]; sys.path[:0] = [str(HERE), str(ROOT / 'scripts/paper_ppml')]
import importlib.util
_s = importlib.util.spec_from_file_location('shared_pptx', ROOT / 'scripts/paper_ppml/figures_pptx.py'); X = importlib.util.module_from_spec(_s); _s.loader.exec_module(X)      # the shared shapes; same file name as this one
import make_paper as MP, stats as ST, data as D  # noqa: E402
from render import plain  # noqa: E402
from pptx import Presentation  # noqa: E402
from pptx.chart.data import CategoryChartData  # noqa: E402
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION  # noqa: E402
from pptx.enum.shapes import MSO_SHAPE  # noqa: E402
from pptx.oxml.ns import qn  # noqa: E402
from pptx.util import Emu, Inches, Pt  # noqa: E402
FIG = HERE / 'figures'; NS = X.NS; X.FONT = 'Arial'      # on every computer, with the widths of the paper's Helvetica
NAVY, MID, SOFT, PART, NO = '#13365A', '#5B84B1', '#A9C1DC', '#8FAECB', '#E3E9F0'


# ---- paths: every command of SVG, curves and arcs as short lines
def arc(p0, rx, ry, phi, large, sweep, p1, n=10):
    if p0 == p1 or not rx or not ry: return [p1]
    a = math.radians(phi); c, s = math.cos(a), math.sin(a); dx, dy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2; x, y = c * dx + s * dy, -s * dx + c * dy; rx, ry = abs(rx), abs(ry)
    k = x * x / rx ** 2 + y * y / ry ** 2
    if k > 1: rx, ry = rx * math.sqrt(k), ry * math.sqrt(k)
    q = max(0, (rx * ry) ** 2 - (rx * y) ** 2 - (ry * x) ** 2) / ((rx * y) ** 2 + (ry * x) ** 2); q = math.sqrt(q) * (-1 if large == sweep else 1); u, v = q * rx * y / ry, -q * ry * x / rx
    cx, cy = c * u - s * v + (p0[0] + p1[0]) / 2, s * u + c * v + (p0[1] + p1[1]) / 2; t0 = math.atan2((y - v) / ry, (x - u) / rx); t = math.atan2((-y - v) / ry, (-x - u) / rx) - t0
    t = t - 2 * math.pi if not sweep and t > 0 else t + 2 * math.pi if sweep and t < 0 else t
    return [(cx + rx * math.cos(t0 + t * j / n) * c - ry * math.sin(t0 + t * j / n) * s, cy + rx * math.cos(t0 + t * j / n) * s + ry * math.sin(t0 + t * j / n) * c) for j in range(1, n + 1)]


def path(d):
    """[(points, closed)] of a path"""
    tok = re.findall(r'[A-Za-z]|[-+]?(?:\d+\.?\d*|\.\d+)(?:e[-+]?\d+)?', d); out, cur, i, cmd, P, start, last = [], [], 0, '', (0, 0), (0, 0), None
    def need(n):
        nonlocal i; r = [float(z) for z in tok[i:i + n]]; i += n; return r
    def flags():      # the two flags of an arc may stand without a space: 01 or 0110.5
        nonlocal i; r = []
        while len(r) < 2:
            z = tok[i]; r.append(int(z[0])); rest = z[1:]
            if rest: tok[i] = rest
            else: i += 1
        return r
    while i < len(tok):
        if tok[i].isalpha(): cmd = tok[i]; i += 1
        rel = cmd.islower(); C = cmd.upper(); o = P if rel else (0, 0); at = lambda a, b: (a + o[0], b + o[1])
        if C == 'Z': out.append((cur, True)); cur = []; P = start; last = None; continue
        if C == 'M':
            if cur: out.append((cur, False))
            P = start = at(*need(2)); cur = [P]; cmd = 'l' if rel else 'L'; last = None; continue
        if not cur: cur = [P]
        if C == 'L': P = at(*need(2)); cur.append(P); last = None
        elif C == 'H': P = (need(1)[0] + (P[0] if rel else 0), P[1]); cur.append(P); last = None
        elif C == 'V': P = (P[0], need(1)[0] + (P[1] if rel else 0)); cur.append(P); last = None
        elif C in 'CS':
            a = at(*need(2)) if C == 'C' else (2 * P[0] - last[0], 2 * P[1] - last[1]) if last else P; b, e = at(*need(2)), at(*need(2))
            cur += [tuple((1 - t) ** 3 * P[k] + 3 * (1 - t) ** 2 * t * a[k] + 3 * (1 - t) * t * t * b[k] + t ** 3 * e[k] for k in (0, 1)) for t in (j / 8 for j in range(1, 9))]; P, last = e, b
        elif C == 'A': rx, ry, phi = need(3); f = flags(); e = at(*need(2)); cur += arc(P, rx, ry, phi, *f, e); P = e; last = None
        else: raise SystemExit(f'path command {cmd} is not known')
    if cur: out.append((cur, False))
    return [(p, z) for p, z in out if len(p) > 1]


# ---- the drawing as records
def records(svg):
    out = []
    for e in ET.parse(svg).getroot():
        tag = e.tag.replace(NS, '')
        if tag == 'g':
            t = e.get('transform'); tr = [float(v) for v in re.search(r'translate\(([^)]*)\)', t).group(1).replace(',', ' ').split()]; inner = list(e)
            if 'rotate' in t:
                for x in inner: x.set('transform', f'translate({tr[0]} {tr[1]}) {re.search(r"rotate[^)]*[)]", t).group(0)}'); out.append(X.text_record(x))
                continue
            k = float(re.search(r'scale\(([\d.]+)', t).group(1)); parts = []
            for x in inner:
                g = x.tag.replace(NS, '')
                if g == 'path': subs = path(x.get('d'))
                elif g == 'circle': cx, cy, r = (X.num(x, q) for q in ('cx', 'cy', 'r')); subs = [([(cx + r * math.cos(2 * math.pi * j / 40), cy + r * math.sin(2 * math.pi * j / 40)) for j in range(40)], True)]
                else: raise SystemExit(f'{svg.name}: {g} in an icon is not known')
                parts.append(([([(tr[0] + k * a, tr[1] + k * b) for a, b in p], z) for p, z in subs], float(x.get('opacity') or 1), x.get('fill') or e.get('fill'), x.get('stroke'), X.num(x, 'stroke-width', 0) * k))
            out.append({'tag': 'icon', 'parts': parts})
        elif tag == 'circle': out.append({'tag': 'circle', 'x': X.num(e, 'cx'), 'y': X.num(e, 'cy'), 'r': X.num(e, 'r'), 'fill': e.get('fill'), 'stroke': e.get('stroke'), 'sw': X.num(e, 'stroke-width', 1)})
        elif tag == 'path': out.append({'tag': 'shape', 'subs': path(e.get('d')), 'fill': e.get('fill'), 'stroke': e.get('stroke'), 'sw': X.num(e, 'stroke-width', 1)})
        elif tag == 'rect':
            if e.get('x') is None and e.get('y') is None: continue      # the white canvas
            out.append({'tag': 'rect', **{q: X.num(e, a) for q, a in (('x', 'x'), ('y', 'y'), ('w', 'width'), ('h', 'height'), ('rx', 'rx'))}, 'fill': e.get('fill'), 'stroke': e.get('stroke'), 'sw': X.num(e, 'stroke-width', 1), 'dash': e.get('stroke-dasharray')})
        elif tag == 'text': out.append(X.text_record(e))
        elif tag == 'line': out.append({'tag': 'line', 'pts': [(X.num(e, 'x1'), X.num(e, 'y1')), (X.num(e, 'x2'), X.num(e, 'y2'))], 'stroke': e.get('stroke'), 'sw': X.num(e, 'stroke-width', 1), 'dash': e.get('stroke-dasharray'), 'arrow': False})
        elif tag == 'polygon':
            p = [tuple(map(float, q.split(','))) for q in e.get('points').split()]; prev = next((r for r in reversed(out[-3:]) if r['tag'] == 'line' and not r['arrow'] and math.dist(r['pts'][1], p[0]) < 20), None)
            if len(p) == 3 and prev: prev['pts'][1], prev['arrow'] = p[0], True      # the shaft and its head are one arrow
            else: out.append({'tag': 'shape', 'subs': [(p, True)], 'fill': e.get('fill'), 'stroke': e.get('stroke'), 'sw': X.num(e, 'stroke-width', 1)})
        else: raise SystemExit(f'{svg.name}: {tag} is not known')
    return out


def freeform(shapes, cv, subs, fill, stroke, sw, opacity=1.0):
    p, z = subs[0]; b = shapes.build_freeform(cv.X(p[0][0]), cv.Y(p[0][1]), scale=1.0); b.add_line_segments([(cv.X(x), cv.Y(y)) for x, y in p[1:]], close=z)
    for p, z in subs[1:]: b.move_to(cv.X(p[0][0]), cv.Y(p[0][1])); b.add_line_segments([(cv.X(x), cv.Y(y)) for x, y in p[1:]], close=z)
    sh = b.convert_to_shape(); sh.shadow.inherit = False
    if X.rgb(fill) is not None:
        sh.fill.solid(); sh.fill.fore_color.rgb = X.rgb(fill)
        if opacity < 1: c = sh.fill._xPr.find('.//' + qn('a:srgbClr')); c.append(c.makeelement(qn('a:alpha'), {'val': str(int(opacity * 100000))}))
    else: sh.fill.background()
    X.style_line(sh.line, stroke, sw); return sh


def draw(slide, svg, top):
    R = records(svg); cv = X.Canvas(slide, *X.svg_size(svg), top); cv.oy = min(cv.oy, top + Inches(.15)); i = 0; S = slide.shapes
    while i < len(R):
        r = R[i]; i += 1; k = r['tag']
        if k == 'rect':
            t = R[i] if i < len(R) else {}; mid = t.get('tag') == 'text' and not t['rot'] and abs(t['cy'] - (r['y'] + r['h'] / 2)) < 6
            if mid and t['anchor'] == 'middle' and abs(t['x'] - (r['x'] + r['w'] / 2)) < 2: X.add_rect(S, cv, r, t); i += 1
            else: X.add_rect(S, cv, r)
        elif k == 'text': X.add_text(S, cv, r)
        elif k == 'line': X.add_line(S, cv, r)
        elif k == 'shape': freeform(S, cv, r['subs'], r['fill'], r['stroke'], r['sw'])
        elif k == 'circle':
            sh = S.add_shape(MSO_SHAPE.OVAL, cv.X(r['x'] - r['r']), cv.Y(r['y'] - r['r']), Emu(int(2 * r['r'] * X.PX)), Emu(int(2 * r['r'] * X.PX))); sh.shadow.inherit = False
            if X.rgb(r['fill']) is None: sh.fill.background()
            else: sh.fill.solid(); sh.fill.fore_color.rgb = X.rgb(r['fill'])
            X.style_line(sh.line, r['stroke'], r['sw'])
        elif k == 'icon': g = S.add_group_shape(); [freeform(g.shapes, cv, s, f, st, sw, o) for s, o, f, st, sw in r['parts']]
    return len(R)


def caption_end(label, text, sub):
    """Where the space under a caption starts, as in the caption_box of the shared shapes."""
    w = X.SLIDE_W - X.MARGIN * 2; return int(Inches(.3) + X.text_lines(f'{label} {text}', w, 13) * Pt(13) * 1.25 + (X.text_lines(sub, w, 11) * Pt(11) * 1.25 if sub else 0) + Inches(.1))


# ---- the charts with their data
def charts(s):
    one = lambda t, L: {'title': t, 'kind': 'bar', 'cats': [str(k) for k, _ in L], 'series': [('Designs', MID, [v for _, v in L])]}
    return {'studies': [{**one('(a) Included studies by year of publication', list(s['years'].items())), 'kind': 'column'}, one('(b) Application domain', s['domains'])],
            'ledger': [one('(a) Roles of the blockchain', s['roles']), one('(b) Items stored on the blockchain', s['on_chain'])],
            'attacks': [{'title': '', 'kind': 'bar', 'cats': [r[0] for r in s['attacks']], 'series': [('Mitigation claimed', SOFT, [r[1] for r in s['attacks']]), ('Evaluated in an experiment', NAVY, [r[2] for r in s['attacks']])]}],
            'quality': [{'title': '', 'kind': 'stacked', 'cats': [q for q, _ in s['quality']], 'series': [(n, c, [v[k] for _, v in s['quality']]) for k, (n, c) in enumerate((('Yes', NAVY), ('Partly', PART), ('No', NO), ('No such claim', '#FFFFFF')))]}],
            'limits': [{'title': '', 'kind': 'bar', 'cats': [r[0] for r in s['limits']], 'series': [('Limitation stated by the authors', NAVY, [r[1] for r in s['limits']]), ('Future work proposed by the authors', SOFT, [r[2] for r in s['limits']])]}]}


def chart(slide, d, top):
    cd = CategoryChartData(); cd.categories = d['cats']; [cd.add_series(n, v) for n, _, v in d['series']]; kind = {'bar': XL_CHART_TYPE.BAR_CLUSTERED, 'column': XL_CHART_TYPE.COLUMN_CLUSTERED, 'stacked': XL_CHART_TYPE.BAR_STACKED}[d['kind']]
    ch = slide.shapes.add_chart(kind, X.MARGIN * 2, top + Inches(.1), X.SLIDE_W - X.MARGIN * 4, Inches(6.8), cd).chart; ch.font.name, ch.font.size = X.FONT, Pt(13); ch.has_title = bool(d['title']); ch.has_legend = len(d['series']) > 1
    if d['title']: ch.chart_title.text_frame.text = d['title']; r = ch.chart_title.text_frame.paragraphs[0].runs[0]; r.font.size, r.font.bold, r.font.name = Pt(14), True, X.FONT
    if ch.has_legend: ch.legend.position, ch.legend.include_in_layout = XL_LEGEND_POSITION.TOP, False
    p = ch.plots[0]; p.gap_width = 55
    if d['kind'] == 'bar': p.overlap = 0
    for s, (_, c, _) in zip(p.series, d['series']):
        s.format.fill.solid(); s.format.fill.fore_color.rgb = X.rgb(c); s.format.line.color.rgb = X.rgb('#9FB3C8' if c == '#FFFFFF' else c); l = s.data_labels; l.show_value = True; l.position = XL_LABEL_POSITION.CENTER if d['kind'] == 'stacked' else XL_LABEL_POSITION.OUTSIDE_END
        l.number_format, l.number_format_is_linked = '0;-0;;' if d['kind'] == 'stacked' else '0', False; l.font.size, l.font.bold = Pt(12), True; l.font.color.rgb = X.rgb('#FFFFFF' if d['kind'] == 'stacked' and c == NAVY else '#0B0B0B')
    if d['kind'] != 'column': ch.category_axis.reverse_order = True
    ch.value_axis.has_major_gridlines = False; ch.value_axis.visible = False


def matrix(slide, M, top):
    H = [' '.join(c).replace('conceal- ment', 'concealment').replace('infor- mation', 'information').replace('ex- plained', 'explained').replace('exami- nation', 'examination') for c in M['cols']]; W = X.SLIDE_W - X.MARGIN * 2; w = [int(W * .2)] + [int(W * .8 / len(H))] * len(H); rows = [[r] + [str(v) for v in q] for r, q in zip(M['rows'], M['v'])]; h = [Inches(.6)] + [Inches(.48)] * len(rows)
    X.draw_table(slide, top + Inches(.1), ['Technique'] + H, rows, w, h, 10); tb = slide.shapes[-1].table; big = max(max(r) for r in M['v'][:-1])
    for i, q in enumerate(M['v'][:-1]):
        for j, v in enumerate(q):
            t = (v / big) ** .7; c = tb.cell(i + 1, j + 1); c.fill.solid(); c.fill.fore_color.rgb = X.rgb('#%02x%02x%02x' % tuple(int(255 + (p - 255) * t) for p in (19, 54, 90)))
            if v / big > .42: c.text_frame.paragraphs[0].runs[0].font.color.rgb = X.rgb('#FFFFFF')


def main(name, out):
    if out.exists(): sys.exit(f'{out} exists; a revision takes a new name')
    P = MP.load(); assert not P['bad'], P['bad']; s = ST.stats(); s['n'] = len(D.FACT); up = str.maketrans('0123456789-', '⁰¹²³⁴⁵⁶⁷⁸⁹⁻')
    def txt(t):      # formulas of the tables as plain characters
        t = re.sub(r'\\(?:mathit|mathrm|text)\{([^}]*)\}', r'\1', plain(t, P)).replace('\\times', '×').replace('\u2002', ' '); t = re.sub(r'\^\{?(-?\d+)\}?', lambda m: m.group(1).translate(up), t); t = re.sub(r'[*$]', '', t); assert '\\' not in t, t; return t
    order = sorted((int(v), k[4:]) for k, v in P['label'].items() if k.startswith('fig:')); tabs = sorted((int(v), k[4:]) for k, v in P['label'].items() if k.startswith('tab:')); size = {k: X.svg_size(FIG / f'{k}.svg') for _, k in order}
    X.SLIDE_W = Emu(int(max(Inches(13.6), max(w for w, _ in size.values()) * X.PX + X.MARGIN * 2))); X.SLIDE_H = Emu(int(max(Inches(8.5), max(h for _, h in size.values()) * X.PX + Inches(1.3))))
    prs = Presentation(); prs.slide_width, prs.slide_height = X.SLIDE_W, X.SLIDE_H; blank = prs.slide_layouts[6]; prs.core_properties.title = f'Figures and tables of the article, {name}'; prs.core_properties.author = ''
    sl = prs.slides.add_slide(blank); X.title(sl, f'Figures and tables of the article ({name}), editable', f'Part 1: the {len(order)} figures as PowerPoint shapes at their true size. Part 2: the {len(tabs)} tables; a long table continues on the next slide. Part 3: the charts with their data (right-click a chart, Edit Data). Every figure, table and number is written by the scripts of the review.')
    for n, k in order:
        sl = prs.slides.add_slide(blank); top = X.caption_box(sl, f'Fig. {n}.', txt(P['figures'][k]['caption'])); draw(sl, FIG / f'{k}.svg', top); src = {'problem': 'csr-review/tools/problem_figure.py'}.get(k, 'csr-review/paper/overview_figures.py' if k in ('organisation', 'process', 'classification') else 'csr-review/paper/figures.py'); sl.notes_slide.notes_text_frame.text = f'Drawn by {src} ({k}); converted from csr-review/paper/figures/{k}.svg.'
    pages = 0
    for n, k in tabs:
        t = P['tables'][k]; head = [txt(h) for h, _ in t['cols']]; rel = [w for _, w in t['cols']]; rows = [[txt(c) for c in r] for r in t['rows']]; W = X.SLIDE_W - X.MARGIN * 2; widths = [int(W * r / sum(rel)) for r in rel]; sz = 10 if len(head) < 7 else 9
        need = [max([len(x) for x in re.split(r'[\s-]+', h)] + [max((len(x) for x in re.split(r'[\s-]+', r[j])), default=1) for r in rows if any(r[1:])]) * sz * .6 * 12700 + Inches(.12) for j, h in enumerate(head)]
        if sum(need) < W: fixed = [max(a, b) for a, b in zip(widths, need)]; over = sum(fixed) - W; free = [f - q for f, q in zip(fixed, need)]; widths = [int(f - over * g / (sum(free) or 1)) for f, g in zip(fixed, free)]
        hh = X.row_height(head, widths, sz, True); hs = [X.row_height(r if any(r[1:]) else ['x'], widths, sz) for r in rows]; a, cuts = 0, []
        while a < len(rows):      # the rows of every slide; the last slide of a table holds at least five
            top = caption_end(f'Table {n}', txt(t['caption']) if a == 0 else '', txt(t.get('note', '')) if a == 0 else ''); used, b = hh, a
            while b < len(rows) and used + hs[b] <= X.SLIDE_H - top - X.MARGIN - Inches(.6): used += hs[b]; b += 1
            b = max(b, a + 1); b -= 1 if b < len(rows) and b - a > 1 and not any(rows[b - 1][1:]) else 0; b = len(rows) - 5 if 0 < len(rows) - b < 5 and len(rows) - 5 > a else b; cuts.append((a, b)); a = b
        for a, b in cuts:
            sl = prs.slides.add_slide(blank); top = X.caption_box(sl, f'Table {n}' + ('.' if a == 0 else ' (continued).'), txt(t['caption']) if a == 0 else '', sub=txt(t.get('note', '')) or None if a == 0 else None); X.draw_table(sl, top, head, rows[a:b], widths, [hh] + hs[a:b], sz); tb = sl.shapes[-1].table; pages += 1      # a heading of a group never stands last on a slide
            for i, r in enumerate(rows[a:b], 1):
                if not any(r[1:]): tb.cell(i, 0).merge(tb.cell(i, len(head) - 1)); tb.cell(i, 0).text_frame.paragraphs[0].runs[0].font.bold = True
            sl.notes_slide.notes_text_frame.text = f'Table {n}, rows {a + 1} to {b} of {len(rows)}; written by csr-review/paper/displays.py.'
    C = charts(s); count = 0
    for n, k in order:
        for d in C.get(k, []) + ([None] if k == 'matrix' else []):
            sl = prs.slides.add_slide(blank); top = X.caption_box(sl, f'Fig. {n} with its data.', txt(P['figures'][k]['caption']), size=12); count += 1; chart(sl, d, top) if d else matrix(sl, s['matrix'], top)
    for sl in prs.slides:
        for e in sl._element.iter(qn('a:effectRef')): e.set('idx', '0')      # no shadow, as in the paper
    prs.save(out); print(f'{out.relative_to(ROOT) if out.is_relative_to(ROOT) else out}: {len(prs.slides)} slides; {len(order)} figures, {len(tabs)} tables on {pages} slides, {count} charts with their data')


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1], pathlib.Path(sys.argv[sys.argv.index('--out') + 1]).resolve() if '--out' in sys.argv else HERE / 'build' / sys.argv[1] / 'Figures-and-tables.pptx')
