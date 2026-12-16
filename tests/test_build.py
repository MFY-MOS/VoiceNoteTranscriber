import json
import re
from pathlib import Path


def test_model_manifest() -> None:
    lock = json.loads(Path("models.json").read_text())
    assert set(lock) == {"Accurate", "Fast"}
    for mode, (url, files) in lock.items():
        assert re.fullmatch(
            "https://huggingface.co/[^/]+/faster-whisper-large-v3(-turbo)?/resolve/[0-9a-f]{40}/",
            url,
        )
        assert ("-turbo" in url) == (mode == "Fast")
        assert {
            "model.bin",
            "tokenizer.json",
            "config.json",
            "preprocessor_config.json",
            "vocabulary.json",
        } == set(files)
        assert all(re.fullmatch("[0-9a-f]{64}", v) for v in files.values())


def test_build_contract() -> None:
    iss = Path("installer/voice.iss").read_text()
    assert "PrivilegesRequired=lowest" in iss and "DiskSpanning=yes" in iss
    assert "Type: filesandordirs" not in iss
    assert "Voice Note Transcripts" not in iss.split("[UninstallDelete]")[1]
    assert re.fullmatch(r"\d+\.\d+\.\d+", Path("version.txt").read_text().strip())
    for line in Path("requirements.txt").read_text().splitlines():
        if line.strip() and not line.lstrip().startswith("#"):
            assert "==" in line
    for p in [*Path("app").glob("*.py"), Path("main.py")]:
        code = p.read_text("utf8")
        assert all(
            term not in code
            for term in (
                "import requests",
                "import torch",
                "decode_audio(",
                "import tkinter",
                "from fetch import",
            )
        )


def test_windows_compiler_arguments() -> None:
    assert "/DVer=" not in Path("build.ps1").read_text()
    assert "setuptools==80.9.0" in Path("requirements.txt").read_text()


def test_speech_imports() -> None:
    from faster_whisper import WhisperModel
    import onnxruntime

    assert (
        WhisperModel and "CPUExecutionProvider" in onnxruntime.get_available_providers()
    )


def test_packaging_timeout() -> None:
    script = Path("tests/package.ps1").read_text()
    assert "WaitForExit(" in script and "-Wait -PassThru" not in script


def test_frozen_pkg_resources() -> None:
    assert "backports.tarfile==1.2.0" in Path("requirements.txt").read_text()
    assert "--hidden-import backports.tarfile" in Path("build.ps1").read_text()
