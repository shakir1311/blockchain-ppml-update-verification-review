#!/usr/bin/env python3
"""Renders the resolved text of make_paper.py: LaTeX in Elsevier's class (two columns, as the journal prints) with its PDF, and Word in one column (as the journal accepts). Long tables are measured row by row and divided so that every piece fills a page."""
import json, pathlib, re, shutil, subprocess, sys
import make_paper as BD
B, HERE = BD.B, BD.HERE; KEY = re.compile(r'@([^;\]\s]+)')
TEX = {'&': r'\&', '%': r'\%', '#': r'\#', '_': r'\_', '~': r'\textasciitilde{}', '–': '--', '—': '---', '“': '``', '”': "''", '’': "'", '×': r'$\times$', '≤': r'$\leq$', '≥': r'$\geq$', '…': r'\ldots{}', '€': r'\euro{}'}
FRONT = json.loads((HERE / 'front.json').read_text()); BIO = json.loads((HERE / 'biographies.json').read_text())      # at most 100 words each, every fact with its source


def tex(s, P):
    """Inline Markdown to LaTeX; mathematics between dollar signs is kept."""
    out = []
    for k, part in enumerate(re.split(r'(\$\$.+?\$\$|\$[^$]+\$|\[@[^\]]+\]|https?://[^\s)\]]+[^\s)\].,;])', s, flags=re.S)):
        if part.startswith('$$'): out.append('\\[' + part[2:-2] + '\\]'); continue
        if part.startswith('$'): out.append(part); continue
        if part.startswith('[@'):
            ks = KEY.findall(part); out.append('~\\cite{' + ','.join(ks) + '}' if ':' not in ks[0] else ' and '.join(refname(k, P, True) for k in ks)); continue
        if part.startswith('http'): out.append('\\url{' + part + '}'); continue
        t = ''.join(TEX.get(c, c) for c in part); t = re.sub(r'\*\*(.+?)\*\*', r'\\textbf{\1}', t); t = re.sub(r'\*(.+?)\*', r'\\textit{\1}', t); t = re.sub(r'`(.+?)`', r'\\texttt{\1}', t); out.append(t)
    return re.sub(r' +~\\cite', r'~\\cite', ''.join(out)).replace('ChandraUmakantham', 'Chandra\\-Umakantham')


def refname(k, P, latex=False):
    kind = k[:3]; n = P['label'].get(k, '??'); word = {'sec': 'Section', 'fig': 'Fig.', 'tab': 'Table'}[kind]; app = str(n).startswith('Appendix')
    if latex: return f'\\hyperref[{k}]{{{n}}}' if app else f'{word}~\\ref{{{k}}}'
    return n if app else f'{word} {n}'


def head(cols): return ' & '.join(f'\\textbf{{{BDtex(h)}}}' for h, _ in cols) + r' \\'
def BDtex(h): return ''.join(TEX.get(c, c) for c in h)
def colspec(t):
    w = [c[1] for c in t['cols']]; tot = sum(w); n = len(w); mid = set(t.get('center', ())); return ''.join(f'>{{{"\\centering" if j in mid else "\\raggedright"}\\arraybackslash}}p{{\\dimexpr {x / tot:.4f}\\textwidth-2\\tabcolsep\\relax}}' for j, x in enumerate(w))


def measure(P):
    """The height of every row, head and note of every table, typeset exactly as it will stand."""
    L = [PRE, r'\begin{document}\onecolumn\newsavebox{\B}\small']
    for k, t in P['tables'].items():
        spec = colspec(t); rows = [head(t['cols'])] + [' & '.join(tex(c, P) for c in r) + r' \\' for r in t['rows']]
        for n, r in enumerate(rows): L.append(f'\\sbox{{\\B}}{{\\parbox{{\\textwidth}}{{{SIZE}\\begin{{tabular}}{{@{{}}{spec}@{{}}}}{r}\\end{{tabular}}}}}}\\typeout{{ROW {k} {n} \\the\\dimexpr\\ht\\B+\\dp\\B\\relax}}')
    L.append(r'\end{document}'); (B / 'measure.tex').write_text('\n'.join(L)); r = subprocess.run(['xelatex', '-interaction=nonstopmode', 'measure.tex'], cwd=B, capture_output=True, text=True, errors='ignore'); H = {}
    for m in re.finditer(r'ROW (\S+) (\d+) ([\d.]+)pt', r.stdout.replace('\n', ' ')): H.setdefault(m.group(1), {})[int(m.group(2))] = float(m.group(3))
    return H


SIZE = r'\fontsize{7.4}{8.9}\selectfont\setlength{\tabcolsep}{2.6pt}'; PAGE = 750
PRE = r'''\documentclass[final,5p,twocolumn]{elsarticle}
\biboptions{numbers,sort&compress}
\usepackage{amsmath,amssymb,booktabs,array,graphicx,xcolor,enumitem,fontspec,microtype}
\usepackage[hyphens]{url}
\usepackage[colorlinks=true,linkcolor=blue!50!black,citecolor=blue!50!black,urlcolor=blue!50!black]{hyperref}
\setmainfont{texgyretermes}[Extension=.otf,UprightFont=*-regular,BoldFont=*-bold,ItalicFont=*-italic,BoldItalicFont=*-bolditalic]\setsansfont{texgyreheros}[Extension=.otf,UprightFont=*-regular,BoldFont=*-bold,ItalicFont=*-italic,BoldItalicFont=*-bolditalic]
\urlstyle{same}\setlist{noitemsep,topsep=2pt,leftmargin=*}\setlength{\emergencystretch}{2em}\raggedbottom
\renewcommand{\topfraction}{.95}\renewcommand{\dbltopfraction}{.95}\renewcommand{\textfraction}{.05}\renewcommand{\floatpagefraction}{.5}\renewcommand{\dblfloatpagefraction}{.5}\setcounter{topnumber}{4}\setcounter{dbltopnumber}{4}\setcounter{totalnumber}{6}
\makeatletter\setlength{\@fptop}{0pt}\setlength{\@dblfptop}{0pt}\makeatother
\journal{Computer Science Review}
\renewcommand{\figurename}{Fig.}'''


def table_tex(k, P, H):
    t = P['tables'][k]; h = H[k]; spec = colspec(t); note = t['note']; nh = 9.5 * (1 + len(note) / 175) if note else 0; pieces, cur, used = [], [], h[0] + 30 + nh; few = sum(h.values()) + 30 + nh <= PAGE
    for n in range(1, len(t['rows']) + 1):
        if cur and used + h[n] + 3.2 > PAGE and not few: pieces.append(cur); cur, used = [], h[0] + 26
        cur.append(n - 1); used += h[n] + 3.2
    pieces.append(cur); out = []
    for q, rows in enumerate(pieces):
        cap = f'\\caption{{{tex(t["caption"], P)}.}}\\label{{tab:{k}}}' if q == 0 else f'\\caption*{{\\textbf{{Table \\ref{{tab:{k}}}}} (continued)}}'
        out.append(f'\\begin{{table*}}[{"!t" if len(pieces) == 1 or q == len(pieces) - 1 else "p"}]\\centering{SIZE}{cap}\n\\begin{{tabular}}{{@{{}}{spec}@{{}}}}\\toprule {head(t["cols"])}\\midrule\n' + '\n'.join((f'\\multicolumn{{{len(t["cols"])}}}{{@{{}}l}}{{{tex(t["rows"][r][0], P)}}} \\\\[2pt]' if t['rows'][r][0].startswith('**') and not any(t['rows'][r][1:]) else ' & '.join(tex(c, P) for c in t['rows'][r]) + r' \\[2.6pt]') for r in rows) + '\n\\bottomrule\\end{tabular}' + (f'\\par\\vspace{{2pt}}\\parbox{{\\textwidth}}{{\\fontsize{{7}}{{8.4}}\\selectfont {tex(note, P)}}}' if note and q == len(pieces) - 1 else '') + '\\end{table*}')
    return '\n'.join(out)


def blocks(txt):
    """The body as (kind, content): heading, table, figure, list, equation or paragraph."""
    out = []
    for b in re.split(r'\n\s*\n', txt.strip()):
        b = b.strip('\n')
        if m := re.match(r'^(#+) (.+?) \{#(sec:[\w-]+)\}\s*$', b): out.append(('head', (len(m.group(1)), m.group(2), m.group(3))))
        elif m := re.match(r'^(#+) (.+)$', b): out.append(('plainhead', (len(m.group(1)), m.group(2))))
        elif m := re.match(r'^:::(table|figure) (\S+)$', b): out.append((m.group(1), m.group(2)))
        elif re.match(r'^(- |\d+\. )', b): out.append(('ol' if b[0].isdigit() else 'ul', [re.sub(r'^(- |\d+\. )', '', x).replace('\n', ' ') for x in re.split(r'\n(?=- |\d+\. )', b)]))
        elif b.startswith('```'): out.append(('verb', b.strip('`').strip().replace('\n', ' ')))
        elif b.startswith('$$'): out.append(('eq', b.strip('$').strip()))
        elif b: out.append(('p', b.replace('\n', ' ')))
    return out


def latex(P, name):
    H = measure(P); L = [PRE + '\n\\usepackage{caption}\\captionsetup{font=footnotesize,labelfont=bf,labelsep=period}\\captionsetup[table]{justification=raggedright,singlelinecheck=false}', '\\begin{document}\\begin{frontmatter}', f'\\title{{{tex(FRONT["title"], P)}}}']
    for a in FRONT['authors']: L.append(f'\\author[1]{{{a["name"]}{chr(92) + "corref{cor1}" if a.get("corresponding") else ""}}}' + (f'\\ead{{{a["email"]}}}' if a.get('email') else ''))
    ab = re.search(r'^# Abstract\s*\n(.+?)(?=^# |\Z)', P['front'], re.M | re.S).group(1).strip(); hi = re.search(r'^# Highlights\s*\n(.+?)(?=^# |\Z)', P['front'], re.M | re.S).group(1).strip(); kw = re.search(r'^# Keywords\s*\n(.+?)(?=^# |\Z)', P['front'], re.M | re.S).group(1).strip()
    L += ['\\cortext[cor1]{Corresponding author.}', f'\\affiliation[1]{{organization={{{FRONT["affiliation"]}}}, city={{Dundee}}, postcode={{DD1 1HG}}, country={{United Kingdom}}}}', '\\begin{abstract}', tex(ab, P), '\\end{abstract}', '\\begin{keyword}', ' \\sep '.join(tex(x.strip(), P) for x in kw.split(';')), '\\end{keyword}\\end{frontmatter}']
    cmd = {1: 'section', 2: 'subsection', 3: 'subsubsection'}; app = False
    for kind, c in blocks(P['text']):
        if kind == 'head':
            d, t, l = c
            if d == 1 and t.startswith('Appendix') and not app: L.append('\\appendix\\setcounter{table}{%d}\\renewcommand{\\thetable}{\\arabic{table}}\\renewcommand{\\thefigure}{\\arabic{figure}}' % sum(1 for x in P['label'] if x.startswith('tab:') )); app = True
            L.append(f'\\{cmd[d]}{{{tex(re.sub(r"^Appendix[^.]*[.:] *", "", t), P)}}}\\label{{{l}}}')
        elif kind == 'plainhead': L.append(f'\\{cmd[c[0]]}*{{{tex(c[1], P)}}}')
        elif kind == 'table': L.append(table_tex(c, P, H))
        elif kind == 'figure': f = P['figures'][c]; s = '*' if f.get('wide') else ''; L.append(f'\\begin{{figure{s}}}[!t]\\centering\\includegraphics[width={f.get("width", 1)}\\{"textwidth" if s else "columnwidth"}]{{figures/{c}.png}}\\caption{{{tex(f["caption"].rstrip("."), P)}.}}\\label{{fig:{c}}}\\end{{figure{s}}}')
        elif kind in ('ul', 'ol'): e = 'itemize' if kind == 'ul' else 'enumerate'; L.append(f'\\begin{{{e}}}' + ''.join('\n\\item ' + tex(x, P) for x in c) + f'\n\\end{{{e}}}')
        elif kind == 'eq': L.append('\\begin{equation}' + c.rstrip(' .') + ('\\,.' if c.rstrip().endswith('.') else '') + '\\end{equation}')
        elif kind == 'verb': L.append('{\\footnotesize\\ttfamily\\raggedright\\hyphenpenalty=10000 ' + ''.join({'"': '\\textquotedbl{}', '*': '*', '&': '\\&', '%': '\\%', '_': '\\_', '#': '\\#'}.get(x, x) for x in c) + '\\par}\\smallskip\n')
        else: L.append(tex(c, P) + '\n')
    L += ['\\begin{thebibliography}{999}\\footnotesize'] + [f'\\bibitem{{{k}}} {tex(BD.reference(k), P)}' for k in P['order']] + ['\\end{thebibliography}'] + ['\\section*{Author biographies}'] + [f'\\noindent\\textbf{{{b["name"]}}} {tex(b["text"], P)}\\par\\medskip\n' for b in BIO] + ['\\end{document}']; d = B / name; d.mkdir(exist_ok=True); (d / 'figures').mkdir(exist_ok=True); [shutil.copy(HERE / f'figures/{k}.png', d / 'figures') for k in P['figures'] if (HERE / f'figures/{k}.png').exists()]
    (d / f'{name}.tex').write_text('\n'.join(L)); r = subprocess.run(['latexmk', '-xelatex', '-interaction=nonstopmode', '-halt-on-error', f'{name}.tex'], cwd=d, capture_output=True, text=True, errors='ignore'); log = (d / f'{name}.log').read_text(errors='ignore'); err = re.findall(r'^! .+(?:\n.+){0,3}', log, re.M)
    print('LaTeX', 'ok' if (d / f'{name}.pdf').exists() and not err else 'FAILED', err[:3], '| pages', re.findall(r'Output written on .*?\((\d+) pages', log.replace('\n', ''))[-1:], '| undefined', len(re.findall(r'undefined', log)), '| overfull >8pt', len([x for x in re.findall(r'Overfull \\hbox \(([\d.]+)pt', log) if float(x) > 8]))


def ranges(ns):
    ns = sorted(ns); out = []; i = 0
    while i < len(ns):
        j = i
        while j + 1 < len(ns) and ns[j + 1] == ns[j] + 1: j += 1
        out.append(str(ns[i]) if i == j else f'{ns[i]}, {ns[j]}' if j == i + 1 else f'{ns[i]}–{ns[j]}'); i = j + 1
    return '[' + ', '.join(out) + ']'


def plain(s, P):
    """Inline Markdown with citations and references as they stand in the Word version."""
    pos = {k: n for n, k in enumerate(P['order'], 1)}
    def c(m): ks = KEY.findall(m.group(0)); return ' and '.join(refname(k, P) for k in ks) if ':' in ks[0] else ranges([pos[k] for k in ks])
    return re.sub(r'\[@[^\]]+\]', c, s)


def word(P, name):
    import docx_out; docx_out.write(P, name, blocks, plain, FRONT, BD.reference)


def all(P, name):
    latex(P, name); (B / f'{name}.md').write_text(plain(P['front'] + '\n\n' + P['text'], P) + '\n\n# References\n\n' + '\n\n'.join(f'[{n}] {BD.reference(k)}' for n, k in enumerate(P['order'], 1)))
    if (HERE / 'docx_out.py').exists(): word(P, name)
