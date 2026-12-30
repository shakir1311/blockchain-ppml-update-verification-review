#!/usr/bin/env python3
"""Applies the findings of the full audit to the records of the designs: every change with its page and quotation, the state before the change kept in reading/history, every change logged in reading/keyfacts/CORRECTIONS.jsonl. Attacks are not patched here; they come from the new double reading (attacks.py).

A finding of the kind "missing" is applied only where the record really lacks the category (the packets of one part did not show the values of the other parts). Single decisions of Claude, read on the page, stand in MANUAL and SKIP with their reasons.
  show      prints what would be changed
  write     applies it, once
Usage: python3 csr-review/tools/apply_audit.py show"""
import collections, json, pathlib, re, shutil, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent)); import key_facts as K; R = K.R; A = R.OUT / 'audit'; H = R.OUT / 'history'; ld = lambda p: json.loads(p.read_text()); W = sys.argv[1:] == ['write']
SKIP = {('C1313', 'overall reader'): 'the paper contradicts itself on who manages the keys (p. 6, 7); the value "not stated" covers this', ('C1916', 'overall reader'): 'only the holder of the result is named', ('C2956', 'overall reader'): 'the paper contradicts itself (p. 2, 6)', ('C3365', 'overall reader'): 'the upload is readable with the key of the Verifier; the later common key is stated in the text',
        ('N011', 'test'): 'preliminary screening before the training, decided earlier', ('3160', 'grouping'): 'the aggregator inverts the transformation, which therefore conceals nothing from it (p. 10)', ('C0106', 'grouping'): 'the paper calls the moduli non-confidential: an encoding, not a concealment', ('C1946', 'on_chain'): 'the form of the stored updates is not stated; recorded as other', ('C1916', 'platform'): 'Ethereum is named for the design, but no blockchain was run; the table reports the test'}
fin = lambda d, i: R.OUT / d / 'FINAL' / f'{i}.json'; SH = {}; F = {}; E = {}; KY = {}; X = {}; LOG = []
def get(D, i, p): return D.setdefault(i, ld(p))
def log(i, field, before, after, r): LOG.append({'source': 'full audit', 'id': i, 'field': field, 'before': before, 'after': after, 'why': r.get('why', ''), 'page': r.get('page', 0), 'quote': r.get('quote', '')})


def upheld():
    out = []
    for f in sorted((A / 'JUDGED').glob('*.json')):
        x = ld(f)
        for d in x['decisions']:
            if d['decision'] in ('the flag is right', 'both are wrong'):
                m = d['item'].startswith('MISSING'); out.append({**d, 'id': x['id'], 'missing': m, 'field': d['item'].split(': ')[1].split(' (')[0] if m else d['item'].split(':')[0], 'text': d['item'].split(': ', 2)[-1] if m else d['item'].split(': ', 1)[-1]})
    return out
def vocab(t, L):
    t = t.lower(); v = [x for x in L if x != 'other' and x.lower() in t] or [x for x in L if x != 'other' and t.startswith(x.lower()[:14])]; return [x for x in v if not any(x != y and x.lower() in y.lower() for y in v)]


for r in upheld():
    i, k = r['id'], r['field']; q = {'page': r['page'], 'quote': r['quote']}
    if (i, k) in SKIP or k in ('attacks_claimed', 'attacks_tested', 'methods', 'contract secret', 'roles complete', 'on_chain complete', 'criterion 2', 'criterion 3', 'sentence', 'grouping', 'name', 'poisoning'): continue
    f = get(F, i, fin('keyfacts', i))['facts']; e = get(E, i, fin('evidence', i))['facts']
    if k in ('roles', 'on_chain'):
        key, L = (('role', K.ROLE), ('item', K.ITEM))[k == 'on_chain']; v = vocab(r['text'].split(' (')[0], L); have = {x[key] for x in f[k]}
        if r['missing']:
            for c in v or (['other'] if k == 'on_chain' else []):
                if c not in have and not (i == 'C1946' and c == 'updates in plaintext'): row = {key: c, **({'detail': re.sub(r'^.*?\((.*)\)\s*$', r'\1', r['text'])[:160]} if k == 'on_chain' else {}), **q}; f[k].append(row); have.add(c); log(i, k, '(missing)', c, r)
        elif r['correct'].lower().startswith('remove'):
            for c in v: f[k][:] = [x for x in f[k] if x[key] != c]; log(i, k, c, '(removed)', r)
    elif k == 'costs' and r['missing']:
        for c in vocab(re.split(r'[:(]', r['text'])[0], K.COST):
            if c not in {x['cost'] for x in f['costs']}: f['costs'].append({'cost': c, 'value': r['text'].split(': ', 1)[-1][:200], **q}); log(i, k, '(missing)', c, r)
    elif k == 'costs':
        c = vocab(r['text'].split(' (')[0], K.COST)[0]
        for x in f['costs']:
            if x['cost'] == c: log(i, k, x['value'], r['correct'], r); x.update(value=re.sub(r'^latency \(|\)$', '', r['correct']), **q)
    elif k == 'clients': log(i, k, str(f['clients']['largest']), r['correct'], r); f['clients'].update(largest=int(re.sub(r'\D', '', r['correct'].split()[0])), **q)
    elif k in ('iot', 'access', 'combiner'):
        v = {'iot': 'no', 'access': 'public' if 'public' in r['correct'] else 'both', 'combiner': 'smart contract or all blockchain nodes'}[k]; log(i, k, f[k]['value'], v, r); f[k].update(value=v, **q)
        if k == 'combiner': f[k]['detail'] = 'Aggregator Contract A; the nodes assigned by VRF compute the single results'
    elif k == 'confidentiality basis': log(i, k, e['confidentiality']['value'], 'informal argument', r); e['confidentiality'].update(value='informal argument', what=r['correct'].split('informal argument; ')[-1][:200], **q)
    elif k == 'checks' and r['missing']:
        kind = 'quality or poisoning of the update' if 'quality' in r['text'] else 'integrity or origin of the update'; how = 'accuracy or loss on test data' if 'accuracy' in r['text'] else 'hash, signature or commitment'; who = 'the participants' if i in ('C1369', 'C3500') else 'selected validators or committee' if i == '7169' else 'not stated'
        if (kind, how) not in {(x['kind'], x['how']) for x in f['checks']}: f['checks'].append({'kind': kind, 'how': how, 'what': r['why'][:200], 'who': who, 'update_stays_concealed': 'yes', **q}); log(i, k, '(missing)', f'{kind}; {how}; {who}', r)
    elif k == 'checks':
        for x in f['checks']:
            if x['who'] == 'not stated' and x['what'][:40] in r['text']: log(i, k, 'who: not stated', 'blockchain nodes or smart contract', r); x.update(who='blockchain nodes or smart contract')
    elif k == 'limits':
        for x in f['limits']:
            if x['what'][:40] in r['text']: log(i, k, x['aspect'], 'speed or scale', r); x['aspect'] = 'speed or scale'
    elif k in ('adversary', 'compared_with'):
        T = get(SH, i, R.OUT / f'{i}.json')['answers']; T = T['r5']['tables']['Adversary model'] if k == 'adversary' else T['r6']['tables']['The test']
        if k == 'compared_with':
            n = r['text'].split(' (')[0][:120]
            if r['missing'] and not any(x['detail'] == 'compared with' and n.lower()[:18] in x['value'].lower() for x in T): T.append({'detail': 'compared with', 'value': r['text'][:200], **q, 'source': 'audit'}); log(i, k, '(missing)', r['text'][:120], r)
            elif not r['missing']: g = [x for x in T if x['detail'] == 'compared with' and x['value'][:30] in r['text']]; [T.remove(x) for x in g]; log(i, k, r['text'][:120], '(removed)', r)
        else:
            t = r['correct'].split('adversary: ', 1)[-1]; num = re.search(r'number or share: (.*)$', t); num = num.group(1).strip() if num else 'not stated'; num = re.sub(r'^(?:none assumed|no share assumed)[;,]?\s*', '', num) or 'not stated'; beh = 'follows the rules but curious' if re.search(r'curious|infer|deduc|eavesdrop', t) and 'malicious' not in t else 'malicious'; who = re.split(r': (?:malicious|both|follows|curious|compromised)', t)[0].split('; number or share')[0][:140]
            if r['missing']:
                w = set(re.findall(r'[a-z]{5,}', who.lower()))
                if who.lower() not in {x['who'].lower() for x in T} and not any(len(w & set(re.findall(r'[a-z]{5,}', x['who'].lower()))) >= max(2, len(w) - 1) for x in T): T.append({'who': who, 'behaviour': beh, 'how many': num, **q, 'source': 'audit'}); log(i, k, '(missing)', f'{who}: {beh}; {num}', r)
            else:
                g = [x for x in T if r['text'].startswith(x['who'][:40])]
                for x in g[:1]: log(i, k, f"{x['who']}: {x['behaviour']}; {x['how many']}", f'{beh if i == "C2981" else x["behaviour"]}; {num}', r); x.update(**{'how many': num}, **q, **({'behaviour': beh} if i == 'C2981' else {}))
    elif k in ('overhead row', 'poisoning row') and not r['missing']:
        L = e['overheads' if k == 'overhead row' else 'poisoning']; g = [x for x in L if (x.get('what') or x.get('named') or '')[:45] in r['text'] and str(x['value'])[:12] in r['text']]
        if len(g) == 1:
            x = g[0]; b = json.dumps({a: x[a] for a in x if a != 'quote'}, ensure_ascii=False); c = r['correct']; M = {('3077', 0): {}}
            if m := re.search(r'equipment: (.+?)(?:;|$)', c): x['equipment'] = m.group(1)[:80] if m.group(1) != 'not stated' else ''
            if m := re.search(r'clients: (\d+)', c): x['clients'] = int(m.group(1)) if i != 'C1909' else 6
            if i == 'C0287': x['what'] = 'master node election, improved Raft, average over 50 to 250 nodes'
            if i == 'C0653': x['what'] = 'latency of H-FL with blockchain auditing, per communication round'
            if i == 'C3596': x['parameters'] = '3000'
            if i == 'N020': x['what'] = 'decryption of the symmetric keys of 35 local models in the TEE, aggregator'
            if i == 'C1441': x.update(reference_method='FedAvg', reference_value='about 10% (read from Fig. 6(d))')
            if i == '3086': x.update(reference_method='', reference_value='')
            log(i, k, b, json.dumps({a: x[a] for a in x if a != 'quote'}, ensure_ascii=False), r)
        else: print('  row not matched', i, k, len(g), r['text'][:90])
    elif k in ('technique', 'overall reader', 'test', 'tests', 'disclosed', 'platform', 'poisoning row', 'differential privacy'): pass      # below, by hand
    else: print('  not applied:', i, k, r['missing'], r['text'][:80])


# ---- decided by Claude on the page
def man(i, field, before, after, why, page, quote=''): log(i, field, before, after, {'why': why, 'page': page, 'quote': quote})
def key(i): return get(KY, i, fin('keys', i))['facts']
def exam(i): return get(X, i, fin('exam', i))['facts']
key('C2376')['overall'].update(value='another single party', overall_explanation='The central enterprise generates a separate CKKS key pair for each selected enterprise and registers the pairs in the blockchain. It therefore holds all private keys; who else can read them on the ledger is not stated.'); key('C2376')['techniques'][0].update(reader='another single party', party='central enterprise'); man('C2376', 'overall reader', 'every participant', 'another single party', 'separate key pairs, all generated by the central enterprise', 8)
key('C0823')['overall'].update(value='no party alone or by the procedure', overall_explanation='Each enterprise generates its own CKKS key pair and shares only the public key; decryption uses the local private key. How an aggregate formed under different keys is decrypted is not described.'); key('C0823')['techniques'][0].update(reader='no party alone or by the procedure'); man('C0823', 'overall reader', 'several parties only together', 'no party alone or by the procedure', 'each enterprise decrypts with its own key; no joint decryption is described', 4)
for t in key('C0667')['techniques']:
    if t['technique'] == 'secret sharing': t.update(key_origin='one party for all others', origin_party='medical center'); man('C0667', 'key origin', 'the participants themselves', 'one party for all others', 'the medical center splits the data and distributes the shares', 13)
key('C2503')['techniques'][0].update(origin_party='smart contract (matrix Q and noise matrix b)'); man('C2503', 'key origin', 'contract (Q); boss (b)', 'contract (Q and b)', 'Section 5.3: the contract generates both; the boss passes b on in private', 6)
exam('5159')['tests'].append({'test': 'anomaly detection by another method', 'form': 'the protected update itself', 'examiner': 'the other medical centres, by vote', 'disclosed': 'not stated', 'seen_by': '', 'description': 'in part', 'missing_step': 'how the other centres obtain the functional keys with which they evaluate the encrypted batches', 'in_procedure': 'yes', 'assumption': '', 'explanation': 'Before encrypted patient records are accepted for the retraining, the other medical centres validate whether they represent a drift of the data; more than half of them must approve.', 'page': 9, 'quote': 'A drift is forwarded to the blockchain only if over 50% of MCs approve it.'}); man('5159', 'test', 'none', 'validation of the encrypted batches by the other centres', 'the content decides on the acceptance of the training data', 9, 'A drift is forwarded to the blockchain only if over 50% of MCs approve it.')
get(F, 'C1946', fin('keyfacts', 'C1946'))['facts']['on_chain'].append({'item': 'other', 'detail': 'model updates; the form (plaintext or protected) is not stated', 'page': 5, 'quote': 'This blockchain stores model updates generated by participants during the FL process'}); man('C1946', 'on_chain', '(missing)', 'other: model updates, form not stated', 'stated without a form', 5)
for i, p, why in (('C2376', 14, ''),):
    pass
if __name__ == '__main__':
    print(collections.Counter(x['field'] for x in LOG), len(LOG), 'changes in', len({x['id'] for x in LOG}), 'designs')
    if not W: [print(x['id'], x['field'], '|', str(x['before'])[:70], '=>', str(x['after'])[:110]) for x in LOG]; sys.exit()
    J = R.OUT / 'keyfacts/CORRECTIONS.jsonl'
    if 'full audit' in J.read_text(): sys.exit('applied already')
    H.mkdir(exist_ok=True)
    for D, p in ((F, lambda i: fin('keyfacts', i)), (E, lambda i: fin('evidence', i)), (KY, lambda i: fin('keys', i)), (X, lambda i: fin('exam', i)), (SH, lambda i: R.OUT / f'{i}.json')):
        for i, x in D.items():
            if any(l['id'] == i for l in LOG): q = p(i); shutil.copy(q, H / f'{i}-{q.parent.parent.name if q.parent.name == "FINAL" else "sheet"}-before-audit.json'); q.write_text(json.dumps(x, ensure_ascii=False, indent=1))
    with open(J, 'a') as g: [g.write(json.dumps(x, ensure_ascii=False) + '\n') for x in LOG]
    print('written')
