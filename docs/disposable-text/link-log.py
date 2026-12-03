#!/usr/bin/env python3
"""Link a game log to an observation in observations_playing.md.

Usage:
    python3 link-log.py <num> [logpath]

Example:
    python3 link-log.py 002

What it does:
  1. Finds the "# <num>. <headline>" section in observations_playing.md
     (same directory as this script).
  2. Copies the log into this directory as "<headline-slug>-<num>.log".
     Default log: the ChaosReinforcements server log in the BG3 Script
     Extender profile (Proton prefix). Pass a path as the 2nd argument to
     link a different file.
  3. Adds/updates a "logfile: <name>" line inside that observation's
     section (after the Status line if present, else at the end of the
     section). Re-running replaces the line but never deletes old logs,
     so history is kept.
"""

import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
OBS_FILE = HERE / "observations_playing.md"

DEFAULT_LOG = (
    Path.home()
    / ".local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/"
    "steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/"
    "Script Extender/ChaosReinforcements.log"
)

HEADER_RE = re.compile(r"^#\s+(\d+)\.\s*(.*)$")
LOGFILE_RE = re.compile(r"^logfile:\s*(\S+)\s*$", re.IGNORECASE)


def slugify(text: str, max_len: int = 48) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:max_len].strip("-") or "log"


def main() -> int:
    if len(sys.argv) < 2 or len(sys.argv) > 3:
        print(__doc__)
        return 2

    num = sys.argv[1].lstrip("#").strip()
    if not num.isdigit():
        print(f"error: observation number must be digits, got {sys.argv[1]!r}")
        return 2
    num = num.zfill(3)

    if not OBS_FILE.exists():
        print(f"error: observation file not found: {OBS_FILE}")
        return 1

    # --- locate the observation section -------------------------------------
    raw = OBS_FILE.read_bytes().decode("utf-8")
    newline = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.split(newline)

    start = None
    headline = ""
    for i, line in enumerate(lines):
        m = HEADER_RE.match(line)
        if m and m.group(1).zfill(3) == num:
            start = i
            headline = m.group(2).strip()
            break
    if start is None:
        print(f"error: no observation '# {num}.' found in {OBS_FILE.name}")
        return 1

    end = len(lines)
    for i in range(start + 1, len(lines)):
        if HEADER_RE.match(lines[i]):
            end = i
            break
    section = lines[start:end]

    # --- copy the log --------------------------------------------------------
    src = Path(sys.argv[2]) if len(sys.argv) == 3 else DEFAULT_LOG
    if not src.exists():
        print(f"error: log not found: {src}")
        return 1
    slug = slugify(headline)
    dest_name = f"{slug}-{num}.log"
    n = 2
    while (HERE / dest_name).exists():
        # never overwrite an earlier linked log — history is kept on purpose
        dest_name = f"{slug}-{num}-{n}.log"
        n += 1
    dest = HERE / dest_name
    shutil.copy2(src, dest)

    # --- update the logfile line inside the section --------------------------
    new_section = []
    inserted = False
    for line in section:
        if LOGFILE_RE.match(line):
            if not inserted:
                new_section.append(f"logfile: {dest_name}")
                inserted = True
            continue  # drop any duplicate logfile lines
        new_section.append(line)
        if not inserted and line.lower().startswith("status:"):
            new_section.append(f"logfile: {dest_name}")
            inserted = True
    if not inserted:
        # no Status line: append at the end of the section, before trailing blanks
        while new_section and not new_section[-1].strip():
            new_section.pop()
        new_section.append("")
        new_section.append(f"logfile: {dest_name}")

    lines[start:end] = new_section
    OBS_FILE.write_bytes(newline.join(lines).encode("utf-8"))

    print(f"observation #{num}: {headline!r}")
    print(f"copied  {src}")
    print(f"  ->    {dest}")
    print(f"updated {OBS_FILE.name}: logfile: {dest_name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
