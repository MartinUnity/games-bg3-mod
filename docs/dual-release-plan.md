# Dual-release plan — pak packaging & game-change split

Living document (2026-12-26). Owner review pending — nothing here is approved yet.
Check items off as we validate/implement; edit freely, git history keeps the old versions.

## 1. Why

- Players exist who want **vanilla progression** (max level 12, original XP curve,
  default rests/carry weight) but still want the chaos content.
- Today the release is one pak (QA bundle) that depends on an **undocumented**
  prerequisite (UtutsCoreLibrary) and coexists with a `Data/Public` clone whose
  custom gear is **two-way bridged** into the pak (stats in Data/Public ↔ minted
  templates in the pak, 75 item families, verified both directions).
- Owner direction: one mod, **two pak variants** players pick between; items/templates
  may live in the pak; direct game-behavior changes must be separable.

## 2. Current state (verified 2026-12-26, evidence in git history / files)

- Pak workspace `mods/chaos-reinforcements/`: own stats (`CHAOST_*` 178 entries,
  `CHAOS_*` statuses/spells/config), own root templates (`ChaosTeams`, `ChaosDressed`,
  `ChaosItems`), equipment packs referencing **vanilla** items only, own loca, 17 Lua files.
- **UCL dependency**: all 34 distinct progression UUIDs used in `CHAOS_Teams.txt`
  are UtutsCoreLibrary tables (11 class tables, 13 subclasses, 5 ASIs, 4 styles,
  ActionSurge). `meta.lsx` declares an **empty** Dependencies node;
  `install/README.md` does not mention UCL. Monk builds ride UCL's
  FourElementsThief (UCL has no monk table).
- **Gear bridge**: 75 custom item stats entries live only in Data/Public
  (`Shared/.../Armor.txt`, `Weapon.txt`); their minted `CHAOI_*` root templates live
  only in the pak; each side references the other (75/75 both directions).
  Data/Public treasure tables loot these items. Pak Lua never instantiates `CHAOI_*`
  templates (grep of all 75 MapKeys: empty) → inert orphans for pak-only players.
- **ChaosDressed** templates wrap **vanilla** stats entries (Human_Commoner etc.,
  confirmed present at baseline `ffdc1a0`) → safe pak-only.
- **Data/Public custom content** (overview.md §5): old-school gear/passives/statuses
  (`TWN_*` sets etc.), reworked treasure tables, and value-edits to vanilla entries
  (balance/XP/loot). Data/Public references **no** pak entry names (precise grep: empty).
- Build pipeline `tools/pack_mod.sh`: stages workspace to a temp dir → converts
  RootTemplates `.lsx→.lsf` and loca `.xml→.loca` at build time → stats-channel guard
  (obs #009) → `create-package` → entry-count guard → optional install. Pak name and
  mod identity derive from the workspace `Mods/<folder>` name + `meta.lsx` UUID.

## 3. Decisions to make

### D1 — UCL: declare, lift, or replace? (decides the path)

Owner question: "can we include the UCL changes directly into our own mod?"
We use 34 UCL progression tables (class/subclass/style/ASI — no feats except
ActionSurge; unused: Archfey, Champion, EldritchBlaster1/2, dualwielder,
sharpshooter, defence style). Options:

- **A. Declare the dependency** (short-term recommendation): add UCL to
  `install/README.md` prerequisites + fill `meta.lsx` Dependencies so the mod
  manager warns/enforces load order. Zero content risk, standard practice.
- **B. Lift the 34 tables into our pak**: copy tables + their dependency closure
  (passives/statuses/spell lists/loca — closure not yet mapped, see V1), remint
  UUIDs (avoid collision when both mods installed), rewire `CHAOST_*` Progressions.
  Requires UCL license/permission check (V6). Full control, but we inherit
  tracking UCL updates.
- **C. Generate our own minimal progression tables** in `tools/gen_teams.py`
  (which already generates all `CHAOST_*` stats). Most work, cleanest IP and
  no external dependency at all.

### D2 — What counts as a "direct game change" (the pure/extended boundary)

Owner line: items/templates/additions may ship in both variants; changes to
existing game behavior ship only in **extended**. Owner examples: Prayer of
Healing level, changed XP approach, extra short rest, max level 50, carry weight,
pet/companion buffs. Candidate boundary (owner to confirm):

- **Extended-only**: value-edits to vanilla entries (spell levels, `XPData*` curves,
  `Data.txt` keys like rest points/carry weight, level cap, pet/companion buffs)
  — and possibly the **treasure-table reworks** (loot changes are gameplay-impacting;
  owner to rule).
- **Both variants**: all additions (new items, templates, passives, statuses,
  the entire chaos engine content).

⚠️ Baseline caveat: spot-checks against git ref `ffdc1a0` were inconclusive for
`Data.txt` (carry/rest values identical at baseline) and Prayer of Healing —
the true vanilla reference must be re-established (V3) before classifying.

### D3 — Dual-pak build mechanism (is it doable? Yes — assessment)

`pack_mod.sh` already stages into a temp dir before packing, so a **variant filter
step** fits naturally: a manifest (file + entry-level include/exclude lists) that
the build applies per variant. Extended-only content that today lives as value-edits
inside Data/Public layer files must be **extracted into pak override files**
(small stats files carrying just the changed entries — standard mod route) by a
generation tool. Both variants share the mod UUID/Folder so players swap paks like
updates (saves stay valid); distinct pak file names (e.g. `ChaosReinforcements.pak`
vs `ChaosReinforcements-Extended.pak`) — requires an output-name override in the
build script. Release process churns 2 paks per version.

Naming (owner picks; "pure" needs a better name): pure = *Core / Vanilla-friendly /
Balance-free*; extended = *Extended / Full / Plus*.

### D4 — Role of the Data/Public clone going forward

Proposal: it remains the **dev workspace** (live mount for development), but
releases become pak-only; players never clone it. Long-term option: migrate all
custom content into pak workspaces so the bridge ( §2 ) disappears — this also
resolves the gear-split constraint for the balance-mod split (backlog 2026-12-26).

## 4. Validation items (before/while implementing)

- [ ] **V1 — UCL closure map**: for the 34 used tables, enumerate referenced
  passives/statuses/spell lists; classify UCL-custom vs vanilla. (Table list done;
  closure pending.)
- [ ] **V2 — in-game: pak without UCL**: what actually breaks (mobs without class
  features? spawn failures? errors?). Needs a test profile / load-order experiment.
- [ ] **V3 — true vanilla reference + full classification diff**: re-extract stats
  from the vanilla paks (old unpack path `~/Documents/mods/bg3-new/bg3-vanilla-data`
  is gone; `ffdc1a0` spot-checks inconclusive), then diff every layer file and
  produce the classified inventory behind D2 (owner list + treasure-table ruling).
- [ ] **V4 — prototype dual build**: manifest + filter in `pack_mod.sh`; build both
  paks; `list-package` diff shows only intended differences.
- [ ] **V5 — in-game test both variants** on disposable saves (pure: vanilla
  progression intact, chaos content present; extended: current behavior).
- [ ] **V6 — UCL permission/license** (only if D1-B): check UtutsCoreLibrary's
  license page / ask Ututs before lifting content.

## 5. Proposed phases

- [ ] **Phase 0** — V1–V3 (no build changes; produces the facts D1/D2 need).
- [ ] **Phase 1** — D1 decision + quick win regardless: declare UCL in
  `install/README.md` + `meta.lsx` (removes the undocumented-dependency risk now).
- [ ] **Phase 2** — D2/D3: classified inventory (from V3) + variant manifest design.
- [ ] **Phase 3** — pipeline: variant support in `pack_mod.sh` + extraction tooling
  for extended-only entries; build both paks (V4).
- [ ] **Phase 4** — in-game validation (V2, V5) + release docs (install/README
  dual-variant instructions) + release process churning 2 paks per version.

## 6. Open questions

- Variant names (D3).
- Treasure-table reworks: pure or extended? (D2)
- Does the extended variant also carry the old-school custom gear additions, or do
  those stay Data/Public-only until D4 migration? (Owner #2 suggests items may go
  in the pak — confirm scope.)
- Keep both paks on the same mod UUID (swap-like-updates) vs separate UUIDs
  (side-by-side installable)? Same UUID recommended; confirm save-compat behavior
  in V5.
