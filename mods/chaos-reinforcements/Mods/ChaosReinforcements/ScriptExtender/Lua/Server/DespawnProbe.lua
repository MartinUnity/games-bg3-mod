-- Despawn probe (v4.1 investigation, owner 2026-12-27, docs/despawn-all-switch.md §4).
-- Answers the one open question for the in-game despawn-all switch: does
-- Osi.RequestDeleteTemporary work on an IN-COMBAT _Temporary actor?
--
-- Console: !chaos_despawnprobe [control|incombat|prims]   (default: incombat)
--   control   - spawn a _Temporary wolf, NO combat, delete after settle (proven route;
--               control case: expect destroyed=1)
--   incombat  - spawn, SetFaction(EVIL) + SetHostileAndEnterCombat, wait for settle,
--               verify IsInCombat=1, then RequestDeleteTemporary immediately and read
--               back destroyed/incombat/pos/hp at +1s and +3s
--   prims     - only dump which Osiris primitives exist (type() of each candidate)
-- The spawned wolf is NOT tagged and NOT registered (probe-only). If it is still alive
-- after the readbacks, ScheduleOverlevelDelete cleans it up via the proven retry ladder.
-- WARNING: in incombat mode the wolf is hostile - run it somewhere safe and be ready to
-- fight or reload if the delete is refused.
--
-- Template + faction pair are the E8b-proven ones (Probe.lua comments / docs/spawn-chains.md).

local WOLF = "Wolf_41da0eff-b533-43cc-a014-218f7d23fa11"
local EVIL = "Evil_4be9261a-e481-8d9d-3528-f36956a19b17"
local HERO = "Hero_a1542c81-6895-929e-4522-10ce218bb360"

local function readback(tag, guid)
    local okD, d = pcall(Osi.IsDestroyed, guid)
    local okI, ic = pcall(Osi.IsInCombat, guid)
    local okP, x, y, z = pcall(Osi.GetPosition, guid)
    local okH, hp = pcall(Osi.GetHitPoints, guid)
    local pos = "threw"
    if okP and tonumber(x) then pos = string.format("(%.1f,%.1f,%.1f)", x, y, z) end
    log("despawnprobe", tag,
        "destroyed=", okD and d or "threw",
        "incombat=", okI and ic or "threw",
        "pos=", pos,
        "hp=", okH and hp or "threw")
end

function DespawnProbeRun(mode)
    mode = tostring(mode or "incombat")
    log("despawnprobe: mode", mode)
    log("despawnprobe prims: RequestDeleteTemporary=", type(Osi.RequestDeleteTemporary),
        "RequestDelete=", type(Osi.RequestDelete),
        "RemoveFromCombat=", type(Osi.RemoveFromCombat),
        "SetCanJoinCombat=", type(Osi.SetCanJoinCombat),
        "GetHitPoints=", type(Osi.GetHitPoints))
    if mode == "prims" then return end

    local host = nil
    pcall(function ()
        local okH, h = pcall(Osi.GetHostCharacter)
        if okH and h and h ~= "" then host = h end
    end)
    if not host then log("despawnprobe: no host character - abort"); return end

    local okC, mob = pcall(Osi.CreateAtObject, WOLF, host, 1, 0, "", 1)  -- _Temporary = 1
    if not okC or not mob or mob == "" then
        log("despawnprobe: CreateAtObject failed:", mob)
        return
    end
    log("despawnprobe: spawned", mob, "(temporary, untagged, unregistered)")

    if mode == "incombat" then
        local okF, errF = pcall(Osi.SetFaction, mob, EVIL)
        local okX, errX = pcall(Osi.SetHostileAndEnterCombat, EVIL, HERO, mob, host)
        log("despawnprobe: SetFaction", okF, errF or "", "| SetHostileAndEnterCombat", okX, errX or "")
    end

    -- settle ~2s realtime (fresh actors read HP=-1 until settled, obs #018), then delete
    pcall(Ext.Timer.WaitForRealtime, 2000, function ()
        readback("pre-delete", mob)
        local okI, ic = pcall(Osi.IsInCombat, mob)
        log("despawnprobe: delete attempt, incombat =", okI and ic or "threw")
        local okD, errD = pcall(Osi.RequestDeleteTemporary, mob)
        log("despawnprobe: RequestDeleteTemporary returned ok=", okD, errD or "")
        pcall(Ext.Timer.WaitForRealtime, 1000, function ()
            readback("+1s", mob)
            pcall(Ext.Timer.WaitForRealtime, 2000, function ()
                readback("+3s", mob)
                local okD2, d2 = pcall(Osi.IsDestroyed, mob)
                if okD2 and tonumber(d2) == 1 then
                    log("despawnprobe RESULT:", mode, "- DELETED",
                    mode == "incombat" and "(in-combat delete works)" or "(control delete works)")
                else
                    log("despawnprobe RESULT:", mode, "- STILL ALIVE after +3s (delete refused?)",
                        "- scheduling ladder cleanup")
                    if ScheduleOverlevelDelete then
                        pcall(ScheduleOverlevelDelete, mob, WOLF, "despawnprobe:")
                    end
                end
            end)
        end)
    end)
end

Ext.RegisterConsoleCommand("chaos_despawnprobe", function (_, mode)
    if not probesEnabled() then log("chaos_despawnprobe: probes disabled (PROBES_ENABLED in Common.lua)") return end
    local ok, err = pcall(DespawnProbeRun, mode)
    if not ok then log("despawnprobe threw:", err) end
end)

log("DespawnProbe.lua loaded (!chaos_despawnprobe [control|incombat|prims])")
