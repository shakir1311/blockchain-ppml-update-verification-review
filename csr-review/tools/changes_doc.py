#!/usr/bin/env python3
"""The changes of a working draft of the CSR paper against the last delivered version, sentence by sentence, as one printable page for the author's approval: every changed sentence before and after with the changed words marked and the reason of the change, every new sentence, and every removed sentence, each to be accounted for.

Sentences are matched within each section, best pairs first (similarity of at least 0.45); an old sentence without a successor counts as removed, a new one without a predecessor as added.
Reasons come from the logs of the appliers (JSON lists of {"before", "after", "why"}), matched by a run of five words that the change made (present in its new wording and not in its old one). Tables, formulas and the references are left out. Never writes over an existing file.
Usage: python3 csr-review/tools/changes_doc.py OLD.md NEW.md OUT.html [--log LOG.json[,LOG.json …]] [--records CORRECTIONS.json] [--ai FILE.ai-detect.json]
--records lists the corrections of the records ([{id, field, before, after, why, page}]); --ai names the units that the local detectors flag."""
import collections, difflib, html, json, pathlib, re, sys
def sections(md):
    md = re.sub(r'\$\$.*?\$\$|```.*?```', '', md.split('\n# References')[0], flags=re.S); out, cur = {}, 'Front'
    for b in re.split(r'\n\s*\n', md):
        b = b.strip(); m = re.match(r'^#{1,3} (.*?)(?: \{#[^}]+\})?$', b)
        if m: cur = m[1]; continue
        if not b or b.startswith(('|', ':::')): continue
        out.setdefault(cur, []).extend(x.strip() for x in re.split(r'(?<!et al\.)(?<!i\.e\.)(?<!e\.g\.)(?<=[.!?])\s+(?=[A-Z(\[*])', re.sub(r'\s+', ' ', b)) if x.strip())
    return out
def marked(a, b):
    A, B = a.split(), b.split(); o, n = [], []
    for op, i, j, k, l in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        e = lambda w: html.escape(' '.join(w))
        if op == 'equal': o.append(e(A[i:j])); n.append(e(B[k:l]))
        else:
            if j > i: o.append(f'<del>{e(A[i:j])}</del>')
            if l > k: n.append(f'<ins>{e(B[k:l])}</ins>')
    return ' '.join(o), ' '.join(n)
class Why:
    """The reasons of the appliers' logs for a sentence of the built text. Of every log entry, the runs of up to five words of its new wording
    that contain a word the change made (the tokens of the sources, {{…}} and [@…], removed; runs never cross the end of a sentence) are kept;
    an entry belongs to a sentence when one of its runs stands in it, and the reasons of all such entries are joined."""
    NUM = r'\b(?:\d[\d,.]*%?|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen|twenty)\b'
    @staticmethod
    def TOK(s, log=False):
        """Words, counts as '#', and the ends of sentences; in a log, a name or a pointer of the sources becomes '¤', which no run may contain."""
        s = re.sub(r'\b(?:et al|i\.e|e\.g)\.', ' ', s)
        if log: s = re.sub(r'\{\{(?:au|su|sy):[^}]*\}\}|\[@(?:sec|fig|tab):[^\]]*\]', ' ¤ ', re.sub(r'\[@[^\]:]*(?:;\s*@[^\]]*)*\]|\[@=[^\]]*\]', ' ', s)); s = re.sub(r'\{\{[^}]*\}\}', ' # ', s)
        else: s = re.sub(r'\[[\d,\s–-]+\]', ' ', s)
        return re.findall(r"[a-z][a-z'-]*|[#¤]|[.!?;:]", re.sub(Why.NUM, ' # ', s.lower()))
    def __init__(self, logs):
        self.E, self.P = [], []
        for p in (logs or '').split(','):
            if not p: continue
            for x in json.load(open(p)):
                A, B = self.TOK(x.get('before', ''), True), self.TOK(x.get('after', ''), True); ch, go = set(), set()
                for op, i, j, k, l in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
                    if op in ('replace', 'insert'): ch.update(range(k, l))
                    elif op == 'delete': ch.update({k - 1, k})
                    if op in ('replace', 'delete'): go.update(range(i, j))
                gone = {r for q in range(len(A) - 4) if go & set(range(q, q + 5)) and '¤' not in (r := ' '.join(A[q:q + 5])) and A[q][0] != '.' and not any(c in r for c in '.!?;:') and r.count('#') < 2}
                ch |= {z + d for z in ch if 0 <= z < len(B) and B[z] in '.!?;:' for d in (-1, 1)}      # a new full stop marks the words on both sides
                ch = {z for z in ch if 0 <= z < len(B) and B[z][0].isalpha()}      # a run is kept for a changed word, never for a count or a sign alone
                runs, s0 = set(), 0
                for e, w in enumerate(B + ['.']):
                    if w in '.!?':
                        S = [z for z in range(s0, e) if B[z] not in ';:']; n = min(5, len(S))
                        for q in range(len(S) - n + 1 if n else 0):
                            if ch & set(S[q:q + n]) and '¤' not in (r := ' '.join(B[z] for z in S[q:q + n])) and r.count('#') < 2: runs.add(r)
                        s0 = e + 1
                self.E.append((runs, x.get('why', ''), gone)); self.P.append((x.get('before', ''), x.get('after', ''), x.get('why', '')))
    def __call__(self, s, old=None):
        flat = lambda z: ' ' + ' '.join(x for x in self.TOK(z) if x not in '.!?;:') + ' '; w = flat(s); out = []
        for runs, r, _ in self.E:
            if r and r not in out and any(f' {c} ' in w for c in runs): out.append(r)
        if not out and old:      # a change whose new words are names or counts: matched by the words it removed from the old sentence
            v = flat(old); out = [r for _, r, g in self.E if r and any(f' {c} ' in v for c in g)][:3]
        if not out and old and re.sub(r'\W', '', s) == re.sub(r'\W', '', old):      # a change of punctuation alone: the entry whose wording, without its punctuation, stands in both sentences
            A_ = lambda z: re.sub(r'\W', '', re.sub(r'\{\{[^}]*\}\}|\[@[^\]]*\]', '', z)).lower()
            out = [r for b, a, r in self.P if r and a != b and A_(a) and A_(a) in A_(s)][:1]
        if not out and old and re.sub(r'\s*\[[\d,\s–-]+\]', '', s) == re.sub(r'\s*\[[\d,\s–-]+\]', '', old): out = ['the studies that the sentence names are cited (L07)']
        return '; '.join(dict.fromkeys(out))
NORM = lambda s: re.sub(r'\[[\d,\s–-]+\]|' + Why.NUM, '#', s.lower())      # a sentence with its counts and citation lists made equal
def main(old, new, out, log, ai=None, records=None):
    out = pathlib.Path(out)
    if out.exists(): sys.exit(f'{out} exists; a revision takes a new name')
    O, N = sections(pathlib.Path(old).read_text()), sections(pathlib.Path(new).read_text()); why = Why(log)
    rows, gone, new_, cnt = [], [], [], 0
    for sec in list(dict.fromkeys(list(N) + list(O))):
        a, b = O.get(sec, []), N.get(sec, []); sa, sb = set(a), set(b); a2, b2 = [x for x in a if x not in sb], [x for x in b if x not in sa]
        pairs = sorted(((difflib.SequenceMatcher(None, x, y).ratio(), i, j) for i, x in enumerate(a2) for j, y in enumerate(b2)), reverse=True); ui, uj = set(), set()
        for r, i, j in pairs:
            if r < .45 or i in ui or j in uj: continue
            ui.add(i); uj.add(j); x, y = marked(a2[i], b2[j]); rows.append((sec, x, y, why(b2[j], a2[i]) or ('a count or list that follows from the corrections of the records' if records and NORM(a2[i]) == NORM(b2[j]) else '')))
        gone += [(sec, a2[i]) for i in range(len(a2)) if i not in ui]; new_ += [(sec, b2[j], why(b2[j])) for j in range(len(b2)) if j not in uj]
    E = html.escape; td = lambda *c: '<tr>' + ''.join(f'<td>{x}</td>' for x in c) + '</tr>'
    REC = AI = ''
    if records:
        R_ = json.load(open(records)); REC = '<h2>Corrections of the records</h2><p>Each correction was read on the page of the paper; the counts, tables and lists of the text follow from the records.</p><table><tr><th>Study</th><th>Field</th><th>Before</th><th>After</th><th>Reason and page</th></tr>' + ''.join(td(E(r['id']), E(r['field']), E(str(r['before'])), E(str(r['after'])), f'<span class=w>{E(r["why"])} (p. {r.get("page", "–")})</span>') for r in R_) + '</table>'
    if ai:
        U = json.load(open(ai))['units']; F_ = [u for u in U if u['flags']]; tot = collections.Counter(x for u in U for x in u['flags'])
        AI = (f'<h2>Units named by the local detectors</h2><p>The local detectors read {len(U)} units of the draft (the abstract, prose in parts of about 350 words, and the captions); {len(F_)} are flagged by at least one detector ('
              + ', '.join(f'{k} {v}' for k, v in tot.most_common()) + '). The units flagged by more than one detector come first.</p><table><tr><th>Unit</th><th>Words</th><th>Detectors that flag it</th></tr>'
              + ''.join(td(E(u['name']), str(u['words']), E(', '.join(u['flags']))) for u in sorted(F_, key=lambda u: -len(u['flags']))) + '</table>')
    page = f'''<!DOCTYPE html><html lang="en-GB"><head><meta charset="utf-8"><title>Changes for approval</title><style>
body{{font:15px/1.45 Georgia,serif;max-width:1200px;margin:2em auto;padding:0 1em;color:#111}} h1{{font-size:1.5em}} h2{{font-size:1.15em;margin-top:2em}} table{{border-collapse:collapse;width:100%}} td,th{{border:1px solid #bbb;padding:6px;vertical-align:top;text-align:left}} th{{background:#eef2f7}}
del{{background:#fde2e2;text-decoration:line-through}} ins{{background:#dff3df;text-decoration:none}} .s{{color:#555;font-size:.85em;width:12%}} .w{{color:#333;font-size:.85em;width:18%}}
@media print{{@page{{size:auto;margin:14mm}} body{{max-width:none;margin:0;font-size:10.5pt}} table,tr,td{{break-inside:avoid}} th{{background:#fff}} del{{background:#fff;color:#900}} ins{{background:#fff;color:#060;text-decoration:underline}}}}</style></head><body>
<h1>Changes of the working draft against version 3, for approval</h1><p>This page lists every sentence of the running text that the reads changed ({len(rows)}), added ({len(new_)}) or removed ({len(gone)}), section by section. Struck-through words are removed, underlined or green words are new. {'The corrections of the records come first, with their pages; every other change concerns the wording, and its reason names a fact only where the reads found a statement wrong against the paper or the records.' if records else 'No record was changed; a reason names a fact only where the reads found a statement wrong against the paper or the records.'} Nothing is rendered or published before your approval.</p>{REC}
<h2>Changed sentences</h2><table><tr><th>Section</th><th>Version 3</th><th>Working draft</th><th>Reason</th></tr>{"".join(td(f'<span class=s>{E(s)}</span>', x, y, f'<span class=w>{E(w)}</span>') for s, x, y, w in rows)}</table>
<h2>Added sentences</h2><table><tr><th>Section</th><th>Sentence</th><th>Reason</th></tr>{"".join(td(f'<span class=s>{E(s)}</span>', E(x), f'<span class=w>{E(w)}</span>') for s, x, w in new_) or td('none', '', '')}</table>
<h2>Removed sentences</h2><p>Each removal is accounted for in the reason column of the sentence that takes over its content, or here.</p><table><tr><th>Section</th><th>Sentence of version 3</th></tr>{"".join(td(f'<span class=s>{E(s)}</span>', E(x)) for s, x in gone) or td('none', '')}</table>{AI}</body></html>'''
    out.write_text(page, encoding='utf-8'); print(f'{out}: {len(rows)} changed, {len(new_)} added, {len(gone)} removed')
if __name__ == '__main__':
    if len(sys.argv) < 4: sys.exit(__doc__)
    opt = lambda k: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else None
    main(*sys.argv[1:4], opt('--log'), opt('--ai'), opt('--records'))
