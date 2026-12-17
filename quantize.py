"""Convert pinned CTranslate2 Whisper v6 checkpoints without re-downloading PyTorch weights."""

import hashlib
import json
import shutil
import struct
from pathlib import Path
from typing import BinaryIO, Iterator
import numpy as np
from ctranslate2.specs.common_spec import LinearSpec
from ctranslate2.specs.model_spec import NumpyVariable

HEADER = struct.pack("<IH12sI", 6, 12, b"WhisperSpec\0", 3)


def read_exact(f: BinaryIO, n: int) -> bytes:
    b = f.read(n)
    if len(b) != n:
        raise ValueError("Truncated model")
    return b


def record(name: bytes, shape: tuple, kind: int, raw: bytes) -> bytes:
    return (
        struct.pack("<H", len(name))
        + name
        + struct.pack(f"<B{len(shape)}IBI", len(shape), *shape, kind, len(raw))
        + raw
    )


def convert(f: BinaryIO) -> Iterator[bytes]:
    if read_exact(f, len(HEADER)) != HEADER:
        raise ValueError("Expected WhisperSpec v6 revision 3")
    (count,) = struct.unpack("<I", read_exact(f, 4))
    tensors = []
    scales = 0
    for _ in range(count):
        (size,) = struct.unpack("<H", read_exact(f, 2))
        name = read_exact(f, size)
        rank = read_exact(f, 1)[0]
        shape = struct.unpack(f"<{rank}I", read_exact(f, rank * 4))
        kind, n = struct.unpack("<BI", read_exact(f, 5))
        # Keep convolution kernels in original precision for DNNL CPU execution.
        selected = name.endswith(b"/weight\0") and rank == 2
        if selected:
            if kind != 4 or n != 2 * shape[0] * shape[1]:
                raise ValueError("Expected FP16 matrix")
            scales += 1
        tensors.append((name, shape, kind, f.tell(), n, selected))
        f.seek(n, 1)
    aliases = f.tell()
    if not scales:
        raise ValueError("No quantizable weights")
    yield HEADER + struct.pack("<I", count + scales)
    for name, shape, kind, offset, n, selected in tensors:
        f.seek(offset)
        raw = read_exact(f, n)
        if not selected:
            yield record(name, shape, kind, raw)
            continue
        layer = LinearSpec()
        layer.weight = NumpyVariable(np.frombuffer(raw, dtype="<f2").reshape(shape))
        layer._quantize("int8")
        yield record(name, shape, 1, layer.weight.to_bytes())
        yield record(
            name[:-1] + b"_scale\0", (shape[0],), 0, layer.weight_scale.to_bytes()
        )
    f.seek(aliases)
    yield f.read()


def build(source: Path, target: Path, expected: str) -> None:
    target.mkdir(parents=True, exist_ok=True)
    tmp = target / "model.bin.part"
    with (source / "model.bin").open("rb") as f, tmp.open("wb") as out:
        for chunk in convert(f):
            out.write(chunk)
    with tmp.open("rb") as f:
        actual = hashlib.file_digest(f, "sha256").hexdigest()
    if actual != expected:
        raise ValueError(f"INT8 digest mismatch {source.name}: {actual}")
    tmp.replace(target / "model.bin")
    for name in [
        "config.json",
        "tokenizer.json",
        "vocabulary.json",
        "preprocessor_config.json",
    ]:
        shutil.copyfile(source / name, target / name)
    print(source.name, actual, (target / "model.bin").stat().st_size, flush=True)


if __name__ == "__main__":
    for mode, expected in json.loads(Path("int8.json").read_text()).items():
        build(Path("reference/models") / mode, Path("models") / mode, expected)
