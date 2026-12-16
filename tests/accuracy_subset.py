from tests.measure import edits
from app.core import chunks, speech, BAD
from pathlib import Path
import time
import psutil
import json

for lang, num, mode, translate in [
    ("ur_pk", 1, "Accurate", True),
    ("ur_pk", 2, "Accurate", False),
    ("ur_pk", 0, "Accurate", False),
    ("pa_in", 1, "Fast", False),
]:
    p = Path("tests/data") / f"{lang}-{num}.wav"
    x = next(chunks(p))[1]
    start = time.monotonic()
    text, en = speech(x, mode, False, translate, False)
    sec = time.monotonic() - start
    ref = p.with_suffix(".txt").read_text("utf8").strip()
    print(
        json.dumps(
            dict(
                file=p.name,
                mode=mode,
                translation=translate,
                english_words=len(en.split()),
                seconds=sec,
                audio=len(x) / 16000,
                errors=edits(ref, text),
                chars=len(ref),
                bad=bool(BAD.search(text)),
                urdu=any("\u0600" <= c <= "\u06ff" for c in text),
                rss=psutil.Process().memory_info().rss,
            )
        ),
        flush=True,
    )
