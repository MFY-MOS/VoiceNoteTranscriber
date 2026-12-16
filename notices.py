from importlib.metadata import distributions
from pathlib import Path
import shutil

for dist in distributions():
    for f in dist.files or []:
        if any(
            t in f.name.lower() for t in ["license", "copying", "notice"]
        ) and f.suffix in ("", ".md", ".txt", ".rst"):
            dest = Path("licenses") / dist.name / str(f).replace("../", "")
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(dist.locate_file(f), dest)
