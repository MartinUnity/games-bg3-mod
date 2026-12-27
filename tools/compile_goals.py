#!/usr/bin/env python3
"""Offline Osiris goal-compile gate (lslib StoryCompiler, check-only).

check_goal.py catches grammar-level issues (sections, semicolons, unknown names);
the one thing it CANNOT do is what the game's own compiler does: parse every rule
and type-check it. A wrong name in ONE rule is dropped silently by the engine
(whole-file errors refuse new games instead). This gate closes that gap: it stages
the goal masters + the vanilla story header into a temp "mod" and runs the lslib
StoryCompiler in --check-only mode, which reports per-rule/per-line diagnostics.

Usage:
  tools/compile_goals.py                 # check revived docs/goals/MARTIN_*.txt masters
  tools/compile_goals.py <file...>       # check specific goal files instead
  tools/compile_goals.py --header <path> # different story_header.div (default: GustavX)

Staging notes (verified 2026-11-30):
- StoryCompiler needs <root>/Mods/<Name>/meta.lsx + Story/RawFiles/story_header.div +
  Story/RawFiles/Goals/*.txt, run with --no-packages --game-data-path <root> --mod <Name>.
- lslib v1.20.4's header loader (unchanged on master as of 2026-11-30) chokes on two BG3
  header forms, both patched as data-only rewrites in the STAGED header (never the original):
  * `enum_type {N, id, parent, K = V, ...}` is unknown to the grammar -> rewritten to
    `alias_type {N, id, parent}` (types still resolve; bare enum identifiers lose their
    value mapping, which no CHAOS goal uses);
  * alias CHAINS (`alias_type {CHARACTERROOT, 20, 19}` where 19 = ROOT is itself an alias)
    are rejected with E03 "Alias type ID must refer to an intrinsic type" and the type never
    registers -> every parent is rewritten to its ultimate intrinsic (1..5).
- Databases maintained by the ENGINE (our goals read them, only the engine writes them)
  trip E25 "read, but never written to"; lslib's own escape hatch is
  Story/story_orphanqueries_ignore_local.txt ("Name Arity" lines), staged automatically
  from ENGINE_DBS below.
- Exit 0 = all rules compiled clean; exit 1 = compiler diagnostics (parse the output).
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get(
    "BG3_DATA",
    "/home/martin/.local/share/Steam/steamapps/common/Baldurs Gate 3/Data",
))
COMPILER = REPO / "tools/story-compiler-cli/bin/Release/net8.0/StoryCompiler.dll"
HEADER_DEFAULT = DATA / "Mods/GustavX/Story/RawFiles/story_header.div"
META = REPO / "mods/chaos-reinforcements/Mods/ChaosReinforcements/meta.lsx"
DOTNET_ENV = {"DOTNET_CLI_HOME": "/tmp/opencode/dotnet-home",
              "DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1"}

# engine-maintained databases our goals read but never write (E25 suppression)
ENGINE_DBS = {"DB_HonorMode_Enabled": 1, "DB_Defeated": 1, "DB_CurrentLevel": 1}

ENUM_LINE = re.compile(r"^enum_type\s*\{([A-Za-z_][A-Za-z0-9_]*),\s*(\d+),\s*(\d+),")
ALIAS_LINE = re.compile(r"^alias_type\s*\{([A-Za-z_][A-Za-z0-9_]*),\s*(\d+),\s*(\d+)\}")


def rewrite_header(text: str) -> str:
    lines = []
    ids = {}          # type id -> intrinsic id, for alias-chain resolution
    intrinsics = {1, 2, 3, 4, 5}
    for line in text.splitlines():
        m = ENUM_LINE.match(line)
        if m:
            name, tid, parent = m.group(1), int(m.group(2)), int(m.group(3))
            ids[tid] = parent if parent in intrinsics else 4   # enum bodies are strings
            lines.append(f"alias_type {{{name}, {tid}, {ids[tid]}}}")
            continue
        m = ALIAS_LINE.match(line)
        if m:
            name, tid, parent = m.group(1), int(m.group(2)), int(m.group(3))
            ids[tid] = parent
            lines.append(line)
            continue
        lines.append(line)
    # resolve alias chains to ultimate intrinsics (fixed point)
    for _ in range(8):
        changed = False
        for tid, parent in ids.items():
            if parent not in intrinsics and parent in ids:
                ids[tid] = ids[parent]
                changed = True
        if not changed:
            break
    out = []
    for line in lines:
        m = ALIAS_LINE.match(line)
        if m:
            tid = int(m.group(2))
            if tid in ids:
                line = f"alias_type {{{m.group(1)}, {tid}, {ids[tid]}}}"
        out.append(line)
    return "\r\n".join(out) + "\r\n"


def stage(root: Path, header: Path, goals: list[Path]) -> None:
    moddir = root / "Mods/MartinGoals"
    raw = moddir / "Story/RawFiles"
    (raw / "Goals").mkdir(parents=True, exist_ok=True)
    shutil.copy(META, moddir / "meta.lsx")
    (raw / "story_header.div").write_text(
        rewrite_header(header.read_text(newline="")), newline="")
    with (moddir / "Story/story_orphanqueries_ignore_local.txt").open("w") as f:
        for name, arity in ENGINE_DBS.items():
            f.write(f"{name} {arity}\n")
    for g in goals:
        shutil.copy(g, raw / "Goals" / g.name)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("files", nargs="*", type=Path)
    ap.add_argument("--header", type=Path, default=HEADER_DEFAULT)
    args = ap.parse_args()

    goals = args.files or sorted((REPO / "docs/goals").glob("MARTIN_*.txt"))
    if not goals:
        print("no goal files to check", file=sys.stderr)
        return 1
    for req, what in ((COMPILER, "StoryCompiler.dll (build tools/story-compiler-cli)"),
                      (args.header, "story header"), (META, "mod meta.lsx")):
        if not req.exists():
            print(f"missing {what}: {req}", file=sys.stderr)
            return 1

    with tempfile.TemporaryDirectory(prefix="goalcheck-") as tmp:
        root = Path(tmp)
        stage(root, args.header, goals)
        proc = subprocess.run(
            ["dotnet", str(COMPILER), "--game", "bg3", "--no-packages", "--check-only",
             "--game-data-path", str(root), "--mod", "MartinGoals"],
            capture_output=True, text=True, env={**os.environ, **DOTNET_ENV})
        out = (proc.stdout + proc.stderr).replace("\r", "")
        print(out)
        if proc.returncode != 0:
            print(f"FAIL: StoryCompiler exit {proc.returncode} on {len(goals)} goal file(s)")
            return 1
    print(f"OK: {len(goals)} goal file(s) compiled clean (StoryCompiler --check-only)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
