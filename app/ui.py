import multiprocessing as mp
import json
import queue
from pathlib import Path
from PySide6.QtCore import QTimer, Qt, QUrl, QSettings
from PySide6.QtGui import QDesktopServices, QIcon
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QComboBox,
    QCheckBox,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QPlainTextEdit,
    QProgressBar,
    QFileDialog,
    QMessageBox,
    QApplication,
    QAbstractItemView,
)
from app.core import STATE, ROOT, atomic, clock
from app.jobs import worker, battery


class Window(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Voice Note Transcriber")
        self.setWindowIcon(QIcon(str(ROOT / "voice.ico")))
        self.resize(920, 760)
        self.setAcceptDrops(True)
        self.settings = QSettings(str(STATE / "options.ini"), QSettings.IniFormat)
        self.pending = STATE / "pending.json"
        self.entries = {}
        self.busy = False
        self.active = False
        self.resume = None
        self.setStyleSheet("""
 QWidget {background:#f5f7fb;color:#172b46;font:14px 'Segoe UI';}
 QPushButton,QComboBox {background:white;border:1px solid #bfccda;border-radius:6px;padding:7px 13px;}
 QPushButton:hover {border-color:#007967;}
 QPushButton#primary {background:#006e60;color:white;font-weight:bold;}
 QPushButton:disabled,QPushButton#primary:disabled {background:#e6ebf1;color:#748198;}
 QLabel#drop {background:#e1f5ef;border:2px dashed #75b9aa;border-radius:10px;color:#00574b;font-size:19px;font-weight:bold;padding:22px;}
 QPlainTextEdit,QTableWidget {background:white;border:1px solid #ced7e3;border-radius:6px;selection-background-color:#d0eee7;selection-color:#173749;}
 QPlainTextEdit {font:18px 'Segoe UI';padding:9px;}
 QHeaderView::section {background:#e8eef5;border:0;padding:6px;}
 QProgressBar {background:#dde5ef;border:0;height:7px;}
 QProgressBar::chunk {background:#008675;}
 """)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(10)

        def row():
            r = QHBoxLayout()
            layout.addLayout(r)
            return r

        def button(r, label, fn):
            b = QPushButton(label)
            b.clicked.connect(fn)
            r.addWidget(b)
            return b

        top = row()
        top.addWidget(QLabel("<h2>Voice Note Transcriber</h2>"))
        top.addStretch()
        top.addWidget(QLabel("Offline  •  CPU"))
        button(top, "About", self.about)
        r = row()
        drop = QLabel("Drop voice notes here")
        drop.setAlignment(Qt.AlignCenter)
        drop.setObjectName("drop")
        r.addWidget(drop, 1)
        self.choose = button(r, "Choose files", self.pick)
        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Name", "Length", "Status", ""])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.setColumnWidth(2, 260)
        self.table.verticalHeader().hide()
        self.table.setWordWrap(False)
        self.table.setTextElideMode(Qt.ElideMiddle)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.currentCellChanged.connect(self.preview)
        self.table.cellClicked.connect(self.open_link)
        layout.addWidget(self.table, 2)
        r = row()

        def combo(key, values):
            r.addWidget(QLabel(key))
            c = QComboBox()
            c.addItems(values)
            c.setCurrentIndex(self.settings.value(key, 0, type=int))
            c.currentIndexChanged.connect(lambda i: self.settings.setValue(key, i))
            r.addWidget(c)
            return c

        self.speed = combo("Speed", ["Accurate", "Fast"])
        self.lang = combo("Language", ["Auto — Urdu, Punjabi, English", "English only"])
        self.trbox = QCheckBox("Also make English translation")
        self.trbox.setChecked(self.settings.value("translate", False, type=bool))
        self.trbox.toggled.connect(lambda b: self.settings.setValue("translate", b))
        r.addWidget(self.trbox)
        r.addWidget(QLabel("takes about twice as long"))
        r = row()
        self.go = button(r, "Transcribe", lambda: self.start())
        self.go.setObjectName("primary")
        self.stop = button(r, "Stop", lambda: self.cancel.set())
        self.again = button(r, "Transcribe again", self.redo)
        self.status = QLabel("Choose audio files to begin.")
        r.addWidget(self.status, 1)
        self.bar = QProgressBar()
        self.bar.setTextVisible(False)
        layout.addWidget(self.bar)
        r = row()
        r.addWidget(QLabel("<b>Transcript</b>"))
        r.addStretch()
        self.copy = button(
            r, "Copy", lambda: QApplication.clipboard().setText(self.text.toPlainText())
        )
        self.folder = button(r, "Open folder", self.open_folder)
        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        layout.addWidget(self.text, 3)
        self.spawn()
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.poll)
        self.timer.start(35)
        self.preview()
        if self.pending.exists():
            QTimer.singleShot(50, self.restore)

    def spawn(self) -> None:
        ctx = mp.get_context("spawn")
        self.commands, self.events, self.cancel = ctx.Queue(), ctx.Queue(), ctx.Event()
        self.proc = ctx.Process(
            target=worker, args=(self.commands, self.events, self.cancel), daemon=True
        )
        self.proc.start()

    def about(self) -> None:
        if (
            QMessageBox.question(
                self,
                "About",
                "Voice Note Transcriber "
                + (ROOT / "version.txt").read_text().strip()
                + "\nOpen third-party licences?",
            )
            == QMessageBox.Yes
        ):
            self.open(ROOT / "THIRD_PARTY_NOTICES.md")

    def restore(self) -> None:
        if (
            QMessageBox.question(self, "Resume", "Continue unfinished transcription?")
            == QMessageBox.Yes
        ):
            try:
                files, opts, redo = json.loads(self.pending.read_text("utf-8-sig"))
                self.speed.setCurrentText(opts[0])
                self.lang.setCurrentIndex(int(opts[1]))
                self.trbox.setChecked(opts[2])
                self.resume = redo
                self.add([Path(p) for p in files])
            except Exception:
                self.status.setText("Choose the files again to continue.")

    def dragEnterEvent(self, event: object) -> None:
        if not self.busy and event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event: object) -> None:
        self.add(
            [Path(u.toLocalFile()) for u in event.mimeData().urls() if u.isLocalFile()]
        )
        event.acceptProposedAction()

    def pick(self) -> None:
        self.add(
            [Path(p) for p in QFileDialog.getOpenFileNames(self, "Choose files")[0]]
        )

    def add(self, paths: list) -> None:
        if self.busy or not paths:
            return
        self.busy = True
        self.status.setText("Reading audio files…")
        self.controls()
        self.commands.put(("add", paths))

    def selected(self) -> tuple | None:
        i = self.table.currentRow()
        return list(self.entries.values())[i] if i >= 0 else None

    def controls(self) -> None:
        for b in (self.choose, self.speed, self.lang, self.trbox):
            b.setEnabled(not self.busy)
        self.go.setEnabled(
            not self.busy
            and any(
                v[3] and v[3].text() in ("Waiting", "Stopped")
                for v in self.entries.values()
            )
        )
        self.stop.setEnabled(self.active)
        item = self.selected()
        self.again.setEnabled(
            bool(not self.busy and item and item[1] and item[1].exists())
        )
        self.folder.setEnabled(bool(item and item[1]))
        self.copy.setEnabled(bool(self.text.toPlainText()))

    def preview(self, *args: object) -> None:
        v = self.selected()
        self.text.clear()
        if v and v[1]:
            try:
                self.text.setPlainText(v[1].read_text("utf-8-sig"))
            except OSError:
                pass
            except UnicodeError:
                self.status.setText("This text file uses a different encoding.")
            if v[0].parent != v[1].parent:
                self.text.setPlaceholderText("Saving in " + str(v[1].parent))
            else:
                self.text.setPlaceholderText(
                    "The selected transcript will appear here."
                )
        self.controls()

    def open(self, p: Path) -> None:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(p)))

    def open_folder(self) -> None:
        self.open(self.selected()[1].parent)

    def redo(self) -> None:
        if (
            QMessageBox.question(
                self,
                "Transcribe again",
                "Replace the existing transcript when finished?",
            )
            == QMessageBox.Yes
        ):
            self.start(True)

    def start(self, redo: bool = False) -> None:
        items = (
            [self.selected()]
            if redo
            else [
                v
                for v in self.entries.values()
                if v[3].text() in ("Waiting", "Stopped")
            ]
        )
        files = [v[:3] for v in items if v and v[1]]
        if not files:
            return
        if battery():
            QMessageBox.information(
                self, "Battery", "Plug in your laptop for long recordings."
            )
        opts = (
            self.speed.currentText(),
            bool(self.lang.currentIndex()),
            self.trbox.isChecked(),
        )
        try:
            atomic(self.pending, json.dumps([[str(v[0]) for v in files], opts, redo]))
        except OSError:
            self.status.setText("Cannot save progress. Check disk space.")
            return
        self.count = len(files)
        self.active = self.busy = True
        self.cancel.clear()
        self.controls()
        self.commands.put(("run", files, opts, redo))

    def link(self, i: int, dest: Path) -> None:
        link = QTableWidgetItem("Open")
        link.setData(Qt.UserRole, str(dest))
        font = link.font()
        font.setUnderline(True)
        link.setFont(font)
        self.table.setItem(i, 3, link)

    def open_link(self, i: int, j: int) -> None:
        if j == 3 and self.table.item(i, j):
            self.open(Path(self.table.item(i, j).data(Qt.UserRole)))

    def poll(self) -> None:
        if not self.proc.is_alive():
            self.timer.stop()
            self.status.setText("Worker stopped. Reopen the app to continue.")
            self.active = False
            return
        for _ in range(4):
            try:
                kind, *args = self.events.get_nowait()
            except queue.Empty:
                return
            if kind == "add":
                p, d, t, err = args
                if p in self.entries:
                    continue
                i = len(self.entries)
                self.table.insertRow(i)
                status = QTableWidgetItem(
                    "Failed — " + err
                    if err
                    else "Already done"
                    if d.exists()
                    else "Waiting"
                )
                self.entries[p] = (p, d, t, status)
                for j, it in enumerate(
                    [QTableWidgetItem(p.name), QTableWidgetItem(clock(t)), status]
                ):
                    it.setToolTip(str(p) if j == 0 else it.text())
                    self.table.setItem(i, j, it)
                if d and d.exists():
                    self.link(i, d)
                if not i:
                    self.table.selectRow(i)
                if d and d.parent != p.parent:
                    QMessageBox.information(
                        self, "Save location", "Saving in " + str(d.parent)
                    )
            elif kind == "error":
                self.status.setText(args[0])
            elif kind == "progress":
                p, index, pct, left = args
                pct = min(99, pct)
                self.entries[p][3].setText(f"Working {pct}%")
                self.bar.setValue(int(((index - 1) * 100 + pct) / self.count))
                self.status.setText(
                    f"File {index} of {self.count} — "
                    + (
                        "estimating…"
                        if left is None
                        else f"about {max(1, round(left / 60))} min left"
                    )
                )
            elif kind == "result":
                p, result = args
                _, d, _, s = self.entries[p]
                s.setText(result)
                s.setToolTip(result)
                if d.exists():
                    self.link(s.row(), d)
                if self.selected() and self.selected()[0] == p:
                    self.preview()
            elif kind == "ready":
                if self.active:
                    if not self.cancel.is_set():
                        self.pending.unlink(missing_ok=True)
                        self.bar.setValue(100)
                    self.status.setText(
                        "Stopped"
                        if self.cancel.is_set()
                        else "Finished. Check each file’s status."
                    )
                else:
                    self.status.setText(f"{len(self.entries)} files")
                self.busy = self.active = False
                self.controls()
                if self.resume is not None:
                    redo = self.resume
                    self.resume = None
                    if redo:
                        self.redo()
                    else:
                        self.start()

    def closeEvent(self, event: object) -> None:
        if (
            self.active
            and QMessageBox.question(self, "Voice notes", "Stop and close?")
            != QMessageBox.Yes
        ):
            event.ignore()
            return
        self.timer.stop()
        self.cancel.set()
        self.commands.put(None)
        self.proc.join(0.1)
        if self.proc.is_alive():
            self.proc.terminate()
        event.accept()
