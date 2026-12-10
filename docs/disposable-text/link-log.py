#!/usr/bin/env python3
"""Link a game log to an observation in observations_playing.md.

Usage:
    python3 link-log.py <num> [logpath]
    python3 link-log.py --check

Example:
    python3 link-log.py 011

What it does:
  1. Finds the "# <num>. <headline>" section in observations_playing.md
     (same directory as this script).
  2. Copies the log into this directory as "<num>-<headline-slug>.log"
     (number FIRST so the directory sorts by observation): 011-naked-vampire.log.
     A second capture of the same observation gets "<num>-2-<slug>.log", then
     "-3-", never overwriting an earlier one. A trailing number you typed into
     the headline itself ("... - 002") is ignored - the counter here is the one
     that names the file.
     Default log: the ChaosReinforcements server log in the BG3 Script Extender
     profile (Proton prefix). Pass a path as the 2nd argument to link a
     different file.
  3. Adds/updates the "logfile: <name>" line inside that observation's section
     (after the Status line if present, else at the end of the section) and
     prints any log in the directory that no section points at.

--check: change nothing, report the mismatches - sections whose logfile line is
missing, points at a file that does not exist, or names a file that does not
start with "<num>-", plus logs nobody references.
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
# "... - 002" / "- 2" typed into a headline is decoration; the counter below names the file.
HEADLINE_TRAILING_NUM_RE = re.compile(r"[-–—]\s*\d{1,4}\s*$")


def slugify(text: str, max_len: int = 48) -> str:
    text = HEADLINE_TRAILING_NUM_RE.sub("", text)
    slug = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return slug[:max_len].strip("-") or "log"


def sections(lines):
    """[(start, end, num, headline)] - one per '# NNN. headline' block."""
    heads = [(i, HEADER_RE.match(line)) for i, line in enumerate(lines)]
    heads = [(i, m) for i, m in heads if m]
    out = []
    for k, (i, m) in enumerate(heads):
        end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
        out.append((i, end, m.group(1).zfill(3), m.group(2).strip()))
    return out


def referenced_logs(lines):
    return {m.group(1) for line in lines if (m := LOGFILE_RE.match(line))}


def check() -> int:
    raw = OBS_FILE.read_bytes().decode("utf-8")
    lines = raw.split("\r\n" if "\r\n" in raw else "\n")
    refs = referenced_logs(lines)
    logs = sorted(p.name for p in HERE.glob("*.log"))
    broken = notes = 0
    for _, _, num, headline in sections(lines):
        # a logfile line pointing at a file that is gone is a real break;
        # logs that exist for this number but are not linked mean the link was lost
        mine = [r for r in refs if re.match(rf"^{num}(?:-\d+)?-", r)]
        for name in sorted(mine):
            if not (HERE / name).exists():
                print(f"  BROKEN LINK     # {num}: logfile: {name} -> no such file")
                broken += 1
        on_disk = sorted(p.name for p in HERE.glob(f"{num}-*.log"))
        if on_disk and not mine:
            print(f"  NOT LINKED      # {num}: {', '.join(on_disk)} exist, section has no logfile line")
            broken += 1
    for name in logs:
        if name not in refs:
            print(f"  UNREFERENCED    {name} (kept as history; no section points at it)")
            notes += 1
    print(f"check: {len(sections(lines))} observations, {len(logs)} logs, "
          f"{broken} problem(s), {notes} note(s)")
    return 1 if broken else 0


def main() -> int:
    args = sys.argv[1:]
    if len(args) == 1 and args[0] in ("--check", "-c"):
        return check()
    if len(args) < 1 or len(args) > 2:
        print(__doc__)
        return 2

    num = args[0].lstrip("#").strip()
    if not num.isdigit():
        print(f"error: observation number must be digits, got {args[0]!r}")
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

    # --- copy the log: <num>-<slug>.log, then <num>-2-<slug>.log, ... --------
    src = Path(args[1]) if len(args) == 2 else DEFAULT_LOG
    if not src.exists():
        print(f"error: log not found: {src}")
        return 1
    slug = slugify(headline)
    dest_name = f"{num}-{slug}.log"
    n = 2
    while (HERE / dest_name).exists():
        # never overwrite an earlier linked log - history is kept on purpose
        dest_name = f"{num}-{n}-{slug}.log"
        n += 1
    dest = HERE / dest_name
    shutil.copy2(src, dest)

    # --- update the logfile line inside the section --------------------------
    new_section = []
    inserted = False
    stale = []
    for line in section:
        if LOGFILE_RE.match(line):
            if not inserted:
                new_section.append(f"logfile: {dest_name}")
                inserted = True
            elif LOGFILE_RE.match(line).group(1) != dest_name:
                stale.append(LOGFILE_RE.match(line).group(1))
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
    if stale:
        print(f"note: section also pointed at {', '.join(stale)} - still on disk, now unreferenced")
    orphans = [p.name for p in sorted(HERE.glob("*.log"))
               if p.name not in referenced_logs(lines)]
    if orphans:
        print("unreferenced logs (kept on purpose, git has the history): " + ", ".join(orphans))
    return 0


if __name__ == "__main__":
    sys.exit(main())
