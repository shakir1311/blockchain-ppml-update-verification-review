#!/usr/bin/env python3
"""Draws the three overview figures of the CSR paper: the organisation of the review, the process of a round with the places at which techniques, checks and attacks act, and the classification of the included designs with its counts.

 Examples opened first: the organisation figures of Dib 2026 (Fig. 1), Ali et al. 2023 (Fig. 1),
Fu, Li et al. 2027 (Fig. 1) and Gupta et al. 2024 (Fig. 2); the taxonomies of Dib 2026 (Fig. 5) and Sharmin et al. 2026 (Fig. 10); the attacks along the process of Ali et al. 2023 (Fig. 12). Taken is what is shown, never a drawing. Icons: Phosphor duotone, as in the problem diagram.
Every count comes from stats.py. The script fails when a line of text leaves its box.   Usage: scripts/.venv/bin/python csr-review/paper/overview_figures.py"""
import importlib.util, pathlib, sys
sys.dont_write_bytecode = True
import data as D, stats as ST
_s = importlib.util.spec_from_file_location('csr_figures', pathlib.Path(__file__).with_name('figures.py')); _m = importlib.util.module_from_spec(_s); _s.loader.exec_module(_m)      # the figures of this paper, not those of the IEEE version of the same name
F, V, CF, T, box, NAVY, MID, LIGHT, ACC, ACCL = (getattr(_m, k) for k in 'F V CF T box NAVY MID LIGHT ACC ACCL'.split())
GOLD, GOLD_E, RED, REDL, WHITE, PALE = '#FDE9A9', '#C9A227', '#9B2C2C', '#F8DEDC', '#ffffff', '#EEF4FC'
def tile(x, y, w, h, ic, title, lines, fill=PALE, edge=MID, tc=NAVY, s=20): return box(x, y, w, h, fill, edge, 1.3, 8) + V.icon(ic, x + 12, y + (h - 46) / 2, 46, tc if tc != '#ffffff' else NAVY) + T(x + 70, y + h / 2 - 13 * len(lines), title, s, 'bold', c=tc) + ''.join(T(x + 70, y + h / 2 - 13 * len(lines) + 26 * (k + 1), t, s - 1) for k, t in enumerate(lines))


def organisation(s):
    b, W = [], 1240; n = s['n']
    top = [('book-open', '1  Introduction', ['Problem, contributions']), ('magnifying-glass', '2  Related surveys', ['19 surveys, three gaps']), ('brain', '3  Background', ['Techniques, blockchain']), ('list-checks', '4  Review method', ['Search, criteria, appraisal'])]
    for k, (i, t, l) in enumerate(top):
        x = 10 + k * 309; b.append(tile(x, 10, 293, 86, i, t, l, s=19)); b += [V.bold_arrow(x + 294, 53, x + 308, 53, sw=2.6, head=10)] if k < 3 else []
    b += [V.bold_arrow(620, 98, 620, 122, sw=2.8, head=12), box(10, 124, 1220, 42, NAVY, NAVY, 1, 8), T(620, 145, f'5  Results: {n} designs, grouped by the technique that conceals the updates', 20, 'bold', 'middle', WHITE)]
    q = [('lock', 'RQ1', '5.2', ['Which techniques conceal', 'the updates, and who', 'could still read them?']), ('cube', 'RQ2', '5.3', ['What does the blockchain', 'do, who combines, and', 'what is stored on it?']), ('seal-check', 'RQ3', '5.4', ['How are concealed updates', 'verified, and which', 'attacks are evaluated?']), ('timer', 'RQ4', '5.5', ['How are the designs', 'evaluated, and at', 'which overhead?'])]
    for k, (i, t, c, l) in enumerate(q):
        x = 10 + k * 309; b += [box(x, 184, 293, 156, WHITE, NAVY, 1.4, 8), V.icon(i, x + 12, 194, 46), T(x + 70, 217, f'{t}  (Section {c})', 20, 'bold', c=NAVY)] + [T(x + 146, 262 + 26 * j, u, 19.5, a='middle') for j, u in enumerate(l)] + [V.curve_arrow(x + 146, 342, 330 + k * 193, 378, sw=2.8, head=12)]
    b += [tile(230, 380, 780, 78, 'target', '6  Discussion', ['Confidentiality and verification combined; role of the blockchain; IoT'], GOLD, GOLD_E), V.bold_arrow(620, 460, 620, 484, sw=2.8, head=12)]
    end = [('warning', '7  Open challenges (RQ5)', ['Limitations of the designs,', 'eight challenges']), ('scales', '8  Limitations', ['Search, selection,', 'language models']), ('lightbulb', '9  Conclusion', ['Findings and', 'future work'])]
    for k, (i, t, l) in enumerate(end): x = 10 + k * 413; b.append(tile(x, 486, 394, 104, i, t, l)); b += [V.bold_arrow(x + 395, 538, x + 412, 538, sw=2.6, head=10)] if k < 2 else []
    return F.render('organisation', W, 600, ''.join(b))


def elbow(x1, y1, xm, y2, x2, color, sw=2.8, head=13):
    """an arrow in right angles: from x1, y1 to the right, up or down at xm, and into x2, y2 from the left"""
    return f'<path d="M {x1} {y1} H {xm} V {y2} H {x2 - head}" fill="none" stroke="{color}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/><polygon points="{x2},{y2} {x2 - head},{y2 - head * .55:.1f} {x2 - head},{y2 + head * .55:.1f}" fill="{color}" stroke="{color}"/>'


def process(s):
    b, W = [], 1240; X = [(10, 206), (268, 214), (534, 226), (812, 214), (1078, 152)]; y, h = 150, 212
    st = [('device-mobile', 'Participants', ['Train a local model', 'on their own data']), ('lock', 'Concealment', ['Homomorphic or', 'functional encryption,', 'masks, shares,', 'enclave']), ('seal-check', 'Verification', ['Content: similarity,', 'accuracy, norm', 'Training, aggregation,', 'integrity: proof, hash']), ('sigma', 'Combination', ['Contract, elected', 'nodes, server,', 'participants or', 'enclave']), ('brain', 'Global model', ['Next round'])]
    for k, ((x, w), (i, t, l)) in enumerate(zip(X, st)):
        b += [box(x, y, w, h, PALE if k in (0, 4) else WHITE, NAVY, 1.5, 9), V.icon(i, x + w / 2 - 24, y + 10, 48), T(x + w / 2, y + 74, t, 20.5, 'bold', 'middle', NAVY)] + [T(x + w / 2, y + 104 + 25 * j, u, 19, a='middle') for j, u in enumerate(l)]
        b += [V.bold_arrow(x + w + 4, y + 100, X[k + 1][0] - 4, y + 100, sw=3.2, head=14)] if k < 4 else []
    at = [(10, 206, ['Poisoning, backdoor,', 'free riding, Sybil']), (268, 214, ['Inference, collusion', 'of key holders']), (534, 226, ['Inference from values', 'that a test discloses']), (812, 214, ['Dishonest aggregator,', 'denial of service'])]
    b.append(T(1078, 47, ['Attacks, at', 'the step at', 'which they act'], 19.5, 'bold', c=RED))
    for x, w, l in at: b += [box(x, 10, w, 74, REDL, RED, 1.3, 8)] + [T(x + w / 2, 35 + 25 * j, u, 18.5, a='middle', c=RED) for j, u in enumerate(l)] + [V.bold_arrow(x + w / 2, 88, x + w / 2, y - 5, RED, 2.8, 13)]
    b += [box(268, 404, 758, 104, LIGHT, NAVY, 1.5, 9), V.icon('cube', 284, 430, 52), T(352, 432, 'Blockchain', 20.5, 'bold', c=NAVY), T(352, 459, 'Records updates or their hashes, models, identities and reputation;', 19), T(352, 484, 'its nodes or contracts verify, combine and pay rewards', 19)]
    b += [V.bold_arrow(x, y + h + 4, x, 400, sw=2.8, head=13) for x in (375, 647, 919)] + [box(10, 404, 206, 104, GOLD, GOLD_E, 1.3, 9), V.icon('eye', 20, 430, 48), T(76, 432, 'Key holder', 20, 'bold', c=NAVY), T(76, 459, 'RQ1: who can', 18.5), T(76, 484, 'read an update', 18.5), elbow(220, 456, 242, 318, 264, GOLD_E)]
    b += [box(1078, 404, 152, 104, REDL, RED, 1.3, 9)] + [T(1154, 431 + 25 * j, u, 18.5, a='middle', c=RED) for j, u in enumerate(['Tampering with', 'records; reading', 'of the ledger'])] + [V.bold_arrow(1074, 456, 1032, 456, RED, 2.8, 13)]
    for x, t in ((268, 'RQ1'), (534, 'RQ3'), (812, 'RQ2')): b += [box(x + 4, y + 4, 54, 26, NAVY, NAVY, 1, 5), T(x + 31, y + 17, t, 18.5, 'bold', 'middle', WHITE)]
    b += [box(968, 408, 54, 26, NAVY, NAVY, 1, 5), T(995, 421, 'RQ2', 18.5, 'bold', 'middle', WHITE)]
    return F.render('process', W, 520, ''.join(b))


def classification(s):
    b, W = [], 1240; g, x, c = {k: len(v) for k, v in D.MEMBERS.items()}, s['xclass'], s['combiner']; n = s['n']; comb = lambda *k: sum(c.get(i, 0) for i in k)
    COL = [('lock', 'RQ1  Concealment', 'by technique applied to the update', [('Homomorphic encryption', 'Paillier, CKKS, BFV, BGV, ElGamal', g['he']), ('Masking', 'pairwise and individual masks', g['mask']), ('Secret sharing, SMPC', 'Shamir, additive, replicated', g['share']), ('Trusted execution', 'Intel SGX, TrustZone', g['tee']), ('Other encryption', 'functional, matrix-based', g['other']), ('Combined techniques', 'mostly encryption with masks', g['comb'])]),
           ('sigma', 'RQ2  Combination', 'by party that combines the updates', [('Contract or all nodes', 'result agreed by consensus', comb('Contract or all nodes')), ('Elected nodes', 'leader, miner or committee', comb('Elected nodes')), ('Server', 'cloud, central or edge server', comb('Server', 'Edge servers')), ('Participants', 'without a further party', comb('Participants')), ('Enclave', 'inside protected hardware', comb('Enclave')), ('Other or not stated', 'e.g., the task publisher', comb('Other', 'Not stated'))]),
           ('seal-check', 'RQ3  Examination', 'by strongest test of the content', [('Concealed, complete', 'on ciphertexts, shares, by proof', x['A']), ('Concealed, in part', 'a necessary step is missing', x['B']), ('Weaker form', 'noisy copy or sum of a group', x['N'] + x['S']), ('Conflict avoided', 'readable, own or other values', x['O']), ('Not explained', 'form of the update is open', x['E']), ('No examination', 'integrity, training, sum only', x['F'])])]
    b += [box(330, 8, 580, 50, NAVY, NAVY, 1, 9), T(620, 33, f'{n} blockchain-based designs', 22, 'bold', 'middle', WHITE)]; top = max(v for *_, L in COL for _, _, v in L)
    for k, (i, t, u, L) in enumerate(COL):
        x0 = 10 + k * 413; w = 394; assert sum(v for _, _, v in L) == n, (t, sum(v for _, _, v in L), n); b += [V.curve_arrow(620, 60, x0 + w / 2, 94, sw=3, head=13), box(x0, 96, w, 76, LIGHT, NAVY, 1.4, 8), V.icon(i, x0 + 12, 110, 48), T(x0 + 72, 122, t, 21, 'bold', c=NAVY), T(x0 + 72, 150, u, 18.5)]
        for j, (a, d, v) in enumerate(L): y = 184 + j * 72; b += [box(x0, y, w, 62, WHITE, MID, 1.2, 7), f'<path d="M {x0 + 1} {y + 1} h {max((w - 2) * v / top, 2):.1f} v 60 h -{max((w - 2) * v / top, 2):.1f} z" fill="{"#DCE7F3" if not (k == 2 and j == 0) else ACCL}"/>', T(x0 + 14, y + 20, a, 20, 'bold', c=NAVY), T(x0 + 14, y + 45, d, 18.5), T(x0 + w - 14, y + 31, str(v), 24, 'bold', 'end', NAVY if not (k == 2 and j == 0) else ACC)]
    return F.render('classification', W, 184 + 6 * 72 + 2, ''.join(b))


if __name__ == '__main__':
    s = ST.stats(); s['n'] = len(D.FACT)
    for f in (organisation, process, classification): p = f(s); bad = CF.overflows(p.with_suffix('.svg').read_text()); print(p.name, bad or 'fits')
