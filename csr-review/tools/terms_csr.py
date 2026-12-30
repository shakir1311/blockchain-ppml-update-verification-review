#!/usr/bin/env python3
"""Abbreviations of the CSR paper used before their definition, defined twice, or never defined, the critical words a review does not use about included studies, sentences that stand twice, and two clauses joined by a semicolon (L03); read on the built text.

An abbreviation is defined where its long form stands before it in brackets, "Long Form (ABBR)". The abstract stands alone and is checked by itself. Tables, formulas,
the search strings, the references and the declarations are left out. Usage: python3 csr-review/tools/terms_csr.py FILE.md"""
import re, sys, pathlib
t = pathlib.Path(sys.argv[1]).read_text(encoding='utf-8'); body = t.split('\n# References')[0]; body = re.sub(r'```.*?```|\$\$.*?\$\$|\$[^$]+\$', ' ', body, flags=re.S)
parts = re.split(r'\n(?=# )', body); abstract = parts[0]; rest = '\n'.join(p for p in parts[1:] if not re.match(r'# (Highlights|Keywords|Appendix|Declaration|CRediT|Funding|Data availability)', p))
rest = '\n'.join(l for l in rest.split('\n') if not l.lstrip().startswith('|'))
KNOWN = {'RQ1', 'RQ2', 'RQ3', 'RQ4', 'RQ5', 'MNIST', 'CIFAR', 'GDPR', 'PRISMA', 'IEEE', 'ACM', 'MIT', 'URL', 'DOI', 'II', 'III', 'IV', 'SGX', 'RAM', 'CPU', 'GPU', 'PC', 'LeNet', 'CKKS', 'BFV', 'BGV', 'RSA', 'AES', 'ECC', 'SHA', 'MB', 'KB', 'GB', 'MiB', 'KiB', 'SoK', 'IID', 'ResNet', 'VGG', 'EfficientNet', 'MobileNet', 'PBFT', 'PoA', 'PoS', 'PoW', 'Raft', 'NIST', 'EU', 'UK', 'USA'}
def check(name, text):
    out, seen = [], {}
    for m in re.finditer(r'\b([A-Z][A-Za-z]*[A-Z][A-Za-z0-9-]*)\b', text):
        a = m.group(1)
        if a in KNOWN or not re.search(r'[A-Z].*[A-Z]', a) or len(a) > 12 or re.fullmatch(r'[A-Z][a-z]+[A-Z][a-z]+\w*', a): continue
        defined = bool(re.search(r'\(' + re.escape(a) + r'[s]?\)', text[m.start() - 1:m.end() + 2]))
        if a not in seen: seen[a] = 'defined' if defined else text[max(0, m.start() - 70):m.end() + 30].replace('\n', ' ')
        elif defined: out.append(f'{name}: {a} defined again after first use')
    for a, v in seen.items():
        if v != 'defined' and not re.search(r'\(' + re.escape(a) + r'\)', text): out.append(f'{name}: {a} never defined | {v}')
        elif v != 'defined': out.append(f'{name}: {a} used before its definition | {v}')
    return out
O = check('abstract', abstract) + check('body', rest)
CRIT = r'\b(fail(?:s|ed)? to|neglect\w*|ignor(?:e|es|ed)\b|overlook\w*|naive\w*|merely|poorly|flaw\w*|weak(?:ness|nesses)?\b|lack(?:s|ed|ing)?\b|shortcoming\w*|inadequate\w*|insufficient\w*|unrealistic\w*|only (?:claim|assert)\w*|superficial\w*|simplistic)'
for m in re.finditer(CRIT, rest, re.I): O.append(f'critical word "{m.group(0)}" | {rest[max(0, m.start() - 110):m.end() + 60].replace(chr(10), " ")}')
SIM = r'\b(simulat\w*|emulat\w*|single (?:computer|machine|workstation)|one (?:computer|machine))\b'
for m in re.finditer(SIM, rest, re.I):
    c = rest[max(0, m.start() - 160):m.end() + 100]
    if re.search(r'(?i)limit|weak|gap|only|merely|not realistic|unrealistic', c): O.append(f'simulation near a word of limitation "{m.group(0)}" | {c.replace(chr(10), " ")}')
import difflib
S = [x.strip() for x in re.split(r'(?<=[.!?])\s+(?=[A-Z])', re.sub(r'\s+', ' ', rest)) if len(x.strip()) > 50]      # a sentence that stands twice, or almost twice, as an edit can leave it
for i, x in enumerate(S):
    for y in S[i + 1:i + 6]:
        w = lambda z: set(re.findall(r'[a-z]{4,}', z.lower())); j = len(w(x) & w(y)) / max(1, len(w(x) | w(y)))      # the same content words, whatever the voice
        if x == y or j >= .8: O.append(f'repeated sentence | {x[:160]}')
SEMI = r'[^.;]{12,};\s+(?:the|a|an|this|these|they|it|its|their|in|no|for|added|each|every|only|all|one|[A-Z][a-z]+ et al\.)\b'      # L03: two clauses joined by a semicolon, whatever the length (30 Dec 2026)
for x in S:
    if ';' in x and not re.search(r'(?:^|[\s(:])[1-9]\)\s', x) and not re.match(r'\*?[A-Z][\w ,]{0,40}:', x) and re.search(SEMI, x): O.append(f'semicolon between two clauses (L03) | {x[:200]}')
print('\n'.join(O) or 'nothing found'); print(len(O), 'findings')
