#!/usr/bin/env python3
"""Second title-and-abstract screening of the records excluded (), by Claude Sonnet 5.6 with a decision derived by script; the author reviews and decides.

Why: the assessment for Computer Science Review found designs and surveys missing from the review; the decision log shows that 2,352 of
the 2,780 exclusions were recorded between 23:22 and 23:31, too fast for each record to have been read, and most carry no
reason. Pool: every record the main screening excluded that is (a) a primary or unsure study whose title, abstract or keywords name a
ledger (criteria V9 require one), or (b) a survey that passes the date rule.; agents "must be Sonnet 5.6".

How: each call sends one batch of records (title, year, venue, keywords, abstract; no earlier decision) with GUIDE.md as the system
prompt and a fixed output schema, no tools, model claude-sonnet-5-5 by exact name. The model answers questions and quotes the words that
decide them; this script checks that every quotation is in the record and derives the decision from the answers. Nothing here changes a
decision of the author or the paper.

  prepare            POOL.csv and CALIBRATION.csv (studies whose full-text verdict is known, mixed and blind)
  run SET [--batch N --jobs N --limit N]    SET = calibration | calibration2 | pool; answers in answers-SET/, resumable
  check SET          CHECK-SET.json and RESULT-SET.csv; for the calibration, the agreement with the known verdicts

Usage: python3 csr-review/tools/ledger_rescreen.py prepare | run calibration | check calibration | run pool | check pool
Writes only to csr-review/screening/.
"""
import collections, concurrent.futures as cf, csv, json, os, pathlib, random, re, subprocess, sys

csv.field_size_limit(10 ** 9)
ROOT = pathlib.Path(__file__).resolve().parents[2]
P = ROOT / 'search-ppml'
OUT = ROOT / 'csr-review' / 'screening'
SZK = P / 'evidence' / 'szk-search'
MODEL = 'claude-sonnet-5-5'
ONLY_SONNET = {'ANTHROPIC_DEFAULT_HAIKU_MODEL': MODEL, 'ANTHROPIC_SMALL_FAST_MODEL': MODEL, 'CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC': '1'}   # the command line's own helper calls too
LEDGER = re.compile(r'block-?chain|distributed ledger|smart contract|hyperledger|ethereum|\bledger|\bDLT\b|\bDAG\b|directed acyclic|\btangle\b|'
                    r'web ?3|consensus (mechanism|protocol|algorithm)|proof[- ]of[- ](work|stake|authority|learning|training)|\bNFT|'
                    r'decentrali[sz]ed autonomous', re.I)
ANGLES = ['poisoning', 'malicious or fake participants', 'free riding', 'verification', 'zero-knowledge proofs', 'blockchain']
MECHANISMS = ['differential privacy', 'homomorphic encryption', 'secret sharing or SMPC', 'secure aggregation or masking', 'trusted execution environment',
              'zero-knowledge proofs', 'anonymity or pseudonyms', 'other encryption', 'other']
Y = {'type': 'string', 'enum': ['yes', 'no', 'unsure']}
ITEM = {'type': 'object', 'additionalProperties': False,
        'properties': {'id': {'type': 'string'}, 'type': {'type': 'string', 'enum': ['primary', 'secondary', 'neither', 'unsure']},
                       'learning': Y, 'privacy': Y, 'setting': Y, 'ledger': Y,
                       'angles': {'type': 'array', 'items': {'type': 'string', 'enum': ANGLES}},
                       'mechanisms': {'type': 'array', 'items': {'type': 'string', 'enum': MECHANISMS}},
                       'privacy_quote': {'type': 'string'}, 'ledger_quote': {'type': 'string'}, 'reason': {'type': 'string'}},
        'required': ['id', 'type', 'learning', 'privacy', 'setting', 'ledger', 'angles', 'mechanisms', 'privacy_quote', 'ledger_quote', 'reason']}
SCHEMA = {'type': 'object', 'additionalProperties': False, 'properties': {'records': {'type': 'array', 'items': ITEM}}, 'required': ['records']}
COLS = ['id', 'title', 'year', 'venue', 'doi', 'cited', 'keywords', 'abstract', 'stratum', 'known']


def rows(path):
    return list(csv.DictReader(open(path, encoding='utf-8-sig')))


def norm(t):
    return re.sub(r'[^a-z0-9]+', ' ', (t or '').lower()).strip()


def write(path, data, cols):
    with open(path, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, cols, extrasaction='ignore'); w.writeheader(); w.writerows(data)


def record(m, i, stratum, known=''):
    return {'id': i, 'title': m.get('title', ''), 'year': m.get('year', ''), 'venue': m.get('venue', ''), 'doi': m.get('doi', ''),
            'cited': m.get('cited', ''), 'keywords': m.get('keywords', ''), 'abstract': m.get('abstract', ''), 'stratum': stratum, 'known': known}


def prepare():
    merged = {r['n'].strip(): r for r in rows(P / 'MERGED-RECORDS-2026-10-04.csv')}
    dec = [r for r in rows(P / 'AUTHOR-DECISIONS-2026-10-04.csv') if r['n'].strip() in merged]
    final = {norm(r.get('title')) for r in rows(P / 'FINAL-STUDIES-2026-10-05.csv')}
    text = lambda m: ' '.join((m['title'], m['abstract'], m['keywords']))
    num = lambda s: int(float(s)) if re.fullmatch(r'\d+(\.\d+)?', (s or '').strip()) else 0
    pool = []
    for r in dec:
        m = merged[r['n'].strip()]
        if r['decision'] != 'EXCLUDE' or norm(m['title']) in final:
            continue
        if r['type'] == 'secondary':
            if num(m['year']) >= 2024 or num(m['cited']) >= 100:
                pool.append(record(m, r['n'].strip(), 'survey'))
        elif LEDGER.search(text(m)):
            pool.append(record(m, r['n'].strip(), 'design'))
    write(OUT / 'POOL.csv', pool, COLS)
    ft = {r['id']: r for r in rows(SZK / 'fulltext-assessment' / 'FULLTEXT-DECISIONS-S-ZK-2026-12-08.csv')}
    recs = {str(r.get('n') or r.get('id')).strip(): r for r in rows(SZK / 'SZK-RECORDS-2026-10-12.csv')}
    known = []
    for r in ft.values():
        m = recs.get(str(r['n']).strip())
        if m and (m.get('abstract') or '').strip():
            known.append((r['vetted_decision'] + (':' + r['vetted_code'] if r['vetted_code'] else ''), m, 'szk'))
    for m in merged.values():
        if norm(m['title']) in final:
            known.append(('INCLUDE', m, 'included'))
    rnd = random.Random(20261227)
    pick = [k for k in known if k[0] != 'INCLUDE']
    for src, n in (('szk', 18), ('included', 20)):
        c = [k for k in known if k[0] == 'INCLUDE' and k[2] == src]; pick += rnd.sample(c, min(n, len(c)))
    rnd.shuffle(pick)
    write(OUT / 'CALIBRATION.csv', [record(m, f'C{i:03d}', src, k) for i, (k, m, src) in enumerate(pick, 1)], COLS)
    used = {norm(m['title']) for _, m, _ in pick}          # the fresh set: known eligible studies not seen in the first
    fresh = [k for k in known if k[0] == 'INCLUDE' and norm(k[1]['title']) not in used]; rnd.shuffle(fresh)
    write(OUT / 'CALIBRATION2.csv', [record(m, f'F{i:03d}', src, k) for i, (k, m, src) in enumerate(fresh, 1)], COLS)
    print('fresh calibration', len(fresh), dict(collections.Counter(s for _, _, s in fresh)))
    print('pool', len(pool), dict(collections.Counter(p['stratum'] for p in pool)), '| without abstract', sum(not p['abstract'].strip() for p in pool))
    print('calibration', len(pick), dict(collections.Counter((k, s) for k, _, s in pick)))


def ask(batch, path):
    body = '\n\n'.join(f"<record id=\"{r['id']}\">\nTitle: {r['title']}\nYear: {r['year']}\nVenue: {r['venue']}\nKeywords: {r['keywords']}\nAbstract: {r['abstract']}\n</record>" for r in batch)
    cmd = ['claude', '-p', '--model', MODEL, '--output-format', 'json', '--tools', '', '--strict-mcp-config', '--setting-sources', '',
           '--no-session-persistence', '--system-prompt', (OUT / 'GUIDE.md').read_text(encoding='utf-8'), '--json-schema', json.dumps(SCHEMA)]
    for attempt in (1, 2):
        try:
            p = subprocess.run(cmd, input=f'Screen these {len(batch)} records.\n\n{body}', capture_output=True, text=True, timeout=900, cwd=OUT, env={**os.environ, **ONLY_SONNET})
            d = json.loads(p.stdout); s = d.get('structured_output') or json.loads(d['result'])
            got = {x['id']: x for x in s['records']}
            if set(got) == {r['id'] for r in batch}:
                path.write_text(json.dumps({'model': list((d.get('modelUsage') or {})), 'usage': d.get('usage'), 'records': [got[r['id']] for r in batch]}, ensure_ascii=False, indent=1), encoding='utf-8')
                return 'ok'
            err = f'ids differ: {len(got)} of {len(batch)}'
        except Exception as e:
            err = f'{type(e).__name__}: {str(e)[:120]} {(p.stdout if "p" in dir() else "")[:160]}'
    return err


def run(name, size, jobs, limit):
    data = rows(OUT / f'{name.upper()}.csv'); d = OUT / f'answers-{name}'; d.mkdir(exist_ok=True)
    done = {x['id'] for f in d.glob('*.json') for x in json.loads(f.read_text())['records']}
    todo = [r for r in data if r['id'] not in done][:limit or None]
    batches = [todo[i:i + size] for i in range(0, len(todo), size)]
    print(f'{len(data)} records, {len(done)} done, {len(todo)} to do in {len(batches)} calls', flush=True)
    with cf.ThreadPoolExecutor(jobs) as ex:
        fut = {ex.submit(ask, b, d / f"{b[0]['id']}.json"): b for b in batches}
        for k, f in enumerate(cf.as_completed(fut), 1):
            if f.result() != 'ok' or k % 10 == 0 or k == len(batches):
                print(k, fut[f][0]['id'], f.result(), flush=True)


def decide(a):
    """The decision follows from the answers, in the order of the criteria (V9)."""
    if a['type'] == 'neither': return 'EXCLUDE', 'NOT-A-STUDY'
    if a['learning'] == 'no': return 'EXCLUDE', 'NO-LEARNING'
    if a['privacy'] == 'no': return 'EXCLUDE', 'PRIVACY-INCIDENTAL'
    if a['setting'] == 'no': return 'EXCLUDE', 'NO-NGIOT'
    if a['type'] == 'primary' and a['ledger'] == 'no': return 'EXCLUDE', 'NO-BLOCKCHAIN'
    if a['type'] == 'secondary' and not a['angles'] and a['ledger'] != 'yes': return 'UNSURE', ''     # an abstract seldom lists a survey's topics: its contents page decides (calibration)
    need = ['type', 'learning', 'privacy', 'setting'] + (['ledger'] if a['type'] != 'secondary' else [])
    return ('UNSURE', '') if any(a[k] == 'unsure' for k in need) else ('INCLUDE', '')


def check(name):
    data = {r['id']: r for r in rows(OUT / f'{name.upper()}.csv')}
    ans, models = {}, collections.Counter()
    for f in sorted((OUT / f'answers-{name}').glob('*.json')):
        j = json.loads(f.read_text()); models.update(j['model']); ans.update({x['id']: x for x in j['records']})
    out, bad = [], []
    for i, r in data.items():
        a = ans.get(i)
        if not a: continue
        text = norm(' '.join((r['title'], r['keywords'], r['abstract'])))
        for q in ('privacy_quote', 'ledger_quote'):
            if a[q] and norm(a[q]) not in text: bad.append((i, q, a[q]))
        d, c = decide(a)
        out.append({**r, **{k: a[k] for k in a if k != 'id'}, 'angles': '; '.join(a['angles']), 'mechanisms': '; '.join(a.get('mechanisms', [])), 'decision': d, 'code': c})
    write(OUT / f'RESULT-{name}.csv', out, ['id', 'stratum', 'known', 'decision', 'code', 'type', 'learning', 'privacy', 'setting', 'ledger', 'mechanisms', 'angles', 'reason', 'privacy_quote', 'ledger_quote', 'title', 'year', 'venue', 'doi', 'cited'])
    res = {'records': len(data), 'answered': len(ans), 'models': dict(models), 'quotations not found': bad,
           'decisions': {f'{s} {d} {c}'.strip(): n for (s, d, c), n in sorted(collections.Counter((o['stratum'], o['decision'], o['code']) for o in out).items())}}
    if name.startswith('calibration'):
        t = collections.Counter((o['known'].split(':')[0], o['decision']) for o in out)
        res['known against derived'] = {f'{a} -> {b}': n for (a, b), n in sorted(t.items())}
        res['missed'] = [(o['id'], o['title'][:90], o['code'], o['reason']) for o in out if o['known'] == 'INCLUDE' and o['decision'] == 'EXCLUDE']
    (OUT / f'CHECK-{name}.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    print(json.dumps({**res, 'quotations not found': len(bad)}, ensure_ascii=False, indent=1)); [print('  quote?', b) for b in bad[:8]]


if __name__ == '__main__':
    a = sys.argv[1:]; opt = lambda k, v: int(a[a.index(k) + 1]) if k in a else v
    if a[:1] == ['prepare']: prepare()
    elif a[:1] == ['run']: run(a[1], opt('--batch', 15), opt('--jobs', 6), opt('--limit', 0))
    elif a[:1] == ['check']: check(a[1])
    else: sys.exit(__doc__)
