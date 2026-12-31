-- XP-REWARD PROBE (2026-12-31, owner-approved probe-first for the beta tester's
-- XP-tier request; feasibility research: docs/GOTCHAS.md §23, plan + runbook:
-- docs/backlog.md "XP tier knob" entry).
--
-- Question: can we scale the kill XP OUR spawns grant, via the victim's
-- Character-stat `XPReward` Guid -> region `ExperienceRewards`
-- (Public/<Module>/Levelmaps/ExperienceRewards.lsx, flat per-level columns)?
-- All 178 CHAOST_* stats point at vanilla "Miniboss" (206b753f-...: L1-5 =
-- 20/40/50/100/150; obs #018 measured +20 XP per L1 kill = Miniboss Level1).
--
-- Server-VM console command: !chaos_xpprobe <sub> (registered here, like
-- !chaos_scaleprobe). Gated by the code-only PROBES_ENABLED global in
-- Common.lua (OFF in released paks; this branch ships it ON for the probe
-- session - release prep MUST flip it back).
-- Memory-only: no registry writes, no mod variables, no save impact. The probe
-- mob is a NEUTRAL (SetCanFight 0), untagged, unregistered _Temporary CHAOST
-- team template at the host (same primitive class as the fleetest /
-- scaleprobe controls); vanilla actors are never touched.
--
-- ⚠️ The swap writes the stats entry GLOBALLY for the ~10 s run window: any
-- other living mob sharing that stats entry pays the probe rate too. Run OUT
-- OF COMBAT with no active spawned teams. The original Guid is always
-- restored at the end of the run (read-back logged); a watchdog force-clears
-- a stuck run (level transition kills timers) and attempts the restore.
--
-- Subcommands:
--   status               read-only: host level, party XP fields, reference
--                        entry XPReward, busy/probes state
--   run <reward> [rung]  A/B kill measurement (rung integer 1..12, default 1):
--                        reward = miniboss | zero | boss | combatant | custom
--                        Spawns CHAOST_fighter_brute_L<rung> at the host, reads
--                        its stats entry via Osi.GetStatString, swaps that
--                        entry's XPReward to the reward Guid (Ext.Stats write +
--                        Sync + read-back logged), 1-HP setup, hands-free
--                        auto-kill, polls every DB_Players member's
--                        entity.Experience.TotalExperience at kill+0.5s/+2s/+5s,
--                        then RESTORES the original Guid and deletes the corpse.
--                        Every step is logged.
--   help                 subcommand list
--
-- Probe mapping (P1-P3 of the plan):
--   P1 runtime swap works:  run zero 1  -> expect +0 XP
--                           (control: run miniboss 1 -> expect +20 at host L1)
--   P2 mod-pak node merges: run custom 1 -> expect +7 XP (CHAOS_XP_PROBE node
--                           shipped in this pak's Levelmaps/ExperienceRewards.lsx)
--   P3 victim level > 5?:   run miniboss 6 / 8 / 12 vs rung 1 at the SAME host
--                           level (Miniboss columns stop at L5: +0 = absent
--                           columns pay nothing, +150 = clamp to L5, anything
--                           else = other semantics; host level is logged per run)
--
-- Read/write patterns lifted from proven code: fleetest spawn/1-HP/auto-kill
-- (Nemesis.lua), entity.Experience fields (GOTCHAS §8, obs #018-2),
-- factGuids DB_Players (Common.lua), GetStatString/GetLevel (ScaleProbe
-- proven-query list), Ext.Stats Get/write/Sync (SE vendor doc "Stats").
-- Never == nil an SE object: type()/truthiness only (GOTCHAS landmine).

local XP_REWARD_GUIDS = {
    miniboss  = "206b753f-bc3b-46af-98b9-0c711d98c678",   -- vanilla Miniboss (our CHAOST default)
    zero      = "40806669-8c6b-4068-8bc4-07e4981bb020",   -- vanilla Zero (all columns 0)
    boss      = "484393d9-eb7b-4b3b-b69b-5fdbfa940403",   -- vanilla Boss
    combatant = "810b5510-6748-4c8e-bef0-d990880ed1dd",   -- vanilla Combatant (_Base default)
    custom    = "563ec299-8489-4373-bc00-a055975c6bc8",   -- CHAOS_XP_PROBE node shipped in this pak
}
local XP_PROBE_BUILD = "fighter_brute"
local XP_SETTLE_MS = 1000                    -- fresh actors read HP=-1 until settled (obs #018)
local XP_KILL_MS = 1500                      -- auto-kill delay after the settle/swap step
local XP_POLL_MS = { 500, 2000, 5000 }       -- XP read-backs relative to the kill
local XP_RESTORE_MS = 8000                   -- restore + corpse cleanup relative to the kill
local XP_WATCHDOG_MS = 30000                 -- force-clear a stuck run (timers die on level change)

local xpBusy = false
local xpPending = nil   -- { stat=..., guid=... } original captured, restore pending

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

-- restore helper shared by the normal end-of-run path and the watchdog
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

function XPProbeRun(rewardName, rungArg)
    local target = XP_REWARD_GUIDS[rewardName]
    if not target then
        log("xpprobe: unknown reward '", xpSafe(rewardName),
            "' - try: miniboss zero boss combatant custom")
        return
    end
    local rung = tonumber(rungArg) or 1
    if rung < 1 or rung > 12 or rung ~= math.floor(rung) then
        log("xpprobe: rung must be an integer 1..12, got", xpSafe(rungArg))
        return
    end
    if xpBusy then
        log("xpprobe: BUSY - a run is already in flight; wait for RUN COMPLETE")
        return
    end
    local host = Osi.GetHostCharacter and Osi.GetHostCharacter() or nil
    if not host or host == "" then log("xpprobe: no host character") return end
    local okP, px, py, pz = pcall(Osi.GetPosition, host)
    if not okP or type(px) ~= "number" then log("xpprobe: host position unreadable") return end
    local list = CHAOS_TEAMS and CHAOS_TEAMS[XP_PROBE_BUILD]
        and CHAOS_TEAMS[XP_PROBE_BUILD][rung]
    if not list or #list == 0 then
        log("xpprobe: no", XP_PROBE_BUILD, "template at rung", rung)
        return
    end
    local templateId = list[1]
    local okL, hlvl = pcall(Osi.GetLevel, host)
    xpBusy = true
    log("xpprobe: RUN reward=", rewardName, "rung=", rung,
        "hostLevel=", (okL and xpSafe(hlvl) or "?"), "template=", templateId)
    log("xpprobe: WARNING stats entry swapped GLOBALLY for ~10 s - out of combat, no active teams")
    local before = xpSnap()
    log("xpprobe: party XP before:", xpDump(before))
    local okC, mob = pcall(Osi.CreateAtObject, templateId, host, 1, 0, "", 1)
    if not okC or not mob or mob == "" then
        log("xpprobe: CreateAtObject FAILED -", xpSafe(mob))
        xpBusy = false
        return
    end
    pcall(Osi.AppearAtPosition, mob, px, py, pz, 0, "", "", 0)   -- on top of the host
    pcall(Osi.SetCanFight, mob, 0)   -- neutral: never fights back (fleetest pattern)
    -- watchdog: timers die on a level transition; never leave busy stuck
    pcall(Ext.Timer.WaitForRealtime, XP_WATCHDOG_MS, function ()
        if xpBusy then
            log("xpprobe: WATCHDOG - run timed out (level change?); force-clearing busy")
            xpRestore("watchdog")
            xpBusy = false
        end
    end)
    pcall(Ext.Timer.WaitForRealtime, XP_SETTLE_MS, function ()
        local okS, statName = pcall(Osi.GetStatString, mob)
        statName = (okS and type(statName) == "string" and statName ~= "") and statName or nil
        local okML, mlvl = pcall(Osi.GetLevel, mob)
        log("xpprobe: mob", xpSafe(mob), "| stats entry:", statName or "UNREADABLE",
            "| mob level:", (okML and xpSafe(mlvl) or "?"))
        if statName then
            local okW, orig = xpSwap(statName, target)
            if okW then
                if orig then
                    xpPending = { stat = statName, guid = orig }
                elseif statName:find("^CHAOST_") then
                    -- original unreadable but the write landed: every CHAOST_*
                    -- entry ships pointing at Miniboss (verified 2026-12-31),
                    -- so that is the safe restore fallback
                    xpPending = { stat = statName, guid = XP_REWARD_GUIDS.miniboss }
                    log("xpprobe: original unreadable - restore falls back to Miniboss (CHAOST_ default)")
                else
                    log("xpprobe: WARNING original unreadable on a non-CHAOST_ entry -",
                        "no safe restore; check !chaos_xpprobe status and fix manually")
                end
            else
                log("xpprobe: swap failed - kill still measures the UNSWAPPED rate")
            end
        else
            log("xpprobe: no stats name - kill measures the UNSWAPPED rate")
        end
        local hp, hpSrc = xpReadHp(mob)
        if hp and hp > 1 then
            pcall(Osi.ApplyDamage, mob, hp - 1, "Bludgeoning", host)
            log("xpprobe: damaged to 1 HP (", hp, "->1 via", hpSrc or "?", ")")
        else
            log("xpprobe: HP not ready (", xpSafe(hp), ") - auto-kill uses 999999")
        end
        pcall(Ext.Timer.WaitForRealtime, XP_KILL_MS, function ()
            pcall(Osi.ApplyDamage, mob, 999999, "Bludgeoning", host)
            log("xpprobe: auto-kill sent (999999 bludgeoning)")
            for _, ms in ipairs(XP_POLL_MS) do
                local delay = ms   -- per-iteration capture for the closure
                pcall(Ext.Timer.WaitForRealtime, delay, function ()
                    local okD, dead = pcall(Osi.IsDead, mob)
                    log("xpprobe: @kill+", delay, "ms IsDead=",
                        (okD and xpSafe(dead) or "threw"),
                        "| XP delta:", xpDelta(before, xpSnap()))
                end)
            end
            pcall(Ext.Timer.WaitForRealtime, XP_RESTORE_MS, function ()
                xpRestore("end-of-run")
                local okX, xerr = pcall(Osi.RequestDeleteTemporary, mob)
                log("xpprobe: corpse cleanup ok=", xpSafe(okX),
                    (not okX and xerr) and xpSafe(xerr) or "")
                xpBusy = false
                log("xpprobe: RUN COMPLETE -", rewardName, "rung", rung,
                    "- read the XP delta lines above")
            end)
        end)
    end)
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

Ext.RegisterConsoleCommand("chaos_xpprobe", function (_, sub, a2, a3)
    if not probesEnabled() then
        log("chaos_xpprobe: probes disabled (PROBES_ENABLED in Common.lua)")
        return
    end
    sub = (type(sub) == "string" and sub ~= "") and sub or "help"
    if sub == "run" then
        XPProbeRun(a2, a3)
    elseif sub == "status" then
        XPProbeStatus()
    else
        log("xpprobe: usage - !chaos_xpprobe status | run <miniboss|zero|boss|combatant|custom> [rung 1..12]")
        log("xpprobe: P1 run zero 1 (expect +0) vs control run miniboss 1 (expect +20);",
            "P2 run custom 1 (expect +7); P3 run miniboss 6/8/12 vs rung 1 at the same host level")
    end
end)
