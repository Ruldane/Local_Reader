"""Turning a downloaded pack into what the models read. Runs in a process of its own.

Converting a translation model takes 500 MB of memory for a few seconds. Ending the process
gives all of it back.
"""

import subprocess
import sys
import zipfile
from pathlib import Path

from engine.catalog import Kind, Pack

_NEEDED = (".npz", ".yml", ".spm")
_TOO_LONG = 600  # seconds


def prepare(pack: Pack, folder: Path) -> None:
    if pack.kind is Kind.TRANSLATION:
        subprocess.run([sys.executable, "-m", __name__, folder], check=True, timeout=_TOO_LONG)


def convert(folder: Path) -> None:
    from ctranslate2.converters import OpusMTConverter

    archive = folder / "opus.zip"
    with zipfile.ZipFile(archive) as opened:
        for name in opened.namelist():
            if name.endswith(_NEEDED) and Path(name).name == name:
                opened.extract(name, folder)
    OpusMTConverter(str(folder)).convert(str(folder / "model"), quantization="int8")
    for path in (archive, *folder.glob("*.npz"), *folder.glob("*.yml")):
        path.unlink()


if __name__ == "__main__":
    convert(Path(sys.argv[1]))
