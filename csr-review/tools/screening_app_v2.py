#!/usr/bin/env python3
"""PPML Screening, version 2: the author's app for title-and-abstract screening with four questions, the answers and quoted evidence of Claude Sonnet 5.6 beside each record, and one button to save.

The four questions and criteria version 10 were approved by the author (Docs/REVIEW-QUESTIONS-V3-2026-12-27.html). All yes: include. Any
no: exclude, and that answer is the reason. Cannot tell: read the full text. Sonnet's answers are filled in; the author changes any that are wrong, and the
outcome changes with them; nothing is saved until the author presses Save. Every saved decision is logged with the seconds the record was open and the answers
that were changed. A held key never saves more than one record (in version 1, screening_app.py, it did, about twelve a second).

  reads   csr-review/screening/POOL.csv and RESULT4-pool.csv (screen4.py), or another set with --set NAME
  writes  csr-review/screening/AUTHOR-DECISIONS-<set>.csv (current state) and AUTHOR-DECISIONS-<set>-LOG.jsonl (every change)

Run:        open "csr-review/PPML Screening V2.app"
Self-test:  <python with PySide6> csr-review/tools/screening_app_v2.py --self-test OUTDIR   (off screen; writes only to OUTDIR)
"""
import collections, csv, datetime, html, json, os, pathlib, random, re, sys, time

ROOT = pathlib.Path(__file__).resolve().parents[2]
D = ROOT / 'csr-review' / 'screening'
TEST = '--self-test' in sys.argv
if TEST: os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PySide6.QtCore import QLockFile, QSettings, Qt, QTimer, QUrl                                                     # noqa: E402
from PySide6.QtGui import QDesktopServices, QKeySequence, QShortcut                                                    # noqa: E402
from PySide6.QtWidgets import (QApplication, QButtonGroup, QCheckBox, QComboBox, QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget,
                               QListWidgetItem, QMainWindow, QMessageBox, QPlainTextEdit, QPushButton, QScrollArea, QSplitter, QTextBrowser,
                               QVBoxLayout, QWidget)                                                                   # noqa: E402

csv.field_size_limit(10 ** 9)
YN = [('yes', 'Yes'), ('unsure', "Can't tell"), ('no', 'No')]
QUESTIONS = [
    ('q1', 'Setting: does it concern a machine learning system for the IoT, edge or next-generation networks?', 'The IoT in general counts.'),
    ('q2', 'Privacy preservation: does it employ a privacy-preserving technique beyond federated learning?', "Can't tell: privacy is claimed but no technique is named."),
    ('q3', 'Distributed ledger: is a blockchain part of the design?', 'No when blockchain is only background or future work.'),
    ('q4', 'Threats and verification: does it address a threat to the learning, or verify the model updates?', 'Tick what applies below.'),
]
ATTACKS = [('poisoning', 'Poisoning'), ('fake or malicious participants', 'Byzantine or Sybil participants'), ('free riding', 'Free riding'), ('denial of service', 'Denial of service (DDoS)'), ('checking the updates', 'Update verification')]
WHY = {'kind': 'it is neither a design nor a survey', 'q1': 'it concerns no machine learning system for these networks', 'q2': 'it employs no privacy-preserving technique of its own', 'q3': 'no blockchain is part of the design', 'q4': 'it addresses no threat to the learning and verifies no updates'}
FIELDS = ['id', 'decision', 'why', 'kind', 'q1', 'q2', 'q3', 'q4', 'attacks', 'comment', 'decided_at', 'seconds_open', 'changed_from_sonnet', 'sonnet_recommend', 'sonnet_why', 'title', 'doi']
MARK = {'': '○', 'INCLUDE': '✔', 'UNSURE': '◐', 'EXCLUDE': '✕'}
WORD = {'INCLUDE': 'Include', 'UNSURE': 'Full-text assessment', 'EXCLUDE': 'Exclude'}
HILITE = [('#c9f0cf', r'privacy[\w-]*|private|confidential\w*|homomorphic|secret[- ]shar\w*|secure aggregation|multi-?party computation|differential\w* privat\w*|mask\w*|anonym\w*|pseudonym\w*|zero-knowledge|encrypt\w*|trusted execution|enclave'),
          ('#ffd3df', r'block-?chain\w*|ledger\w*|smart contract\w*|consensus|on-chain|hyperledger|ethereum'),
          ('#c8eeee', r'internet of [\w-]+|\bi?iot\b|iomt|iov|edge|fog|vehic\w*|5g|6g|uav\w*|drone\w*|smart (?:grid|home|cit\w+|health\w*)|sensor\w*'),
          ('#ffe8b3', r'poison\w*|byzantine|sybil|malicious|backdoor\w*|free-?rid\w*|verif\w*|audit\w*')]


def rows(p): return list(csv.DictReader(open(p, encoding='utf-8-sig')))


def outcome(a):
    """All yes: include. Any no: exclude, and the first no is the reason. Otherwise the full text decides (as in screen4.py)."""
    if a.get('kind') == 'neither': return 'EXCLUDE', 'kind'
    for q in ('q1', 'q2', 'q3', 'q4'):
        if a.get(q) == 'no': return 'EXCLUDE', q
    return ('INCLUDE', '') if all(a.get(q) == 'yes' for q in ('q1', 'q2', 'q3', 'q4')) else ('UNSURE', '')


def near_miss(r):
    """Would be excluded on one answer only, where the abstract may simply not say it (the misses of the tests on known studies were of this kind)."""
    return r['recommend'] == 'EXCLUDE' and r['kind'] == 'design' and [r[q] for q in ('q1', 'q2', 'q3', 'q4')].count('no') == 1 and r['q3'] == 'yes'


class Store:
    def __init__(self, path):
        self.path, self.log = path, path.with_name(path.stem + '-LOG.jsonl')
        self.state = {r['id']: r for r in rows(path)} if path.exists() else {}

    def put(self, rec):
        self.state[rec['id']] = {k: str(rec.get(k, '')) for k in FIELDS}
        tmp = self.path.with_suffix('.tmp')
        with open(tmp, 'w', newline='', encoding='utf-8') as f: w = csv.DictWriter(f, FIELDS); w.writeheader(); w.writerows(self.state.values())
        os.replace(tmp, self.path)
        with open(self.log, 'a', encoding='utf-8') as f: f.write(json.dumps({'time': datetime.datetime.now().isoformat(timespec='seconds'), **self.state[rec['id']]}, ensure_ascii=False) + '\n')


class Window(QMainWindow):
    def __init__(self, name='pool', out=D):
        super().__init__(); pool = {r['id']: r for r in rows(D / f'{name.upper()}.csv')}
        self.recs = [{**dict.fromkeys(('abstract', 'keywords', 'q2_quote', 'q3_quote', 'q4_quote'), ''), **pool[r['id']], **{k: v for k, v in r.items() if k not in ('title', 'abstract', 'keywords')}} for r in rows(D / f'RESULT4-{name}.csv') if r['kind'] != 'survey']          # surveys are related work, not studies under review (the author)
        self.recs.sort(key=lambda r: ({'INCLUDE': 0, 'UNSURE': 1, 'EXCLUDE': 2}[r['recommend']], r['kind'] != 'design', -int(r['year'] or 0), r['title']))
        clear = [r['id'] for r in self.recs if r['recommend'] == 'EXCLUDE' and not near_miss(r)]; self.sample = set(random.Random(20261227).sample(clear, min(100, len(clear))))   # always the same sample
        c = D / f'CLOSEST-{name}.json'; self.close_ids = set(json.loads(c.read_text())) if c.exists() else set()      # they conceal the update by cryptography or an enclave and check it
        self.store = Store(out / f'AUTHOR-DECISIONS-{name}.csv'); self.cur = None; self.opened = 0.0; self.ans = {}
        self.setWindowTitle(f'PPML Screening: {len(self.recs)} records'); self.resize(1480, 900); self.build(); self.filter.setCurrentIndex(0 if self.close_ids else 1); self.fill()

    def build(self):
        sp = QSplitter(); self.setCentralWidget(sp); left = QWidget(); lv = QVBoxLayout(left); self.filter = QComboBox()
        for k, t in (('close', 'START HERE: the abstract states both (conceals and verifies updates)'), ('inc', 'Designs recommended for inclusion'), ('uns', 'Designs for full-text assessment'), ('near', 'Borderline exclusions (one No only)'), ('sample', 'Verification sample: 100 clear exclusions'), ('done', 'What I have decided'),
                     ('differs', 'Where I changed the outcome'), ('all', 'All records')): self.filter.addItem(t, k)
        self.search = QLineEdit(placeholderText='Search'); self.list = QListWidget(); self.count = QLabel(); self.count.setWordWrap(True)
        for w in (self.filter, self.search, self.list, self.count): lv.addWidget(w)
        self.filter.currentIndexChanged.connect(self.fill); self.search.textChanged.connect(self.fill); self.list.currentItemChanged.connect(lambda c, _: c and self.show_rec(c.data(Qt.ItemDataRole.UserRole)))
        self.view = QTextBrowser(); self.view.setOpenLinks(False); self.view.anchorClicked.connect(QDesktopServices.openUrl)
        box = QWidget(); v = QVBoxLayout(box); v.setSpacing(9); self.kind = QButtonGroup(self); h = QHBoxLayout(); h.addWidget(QLabel('<b>This is a</b>'))
        for val, text in (('design', 'Design'), ('survey', 'Survey'), ('neither', 'Neither')): h.addWidget(self.button(self.kind, 'kind', val, text))
        h.addStretch(1); v.addLayout(h); self.groups, self.notes = {'kind': self.kind}, {}
        for i, (key, q, hint) in enumerate(QUESTIONS, 1):
            lab = QLabel(f'<b>{i}. {q}</b><br><span style="color:#777">{hint}</span>'); lab.setWordWrap(True); v.addWidget(lab); g = QButtonGroup(self); h = QHBoxLayout()
            for val, text in YN: h.addWidget(self.button(g, key, val, text))
            h.addStretch(1); v.addLayout(h); self.groups[key] = g
        self.angle = {}; grid = QGridLayout()
        for i, (a, t) in enumerate(ATTACKS): c = QCheckBox(t); c.setFocusPolicy(Qt.FocusPolicy.NoFocus); grid.addWidget(c, i // 2, i % 2); self.angle[a] = c
        v.addLayout(grid); self.out = QLabel(); self.out.setWordWrap(True); self.out.setTextFormat(Qt.TextFormat.RichText); v.addWidget(self.out)
        self.comment = QPlainTextEdit(placeholderText='Note (optional)'); self.comment.setMaximumHeight(56); v.addWidget(self.comment)
        self.save = QPushButton('Save and go to the next  (Return)'); self.save.setFocusPolicy(Qt.FocusPolicy.NoFocus); self.save.setStyleSheet('font-weight:600; padding:9px'); self.save.clicked.connect(self.decide); v.addWidget(self.save)
        self.state = QLabel(); self.state.setWordWrap(True); v.addWidget(self.state); v.addStretch(1); sc = QScrollArea(); sc.setWidget(box); sc.setWidgetResizable(True)
        for w in (left, self.view, sc): sp.addWidget(w)
        sp.setSizes([350, 680, 450]); self.setStyleSheet('QPushButton{padding:5px 11px} QPushButton[val="yes"]:checked,QPushButton[val="design"]:checked,QPushButton[val="survey"]:checked{background:#2e7d32;color:white} '
                                                         'QPushButton[val="no"]:checked,QPushButton[val="neither"]:checked{background:#c62828;color:white} QPushButton[val="unsure"]:checked{background:#b26a00;color:white}')
        for k, f in (('Return', self.decide), ('Down', lambda: self.move(1)), ('Up', lambda: self.move(-1))): s = QShortcut(QKeySequence(k), self, activated=f); s.setAutoRepeat(k != 'Return')   # a held key never saves twice

    def button(self, g, key, val, text):
        b = QPushButton(text, checkable=True); b.setAutoDefault(False); b.setFocusPolicy(Qt.FocusPolicy.NoFocus); b.setProperty('val', val); g.addButton(b); b.clicked.connect(lambda: self.answer(key, val)); return b

    def keep(self, r):
        k = self.filter.currentData(); s = self.store.state.get(r['id'], {}); d = s.get('decision', ''); q = self.search.text().lower().strip(); rec, des = r['recommend'], r['kind'] == 'design'
        ok = {'close': r['id'] in self.close_ids, 'inc': des and rec == 'INCLUDE', 'uns': des and rec == 'UNSURE', 'near': near_miss(r), 'surv': r['kind'] == 'survey' and rec != 'EXCLUDE', 'sample': r['id'] in self.sample, 'done': bool(d), 'differs': bool(d) and d != rec, 'all': True}[k]
        return ok and (not d or k in ('done', 'differs', 'all')) and (not q or q in (r['title'] + ' ' + r['abstract']).lower())

    def fill(self, *_):
        self.list.blockSignals(True); self.list.clear(); show = [r for r in self.recs if self.keep(r)]
        for r in show: d = self.store.state.get(r['id'], {}).get('decision', ''); it = QListWidgetItem(f"{MARK[d]} {r['year']}  {r['title']}"); it.setData(Qt.ItemDataRole.UserRole, r['id']); it.setToolTip(r['title']); self.list.addItem(it)
        self.list.blockSignals(False); self.progress(); self.save.setEnabled(bool(show))
        if show: self.list.setCurrentRow(0); self.show_rec(show[0]['id'])
        else: self.cur = None; self.view.setHtml('<p>Nothing left in this list.</p>')

    def progress(self):
        st = self.store.state; n = lambda f: f"{sum(1 for r in self.recs if f(r) and r['id'] in st)} of {sum(1 for r in self.recs if f(r))}"; t = collections.Counter(s['decision'] for s in st.values())
        self.count.setText(f"Both stated in the abstract: {n(lambda r: r['id'] in self.close_ids)} done<br>Recommended for inclusion: {n(lambda r: r['kind'] == 'design' and r['recommend'] == 'INCLUDE')} done<br>Full-text assessment: {n(lambda r: r['kind'] == 'design' and r['recommend'] == 'UNSURE')} done<br>Borderline exclusions: {n(near_miss)} done<br>"
                           f"<b>You so far:</b> include {t['INCLUDE']}, read {t['UNSURE']}, exclude {t['EXCLUDE']}")

    def move(self, d):
        if self.list.count(): self.list.setCurrentRow(max(0, min(self.list.count() - 1, self.list.currentRow() + d)))

    def mark(self, text, quotes):
        t = html.escape(text)
        for q in quotes:
            w = [re.escape(html.escape(x)) for x in re.findall(r'[A-Za-z0-9]+', q or '')]
            if w: t = re.sub(r'[^A-Za-z0-9<>]+'.join(w), lambda m: f'\x01{m.group(0)}\x02', t, count=1, flags=re.I)
        for col, pat in HILITE: t = re.sub(rf'(?<![\w#"-])(?:{pat})(?![\w-])(?![^<]*>)(?![^<]*</span>)', lambda m: f'<span style="background:{col}">{m.group(0)}</span>', t, flags=re.I)
        return t.replace('\x01', '<u><b>').replace('\x02', '</b></u>')

    def show_rec(self, i):
        r = self.cur = next(x for x in self.recs if x['id'] == i); s = self.store.state.get(i, {}); self.opened = time.monotonic(); quotes = [r['q2_quote'], r['q3_quote'], r['q4_quote']]
        link = f'<a href="https://doi.org/{html.escape(r["doi"])}">{html.escape(r["doi"])}</a>' if r['doi'] else 'no DOI'; note = '; '.join(x.rstrip('.') for x in (r['reason'], r['q4_reason']) if x)
        self.view.setHtml(f'<h2>{self.mark(r["title"], quotes)}</h2><p style="color:#777">{html.escape(r["year"])} · {html.escape(r["venue"])} · {link}</p><p style="background:#eef3f8;color:#1d2330"><b>Sonnet:</b> {html.escape(note)}.</p>'
                          f'<p style="font-size:15px;line-height:150%">{self.mark(r["abstract"], quotes) or "<i>The abstract is not part of the public archive; the link opens the publication.</i>"}</p><p><b>Keywords:</b> {self.mark(r["keywords"], quotes)}</p>'
                          '<p style="color:#777">Underlined: the words Sonnet relied on. Green privacy, pink blockchain, blue setting, yellow attacks and checks.</p>')
        src = s if s else r; self.ans = {k: src.get(k, '') or ('unsure' if k == 'q4' and r['recommend'] != 'EXCLUDE' else '') for k in self.groups}; have = {x.strip() for x in (src.get('attacks') or '').split(';')}
        for a, c in self.angle.items(): c.setChecked(a in have)
        self.comment.setPlainText(s.get('comment', '')); self.state.setText(f'You saved: <b>{WORD[s["decision"]]}</b>, {s["decided_at"][:16].replace("T", " ")}' if s else 'Not saved yet.'); self.paint()

    def paint(self):
        for k, g in self.groups.items():
            g.setExclusive(False)
            for b in g.buttons(): b.setChecked(b.property('val') == self.ans[k])
            g.setExclusive(True)
        d, why = outcome(self.ans); col = {'INCLUDE': '#2e7d32', 'UNSURE': '#b26a00', 'EXCLUDE': '#c62828'}[d]
        self.out.setText(f'<span style="color:{col};font-size:15px"><b>{WORD[d]}</b></span>' + (f' because {WHY[why]}' if why else ' : every answer is yes' if d == 'INCLUDE' else ' : the abstract does not settle it'))

    def answer(self, k, v): self.ans[k] = v; self.paint()

    def decide(self):
        sec = time.monotonic() - self.opened
        if not self.cur or sec < 1.0: return                       # a second press meant for the record before
        r = self.cur; d, why = outcome(self.ans); att = '; '.join(a for a, c in self.angle.items() if c.isChecked()); was = {x.strip() for x in (r['attacks'] or '').split(';') if x.strip()}
        changed = [k for k in self.ans if self.ans[k] != (r.get(k) or self.ans[k] if k == 'q4' else r.get(k, ''))] + (['attacks'] if {x for x in att.split('; ') if x} != was else [])
        self.store.put({'id': r['id'], 'decision': d, 'why': why, **self.ans, 'attacks': att, 'comment': self.comment.toPlainText().strip(), 'decided_at': datetime.datetime.now().isoformat(timespec='seconds'), 'seconds_open': round(sec, 1),
                        'changed_from_sonnet': '; '.join(changed), 'sonnet_recommend': r['recommend'], 'sonnet_why': r['why'], 'title': r['title'], 'doi': r['doi']})
        row = self.list.currentRow(); it = self.list.currentItem(); it and it.setText(MARK[d] + it.text()[1:]); self.progress()
        self.list.setCurrentRow(row + 1) if row + 1 < self.list.count() else self.fill()


def self_test(out):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True); [f.unlink() for f in out.glob('AUTHOR-DECISIONS-*')]; name = sys.argv[sys.argv.index('--set') + 1] if '--set' in sys.argv else 'pool'
    app = QApplication(sys.argv); w = Window(name, out); w.show(); app.processEvents(); ok = []; st = w.store.state; first = w.cur['id']
    w.decide(); ok.append(('a press within a second is ignored', not st)); w.opened -= 5; w.decide(); ok.append(("Sonnet's answers saved as they stand give its own outcome", st[first]['decision'] == st[first]['sonnet_recommend'] and not st[first]['changed_from_sonnet']))
    ok.append(('the next record opens unsaved', w.cur['id'] != first and w.state.text() == 'Not saved yet.')); second = w.cur['id']; w.answer('q3', 'no'); ok.append(('a No turns the outcome into an exclusion with its reason', 'no blockchain is part of the design' in w.out.text()))
    w.opened -= 5; w.decide(); ok.append(('the exclusion is saved with its reason and the changed answer', (st[second]['decision'], st[second]['why'], 'q3' in st[second]['changed_from_sonnet']) == ('EXCLUDE', 'q3', True)))
    third = w.cur['id']; [w.answer(q, 'yes') for q in ('q1', 'q2', 'q3', 'q4')]; ok.append(('all yes gives include', 'Include' in w.out.text())); w.answer('q2', 'unsure'); ok.append(("can't tell gives the full text", 'Full-text' in w.out.text()))
    ok.append(('the save key does not repeat', all(not k.autoRepeat() for k in w.findChildren(QShortcut) if k.key().toString() == 'Return'))); again = Window(name, out); ok.append(('decisions survive a restart', set(again.store.state) == {first, second})); ok.append(('every change is in the log', len(open(w.store.log).readlines()) == 2))
    for i in range(w.filter.count()): w.filter.setCurrentIndex(i); app.processEvents()
    w.filter.setCurrentIndex(0 if w.close_ids else 1); app.processEvents(); w.grab().save(str(out / 'app.png')); [print('PASS' if v else 'FAIL', t) for t, v in ok]; print(w.count.text().replace('<br>', ' | ')); sys.exit(0 if all(v for _, v in ok) else 1)


def main():
    if TEST: self_test(sys.argv[sys.argv.index('--self-test') + 1])
    app = QApplication(sys.argv); app.setApplicationName('PPML Screening V2'); name = sys.argv[sys.argv.index('--set') + 1] if '--set' in sys.argv else 'pool'
    if not (D / f'RESULT4-{name}.csv').exists(): print('The records of the screening are not in this copy. They are contained in the archive at https://doi.org/10.5281/zenodo.25775929: copy its folder csr-review/screening/ to this place.', flush=True); QMessageBox.information(None, 'PPML Screening', 'The records of the screening are not in this copy. They are contained in the archive at https://doi.org/10.5281/zenodo.25775929: copy its folder csr-review/screening/ to this place.'); sys.exit(1)
    lock = QLockFile(str(D / f'.app-{name}.lock')); lock.setStaleLockTime(0)
    if not lock.tryLock(200): QMessageBox.warning(None, 'PPML Screening', 'The app is already open. Use that window, so that no decision is lost.'); sys.exit(1)
    w = Window(name); st = QSettings('Abertay', 'PPMLScreeningV2'); g = st.value('geometry'); g is not None and w.restoreGeometry(g); w.show(); code = app.exec(); st.setValue('geometry', w.saveGeometry()); sys.exit(code)


if __name__ == '__main__':
    main()
