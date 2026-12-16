import subprocess
import shutil
from pathlib import Path
import pytest
from app import core
import numpy as np

SAMPLE = Path("tests/data/en_us-0.wav")


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="fixture creation needs ffmpeg")
@pytest.mark.parametrize(
    "ext,flags",
    [
        ("ogg", "-c:a libopus"),
        ("opus", ""),
        ("m4a", ""),
        ("mp3", ""),
        ("wav", "-ar 8000"),
        ("wav", "-ar 48000"),
        ("flac", ""),
        ("wma", ""),
        ("aac", ""),
        ("3gp", "-c:a aac"),
        ("webm", "-c:a libopus"),
        ("wav", "-ac 2"),
        ("wav", "-ac 6"),
        ("wav", "-af volume=0.001"),
        ("wav", "-af volume=80"),
        ("wav", "-filter_complex anoisesrc=d=1:a=0.2[noise];[0:a][noise]amix"),
    ],
)
def test_format(tmp_path, ext, flags) -> None:
    p = tmp_path / ("آواز." + ext)
    subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-i",
            str(SAMPLE),
            "-t",
            "1",
            *flags.split(),
            str(p),
        ],
        check=True,
    )
    x = next(core.chunks(p))[1]
    assert 14000 < len(x) < 20000 and np.isfinite(x).all()


def test_bad(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(core, "STATE", tmp_path)
    for data in [b"", b"text", SAMPLE.read_bytes()[:40]]:
        src = tmp_path / "oops.mp3"
        src.write_bytes(data)
        with pytest.raises(Exception) as e:
            list(core.chunks(src))
        assert core.explain(e.value)
    assert "secret" not in core.explain(ValueError("secret"))
    assert "secret" not in (tmp_path / "errors.log").read_text()
    p = tmp_path / ("a" * 110) / ("b" * 110) / ("c" * 60) / "wrong.mp3"
    p.parent.mkdir(parents=True)
    shutil.copyfile(SAMPLE, p)
    assert len(next(core.chunks(p))[1]) > 100


def test_amr() -> None:
    assert len(next(core.chunks(Path("tests/data/voice.amr")))[1]) > 16000
