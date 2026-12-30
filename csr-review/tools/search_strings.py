#!/usr/bin/env python3
"""The search strings of the CSR version, built from four blocks of terms, and their validation: which share of the designs known to be eligible each version of the string would return.

Validation set: the designs whose eligibility was settled on their full text (the 45 of V131 and the 49 of the search S-ZK), and, reported apart, the
primary studies of Dib 2026 that concern the IoT, edge or next-generation networks. A design is returned when its title, abstract or keywords match every block.

  validate     prints and writes csr-review/search/VALIDATION.json     strings   prints the strings to paste (version G, chosen)
Usage: python3 csr-review/tools/search_strings.py validate | strings
"""
import csv, json, pathlib, re, subprocess, sys, time, urllib.parse
import concurrent.futures as cf
csv.field_size_limit(10 ** 9)
ROOT = pathlib.Path(__file__).resolve().parents[2]; OUT = ROOT / 'csr-review/search'; LK = OUT / 'LOOKUPS.json'; CACHE = json.loads(LK.read_text()) if LK.exists() else {}
LEDGER = ['blockchain*', '"block chain*"', '"distributed ledger*"', '"smart contract*"', 'hyperledger', 'ethereum']
LEARNING = ['"federated learning"', '"federated optimi?ation"', '"collaborative learning"', '"distributed learning"', '"decentrali?ed learning"', '"split learning"', '"swarm learning"', '"machine learning"', '"deep learning"', '"model training"', '"edge intelligence"']
LEARNING_CORE = LEARNING[:7]
PRIVACY = ['privacy', '"privacy-preserving"', 'confidential*', '"homomorphic encryption"', '"secret sharing"', '"secure aggregation"', '"multi-party computation"', '"multiparty computation"', '"zero-knowledge"', '"trusted execution"', 'anonym*', 'encrypt*']
SETTING = ['"Internet of Things"', 'IoT', 'IIoT', 'IoMT', 'IoV', '"internet of*"', '"industrial internet"', 'edge', 'fog', '5G', 'B5G', '6G', '"next generation"', 'vehic*', '"smart grid*"', '"smart cit*"', '"smart home*"', '"smart health*"', 'healthcare', 'wireless', 'mobile', 'drone*', 'UAV*', 'sensor*', 'wearable*', '"cyber-physical"', 'industr*', 'device*']
STRICT = ['"Internet of Things"', 'IoT', 'IIoT', 'IoMT', 'IoV', '"internet of*"', '"industrial internet"', '"edge computing"', '"edge device*"', '"edge intelligence"', '"mobile edge"', '"fog computing"', '5G', 'B5G', '6G', '"next generation"', 'vehicular', '"smart grid*"', '"smart cit*"', '"cyber-physical"', 'UAV*']
THREAT = ['poison*', 'byzantine', 'sybil', 'backdoor*', 'malicious', '"free-rid*"', '"free rid*"', '"denial of service"', 'ddos', 'verif*', 'validat*', 'audit*', 'attack*', 'robust*', 'trust*']
OLD_P = ['privacy', '"privacy-preserving"', '"differential privacy"', '"homomorphic encryption"', '"multi-party computation"', '"secure aggregation"']
VARIANTS = {'A  ledger + learning + privacy + setting (wide)': [LEDGER, LEARNING, PRIVACY, SETTING], 'B  ledger + learning + privacy + setting (strict)': [LEDGER, LEARNING, PRIVACY, STRICT],
            'C  ledger + federated-type learning + privacy + setting (wide)': [LEDGER, LEARNING_CORE, PRIVACY, SETTING], 'D  ledger + federated-type learning + privacy, no setting': [LEDGER, LEARNING_CORE, PRIVACY],
            'G  ledger + privacy + (federated-type learning, or other learning with a setting)': 'A or D',
            'E  as C, with a threat or verification block': [LEDGER, LEARNING_CORE, PRIVACY, SETTING, THREAT], 'F  as B, with a threat or verification block': [LEDGER, LEARNING, PRIVACY, STRICT, THREAT]}

NAMES = list(VARIANTS)


def rx(term):
    p = [x for x in re.split(r'[^A-Za-z0-9?*]+', term.strip('"')) if x]; f = lambda x: re.escape(x).replace(r'\?', '[a-z0-9]').replace(r'\*', '[a-z0-9]*')
    return r'(?<![a-z0-9])' + r'[\s\-‐‑–/]*'.join(map(f, p)) + r'(?![a-z0-9])'


def ok(text, b): return ok(text, VARIANTS[NAMES[0]]) or ok(text, VARIANTS[NAMES[3]]) if b == 'A or D' else all(hits(text, b))
def hits(text, blocks):
    if blocks == 'A or D': blocks = [LEDGER, LEARNING, PRIVACY, SETTING]
    t = text.lower(); return [bool(re.search('|'.join(map(rx, b)), t)) for b in blocks]
rows = lambda p: list(csv.DictReader(open(p, encoding='utf-8-sig')))
norm = lambda t: re.sub(r'[^a-z0-9]+', ' ', (t or '').lower()).strip()


def get(u):
    """One bibliographic lookup, kept in csr-review/search/LOOKUPS.json so that it is asked once."""
    if u in CACHE: return CACHE[u]
    for _ in range(3):
        r = subprocess.run(['curl', '-s', '-m', '15', '-A', 'literature-review-script', u], capture_output=True, text=True)
        try: CACHE[u] = json.loads(r.stdout); return CACHE[u]
        except ValueError: time.sleep(1)


def openalex(ref):
    """Title, abstract and keywords of one reference: the DOI from Crossref by the whole reference, the abstract from OpenAlex by that DOI (bibliographic data only)."""
    c = get('https://api.crossref.org/works?rows=3&select=DOI,title&query.bibliographic=' + urllib.parse.quote(ref[:300])); inref = norm(ref).replace(' ', '')
    hit = next((x for x in (c or {}).get('message', {}).get('items', []) if x.get('title') and norm(x['title'][0]).replace(' ', '') in inref), None)
    if not hit: return None
    r = get('https://api.openalex.org/works/doi:' + urllib.parse.quote(hit['DOI']) + '?select=title,abstract_inverted_index,keywords,doi') or {}
    ix = r.get('abstract_inverted_index') or {}; w = sorted((k, t) for t, v in ix.items() for k in v); return hit['title'][0], ' '.join(t for _, t in w), ' '.join(k['display_name'] for k in r.get('keywords') or []), hit['DOI']


def known():
    merged = {norm(r['title']): r for r in rows(ROOT / 'search-ppml/MERGED-RECORDS-2026-10-04.csv')}; szk = {norm(r['title']): r for r in rows(ROOT / 'search-ppml/evidence/szk-search/SZK-RECORDS-2026-10-12.csv')}; out, need = [], []
    for r in rows(ROOT / 'search-ppml/FINAL-STUDIES-2026-10-05.csv'):
        if r['kind'] == 'primary': m = merged.get(norm(r['title'])) or szk.get(norm(r['title'])); out.append(('V131', r['title'], ' '.join((m['title'], m['abstract'], m['keywords'])))) if m else need.append(('V131', r['title']))
    for r in rows(ROOT / 'design-evaluation/szk-candidates/SZK-ELIGIBLE-DESIGNS-2026-12-08.csv'):
        if r['type'] == 'primary': m = szk.get(norm(r['title'])); out.append(('S-ZK', r['title'], ' '.join((m['title'], m['abstract'], m.get('keywords', ''))))) if m else need.append(('S-ZK', r['title']))
    t = (ROOT / 'corpus/searchcorpus/surveys/n3052/text/full.txt').read_text(); s = t[t.find('Table 11'):]; s = s[:s.find('Table 12')]; ids = sorted({int(x) for x in re.findall(r'^\[(\d+)\]$', s, re.M) if int(x) >= 26})
    refs = dict((int(k), re.sub(r'\s+', ' ', re.sub(r'[-\u00ad]\s*\n', '', v))) for k, v in re.findall(r'^\[(\d+)\] (.*?)(?=^\[\d+\] |\Z)', t[t.rfind('References'):], re.M | re.S))
    need += [('Dib 2026', re.split(r'\[Online\]', refs[i])[0]) for i in ids if i in refs]
    with cf.ThreadPoolExecutor(4) as ex: got = list(ex.map(lambda n: openalex(n[1]), need))
    LK.write_text(json.dumps(CACHE, ensure_ascii=False))
    out += [(n[0], g[0], ' '.join((g[0] or '', g[1], g[2]))) for n, g in zip(need, got) if g and len(g[1]) > 200]; return out, [n for n, g in zip(need, got) if not g or len(g[1]) <= 200]


def validate():
    K, missing = known(); D = [k for k in K if k[0] == 'Dib 2026']; inset = [k for k in D if hits(k[2], [SETTING])[0] and hits(k[2], [PRIVACY])[0]]; res = {'known eligible designs with a record': sum(k[0] != 'Dib 2026' for k in K), 'Dib 2026 with a record': len(D), 'Dib 2026 that name privacy and a setting': len(inset), 'no record found': missing, 'variants': {}}
    for name, b in VARIANTS.items():
        e = [k for k in K if k[0] != 'Dib 2026']; lost = [k for k in e if not ok(k[2], b)]; dl = [k for k in D if not ok(k[2], b)]
        res['variants'][name] = {'eligible returned': f'{len(e) - len(lost)} of {len(e)}', 'Dib returned': f'{len(D) - len(dl)} of {len(D)}', 'lost': [(k[1][:90], hits(k[2], b)) for k in lost], 'Dib lost': [(k[1][:90], hits(k[2], b)) for k in dl]}
        print(f'{name:66s} eligible {len(e) - len(lost)}/{len(e)}   Dib {len(D) - len(dl)}/{len(D)}')
    (OUT / 'VALIDATION.json').write_text(json.dumps(res, indent=1, ensure_ascii=False)); print('no record:', len(missing)); best = res['variants'][list(VARIANTS)[0]]['lost']; print('lost by A:', *best, sep='\n  ')


OTHER_LEARNING = [t for t in LEARNING if t not in LEARNING_CORE]


def scopus():
    f = lambda b: 'TITLE-ABS-KEY ( ' + ' OR '.join(b) + ' )'
    return f'{f(LEDGER)} AND {f(PRIVACY)} AND ( {f(LEARNING_CORE)} OR ( {f(OTHER_LEARNING)} AND {f(SETTING)} ) ) AND PUBYEAR > 2019 AND ( DOCTYPE ( ar ) OR DOCTYPE ( cp ) ) AND LANGUAGE ( english )'


# IEEE Xplore allows 25 terms in a command search, so the same blocks go in as two strings with fewer synonyms; merge_search.py then applies the full string to title, abstract and keywords.
IEEE_LEDGER = '(blockchain OR "distributed ledger" OR "smart contract")'; IEEE_PRIVACY = '(privacy OR confidentiality OR encryption OR "secret sharing" OR "secure aggregation" OR "zero-knowledge")'
IEEE = {'CSR-I1': f'({IEEE_LEDGER} AND {IEEE_PRIVACY} AND ("federated learning" OR "collaborative learning" OR "decentralized learning" OR "distributed learning" OR "split learning" OR "swarm learning"))',
        'CSR-I2': f'({IEEE_LEDGER} AND {IEEE_PRIVACY} AND ("machine learning" OR "deep learning" OR "edge intelligence" OR "model training") AND ("Internet of Things" OR IoT OR edge OR vehicular OR 5G OR 6G OR healthcare OR industrial OR wireless))'}


def strings():
    print('SCOPUS\n' + scopus()); [print(f'\nIEEE XPLORE {k} (years 2020 to 2027; conferences, journals, magazines, early access articles)\n{q}') for k, q in IEEE.items()]


if __name__ == '__main__':
    {'validate': validate, 'strings': strings}.get(''.join(sys.argv[1:]), lambda: sys.exit(__doc__))()
