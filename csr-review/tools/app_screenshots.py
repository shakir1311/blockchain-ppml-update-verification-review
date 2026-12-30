#!/usr/bin/env python3
"""Pictures of the two applications of the review on its real records, for the front page of the public repository.

The windows are drawn off screen on copies of the records, so that no decision of a person is shown or changed. The publication in the pictures (MatSwarm,
Nature Communications, 2024) is published under CC BY 4.0. In the public archive the abstracts, the quotations and the publications are absent.

Run: notes-verifier/.venv/bin/python csr-review/tools/app_screenshots.py screening|reading|check [ID]     writes csr-review/apps/docs/<app>.png; check only starts both
"""
import os, pathlib, shutil, sys, tempfile
os.environ['QT_QPA_PLATFORM'] = 'offscreen'; which = sys.argv[1]; ID = sys.argv[2] if len(sys.argv) > 2 else 'C2036'; sys.argv = sys.argv[:1]
HERE = pathlib.Path(__file__).resolve().parent; OUT = HERE.parent / 'apps/docs'; sys.path.insert(0, str(HERE)); OUT.mkdir(parents=True, exist_ok=True)
from PySide6 import QtCore, QtGui, QtWidgets
Qt = QtCore.Qt; ROW = 2      # the row whose passage is outlined in the third picture


def settle(app, n=60):
    for _ in range(n): app.processEvents(); QtCore.QThread.msleep(20)


def picture(w, name):
    im = QtGui.QImage(w.size() * 2, QtGui.QImage.Format.Format_RGB32); im.setDevicePixelRatio(2); im.fill(Qt.GlobalColor.white); w.render(im); im.save(str(OUT / f'{name}.png')); print(OUT / f'{name}.png', im.width(), im.height())


def select(lst, i):
    k = next(k for k in range(lst.count()) if lst.item(k).data(Qt.ItemDataRole.UserRole) == i); lst.setCurrentRow(k); lst.scrollToItem(lst.item(k), QtWidgets.QAbstractItemView.ScrollHint.PositionAtCenter)


with tempfile.TemporaryDirectory(dir=HERE.parent / 'apps') as T:
    T = pathlib.Path(T); app = QtWidgets.QApplication(sys.argv)
    if which == 'check':      # both applications start, open studies and questions, and store a decision, all in a temporary folder
        import screening_app_v2 as S, reading_app as R
        w = S.Window('all', T); w.show(); w.filter.setCurrentIndex(w.filter.findData('inc')); settle(app, 5); [w.move(1) for _ in range(5)]; w.opened -= 5; w.decide(); assert len(w.store.state) == 1
        (T / 'r').mkdir(); [shutil.copy2(f, T / 'r') for f in R.D.glob('*.json') if f.name != 'AUTHOR-READING.json']; v = R.Window(T / 'r'); v.show(); n = len(v.studies)
        for k in (0, n // 2, n - 1): v.list.setCurrentRow(k); settle(app, 3); [v.show_q(q) for q in range(7)]
        v.show_decision(); v.opened -= 5; v.decide('include'); assert len(v.rec) == 1; print(f'both applications start ({len(w.recs)} records, {n} studies) and store a decision')
    elif which == 'screening':
        import screening_app_v2 as S
        w = S.Window('all', T); w.show(); w.filter.setCurrentIndex(w.filter.findData('all')); select(w.list, ID); settle(app); picture(w, 'screening')
    else:
        import reading_app as R
        [shutil.copy2(f, T) for f in R.D.glob('*.json') if f.name != 'AUTHOR-READING.json']; w = R.Window(T); w.show(); select(w.list, ID); settle(app)
        w.findChild(QtWidgets.QTextBrowser).anchorClicked.emit(QtCore.QUrl('r4')); settle(app); picture(w, 'reading-decision')
        w.show_q(3); settle(app); w.jump(next(iter(w.tables)), ROW); settle(app); picture(w, 'reading-question')
