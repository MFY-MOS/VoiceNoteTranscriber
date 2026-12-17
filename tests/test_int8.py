import io
import struct
import json
from pathlib import Path
import numpy as np
import pytest
from quantize import HEADER, convert, record
from tests.compare import compare


def test_convert() -> None:
    weights = np.array([[0, 0, 0], [-2, 1, 2]], dtype="<f2")
    bias = record(b"bias\0", (2,), 4, b"\x00" * 4)
    aliases = struct.pack("<I", 0)
    original = (
        HEADER
        + struct.pack("<I", 2)
        + record(b"x/weight\0", weights.shape, 4, weights.tobytes())
        + bias
        + aliases
    )
    output = b"".join(convert(io.BytesIO(original)))
    assert (
        output
        == HEADER
        + struct.pack("<I", 3)
        + record(b"x/weight\0", weights.shape, 1, bytes([0, 0, 0, 129, 64, 127]))
        + record(b"x/weight_scale\0", (2,), 0, struct.pack("<ff", 1, 63.5))
        + bias
        + aliases
    )
    with pytest.raises(ValueError):
        list(convert(io.BytesIO(b"bad")))


def test_gate() -> None:
    rows = [
        json.loads(x) for x in Path("evidence/windows.jsonl").read_text().splitlines()
    ]
    old = {(r["mode"], r["file"]): "test" for r in rows}
    compare(old, old)
    with pytest.raises(ValueError):
        compare(old, {})
    with pytest.raises(ValueError):
        compare(old, {**old, ("Fast", "ur_pk-0.wav"): "other"})
