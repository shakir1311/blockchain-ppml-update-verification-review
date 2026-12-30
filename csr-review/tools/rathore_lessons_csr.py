#!/usr/bin/env python3
"""Learns from every read of the CSR paper as Dr Rathore: sorts each correction of the reports in csr-review/paper/reads/ into a lesson of the writing rulebook (.claude/skills/write-as-rathore/LESSONS.md), counts the lessons per read and lists the corrections that no lesson covers, so that a rule is added for them.

The lessons and their patterns are those of scripts/paper_ppml/rathore_lessons.py (the IEEE version, read only). Writes csr-review/paper/reads/LESSONS-COUNTS.md and LESSONS-CORRECTIONS.json.
Usage: python3 csr-review/tools/rathore_lessons_csr.py"""
import collections, importlib.util, json, pathlib, re
ROOT = pathlib.Path(__file__).resolve().parents[2]; R = ROOT / 'csr-review/paper/reads'
s = importlib.util.spec_from_file_location('L', ROOT / 'scripts/paper_ppml/rathore_lessons.py'); L = importlib.util.module_from_spec(s); s.loader.exec_module(L)
def parse(f):
    t = re.sub(r'^### (\d+)\s*$', r'### \1.', re.sub(r'`([A-Z][a-z]+):`', r'\1:', f.read_text(encoding='utf-8')), flags=re.M); out = []      # "- `Kind:`" and "### 7" of reads 2 and 3
    for m in re.finditer(r'(?ms)^(?:### |\*\*)(\d+)\.(?:\*\*)?\s*(.*?)\n(.*?)(?=^(?:### |\*\*)\d+\.|^## |\Z)', t.split('## 3.', 1)[-1] if '## 3.' in t else t):      # "### 7. Section" (since V2) or "**7.**" (the first reads)
        g = lambda k: (re.search(rf'(?ms)^\s*[-*]\s*\**{k}:?\**:?\s*(.*?)(?=^\s*[-*]\s*\**[A-Z][a-z]+:|\Z)', m[3]) or [None, ''])[1].strip()
        if g('Kind') or g('Problem'): out.append({'section': g('Section') or m[2].strip(), 'kind': g('Kind').lower(), 'sentence': g('Sentence'), 'problem': g('Problem'), 'correction': g('Correction'), 'tag': g('Lesson')})
    return out
def main():
    files = sorted(R.glob('RATHORE-*.md'), key=lambda f: f.stat().st_mtime) + sorted(R.glob('V*/reports/RATHORE-READ-*.md'), key=lambda f: f.stat().st_mtime); rows, by = [], collections.OrderedDict()
    for f in files:
        cs = parse(f); name = f.stem.replace('RATHORE-READ-', '').replace('RATHORE-', 'CSR-')
        for c in cs: c['read'], c['lesson'] = name, L.lesson(c); rows.append(c)
        by[name] = collections.Counter(c['lesson'] for c in cs)
    (R / 'LESSONS-CORRECTIONS.json').write_text(json.dumps(rows, indent=1, ensure_ascii=False), encoding='utf-8'); codes = [c for c, _ in L.LESSONS] + sorted({c['lesson'] for c in rows} - {c for c, _ in L.LESSONS} - {'NEW'}) + ['NEW']
    md = ['# Corrections of the reads of the CSR paper as Dr Rathore, by lesson and read', '', 'Written by `csr-review/tools/rathore_lessons_csr.py`; the lessons are the rules of `.claude/skills/write-as-rathore/LESSONS.md`. NEW: no lesson covers the correction yet.', '', '| Lesson | ' + ' | '.join(by) + ' | All |', '|---|' + '---|' * (len(by) + 1)]
    md += [f'| {c} | ' + ' | '.join(str(by[r].get(c, 0)) for r in by) + f' | {sum(by[r].get(c, 0) for r in by)} |' for c in codes if sum(by[r].get(c, 0) for r in by)] + ['| **Total** | ' + ' | '.join(str(sum(v.values())) for v in by.values()) + f' | {len(rows)} |']
    new = [r for r in rows if r['lesson'] == 'NEW']; md += ['', '## Corrections no lesson covers yet', ''] + [f"- {r['read']}, {r['section'][:40]}: {(r['tag'] + ' ' + r['problem'])[:260]}" for r in new] if new else []
    (R / 'LESSONS-COUNTS.md').write_text('\n'.join(md) + '\n', encoding='utf-8'); print(f'{len(rows)} corrections from {len(by)} reads: ' + ', '.join(f'{r} {sum(v.values())}' for r, v in by.items()) + f'; not covered by a lesson: {len(new)}')
if __name__ == '__main__': main()
