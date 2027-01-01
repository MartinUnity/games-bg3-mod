-- XP TIER (2026-01-01, obs044 feature build; owner request via the beta tester:
-- 3-tier kill-XP control for the mobs the chaos engine spawns).
--
-- Tiers (Tune.lua knob "xp", shout Shout_CHAOS_TuneXP, console !chaos_tune xp):
--   1 Full    - 100%, the current behavior (default)
--   2 Quarter - 25% of EACH mob's own current rate, floor-rounded (owner
--               decisions 2026-01-01: true per-mob 25% + floor). CHAOST entries
--               (Miniboss-native) swap to CHAOS_XP_QUARTER = floor(1/4 Miniboss);
--               vanilla entries swap to the quarter node of THEIR native
--               category (XP_QUARTER_MAP below) - measured coverage of all 470
--               CreatureDB stats: Combatant 391, Pack 35, Civilian 23, Elite 14,
--               Zero 6, Miniboss 1, all mapped.
--   3 None    - 0%, battles + loot only, for purists (vanilla Zero GUID)
--
-- Mechanism (PROVEN in-game, obs044 rounds 1-3, docs/GOTCHAS.md §23): kill XP =
-- ExperienceRewards[XPReward GUID][victim level], and the reward is SNAPSHOTTED
-- AT SPAWN (post-spawn swaps do not change the award; pre-spawn swaps do). The
-- snapshot copy is ASYNC (round 3: an immediate restore after CreateAtObject
-- paid the ORIGINAL rate), so swap windows must stay open briefly after the
-- spawn call - XP_WINDOW_MS below.
--
-- Two coverage routes (owner decision 2026-01-01: FULL coverage - every spawn
-- type, including wildlife ambushes and monster reinforcements):
--   1. CHAOST_* stats (the team/nemesis templates - all 178 ship the vanilla
--      Miniboss GUID in CHAOS_Teams.txt): ONE session-wide swap of every
--      CHAOST_ Character entry to the tier GUID (XPApplyChaosEntries), re-applied
--      on every load (Common.lua RunLoadWork) and on every tier change
--      (XPOnTierChanged from the Tune.lua hooks). Covers every spawn route that
--      ever creates a CHAOST_ template, including routes this file does not wrap.
--   2. Vanilla-template spawns at the two gameplay spawn sites (Chaos.lua
--      spawnCreature, Wild.lua spawnWildMob): a refcounted swap WINDOW on the
--      entry's own stats entry (CreatureDB `stat` field) around CreateAtObject -
--      swap to the quarter node of the entry's native category (None: Zero),
--      spawn, delayed restore (XPSpawnWrapped).
--
-- ⚠️ Blast radius (accepted, documented for the owner): during a ~2 s window the
-- stats entry is swapped GLOBALLY - a same-type ENGINE spawn inside the window
-- snapshots the tier rate once. Rare and harmless; living mobs are unaffected
-- (their reward was snapshotted at their own spawn).
-- ⚠️ Live mobs keep the rate they spawned with when the tier changes (spawn-time
--   snapshot) - release notes must say so.
-- Quest/exploration XP is never touched (only the kill-reward table is swapped);
-- vanilla campaign mobs keep their native rates outside the windows.
--
-- Sim harnesses load Chaos.lua/Wild.lua/Common.lua WITHOUT this file, so every
-- call site guards with type(XP...): the feature degrades to native rates, never
-- to an error. Never == nil an SE object: type()/truthiness only (GOTCHAS).
--
-- ⚠️ difficultyTier() is STICKY per save (Common.lua cachedTier), so the
--   per-difficulty knob index cannot drift mid-session EXCEPT via a
--   console-forced tier: after a forced tier change, re-step the xp knob (or
--   reload) to re-apply the CHAOST swap. The spawn windows always read the
--   tier fresh, so wild/reinforcement spawns are never stale.

local XP_TIER_GUIDS = {
    [1] = "206b753f-bc3b-46af-98b9-0c711d98c678",   -- Full: vanilla Miniboss = the CHAOST pak default
    [2] = "7a45e11f-7a43-4d45-bdfc-d2c0529916a3",   -- Quarter (CHAOST session swap): CHAOS_XP_QUARTER = floor(1/4 Miniboss) = exactly 25% of the CHAOST native rate
    [3] = "40806669-8c6b-4068-8bc4-07e4981bb020",   -- None: vanilla Zero (all columns 0)
}
local XP_TIER_LABELS = { [1] = "Full", [2] = "Quarter", [3] = "None" }

-- Quarter targets for VANILLA entries (owner decision 2026-01-01: true
-- 25%-of-current PER MOB, not one flat table). Key = the entry's native
-- XPReward category GUID (read live at window open), value = the quarter node
-- for THAT category (floor(1/4 x the category's own L1-12 columns), minted in
-- this pak's Levelmaps/ExperienceRewards.lsx). Civilian and Zero map to the
-- Zero GUID because floor(1/4) of their rates is 0 at every level. Categories
-- outside this map (vanilla patch drift, a leaked quarter GUID) REFUSE the
-- window - the spawn keeps its native rate rather than paying a wrong one.
-- Measured coverage of the 470 CreatureDB stats: Combatant 391, Pack 35,
-- Civilian 23, Elite 14, Zero 6, Miniboss 1 - all mapped.
local XP_QUARTER_MAP = {
    ["810b5510-6748-4c8e-bef0-d990880ed1dd"] = "829816ca-71e1-426e-86e8-c51a3f34ff22",   -- Combatant -> CHAOS_XP_QUARTER_COMBATANT
    ["c1d87aaa-7548-44da-b9dd-d17b027a3885"] = "537270e4-3ec4-49b6-ad92-20fa5f425a97",   -- Pack       -> CHAOS_XP_QUARTER_PACK
    ["4ee02692-eb98-43a6-803f-2da645364568"] = "b2838b0c-95aa-44a2-b29a-542b37416887",   -- Elite      -> CHAOS_XP_QUARTER_ELITE
    ["206b753f-bc3b-46af-98b9-0c711d98c678"] = "7a45e11f-7a43-4d45-bdfc-d2c0529916a3",   -- Miniboss   -> CHAOS_XP_QUARTER
    ["c83d6caa-c5c3-4356-b55c-8d634535976c"] = "40806669-8c6b-4068-8bc4-07e4981bb020",   -- Civilian  -> Zero (floor(1/4 x 1) = 0)
    ["40806669-8c6b-4068-8bc4-07e4981bb020"] = "40806669-8c6b-4068-8bc4-07e4981bb020",   -- Zero       -> Zero
}

-- Round 3 proved the snapshot copy is async (0 ms restore paid the original
-- rate); round 2 proved an 8 s window pays the swapped rate. 2000 ms is the
-- conservative middle: long enough for the async copy, short enough that the
-- global-swap blast radius stays negligible. The in-game verification run
-- confirms the Quarter tier actually pays quarter rates.
local XP_WINDOW_MS = 2000

-- open swap windows: statName -> { orig = <original GUID>, count = <open spawns> }
local XP_WINDOWS = {}

-- the effective tier index (1..3); defaults to Full when Tune.lua is absent
-- (sim harnesses) or the reader misbehaves - Full is the safe native behavior.
local function xpTierIndex()
    if type(TuneXPTier) == "function" then
        local ok, idx = pcall(TuneXPTier)
        if ok and type(idx) == "number" and XP_TIER_GUIDS[idx] then return idx end
    end
    return 1
end

-- read one stats entry's current XPReward GUID (nil when unreadable)
local function xpReadXPReward(statName)
    local okG, entry = pcall(Ext.Stats.Get, statName)
    if not okG or type(entry) == "nil" then return nil end
    local okR, cur = pcall(function () return entry.XPReward end)
    return (okR and type(cur) == "string") and cur or nil
end

-- write one stats entry's XPReward + Sync (pattern proven by XPProbe.lua)
local function xpWriteXPReward(statName, targetGuid)
    local okG, entry = pcall(Ext.Stats.Get, statName)
    if not okG or type(entry) == "nil" then return false end
    local okW = pcall(function ()
        entry.XPReward = targetGuid
        entry:Sync()
    end)
    return okW
end

-- swap one stats entry's XPReward. Returns writeOk, originalGuid. REFUSES the
-- swap when the current value is unreadable - an unrestorable swap would leave
-- a vanilla entry permanently bent, which is worse than a mob paying its
-- native rate.
local function xpSwap(statName, targetGuid)
    local original = xpReadXPReward(statName)
    if not original then return false, nil end
    if original == targetGuid then return true, original end   -- already there
    return xpWriteXPReward(statName, targetGuid), original
end

-- route 1: swap every CHAOST_ Character entry to the tier GUID. Called from
-- Common.lua RunLoadWork ("load") and from XPOnTierChanged ("tier-change").
function XPApplyChaosEntries(origin)
    local tier = xpTierIndex()
    local guid = XP_TIER_GUIDS[tier]
    local okL, names = pcall(Ext.Stats.GetStats, "Character")
    if not okL or type(names) ~= "table" then
        log("xptier:", origin, "- Ext.Stats.GetStats failed - CHAOST session swap skipped")
        return
    end
    local swapped, already, failed = 0, 0, 0
    for _, name in ipairs(names) do
        if type(name) == "string" and name:find("^CHAOST_") then
            local ok, orig = xpSwap(name, guid)
            if not ok then
                failed = failed + 1
            elseif orig == guid then
                already = already + 1
            else
                swapped = swapped + 1
            end
        end
    end
    log("xptier:", origin, "- tier", tier, "(" .. (XP_TIER_LABELS[tier] or "?") .. ")",
        "- CHAOST entries: swapped", swapped, "| already", already, "| failed", failed)
end

-- arm the one-shot close timer for ONE open. The closure captures the window
-- TABLE and no-ops when the table is no longer the live window (force-close +
-- reopen) - the refcount plus that identity check is the correctness mechanism,
-- NOT a generation counter (a gen guard would strand counts and leave an entry
-- swapped forever). Returns true when the timer was armed; on arm failure the
-- open is undone immediately (decrement, restore at zero) so an entry is never
-- left swapped without a close path.
local function xpArmClose(statName, win)
    local okT = pcall(Ext.Timer.WaitForRealtime, XP_WINDOW_MS, function ()
        if XP_WINDOWS[statName] ~= win then return end   -- stale: force-closed or reopened
        win.count = win.count - 1
        if win.count <= 0 then
            XP_WINDOWS[statName] = nil
            local okR = xpSwap(statName, win.orig)
            log("xptier: window closed on", statName, "- restored", win.orig,
                okR and "ok" or "FAILED")
        end
    end)
    if not okT and XP_WINDOWS[statName] == win then
        win.count = win.count - 1
        if win.count <= 0 then
            XP_WINDOWS[statName] = nil
            xpSwap(statName, win.orig)
        end
        log("xptier: timer arm FAILED on", statName, "- window closed immediately")
    end
    return okT
end

-- open a swap window on one stats entry (route 2). Refcounted: overlapping
-- spawns of the same entry share ONE swap; each open arms its own close timer.
-- The Quarter target is picked from the entry's OWN native category
-- (XP_QUARTER_MAP) so every mob pays floor(25% of its current rate); None
-- swaps to the vanilla Zero GUID. Unknown categories and unreadable entries
-- REFUSE the window (native rate, logged) - never a wrong-rate swap.
local function xpWindowOpen(statName)
    local win = XP_WINDOWS[statName]
    if win then
        win.count = win.count + 1
        xpArmClose(statName, win)   -- arm failure undoes the increment inside
        return true
    end
    local tier = xpTierIndex()
    if tier == 1 then return true end   -- Full: no window (defensive; callers check)
    local orig = xpReadXPReward(statName)
    if not orig then
        log("xptier: window open REFUSED for", statName,
            "(entry unreadable) - the spawn keeps its native rate")
        return false
    end
    local target = (tier == 3) and XP_TIER_GUIDS[3] or XP_QUARTER_MAP[orig]
    if not target then
        log("xptier: window open REFUSED for", statName, "- native category", orig,
            "has no quarter node; the spawn keeps its native rate")
        return false
    end
    if orig == target then return true end   -- already pays the tier rate (e.g. Zero-native): no swap needed
    if not xpWriteXPReward(statName, target) then
        log("xptier: window open FAILED for", statName, "- the spawn keeps its native rate")
        return false
    end
    win = { orig = orig, count = 1 }
    XP_WINDOWS[statName] = win
    return xpArmClose(statName, win)   -- false = arm failed -> closed + restored inside
end

-- restore every open window to its original GUID and clear the table. Called
-- on LevelGameplayStarted (a level transition strands any in-flight window)
-- and on tier changes (windows must not outlive the tier that opened them).
function XPForceCloseAll(origin)
    local n = 0
    for statName, win in pairs(XP_WINDOWS) do
        XP_WINDOWS[statName] = nil   -- clear FIRST: stale timers no-op on the identity check
        local ok = xpSwap(statName, win.orig)
        n = n + 1
        if not ok then
            log("xptier:", origin, "- force-close restore FAILED for", statName,
                "(expected", win.orig .. ")")
        end
    end
    if n > 0 then
        log("xptier:", origin, "- force-closed", n, "open XP window(s)")
    end
end

-- tier-change hook (Tune.lua stepKnob / resetTune / !chaos_tune, guarded there):
-- close any open windows, then re-apply the CHAOST session swap at the new tier.
function XPOnTierChanged(origin)
    XPForceCloseAll(origin)
    XPApplyChaosEntries(origin)
end

-- route 2 entry point: drop-in replacement for
--   Osi.CreateAtObject(entry.id, anchor, 1, 0, "", 1)
-- at the two gameplay spawn sites. Skips the window (plain spawn) when:
--   - the tier is Full (native rates are the Full rates),
--   - the template id contains "CHAOST_" (covered by the session swap),
--   - the entry carries no `stat` field (template without its own Stats attr;
--     inline console entries like Chaos.lua's Wolf spawn) - native rate.
-- A refused swap (unreadable entry) also falls back to the plain spawn.
-- CreateAtObject may throw - the call sites wrap it in pcall as before, and the
-- close timer was armed BEFORE the spawn call, so a throw still gets restored.
function XPSpawnWrapped(entry, anchor)
    local stat = nil
    if xpTierIndex() ~= 1 and type(entry) == "table" then
        local id = tostring(entry.id or "")
        if not id:find("CHAOST_", 1, true) and type(entry.stat) == "string"
            and entry.stat ~= "" then
            stat = entry.stat
        end
    end
    if stat then xpWindowOpen(stat) end   -- false -> no window -> native rate (logged)
    return Osi.CreateAtObject(entry.id, anchor, 1, 0, "", 1)
end

-- a level transition strands in-flight windows (the spawn that opened them is
-- long done); close them at the first moment the new level is up. WaitForRealtime
-- timers survive level changes (obs044-2), so the identity check above is what
-- keeps a stranded timer from touching a later window.
pcall(function ()
    Ext.Osiris.RegisterListener("LevelGameplayStarted", 2, "after", function ()
        XPForceCloseAll("LevelGameplayStarted")
    end)
end)
