#!/usr/bin/env python3
"""Counts which included designs are cited by the related surveys of the CSR paper: the complete title (at most 80 letters, without spaces and punctuation) is looked for in the text of each survey. Writes csr-review/paper/overlap.json.
Usage: scripts/.venv/bin/python csr-review/tools/survey_overlap.py"""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'paper')); import data as D, displays as DP
n = lambda s: re.sub(r'[^a-z0-9]+', '', s.lower()); T = {i: n(D.BIB[i]['title'])[:80] for i in D.IDS}; out = {}
for k in DP.SURV:
    f = D.ROOT / json.loads((D.HERE / 'surveys/O' / f'{k}.json').read_text())['folder']; t = n(''.join(p.read_text(errors='ignore') for p in sorted((f / 'text/pages').glob('page_*.txt')))); out[k] = [i for i, x in T.items() if x in t]
out['any'] = sorted(set(sum(out.values(), []))); (D.HERE / 'overlap.json').write_text(json.dumps(out, indent=1)); print({k: len(v) for k, v in out.items()})
