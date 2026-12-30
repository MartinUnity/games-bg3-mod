#!/usr/bin/env bash
# Pack the mod workspace (mods/<name>/) into a .pak and install it into the game's
# Mods directory (the profile under the Proton prefix). This is the known-good route:
# the game's mod manager only lists .pak mods (docs/lua-modding.md sec.2/4).
#
#   tools/pack_mod.sh                 pack into /tmp and list contents (default)
#   tools/pack_mod.sh --install       pack + copy into .../Baldur's Gate 3/Mods/
#   tools/pack_mod.sh --remove        delete the installed .pak(s)
#   tools/pack_mod.sh --variant core|extended|dev
#                                     merge the generated per-variant stats override
#                                     tree (tools/build_variant_stats.py) into the
#                                     pak; extended packs as <folder>-Extended.pak
#                                     (same mod UUID - players swap one file for the
#                                     other, plan D3). dev = local experiments pak
#                                     (Extended + dev-flagged blocks, same UUID,
#                                     never released). Without --variant the build is
#                                     unchanged (workspace only, no repo-layer stats).
#   tools/pack_mod.sh --audit-strict   fail before packing on audit findings
#                                     (or set AUDIT_STRICT=1; findings warn by default;
#                                     a missing vanilla extract is always an error)
#   tools/pack_mod.sh --allow-unlisted allow missing flag rows for review evidence
#                                     only (or set ALLOW_UNLISTED=1); invalid,
#                                     uncurated, or stale manifest state still fails.
#                                     Variant builds otherwise run the read-only
#                                     variant_review.py check before packing.
#
# Notes (verified 2026-10-31 with the native Divine build, tools/divine.sh):
# - The workspace root (containing Mods/<Folder>/...) is the package root; do NOT add
#   a second meta.lsx at the very root (vanilla paks have meta only under Mods/<Folder>/).
# - meta.lsx must use the vanilla serialization (e.g. Type as type="int32" value="1").
# - Divine silently produces an EMPTY pak when the source path contains spaces: always
#   stage the tree into a space-free temp dir first (done below).
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
DIVINE="$REPO/tools/divine.sh"
mode=pack
variant=""
out_dir=""
workspace_arg=""
audit_strict="${AUDIT_STRICT:-0}"
allow_unlisted="${ALLOW_UNLISTED:-0}"
while [ $# -gt 0 ]; do
  case "$1" in
    --install)    mode=install ;;
    --remove)     mode=remove ;;
    --variant)    shift; variant="${1:-}" ;;
    --variant=*)  variant="${1#--variant=}" ;;
    --out)        shift; out_dir="${1:-}" ;;
    --out=*)      out_dir="${1#--out=}" ;;
    --audit-strict) audit_strict=1 ;;
    --allow-unlisted) allow_unlisted=1 ;;
    -*) echo "usage: $0 [workspace] [--install|--remove] [--variant core|extended|dev] [--audit-strict] [--allow-unlisted]" >&2; exit 2 ;;
    *) if [ -z "$workspace_arg" ]; then workspace_arg="$1"; else echo "usage: $0 [workspace] [--install|--remove] [--variant core|extended|dev] [--audit-strict] [--allow-unlisted]" >&2; exit 2; fi ;;
  esac
  shift
done
case "$variant" in ""|core|extended|dev) ;; *) echo "error: --variant must be core|extended|dev" >&2; exit 2 ;; esac
case "$audit_strict" in 0|1) ;; *) echo "error: AUDIT_STRICT must be 0 or 1" >&2; exit 2 ;; esac
case "$allow_unlisted" in 0|1) ;; *) echo "error: ALLOW_UNLISTED must be 0 or 1" >&2; exit 2 ;; esac
[ -n "$variant" ] && [ "$mode" = remove ] && { echo "error: --variant is not valid with --remove" >&2; exit 2; }

WORKSPACE="${workspace_arg:-mods/chaos-reinforcements}"
case "$WORKSPACE" in /*) ;; *) WORKSPACE="$REPO/$WORKSPACE" ;; esac

[ -x "$DIVINE" ] || { echo "error: $DIVINE missing/executable" >&2; exit 1; }
[ -d "$WORKSPACE/Mods" ] || { echo "error: no Mods/ dir in $WORKSPACE" >&2; exit 1; }

folder="$(find "$WORKSPACE/Mods" -mindepth 1 -maxdepth 1 -type d -printf '%f\n' | head -1)"
[ -f "$WORKSPACE/Mods/$folder/meta.lsx" ] || { echo "error: $WORKSPACE/Mods/$folder/meta.lsx missing" >&2; exit 1; }

GAME_MODS="/home/martin/.local/share/Steam/steamapps/compatdata/1086940/pfx/drive_c/users/steamuser/AppData/Local/Larian Studios/Baldur's Gate 3/Mods"
pakname="$folder.pak"
[ "$variant" = "extended" ] && pakname="$folder-Extended.pak"
[ "$variant" = "dev" ] && pakname="$folder-Dev.pak"
PAK="$GAME_MODS/$pakname"

if [ "$mode" = remove ]; then
  found=0
  for p in "$GAME_MODS/$folder.pak" "$GAME_MODS/$folder-Extended.pak" "$GAME_MODS/$folder-Dev.pak"; do
    if [ -f "$p" ]; then rm "$p" && echo "removed: $p"; found=1; fi
  done
  [ "$found" = 0 ] && echo "not installed: $GAME_MODS/$folder.pak (nor -Extended/-Dev)"
  exit 0
fi

# Variant stats must be curated and fresh before any staging or Divine work.
# The explicit opt-out covers only missing decisions for review evidence; the
# generator still rejects invalid, uncurated, duplicate, and stale manifest state.
gen_args=()
if [ -n "$variant" ]; then
    check_cmd=(python3 "$REPO/tools/variant_review.py" check)
    if [ "$allow_unlisted" = 1 ]; then
        check_cmd+=(--allow-unlisted)
        gen_args+=(--allow-unlisted)
    fi
    if ! "${check_cmd[@]}"; then
        echo "error: curation gate failed; pak was not created (run incremental, curate, collect --strict)" >&2
        exit 1
    fi
fi

mkdir -p /tmp/opencode
stage="$(mktemp -d /tmp/opencode/pakbuild.XXXX)"
cp -r "$WORKSPACE/Mods" "$stage/"
# mods can also ship game data (e.g. Public/<Module>/Stats/... for custom stat entries)
# and localization (top-level Localization/English/*.loca, built from the .xml source
# via tools/divine.sh -a convert-loca - proven route: third-party paks on this install
# ship exactly that layout)
if [ -d "$WORKSPACE/Public" ]; then
    cp -r "$WORKSPACE/Public" "$stage/"
fi
if [ -d "$WORKSPACE/Localization" ]; then
    cp -r "$WORKSPACE/Localization" "$stage/"
fi
# variant stats override tree (plan Phase 3 / V5): generated from the curation
# manifest by tools/build_variant_stats.py (v2). Stats in a mod pak must live
# under the mod's OWN module folder — layer-pathed Public/<Layer>/... trees are
# ignored by the game (v4.0/v4.0.1 Extended loaded but applied no stats, GOTCHAS
# §11) — so the generator emits Public/<Module>/Stats/Generated/... with
# vanilla file names, merged across layers with layer precedence.
if [ -n "$variant" ]; then
    gen="$(mktemp -d /tmp/opencode/pakgen.XXXX)"
    python3 "$REPO/tools/build_variant_stats.py" "$variant" --out "$gen" "${gen_args[@]}"
    if [ -d "$gen/Public" ]; then
        mkdir -p "$stage/Public"
        cp -r "$gen/Public/." "$stage/Public/"
    fi
    rm -rf "$gen"
    # v4.4: per-variant runtime marker. The workspace ships Shared/ChaosVariant.lua with
    # the legacy default ("dev"); the STAGED copy is overwritten so each packed variant
    # carries its own CHAOS_VARIANT for Lua-side variant gates (nemesis is dev-only;
    # docs/dual-release-plan.md §8). The workspace file is never touched.
    stamp="$stage/Mods/$folder/ScriptExtender/Lua/Shared/ChaosVariant.lua"
    if [ -f "$stamp" ]; then
        printf -- '-- stamped by tools/pack_mod.sh --variant %s - workspace master: mods/chaos-reinforcements/.../Shared/ChaosVariant.lua\nCHAOS_VARIANT = "%s"\n' \
            "$variant" "$variant" > "$stamp"
        echo "variant stamp: CHAOS_VARIANT=$variant"
    else
        echo "error: variant stamp target missing: $stamp" >&2
        rm -rf "$stage"; exit 1
    fi
fi
# ⚠️ RootTemplates register from BINARY .lsf only (vanilla ships _merged.lsf;
# ManyMoreMonsters/EncountersOverhaul/extra_enemies_honour all ship .lsf - our
# lsx-only pak registered ZERO templates: every CHAOST CreateAtObject failed,
# 2026-11-01). Regenerate .lsf from the .lsx masters at build time so they can
# never go stale; both files ride along in the pak (EO precedent, works).
# v4.5 (OBS036 tag minting): Tags resources are binary .lsf too (vanilla ships
# Public/<Layer>/Tags/<uuid>.lsf; an lsx-only Tags dir would register ZERO tag
# names, so runtime SetTag/IsTagged would keep refusing our minted name) — the
# same never-ship-stale rule now covers */Tags/*.lsx masters as well.
if [ -d "$stage/Public" ]; then
    while IFS= read -r x; do
        "$DIVINE" -g bg3 -a convert-resource -i lsx -o lsf -s "$x" -d "${x%.lsx}.lsf" >/dev/null
    done < <(find "$stage/Public" \( -path "*/RootTemplates/*.lsx" -o -path "*/Tags/*.lsx" \) 2>/dev/null)
fi
# localization: build the shipped .loca from its .xml master at build time (same
# never-ship-stale rule as the RootTemplates .lsx -> .lsf step; divine infers the
# formats from the -s/-d extensions). The template DisplayName handles in
# ChaosTeams.lsx resolve through this file, so a stale .loca = "Unknown" mob names.
if [ -d "$stage/Localization" ]; then
    while IFS= read -r x; do
        "$DIVINE" -g bg3 -a convert-loca -s "$x" -d "${x%.xml}.loca" >/dev/null
    done < <(find "$stage/Localization" -name "*.xml" 2>/dev/null)
fi
# stats channel guard (obs #009, v3.89): equipment packs and treasure tables are categories
# keyed on their FILE NAME (Stats/Generated/Equipment.txt, .../TreasureTable.txt - vanilla
# ships one per layer, ManyMoreMonsters/FlareCommonerClass do the same in their paks). Files
# under Stats/Generated/Data/ are parsed for `new entry` blocks ONLY, so a `new equipment`
# block hiding there registers NOTHING and every consumer silently no-ops (our CHAOST spawns
# walked into battle bare-legged for five versions because of it).
if [ -d "$stage/Public" ]; then
    bad="$(grep -rlE '^[[:space:]]*new (equipment|treasuretable|treasurecategory|subtable)' \
            "$stage/Public" --include='*.txt' 2>/dev/null | grep '/Stats/Generated/Data/' || true)"
    if [ -n "$bad" ]; then
        echo "error: file-name-keyed stats blocks inside Stats/Generated/Data/ will NOT load:" >&2
        echo "$bad" >&2
        echo "  -> move them to Stats/Generated/Equipment.txt / TreasureTable.txt" >&2
        rm -rf "$stage"; exit 1
    fi
fi
# Content audit: compare the actual staged stats with current vanilla before
# Divine creates the pak.  Findings are non-blocking by default because the
# inherited layer files still contain legacy incomplete overrides; opt in to
# enforcement with --audit-strict or AUDIT_STRICT=1.
if [ -d "$stage/Public" ]; then
    audit_cmd=(python3 "$REPO/tools/audit_content.py" "$stage/Public"
               --label "${variant:-workspace}" --warnings-limit 20)
    [ "$audit_strict" = 1 ] && audit_cmd+=(--strict)
    if ! "${audit_cmd[@]}"; then
        echo "error: content audit failed; pak was not created (check BG3_VANILLA if the reference is missing)" >&2
        rm -rf "$stage"; exit 1
    fi
fi
expected="$(find "$stage" -type f | wc -l)"
"$DIVINE" -g bg3 -a create-package -s "$stage" -d "$stage/$pakname" >/dev/null
# guard: Divine can silently emit a header-only pak
if [ "$expected" != "$("$DIVINE" -g bg3 -a list-package -s "$stage/$pakname" | wc -l)" ]; then
  echo "error: pak entry count does not match source file count" >&2
  "$DIVINE" -g bg3 -a list-package -s "$stage/$pakname" >&2 || true
  rm -rf "$stage"; exit 1
fi

echo "packed: $pakname ($(stat -c%s "$stage/$pakname") bytes)"
"$DIVINE" -g bg3 -a list-package -s "$stage/$pakname"

if [ -n "$out_dir" ]; then
  mkdir -p "$out_dir"
  cp "$stage/$pakname" "$out_dir/"
  echo "copied: $out_dir/$pakname"
fi

if [ "$mode" = install ]; then
  cp "$stage/$pakname" "$PAK"
  echo "installed: $PAK"
  echo "next: start game -> Mods screen -> enable '$folder' (first run with the new DWrite.dll lets the SE auto-updater fetch v33)"
fi
rm -rf "$stage"
