#!/usr/bin/env python3
"""Writes the supplementary material of the CSR paper as one Excel file: the included studies with their facts, the examination of the content, the results of poisoning experiments, the measured overheads, the studies excluded after the full-text assessment with the criterion not met, and the controls of the search, the selection and the verification (Table S6). Facts and pages only; no text of the papers is reproduced.
Usage: scripts/.venv/bin/python csr-review/paper/supplementary.py NAME      writes csr-review/paper/build/NAME/Supplementary-material.xlsx"""
import json, re, sys
import make_paper as M, data as D, stats as ST, xlsxwriter
name = sys.argv[1]; P = M.load(); pos = {k: n for n, k in enumerate(P['order'], 1)}; out = M.B / name / 'Supplementary-material.xlsx'; W = xlsxwriter.Workbook(str(out)); f = lambda **k: W.add_format({'font_name': 'Arial', 'font_size': 9, 'valign': 'top', 'text_wrap': True, **k})
T, H, C, N = f(bold=True, font_size=13, text_wrap=False), f(bold=True, bg_color='#13365A', font_color='#FFFFFF', border=1, border_color='#9FB3C8'), f(border=1, border_color='#D5DEE8'), f(italic=True, text_wrap=False)
plain = lambda s: re.sub(r'\s+', ' ', str(s)).strip(); ids = sorted(D.IDS, key=lambda i: pos[i])


def sheet(tab, title, note, cols, rows, land=True):
    s = W.add_worksheet(tab); s.write(0, 0, title, T); s.write(1, 0, note, N); s.freeze_panes(4, 2); s.set_landscape() if land else None; s.set_paper(9); s.fit_to_pages(1, 0); s.repeat_rows(3); s.set_margins(.4, .4, .5, .5)
    for j, (h, w) in enumerate(cols): s.set_column(j, j, w); s.write(3, j, h, H)
    for n, r in enumerate(rows, 4):
        for j, v in enumerate(r): s.write(n, j, v if isinstance(v, (int, float)) else plain(v), C)
    s.autofilter(3, 0, 3 + len(rows), len(cols) - 1); return len(rows)


def ref(i): b = D.BIB[i]; return [pos[i], D.cite_name(i), D.year(i), D.html.unescape(b['title'])]
def venue(i): return D.html.unescape(str(D.BIB[i].get('venue') or ''))
REG = [('no check of an update', 'The paper describes no verification of an update, of the training or of the aggregation.'), ('conceals neither data nor updates by cryptography or an enclave', 'The design conceals neither the data nor the updates by cryptography or an enclave.'), ('in neither ranking list', 'listed neither in the SCImago Journal Rank nor in ICORE 2026'), ('protects against others only', 'protects them against other parties only'), ('protect against others only', 'protect them against other parties only'), ('checks no model updates', 'verifies no model updates'), ('Its checks cover', 'Its verification covers'), ('The checks cover', 'The verification covers'), ('Defenses', 'Defences'), ('defense', 'defence'), ('checks ', 'verifies '), ('has no mechanism that checks', 'has no mechanism that verifies'), ("doesn't", 'does not')]
def say(s):
    for a, b in REG: s = s.replace(a, b)
    return s[:1].upper() + s[1:]
YN = {'yes': 'Yes', 'partly': 'Partly', 'no': 'No', 'na': 'No such claim'}; join = lambda L: '; '.join(dict.fromkeys(plain(x) for x in L if x))
facts = []
for i in ids:
    F, k, e = D.FACT[i], D.KEYS[i], D.EVID[i]; q = ST.quality(i); key = {'one party for all others': 'one party for the others', 'the participants themselves': 'the participants themselves', 'not stated': 'not stated', 'does not apply': 'does not apply'}
    facts.append(ref(i) + [venue(i), D.BIB[i].get('doi', ''), F['idea']['sentence'], ST.DOM[F['domain']['value']], 'Yes' if F['iot']['value'] == 'yes' else 'No', F['arrangement']['value'], join(ST.schemes(F)), 'Yes' if any(m['method'] == 'differential privacy' for m in F['methods']) else 'No', ST.READER[D.OVERALL[i]], join(key[t['key_origin']] + (f' ({t["origin_party"]})' if t['origin_party'] else '') for t in k['techniques']),
        ST.COMB[F['combiner']['value']], F['access']['value'], F['platform']['value'], e['consensus']['value'] + (f' ({e["consensus"]["name"]})' if e['consensus']['name'] and e['consensus']['value'] != 'not stated' else ''), join(ST.ROLE[r['role']] for r in F['roles']), join(ST.ITEM[r['item']] for r in F['on_chain']), join(f'{ST.KIND[c["kind"]]}: {c["what"]} ({c["who"]})' for c in F['checks'] if ST.KIND[c['kind']] != 'Quality'),
        join(n for a, n in ST.ATT if a in ST.claimed(i)), join(n for a, n in ST.ATT if a in D.attacks(F)), e['confidentiality']['value'], join(d['name'] for d in F['data_sets']), F['clients']['largest'] or 'not stated', join(c['cost'] for c in F['costs']) or 'none', 'Yes' if F['code']['value'] == 'linked' else 'No', *[YN[x] for x in q], join(f'{l["what"]} ({l["kind"]})' for l in F['limits'])])
n1 = sheet('S1 Included studies', 'Table S1. Facts extracted from the included studies', 'The first column is the number of the study in the reference list of the article. "Not stated" describes the publication, not the implementation.',
      [('Ref.', 5), ('Authors', 16), ('Year', 6), ('Title', 38), ('Venue', 24), ('DOI', 22), ('Design in one sentence', 44), ('Domain', 14), ('IoT participants', 8), ('Arrangement', 16), ('Concealing technique', 22), ('Differential privacy', 9), ('Who could read an update', 14), ('Origin of keys, shares or masks', 22), ('Combining party', 14), ('Type of blockchain', 11), ('Platform', 14), ('Consensus', 20), ('Roles of the blockchain', 28), ('Items on the blockchain', 30), ('Verification apart from the content (verifying party); for the content see Table S2', 50),
       ('Attacks claimed to be mitigated', 28), ('Attacks evaluated', 22), ('Basis of the confidentiality claim', 14), ('Data sets', 22), ('Largest number of clients', 9), ('Measured overheads', 22), ('Code linked', 8), ('Adversary model stated', 9), ('Confidentiality supported', 10), ('Claimed mitigations evaluated', 10), ('Compared with baselines', 10), ('Reproducible', 10), ('Limitations and future work stated by the authors', 60)], facts)
CL = dict(D.CLASS); n2 = sheet('S2 Examination', 'Table S2. Examination of the content of the updates', 'One row for each test. The class is assigned to the design by its strongest test. Page: page of the PDF file of the study.',
      [('Ref.', 5), ('Authors', 16), ('Year', 6), ('Class of the design', 24), ('Test', 24), ('Form received by the examining party', 26), ('Examining party', 26), ('What becomes readable', 24), ('Read by', 24), ('Description', 11), ('Missing step', 40), ('In the procedure', 10), ('Assumption', 30), ('Explanation', 60), ('Page', 6)],
      [[pos[i], D.cite_name(i), D.year(i), CL[D.XCLASS[i]], t['test'], t['form'], t['examiner'], t['disclosed'], t['seen_by'], t['description'], t['missing_step'], t['in_procedure'], t['assumption'], t['explanation'], t['page']] for i in ids for t in D.EXAM[i]['tests']] + [[pos[i], D.cite_name(i), D.year(i), CL[D.XCLASS[i]], 'none'] + [''] * 10 for i in ids if not D.EXAM[i]['tests']])
n3 = sheet('S3 Poisoning', 'Table S3. Results of the poisoning experiments', 'Studies that evaluate poisoning or a backdoor; at most four rows for each study, the strongest setting that it reports.', [('Ref.', 5), ('Authors', 16), ('Year', 6), ('Attack', 22), ('Name in the paper', 34), ('Adversaries', 20), ('Data set', 18), ('Distribution', 16), ('Metric', 22), ('Result of the design', 26), ('Reference method', 24), ('Result of the reference', 22), ('Page', 6)],
      [[pos[i], D.cite_name(i), D.year(i), r['attack'], r['named'], r['adversaries'], r['data_set'], r['distribution'], r['metric'], r['value'], r['reference_method'], r['reference_value'], r['page']] for i in ids if {'poisoning', 'backdoor'} & D.attacks(D.FACT[i]) for r in D.EVID[i]['poisoning']])
n4 = sheet('S4 Overheads', 'Table S4. Measured overheads with their conditions', 'At most six measurements for each study; values that can only be read from a curve are left out. The values are not comparable across studies.', [('Ref.', 5), ('Authors', 16), ('Year', 6), ('Kind', 18), ('Operation and party', 44), ('Measured value', 26), ('Model parameters', 24), ('Clients', 10), ('Equipment', 40), ('Page', 6)],
      [[pos[i], D.cite_name(i), D.year(i), r['kind'], r['what'], r['value'], r['parameters'] or 'not stated', r['clients'] or 'not stated', r['equipment'] or 'not stated', r['page']] for i in ids for r in D.EVID[i]['overheads']])
VR = {x['id']: x for x in ST.rd('screening/VENUE-RANKS.csv')}; res = D.F.results(); ex = []
SH = {p.stem: json.loads(p.read_text()) for p in D.R.OUT.glob('*.json')}; SH.update(ST.judged(SH))
for i, s in SH.items():
    if not isinstance(s, dict) or s.get('kind') != 'design' or i in D.FACT: continue
    k, _, w = D.F.recommend(s, res); m = re.match(r'Criterion (\d) \(([^)]*)\) is not met: (.*)$', w, re.S); assert m, (i, k, w); v = VR.get(i, {}); ex.append([D.html.unescape(s['title']), v.get('year', ''), v.get('venue', '') or v.get('event', ''), v.get('doi', ''), {'6': 4}.get(m.group(1), int(m.group(1))), {'1': 'Blockchain', '2': 'Update confidentiality', '3': 'Update verification', '6': 'Publication (venue)'}[m.group(1)], say(m.group(3))])
ex.sort(key=lambda r: (r[4], r[0].lower())); assert len(ex) == P['numbers']['flow']['excluded']
n5 = sheet('S5 Excluded studies', 'Table S5. Studies excluded after the full-text assessment', 'The first criterion that the study does not meet, with the reason. A study may fail further criteria. Criterion 4, venue of recognised quality: a journal in the first quartile of the SCImago Journal Rank 2025 in at least one category, or a conference ranked A*, A or B in the ICORE 2026 conference ranking; workshops do not qualify.', [('No.', 5), ('Title', 60), ('Year', 6), ('Venue', 36), ('DOI', 24), ('Criterion', 8), ('Name of the criterion', 18), ('Reason', 90)], [[n] + r for n, r in enumerate(ex, 1)])
# Table S6: the controls of the search, the selection and the verification, whose numbers left the text (round24.py)
X, FL = P['numbers']['x'], P['numbers']['flow']; G = next(v for k, v in json.loads((D.CSR / 'search/VALIDATION.json').read_text())['variants'].items() if k.startswith('G ')); FB = json.loads((D.ROOT / 'fact-checks/csr-v4-fable1/REPORT.json').read_text())
assert all(not g[1][0] for g in G['lost']), 'a design that the search string did not match names a blockchain'
ctl = [['Search', 'Eligible designs known from preliminary searches of the same databases that the chosen search string matched', f"{G['eligible returned']}; the {len(G['lost'])} designs not matched name no blockchain in the title, the abstract or the keywords"],
       ['Search', 'Records returned by the preliminary searches but not by the final search, added to the records to be screened (Fig. 4)', FL['earlier']],
       ['Full-text assessment', 'Reports for which criteria 1 to 3 were judged in at least two independent readings of the full text', f"{X['twice']} of {FL['read']}"],
       ['Full-text assessment', 'Reports excluded by criterion 4 before the assessment of criteria 1 to 3', X['by_rank']],
       ['Full-text assessment', 'Reports excluded by criterion 4 after they had been assessed and had met criteria 1 to 3 (listed in Table S5)', X['venue_assessed']],
       ['Verification', 'Errors inserted deliberately into the statements under comparison and detected by the two further independent readings', f"{X['planted_found']} of {X['planted']}"],
       ['Verification', 'Errors inserted deliberately into the statements and detected by the final comparison of the manuscript with the full texts (one reading by a further model)', f"{FB['planted found']} of {FB['planted']}"]]
n6 = sheet('S6 Controls', 'Table S6. Controls of the search, the selection and the verification', 'The numbers on which the description of the method in Sections 4.2, 4.5 and 4.8 rests. Fig. 4 shows the complete flow of the selection.', [('Stage', 20), ('Control', 90), ('Result', 50)], ctl, land=False)
W.close(); print(out.relative_to(D.ROOT), n1, n2, n3, n4, n5, n6)
