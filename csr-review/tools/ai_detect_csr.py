#!/usr/bin/env python3
"""Checks the prose of a built text of the CSR paper with the local open-source AI-text detectors of the IEEE pipeline (scripts/paper_ppml/ai_detect.py), unit by unit.

Units: the abstract; the prose of every subsection in chunks of about 350 words; the captions of the figures of each section (from csr-review/paper/figures.json). Tables, formulas, the highlights, the keywords, the declarations,
the search strings and the references are not scored. Writes NAME.ai-detect.json beside the text and prints the units that a detector flags; a flagged unit is named to the author.
Run with the local checker's environment:  local-checker/.venv/bin/python csr-review/tools/ai_detect_csr.py FILE.md [--fast] [--no-gpt2] [--units]   (--units: list the units only)"""
import json, pathlib, re, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[2]; sys.path.insert(0, str(ROOT / 'scripts/paper_ppml'))
SKIP = re.compile(r'(Highlights|Keywords|References|CRediT|Declaration|Funding|Data availability|Appendix)')
words = lambda t: len(re.findall(r'\w+', t))


FIGS = json.loads((ROOT / 'csr-review/paper/figures.json').read_text())      # the captions of the figures, which the built text names by a marker


def units_of(md):
    out, prose, order, caps, h = [], {}, [], {}, ['', '', '']
    for b in re.split(r'\n\s*\n', re.sub(r'\$\$.*?\$\$|```.*?```', '', md, flags=re.S)):
        b = b.strip()
        if not b: continue
        m = re.match(r'^(#{1,3}) (.*?)(?: \{#[^}]+\})?$', b)
        if m: k = len(m[1]) - 1; h[k:] = [m[2]] + [''] * (2 - k); continue
        if SKIP.match(h[0]) or b.startswith('|'): continue
        if b.startswith(':::figure '): caps.setdefault(h[0], []).append(FIGS.get(b.split()[1], {}).get('caption', '')); continue
        if b.startswith(':::'): continue
        sec = ' | '.join(x for x in h if x)
        c = re.match(r'^!\[(.*?)\]\(|^Table: (.*)$|^\*\*(?:Fig\.|Table) \d+\.\*\* (.*)$', b, re.S)
        if c: caps.setdefault(h[0], []).append(re.sub(r'\s+', ' ', next(x for x in c.groups() if x))); continue
        b = re.sub(r'\$[^$]+\$', 'x', b)
        if sec not in prose: prose[sec] = []; order.append(sec)
        prose[sec].append(b)
    for sec in order:
        ch, cur, n = [], [], 0
        for b in prose[sec]:
            if cur and n + words(b) > 350: ch.append(cur); cur, n = [], 0
            cur.append(b); n += words(b)
        ch += [cur] if cur else []
        for j, c in enumerate(ch, 1):
            t = '\n\n'.join(c)
            if words(t) >= 25: out.append((sec + (f' ({j}/{len(ch)})' if len(ch) > 1 else ''), sec, 'abstract' if sec == 'Abstract' else 'prose', t))
    out += [(f'Captions of {k}', k, 'caption', ' '.join(v)) for k, v in caps.items() if words(' '.join(v)) >= 25]
    return out


def main(path, fast, gpt2, only_units):
    us = units_of(pathlib.Path(path).read_text(encoding='utf-8'))
    if only_units: [print(f'{k:8s} {words(t):5d}  {n}') for n, s, k, t in us]; print(len(us), 'units,', sum(words(t) for *_, t in us), 'words'); return
    import ai_detect as D, ai_detect_version as V
    t0 = time.time(); res = D.score_items([{'name': n, 'text': t} for n, s, k, t in us], pair=D.QWEN if fast else D.FALCON, skip=() if gpt2 else ('gpt2',), clfs=D.DEFAULT_CLFS); rows = []
    for n, s, k, t in us: r = res[n]; fl = D.flags(r) + ([V.gpt2_flag(r)] if gpt2 and V.gpt2_flag(r) else []); rows.append({'name': n, 'kind': k, 'words': words(t), 'scores': r, 'flags': fl})
    out = pathlib.Path(path).with_suffix('.ai-detect.json'); out.write_text(json.dumps({'source': str(path), 'pair': D.QWEN if fast else D.FALCON, 'units': rows, 'flagged': [r['name'] for r in rows if r['flags']], 'seconds': round(time.time() - t0)}, indent=1, ensure_ascii=False))
    for det in ('Binoculars', 'Fast-DetectGPT', 'Desklib-DeBERTa', 'e5-LoRA', 'GPT-2'):
        f = [r['name'] for r in rows if det in r['flags']]; print(f'{det:16s} flags {len(f):3d} of {len(rows)} units' + (': ' + '; '.join(x[:50] for x in f) if f else ''))
    print(f'{out}: {len(rows)} units, {sum(1 for r in rows if r["flags"])} flagged by at least one detector, {round(time.time() - t0)} s')


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1], '--fast' in sys.argv, '--no-gpt2' not in sys.argv, '--units' in sys.argv)
