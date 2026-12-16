"""Google FLEURS test split, CC BY 4.0."""

import tarfile
import subprocess
import os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor


def sample(config: str) -> None:
    base = f"https://huggingface.co/datasets/google/fleurs/resolve/main/data/{config}/"
    cmd = ["curl.exe" if os.name == "nt" else "curl", "-fsSL", "--retry", "2"]
    rows = subprocess.check_output(cmd + [base + "test.tsv"]).decode().splitlines()
    refs = {r.split("\t")[1]: r.split("\t")[3] for r in rows if len(r.split("\t")) >= 4}
    proc = subprocess.Popen(cmd + [base + "audio/test.tar.gz"], stdout=subprocess.PIPE)
    i = 0
    try:
        with tarfile.open(fileobj=proc.stdout, mode="r|gz") as archive:
            for entry in archive:
                name = Path(entry.name).name
                if name not in refs or not entry.isfile():
                    continue
                path = Path("tests/data") / f"{config}-{i}.wav"
                path.write_bytes(archive.extractfile(entry).read())
                path.with_suffix(".txt").write_text(refs[name], encoding="utf8")
                i += 1
                if i == 3:
                    return
        raise ValueError(config)
    finally:
        proc.terminate()
        proc.wait()


if __name__ == "__main__":
    Path("tests/data").mkdir(exist_ok=True)
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(sample, ["pa_in", "en_us", "ur_pk"]))
