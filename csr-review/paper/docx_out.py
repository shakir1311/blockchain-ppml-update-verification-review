#!/usr/bin/env python3
"""The Word version of the CSR paper: one column, numbered sections, real tables with repeated heads, figures, and formulas as Word equations (converted by pandoc). Called by render.py."""
import copy, json, pathlib, re, shutil, subprocess, tempfile, zipfile
from PIL import ImageFont
from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH as AL
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import nsdecls
from docx.oxml import OxmlElement, parse_xml
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor
from lxml import etree
HERE = pathlib.Path(__file__).resolve().parent; B = HERE / 'build'; NAVY = RGBColor(0x13, 0x36, 0x5A); M = '{http://schemas.openxmlformats.org/officeDocument/2006/math}'


def formulas(txts):
    """Every distinct formula as an OMML element, converted in one run of pandoc."""
    fs = list(dict.fromkeys(f for t in txts for f in re.findall(r'\$\$(.+?)\$\$|\$([^$]+)\$', t, re.S) for f in f if f)); d = pathlib.Path(tempfile.mkdtemp(dir=B)); (d / 'f.md').write_text('\n\n'.join(f'F ${f.strip()}$' for f in fs)); subprocess.run(['pandoc', 'f.md', '-o', 'f.docx'], cwd=d, check=True)
    x = etree.fromstring(zipfile.ZipFile(d / 'f.docx').read('word/document.xml')); el = x.findall('.//' + M + 'oMath'); shutil.rmtree(d); assert len(el) == len(fs), (len(el), len(fs)); return dict(zip([f.strip() for f in fs], el))


def runs(p, s, F, size=None, bold=False):
    """Inline Markdown and formulas as runs of a paragraph."""
    for part in re.split(r'(\$[^$]+\$|\*\*.+?\*\*|\*.+?\*)', s):
        if not part: continue
        if part.startswith('$'): p._p.append(copy.deepcopy(F[part[1:-1].strip()])); continue
        b, i = part.startswith('**'), part.startswith('*') and not part.startswith('**'); r = p.add_run(part.strip('*') if b or i else part); r.bold = b or bold or None; r.italic = i or None
        if size: r.font.size = Pt(size)
    return p


def border(cell, **e):
    pr = cell._tc.get_or_add_tcPr(); bs = OxmlElement('w:tcBorders')
    for k in ('top', 'bottom'):
        if k in e: x = OxmlElement(f'w:{k}'); [x.set(qn(f'w:{a}'), v) for a, v in (('val', 'single'), ('sz', str(e[k])), ('color', '000000'))]; bs.append(x)
    pr.append(bs)


def widths(t, P, plain, size, W, margin=.17):
    """Column widths in cm: the given proportions, but never less than the longest word of the column (measured in Times New Roman)."""
    f = [ImageFont.truetype(f'/System/Library/Fonts/Supplemental/Times New Roman{b}.ttf', 100) for b in ('', ' Bold')]; w = [x[1] for x in t['cols']]; body = [r for r in t['rows'] if not (r[0].startswith('**') and not any(r[1:]))]
    cm = lambda s, b: max((f[b].getlength(x) for x in re.split(r'[\s\u2002]+|(?<=[-\u2013/])', re.sub(r'[*$]', '', s)) if x), default=0) / 100 * size * 2.54 / 72
    need = [max([cm(plain(h, P), 1)] + [cm(plain(r[j], P), 0) for r in body]) * 1.04 + margin for j, (h, _) in enumerate(t['cols'])]
    if sum(need) >= W: return [W * x / sum(need) for x in need]
    out = [W * x / sum(w) for x in w]; fixed = set()
    while True:
        low = {j for j in range(len(w)) if j not in fixed and out[j] < need[j]}
        if not low: return out
        fixed |= low; rest = W - sum(need[j] for j in fixed); total = sum(w[j] for j in range(len(w)) if j not in fixed)
        out = [need[j] if j in fixed else rest * w[j] / total for j in range(len(w))]


def table(doc, t, n, P, plain, F):
    c = doc.add_paragraph(style='Caption'); r = c.add_run(f'Table {n}. '); r.bold = True; runs(c, plain(t['caption'], P).rstrip('.') + '.', F); c.paragraph_format.keep_with_next = True; size = 7 if len(t['cols']) > 7 else 8; W = 17.0; w = widths(t, P, plain, size, W); tb = doc.add_table(rows=1, cols=len(w)); tb.alignment = WD_TABLE_ALIGNMENT.CENTER; tb.autofit = False; [setattr(col, 'width', Cm(W * x / sum(w))) for col, x in zip(tb.columns, w)]; tb._tbl.tblPr.append(parse_xml(f'<w:tblCellMar {nsdecls("w")}><w:left w:w="40" w:type="dxa"/><w:right w:w="40" w:type="dxa"/></w:tblCellMar>')); mid = set(t.get('center', ()));      # the grid of the table carries the widths; narrow margins for the many columns
    def fill(row, cells, bold=False):
        for j, (cell, s) in enumerate(zip(row.cells, cells)):
            cell.width = Cm(W * w[j] / sum(w)); p = cell.paragraphs[0]; p.paragraph_format.space_after = p.paragraph_format.space_before = Pt(1); p.paragraph_format.line_spacing = 1; p.alignment = AL.CENTER if j in mid else AL.LEFT; runs(p, plain(s, P), F, size, bold)
        x = OxmlElement('w:cantSplit'); row._tr.get_or_add_trPr().append(x)
    fill(tb.rows[0], [h for h, _ in t['cols']], True); tb.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader')); [border(x, top=10, bottom=6) for x in tb.rows[0].cells]
    for r in t['rows']:
        row = tb.add_row()
        if r[0].startswith('**') and not any(r[1:]): m = row.cells[0].merge(row.cells[-1]); m.text = ''; runs(m.paragraphs[0], plain(r[0], P), F, 8); continue
        fill(row, r)
    [border(x, bottom=10) for x in tb.rows[-1].cells]; p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(10); runs(p, plain(t.get('note', ''), P), F, 7.5)


def write(P, name, blocks, plain, FRONT, reference):
    doc = Document(); s = doc.sections[0]; s.page_width, s.page_height = Cm(21), Cm(29.7); s.left_margin = s.right_margin = Cm(2); s.top_margin = s.bottom_margin = Cm(2.2); st = doc.styles; n = st['Normal']; n.font.name = 'Times New Roman'; n.font.size = Pt(11); n.element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman'); n.paragraph_format.space_after = Pt(6); n.paragraph_format.line_spacing = 1.15
    for k, z in ((1, 14), (2, 12), (3, 11)): h = st[f'Heading {k}']; h.font.name = 'Times New Roman'; h.element.rPr.rFonts.set(qn('w:asciiTheme'), 'Times New Roman') if False else None; h.element.rPr.rFonts.attrib.clear(); [h.element.rPr.rFonts.set(qn(f'w:{a}'), 'Times New Roman') for a in ('ascii', 'hAnsi', 'cs', 'eastAsia')]; h.font.size = Pt(z); h.font.bold = k < 3; h.font.italic = k == 3; h.font.color.rgb = NAVY; h.paragraph_format.space_before = Pt(12 if k == 1 else 8); h.paragraph_format.space_after = Pt(4); h.paragraph_format.keep_with_next = True
    c = st['Caption']; c.font.name = 'Times New Roman'; c.font.size = Pt(9); c.font.bold = False; c.font.italic = False; c.font.color.rgb = RGBColor(0, 0, 0); F = formulas([P['front'], P['text']] + [x for t in P['tables'].values() for r in t['rows'] for x in r])
    p = doc.add_paragraph(); p.alignment = AL.CENTER; r = p.add_run(FRONT['title']); r.bold = True; r.font.size = Pt(17); r.font.color.rgb = NAVY; p = doc.add_paragraph(', '.join(a['name'] + ('*' if a.get('corresponding') else '') for a in FRONT['authors'])); p.alignment = AL.CENTER; p = doc.add_paragraph(FRONT['affiliation'] + ', Dundee DD1 1HG, United Kingdom'); p.alignment = AL.CENTER; mail = next(a['email'] for a in FRONT['authors'] if a.get('email')); p = doc.add_paragraph(f'* Corresponding author. E-mail address: {mail}'); p.alignment = AL.CENTER
    for h in ('Abstract', 'Keywords'):
        b = re.search(rf'^# {h}\s*\n(.+?)(?=^# |\Z)', P['front'], re.M | re.S).group(1).strip(); p = doc.add_paragraph(); r = p.add_run(h + '. '); r.bold = True; runs(p, plain(b, P), F); p.alignment = AL.JUSTIFY
    for kind, c in blocks(P['text']):
        if kind == 'head': d, t, l = c; k = P['label'][l]; doc.add_heading(f'{k}. {re.sub(r"^Appendix[^.]*[.:] *", "", t)}' if str(k).startswith('Appendix') or d == 1 else f'{k} {t}', d)
        elif kind == 'plainhead': doc.add_heading(c[1], c[0])
        elif kind == 'table': table(doc, P['tables'][c], P['label']['tab:' + c], P, plain, F)
        elif kind == 'figure':
            f = P['figures'][c]; p = doc.add_paragraph(); p.alignment = AL.CENTER; p.paragraph_format.keep_with_next = True; p.add_run().add_picture(str(HERE / f'figures/{c}.png'), width=Cm(17 * f.get('width', 1))); q = doc.add_paragraph(style='Caption'); r = q.add_run(f'Fig. {P["label"]["fig:" + c]}. '); r.bold = True; runs(q, plain(f['caption'], P), F); q.paragraph_format.space_after = Pt(10)
        elif kind in ('ul', 'ol'):
            for k, x in enumerate(c, 1): p = doc.add_paragraph(style='List Bullet' if kind == 'ul' else None); p.paragraph_format.left_indent = Cm(.8); p.paragraph_format.first_line_indent = Cm(-.6); runs(p, (f'{k})\u2002' if kind == 'ol' else '') + plain(x, P), F); p.alignment = AL.JUSTIFY
        elif kind == 'eq': p = doc.add_paragraph(); p.alignment = AL.CENTER; p._p.append(copy.deepcopy(F[c]))
        elif kind == 'verb': r = doc.add_paragraph().add_run(c); r.font.name = 'Courier New'; r.font.size = Pt(8.5)
        else: p = runs(doc.add_paragraph(), plain(c, P), F); p.alignment = AL.JUSTIFY
    doc.add_heading('References', 1)
    for k, r in enumerate(P['order'], 1): p = doc.add_paragraph(f'[{k}]\u2002{reference(r)}'); p.paragraph_format.left_indent = Cm(1); p.paragraph_format.first_line_indent = Cm(-1); p.paragraph_format.space_after = Pt(2); p.paragraph_format.line_spacing = 1; [setattr(x.font, 'size', Pt(9)) for x in p.runs]
    doc.add_heading('Author biographies', 1)
    for b in json.loads((HERE / 'biographies.json').read_text()): p = doc.add_paragraph(); p.add_run(b['name']).bold = True; p.add_run(' ' + b['text']); p.alignment = AL.JUSTIFY
    foot = doc.sections[0].footer.paragraphs[0]; foot.alignment = AL.CENTER; r = foot.add_run()
    for t, x in (('begin', None), (None, 'PAGE'), ('end', None)): e = OxmlElement('w:fldChar' if t else 'w:instrText'); e.set(qn('w:fldCharType'), t) if t else setattr(e, 'text', x); r._r.append(e)
    doc.core_properties.author = ', '.join(a['name'] for a in FRONT['authors']); doc.core_properties.title = FRONT['title']; out = B / name / f'{name}.docx'; out.parent.mkdir(exist_ok=True); doc.save(out); print('Word', out.relative_to(HERE), round(out.stat().st_size / 1e6, 1), 'MB')
