import hashlib
import os
import sys
import re
import json
import tempfile
from pathlib import Path
from datetime import datetime
from functools import lru_cache
from typing import Iterator, Callable
import logging

os.environ.update(HF_HUB_OFFLINE="1", HF_HUB_DISABLE_TELEMETRY="1")
logging.disable(logging.CRITICAL)
ROOT = (
    Path(sys.executable).parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[1]
)
STATE = Path(os.getenv("LOCALAPPDATA", Path.home())) / "VoiceNoteTranscriber"
EXT = set(
    ".wav .mp3 .m4a .aac .webm .3gp .flac .ogg .opus .amr .wma .oga .aiff .mka".split()
)
RATE = 16000
BAD = re.compile("[\u0900-\u097f\u0a00-\u0a7f]")


def clock(t: float) -> str:
    t = int(t)
    return f"{t // 3600:02}:{t // 60 % 60:02}:{t % 60:02}"


def language(code: str, p: float, english: bool = False) -> str:
    return "en" if english or (code == "en" and p >= 0.8) else "ur"


def clean(s: str) -> str:
    s = " ".join(BAD.sub("", s).split())
    return re.sub(r"(?<!\S)(\S+(?: \S+){1,3}?)(?: \1){2,}(?!\S)", r"\1", s, flags=re.I)


def atomic(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        tmp = Path(f.name)
        try:
            f.write(text.encode("utf-8-sig"))
            f.flush()
            os.fsync(f.fileno())
        finally:
            f.close()
            try:
                if sys.exc_info()[0] is None:
                    os.replace(tmp, path)
            finally:
                tmp.unlink(missing_ok=True)


def target(src: Path, out: Path | None = None) -> Path:
    siblings = [
        p
        for p in src.parent.iterdir()
        if p.stem.casefold() == src.stem.casefold() and p.suffix.lower() in EXT
    ]
    name = (
        src.stem
        + (f" ({src.suffix[1:]})" if len(siblings) > 1 else "")
        + " - transcript.txt"
    )
    if out:
        return out / name
    from PySide6.QtCore import QStandardPaths

    docs = Path(
        QStandardPaths.writableLocation(QStandardPaths.DocumentsLocation)
        or Path.home() / "Documents"
    )
    local = src.parent / name
    tag = hashlib.sha256(
        os.fsencode(os.path.normcase(str(src.parent.resolve())))
    ).hexdigest()[:10]
    other = docs / "Voice Note Transcripts" / (tag + " - " + name)
    if local.exists():
        return local
    if other.exists() or other.with_suffix(".resume").exists():
        return other
    try:
        with tempfile.TemporaryFile(dir=src.parent):
            pass
        return local
    except PermissionError:
        return other


def duration(src: Path) -> float:
    import av

    with av.open(str(src)) as c:
        a = c.streams.audio[0]
        return (
            float(a.duration * a.time_base)
            if a.duration
            else (c.duration or 0) / av.time_base
        )


def chunks(src: Path, limit: int = 600) -> Iterator[tuple[int, object]]:
    import av
    import numpy as np

    size = limit * RATE
    buf = np.empty(size, np.float32)
    used = offset = 0
    with av.open(str(src)) as c:
        if not c.streams.audio or any(
            not v.disposition.attached_pic & v.disposition for v in c.streams.video
        ):
            raise ValueError()
        res = av.AudioResampler(format="flt", layout="mono", rate=RATE)
        from itertools import chain

        for frame in chain(c.decode(audio=0), [None]):
            for part in res.resample(frame):
                data = part.to_ndarray().ravel()
                while len(data):
                    n = min(len(data), size - used)
                    buf[used : used + n] = data[:n]
                    data = data[n:]
                    used += n
                    if used == size:
                        tail = buf[-30 * RATE :].reshape(-1, 1600)
                        quiet = np.flatnonzero(np.mean(tail**2, axis=1) < 1e-6)
                        cut = (
                            size - (len(tail) - 1 - int(quiet[-1])) * 1600
                            if quiet.size
                            else size
                        )
                        yield offset, buf[:cut].copy()
                        offset += cut
                        used = size - cut
                        buf[:used] = buf[cut:]
    if used:
        yield offset, buf[:used].copy()
    elif not offset:
        raise ValueError()


@lru_cache(maxsize=2)
def model(mode: str) -> object:
    from faster_whisper import WhisperModel
    import psutil

    folder = ROOT / "models" / mode
    if not (folder / "tokenizer.json").exists():
        raise FileNotFoundError()
    return WhisperModel(
        str(folder),
        device="cpu",
        compute_type="int8",
        cpu_threads=psutil.cpu_count(logical=False) or 4,
        local_files_only=True,
    )


def speech(
    x: object, mode: str, english: bool, translate: bool, vad: bool
) -> tuple[str, str]:
    import numpy as np

    if np.max(np.abs(x)) < 1e-6:
        return "", ""
    if len(x) >= RATE:
        power = abs(np.fft.rfft(x[:RATE])) ** 2
        if (
            power.max() > 0.98 * power.sum()
            and np.max(np.abs(x[RATE:]), initial=0) <= 1.01 * np.max(np.abs(x[:RATE]))
            and np.count_nonzero(np.diff(np.signbit(x))) > 2
            and np.std(np.diff(np.flatnonzero(np.diff(np.signbit(x))))) < 1
        ):
            return "", ""
    engine = model(mode)
    lang = "en" if english else language(*engine.detect_language(audio=x)[:2])

    def decode(m, task):
        segments, _ = m.transcribe(
            x,
            language=lang,
            task=task,
            beam_size=5,
            condition_on_previous_text=False,
            temperature=(0.0, 0.2, 0.4, 0.6, 0.8, 1.0),
            vad_filter=vad,
        )
        return clean(
            " ".join(
                s.text
                for s in segments
                if s.compression_ratio <= 2.4
                and not (s.no_speech_prob > 0.6 and s.avg_logprob < -1)
            )
        )

    text = decode(engine, "transcribe")
    return text, decode(model("Accurate"), "translate") if translate and text else ""


def run(
    src: Path,
    dest: Path,
    mode: str = "Accurate",
    english: bool = False,
    translate: bool = False,
    replace: bool = False,
    progress: Callable = lambda *a: None,
    stop: Callable = lambda: False,
) -> str:
    if dest.exists() and not replace:
        return "Already done"
    stat = src.stat()
    signature = [str(src), stat.st_size, stat.st_mtime_ns, mode, english, translate]
    state = dest.with_suffix(".resume")
    part = dest.with_name(dest.stem + " (in progress).txt")
    rows = []
    start = 0
    date = datetime.now().strftime("%Y-%m-%d %H:%M")
    if state.exists():
        saved = json.loads(state.read_text("utf-8-sig"))
        if saved[0] == signature:
            _, start, rows, date = saved
    length = duration(src)

    def render(done):
        head = f"File: {src.name}\nLength: {clock(length)}\nDate: {date}\nSpeed: {mode}\n\n"

        def section(i):
            return "\n\n".join(
                (f"[{clock(row[0])}] " if length > 300 else "") + row[i]
                for row in rows
                if row[i]
            ) or ("No speech found" if done else "")

        return (
            head
            + section(1)
            + ("\n\nEnglish translation\n\n" + section(2) if translate else "")
            + "\n"
        )

    if length > 300:
        atomic(part, render(False))
    if start:
        progress(start / RATE, length)
    end = 0
    for base, block in chunks(src):
        end = base + len(block)
        if end <= start:
            continue
        if base != start:
            raise ValueError()
        if not length:
            length = end / RATE
        for i in range(0, len(block), 30 * RATE):
            if stop():
                return "Stopped"
            x = block[i : i + 30 * RATE]
            a, b = speech(x, mode, english, translate, length > 120)
            if a:
                rows.append([(base + i) / RATE, a, b])
            progress((base + i + len(x)) / RATE, length)
        start = end
        if length > 300:
            atomic(state, json.dumps([signature, end, rows, date], ensure_ascii=False))
            atomic(part, render(False))
    if src.stat().st_mtime_ns != stat.st_mtime_ns or end < start:
        raise ValueError()
    length = end / RATE
    atomic(part, render(True))
    if dest.exists() and not replace:
        raise FileExistsError()
    part.replace(dest)
    state.unlink(missing_ok=True)
    return "Done"


def explain(exc: Exception) -> str:
    try:
        STATE.mkdir(parents=True, exist_ok=True)
        with (STATE / "errors.log").open("a") as f:
            f.write(
                f"{datetime.now()} {type(exc).__name__} {getattr(exc, 'errno', None)}\n"
            )
    except OSError:
        pass
    if isinstance(exc, MemoryError):
        return "Close other apps and try Fast."
    if getattr(exc, "errno", 0) == 28:
        return "Free some disk space and retry."
    if isinstance(exc, PermissionError):
        return "Check folder permissions or close the locked file."
    if isinstance(exc, FileNotFoundError):
        return "Audio or model missing. Check the file or reinstall."
    return "Could not read or process this file. Try another recording."
