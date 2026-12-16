"""Run with python -m tests.long_run. Sparse WAV with real speech and long silences."""

import subprocess
import tempfile
import time
import sys
import struct
from pathlib import Path
import psutil
from app.core import chunks, run, target


def make(p: Path) -> None:
    size = 10800 * 16000 * 2
    with p.open("wb") as f:
        f.write(
            struct.pack(
                "<4sI4s4sIHHIIHH4sI",
                b"RIFF",
                size + 36,
                b"WAVE",
                b"fmt ",
                16,
                1,
                1,
                16000,
                32000,
                2,
                16,
                b"data",
                size,
            )
        )
        f.seek(43 + size)
        f.write(b"\0")
        for offset, lang in [(5, "en_us"), (10770, "ur_pk")]:
            x = next(chunks(Path(f"tests/data/{lang}-1.wav")))[1]
            f.seek(44 + offset * 32000)
            f.write((x * 32000).clip(-32768, 32767).astype("<i2").tobytes())


if __name__ == "__main__":
    if len(sys.argv) > 1:
        p = Path(sys.argv[1])
        run(p, target(p), "Fast")
    else:
        with tempfile.TemporaryDirectory() as d:
            src = Path(d) / "three.wav"
            make(src)
            dest = target(src)
            peak = 0
            for stage in ("kill", "continue", "full"):
                start = time.monotonic()
                child = subprocess.Popen(
                    [sys.executable, "-m", "tests.long_run", str(src)]
                )
                while child.poll() is None:
                    try:
                        peak = max(peak, psutil.Process(child.pid).memory_info().rss)
                    except psutil.NoSuchProcess:
                        break
                    if stage == "kill" and dest.with_suffix(".resume").exists():
                        child.kill()
                        break
                    time.sleep(0.05)
                code = child.wait()
                print(stage, code, time.monotonic() - start, peak, flush=True)
                if stage == "kill":
                    assert code and not dest.exists()
                else:
                    assert not code
                    data = dest.read_text("utf-8-sig").split("\n\n", 1)[1]
                    assert "[00:00:00]" in data and "[02:59:30]" in data
                    if stage == "continue":
                        resumed = data
                        dest.rename(dest.with_suffix(".saved"))
                    else:
                        assert data == resumed
            assert peak < 3500000000
