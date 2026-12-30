#!/usr/bin/env python3
"""Writes the fact sheets of the included studies from the settled facts that the paper uses: every value with its page and the quotation that shows it, for the author's own check. Private working document (quotations for study only).
Usage: scripts/.venv/bin/python csr-review/tools/fact_sheets_v3.py OUT.html NAME      NAME: the build whose reference numbers are shown, for example CSR-D4"""
import html, json, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'paper')); import make_paper as M, data as D, stats as ST
P = M.load(); pos = {k: n for n, k in enumerate(P['order'], 1)}; e = lambda s: html.escape(str(s)); ids = sorted(D.IDS, key=lambda i: pos[i]); CL = dict(D.CLASS); G = {k: t for k, _, t in D.GROUPS}
def pdf(i):
    f = D.R.study(i)[2]; L = sorted(f.glob('*.pdf')) or sorted(f.glob('*/*.pdf')); return L[0] if L else f
def rows(i):
    F, K_, X, E = D.FACT[i], D.KEYS[i], D.EXAM[i], D.EVID[i]; o = []; add = lambda sec, k, v, r: o.append((sec, k, v, r.get('page', 0), r.get('quote', '')))
    add('Design', 'Application domain', ST.DOM[F['domain']['value']], F['domain']); add('Design', 'IoT, edge, mobile or vehicular participants', F['iot']['value'], F['iot']); add('Design', 'Arrangement', F['arrangement']['value'], F['arrangement'])
    for t in K_['techniques']: add('RQ1 Confidentiality', 'Concealing technique', f"{t['technique']}; {t['scheme']}; keys, shares or masks created by: {t['key_origin']}{' (' + t['origin_party'] + ')' if t['origin_party'] else ''}", t)
    add('RQ1 Confidentiality', 'Who could read one update', f"{ST.READER[D.OVERALL[i]]}. {K_['overall']['overall_explanation']}", K_['overall'])
    add('RQ2 Blockchain', 'Combining party', F['combiner']['value'], F['combiner']); add('RQ2 Blockchain', 'Type', F['access']['value'], F['access']); add('RQ2 Blockchain', 'Platform', F['platform']['value'], F['platform']); add('RQ2 Blockchain', 'Consensus', f"{E['consensus']['value']}; {E['consensus']['name']}".rstrip('; '), E['consensus'])
    for r in F['roles']: add('RQ2 Blockchain', 'Role', ST.ROLE[r['role']], r)
    for r in F['on_chain']: add('RQ2 Blockchain', 'Stored on it', f"{ST.ITEM[r['item']]}: {r['detail']}", r)
    if X['contract_secret']['value'] == 'yes': add('RQ2 Blockchain', 'Secret held by a contract or the ledger', X['contract_secret']['what'], X['contract_secret'])
    for r in F['checks']: add('RQ3 Verification', ST.KIND[r['kind']], f"{r['what']} Means: {r['how']}. By: {r['who']}", r)
    for t in X['tests']: add('RQ3 Verification', 'Examination of the content', f"{t['test']}; form: {t['form']}; description: {t['description']}{'; only an option' if t['in_procedure'] == 'optional' else ''}; readable as a result: {t['disclosed']}. {t['explanation']}{' Missing: ' + t['missing_step'] if t['missing_step'] else ''}", t)
    add('RQ3 Verification', 'Class in the paper', CL[D.XCLASS[i]], {}); add('RQ3 Verification', 'Basis of the confidentiality claim', f"{E['confidentiality']['value']}. {E['confidentiality']['what']}", E['confidentiality'])
    add('RQ3 Verification', 'Attacks claimed to be mitigated', '; '.join(sorted(ST.claimed(i))) or 'none', {})
    for r in F['attacks_tested']: add('RQ3 Verification', 'Attack evaluated', f"{r['attack']} ({r['named']}); attackers: {r['attackers']}; {r['result']}", r)
    add('RQ4 Evaluation', 'Largest number of clients', F['clients']['largest'] or 'not stated', F['clients']); add('RQ4 Evaluation', 'Data sets', '; '.join(d['name'] for d in F['data_sets']) or 'none', (F['data_sets'] or [{}])[0])
    for r in E['overheads']: add('RQ4 Evaluation', 'Measured overhead', f"{r['what']}: {r['value']}; parameters: {r['parameters'] or '–'}; clients: {r['clients'] or '–'}", r)
    add('RQ4 Evaluation', 'Code', F['code']['value'] + ' ' + F['code'].get('link', ''), F['code'])
    for r in F['limits']: add('RQ5 Limitations', r['kind'], f"{r['what']} ({ST.ASP[r['aspect']]})", r)
    return o
CSS = '''body{font:14px/1.45 -apple-system,Helvetica,Arial,sans-serif;color:#1c2733;margin:0 auto;max-width:1150px;padding:18px}h1{color:#13365A;font-size:24px}h2{color:#13365A;font-size:18px;margin:34px 0 4px;border-top:3px solid #13365A;padding-top:10px}p{margin:6px 0}table{border-collapse:collapse;width:100%;margin:8px 0 14px}th,td{border:1px solid #c9d6e3;padding:5px 7px;text-align:left;vertical-align:top}th{background:#13365A;color:#fff}td.s{background:#eef4fa;font-weight:600;width:13%}td.k{width:16%}td.p{width:5%;text-align:center}td.q{width:30%;color:#445;font-style:italic}.i{columns:2;font-size:13px}.i a{display:block;color:#13365A;text-decoration:none;padding:1px 0}
@media print{@page{size:auto;margin:12mm}body{max-width:none;padding:0;font-size:9.5pt;color:#000}h2{break-before:page;break-after:avoid}tr,.b{break-inside:avoid}th{background:#fff;color:#000;border-bottom:2px solid #000}td.s{background:#fff}thead{display:table-header-group}}'''
out = pathlib.Path(sys.argv[1]); assert not out.exists(), 'never overwrite a document'; H = [f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>Fact sheets of the included studies</title><style>{CSS}</style></head><body><h1>Fact sheets of the {len(ids)} included studies</h1>',
 f'<p>This document lists every fact that the paper for Computer Science Review states about each included study. Each value stands beside the page of the PDF file and the quotation that shows it. The number in brackets is the number of the study in the reference list of the draft {e(sys.argv[2])}. Its purpose is the check by the author: a value is confirmed when the quotation on the named page shows it. A page number is missing where the value states that the paper does not report an item, or where the value is derived from the rows above it.</p><p>The document is a private working copy, because it contains quotations.</p><div class="i">']
H += [f'<a href="#s{pos[i]}">[{pos[i]}] {e(D.cite_name(i))} ({D.year(i)}): {e(D.html.unescape(D.BIB[i]["title"])[:80])}</a>' for i in ids]; H.append('</div>')
for i in ids:
    b = D.BIB[i]; H.append(f'<h2 id="s{pos[i]}">[{pos[i]}] {e(D.html.unescape(b["title"]))}</h2><p>{e(D.cite_name(i))}, {e(D.html.unescape(b.get("venue") or ""))}, {D.year(i)}. Group: {e(G[D.GROUP[i]])}. <a href="{pdf(i).as_uri()}">Open the paper</a></p><p class="b">{e(D.FACT[i]["idea"]["sentence"])}</p><table><thead><tr><th>Question</th><th>Fact</th><th>Value</th><th>Page</th><th>Quotation</th></tr></thead><tbody>')
    last = ''
    for s, k, v, p, q in rows(i): H.append(f'<tr><td class="s">{e(s) if s != last else ""}</td><td class="k">{e(k)}</td><td>{e(v)}</td><td class="p">{p or ""}</td><td class="q">{e(q)}</td></tr>'); last = s
    H.append('</tbody></table>')
out.write_text('\n'.join(H) + '</body></html>', encoding='utf-8'); print(out, round(out.stat().st_size / 1e6, 1), 'MB', sum(len(rows(i)) for i in ids), 'facts')
