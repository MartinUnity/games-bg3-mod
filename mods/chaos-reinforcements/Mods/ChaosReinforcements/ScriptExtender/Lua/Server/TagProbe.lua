-- MUTATING, single-target diagnostic (OBS034): prove whether a GUID-suffixed tag can be
-- written and cleared on the SERVER VM. Raw client-console SetTag was inconclusive.
-- Console: !chaos_tagprobe <guid>
-- Scope: one explicit LIVING, REGISTERED mod-spawn (never the host), one hardcoded
-- candidate, report persisted BEFORE the write, SetTag + immediate readback, then
-- ClearTag + immediate readback BEFORE any timer. Post-clear timers only verify cleanup
-- and retry once; timer loss cannot leave an unreported, not-yet-cleared tag.
-- No spawn, delete, status, gear, level, faction, registry, or save mutation.

local CANDIDATE_TAG = "CHAOS_Spawn_7dbec34c-6623-5560-9064-d31f69aeb3e3"
local CANDIDATE_UUID = "7dbec34c-6623-5560-9064-d31f69aeb3e3"
local REPORT_FILE = "Chaos_tag_probe.txt"
local TAG_SCAN_CAP = 256
local TAG_SHOW_CAP = 16

local function stringify(value)
    local ok, text = pcall(tostring, value)
    if ok then return text end
    return "<" .. type(value) .. ">"
end

local function line(lines, ...)
    local parts = {}
    for i = 1, select("#", ...) do parts[i] = stringify(select(i, ...)) end
    lines[#lines + 1] = table.concat(parts, "\t")
end

local function call(lines, label, fn)
    local ok, a, b, c = pcall(fn)
    line(lines, label, "ok=" .. stringify(ok), "a=" .. stringify(a),
         "b=" .. stringify(b), "c=" .. stringify(c))
    return ok, a, b, c
end

local function canonicalGuid(value)
    if type(RawGuid) == "function" then return RawGuid(value) end
    return tostring(value or ""):match("([0-9a-fA-F][0-9a-fA-F%-]+)$")
end

local function validUuid(value)
    return type(value) == "string" and type(value:match(
        "^%x%x%x%x%x%x%x%x%-%x%x%x%x%-%x%x%x%x%-%x%x%x%x%-%x%x%x%x%x%x%x%x%x%x%x%x$"
    )) == "string"
end

local function saveReport(lines, phase)
    local content = table.concat(lines, "\n") .. "\nreportPhase\t" .. phase
    local ok, result = pcall(function ()
        return Ext.IO.SaveFile(REPORT_FILE, content) end)
    if ok and result == false then ok = false end
    log("chaos_tagprobe:", ok and ("wrote Script Extender/" .. REPORT_FILE)
        or ("write FAILED - " .. stringify(result)), "phase", phase, "lines", #lines)
    return ok
end

-- Returns (componentReadable, candidatePresent, candidateShape). Both raw UUID and full
-- NAME_GUID storage are recognized; the probe does not assume which shape the engine uses.
local function tagSnapshot(lines, label, guid)
    local okCombat, combat = pcall(function () return Osi.IsInCombat(guid) end)
    line(lines, label .. ".combat", "ok=" .. stringify(okCombat), "value=" .. stringify(combat))
    call(lines, label .. ".isTagged-full", function ()
        return Osi.IsTagged(guid, CANDIDATE_TAG) end)
    call(lines, label .. ".isTagged-raw", function ()
        return Osi.IsTagged(guid, CANDIDATE_UUID) end)

    local okEntity, entity = pcall(function () return Ext.Entity.Get(guid) end)
    if not okEntity or not entity then
        line(lines, label .. ".entity", "UNAVAILABLE", stringify(entity))
        return false, false, "unknown"
    end
    local okComponent, component = pcall(function () return entity.Tag end)
    if not okComponent or not component then
        line(lines, label .. ".component", "UNAVAILABLE", stringify(component))
        return false, false, "unknown"
    end
    local okTags, tags = pcall(function () return component.Tags end)
    if not okTags or not tags then
        line(lines, label .. ".tags", "UNAVAILABLE", stringify(tags))
        return false, false, "unknown"
    end

    local count, rawSeen, fullSeen, shown = 0, false, false, {}
    local truncated = false
    local okIter, iterErr = pcall(function ()
        for _, tag in ipairs(tags) do
            if count >= TAG_SCAN_CAP then truncated = true break end
            count = count + 1
            local text = stringify(tag)
            if text == CANDIDATE_UUID then rawSeen = true end
            if text == CANDIDATE_TAG then fullSeen = true end
            if #shown < TAG_SHOW_CAP then shown[#shown + 1] = text end
        end
    end)
    local shape = (rawSeen and fullSeen) and "mixed" or rawSeen and "raw" or fullSeen and "full" or "none"
    line(lines, label .. ".component", "scanned=" .. count,
         "candidatePresent=" .. stringify(rawSeen or fullSeen), "candidateShape=" .. shape,
         "componentReadable=" .. stringify(okIter), "truncated=" .. stringify(truncated),
         "iteratorError=" .. stringify(iterErr), "sample=" .. table.concat(shown, ","))
    return okIter, rawSeen or fullSeen, shape
end

local function registryStatus(guid)
    if type(SpawnedRegistryGuids) ~= "function" then return false, "unavailable" end
    local ok, list = pcall(function () return SpawnedRegistryGuids() end)
    if not ok or type(list) ~= "table" then return false, "error" end
    for _, value in ipairs(list) do
        if canonicalGuid(value) == guid then return true, "registered" end
    end
    return false, "not-registered"
end

function TagProbeStart(target)
    local lines = {}
    line(lines, "# chaos tag probe", "mode=MUTATING-single-target", "vm=server-registered-command",
         "candidate=" .. CANDIDATE_TAG, "raw=" .. CANDIDATE_UUID)
    local guid = canonicalGuid(target)
    if not validUuid(guid) then
        line(lines, "refused", "usage=!chaos_tagprobe <raw-or-named-guid>", "target=" .. stringify(target))
        saveReport(lines, "refused")
        return lines
    end

    local okHost, host = pcall(function () return Osi.GetHostCharacter() end)
    local hostGuid = okHost and canonicalGuid(host) or nil
    if not validUuid(hostGuid) then
        line(lines, "refused", "host unavailable; refusing mutation", "host=" .. stringify(host))
        saveReport(lines, "refused")
        return lines
    end
    if guid == hostGuid then
        line(lines, "refused", "host target is forbidden", "guid=" .. guid)
        saveReport(lines, "refused")
        return lines
    end

    local okDead, dead = pcall(function () return Osi.IsDead(guid) end)
    line(lines, "target.dead", "ok=" .. stringify(okDead), "value=" .. stringify(dead))
    if not okDead or tonumber(dead) ~= 0 then
        line(lines, "refused", "target is dead or dead-state is unreadable; no write", "guid=" .. guid)
        saveReport(lines, "refused")
        return lines
    end
    local registered, registryNote = registryStatus(guid)
    line(lines, "target.registry", registryNote, "guid=" .. guid)
    if not registered then
        line(lines, "refused", "target is not a registered mod spawn; no write")
        saveReport(lines, "refused")
        return lines
    end

    line(lines, "target", guid, "host=" .. hostGuid)
    local ready, beforePresent = tagSnapshot(lines, "before", guid)
    if not ready then
        line(lines, "refused", "target entity/Tag.Tags unavailable; no write attempted")
        saveReport(lines, "refused")
        return lines
    end
    if beforePresent then
        line(lines, "existing-candidate", "set skipped; this run is cleanup-only")
    end
    -- Evidence must exist before the first mutation. If it cannot be saved, fail closed.
    if not saveReport(lines, "before-write") then
        line(lines, "refused", "initial report could not be saved; no write attempted")
        return lines
    end

    local setObserved = "not-applicable"
    if not beforePresent then
        log("chaos_tagprobe: MUTATING set/clear probe on", guid, "candidate", CANDIDATE_TAG)
        call(lines, "write-set", function () return Osi.SetTag(guid, CANDIDATE_TAG) end)
        local setReady, setPresent = tagSnapshot(lines, "after-set-immediate", guid)
        setObserved = setReady and (setPresent and "yes" or "no") or "unknown"
        line(lines, "set-result", setObserved)
        saveReport(lines, "after-set-immediate")
    end

    -- Cleanup is synchronous and precedes every timer. A lost timer therefore cannot
    -- leave a newly written tag that has not at least had a ClearTag attempt + report.
    call(lines, "write-clear", function () return Osi.ClearTag(guid, CANDIDATE_TAG) end)
    tagSnapshot(lines, "after-clear-immediate", guid)
    saveReport(lines, "after-clear-immediate")

    local function schedule(ms, label, retry)
        local ok, err = pcall(function ()
            Ext.Timer.WaitForRealtime(ms, function ()
                local okCallback, callbackErr = pcall(function ()
                    local readyNow, presentNow = tagSnapshot(lines, label, guid)
                    if retry and readyNow and presentNow then
                        call(lines, "write-clear-retry", function ()
                            return Osi.ClearTag(guid, CANDIDATE_TAG) end)
                        tagSnapshot(lines, label .. ".after-retry", guid)
                    end
                    if not retry then
                        local clearResult = readyNow and (presentNow and "RESIDUAL" or "CLEARED") or "UNKNOWN"
                        line(lines, "RESULT", "set=" .. setObserved, "clear=" .. clearResult)
                        line(lines, "# end tag probe")
                    end
                    saveReport(lines, label)
                end)
                if not okCallback then
                    line(lines, "callback-error", label, stringify(callbackErr))
                    saveReport(lines, "callback-error-" .. label)
                end
            end)
        end)
        if not ok then
            line(lines, "timer-error", label, stringify(err))
            saveReport(lines, "timer-error-" .. label)
        end
    end

    schedule(500, "after-clear-plus500ms", true)
    schedule(2000, "after-clear-plus2s", false)
    return lines
end

Ext.RegisterConsoleCommand("chaos_tagprobe", function (_, target)
    if not probesEnabled() then log("chaos_tagprobe: probes disabled (PROBES_ENABLED in Common.lua)") return end
    local ok, err = pcall(TagProbeStart, target)
    if not ok then log("chaos_tagprobe: FAILED -", stringify(err)) end
end)

log("TagProbe.lua loaded (!chaos_tagprobe <guid> - MUTATING registered-target set/clear diagnostic)")
