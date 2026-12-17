"""Build machine only."""

import hashlib
import json
from pathlib import Path
import subprocess

for mode, (url, files) in json.loads(Path("models.json").read_text()).items():
    if __import__("sys").argv[1:] and mode != __import__("sys").argv[1]:
        continue
    folder = Path("reference") / "models" / mode
    folder.mkdir(parents=True, exist_ok=True)
    for name, digest in files.items():
        path = folder / name
        if not path.exists():
            subprocess.run(
                [
                    "curl.exe" if __import__("os").name == "nt" else "curl",
                    "-fsSL",
                    "--retry",
                    "3",
                    url + name,
                    "-o",
                    str(path) + ".part",
                ],
                check=True,
            )
            Path(str(path) + ".part").replace(path)
        with path.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError(f"Checksum mismatch: {path}")
