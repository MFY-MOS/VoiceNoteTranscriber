"""Compare output hashes, never write speech content."""

import json
from pathlib import Path


def results(path: Path) -> dict:
    rows = {}
    for line in path.read_text("utf-8-sig").splitlines():
        if not line.startswith("{"):
            continue
        row = json.loads(line)
        key = row["mode"], row["file"]
        if key in rows or row["bad"]:
            raise ValueError(f"Invalid result {key}")
        if key[0] == "Translation" and not row["translated"]:
            raise ValueError(f"Missing translation {key}")
        if not row["latin" if key[1].startswith("en_") else "urdu"]:
            raise ValueError(f"Unexpected script {key}")
        rows[key] = row["fingerprint"]
    return rows


def compare(old: dict, new: dict) -> None:
    expected = {
        (mode, f"{lang}-{i}.wav")
        for mode in ("Fast", "Accurate", "Translation")
        for lang in ("ur_pk", "pa_in", "en_us")
        if mode != "Translation" or lang == "ur_pk"
        for i in range(3)
    }
    if not expected.issubset(old) or old.keys() != new.keys():
        raise ValueError("Missing samples")
    changed = [key for key in old if old[key] != new[key]]
    print(f"Identical results: {len(old) - len(changed)}/{len(old)}")
    if changed:
        raise ValueError(f"Changed output for {changed}")


if __name__ == "__main__":
    compare(
        results(Path("artifacts/reference.txt")),
        results(Path("artifacts/measurements.txt")),
    )
