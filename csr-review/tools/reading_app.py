#!/usr/bin/env python3
"""PPML Reading: the author's app for the full-text questions (seven for a design, three for a survey), each answer of the language model beside the PDF, to be confirmed or corrected one question at a time.

Left: the designs recommended for inclusion; a design recommended for
exclusion is not listed, stays in csr-review/reading/ with its reason, and is listed in RECOMMENDATIONS.csv. A "?" marks one to be looked at closely. Middle: one question, its short answer and its rows; click a row to see the quoted words in the PDF;
double-click a cell to correct it. "This is right" and "Next" are one button; if anything was changed it is recorded as corrected. A design opens on
"Decide": Claude's recommendation (include, or exclude with the criterion that is not met), the seven short answers, each a link to its place in the PDF,
and two buttons; the author's one decision per paper. Nothing is decided in advance. The quality appraisal
is shown under the questions and follows from the answers; it is never filled in. Right: the PDF. Questions and appraisal: csr-review/tools/reading.py.

  reads and writes  csr-review/reading/<ID>.json (Sonnet's own answers are kept in reading/history/<ID>-sonnet.json before the first correction)
  writes            csr-review/reading/AUTHOR-READING.json (what the author decided, confirmed or corrected; no times are recorded, at the author's word) and AUTHOR-READING-LOG.jsonl

Run: open "csr-review/PPML Reading.app"      Self-test: notes-verifier/.venv/bin/python csr-review/tools/reading_app.py --self-test OUTDIR
"""
import copy, json, os, pathlib, shutil, sys, time
ROOT = pathlib.Path(__file__).resolve().parents[2]; HERE = ROOT / 'notes-verifier'                   # its PDF viewer is used as it is
sys.path[:0] = [str(pathlib.Path(__file__).resolve().parent), str(HERE)]
TEST = '--self-test' in sys.argv
DEBUG = os.environ.get('PPML_DEBUG') == '1'
if DEBUG: os.environ['QT_LOGGING_RULES'] = 'qt.qpa.input*=true;qt.qpa.window=true;qt.qpa.application=true;qt.qpa.events*=true;qt.qpa.mouse*=true;qt.qpa.cursor*=true'
if TEST: os.environ['QT_QPA_PLATFORM'] = 'offscreen'
from PySide6 import QtCore, QtGui, QtWidgets as W
from PySide6.QtCore import Qt
import app as nv
import reading as R
import fulltext_eligibility as F

D = ROOT / 'csr-review/reading'


class Choices(W.QStyledItemDelegate):
    """A cell with fixed values offers them as a list; any other cell is free text."""
    def __init__(self, table, cols): super().__init__(table); self.cols = cols
    def createEditor(self, parent, opt, ix):
        v = self.cols[ix.column()][1] if ix.column() < len(self.cols) else None
        if not v: return super().createEditor(parent, opt, ix)
        c = W.QComboBox(parent); c.addItems(v); c.activated.connect(lambda: (self.commitData.emit(c), self.closeEditor.emit(c))); return c
    def setEditorData(self, e, ix): e.setCurrentText(ix.data()) if isinstance(e, W.QComboBox) else super().setEditorData(e, ix)
    def setModelData(self, e, m, ix): m.setData(ix, e.currentText()) if isinstance(e, W.QComboBox) else super().setModelData(e, m, ix)


class Window(W.QMainWindow):
    def __init__(self, folder=D):
        super().__init__(); self.dir = folder; self.rec_path = folder / 'AUTHOR-READING.json'; self.rec = json.loads(self.rec_path.read_text()) if self.rec_path.exists() else {}
        self.studies = [json.loads(f.read_text(encoding='utf-8')) for f in sorted(folder.glob('*.json')) if f.name != 'AUTHOR-READING.json']; self.elig = F.results(); self.advice = {s['id']: F.recommend(s, self.elig) for s in self.studies if s['kind'] == 'design'}
        self.studies = [s for s in self.studies if s['id'] in self.rec or self.advice.get(s['id'], ('',))[0] == 'include']; self.advice = {s['id']: self.advice[s['id']] for s in self.studies if s['id'] in self.advice}      # the author: only the recommended designs
        order = {('include', True): 0, ('include', False): 1, ('exclude', False): 2, ('exclude', True): 3}; cites = F.per_year(); self.studies.sort(key=lambda s: (order.get(self.advice.get(s['id'], ('', 0))[:2], 9), F.label(s['id'], self.elig) == 'general', -cites.get(s['id'], 0), s['title'].lower())); self.s = None; self.qi = 0; self.opened = 0.0; self.filling = False
        self.setWindowTitle(f'PPML Reading: {len(self.studies)} studies'); self.resize(1560, 920); sp = W.QSplitter(); self.setCentralWidget(sp)
        left = W.QWidget(); v = W.QVBoxLayout(left); self.search = W.QLineEdit(placeholderText='Search'); self.list = W.QListWidget(); self.list.setWordWrap(True); self.total = W.QLabel(); [v.addWidget(x) for x in (self.search, self.list, self.total)]
        self.search.textChanged.connect(self.fill_list); self.list.currentItemChanged.connect(lambda c, _: c and self.open(c.data(Qt.ItemDataRole.UserRole)))
        mid = W.QWidget(); m = W.QVBoxLayout(mid); self.head = W.QLabel(); self.head.setWordWrap(True); m.addWidget(self.head); self.tabs = W.QHBoxLayout(); m.addLayout(self.tabs); self.q = W.QLabel(); self.q.setWordWrap(True); m.addWidget(self.q)
        self.answer = W.QPlainTextEdit(); self.answer.setMaximumHeight(92); self.answer.textChanged.connect(self.changed); m.addWidget(self.answer); self.area = W.QVBoxLayout(); m.addLayout(self.area, 1)
        self.note = W.QLineEdit(placeholderText='Note (optional)'); m.addWidget(self.note)
        self.choice = W.QWidget(); cl = W.QHBoxLayout(self.choice); cl.setContentsMargins(0, 0, 0, 0); self.pick = {}
        for k, lab in F.DECISIONS.items(): b = W.QPushButton(f'{lab}   ({k[0].upper()})'); b.setFocusPolicy(Qt.FocusPolicy.NoFocus); b.clicked.connect(lambda _=False, k=k: self.decide(k)); cl.addWidget(b); self.pick[k] = b
        m.addWidget(self.choice); self.ok = W.QPushButton(); self.ok.setStyleSheet('font-weight:600; padding:9px'); self.ok.setFocusPolicy(Qt.FocusPolicy.NoFocus); self.ok.clicked.connect(self.confirm); m.addWidget(self.ok)
        self.keys = []      # as in the screening app of the IEEE version; a text field keeps its letters
        for seq, fn in (('I', lambda: self.key_decide('include')), ('E', lambda: self.key_decide('exclude')), ('J', lambda: self.step(1)), ('Right', lambda: self.step(1)), ('K', lambda: self.step(-1)), ('Left', lambda: self.step(-1))):
            sc = QtGui.QShortcut(QtGui.QKeySequence(seq), self, activated=fn); sc.setAutoRepeat(False); self.keys.append(sc)
        self.state = W.QLabel(); m.addWidget(self.state); self.app_ = W.QLabel(); self.app_.setWordWrap(True); self.app_.setStyleSheet('background:#eef3f8; color:#1d2330; padding:8px'); m.addWidget(self.app_)
        p = nv.Paths(HERE); self.pdf = nv.PdfView(p); self.pdf.message.connect(lambda t: self.statusBar().showMessage(t, 8000)); [sp.addWidget(x) for x in (left, mid, self.pdf)]; sp.setSizes([260, 680, 620]); self.fill_list()

    # ---- progress
    def done(self, s): return sum(1 for q in s['answers'] if self.rec.get(s['id'], {}).get(q))
    def fill_list(self, *_):
        t = self.search.text().lower(); self.list.blockSignals(True); self.list.clear()
        for s in self.studies:
            if t in (s['id'] + s['title']).lower(): it = W.QListWidgetItem(self.line(s)); it.setData(Qt.ItemDataRole.UserRole, s['id']); self.list.addItem(it)
        self.list.blockSignals(False); self.count()
        if self.list.count() and self.s is None: self.list.setCurrentRow(next((j for j in range(self.list.count()) if not self.rec.get(self.list.item(j).data(Qt.ItemDataRole.UserRole), {}).get('decision')), 0))      # the first study not yet decided
    def line(self, s):
        d = self.rec.get(s['id'], {}).get('decision', {}).get('is'); a = self.advice.get(s['id'])
        return (f'✔ {F.DECISIONS[d]}: ' if d else f'{F.DECISIONS[a[0]]}{"" if a[1] else "?"}: ' if a else '') + s['title']
    def count(self):
        n = [self.rec.get(i, {}).get('decision', {}).get('is') for i in self.advice]; self.total.setText(f'{len(n) - n.count(None)} of {len(n)} papers decided' + (''.join(f'\n{lab}: {n.count(k)}' for k, lab in F.DECISIONS.items()) if any(n) else ''))
    def refresh_list(self):
        it = self.list.currentItem(); s = self.s
        if it: it.setText(self.line(s))
        self.count()

    # ---- one study, one question
    def clear(self, layout):
        while layout.count():
            x = layout.takeAt(0).widget()
            if x: x.hide(); x.setParent(None); x.deleteLater()          # gone at once, not when Qt next has time

    def open(self, i):
        self.s = next(x for x in self.studies if x['id'] == i); s = self.s; form = R.FORM[s['kind']]; [s['answers'].setdefault(k, {'answer': '', 'tables': {}}) for k, *_ in form]; facts = ' · '.join(f'{k}: {v}' for k, v in s.get('facts', {}).items() if v and v != R.NS)
        self.head.setText(f'<b style="font-size:15px">{s["title"]}</b><br><span style="color:#777">{facts}</span>')
        self.clear(self.tabs)
        self.tab = []; self.dec = W.QPushButton('Decide', checkable=True); self.dec.setFocusPolicy(Qt.FocusPolicy.NoFocus); self.dec.clicked.connect(self.show_decision); self.dec.setVisible(s['kind'] == 'design'); self.tabs.addWidget(self.dec)
        for k, _ in enumerate(form): b = W.QPushButton(str(k + 1), checkable=True); b.setFocusPolicy(Qt.FocusPolicy.NoFocus); b.setFixedWidth(46); b.clicked.connect(lambda _=False, k=k: self.show_q(k)); self.tabs.addWidget(b); self.tab.append(b)
        self.tabs.addStretch(1); place = s.get('folder') or f'csr-review/papers/{s["id"]}'; pdf = next(iter(sorted((ROOT / place).glob('*.pdf'))), None)
        if pdf: self.pdf.open(s['id'], pdf)
        else: self.pdf.close_doc(); self.statusBar().showMessage(f'The publication is not in this copy. Place its PDF in {place}/ to see it here.')
        if s['kind'] == 'design': self.show_decision()
        else: self.show_q(next((k for k, f in enumerate(form) if not self.rec.get(i, {}).get(f[0])), 0))

    def show_decision(self, *_):
        s = self.s; self.filling = True; self.opened = time.monotonic(); self.clear(self.area); self.tables = {}; self.dirty = False; form = R.FORM[s['kind']]; self.advice[s['id']] = F.recommend(s, self.elig); k, sure, why = self.advice[s['id']]
        self.dec.setChecked(True); [b.setChecked(False) for b in self.tab]; [x.setVisible(False) for x in (self.answer, self.ok, self.app_)]; self.choice.setVisible(True)
        self.q.setText('<b style="font-size:15px">Is this study included in the review?</b>'); row = lambda key: next((r for t in s['answers'][key]['tables'].values() for r in t if r.get('quote')), None)
        esc = lambda t: str(t).replace('&', '&amp;').replace('<', '&lt;'); items = ''.join(f'<p style="margin:7px 0"><b>{j + 1}. {esc(q.split(":")[0])}.</b> {esc(s["answers"][key]["answer"])}' + (f' <a href="{key}">page {row(key)["page"]}</a>' if row(key) else '') + '</p>' for j, (key, q, _, _) in enumerate(form))
        b = W.QTextBrowser(); b.setOpenLinks(False); b.anchorClicked.connect(lambda u: (lambda r: (self.pdf.go_to_page(int(r['page']), r['quote']), self.statusBar().showMessage(f'"{r["quote"]}"', 20000)))(row(u.toString())))
        b.setHtml(f'<p style="background:#eef3f8; color:#1d2330"><b>Claude recommends: {F.DECISIONS[k]}</b>{"" if sure else " (please look closely)"}<br>{esc(why)}</p>{items}'); self.area.addWidget(b, 1)
        d = self.rec.get(s['id'], {}).get('decision'); self.note.setText((d or {}).get('note', '')); self.state.setText(f'You decided: {F.DECISIONS[d["is"]]}' if d else 'Not decided yet.')
        [x.setStyleSheet('padding:9px' + ('; font-weight:600' if d and d['is'] == n else '')) for n, x in self.pick.items()]; self.filling = False; r = row('r4') or row('r1')
        if r: QtCore.QTimer.singleShot(0, lambda: self.pdf.go_to_page(int(r['page']), r['quote']))

    def key_decide(self, k):
        if self.choice.isVisible(): self.decide(k)
        else: self.statusBar().showMessage('I and E decide on the page "Decide".', 6000)
    def step(self, d):
        if self.list.count(): self.list.setCurrentRow(max(0, min(self.list.count() - 1, self.list.currentRow() + d)))

    def decide(self, k):
        sec = time.monotonic() - self.opened
        if sec < 1.0: return                                         # a second press meant for the paper before
        s = self.s; a = self.advice[s['id']]; e = {'is': k, 'note': self.note.text().strip(), 'recommended': a[0], 'why': a[2]}; self.rec.setdefault(s['id'], {})['decision'] = e; nv.write_atomically(self.rec_path, json.dumps(self.rec, ensure_ascii=False, indent=1))
        with open(self.dir / 'AUTHOR-READING-LOG.jsonl', 'a', encoding='utf-8') as g: g.write(json.dumps({'id': s['id'], 'question': 'decision', **e}, ensure_ascii=False) + '\n')
        self.refresh_list(); n = self.list.count(); here = self.list.currentRow(); nxt = next((j % n for j in range(here + 1, here + n) if not self.rec.get(self.list.item(j % n).data(Qt.ItemDataRole.UserRole), {}).get('decision')), None)
        self.show_decision() if nxt is None else self.list.setCurrentRow(nxt)

    def show_q(self, k):
        self.filling = True; self.qi = k; self.opened = time.monotonic(); key, text, rq, tabs = R.FORM[self.s['kind']][k]; a = self.s['answers'][key]; self.dirty = False; self.dec.setChecked(False); [x.setVisible(True) for x in (self.answer, self.ok)]; self.choice.setVisible(False)
        self.q.setText(f'<b style="font-size:15px">{k + 1}. {text}</b> <span style="color:#777">({rq})</span>'); self.answer.setPlainText(a['answer'])
        self.clear(self.area)
        self.tables = {}
        for name, cols, _ in tabs:
            h = W.QWidget(); hl = W.QHBoxLayout(h); hl.setContentsMargins(0, 4, 0, 0); hl.addWidget(W.QLabel(f'<b>{name}</b>')); hl.addStretch(1); t = W.QTableWidget(0, len(cols) + 1)
            for lab, fn in (('Add a row', lambda _=False, n=name: self.add(n)), ('Remove the row', lambda _=False, n=name: self.remove(n))): b = W.QPushButton(lab); b.setFocusPolicy(Qt.FocusPolicy.NoFocus); b.clicked.connect(fn); hl.addWidget(b)
            t.setHorizontalHeaderLabels([c.capitalize() for c, _ in cols] + ['Page']); t.setWordWrap(True); t.verticalHeader().setVisible(False); hd = t.horizontalHeader(); hd.setSectionResizeMode(W.QHeaderView.ResizeMode.Stretch); hd.setSectionResizeMode(len(cols), W.QHeaderView.ResizeMode.ResizeToContents)
            hd.setDefaultAlignment(Qt.AlignmentFlag.AlignLeft | Qt.TextFlag.TextWordWrap); t.setItemDelegate(Choices(t, cols)); t.setSelectionBehavior(W.QAbstractItemView.SelectionBehavior.SelectRows)
            t.cellClicked.connect(lambda r, _c, n=name: self.jump(n, r)); t.itemChanged.connect(lambda it, n=name: self.edited(n, it)); self.area.addWidget(h); self.area.addWidget(t, 1); self.tables[name] = (t, cols); self.fill(name)
        r = self.rec.get(self.s['id'], {}).get(key, {}); self.note.setText(r.get('note', '')); self.state.setText(f'{"Corrected" if r.get("how") == "corrected" else "Confirmed"} by you' if r else 'Not checked yet.')
        for j, b in enumerate(self.tab): b.setChecked(j == k); b.setText(('✔ ' if self.rec.get(self.s['id'], {}).get(R.FORM[self.s['kind']][j][0]) else '') + str(j + 1))
        self.filling = False; self.label(); self.appraisal(); first = next((x for n in self.tables for x in self.rows(n) if x.get('quote')), None)
        if first: QtCore.QTimer.singleShot(0, lambda f=first: self.pdf.go_to_page(int(f['page']), f['quote']))

    def rows(self, n): return self.s['answers'][R.FORM[self.s['kind']][self.qi][0]]['tables'].setdefault(n, [])
    def fill(self, n):
        t, cols = self.tables[n]; was = self.filling; self.filling = True; t.setRowCount(0)
        for r in self.rows(n):
            k = t.rowCount(); t.insertRow(k)
            for c, (name, _) in enumerate(cols): it = W.QTableWidgetItem(str(r.get(name, ''))); it.setToolTip(f'"{r.get("quote", "")}"' if r.get('quote') else 'No quotation: the paper is silent or the row is yours'); t.setItem(k, c, it)
            t.setItem(k, len(cols), W.QTableWidgetItem(str(r.get('page') or '')))
        t.resizeRowsToContents(); self.filling = was
    def jump(self, n, r):
        x = self.rows(n)[r]
        if x.get('page'): self.pdf.go_to_page(int(x['page']), x.get('quote', '')); self.statusBar().showMessage(f'"{x.get("quote", "")}"' + (f'  (read in a {x["source"]})' if x.get('source') in ('table', 'figure') else ''), 20000)
    def edited(self, n, it):
        if self.filling: return
        t, cols = self.tables[n]; r = self.rows(n)[it.row()]; v = it.text().strip()
        if it.column() == len(cols): r['page'] = int(v) if v.isdigit() else r.get('page', 0)
        else: r[cols[it.column()][0]] = v
        self.changed()
    def add(self, n): self.rows(n).append({**{c: (v[-1] if v else '') for c, v in self.tables[n][1]}, 'page': self.pdf.current_page(), 'quote': '', 'source': 'text', 'by': 'author'}); self.fill(n); self.changed()
    def remove(self, n):
        k = self.tables[n][0].currentRow()
        if k >= 0: del self.rows(n)[k]; self.fill(n); self.changed()
    def changed(self):
        if self.filling: return
        self.dirty = True; self.s['answers'][R.FORM[self.s['kind']][self.qi][0]]['answer'] = self.answer.toPlainText().strip(); self.label(); self.appraisal()
    def label(self): self.ok.setText('Save my correction, next question' if self.dirty else 'This is right, next question')
    def appraisal(self):
        a = R.appraise(self.s); col = {'yes': '#2e7d32', 'partly': '#b26a00', 'no': '#c62828'}
        self.app_.setVisible(bool(a)); self.app_.setText('<b>Quality appraisal</b> (follows from questions 5 and 6)<br>' + '<br>'.join(f'{t} <b style="color:{col[a[k][0]]}">{a[k][0].capitalize()}</b> <span style="color:#777">({a[k][1]})</span>' for k, t in R.APPRAISAL) if a else '')

    def confirm(self):
        sec = time.monotonic() - self.opened
        if sec < 1.0: return                                         # a second press meant for the question before
        s = self.s; key = R.FORM[s['kind']][self.qi][0]; f = self.dir / f'{s["id"]}.json'; how = 'corrected' if self.dirty or self.rec.get(s['id'], {}).get(key, {}).get('how') == 'corrected' else 'confirmed'
        if self.dirty:
            h = self.dir / 'history' / f'{s["id"]}-sonnet.json'; h.parent.mkdir(exist_ok=True)
            if not h.exists(): shutil.copy2(f, h)
            nv.write_atomically(f, json.dumps(s, ensure_ascii=False, indent=1))
        e = {'how': how, 'note': self.note.text().strip()}; self.rec.setdefault(s['id'], {})[key] = e; nv.write_atomically(self.rec_path, json.dumps(self.rec, ensure_ascii=False, indent=1))
        with open(self.dir / 'AUTHOR-READING-LOG.jsonl', 'a', encoding='utf-8') as g: g.write(json.dumps({'id': s['id'], 'question': key, **e}, ensure_ascii=False) + '\n')
        self.refresh_list(); n = len(R.FORM[s['kind']])
        if self.qi + 1 < n: self.show_q(self.qi + 1)
        elif self.list.currentRow() + 1 < self.list.count(): self.list.setCurrentRow(self.list.currentRow() + 1)
        else: self.show_q(self.qi)


class Watch(QtCore.QObject):
    """Writes to the log every press of the mouse (the kind of control, never a text) and every delay of the window over one second, so that a window that does not react can be explained."""
    def __init__(self, app): super().__init__(app); self.last = time.monotonic(); app.installEventFilter(self); app.applicationStateChanged.connect(lambda s: nv.log(f'  application {s.name}')); self.t = QtCore.QTimer(self); self.t.timeout.connect(self.beat); self.t.start(500)
    def beat(self):
        now = time.monotonic(); late = now - self.last - .5; self.last = now
        if late > 1: nv.log(f'  the window did not react for {late:.1f} s')
    def eventFilter(self, o, e):
        if e.type() == QtCore.QEvent.Type.MouseButtonPress and isinstance(o, W.QWidget): nv.log(f'  mouse press on {type(o).__name__}{"" if o.isEnabled() else " (disabled)"}')
        return False


class Debug(QtCore.QObject):
    """Verbose mode: events of input, focus, activation and the cursor; the stacks of all threads when the event loop stops for more than 1.5 s."""
    def __init__(self, app):
        import threading; super().__init__(app); E = QtCore.QEvent.Type; self.kinds = {E.MouseButtonPress, E.MouseButtonRelease, E.MouseButtonDblClick, E.FocusIn, E.FocusOut, E.WindowActivate, E.WindowDeactivate, E.ApplicationStateChange, E.Enter, E.Leave, E.CursorChange, E.Show, E.Hide, E.WindowBlocked, E.WindowUnblocked, E.Close, E.ShortcutOverride, E.KeyPress}
        self.beat = time.monotonic(); app.installEventFilter(self); self.t = QtCore.QTimer(self); self.t.timeout.connect(lambda: setattr(self, 'beat', time.monotonic())); self.t.start(200); threading.Thread(target=self.dog, daemon=True).start(); nv.log('DEBUG verbose mode on')
    def dog(self):
        import faulthandler; stuck = False
        while True:
            time.sleep(.5); late = time.monotonic() - self.beat
            if late > 1.5 and not stuck: stuck = True; nv.log(f'DEBUG the event loop has not run for {late:.1f} s; stacks of all threads:'); sys.stdout.flush(); faulthandler.dump_traceback(file=sys.stdout, all_threads=True); sys.stdout.flush()
            elif late < .5 and stuck: stuck = False; nv.log('DEBUG the event loop runs again')
    def eventFilter(self, o, e):
        if e.type() in self.kinds:
            w = o if isinstance(o, W.QWidget) else None; nv.log(f'DEBUG event {e.type().name} on {type(o).__name__}' + (f' enabled={w.isEnabled()} visible={w.isVisible()} window_active={w.isActiveWindow()}' if w else '') + (f' modal={W.QApplication.activeModalWidget()} popup={W.QApplication.activePopupWidget()} override_cursor={W.QApplication.overrideCursor()}' if e.type().name.startswith('Mouse') else ''))
        return False


def timed(f, slow=0.0):
    """logs a call of the window with its duration (calls of slow, PDF work, only when they take longer than slow seconds)"""
    import functools
    @functools.wraps(f)
    def g(*a, **k):
        t = time.monotonic(); slow or nv.log(f'DEBUG -> {f.__qualname__}'); r = f(*a, **k); d = time.monotonic() - t
        if not slow or d > slow: nv.log(f'DEBUG <- {f.__qualname__} {d:.2f} s')
        return r
    return g


if DEBUG:
    for n in ('open', 'show_decision', 'decide', 'show_q', 'fill', 'jump', 'confirm', 'fill_list', 'refresh_list', 'clear', 'appraisal', 'changed'): setattr(Window, n, timed(getattr(Window, n)))
    for c, n in ((nv.PdfView, 'open'), (nv.PdfView, 'go_to_page'), (nv.PdfView, 'page_image'), (nv.PdfView, '_refit'), (nv.PdfView, '_relayout'), (nv.PageWidget, 'paintEvent')): setattr(c, n, timed(getattr(c, n), .15))


def self_test(out):
    out = pathlib.Path(out).resolve(); shutil.rmtree(out, ignore_errors=True); out.mkdir(parents=True); [shutil.copy2(f, out) for f in D.glob('*.json') if f.name != 'AUTHOR-READING.json']      # copies only
    a = W.QApplication(sys.argv); w = Window(out); w.show(); a.processEvents(); ok = [('only designs recommended for inclusion are listed', len(w.studies) == w.list.count() and all(x[0] == 'include' for x in w.advice.values()) and len(w.studies) == len(w.advice))]
    def flips(s):      # a design whose appraisal changes when its first tested attack is set to untested
        c = copy.deepcopy(s); r = next((r for r in c['answers']['r5']['tables'].get('Attacks', []) if r['tested'] == 'yes'), None) if s['kind'] == 'design' else None
        if r: r['tested'] = 'no'
        return bool(r) and R.appraise(c)['a2'] != R.appraise(s)['a2']
    w.list.setCurrentRow(next(k for k, s in enumerate(w.studies) if flips(s))); a.processEvents(); i = w.s['id']; disk = lambda: json.loads((out / f'{i}.json').read_text())
    ok.append(('nothing is confirmed or decided in advance', not w.rec)); ok.append(('a design opens on its recommendation', w.dec.isChecked() and not w.choice.isHidden() and w.ok.isHidden()))
    for _ in range(30): a.processEvents(); QtCore.QThread.msleep(20)
    w.grab().save(str(out / 'decide.png')); w.decide('include'); ok.append(('a decision within a second is ignored', not w.rec)); ok.append(('the keys I, E, J, Right, K and Left are set', [x.key().toString() for x in w.keys] == ['I', 'E', 'J', 'Right', 'K', 'Left'])); w.opened -= 5; w.keys[1].activated.emit(); ok.append(('a decision is recorded with the recommendation and the next paper opens', w.rec[i]['decision']['is'] == 'exclude' and w.rec[i]['decision']['recommended'] in F.DECISIONS and w.s['id'] != i)); w.rec.clear(); w.open(i); w.show_q(0); w.confirm(); ok.append(('a press within a second is ignored', not w.rec)); w.opened -= 5; w.confirm(); ok.append(('a right answer is confirmed and the next question opens', w.rec[i]['r1']['how'] == 'confirmed' and w.qi == 1))
    w.show_q(4); before = R.appraise(w.s)['a2']; t, cols = w.tables['Attacks']; c = [x for x, _ in cols].index('tested'); k = next(j for j, r in enumerate(w.rows('Attacks')) if r['tested'] == 'yes'); t.item(k, c).setText('no'); a.processEvents()
    ok.append(('the appraisal follows a correction at once', R.appraise(w.s)['a2'] != before)); w.opened -= 5; w.confirm(); ok.append(("the correction is saved and Sonnet's answer kept", disk()['answers']['r5']['tables']['Attacks'][k]['tested'] == 'no' and json.loads((out / 'history' / f'{i}-sonnet.json').read_text())['answers']['r5']['tables']['Attacks'][k]['tested'] == 'yes' and w.rec[i]['r5']['how'] == 'corrected'))
    v = Window(out); ok.append(('the record survives a restart', set(v.rec[i]) == {'r1', 'r5'})); ok.append(('every step is in the log', len(open(out / 'AUTHOR-READING-LOG.jsonl').readlines()) == 3)); w.show_q(4)
    for _ in range(30): a.processEvents(); QtCore.QThread.msleep(20)
    w.grab().save(str(out / 'app.png')); [print('PASS' if y else 'FAIL', x) for x, y in ok]; sys.exit(0 if all(y for _, y in ok) else 1)


if __name__ == '__main__':
    if TEST: self_test(sys.argv[sys.argv.index('--self-test') + 1])
    a = W.QApplication(sys.argv); a.setApplicationName('PPML Reading'); lock = QtCore.QLockFile(str(D / '.app.lock')); lock.setStaleLockTime(0)
    if not list(D.glob('*.json')): W.QMessageBox.information(None, 'PPML Reading', 'No study has been read yet.'); sys.exit(0)
    if not (F.S / 'RESULT4-all.csv').exists(): print('The records of the screening are not in this copy. They are contained in the archive at https://doi.org/10.5281/zenodo.25775929: copy its folder csr-review/screening/ to this place.', flush=True); W.QMessageBox.information(None, 'PPML Reading', 'The records of the screening are not in this copy. They are contained in the archive at https://doi.org/10.5281/zenodo.25775929: copy its folder csr-review/screening/ to this place.'); sys.exit(1)
    if not lock.tryLock(200): W.QMessageBox.warning(None, 'PPML Reading', 'The app is already open.'); sys.exit(1)
    watch = Watch(a); debug = Debug(a) if DEBUG else None; w = Window(); w.show(); w.list.setFocus(); w.raise_(); w.activateWindow(); nv.log(f'window shown, {len(w.studies)} studies'); sys.exit(a.exec())
