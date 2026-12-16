import os
import ctypes
import time
from pathlib import Path
from app.core import run, explain, duration, target, EXT


def awake(on: bool) -> None:
    if os.name == "nt":
        ctypes.windll.kernel32.SetThreadExecutionState(0x80000000 | int(on))


def battery() -> bool:
    import psutil

    b = psutil.sensors_battery()
    return bool(b and not b.power_plugged)


def inspect_files(paths: list, events: object) -> None:
    for path in paths:
        try:
            items = (
                [p for p in path.rglob("*") if p.is_file() and p.suffix.lower() in EXT]
                if path.is_dir()
                else [path]
            )
            for p in items:
                try:
                    events.put(("add", p, target(p), duration(p), ""))
                except Exception as e:
                    events.put(("add", p, None, 0, explain(e)))
        except Exception as e:
            events.put(("error", explain(e)))


def worker(commands: object, events: object, stop: object) -> None:
    import psutil

    proc = psutil.Process()
    proc.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS if os.name == "nt" else 5)
    while True:
        task = commands.get()
        if task is None:
            return
        if task[0] == "add":
            inspect_files(task[1], events)
            events.put(("ready",))
            continue
        _, files, opts, replace = task
        awake(True)
        try:
            total = sum(item[2] for item in files)
            elapsed = 0
            skipped = 0.0
            started = time.monotonic()
            for index, (src, dest, length) in enumerate(files, 1):
                if stop.is_set():
                    break

                first = True

                def update(sec: float, size: float) -> None:
                    nonlocal skipped, first
                    if first and sec > 30:
                        skipped += sec
                    first = False
                    measured = elapsed + sec - skipped
                    rate = (time.monotonic() - started) / max(0.01, measured)
                    events.put(
                        (
                            "progress",
                            src,
                            index,
                            int(100 * sec / max(size, sec)),
                            max(0, total - elapsed - sec) * rate
                            if measured > 0
                            else None,
                        )
                    )

                try:
                    events.put(("progress", src, index, 0, None))
                    result = run(
                        Path(src),
                        Path(dest),
                        *opts,
                        replace=replace,
                        progress=update,
                        stop=stop.is_set,
                    )
                except Exception as e:
                    result = "Failed — " + explain(e)
                events.put(("result", src, result))
                elapsed += length
        finally:
            awake(False)
            events.put(("ready",))
