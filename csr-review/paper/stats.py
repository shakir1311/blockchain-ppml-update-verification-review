#!/usr/bin/env python3
"""Every count of the CSR paper (selection flow, techniques, roles, checks, attacks, costs, quality, limitations) and the rows of its study tables, from the settled facts.
Usage: scripts/.venv/bin/python csr-review/paper/stats.py      prints the numbers and writes build/stats.json"""
import collections, csv, functools, json, re, sys
import data as D
C = collections.Counter; K, R, FACT = D.K, D.R, D.FACT
SHEET = {i: json.loads((R.OUT / f'{i}.json').read_text()) for i in FACT}; T = lambda i, q, t: SHEET[i]['answers'][q]['tables'].get(t, [])
rd = lambda f: list(csv.DictReader(open(D.CSR / f, encoding='utf-8-sig')))
ATT = [('poisoning', 'Poisoning'), ('backdoor', 'Backdoor'), ('privacy attack (inference, inversion)', 'Inference and inversion'), ('fake or malicious participants', 'Sybil or unauthorised participants'), ('free riding', 'Free riding'), ('collusion', 'Collusion'), ('dishonest server', 'Dishonest aggregator'), ('tampering with records', 'Tampering with updates or records'), ('denial of service', 'Denial of service'), ('other', 'Other attacks')]
ROLE = {'records the training': 'Record of the training', 'combines the updates': 'Combination of the updates', 'checks the updates': 'Verification of the updates', 'checks proofs': 'Verification of proofs', 'pays rewards or keeps reputation': 'Rewards or reputation', 'manages identity or access': 'Identity or access control', 'replaces the server': 'Replacement of the server'}
ITEM = {'updates in plaintext': 'Sums of a group in plaintext', 'updates with noise only': 'Updates with noise only', 'encrypted, masked or shared updates': 'Protected updates', 'hash, commitment or address of updates': 'Hash or address of updates', 'global model': 'Global model', 'hash or address of the global model': 'Hash or address of the global model', 'zero-knowledge proofs': 'Zero-knowledge proofs', 'identifiers, keys or signatures of participants': 'Identifiers, keys or signatures', 'reputation, contribution or payment': 'Reputation or payment', 'training data or records': 'Training data or records', 'other': 'Other records'}
DOM = {'healthcare': 'Healthcare', 'vehicles and transport': 'Vehicles and transport', 'industry and manufacturing': 'Industry', 'energy and smart grid': 'Energy and smart grid', 'unmanned aerial vehicles': 'Unmanned aerial vehicles', 'mobile, edge or satellite networks': 'Mobile and edge networks', 'smart home or city': 'Smart home or city', 'agriculture and food': 'Agriculture and food', 'finance and commerce': 'Finance and commerce', 'security monitoring': 'Security monitoring', 'IoT in general': 'IoT in general', 'no particular domain': 'No particular domain'}
ASP = {'hiding the updates': 'Update confidentiality', 'checking the updates': 'Update verification', 'who must be trusted': 'Trust assumptions', 'attacks covered or tested': 'Attack coverage', 'cost on small devices': 'Overhead on constrained devices', 'speed or scale': 'Latency and scalability', 'data stored on the blockchain': 'On-chain data', 'realistic testing': 'Realistic evaluation', 'other': 'Other'}
SCHEME = [('Paillier', r'paillier'), ('CKKS', r'ckks'), ('BFV', r'\bbfv\b'), ('BGV', r'\bbgv\b'), ('DGHV', r'dghv'), ('ElGamal', r'el\s?gamal'), ('commitments', r'commitment scheme'), ('CRT', r'chinese remainder'), ('elliptic curve', r'\becc\b'), ('identity-based', r'identity-based'), ('proxy re-encryption', r'proxy re'), ('matrix-based', r'matrix-based'), ('quaternion-based', r'quaternion'), ('matrix transformation', r'matrix transformation|transformation matri|random matri|random (secret )?matri'), ('Shamir', r'shamir'), ('additive sharing', r'additive (secret )?shar'), ('replicated sharing', r'replicated'), ('function sharing', r'function secret'), ('verifiable sharing', r'verifiable secret|pvss|\bvss\b'), ('SPDZ', r'spdz'), ('garbled circuits', r'garbled'), ('pairwise masks', r'pair-?wise|double[- ]?mask|bonawitz|flamingo|diffie|paired random'), ('Intel SGX', r'\bsgx\b'), ('TrustZone', r'trustzone'), ('AMD SEV', r'\bsev\b'), ('functional encryption', r'functional encryption|function encryption|inner[- ]product'), ('attribute-based encryption', r'attribute|cp-?abe'), ('multi-key', r'multi-?key'), ('threshold encryption', r'threshold|quorum|shamir'), ('split key', r'two-trapdoor|split by secret'), ('AES', r'\baes\b'), ('Pedersen commitments', r'pedersen')]
SHORT = {'homomorphic encryption': 'HE', 'secret sharing or SMPC': 'SMPC', 'masking or secure aggregation': 'masking', 'trusted execution environment': 'TEE', 'zero-knowledge proof': 'ZKP', 'other encryption': 'encryption'}
HOLD = {'each participant holds its own share or key': 'shares held by several participants', 'the participants share one key': 'key shared by the participants', 'a trusted authority or key server': 'key held by an authority', 'the combining party': 'key held by the combining party', 'another named party': 'key held by another party', 'nobody': 'no party can decrypt', K.NS: 'key holder not stated'}
COMB = {'central server or cloud': 'Server', 'edge or fog servers': 'Edge servers', 'smart contract or all blockchain nodes': 'Contract or all nodes', 'elected leader, miner or committee of the blockchain': 'Elected nodes', 'the participants themselves': 'Participants', 'enclave': 'Enclave', 'other': 'Other', K.NS: 'Not stated'}
HOW = {'zero-knowledge proof': 'zero-knowledge proof', 'hash, signature or commitment': 'hash or signature', 'accuracy or loss on test data': 'accuracy', 'distance, similarity or clustering of updates': 'similarity', 'norm or range of the update': 'norm', 'reputation or past behaviour': 'reputation', 'recomputation or comparison of results': 'comparison of results', 'attestation of an enclave': 'attestation', 'other': 'other test'}
KIND = {'quality or poisoning of the update': 'Quality', 'correct training': 'Training', 'correct aggregation': 'Aggregation', 'integrity or origin of the update': 'Integrity'}
PLAT = {'Ethereum': 'Ethereum', 'Hyperledger Fabric': 'Fabric', 'FISCO BCOS': 'FISCO BCOS', 'other named platform': 'Other platform', 'own implementation or simulation': 'Own implementation', 'no blockchain was run': 'Not run', K.NS: 'Not stated'}
COST = {'computation time': 'time', 'communication volume': 'communication', 'latency': 'latency', 'throughput': 'throughput', 'gas or fees': 'gas', 'storage or memory': 'storage', 'energy': 'energy'}


FORM_S = {'the protected update itself': 'on the protected update', 'a proof about the concealed update': 'by proof', 'the update inside an enclave': 'in an enclave', 'a projection, hash, sign or selected part of the update': 'on a reduced version', 'a copy of the update with noise': 'on a noise-perturbed copy', 'sums of several updates': 'on group sums', 'the readable update': 'on the readable update', 'the update before its concealment, at the participant': 'before concealment', 'information other than the update': 'on other information', 'not explained': 'form not explained'}
TEST_S = {'accuracy or loss of the model': 'Accuracy', 'similarity or distance to a reference': 'Similarity', 'similarity or distance between updates': 'Similarity', 'norm or range': 'Norm', 'anomaly detection by another method': 'Anomaly detection', 'reputation or past behaviour': 'Reputation', 'value reported by the participant': 'Reported value', 'other': 'Other test'}
HOW_S = {'zero-knowledge proof': 'proof', 'hash, signature or commitment': 'hash or signature', 'accuracy or loss on test data': 'accuracy test', 'distance, similarity or clustering of updates': 'similarity', 'norm or range of the update': 'norm', 'reputation or past behaviour': 'reputation', 'recomputation or comparison of results': 'repetition', 'attestation of an enclave': 'attestation', 'other': 'other means'}
def content_cell(i):
    out = {}
    for t in sorted(D.content(i), key=lambda t: [f for f, _ in D.FORM].index(t['form'])): out.setdefault((FORM_S[t['form']], '' if D.whole(t) or t['form'] == 'not explained' else ', optional' if t['in_procedure'] == 'optional' else ', in part'), []).append(TEST_S[t['test']])
    c = '; '.join(', '.join(dict.fromkeys(v)) + f' ({f}{d})' for (f, d), v in list(out.items())[:3]); return c[:1] + c[1:].replace('; S', '; s').replace('; A', '; a').replace('; N', '; n').replace('; R', '; r').replace('; O', '; o').replace(', S', ', s').replace(', A', ', a').replace(', N', ', n') if c else 'None'


WHO_T = {'shares held by several participants': 'several participants jointly', 'key shared by the participants': 'every participant', 'key held by an authority': 'an authority', 'key held by the combining party': 'the combining party', 'key held by another party': 'another party', 'no party can decrypt': 'no party', 'key holder not stated': 'not stated'}
READER = {'no party alone or by the procedure': 'No party', 'several parties only together': 'Several parties jointly', 'every participant': 'Every participant', 'the combining party': 'The combining party', 'a trusted authority': 'An authority', 'another single party': 'Another party', 'only the enclave': 'Only the enclave', 'not stated': 'Not stated'}
ATT_T = {'Inference and inversion': 'Inference', 'Sybil or unauthorised participants': 'Sybil', 'Tampering with updates or records': 'Tampering', 'Dishonest aggregator': 'Dishonest aggregator'}


def judged(have):
    """The reports whose full text was judged by the criteria and excluded, and which therefore have no fact sheet (the papers of OPEN-REST-60.json)."""
    T = {x['id']: x for x in rd('screening/VENUE-RANKS.csv')}; L = json.loads((D.CSR / 'screening/OPEN-REST-60.json').read_text()); return {i: {'id': i, 'kind': 'design', 'title': T[i]['title'], 'facts': {}} for i in L if i not in have and (R.OUT / 'criteria/FINAL' / f'{i}.json').exists()}


def flow():
    """The PRISMA numbers, from the exports and the records of screening and full-text assessment."""
    M, S = D.sys.modules.get('merge_search') or __import__('merge_search'), __import__('search_strings'); c = json.loads((D.CSR / 'search/COUNTS.json').read_text()); key = lambda x: {k for k in (M.doi(x.get('doi') or ''), S.norm(x['title'])) if k}
    Q = [x for x in rd('search/RECORDS.csv') if not x['set_aside']]; A = rd('screening/ALL.csv'); VR = {x['id']: x for x in rd('screening/VENUE-RANKS.csv')}; aside = json.loads((D.CSR / 'papers/SET-ASIDE.json').read_text()); qk = set().union(*[key(x) for x in Q])
    read = {f.stem: json.loads(f.read_text()) for f in R.OUT.glob('*.json') if f.stem != 'AUTHOR-READING'}; read = {i: s for i, s in read.items() if s['kind'] == 'design'}; read.update(judged(read)); inA = {a['id'] for a in A}
    doi = lambda i: (VR.get(i) or {}).get('doi') or (D.BIB.get(i) or {}).get('doi', ''); early = [x for x in A if not key(x) & qk] + [i for i in read if i not in inA and not key({'doi': doi(i), 'title': read[i]['title']}) & qk]
    idx = set().union(*[key(x) for x in A], *[key({'doi': doi(i), 'title': s['title']}) for i, s in read.items()]); second = sum(x['kind'] == 'survey' for x in Q) + sum(x['kind'] == 'design' and not key(x) & idx for x in Q)
    cand = set(VR) | set(read) | set(aside); un = [i for i in cand - set(read) - set(aside)]; ranked = [i for i in un if D.V.venue(i)[0]]; res = D.F.results(); why = C(); inc = 0
    for i, s in read.items():
        k, _, w = D.F.recommend(s, res)
        if k == 'include' and i in FACT: inc += 1
        else: why[re.match(r'Criterion (\d)', w).group(1) if w.startswith('Criterion') else '?'] += 1
    f = {'scopus': c['scopus: exported'], 'ieee': c['ieee: exported'], 'wos': c['wos: exported'], 'earlier': len(early), 'duplicates': c['scopus: exported'] + c['ieee: exported'] + c['wos: exported'] - c['unique records'], 'not_paper': c['set aside: not a paper'], 'outside': 2224 if False else next(v for k, v in c.items() if k.startswith('set aside: IEEE')),
         'surveys': second, 'candidates': len(cand), 'venue_out': len(un) - len(ranked), 'not_retrieved': len(aside) + len(ranked), 'read': len(read), 'included': inc, 'reasons': dict(sorted(why.items()))}
    f['identified'] = f['scopus'] + f['ieee'] + f['wos'] + f['earlier']; f['screened'] = f['identified'] - f['duplicates'] - f['not_paper'] - f['outside']; f['abstract_out'] = f['screened'] - f['surveys'] - f['candidates']; f['sought'] = f['candidates'] - f['venue_out']
    assert f['sought'] - f['not_retrieved'] == f['read'], f; assert sum(why.values()) + inc == f['read'], f; assert f['screened'] == len(Q) + len(early), f; return f


PRIV = 'privacy attack (inference, inversion)'
def claimed(i): return {a['attack'] for a in FACT[i]['attacks_claimed']}
def quality_checks(f): return [c for c in f['checks'] if c['kind'] == 'quality or poisoning of the update']
def quality(i):
    """Five appraisal questions, answered yes, partly or no (na: no such claim) from the settled facts, the evidence and the fact sheet."""
    f = FACT[i]; adv = [r for r in T(i, 'r5', 'Adversary model') if r['behaviour'] != K.NS]; num = [r for r in adv if r['how many'].strip().lower() not in ('', K.NS)]
    cl = claimed(i) - {PRIV}; te = D.attacks(f); done = cl & te; conf = D.EVID[i]['confidentiality']['value']; base = {r['value'] for r in T(i, 'r6', 'The test') if r['detail'] == 'compared with' and r['value'].strip().lower() not in ('', K.NS, 'none')}
    return ('yes' if num else 'partly' if adv else 'no', 'yes' if conf == 'formal proof' or PRIV in te else 'partly' if conf == 'informal argument' else 'no', 'na' if not cl else 'yes' if done == cl else 'partly' if done else 'no', 'yes' if base and f['data_sets'] else 'partly' if base or f['data_sets'] else 'no', 'yes' if f['code']['value'] == 'linked' and f['clients']['largest'] else 'partly' if f['code']['value'] == 'linked' or f['clients']['largest'] else 'no')


def schemes(f, only=None):
    """The concealing schemes in a few words: the named scheme where the paper names one, else the technique."""
    out = []
    for fam in dict.fromkeys(t[0] for t in D.techniques(f['id'])):
        T_ = [t for t in D.techniques(f['id']) if t[0] == fam]; s = list(dict.fromkeys(n for t in T_ for n, p in SCHEME if re.search(p, t[2], re.I))); t = SHORT[fam]; un = all('not specified' in x[1] for x in T_)
        if fam == 'homomorphic encryption': s = [x for x in s if x in ('Paillier', 'CKKS', 'BFV', 'BGV', 'DGHV', 'ElGamal', 'commitments', 'CRT', 'elliptic curve', 'identity-based', 'proxy re-encryption', 'matrix-based', 'quaternion-based')] + [y for x, y in (('multi-key', 'multi-key'), ('threshold encryption', 'threshold decryption'), ('split key', 'split key')) if x in s][:1]
        if fam == 'masking or secure aggregation': s = ['protocol not specified'] if un else [x for x in s if x == 'pairwise masks']; t = 'secure aggregation' if un else 'masking'
        if fam == 'trusted execution environment': s = [x for x in s if x in ('Intel SGX', 'TrustZone', 'AMD SEV')]
        if fam == 'secret sharing or SMPC': s = ['protocol not specified'] if un else [x for x in s if 'shar' in x or x in ('Shamir', 'SPDZ')]; t = 'SMPC' if un else 'secret sharing'
        if fam == 'other encryption': s = [x for x in s if x in ('functional encryption', 'CRT', 'matrix transformation')]
        s = [x.replace(' sharing', '') if fam == 'secret sharing or SMPC' else x for x in s]; out.append(f'{t} ({", ".join(s[:3])})' if s else t)
    return out


CELL = {'No particular domain': 'General', 'Vehicles and transport': 'Vehicles', 'Mobile and edge networks': 'Edge networks', 'Energy and smart grid': 'Energy', 'Smart home or city': 'Smart city', 'Agriculture and food': 'Agriculture', 'Finance and commerce': 'Finance', 'Security monitoring': 'Security', 'IoT in general': 'IoT',
        'Several parties jointly': 'Several jointly', 'The combining party': 'Combining party', 'Contract or all nodes': 'All nodes', 'Own implementation': 'Own', 'Other platform': 'Other'}
SHORT_T = [('Sybil or malicious nodes', 'malicious participants'), ('sybil or malicious nodes', 'malicious participants'), ('Sybil and malicious participants', 'malicious participants'), ('denial of service', 'DoS'), ('Denial of service', 'DoS'), ('dishonest aggregator', 'aggregator'), ('Dishonest aggregator', 'Aggregator'), ('other attacks', 'other'), ('Other attacks', 'Other'), ('hash or signature', 'hash'), ('threshold decryption', 'threshold'), ('ommunication', 'omm.'), ('protocol not specified', 'not specified')]
def short(c):
    c = CELL.get(c, c)
    for a, b in SHORT_T: c = c.replace(a, b)
    return c[:1].upper() + c[1:] if c else c
def row(i):
    """One row of a study table, the same columns for every group."""
    f = FACT[i]; hold = READER[D.OVERALL[i]]
    oth = {}; [oth.setdefault(KIND[c['kind']], []).append(HOW_S[c['how']]) for c in f['checks'] if KIND[c['kind']] != 'Quality']; ch = '; '.join(f'{k}: {", ".join(dict.fromkeys(oth[k]))}' for k in ('Training', 'Aggregation', 'Integrity') if k in oth) or 'None'; at = [n for a, n in ATT if a in D.attacks(f)]; co = list(dict.fromkeys(COST[c['cost']] for c in f['costs'])); pl = PLAT[f['platform']['value']]; ac = f['access']['value']
    return {'id': i, 'cells': [short(c) if k else c for k, c in enumerate([f'{D.cite_name(i)} ({D.year(i)}) [@{i}]', DOM[f['domain']['value']], (lambda x: x if x.isupper() else x[0].upper() + x[1:])('; '.join(schemes(f))), hold, COMB[f['combiner']['value']], CELL.get(pl, pl) + ('' if ac == K.NS else f', {ac}'), content_cell(i), ch, ', '.join(ATT_T.get(a, a) if k == 0 else ATT_T.get(a, a)[0].lower() + ATT_T.get(a, a)[1:] for k, a in enumerate(at)).replace('sybil', 'Sybil') if at else 'None', ', '.join(co).capitalize() if co else 'None'])]}


HEAD = [('Study', 1.3), ('Domain', .85), ('Concealing technique', 1.15), ('Who could read an update', .85), ('Combining party', .85), ('Blockchain', .95), ('Examination of the content', 1.45), ('Other verification', 1.35), ('Attacks evaluated', 1.0), ('Overhead measured', 1.0)]


HEAD2 = [('Study', 1.5), ('Year', .32), ('Domain', .62), ('Scheme', 1.12), ('Read by', .72), ('Combined by', .76), ('Platform', .56), ('Examination of the content', 1.62), ('Also verified', .55), ('Attacks evaluated', 1.25)]
DOM2 = {'No particular domain': 'General', 'Vehicles and transport': 'Vehicles', 'Mobile and edge networks': 'Networks', 'Energy and smart grid': 'Energy', 'Smart home or city': 'City', 'Agriculture and food': 'Farming', 'Finance and commerce': 'Finance', 'Security monitoring': 'Security', 'IoT in general': 'IoT', 'Unmanned aerial vehicles': 'UAVs', 'Healthcare': 'Health', 'Industry': 'Industry'}
READ2 = {'No party': 'No party', 'Several parties jointly': 'Jointly', 'Every participant': 'Participants', 'The combining party': 'Combiner', 'An authority': 'Authority', 'Another party': 'Other party', 'Only the enclave': 'Enclave', 'Not stated': 'n.s.'}
COMB2 = {'Server': 'Server', 'Edge servers': 'Edge server', 'Contract or all nodes': 'All nodes', 'Elected nodes': 'Elected', 'Participants': 'Participants', 'Enclave': 'Enclave', 'Not stated': 'n.s.'}
OTHER_COMB = {'6266': 'Requester', '5944': 'Requester', 'C0749': 'Requester', 'N011': 'Publisher', 'C0123': 'Aggregator', 'C3199': 'Aggregators', '5159': 'Requester', 'C1601': 'FL nodes'}      # the party that the paper names where it is neither a server, a node nor a participant
PLAT2 = {'Ethereum': 'Eth.', 'Fabric': 'HLF', 'FISCO BCOS': 'FISCO', 'Other platform': 'other', 'Own implementation': 'own', 'Not run': 'none', 'Not stated': 'n.s.'}
FORM2 = {'the protected update itself': 'protected', 'a proof about the concealed update': 'proof', 'the update inside an enclave': 'enclave', 'a projection, hash, sign or selected part of the update': 'reduced', 'a copy of the update with noise': 'noisy', 'sums of several updates': 'sums', 'the readable update': 'readable', 'the update before its concealment, at the participant': 'own test', 'information other than the update': 'other data', 'not explained': 'unexplained'}
TEST2 = {'accuracy or loss of the model': 'Accuracy', 'similarity or distance to a reference': 'Similarity', 'similarity or distance between updates': 'Similarity', 'norm or range': 'Norm', 'anomaly detection by another method': 'Anomaly', 'reputation or past behaviour': 'Reputation', 'value reported by the participant': 'Reported', 'other': 'Other'}
def exam2(i):
    out = {}
    for t in sorted(D.content(i), key=lambda t: [f for f, _ in D.FORM].index(t['form'])): out.setdefault(FORM2[t['form']] + ('' if D.whole(t) or t['form'] == 'not explained' else '†'), []).append(TEST2[t['test']])
    c = '; '.join(', '.join(dict.fromkeys(v)) + f' ({f})' for f, v in out.items()); return c[:1] + re.sub(r'(?<=[;,] )[A-Z]', lambda m: m[0].lower(), c[1:]) if c else '–'
def scheme2(i):
    """The scheme alone where the group already names the technique, both where techniques are combined."""
    L = schemes(FACT[i]); up = lambda x: x if x.isupper() else x[:1].upper() + x[1:]; g = D.GROUP[i]
    if g == 'comb': return up('; '.join(L)).replace('threshold decryption', 'threshold').replace('protocol not specified', 'n.s.').replace('pairwise masks', 'pairwise').replace('secure aggregation (n.s.)', 'secure aggregation')
    x = L[0]; m = re.search(r'\((.*)\)$', x); inner = m[1] if m else ''; return up(inner.replace('threshold decryption', 'threshold').replace('protocol not specified', 'not specified').replace('matrix transformation', 'random matrices')) if inner else {'he': 'Not named', 'mask': 'Masks', 'share': 'Not named', 'tee': 'Not named', 'other': 'Not named'}[g]
def brief(i):
    """One short row of the group tables."""
    f = FACT[i]; kinds = D.kinds(f); at = [a for a, _ in ATT if a in D.attacks(f)]; nm = {'poisoning': 'poisoning', 'backdoor': 'backdoor', 'privacy attack (inference, inversion)': 'inference', 'fake or malicious participants': 'Sybil', 'free riding': 'free riding', 'collusion': 'collusion', 'dishonest server': 'aggregator', 'tampering with records': 'tampering', 'denial of service': 'DoS', 'other': 'other'}; a = ', '.join(nm[x] for x in at); c = COMB[f['combiner']['value']]
    return [f'{D.cite_name(i)} [@{i}]', str(D.year(i)), DOM2[DOM[f['domain']['value']]], scheme2(i), READ2[READER[D.OVERALL[i]]], OTHER_COMB.get(i, 'Other') if c == 'Other' else COMB2[c], PLAT2[PLAT[f['platform']['value']]], exam2(i), ' '.join(k for k, v in (('Tr', 'correct training'), ('Ag', 'correct aggregation'), ('In', 'integrity or origin of the update')) if v in kinds) or '–', a[:1].upper() + a[1:] if a else '–']


@functools.lru_cache
def stats():
    F_ = FACT.values(); n = len(FACT); s = {'n': n, 'flow': flow()}; H = D.having; q = lambda t: len(H(t))
    s['years'] = dict(sorted(C(D.year(i) for i in FACT).items())); dc = C(DOM[f['domain']['value']] for f in F_); s['domains'] = [(k, v) for k, v in dc.most_common() if k != 'No particular domain'] + [('No particular domain', dc['No particular domain'])]
    s['iot'] = q(lambda f: f['iot']['value'] == 'yes'); s['methods'] = C(m for f in F_ for m in D.concealing(f)); s['groups'] = {k: len(v) for k, v in D.MEMBERS.items()}; s['dp'] = q(lambda f: any(m['method'] == 'differential privacy' for m in f['methods']))
    s['roles'] = [(ROLE[k], v) for k, v in C(r for f in F_ for r in {x['role'] for x in f['roles']}).most_common()]; s['on_chain'] = [(ITEM[k], v) for k, v in C(r for f in F_ for r in {x['item'] for x in f['on_chain']}).most_common() if k != 'other']
    s['roles'] = sorted([(k, v) for k, v in s['roles'] if k != 'Combination of the updates'] + [('Combination of the updates', sum(COMB[f['combiner']['value']] in ('Contract or all nodes', 'Elected nodes') for f in F_))], key=lambda x: -x[1])
    s['combiner'] = C(COMB[f['combiner']['value']] for f in F_); s['access'] = C(f['access']['value'] for f in F_); s['platform'] = C(PLAT[f['platform']['value']] for f in F_); s['arrangement'] = C(f['arrangement']['value'] for f in F_)
    s['kinds'] = C(k for f in F_ for k in D.kinds(f)); cl = C(a for i in FACT for a in claimed(i)); te = C(a for f in F_ for a in D.attacks(f)); s['attacks'] = [(nm, cl[a], te[a]) for a, nm in ATT]; s['no_attack'] = q(lambda f: not D.attacks(f)); s['no_cost'] = q(lambda f: not f['costs'])
    s['holders'] = C(READER[D.OVERALL[i]] for i in FACT); s['key_origin'] = C(o for i in FACT for o in {t['key_origin'] for t in D.KEYS[i]['techniques']})
    qc = {i: quality_checks(FACT[i]) for i in FACT}; yes = [i for i, c in qc.items() if any(x['update_stays_concealed'] == 'yes' for x in c)]; reads = [i for i, c in qc.items() if c and i not in yes and any(x['update_stays_concealed'].startswith(('no,', 'the update')) for x in c)]; unex = [i for i, c in qc.items() if c and i not in yes and i not in reads and any(x['update_stays_concealed'] == 'not explained' for x in c)]
    rest = [i for i, c in qc.items() if c and i not in yes + reads + unex]; s['quality_concealed'], s['quality_reads'], s['quality_unexplained'], s['quality_aggregate'] = map(len, (yes, reads, unex, rest)); s['quality_any'] = sum(bool(c) for c in qc.values()); s['_yes'], s['_reads'], s['_unex'], s['_agg'] = yes, reads, unex, rest
    s['content'] = sum(bool(D.content(i)) for i in FACT); s['xclass'] = {k: sum(v == k for v in D.XCLASS.values()) for k, _ in D.CLASS}
    rows = [('Homomorphic encryption', 'homomorphic encryption'), ('Masking', 'masking or secure aggregation'), ('Secret sharing and SMPC', 'secret sharing or SMPC'), ('Trusted execution environment', 'trusted execution environment'), ('Other encryption', 'other encryption')]; has = lambda m: {i for i in FACT if m in D.concealing(FACT[i])}
    fo = {f: {i for i in FACT if any(t['form'] == f for t in D.content(i))} for f, _ in D.FORM}; fo['none'] = {i for i in FACT if not D.content(i)}; everything = [('All designs', None)]
    s['matrix'] = {'cols': [['Protected', 'update'], ['Proof'], ['Enclave'], ['Reduced', 'version'], ['Copy', 'with', 'noise'], ['Group', 'sums'], ['Readable', 'update'], ['Before', 'conceal-', 'ment'], ['Other', 'infor-', 'mation'], ['Form', 'not ex-', 'plained'], ['No', 'exami-', 'nation']], 'groups': [('Update remains concealed', 4), ('Weaker form', 2), ('Conflict avoided', 3), ('', 1), ('', 1)], 'rows': [f'{r} ({len(has(m)) if m else n})' for r, m in rows + everything], 'v': [[len((has(m) if m else set(FACT)) & v) for v in fo.values()] for _, m in rows + everything]}; s['forms'] = {k: len(v) for k, v in fo.items()}
    A = {i: quality(i) for i in FACT}; names = ['Is the adversary model stated?', 'Is the confidentiality claim supported?', 'Are the claimed mitigations evaluated?', 'Is it compared with baselines on named data?', 'Are the code and the number of clients given?']; s['quality'] = [(nm, [C(a[k] for a in A.values())[v] for v in ('yes', 'partly', 'no', 'na')]) for k, nm in enumerate(names)]
    lm = C(a for f in F_ for a in {x['aspect'] for x in f['limits'] if x['kind'] == 'limitation'}); fw = C(a for f in F_ for a in {x['aspect'] for x in f['limits'] if x['kind'] == 'future work'}); s['limits'] = sorted(((ASP[a], lm[a], fw[a]) for a in ASP if a != 'other'), key=lambda x: -(x[1] + x[2]))
    s['costs'] = C(COST[c] for f in F_ for c in {x['cost'] for x in f['costs']}); s['code'] = q(lambda f: f['code']['value'] == 'linked'); cn = sorted(f['clients']['largest'] for f in F_ if f['clients']['largest']); s['clients_median'] = cn[len(cn) // 2] if cn else 0; s['clients_stated'] = len(cn); s['clients_max'] = cn[-1] if cn else 0; s['clients_le100'] = sum(c <= 100 for c in cn)
    return s


if __name__ == '__main__':
    s = stats(); [print(k, '|', dict(v) if isinstance(v, C) else v) for k, v in s.items()]; (D.HERE / 'build').mkdir(exist_ok=True); (D.HERE / 'build/stats.json').write_text(json.dumps(s, ensure_ascii=False, indent=1)); [print(row(i)['cells']) for i in list(FACT)[:6]]
