import sys
import subprocess
import time
from app import core
from tests.long_run import make, stop_tree

SCRIPT = """
from app import core
import numpy as np,sys,time
from pathlib import Path
src=Path(sys.argv[1])
def speech(x,*args):
    if sys.argv[2]=='kill' and core.target(src).with_suffix('.resume').exists():time.sleep(30)
    return ('speech' if np.any(x) else '', '')
core.speech=speech
core.run(src,core.target(src))
"""


def test_three_hour_recovery(tmp_path) -> None:
    p = tmp_path / "three.wav"
    make(p)
    dest = core.target(p)

    def launch(option):
        return subprocess.Popen([sys.executable, "-c", SCRIPT, str(p), option])

    child = launch("kill")
    try:
        deadline = time.monotonic() + 90
        while not dest.with_suffix(".resume").exists():
            assert child.poll() is None and time.monotonic() < deadline
            time.sleep(0.05)
    finally:
        stop_tree(child)
        child.wait()
    assert not dest.exists()
    assert launch("continue").wait(timeout=180) == 0
    text = dest.read_text("utf-8-sig").split("\n\n", 1)[1]
    assert text.strip() == "[00:00:00] speech\n\n[02:59:30] speech"
    dest.rename(dest.with_suffix(".old"))
    assert launch("full").wait(timeout=180) == 0
    assert dest.read_text("utf-8-sig").split("\n\n", 1)[1] == text


def test_launcher_memory() -> None:
    from tests.long_run import tree_rss
    from types import SimpleNamespace

    worker = SimpleNamespace(memory_info=lambda: SimpleNamespace(rss=900000000))
    launcher = SimpleNamespace(
        memory_info=lambda: SimpleNamespace(rss=4000000),
        children=lambda recursive: [worker],
    )
    assert tree_rss(launcher) == 904000000
