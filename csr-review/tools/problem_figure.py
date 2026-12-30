#!/usr/bin/env python3
"""Draws the problem of the review as one round of training under three arrangements of the updates (in plaintext, concealed, concealed with a zero-knowledge proof), and marks the stage at which the problem arises.

 Columns are the stages of a round (local training, verification, combination, outcome), rows the three
arrangements; the same three devices and the same poisoned update appear in every row, so that only the arrangement changes. The values are illustrative and carry no count of the review. The locks and proofs on the arrows show that the device adds them before
sending, a cue from RoFL (IEEE S&P 2023, Figs. 1 and 11). Precedent in the journal: Ali et al. 2023, Fig. 12 (vulnerabilities by stage). The drawing primitives and icons of the earlier paper are read, never changed. The script stops when a line of text does not fit its box.
Usage: scripts/.venv/bin/python csr-review/tools/problem_figure.py NAME      (writes csr-review/figures/NAME.svg and .png; never overwrites)
"""
import pathlib, sys
sys.dont_write_bytecode = True
ROOT = pathlib.Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / 'scripts/paper_ppml'), str(ROOT / 'scripts/review')]
import figures_v122 as V  # noqa: E402
import check_figures as CF  # noqa: E402
F = V.F
OUT = ROOT / 'csr-review/figures'
NAVY, RED, GREEN, AMBER = V.NAVY, V.RED_D, V.GREEN_D, '#8A6A12'
RED_L, GREEN_L, GREY_L, BLUE_L = '#F8DEDC', '#DCECDC', '#F6F6F6', '#EEF4FC'
S, W, ROW, TOP, PITCH = 21, 1268, 190, 96, 262
X = [(20, 224), (336, 262), (642, 236), (922, 326)]                       # left edge and width of the four columns
A, B, C, BAD = 5, 7, 3, 1000                                              # illustrative updates; device C should send C and sends BAD


def rect(x, y, w, h, fill, stroke, sw=1.4, rx=8): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
def label(x, y, t, size=S, weight='normal', anchor='start', fill=F.INK, italic=False): return F.text(x, y, t if isinstance(t, list) else [t], size, weight, anchor, fill, italic=italic)


def mark(x, y, ok):
    """a tick, a cross or a question mark centred on x, y"""
    if ok is None: return label(x, y, '?', 26, 'bold', 'middle', RED)
    d = f'M {x-9} {y+1} L {x-2} {y+8} L {x+10} {y-8}' if ok else f'M {x-8} {y-8} L {x+8} {y+8} M {x+8} {y-8} L {x-8} {y+8}'
    return f'<path d="{d}" fill="none" stroke="{GREEN if ok else RED}" stroke-width="3.6" stroke-linecap="round" stroke-linejoin="round"/>'


def chip(x, y, value, concealed=False, bad=False):
    """an update as a party sees it: its value, or a lock when it is concealed"""
    c = RED if bad and not concealed else NAVY
    return rect(x, y - 20, 68, 40, '#ffffff', c, 1.6, 6) + (V.icon('lock', x + 19, y - 16, 30, NAVY) if concealed else label(x + 34, y, str(value), S, 'bold', 'middle', c))


def proof(x, y):
    """the symbol of a zero-knowledge proof, a certificate with two ribbons, centred on x, y (no tick: whether the proof is valid is known only after verification)"""
    return (f'<path d="M {x-7} {y+3} L {x-10} {y+15} L {x-4} {y+12} L {x-1} {y+16} L {x} {y+5} Z M {x+7} {y+3} L {x+10} {y+15} L {x+4} {y+12} L {x+1} {y+16} L {x} {y+5} Z" fill="#C9D3DE" stroke="{NAVY}" stroke-width="1.8" stroke-linejoin="round"/>'
            f'<circle cx="{x}" cy="{y-4}" r="10" fill="#C9D3DE" stroke="{NAVY}" stroke-width="2"/><circle cx="{x}" cy="{y-4}" r="4" fill="#ffffff" stroke="{NAVY}" stroke-width="1.6"/>')


def row(y, title, concealed, proved, results, combined, total, reads, problem, tiles):
    """one arrangement: the devices, what the verifying party sees, what the combining party obtains, and the outcome"""
    b = [label(20, y - 26, title, 23, 'bold', fill=NAVY)]
    lines = [y + 34 + 61 * k for k in range(3)]
    x, w = X[0]; b.append(rect(x, y, w, ROW, BLUE_L, F.BLUE))
    for k, (ic, n, v) in enumerate([('device-mobile', 'A', A), ('laptop', 'B', B), ('lightbulb', 'C', BAD)]):
        b += [V.icon('skull' if n == 'C' else ic, x + 8, lines[k] - 19, 38, RED if n == 'C' else NAVY), label(x + 54, lines[k], f'Device {n}', fill=RED if n == 'C' else F.INK), chip(x + 148, lines[k], v, bad=n == 'C'),
              V.bold_arrow(x + w + 6, lines[k], X[1][0] - 6, lines[k], sw=2.6, head=12)]
        mid = (x + w + X[1][0]) / 2 - 4          # what the device adds before it sends: a lock, and in (c) a proof
        if concealed: b.append(V.icon('lock', mid - (31 if proved else 14), lines[k] - 33, 28, NAVY))
        if proved: b.append(proof(mid + 15, lines[k] - 23))
    x, w = X[1]; red = 'verification' in problem; b.append(rect(x, y, w, ROW, RED_L if red else GREEN_L if not problem else GREY_L, RED if red else GREEN if not problem else F.GREY, 3.4 if red else 1.6))
    for k, (t, ok) in enumerate(results): b += [chip(x + 12, lines[k], [A, B, BAD][k], concealed, k == 2), label(x + 94, lines[k], t), mark(x + w - 22, lines[k], ok)]
    b.append(V.bold_arrow(x + w + 6, y + ROW / 2, X[2][0] - 6, y + ROW / 2, sw=2.6, head=12))
    x, w = X[2]; red = 'combination' in problem; b.append(rect(x, y, w, ROW, RED_L if red else GREEN_L if not problem else GREY_L, RED if red else GREEN if not problem else F.GREY, 3.4 if red else 1.6))
    if concealed:
        n = len(combined); wide = n * 32 + (n - 1) * 16; tw = 28 + 14 * len(str(total)); sx = x + (w - wide - tw) / 2
        for k in range(n): b.append(V.icon('lock', sx + 48 * k, y + 48, 32, NAVY) + (label(sx + 48 * k + 40, y + 64, '+', 24, 'bold', 'middle') if k < n - 1 else ''))
        b.append(label(sx + wide + 6, y + 64, f'= {total}', 24, 'bold', fill=RED if total > 100 else F.INK))
    else: b.append(label(x + w / 2, y + 64, ' + '.join(map(str, combined)) + f' = {total}', 24, 'bold', 'middle'))
    b += [V.icon('eye' if red else 'eye-slash', x + 12, y + 116, 36, RED if red else GREEN), label(x + 56, y + 134, reads, fill=RED if red else F.INK), V.bold_arrow(x + w + 6, y + ROW / 2, X[3][0] - 6, y + ROW / 2, sw=2.6, head=12)]
    x, w = X[3]
    for k, (ok, name, t) in enumerate(tiles):
        ty = y + 98 * k; c = GREEN if ok else RED
        b += [rect(x, ty, w, 92, GREEN_L if ok else RED_L, c, 1.6), V.icon(['eye-slash', 'magnifying-glass'][k], x + 10, ty + 24, 44, c), label(x + 66, ty + 29, name, S, 'bold', fill=c), label(x + 66, ty + 63, t), mark(x + w - 24, ty + 28, ok)]
    return ''.join(b)


def draw(name):
    if (OUT / f'{name}.png').exists(): raise SystemExit(f'{name} exists; a revision takes a new name')
    b = []
    for (x, w), t, who in zip(X, ['1  Local training', '2  Verification', '3  Combination', 'Outcome'], ['on the devices', 'server or blockchain nodes', 'server or blockchain nodes', '']):
        b += [label(x + w / 2, 18, t, 23, 'bold', 'middle', NAVY), label(x + w / 2, 47, who, 20, 'normal', 'middle', F.INK2, True)]
    y = TOP + 36
    b.append(row(y, '(a)  Updates in plaintext', False, False, [('accepted', True), ('accepted', True), ('rejected', False)], [A, B], A + B, 'Each update read', {'verification', 'combination'},
                 [(False, 'Privacy fails', 'Updates can leak the data'), (True, 'Security holds', 'Poisoned update removed')]))
    b.append(row(y + PITCH, '(b)  Concealed updates', True, False, [('not verifiable', None)] * 3, [A, B, BAD], A + B + BAD, 'Only the sum read', {'verification'},
                 [(True, 'Privacy holds', 'No single update is read'), (False, 'Security fails', 'Poisoned update included')]))
    b.append(row(y + 2 * PITCH, '(c)  Concealed updates, each with a zero-knowledge proof', True, True, [('proof valid', True), ('proof valid', True), ('proof invalid', False)], [A, B], A + B, 'Only the sum read', set(),
                 [(True, 'Privacy holds', 'No single update is read'), (True, 'Security holds', 'Poisoned update removed')]))
    k = y + 2 * PITCH + ROW + 42
    b += [V.icon('lock', 20, k - 17, 32, NAVY), label(58, k, 'Concealed update'), proof(262, k), label(284, k, 'Zero-knowledge proof'), V.icon('skull', 518, k - 18, 34, RED), label(560, k, f'Poisoned update: {BAD} in place of {C}'), rect(932, k - 15, 44, 28, RED_L, RED, 3.4, 5), label(988, k, 'Where the problem arises')]
    OUT.mkdir(exist_ok=True); F.OUT = OUT
    png = F.render(name, W, int(k + 34), ''.join(b)); bad = CF.overflows((OUT / f'{name}.svg').read_text())
    print(png.relative_to(ROOT), '| lines too wide for their box:', bad or 'none', '| smallest text', round(20 * 190 / 25.4 * 72 / W, 1), 'pt at 190 mm')


if __name__ == '__main__': draw(sys.argv[1]) if len(sys.argv) == 2 else sys.exit(__doc__)
