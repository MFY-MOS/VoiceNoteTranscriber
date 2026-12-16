from PySide6.QtCore import Qt, QUrl, QMimeData, QTimer
from PySide6.QtGui import QDropEvent
from PySide6.QtWidgets import QFileDialog, QMessageBox, QApplication
from app import ui
from tests.test_core import wav
import numpy as np
import time
import shutil


def test_window(qtbot, tmp_path, monkeypatch) -> None:
    import gc

    gc.collect()
    monkeypatch.setattr(ui, "STATE", tmp_path)
    monkeypatch.setattr(ui, "battery", lambda: False)
    folder = tmp_path / "samples"
    folder.mkdir()
    p = wav(folder / "0.wav", np.zeros(16000))
    for i in range(1, 200):
        shutil.copyfile(p, folder / f"{i}.wav")
    (folder / "ignore.txt").touch()
    w = ui.Window()
    qtbot.addWidget(w)
    w.show()
    assert not w.go.isEnabled() and not w.stop.isEnabled()
    monkeypatch.setattr(QFileDialog, "getOpenFileNames", lambda *args: ([str(p)], ""))
    w.choose.click()
    qtbot.waitUntil(lambda: not w.busy, timeout=30000)
    assert len(w.entries) == 1 and w.go.isEnabled()
    ticks = [time.monotonic()]
    timer = QTimer(w)
    timer.timeout.connect(lambda: ticks.append(time.monotonic()))
    timer.start(20)
    data = QMimeData()
    data.setUrls([QUrl.fromLocalFile(str(folder)), QUrl.fromLocalFile(str(p))])
    w.dropEvent(
        QDropEvent(w.rect().center(), Qt.CopyAction, data, Qt.LeftButton, Qt.NoModifier)
    )
    qtbot.waitUntil(lambda: not w.busy, timeout=30000)
    assert len(w.entries) == 200
    w.go.click()
    assert w.stop.isEnabled() and not w.go.isEnabled()
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.No)
    assert not w.close()
    qtbot.waitUntil(lambda: not w.busy, timeout=90000)
    assert w.bar.value() == 100
    assert w.copy.isEnabled()
    w.copy.click()
    assert "No speech found" in QApplication.clipboard().text()
    print("Maximum timer gap", max(np.diff(ticks)))
    assert max(np.diff(ticks)) < 0.2
    w.close()
