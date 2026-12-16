import multiprocessing as mp
import sys
import argparse
from pathlib import Path
from app.core import STATE, run, target, explain
from app.jobs import awake


def main() -> int:
    from PySide6.QtCore import QLockFile

    STATE.mkdir(exist_ok=True, parents=True)
    lock = QLockFile(str(STATE / "app.lock"))
    lock.setStaleLockTime(0)
    if not lock.tryLock(0):
        if len(sys.argv) == 1:
            from PySide6.QtWidgets import QApplication, QMessageBox

            qt = QApplication(sys.argv)
            QMessageBox.information(
                None, "Voice notes", "Voice Note Transcriber is already open."
            )
        return 2
    if len(sys.argv) > 1:
        parser = argparse.ArgumentParser()
        parser.add_argument("--transcribe", required=True, type=Path)
        parser.add_argument("--out", required=True, type=Path)
        for key in ["fast", "english-only", "translate"]:
            parser.add_argument("--" + key, action="store_true")
        a = parser.parse_args()
        try:
            awake(True)
            src = a.transcribe.resolve()
            run(
                src,
                target(src, a.out),
                "Fast" if a.fast else "Accurate",
                a.english_only,
                a.translate,
            )
            return 0
        except Exception as exc:
            message = explain(exc)
            if sys.stderr:
                print(message, file=sys.stderr)
            else:
                (STATE / "last-error.txt").write_text(message, encoding="utf8")
            return 1
        finally:
            awake(False)
    from app.ui import Window
    from PySide6.QtWidgets import QApplication

    qt = QApplication(sys.argv)
    win = Window()
    win.show()
    return qt.exec()


if __name__ == "__main__":
    mp.freeze_support()
    sys.exit(main())
