"""Prepare the original SkillFactory PT Astra Sans assets (no OS installation)."""
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
import argparse
import hashlib
import os
import sys
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT / "static" / "fonts"
ARCHIVE_NAME = "PT_Astra_Sans.zip"
SOURCE = "https://lms-cdn.skillfactory.ru/assets/courseware/v1/aecc5e5356f023712efba9621c3a46af/asset-v1:SkillFactory+FPW3.0+JUL_2024+type@asset+block/PT_Astra_Sans.zip"
EXPECTED = {'OFL.txt': '493179001d34fc594edb742722e43f298c92d6c0a29604b0556869e6ca7e878b', 'PT-Astra-Sans_Bold-Italic.ttf': '049d9727d6953a4a572e20747c7802b86ac62789e0a13123f0c897278b68303e', 'PT-Astra-Sans_Bold.ttf': 'a416327b48b429e2397ba87cd07be097dafbddf62b0ea6e1b71cae0ceb83ee53', 'PT-Astra-Sans_Italic.ttf': 'fc87ee7ba6099bc01438997eaf6e6d3d01131bc524e1beeb977f4fdb8c352ff6', 'PT-Astra-Sans_Regular.ttf': 'fe89d94b413008d86393b0075e5576821a34de33a5ecb35cabfb0d563b847dbd'}


def valid(path, digest):
    return path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == digest


def installed():
    return all(valid(DEST / name, digest) for name, digest in EXPECTED.items())


def extract(source):
    with ZipFile(source) as archive:
        members = {Path(name).name: name for name in archive.namelist() if not name.endswith("/")}
        data = {name: archive.read(members[name]) for name in EXPECTED}
    if any(hashlib.sha256(data[name]).hexdigest() != digest for name, digest in EXPECTED.items()):
        raise ValueError("Unexpected content in the PT Astra Sans archive.")
    DEST.mkdir(parents=True, exist_ok=True)
    # Only write the five expected files, never arbitrary archive paths.
    for name, content in data.items():
        (DEST / name).write_bytes(content)
    if not installed():
        raise RuntimeError("Font verification failed.")


def ensure_fonts(archive=None):
    if installed():
        return
    explicit = archive or os.getenv("SILANT_FONT_ARCHIVE")
    candidates = [Path(explicit).expanduser()] if explicit else [
        ROOT / ARCHIVE_NAME, ROOT.parent / ARCHIVE_NAME,
        Path.cwd() / ARCHIVE_NAME, Path.home() / "Downloads" / ARCHIVE_NAME,
    ]
    if explicit and not candidates[0].is_file():
        raise FileNotFoundError(f"Archive not found: {candidates[0]}")
    for path in candidates:
        if path.is_file():
            extract(path)
            print("PT Astra Sans: prepared from local course archive.")
            return
    # The original course link is used only if the supplied archive is absent.
    try:
        with urlopen(SOURCE, timeout=15) as response:
            payload = response.read(2_000_001)
        if len(payload) > 2_000_000:
            raise ValueError("Unexpected archive size.")
        extract(BytesIO(payload))
    except Exception as exc:
        raise RuntimeError(
            "PT Astra Sans: automatic download failed. Put the original "
            "PT_Astra_Sans.zip beside manage.py or in the parent directory "
            "and repeat the command."
        ) from exc
    print("PT Astra Sans: prepared from the original course URL.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", nargs="?", type=Path)
    args = parser.parse_args()
    try:
        ensure_fonts(args.archive)
    except Exception as exc:
        print(exc, file=sys.stderr)
        sys.exit(1)
