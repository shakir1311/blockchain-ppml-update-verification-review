#!/usr/bin/env python3
"""Screening with the four questions approved (criteria version 10): Claude Sonnet 5.6 answers and quotes, the script derives the recommendation, the author decides in the screening app.

  q4 SET      asks question 4 alone, for the records of SET that ledger_rescreen.py already screened and that did not fail questions 1 to 3
  run SET     asks all four questions, for a set not screened before (csr-review/screening/SET.csv, columns of POOL.csv)
  check SET   checks every quotation against its record and writes RESULT4-SET.csv, which the app reads; for a calibration set, the agreement

SET = pool | calibration | calibration2 | any new set. Resumable. Model: claude-sonnet-5-5 only.
Usage: python3 csr-review/tools/screen4.py q4 pool --batch 16 --jobs 8
"""
import collections, concurrent.futures as cf, csv, json, os, pathlib, re, subprocess, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import ledger_rescreen as L

OUT = L.OUT
ATTACKS = ['poisoning', 'fake or malicious participants', 'free riding', 'denial of service', 'checking the updates']
Y = {'type': 'string', 'enum': ['yes', 'no', 'unsure']}; T = {'type': 'string'}
Q4 = {'id': T, 'q4': Y, 'attacks': {'type': 'array', 'items': {'type': 'string', 'enum': ATTACKS}}, 'q4_quote': T, 'q4_reason': T}
ALL = {**Q4, 'kind': {'type': 'string', 'enum': ['design', 'survey', 'neither']}, 'q1': Y, 'q2': Y, 'q3': Y, 'q2_quote': T, 'q3_quote': T,
       'mechanisms': {'type': 'array', 'items': {'type': 'string', 'enum': L.MECHANISMS}}, 'reason': T}
COLS = ['id', 'kind', 'stratum', 'known', 'recommend', 'why', 'q1', 'q2', 'q3', 'q4', 'mechanisms', 'attacks', 'reason', 'q4_reason', 'q2_quote', 'q3_quote', 'q4_quote', 'title', 'year', 'venue', 'doi', 'cited']
WHY = {'kind': 'Neither a design nor a survey', 'q1': 'Not a machine learning system for the IoT, edge or next-generation networks', 'q2': 'No privacy method of its own', 'q3': 'No blockchain in it',
       'q4': 'No attack dealt with and no check of the updates'}


def outcome(a):
    """All yes: include. Any no: exclude, and the first no is the reason. Otherwise the full text decides."""
    if a.get('kind') == 'neither': return 'EXCLUDE', 'kind'
    for q in ('q1', 'q2', 'q3', 'q4'):
        if a.get(q) == 'no': return 'EXCLUDE', q
    return ('INCLUDE', '') if all(a.get(q) == 'yes' for q in ('q1', 'q2', 'q3', 'q4')) else ('UNSURE', '')


def from_first_pass(r):
    """Questions 1 to 3 from the answers of the first pass (ledger_rescreen.py), which asked for their parts separately."""
    join = lambda *v: 'no' if 'no' in v else 'yes' if all(x == 'yes' for x in v) else 'unsure'
    led = r['ledger'] if r['type'] != 'secondary' or 'blockchain' not in r['angles'] else 'yes'
    return {'kind': {'primary': 'design', 'secondary': 'survey', 'neither': 'neither'}.get(r['type'], 'design'), 'q1': join(r['learning'], r['setting']), 'q2': r['privacy'], 'q3': led,
            'mechanisms': r.get('mechanisms', ''), 'reason': r['reason'], 'q2_quote': r['privacy_quote'], 'q3_quote': r['ledger_quote']}


def ask(batch, path, fields):
    schema = {'type': 'object', 'additionalProperties': False, 'required': ['records'], 'properties': {'records': {'type': 'array', 'items': {'type': 'object', 'additionalProperties': False, 'properties': fields, 'required': list(fields)}}}}
    body = '\n\n'.join(f"<record id=\"{r['id']}\">\nTitle: {r['title']}\nYear: {r['year']}\nVenue: {r['venue']}\nKeywords: {r['keywords']}\nAbstract: {r['abstract']}\n</record>" for r in batch)
    head = 'Answer question 4 alone (q4, attacks, q4_quote, q4_reason)' if 'q1' not in fields else 'Answer every question'
    cmd = ['claude', '-p', '--model', L.MODEL, '--output-format', 'json', '--tools', '', '--strict-mcp-config', '--setting-sources', '', '--no-session-persistence',
           '--system-prompt', (OUT / 'GUIDE-4Q.md').read_text(encoding='utf-8'), '--json-schema', json.dumps(schema)]
    err = ''
    for _ in (1, 2):
        try:
            p = subprocess.run(cmd, input=f'{head} for each of these {len(batch)} records, in the order given.\n\n{body}', capture_output=True, text=True, timeout=900, cwd=OUT, env={**os.environ, **L.ONLY_SONNET})
            d = json.loads(p.stdout); got = {x['id']: x for x in d['structured_output']['records']}
            if set(got) == {r['id'] for r in batch}:
                path.write_text(json.dumps({'model': list(d['modelUsage']), 'records': [got[r['id']] for r in batch]}, ensure_ascii=False, indent=1), encoding='utf-8'); return 'ok'
            err = f'ids differ: {len(got)} of {len(batch)}'
        except Exception as e: err = f'{type(e).__name__}: {str(e)[:150]}'
    return err


def go(name, mode, size, jobs):
    data = L.rows(OUT / f'{name.upper()}.csv'); d = OUT / f'answers4-{name}'; d.mkdir(exist_ok=True)
    if mode == 'q4':
        first = {r['id']: from_first_pass(r) for r in L.rows(OUT / f'RESULT-{name}.csv')}
        data = [r for r in data if outcome({**first[r['id']], 'q4': 'yes'})[0] != 'EXCLUDE']
    done = {x['id'] for f in d.glob('*.json') for x in json.loads(f.read_text())['records']}; todo = [r for r in data if r['id'] not in done]
    bs = [todo[i:i + size] for i in range(0, len(todo), size)]; print(f'{name}: {len(data)} records for {mode}, {len(todo)} to do in {len(bs)} calls', flush=True)
    with cf.ThreadPoolExecutor(jobs) as ex:
        fu = {ex.submit(ask, b, d / f"{b[0]['id']}.json", Q4 if mode == 'q4' else ALL): b for b in bs}
        for k, f in enumerate(cf.as_completed(fu), 1):
            if f.result() != 'ok' or k % 15 == 0 or k == len(bs): print(k, fu[f][0]['id'], f.result(), flush=True)


def check(name):
    data = L.rows(OUT / f'{name.upper()}.csv'); fp = OUT / f'RESULT-{name}.csv'
    first = {r['id']: from_first_pass(r) for r in L.rows(fp)} if fp.exists() else {}
    a4 = {x['id']: x for f in (OUT / f'answers4-{name}').glob('*.json') for x in json.loads(f.read_text())['records']}; out, bad, wait = [], [], 0
    for r in data:
        a = {**first.get(r['id'], {}), **a4.get(r['id'], {})}
        if not a: continue
        text = L.norm(' '.join((r['title'], r['keywords'], r['abstract']))); bad += [(r['id'], q) for q in ('q2_quote', 'q3_quote', 'q4_quote') if a.get(q) and L.norm(a[q]) not in text]
        rec, why = outcome({**a, 'q4': a.get('q4', 'unsure')}); wait += rec != 'EXCLUDE' and 'q4' not in a
        lst = lambda v: '; '.join(v) if isinstance(v, list) else (v or '')
        out.append({**r, **a, 'recommend': rec, 'why': why, 'q4': a.get('q4', ''), 'mechanisms': lst(a.get('mechanisms')), 'attacks': lst(a.get('attacks'))})
    L.write(OUT / f'RESULT4-{name}.csv', out, COLS)
    res = {'records': len(data), 'waiting for question 4': wait, 'quotations not found': len(bad), 'recommendations': {f'{k} {a} {b}'.strip(): n for (k, a, b), n in sorted(collections.Counter((o['kind'], o['recommend'], o['why']) for o in out).items())}}
    if name.startswith('calibration'):
        kn = [o for o in out if o['known'] == 'INCLUDE']; res['known eligible under version 9'] = {f'{k} {a} {b}'.strip(): n for (k, a, b), n in sorted(collections.Counter((o['kind'], o['recommend'], o['why']) for o in kn).items())}
        res['failed on question 4'] = [(o['id'], o['title'][:80], o['q4_reason']) for o in kn if o['why'] == 'q4']
    (OUT / f'CHECK4-{name}.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8'); print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    a = sys.argv[1:]; opt = lambda k, v: int(a[a.index(k) + 1]) if k in a else v
    if a[:1] in (['q4'], ['run']): go(a[1], a[0], opt('--batch', 16), opt('--jobs', 6))
    elif a[:1] == ['check']: check(a[1])
    else: sys.exit(__doc__)
