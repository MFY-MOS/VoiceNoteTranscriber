import wave
from pathlib import Path
from types import SimpleNamespace
import pytest
import numpy as np
from app import core as c


def wav(p: Path, x: np.ndarray) -> Path:
    with wave.open(str(p), "wb") as w:
        w.setparams((1, 2, 16000, 0, "NONE", "NONE"))
        w.writeframes(x.astype("<i2").tobytes())
    return p


def test_script() -> None:
    for code in ["ur", "pa", "hi"]:
        assert c.language(code, 1) == "ur"
    assert c.language("en", 0.799) == "ur" and c.language("en", 0.8) == "en"
    assert c.language("pa", 0, True) == "en"
    assert c.clean("آج \u0a15 \u0915 test") == "آج test"
    for phrase in ("go back", "we go back", "let us go back"):
        assert c.clean(" ".join([phrase] * 3)) == phrase


def test_join(tmp_path) -> None:
    x = np.full(65 * 16000, 300)
    x[29 * 16000 : 30 * 16000] = 0
    parts = list(c.chunks(wav(tmp_path / "test.wav", x), 31))
    assert parts[1][0] == 30 * 16000
    assert np.array_equal(np.concatenate([v for i, v in parts]) * 32768, x)


@pytest.mark.parametrize("seconds", [120, 121])
def test_vad_translation(seconds, tmp_path, monkeypatch) -> None:
    calls = []

    class Fake:
        def transcribe(self, x, **kw):
            calls.append((self.mode, kw))
            return [
                SimpleNamespace(
                    text=t, no_speech_prob=p, avg_logprob=score, compression_ratio=r
                )
                for t, p, score, r in [
                    ("test", 0, 0, 1),
                    ("noise", 0.9, -2, 1),
                    ("repeat", 0, 0, 3),
                ]
            ], None

    def load(m):
        f = Fake()
        f.mode = m
        return f

    monkeypatch.setattr(c, "model", load)
    src = wav(tmp_path / "آواز.wav", np.ones(seconds * 16000) * 1000)
    dest = c.target(src)
    c.run(src, dest, "Fast", True, True)
    assert dest.read_bytes().startswith(b"\xef\xbb\xbf")
    assert "English translation" in dest.read_text("utf8")
    assert "noise" not in dest.read_text("utf8")
    assert all(
        k["vad_filter"] == (seconds > 120)
        and (m == "Accurate") == (k["task"] == "translate")
        for m, k in calls
    )
    assert c.run(src, dest) == "Already done"
    src.with_suffix(".ogg").touch()
    assert "(wav)" in c.target(src).name
    monkeypatch.setattr(
        c.tempfile,
        "TemporaryFile",
        lambda **k: (_ for _ in ()).throw(PermissionError()),
    )
    assert c.target(src).parent.name == "Voice Note Transcripts"


def test_quiet(tmp_path) -> None:
    for x in [np.zeros(160000), np.sin(np.arange(160000) * 440 * np.pi / 8000) * 15000]:
        src = wav(tmp_path / "tone.wav", x)
        c.run(src, c.target(src), replace=True)
        assert "No speech found" in c.target(src).read_text("utf8")


def test_resume(tmp_path, monkeypatch) -> None:
    src = tmp_path / "sample.wav"
    src.touch()
    monkeypatch.setattr(
        c, "chunks", lambda _: enumerate([np.array([1]), np.array([2])])
    )
    monkeypatch.setattr(c, "duration", lambda _: 1200)
    monkeypatch.setattr(c, "speech", lambda x, *args: (str(x[0]), ""))
    dest = c.target(src)
    assert c.run(src, dest, stop=iter([False, True]).__next__) == "Stopped"
    assert not dest.exists() and list(tmp_path.glob("*(in progress).txt"))
    c.run(src, dest)
    other = tmp_path / "full.txt"
    c.run(src, other)
    assert dest.read_bytes() == other.read_bytes()
    assert not list(tmp_path.glob("*(in progress).txt"))


def test_full_disk(tmp_path, monkeypatch) -> None:
    dest = tmp_path / "saved.txt"
    dest.write_text("old")

    def fail(fd):
        raise OSError(28, "full")

    monkeypatch.setattr(c.os, "fsync", fail)
    with pytest.raises(OSError):
        c.atomic(dest, "new")
    assert dest.read_text() == "old"


def test_stop_first_chunk(tmp_path) -> None:
    src = wav(tmp_path / "long.wav", np.zeros(301 * 16000))
    assert c.run(src, c.target(src), stop=lambda: True) == "Stopped"
    assert list(tmp_path.glob("*(in progress).txt"))


def test_cli_lock(tmp_path, monkeypatch) -> None:
    import main
    from PySide6.QtCore import QLockFile

    monkeypatch.setattr(main, "STATE", tmp_path)
    src = wav(tmp_path / "one.wav", np.zeros(16000))
    monkeypatch.setattr(
        main.sys, "argv", ["app", "--transcribe", str(src), "--out", str(tmp_path)]
    )
    lock = QLockFile(str(tmp_path / "app.lock"))
    assert lock.tryLock(0)
    assert main.main() == 2
    lock.unlock()
    assert main.main() == 0


def test_fallback_collision(tmp_path, monkeypatch) -> None:
    from PySide6.QtCore import QStandardPaths

    monkeypatch.setattr(QStandardPaths, "writableLocation", lambda _: str(tmp_path))
    monkeypatch.setattr(
        c.tempfile,
        "TemporaryFile",
        lambda **kw: (_ for _ in ()).throw(PermissionError()),
    )
    paths = [tmp_path / "a" / "note.wav", tmp_path / "b" / "note.wav"]
    for p in paths:
        p.parent.mkdir()
        p.touch()
    assert c.target(paths[0]) != c.target(paths[1])


def test_input_moved(tmp_path, monkeypatch) -> None:
    src = wav(tmp_path / "change.wav", np.zeros(16000))
    dest = c.target(src)
    dest.write_text("keep original")
    moved = tmp_path / "moved.wav"
    with pytest.raises(FileNotFoundError):
        c.run(src, dest, replace=True, progress=lambda *a: src.rename(moved))
    assert dest.read_text() == "keep original"
    assert moved.exists()


def test_same_content(tmp_path) -> None:
    src = wav(tmp_path / "check.wav", np.zeros(16000))
    data = src.read_bytes()
    dest = c.target(src)
    c.run(src, dest)
    c.run(src, dest, replace=True)
    assert src.read_bytes() == data


def test_language_windows(tmp_path, monkeypatch) -> None:
    cases = iter([("hi", 0.91), ("en", 0.8), ("pa", 0.99)])
    calls = []

    class WindowModel:
        def detect_language(self, audio):
            return next(cases)

        def transcribe(self, x, **kw):
            calls.append(kw["language"])
            assert (
                kw["beam_size"] == 5
                and not kw["condition_on_previous_text"]
                and len(kw["temperature"]) > 1
            )
            return [
                SimpleNamespace(
                    text="hello" if kw["language"] == "en" else "بات",
                    no_speech_prob=0,
                    avg_logprob=0,
                    compression_ratio=1,
                )
            ], None

    monkeypatch.setattr(c, "model", lambda m: WindowModel())
    src = wav(tmp_path / "switch.wav", np.full(61 * 16000, 100))
    dest = c.target(src)
    c.run(src, dest)
    assert calls == ["ur", "en", "ur"]
    assert "بات\n\nhello\n\nبات" in dest.read_text("utf-8-sig")


def test_resume_eta(tmp_path, monkeypatch) -> None:
    src = tmp_path / "resume.wav"
    src.touch()
    dest = c.target(src)
    monkeypatch.setattr(c, "duration", lambda p: 1200)
    monkeypatch.setattr(
        c,
        "chunks",
        lambda p: iter(
            [
                (0, np.zeros(600 * 16000, dtype=np.float32)),
                (600 * 16000, np.zeros(30 * 16000, dtype=np.float32)),
            ]
        ),
    )
    calls = []
    c.run(
        src,
        dest,
        progress=lambda sec, total: calls.append(sec),
        stop=lambda: len(calls) == 20,
    )
    updates = []
    c.run(src, dest, progress=lambda sec, total: updates.append(sec))
    assert updates == [600, 630]
