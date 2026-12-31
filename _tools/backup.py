#!/usr/bin/env python3
"""Keep a private copy of the four bodies. The project is public, so they are not on GitHub.

    python -B _tools/backup.py PLACE      copy all body files to a new folder in PLACE, then compare each copy
    python -B _tools/backup.py            the same, in the place from the last time
    python -B _tools/backup.py --check    compare every copy with its own list, and look if one has the bodies as they are now

PLACE is a private folder that Ben picked, such as a USB drive. Never a folder in this project or in another Git folder.
It never changes or deletes an older copy. Run it after each change to a body.
To bring a body back, copy its folder to animations/stages/01_character/output/ and run --check.
fingerprints.txt has the form of sha256sum, so other programs can check a copy too.
"""
import argparse
import datetime
import hashlib
import shutil
import sys
from pathlib import Path

import records

KINDS = {".glb", ".fbx", ".blend"}
LIST = "fingerprints.txt"


def prints(folder):
    """{file: its SHA-256 fingerprint}, read from the disk."""
    return {p.relative_to(folder).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(folder.rglob("*")) if p.suffix.lower() in KINDS}


def differences(a, b):
    return sorted(name for name in a.keys() | b.keys() if a.get(name) != b.get(name))


def copy(place):
    here = prints(records.RIGS)
    missing = [records.NAMES.get(body, body) for body in records.bodies() if f"{body}/rigged.glb" not in here]
    if missing:
        sys.exit(f"Nothing was copied, because rigged.glb is missing for {', '.join(missing)}.")
    folder = place / f"bodies {datetime.datetime.now():%Y-%m-%d %H-%M-%S}"
    folder.mkdir()
    for name in here:
        (folder / name).parent.mkdir(exist_ok=True)
        shutil.copy2(records.RIGS / name, folder / name)
    (folder / LIST).write_text("".join(f"{code}  {name}\n" for name, code in here.items()), encoding="utf-8", newline="\n")
    return folder


def compare(folder):
    """(files of this copy that are not right, files here that changed after it)"""
    saved = {name: code for code, _, name in (line.partition("  ") for line in records.read(folder / LIST).splitlines())}
    unlisted = {f"{body}/rigged.glb" for body in records.bodies()} - saved.keys()  # an empty copy is no backup
    return sorted({*unlisted, *differences(saved, prints(folder))}), differences(saved, prints(records.RIGS))


def main(words=None):
    a = argparse.ArgumentParser()
    a.add_argument("place", nargs="?")
    a.add_argument("--check", action="store_true")
    x = a.parse_args(words)
    remember = records.ROOT / "_manager/.local/backup-place.txt"  # private, so not in Git
    place = x.place or records.read(remember).strip()
    if not place:
        sys.exit("Ask Ben for a private place, and write it after the command.")
    place = Path(place).expanduser().resolve()
    if not place.is_dir():
        sys.exit("This place does not exist now. Plug in the drive, or make the folder first.")
    # Windows has several names for one folder, so compare the folders and not their names.
    if any(p.samefile(records.ROOT) or (p / ".git").exists() for p in (place, *place.parents)):
        sys.exit("Pick a place outside this project and outside every Git folder, because those can become public.")
    # Look at every copy, as backup programs do. Picking the newest one by its name could hide a damaged one.
    folders = sorted(p for p in place.glob("bodies *") if p.is_dir()) if x.check else [copy(place)]
    if not folders:
        sys.exit("There is no copy in this place yet.")
    problems, current = [], False
    for folder in folders:
        wrong, changed = compare(folder)
        if wrong:
            problems.append(f"Do not trust the copy '{folder.name}'. These files are not right: {', '.join(wrong)}")
            continue
        print(f"The copy '{folder.name}' is good. Every fingerprint fits."
              + (f" The bodies here are different now: {', '.join(changed)}." if changed else ""))
        current = current or not changed
        remember.parent.mkdir(parents=True, exist_ok=True)
        remember.write_text(f"{place}\n", encoding="utf-8")
    if not current:
        problems.append("No good copy has the bodies as they are now. Find out why, then make a new copy.")
    if problems:
        sys.exit("\n".join(problems))


if __name__ == "__main__":
    main()
