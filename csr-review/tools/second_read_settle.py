#!/usr/bin/env python3
"""Applies the settled flags of the second reading to the fact sheets: only what Claude Opus has judged against the page, row by row, never the second reader's word alone.

A decisions file (JSON) holds a list of entries:
  {"id": ID, "row": N, "set": {column: value, ...}, "why": ...}      correct a row (N as numbered by second_read.rows on the sheet as first read)
  {"id": ID, "row": N, "drop": true, "why": ...}                     remove a row
  {"id": ID, "add": "r5", "table": "Attacks", "values": {...}, "page": P, "quote": "...", "why": ...}
  {"id": ID, "answer": "r4", "text": "...", "why": ...}              correct a short answer
  {"id": ID, "row": N, "reject": true, "why": ...}                   the flag is wrong; nothing changes, the reason is logged
  {"id": ID, "match": {row as it stands now}, "table": T, "set": ... or "drop": true, "why": ...}   the same for a row given by its content (third check, consistency passes)
Every value of a fixed list is checked against the list, every new quotation is found on its page. The sheet as first read is kept in
csr-review/reading/history/<ID>-first.json and the row numbers always refer to it, so that a decisions file can be applied once, whole.
Every entry goes to csr-review/reading/second/SETTLED.jsonl.

Usage: python3 csr-review/tools/second_read_settle.py DECISIONS.json [--write]
"""
import collections, json, pathlib, shutil, sys
import reading as R
import second_read as T

H = R.OUT / 'history'; LOG = T.OUT / 'SETTLED.jsonl'


def main():
    D = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding='utf-8')); write = '--write' in sys.argv; by = collections.defaultdict(list); [by[d['id']].append(d) for d in D]; bad = []; n = collections.Counter(); log = []
    done = {json.loads(l)['key'] for l in LOG.read_text().splitlines()} if LOG.exists() else set(); out = {}
    for cid, L in by.items():
        f = R.OUT / f'{cid}.json'; s = json.loads(f.read_text(encoding='utf-8')); first = H / f'{cid}-first.json'; base = json.loads(first.read_text(encoding='utf-8')) if first.exists() else json.loads(f.read_text(encoding='utf-8'))
        num = {k: (q, t, r) for k, q, t, r in T.rows(base)}; cols = {(q, t): dict(c) for q, _, _, tabs in R.FORM[s['kind']] for t, c, _ in tabs}; gone = []
        for d in L:
            key = json.dumps([cid, d.get('row') or d.get('match'), d.get('add'), d.get('answer'), d.get('set'), d.get('values')])
            if key in done: n['already applied'] += 1; continue
            e = {'key': key, **d}
            if d.get('row') or d.get('match'):
                q, t, r = num[d['row']] if d.get('row') else (next(q for q, _, _, tabs in R.FORM[s['kind']] for n, _, _ in tabs if n == d['table']), d['table'], d['match']); e['question'], e['table'], e['before'] = q, t, {k: v for k, v in r.items()}; mine = s['answers'][q]['tables'][t]; at = next((x for x in mine if x == r), None)
                if d.get('reject'): n['rejected'] += 1; log.append(e); continue
                if at is None: bad.append(f'{cid} row {d.get("row") or d.get("match")}: not found as given (changed earlier?)'); continue
                if d.get('drop'): gone.append((mine, at)); n['rows removed'] += 1
                else:
                    for c, v in d['set'].items():
                        allowed = cols[q, t].get(c)
                        if c not in cols[q, t] and c not in ('page', 'quote', 'source'): bad.append(f'{cid} row {d.get("row", d.get("match"))}: no column {c}')
                        if allowed and v not in allowed: bad.append(f'{cid} row {d.get("row", d.get("match"))}: "{v}" is not allowed in {c}')
                    new = {**at, **d['set']}
                    if new.get('quote') and T.found(R.ROOT / s['folder'], new) is False and 'quote' in d['set']: bad.append(f'{cid} row {d.get("row", d.get("match"))}: quotation not on p{new["page"]}')
                    at.update(d['set']); n['rows corrected'] += 1
            elif d.get('add'):
                c = cols[d['add'], d['table']]; v = {**{k: (R.NS if (not a or R.NS in a) else a[-1]) for k, a in c.items()}, **d['values']}
                for k, a in c.items():
                    if a and v[k] not in a: bad.append(f'{cid} add {d["table"]}: "{v[k]}" is not allowed in {k}')
                row = {**v, 'page': d['page'], 'quote': d['quote'], 'source': d.get('source', 'text')}
                if T.found(R.ROOT / s['folder'], row) is False: bad.append(f'{cid} add {d["table"]}: quotation not on p{d["page"]}: {d["quote"][:60]}')
                s['answers'][d['add']]['tables'].setdefault(d['table'], []).append(row); n['rows added'] += 1
            elif d.get('answer'): e['before'] = s['answers'][d['answer']]['answer']; s['answers'][d['answer']]['answer'] = d['text']; n['answers corrected'] += 1
            log.append(e)
        for mine, r in gone: mine[:] = [x for x in mine if x is not r]
        out[cid] = (f, s, first)
    print(dict(n)); print('\n'.join(bad))
    if bad or not write: sys.exit('nothing written' if bad else 'dry run: nothing written')
    H.mkdir(exist_ok=True)
    for cid, (f, s, first) in out.items():
        if not first.exists(): shutil.copy2(f, first)
        f.write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding='utf-8')
    with open(LOG, 'a', encoding='utf-8') as g: [g.write(json.dumps(e, ensure_ascii=False) + '\n') for e in log]
    print('written')


if __name__ == '__main__': main() if len(sys.argv) > 1 else sys.exit(__doc__)
