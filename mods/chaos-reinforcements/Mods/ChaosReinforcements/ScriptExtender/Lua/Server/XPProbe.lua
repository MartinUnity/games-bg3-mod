-- XP-REWARD PROBE (2026-12-31, owner-approved probe-first for the beta tester's
-- XP-tier request; feasibility research: docs/GOTCHAS.md §23 + obs044 addendum,
-- plan + runbook: docs/backlog.md "XP tier knob" entry, obs 044 in
-- docs/disposable-text/observations_playing.md).
--
-- Question: can we scale the kill XP OUR spawns grant, via the victim's
-- Character-stat `XPReward` Guid -> region `ExperienceRewards`
-- (Public/<Module>/Levelmaps/ExperienceRewards.lsx, flat per-level columns)?
--
-- ROUND 1 RESULTS (obs044, log 044-limit-xp-options.log) — mechanism CONFIRMED:
--   kill XP = ExperienceRewards[GUID][victim level]; L1 victim paid +20
--   (Miniboss Level1), L6 victim paid +230 (SharedDev extended Miniboss
--   Level6=230 — the EFFECTIVE table has L1-12 columns). Award = full amount
--   to EACH party member. BUT post-spawn entry swaps did NOT change the award
--   (read-backs proved Zero/custom GUIDs landed; kills paid Miniboss rates) =>
--   the reward is SNAPSHOTTED AT SPAWN (entity stats copied at creation).
--
-- ROUND 2 (this build): swap BEFORE CreateAtObject.
--   `run <reward> [rung] pre`  — pre-spawn swap on the deterministic CHAOST
--                                  entry CHAOST_fighter_brute_L<rung>, then
--                                  spawn, verify via GetStatString, kill,
--                                  measure, restore. Decisive P1b/P2 retest.
--   `run <reward> [rung] post` — round-1 behavior (swap after spawn), kept for
--                                  A/B comparison. DEFAULT when mode omitted.
--   `van <reward> [fast]`       — pre-spawn swap on the VANILLA Boar entry;
--                                  fast = restore IMMEDIATELY after
--                                  CreateAtObject (round-3 window-width test)
--                                  (Pack GUID) around a BOAR_A spawn:
--                                  full-coverage route test (swap -> spawn ->
--                                  restore window on shared vanilla entries).
--
-- Server-VM console command: !chaos_xpprobe <sub> (registered here, like
-- !chaos_scaleprobe). Gated by the code-only PROBES_ENABLED global in
-- Common.lua (OFF in released paks; this branch ships it ON for the probe
-- session - release prep MUST flip it back).
-- Memory-only: no registry writes, no mod variables, no save impact. Probe mobs
-- are NEUTRAL (SetCanFight 0), untagged, unregistered _Temporary spawns at the
-- host (fleetest/scaleprobe primitive class); vanilla actors are never touched
-- except the ~seconds-long entry swap window itself.
--
-- ⚠️ The swap writes the stats entry GLOBALLY for the run window: any other
-- living mob sharing that entry pays the probe rate too, and (pre mode) any
-- same-type spawn inside the window snapshots the probe rate. Run OUT OF
-- COMBAT with no active spawned teams. The original Guid is always restored
-- (read-back logged); a 30 s watchdog force-clears a stuck run (level change
-- kills timers) and attempts the restore.
--
-- Subcommands:
--   status                        read-only: host level, party XP fields,
--                                 reference entry XPReward, busy/probes state
--   run <reward> [rung] [pre|post] A/B kill measurement (rung integer 1..12,
--                                 default 1; mode default post):
--                                 reward = miniboss | zero | boss | combatant | custom
--   van <reward>                  vanilla-template measurement (BOAR_A, stats
--                                 entry "Boar", pre-spawn swap)
--   help                          subcommand list
--
-- Every run: spawns a neutral probe mob at the host, 1-HP setup, hands-free
-- auto-kill, polls every DB_Players member's entity.Experience.TotalExperience
-- at kill+0.5s/+2s/+5s, then RESTORES the original Guid and deletes the corpse.
-- All steps logged.
--
-- Read/write patterns lifted from proven code: fleetest spawn/1-HP/auto-kill
-- (Nemesis.lua), entity.Experience fields (GOTCHAS §8, obs #018-2), factGuids
-- DB_Players (Common.lua), GetStatString/GetLevel (ScaleProbe proven-query
-- list), Ext.Stats Get/write/Sync (SE vendor doc "Stats"). Never == nil an SE
-- object: type()/truthiness only (GOTCHAS landmine).

local XP_REWARD_GUIDS = {
    miniboss  = "206b753f-bc3b-46af-98b9-0c711d98c678",   -- vanilla Miniboss (our CHAOST default)
    zero      = "40806669-8c6b-4068-8bc4-07e4981bb020",   -- vanilla Zero (all columns 0)
    boss      = "484393d9-eb7b-4b3b-b69b-5fdbfa940403",   -- vanilla Boss
    combatant = "810b5510-6748-4c8e-bef0-d990880ed1dd",   -- vanilla Combatant (_Base default)
    custom    = "563ec299-8489-4373-bc00-a055975c6bc8",   -- CHAOS_XP_PROBE node shipped in this pak
}
local XP_PROBE_BUILD = "fighter_brute"
local XP_VAN_TEMPLATE = "BOAR_A_b9186958-8507-4076-ade5-0a3b43763997"  -- ScaleProbe's boar
local XP_VAN_STAT = "Boar"                                             -- BOAR_A's Stats attribute (vanilla Shared.lsx)
local XP_VAN_ORIGINAL = "c1d87aaa-7548-44da-b9dd-d17b027a3885"         -- Pack = Boar entry's vanilla XPReward
local XP_SETTLE_MS = 1000                    -- fresh actors read HP=-1 until settled (obs #018)
local XP_KILL_MS = 1500                      -- auto-kill delay after the settle/swap step
local XP_POLL_MS = { 500, 2000, 5000 }       -- XP read-backs relative to the kill
local XP_RESTORE_MS = 8000                   -- restore + corpse cleanup relative to the kill
local XP_WATCHDOG_MS = 30000                 -- force-clear a stuck run (timers die on level change)

local xpBusy = false
local xpPending = nil   -- { stat=..., guid=... } original captured, restore pending
local xpGen = 0         -- run generation: invalidates stale timers from earlier
                        -- runs (obs044-2: a previous run's 30 s watchdog fired
                        -- during the next run and crossed the restore chain —
                        -- same pattern as Nemesis.lua fleePoll's generation
                        -- counter; EVERY run timer must check its gen)

local function xpSafe(v)   -- safe tostring
    local ok, t = pcall(tostring, v)
    return ok and t or ("<" .. type(v) .. ">")
end

-- one numeric field off a component, fully guarded (missing component/field
-- must never throw out of the snapshot)
local function xpField(ent, comp, fld)
    local ok, v = pcall(function ()
        local c = ent[comp]
        if type(c) == "nil" then return nil end
        return c[fld]
    end)
    return (ok and type(v) == "number") and v or nil
end

-- party XP snapshot: array of { guid, total, cur, next } (fields nil when unreadable)
local function xpSnap()
    local out = {}
    for _, g in ipairs(factGuids("DB_Players", 1)) do
        local rec = { guid = g }
        local okE, ent = pcall(Ext.Entity.Get, g)
        if okE and type(ent) ~= "nil" then
            rec.total = xpField(ent, "Experience", "TotalExperience")
            rec.cur   = xpField(ent, "Experience", "CurrentLevelExperience")
            rec.next  = xpField(ent, "Experience", "NextLevelExperience")
        end
        out[#out + 1] = rec
    end
    return out
end

local function xpDump(snap)
    local parts = {}
    for _, r in ipairs(snap) do
        parts[#parts + 1] = xpSafe(r.guid) .. "(total=" .. xpSafe(r.total)
            .. " cur=" .. xpSafe(r.cur) .. " next=" .. xpSafe(r.next) .. ")"
    end
    return (#parts > 0) and table.concat(parts, " | ") or "(no DB_Players rows)"
end

local function xpDelta(before, after)
    local bmap = {}
    for _, r in ipairs(before) do bmap[r.guid] = r end
    local parts = {}
    for _, r in ipairs(after) do
        local b = bmap[r.guid]
        local d = nil
        if b and type(b.total) == "number" and type(r.total) == "number" then
            d = r.total - b.total
        end
        parts[#parts + 1] = xpSafe(r.guid) .. ":" .. xpSafe(b and b.total)
            .. "->" .. xpSafe(r.total) .. "("
            .. (d and ((d >= 0 and "+" or "") .. tostring(d)) or "?") .. ")"
    end
    return (#parts > 0) and table.concat(parts, " | ") or "(no rows)"
end

-- candidate live-HP getters (obs #018-2 proves GetHitPoints resolves in-mod
-- and returns real HP ~1 s after CreateAtObject; before the settle it is -1)
local XP_HP_PROBES = { "GetHitpoints", "GetHitPoints", "GetHp", "GetHealth" }
local function xpReadHp(guid)
    for _, nm in ipairs(XP_HP_PROBES) do
        local fn = Osi[nm]
        if type(fn) ~= "nil" then
            local ok, res = pcall(fn, guid)
            if ok and tonumber(res) then return tonumber(res), nm end
        end
    end
    return nil, nil
end

-- swap one stats entry's XPReward; returns writeOk, originalGuid, readbackGuid
local function xpSwap(statName, targetGuid)
    local okG, entry = pcall(Ext.Stats.Get, statName)
    if not okG or type(entry) == "nil" then
        log("xpprobe: Ext.Stats.Get FAILED for", xpSafe(statName))
        return false, nil, nil
    end
    local okR, cur = pcall(function () return entry.XPReward end)
    local original = (okR and type(cur) == "string") and cur or nil
    log("xpprobe: XPReward before swap:", original or "UNREADABLE",
        "(entry " .. xpSafe(statName) .. ")")
    local okW, werr = pcall(function ()
        entry.XPReward = targetGuid
        entry:Sync()
    end)
    local okB, back = pcall(function () return Ext.Stats.Get(statName).XPReward end)
    local readback = (okB and type(back) == "string") and back or nil
    log("xpprobe: swap write ok=", xpSafe(okW),
        (not okW and werr) and ("err=" .. xpSafe(werr)) or "",
        "| read-back:", readback or "UNREADABLE", "| target:", targetGuid)
    return okW, original, readback
end

-- swap + capture the pending restore. fallbackGuid = known original when the
-- read is unreadable (CHAOST_ entries all ship Miniboss; Boar ships Pack).
local function xpArmSwap(statName, targetGuid, fallbackGuid)
    local okW, orig = xpSwap(statName, targetGuid)
    if okW then
        local original = orig or fallbackGuid
        if original then
            xpPending = { stat = statName, guid = original }
            if not orig then
                log("xpprobe: original unreadable - restore uses the known fallback", original)
            end
        else
            log("xpprobe: WARNING original unreadable and no fallback - no safe restore;",
                "check !chaos_xpprobe status and fix manually")
        end
    else
        log("xpprobe: swap failed - kill still measures the UNSWAPPED rate")
    end
    return okW
end

-- restore helper shared by the normal end-of-run path, spawn-failure path and
-- the watchdog
local function xpRestore(tag)
    if xpPending then
        local okW = xpSwap(xpPending.stat, xpPending.guid)
        log("xpprobe:", tag, "RESTORE", okW and "sent" or "FAILED",
            "- expected read-back:", xpPending.guid)
        xpPending = nil
    else
        log("xpprobe:", tag, "RESTORE skipped (no original captured)")
    end
end

-- shared measurement tail: 1-HP setup -> auto-kill -> XP polls -> restore ->
-- corpse cleanup. label = free-text run identifier for the COMPLETE line.
local function xpMeasureTail(host, mob, before, label, gen)
    local hp, hpSrc = xpReadHp(mob)
    if hp and hp > 1 then
        pcall(Osi.ApplyDamage, mob, hp - 1, "Bludgeoning", host)
        log("xpprobe: damaged to 1 HP (", hp, "->1 via", hpSrc or "?", ")")
    else
        log("xpprobe: HP not ready (", xpSafe(hp), ") - auto-kill uses 999999")
    end
    pcall(Ext.Timer.WaitForRealtime, XP_KILL_MS, function ()
        if gen ~= xpGen then return end   -- stale timer from an earlier run
        pcall(Osi.ApplyDamage, mob, 999999, "Bludgeoning", host)
        log("xpprobe: auto-kill sent (999999 bludgeoning)")
        for _, ms in ipairs(XP_POLL_MS) do
            local delay = ms   -- per-iteration capture for the closure
            pcall(Ext.Timer.WaitForRealtime, delay, function ()
                if gen ~= xpGen then return end   -- stale timer
                local okD, dead = pcall(Osi.IsDead, mob)
                log("xpprobe: @kill+", delay, "ms IsDead=",
                    (okD and xpSafe(dead) or "threw"),
                    "| XP delta:", xpDelta(before, xpSnap()))
            end)
        end
        pcall(Ext.Timer.WaitForRealtime, XP_RESTORE_MS, function ()
            if gen ~= xpGen then return end   -- stale timer
            xpRestore("end-of-run")
            local okX, xerr = pcall(Osi.RequestDeleteTemporary, mob)
            log("xpprobe: corpse cleanup ok=", xpSafe(okX),
                (not okX and xerr) and xpSafe(xerr) or "")
            xpBusy = false
            log("xpprobe: RUN COMPLETE -", label, "- read the XP delta lines above")
        end)
    end)
end

-- spawn + verify + measure. mode "pre": caller already swapped statNamePre
-- before CreateAtObject (round-2 decisive path); mode "post": swap after spawn
-- using the GetStatString read (round-1 behavior, A/B control).
local function xpSpawnAndMeasure(host, px, py, pz, templateId, statNamePre, target, mode, label, gen, fastRestore)
    local before = xpSnap()
    log("xpprobe: party XP before:", xpDump(before))
    local okC, mob = pcall(Osi.CreateAtObject, templateId, host, 1, 0, "", 1)
    if not okC or not mob or mob == "" then
        log("xpprobe: CreateAtObject FAILED -", xpSafe(mob))
        if mode == "pre" then xpRestore("spawn-failed") end
        xpBusy = false
        return
    end
    if mode == "pre" and fastRestore then
        -- round-3 test: restore IMMEDIATELY after CreateAtObject returns.
        -- If the kill still pays the swapped rate, the engine snapshots stats
        -- synchronously inside CreateAtObject and the feature can use tight
        -- swap->spawn->restore windows; if it pays the original rate, the copy
        -- is async and windows need a short delayed restore.
        xpRestore("fast-post-spawn")
    end
    pcall(Osi.AppearAtPosition, mob, px, py, pz, 0, "", "", 0)   -- on top of the host
    pcall(Osi.SetCanFight, mob, 0)   -- neutral: never fights back (fleetest pattern)
    -- watchdog: timers die on a level transition; never leave busy stuck
    pcall(Ext.Timer.WaitForRealtime, XP_WATCHDOG_MS, function ()
        if gen ~= xpGen then return end   -- stale watchdog from an earlier run
        if xpBusy then
            log("xpprobe: WATCHDOG - run timed out (level change?); force-clearing busy")
            xpRestore("watchdog")
            xpBusy = false
        end
    end)
    pcall(Ext.Timer.WaitForRealtime, XP_SETTLE_MS, function ()
        if gen ~= xpGen then return end   -- stale timer
        local okS, statName = pcall(Osi.GetStatString, mob)
        statName = (okS and type(statName) == "string" and statName ~= "") and statName or nil
        local okML, mlvl = pcall(Osi.GetLevel, mob)
        log("xpprobe: mob", xpSafe(mob), "| stats entry:", statName or "UNREADABLE",
            "| mob level:", (okML and xpSafe(mlvl) or "?"))
        if mode == "pre" then
            if statName and statNamePre and statName ~= statNamePre then
                log("xpprobe: WARNING pre-swapped entry", statNamePre,
                    "but the mob reports", statName, "- award may not follow the swap")
            else
                log("xpprobe: pre-swap verified - mob stats entry matches the swapped entry")
            end
        elseif statName then
            xpArmSwap(statName, target, nil)
        else
            log("xpprobe: no stats name - kill measures the UNSWAPPED rate")
        end
        xpMeasureTail(host, mob, before, label, gen)
    end)
end

-- shared run validation; returns host, px, py, pz or nil (already logged)
local function xpRunPreamble(rewardName, rungLabel)
    local target = XP_REWARD_GUIDS[rewardName]
    if not target then
        log("xpprobe: unknown reward '", xpSafe(rewardName),
            "' - try: miniboss zero boss combatant custom")
        return nil
    end
    if xpBusy then
        log("xpprobe: BUSY - a run is already in flight; wait for RUN COMPLETE")
        return nil
    end
    local host = Osi.GetHostCharacter and Osi.GetHostCharacter() or nil
    if not host or host == "" then log("xpprobe: no host character") return nil end
    local okP, px, py, pz = pcall(Osi.GetPosition, host)
    if not okP or type(px) ~= "number" then log("xpprobe: host position unreadable") return nil end
    local okL, hlvl = pcall(Osi.GetLevel, host)
    xpBusy = true
    log("xpprobe: RUN", rungLabel, "reward=", rewardName,
        "hostLevel=", (okL and xpSafe(hlvl) or "?"))
    log("xpprobe: WARNING stats entry swapped GLOBALLY for the run window - out of combat, no active teams")
    return target, host, px, py, pz
end

function XPProbeRun(rewardName, rungArg, mode)
    local rung = tonumber(rungArg) or 1
    if rung < 1 or rung > 12 or rung ~= math.floor(rung) then
        log("xpprobe: rung must be an integer 1..12, got", xpSafe(rungArg))
        return
    end
    mode = (mode == "pre") and "pre" or "post"
    local target, host, px, py, pz = xpRunPreamble(rewardName,
        "run " .. xpSafe(mode) .. " rung=" .. rung)
    if not target then return end
    local list = CHAOS_TEAMS and CHAOS_TEAMS[XP_PROBE_BUILD]
        and CHAOS_TEAMS[XP_PROBE_BUILD][rung]
    if not list or #list == 0 then
        log("xpprobe: no", XP_PROBE_BUILD, "template at rung", rung)
        xpBusy = false
        return
    end
    local templateId = list[1]
    xpGen = xpGen + 1
    local gen = xpGen
    -- deterministic stats entry name: the generator guarantees template
    -- CHAOST_<build>_L<rung>_<race>_<sex> carries Stats CHAOST_<build>_L<rung>
    local statNamePre = "CHAOST_" .. XP_PROBE_BUILD .. "_L" .. rung
    log("xpprobe: template=", templateId, "| pre-swap entry=", statNamePre)
    if mode == "pre" then
        xpArmSwap(statNamePre, target, XP_REWARD_GUIDS.miniboss)
    end
    xpSpawnAndMeasure(host, px, py, pz, templateId, statNamePre, target, mode,
        "run " .. rewardName .. " rung " .. rung .. " " .. mode, gen)
end

function XPProbeVan(rewardName, fastArg)
    local fast = (fastArg == "fast")
    local target, host, px, py, pz = xpRunPreamble(rewardName,
        "van (BOAR_A)" .. (fast and " FAST-restore" or ""))
    if not target then return end
    log("xpprobe: template=", XP_VAN_TEMPLATE, "| pre-swap entry=", XP_VAN_STAT,
        "(vanilla original = Pack", XP_VAN_ORIGINAL .. ")")
    xpArmSwap(XP_VAN_STAT, target, XP_VAN_ORIGINAL)
    xpGen = xpGen + 1
    xpSpawnAndMeasure(host, px, py, pz, XP_VAN_TEMPLATE, XP_VAN_STAT, target, "pre",
        "van " .. rewardName .. (fast and " fast" or ""), xpGen, fast)
end

function XPProbeStatus()
    local host = Osi.GetHostCharacter and Osi.GetHostCharacter() or nil
    if not host or host == "" then log("xpprobe: no host character") return end
    local okL, hlvl = pcall(Osi.GetLevel, host)
    log("xpprobe: status | hostLevel=", (okL and xpSafe(hlvl) or "?"),
        "| busy=", xpSafe(xpBusy), "| probesEnabled=", xpSafe(probesEnabled()))
    log("xpprobe: party XP:", xpDump(xpSnap()))
    local okG, entry = pcall(Ext.Stats.Get, "CHAOST_fighter_brute_L1")
    if okG and type(entry) ~= "nil" then
        local okR, cur = pcall(function () return entry.XPReward end)
        log("xpprobe: reference entry CHAOST_fighter_brute_L1 XPReward=",
            (okR and type(cur) == "string") and cur or "UNREADABLE",
            "(Miniboss = 206b753f-bc3b-46af-98b9-0c711d98c678)")
    else
        log("xpprobe: reference entry unreadable via Ext.Stats.Get")
    end
end

Ext.RegisterConsoleCommand("chaos_xpprobe", function (_, sub, a2, a3, a4)
    if not probesEnabled() then
        log("chaos_xpprobe: probes disabled (PROBES_ENABLED in Common.lua)")
        return
    end
    sub = (type(sub) == "string" and sub ~= "") and sub or "help"
    if sub == "run" then
        XPProbeRun(a2, a3, a4)
    elseif sub == "van" then
        XPProbeVan(a2, a3)
    elseif sub == "status" then
        XPProbeStatus()
    else
        log("xpprobe: usage - !chaos_xpprobe status | run <reward> [rung 1..12] [pre|post] | van <reward> [fast]")
        log("xpprobe: rewards: miniboss zero boss combatant custom | pre = swap BEFORE spawn (decisive); post = round-1 behavior")
        log("xpprobe: round 2: run zero 1 pre (expect +0) vs run miniboss 1 pre (+20); run custom 1 pre (+7);")
        log("xpprobe: van zero (boar +0 vs Pack baseline) / van custom (+7 at L1) - full-coverage route test")
        log("xpprobe: round 3: van zero fast / van custom fast - IMMEDIATE restore after CreateAtObject;",
            "+0/+7 = synchronous stats snapshot (tight windows OK), Pack baseline = async copy (needs delayed restore)")
    end
end)
