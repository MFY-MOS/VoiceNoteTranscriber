import hashlib
import json
from app import core
import time
import re
import sys
from pathlib import Path
import psutil
from app.core import chunks, speech, BAD


def edits(a: str, b: str) -> int:
    row = list(range(len(b) + 1))
    for i, x in enumerate(a):
        cur = [i + 1]
        for j, y in enumerate(b):
            cur.append(min(cur[-1] + 1, row[j + 1] + 1, row[j] + (x != y)))
        row = cur
    return row[-1]


if __name__ == "__main__":
    if "--reference" in sys.argv:
        sys.argv.remove("--reference")
        core.ROOT = Path("reference").resolve()
    for mode in sys.argv[1:] or ["Fast", "Accurate", "Translation"]:
        errors = chars = 0
        total = elapsed = 0.0
        for p in sorted(Path("tests/data").glob("*_??-?.wav"), reverse=True) + list(
            Path("tests/owner_samples").glob("*.wav")
        ):
            if mode == "Translation" and not p.name.startswith("ur"):
                continue
            _, x = next(chunks(p))
            start = time.monotonic()
            texts = [
                speech(
                    x[i : i + 480000],
                    "Accurate" if mode == "Translation" else mode,
                    False,
                    mode == "Translation",
                    False,
                )
                for i in range(0, len(x), 480000)
            ]
            sec = time.monotonic() - start
            out = " ".join(t[0] for t in texts)
            ref = p.with_suffix(".txt")
            n = err = 0
            if ref.exists():
                a = ref.read_text("utf-8-sig").strip()
                n = len(a)
                err = edits(a, out)
                if p.name.startswith("ur"):
                    errors += err
                    chars += n
            total += len(x) / 16000
            elapsed += sec
            print(
                json.dumps(
                    dict(
                        mode=mode,
                        fingerprint=hashlib.sha256(
                            json.dumps(texts, ensure_ascii=False).encode()
                        ).hexdigest(),
                        file=p.name,
                        seconds=round(sec, 2),
                        audio=len(x) / 16000,
                        chars=n,
                        errors=err,
                        latin=bool(re.search("[a-zA-Z]", out)),
                        urdu=bool(re.search("[\u0600-\u06ff]", out)),
                        bad=bool(BAD.search(out)),
                        translated=bool(
                            re.search("[a-zA-Z]", " ".join(t[1] for t in texts))
                        ),
                        rss=psutil.Process().memory_info().rss,
                    )
                ),
                flush=True,
            )
        print(mode, errors / max(1, chars), elapsed * 60 / total, flush=True)
