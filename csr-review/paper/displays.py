#!/usr/bin/env python3
"""The tables of the CSR paper: fixed ones (questions, criteria, techniques), the related surveys, one table of designs for each group of techniques, and the open challenges. Cells are short Markdown; {{…}} and [@…] are resolved by make_paper.py."""
import json, sys
sys.dont_write_bytecode = True
import data as D, stats as ST
W = {'O': D.HERE / 'surveys/O', 'P': D.HERE / 'surveys/P'}; SURV = ['nguyen2021', 'yin2021', 'qu2023', 'qammar2023', 'moore2023', 'issa2023', 'zhu2023', 'jiang2024', 'liu2024', 'sameera2024', 'hallaji2024', 'chen2024', 'gupta2024', 'cai2025', 'xing2025', 'peng2026', 'rizzini2026', 'dib2026', 'fu2027']
Y = {'yes': 'Yes', 'partly': 'Partly', 'no': 'No'}; RANK = {'yes': 2, 'partly': 1, 'no': 0}


AUD = json.loads((D.HERE / 'surveys/AUDIT.json').read_text())      # values corrected by the audit: value and page
def surveys():
    """The features of the related surveys; where the two readings differ, the more favourable value is shown."""
    rows = []
    for k in SURV:
        a, b = (json.loads((W[w] / f'{k}.json').read_text())['facts'] for w in 'OP'); v = lambda q: Y[AUD.get(k, {}).get(q, [None])[0] or max((a[q]['value'], b[q]['value']), key=RANK.get)]; n = a['studies']['number']; n = {'xing2025': '56'}.get(k, ''.join(c for c in n if c.isdigit()) if n[:1].isdigit() or n.startswith('approx') else '–')
        rows.append([f'{{{{su:{k}}}}} ({{{{sy:{k}}}}}) [@{k}]', ('about ' if k == 'issa2023' else '') + n, v('systematic'), v('blockchain'), v('confidentiality'), v('verification_of_concealed'), v('attacks_claimed_and_tested'), v('on_chain_data'), v('overhead')])
    rows.append(['**This review**', '**{{#n}}**'] + ['**Yes**'] * 6 + ['**Partly**'])
    return {'caption': 'Related surveys compared with this review', 'cols': [('Survey', 1.7), ('Studies', .6), ('Documented search', .9), ('Blockchain as main subject', .9), ('Concealing techniques compared', 1.05), ('Verification of concealed updates', 1.05), ('Attacks claimed and evaluated, per design', 1.15), ('On-chain data assessed, per design', 1.05), ('Overheads compared', .95)], 'rows': rows, 'center': range(1, 9),
            'note': 'Yes: examined in a section or table of its own, per design where the heading says so. Partly: mentioned or discussed in general. No: not examined. –: not stated. The overheads of different designs are tabulated here but not ranked, because they were measured under different conditions.'}


FIXED = {
 'aiuse': {'caption': 'Use of generative AI in the review', 'cols': [('Stage', .8), ('Use of the models', 2), ('Models', .95), ('Control of the output', 2.1)], 'rows': [
  ['Search', 'Drafting of the search strings and their test against 88 relevant designs', 'Opus 5.6', 'The strings are given in full ([@sec:strings]); the size of every export was compared with the number of results that the database displayed'],
  ['Screening', 'Answers to four questions on the title and the abstract of every record', 'Sonnet 5.6', 'The deciding passages were located in the records by a script; records that the abstract did not settle were assessed in full text'],
  ['Full-text assessment', 'Judgement of criteria 1 to 3', 'Opus 5.6, Sonnet 5.6, Sonnet 5.5', 'Two independent readings of {{#x.twice}} of the {{#flow.read}} reports, and a decision on the page for every difference; the other {{#x.by_rank}} reports were excluded because of their venue; reasons in Table S5. [Confirmation of every inclusion by the authors, to be completed]'],
  ['Text extraction', 'Scripts that extract the text of the publications; no language model reads the text in this step', 'Opus 5.5, Fable 5.1', 'The text of every page was compared with the characters recognised on its picture'],
  ['Data extraction', 'Extraction of the facts with page and quotation', 'Opus 5.6, Sonnet 5.6, Sonnet 5.5', 'At least two independent readings; quotations were located on their pages by a script'],
  ['Verification', 'Comparison of every statement, table entry and counted property with the full text of its source', 'Opus 5.6, Sonnet 5.5', 'Two further independent readings and a decision on the page for every deviation; {{x.planted_found}} of {{x.planted}} errors that had been inserted deliberately were detected'],
  ['Analysis and figures', 'Scripts that compute the counts and tables and draw the figures', 'Opus 5.6; shared functions: Opus 5.5, Fable 5.1', 'The counts were recomputed from the finished article and its supplement by separate code'],
  ['Writing', 'Drafting and revision of the text', 'Opus 5.6, Sonnet 5.5', '[Review by the authors, to be completed]']]},
 'questions': {'caption': 'Research questions, their rationale and the comparable questions of earlier reviews', 'cols': [('Question', 1.35), ('Rationale', 1.5), ('Basis in earlier reviews', 1.35)], 'rows': [
  ['RQ1. Which techniques conceal the updates from the combining party, and who could still read them?', 'The protection of an update depends on the technique and on the holder of the key, the shares or the masks. Both determine which party must be trusted.', '{{su:maqour2026}} [@maqour2026] asked which blockchain-based solutions preserve privacy; {{su:sameera2024}} [@sameera2024] grouped designs by privacy technique.'],
  ['RQ2. Which roles does the blockchain perform, which party combines the updates, and which data are stored on the ledger?', 'A blockchain can replace a trusted server or merely record events. Stored data are visible to its nodes and cannot be erased.', '{{su:maqour2026}} [@maqour2026] asked how blockchain overcomes the obstacles of centralised systems, and {{su:gupta2024}} [@gupta2024] those of the FL environment.'],
  ['RQ3. How are the updates verified while they are concealed, and which attacks are evaluated?', 'Confidentiality and verification are in conflict. A mitigation that is claimed but not evaluated remains uncertain.', '{{su:maqour2026}} [@maqour2026] asked how attacks are mitigated and {{su:ali2023}} [@ali2023] which threats exist; {{su:moore2023}} [@moore2023] named verifiable aggregation of confidential updates as a future direction, and {{su:fu2027}} [@fu2027] verification under privacy protection as an open problem.'],
  ['RQ4. How are the designs evaluated, and which overheads are measured?', 'Cryptography and consensus consume time, communication and storage, and this consumption determines whether a design suits constrained devices.', '{{su:maqour2026}} [@maqour2026] asked for metrics, platforms and data sets, and {{su:sharmin2026}} [@sharmin2026] for data sets and benchmarks.'],
  ['RQ5. Which limitations do the studies state, and which directions follow from them?', 'Recurring limitations indicate where existing designs require enhancement.', '{{su:shahrour2026}} [@shahrour2026] asked for limitations and future directions, and {{su:ali2023}} [@ali2023] for the limitations of existing incentive mechanisms.']]},
 'criteria': {'caption': 'Eligibility criteria', 'cols': [('No.', .25), ('Criterion', 1), ('A study is included when', 3)], 'rows': [
  ['1', 'Blockchain', 'it proposes an ML design of which a blockchain or another distributed ledger is a part'],
  ['2', 'Update confidentiality', 'the design conceals the updates or the training data from the party that combines the updates, by cryptography or a trusted execution environment'],
  ['3', 'Update verification', 'the design verifies the updates, the training or the aggregation'],
  ['4', 'Publication', 'it is a journal or conference article in English that was published from 2020 onwards in a peer-reviewed venue of recognised quality'],
  ['5', 'Availability', 'its full text is available']],
  'note': 'Surveys, editorials, posters, theses, preprints, workshop papers, retracted articles and earlier versions of an included article are excluded, as are designs whose privacy rests on federated learning, on the blockchain or on noise alone.'},
 'techniques': {'caption': 'Techniques that conceal updates from the combining party', 'cols': [('Technique', 1), ('What the combining party receives', 1.25), ('Who can read an individual update', 1.3), ('How its content can be verified', 1.45), ('Main overhead', 1.05), ('Main assumption', 1.2)], 'rows': [
  ['Homomorphic encryption', 'Ciphertexts, which it adds', 'The holder of the decryption key, or several holders of its parts', 'By computation on ciphertexts, or through a proof about the ciphertext', 'Computation and size of the ciphertexts', 'The holders of the key do not decrypt individual updates'],
  ['Masking', 'Masked values, whose masks cancel in the sum', 'No party, unless the partners of the participant disclose the masks', 'Through a proof on a commitment, or on sums of small groups', 'Agreement on masks and recovery after drop-outs', 'Only a limited number of participants collude'],
  ['Secret sharing and SMPC', 'One share of each update', 'A group of parties that reaches the threshold', 'By joint computation on shares', 'Communication between the parties', 'The parties do not collude beyond the threshold'],
  ['Trusted execution environment', 'Encrypted updates, which are decrypted inside the enclave', 'Only the program in the enclave', 'By the program in the enclave', 'Special hardware and limited protected memory', 'The hardware and its manufacturer are trustworthy'],
  ['Functional encryption', 'Ciphertexts and a key for one function', 'The holder of the master key, where one exists', 'Only through functions for which a key exists', 'Computation and issue of keys', 'The key authority is trustworthy'],
  ['Differential privacy (additional protection)', 'Updates with noise', 'Every party, in perturbed form', 'Directly, with reduced precision', 'Loss of accuracy', 'The noise is sufficient']]},
}


KEY = ('Read by: the party that holds what is required to read an individual update. No party: an update becomes readable only when parties collude outside the procedure; jointly: several parties must cooperate; participants: every participant; combiner: the combining party; n.s.: not stated, or the statements of the paper do not agree. All nodes: a contract or every node; elected: nodes selected for the round; publisher, requester: the party that publishes the task or requests the model; aggregator: a party of this name that is not called a server. '
       'Platform: Eth., Ethereum; HLF, Hyperledger Fabric; FISCO, FISCO BCOS; own, implementation or simulation by the authors; other, another named platform; none, no blockchain was run in the experiments. Examination of the content: the test and, in brackets, the form of the update on which it operates (protected: ciphertext, share or masked value; proof: proof about the concealed update; reduced: projection, hash, signs or selected part; noisy: copy with noise; sums: sums of several updates; readable: update in plaintext; own test: before the concealment; other data: other information than the update; unexplained: form not explained); †: described in part or optional. '
       'Also verified: Tr, correct training; Ag, correct aggregation; In, integrity or origin of the update. Attacks evaluated: inference includes inversion; Sybil includes unauthorised participants; DoS, denial of service. –: none. The supplementary material (Table S1) adds the type and the consensus mechanism of the blockchain, the stored items, the claimed attacks and the overheads.')
def study_table(ks, caption, note):
    rows = []
    for k in ks:
        ids = sorted(D.MEMBERS[k], key=lambda i: (D.year(i), D.cite_name(i).lower())); t = next(t for g, _, t in D.GROUPS if g == k)
        if len(ks) > 1: rows.append([f'**{t} ({len(ids)} designs)**'] + [''] * (len(ST.HEAD2) - 1))
        rows += [ST.brief(i) for i in ids]
    return {'caption': caption, 'cols': ST.HEAD2, 'rows': rows, 'note': note}


def approaches():
    """The form in which the examining party receives an update, with the designs, the disclosed values and the assumption."""
    say = {'the protected update itself': ('A score of each participant in most designs, the differences between updates in others', 'The holders of the key or the shares do not collude'), 'a proof about the concealed update': ('The proved statement; in the design of {{au:C2290}} also a score', 'The statement covers the manipulation and is bound to the combined update'),
           'the update inside an enclave': ('A score, or nothing outside the enclave', 'The hardware is trustworthy'), 'a projection, hash, sign or selected part of the update': ('The reduced version', 'The update does not follow from the reduced version'), 'a copy of the update with noise': ('The noise-perturbed update', 'The noise is sufficient'),
           'sums of several updates': ('The sum of a group', 'Each group contains enough honest participants'), 'the readable update': ('The update, to one party', 'This party is trusted'), 'the update before its concealment, at the participant': ('Nothing', 'The participant tests its update honestly'), 'information other than the update': ('The reported values or the behaviour', 'The reported values are true'), 'not explained': ('Not stated', '')}
    g = lambda s: '[' + '; '.join('@' + i for i in sorted(s, key=lambda i: (D.year(i), D.cite_name(i)))) + ']' if s else 'None'; rows = []
    for f, n in D.FORM:
        full = {i for i in D.FACT if any(t['form'] == f and D.whole(t) for t in D.content(i))}; part = {i for i in D.FACT if any(t['form'] == f for t in D.content(i))} - full
        rows.append([{'Protected update': 'Protected update (ciphertexts, shares or masked values)', 'Proof': 'Proof about the concealed update', 'Enclave': 'Update inside an enclave', 'Before concealment': 'Update before its concealment', 'Not explained': 'Form not explained'}.get(n, n), g(full) if f != 'not explained' else '–', g(part), *say[f]])
    return {'caption': 'Forms in which the content of an update is examined', 'cols': [('Form received by the examining party', 1.05), ('Designs with a complete description', 1.35), ('Designs with a partial description', 1.75), ('What becomes readable', 1.1), ('Main assumption', 1.05)], 'rows': rows, 'note': 'A design appears in every row that applies to one of its tests. A description is partial when a step that is necessary on the concealed form is missing, or when the test is only an option.'}


def evidence_tables():
    """Selected rows of the evidence records; the wording of long cells comes from selection.json, and every number in it must stand in the record."""
    import re; S = json.loads((D.HERE / 'selection.json').read_text()); num = lambda s: re.findall(r'\d+(?:\.\d+)?', re.sub(r'(?<=\d)[, ](?=\d{3})', '', str(s))); out = []
    def cells(kind, i, n, w):
        r = D.EVID[i][kind][n]; have = set(num(' '.join(map(str, r.values())))) | {'10', '3', '11'} ; d = {**r, **w}
        assert w['check'] == f"{r['value']} | {r.get('what') or r.get('attack')}", (i, n, w['check'], r['value'])
        for k, v in w.items():
            for x in num(v) if k != 'check' else (): assert x in have or any(h.startswith(x) for h in have) or x.rstrip('0') in {h.rstrip('0') for h in have} or int(float(x)) % 1000 == 0, (i, n, k, x, r)
        return d
    order = lambda x: (D.year(x[0]), D.cite_name(x[0]).lower()); up = lambda s: s[:1].upper() + s[1:]; DI = {'independent and identical': 'i.i.d.', 'heterogeneous': 'heterogeneous', 'both': 'partly heterogeneous', 'vertical': 'vertical', 'not stated': 'not stated'}; last = None; P = []
    for i, n, w in sorted(S['poisoning'], key=order): d = cells('poisoning', i, n, w); P.append([f'{D.cite_name(i)} [@{i}]' if i != last else '', up(d['attack']), d['adversaries'], f"{d['data_set']} ({DI[d['distribution']]})", up(d['metric']), d['value'], d['reference_method'] or '–', d['reference_value'] or '–']); last = i
    last = None; O = []
    for i, n, w in sorted(S['overheads'], key=order): d = cells('overheads', i, n, w); O.append([f'{D.cite_name(i)} [@{i}]' if i != last else '', d['what'], d['value'], d['parameters'] or '–', f"{d['clients']:,}" if d['clients'] else '–', d['equipment'] or '–']); last = i
    return ({'caption': 'Results of poisoning experiments for designs that examine the concealed update by a completely described procedure', 'cols': [('Study', 1.2), ('Attack', 1.25), ('Adversaries', .9), ('Data (distribution)', 1.3), ('Metric', .85), ('Result of the design', .95), ('Reference method', 1), ('Result of the reference', .95)], 'rows': P, 'note': 'The strongest setting that the paper reports is shown for the main attacks. No defence: training without a defence, usually with federated averaging. Krum, PEFL and DetectPMFL are defences that the authors compared. Attack success rate and backdoor accuracy: lower is better. (figure): the value was read from a figure. i.i.d.: independent and identically distributed. –: not reported.'},
            {'caption': 'Measured overheads of designs that examine the concealed update by a completely described procedure', 'cols': [('Study', 1.2), ('Operation', 1.9), ('Measured value', .9), ('Model parameters', .8), ('Clients', .55), ('Equipment', 1)], 'rows': O, 'note': 'Selected measurements that the papers report as numbers; the values were obtained under different conditions and are not comparable across studies. –: not stated for this measurement.'})


def tables():
    T = dict(FIXED); T['surveys'] = surveys()
    same = 'Columns and abbreviations as in [@tab:he].'; T['he'] = study_table(['he'], 'Designs that conceal the updates by homomorphic encryption', KEY); T['mask'] = study_table(['mask'], 'Designs that conceal the updates by masking or secure aggregation', same); T['share'] = study_table(['share'], 'Designs that conceal the updates by secret sharing or multi-party computation', same); T['tee'] = study_table(['tee', 'other'], 'Designs that conceal the updates by a trusted execution environment or by other encryption', same); T['comb'] = study_table(['comb'], 'Designs that conceal the updates by combined techniques', same)
    co = {n: [i for i in D.FACT if any(c['cost'] == k for c in D.FACT[i]['costs'])] for k, n in (('computation time', 'Computation time'), ('latency', 'Latency'), ('communication volume', 'Communication volume'), ('throughput', 'Throughput'), ('storage or memory', 'Storage or memory'), ('gas or fees', 'Gas or fees'), ('energy', 'Energy'))}
    T['costs'] = {'caption': 'Overheads measured by the authors, with the designs', 'cols': [('Overhead', .8), ('Designs', .4), ('References', 5)], 'center': [1], 'rows': [[n, str(len(v)), '[' + '; '.join('@' + i for i in v) + ']'] for n, v in sorted(co.items(), key=lambda x: -len(x[1]))], 'note': 'A design can appear in several rows.'}
    T['approaches'] = approaches(); T['poisoning'], T['overheads'] = evidence_tables()
    p = D.HERE / 'challenges.json'
    if p.exists(): T['challenges'] = json.loads(p.read_text())
    return T
