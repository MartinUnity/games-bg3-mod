-- MUTATING, single-target diagnostic v2 (OBS035 follow-up): discriminate why the OBS035
-- server-VM SetTag executed without error but never changed the TagComponent (set=no).
-- Console: !chaos_tagprobe2 <guid>
-- Adds to v1 (!chaos_tagprobe, OBS034): (1) same-actor IsTagged controls (the target's own
-- component tags + engine-proven vanilla tag names), (2) SetTag arity discrimination aimed
-- at a NONEXISTENT guid so any matched overload has no real target, (3) a known-valid-
-- absent tag write with component readback (H1: known tags accepted, unknown refused).
-- All v1 gates kept: living, registered, non-host target; report saved BEFORE the first
-- write anywhere (fail closed, one bounded re-save so the refusal itself is persisted);
-- synchronous clears before any timer; at most one bounded retry. The known-tag write only
-- ever ADDS an absent engine-known tag to a disposable registered mod spawn; known-tag
-- ClearTag runs ONLY when the tag was observed present after our write (never removes a
-- pre-existing content tag), and selection requires a non-truncated before-scan so absence
-- is provable. The unknown-candidate ClearTag stays unconditional because the candidate
-- UUID is probe-minted (UUIDv5 of this repo's tag URL) and can only ever come from our own
-- probes. Residual bound: if every cleanup attempt fails, at most one engine-known vanilla
-- tag (GUARD preferred, AVATAR fallback — GUARD has narrower semantics than the
-- player-identity AVATAR tag) remains on that disposable _Temporary spawn until it
-- despawns, and the final RESULT plus a loud mod-log WARNING report it. A runEpoch header
-- makes stale fixed-file reports detectable.
-- No spawn, delete, status, gear, level, faction, registry, or save mutation.
--
-- READ-ONLY mode (OBS037 follow-up): !chaos_tagprobe2 <guid> readonly
-- Zero writes of any kind. Skips the registry gate (SPAWNED is session-local, so the
-- mutating mode refuses every reloaded actor — OBS037-2/037-3) and never calls
-- SetTag/ClearTag. Witnesses: component scan, candidate presence + storage shape, the
-- explicit IsTagged full/raw readback on the candidate (nil = unknown name per OBS036;
-- 1 = engine-known and present, 0 = known-absent), the legacy bare name for contrast,
-- and read-only own-tag / GUARD / AVATAR controls. Report goes to a SEPARATE file
-- (Chaos_tag_read.txt) so read-only captures never clobber mutating-probe evidence.

local CANDIDATE_TAG = "CHAOS_Spawn_7dbec34c-6623-5560-9064-d31f69aeb3e3"
local CANDIDATE_UUID = "7dbec34c-6623-5560-9064-d31f69aeb3e3"
local REPORT_FILE = "Chaos_tag_probe2.txt"
local READONLY_REPORT_FILE = "Chaos_tag_read.txt"
-- Pre-mint string channel (OBS034-disproven); read for contrast only, never written.
local LEGACY_BARE_NAME = "CHAOS_Spawn"
local NONEXISTENT_GUID = "00000000-0000-0000-0000-000000000000"
local TAG_SCAN_CAP = 256
local TAG_SHOW_CAP = 16
-- Engine-proven tag names from OBS034 live controls: GUARD returned 1 on carriers (full and
-- raw forms), AVATAR returned 0 on the host (valid negative = engine-known, absent). v2
-- selects controls dynamically per target; nothing here assumes a given tag is present.
-- GUARD is listed first so that when both are absent the write uses the tag with narrower
-- semantics (guard AI) rather than the player-identity AVATAR tag.
local KNOWN_TAGS = {
  { name = "GUARD", full = "GUARD_0b52f35e-fb1f-4865-bcd2-5d21ef7343cd",
    raw = "0b52f35e-fb1f-4865-bcd2-5d21ef7343cd" },
  { name = "AVATAR", full = "AVATAR_306b9b05-1057-4770-aa17-01af21acd650",
    raw = "306b9b05-1057-4770-aa17-01af21acd650" },
}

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

local function saveReport(lines, phase, file)
    file = file or REPORT_FILE
    local content = table.concat(lines, "\n") .. "\nreportPhase\t" .. phase
    local ok, result = pcall(function ()
        return Ext.IO.SaveFile(file, content) end)
    if ok and result == false then ok = false end
    log("chaos_tagprobe2:", ok and ("wrote Script Extender/" .. file)
        or ("write FAILED - " .. stringify(result)), "phase", phase, "lines", #lines)
    return ok
end

-- Read-only component snapshot. Returns (ready, tags) where tags is the scanned string
-- list (up to TAG_SCAN_CAP). IsTagged queries are explicit phases in v2, not buried here.
local function snapshot(lines, label, guid)
    local okCombat, combat = pcall(function () return Osi.IsInCombat(guid) end)
    line(lines, label .. ".combat", "ok=" .. stringify(okCombat), "value=" .. stringify(combat))

    local okEntity, entity = pcall(function () return Ext.Entity.Get(guid) end)
    if not okEntity or not entity then
        line(lines, label .. ".entity", "UNAVAILABLE", stringify(entity))
        return false, {}
    end
    local okComponent, component = pcall(function () return entity.Tag end)
    if not okComponent or not component then
        line(lines, label .. ".component", "UNAVAILABLE", stringify(component))
        return false, {}
    end
    local okTags, tags = pcall(function () return component.Tags end)
    if not okTags or not tags then
        line(lines, label .. ".tags", "UNAVAILABLE", stringify(tags))
        return false, {}
    end

    local count, shown, scanned, truncated = 0, {}, {}, false
    local okIter, iterErr = pcall(function ()
        for _, tag in ipairs(tags) do
            if count >= TAG_SCAN_CAP then truncated = true break end
            count = count + 1
            local text = stringify(tag)
            scanned[#scanned + 1] = text
            if #shown < TAG_SHOW_CAP then shown[#shown + 1] = text end
        end
    end)
    line(lines, label .. ".component", "scanned=" .. count,
         "componentReadable=" .. stringify(okIter), "truncated=" .. stringify(truncated),
         "iteratorError=" .. stringify(iterErr), "sample=" .. table.concat(shown, ","))
    return okIter, scanned, truncated
end

local function containsTag(scanned, raw, full)
    local rawSeen, fullSeen = false, false
    for _, text in ipairs(scanned) do
        if text == raw then rawSeen = true end
        if text == full then fullSeen = true end
    end
    local present = rawSeen or fullSeen
    local shape = (rawSeen and fullSeen) and "mixed" or rawSeen and "raw" or fullSeen and "full" or "none"
    return present, shape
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

local function watchLine(lines, label, scanned, raw, full)
    local present, shape = containsTag(scanned, raw, full)
    line(lines, label, "present=" .. stringify(present), "shape=" .. shape)
    return present
end

function TagProbe2Start(target)
    local lines = {}
    local okEpoch, epoch = pcall(function () return Ext.Timer.ClockEpoch() end)
    local runEpoch = okEpoch and epoch or "unavailable"
    line(lines, "# chaos tag probe v2", "mode=MUTATING-single-target-discriminating",
         "vm=server-registered-command", "candidate=" .. CANDIDATE_TAG, "raw=" .. CANDIDATE_UUID,
         "arityTarget=" .. NONEXISTENT_GUID, "runEpoch=" .. stringify(runEpoch))
    local guid = canonicalGuid(target)
    if not validUuid(guid) then
        line(lines, "refused", "usage=!chaos_tagprobe2 <raw-or-named-guid>", "target=" .. stringify(target))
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
    local ready, beforeTags, beforeTruncated = snapshot(lines, "before", guid)
    if not ready then
        line(lines, "refused", "target entity/Tag.Tags unavailable; no write attempted")
        saveReport(lines, "refused")
        return lines
    end
    local candidateBefore = containsTag(beforeTags, CANDIDATE_UUID, CANDIDATE_TAG)
    if candidateBefore then
        line(lines, "existing-candidate", "unknown-write skipped; candidate already present")
    end

    -- ---- read-only controls (no writes yet) ----
    local ownTag = nil
    for _, text in ipairs(beforeTags) do
        if validUuid(text) then ownTag = text break end
    end
    if ownTag then
        call(lines, "control-own-tag", function () return Osi.IsTagged(guid, ownTag) end)
        line(lines, "control-own-tag-value", ownTag)
    else
        line(lines, "control-own-tag", "skipped", "no UUID-shaped own tag in component")
    end

    local selected = nil
    for _, entry in ipairs(KNOWN_TAGS) do
        local okF, resF = call(lines, "control-known-" .. entry.name .. "-full", function ()
            return Osi.IsTagged(guid, entry.full) end)
        local okR, resR = call(lines, "control-known-" .. entry.name .. "-raw", function ()
            return Osi.IsTagged(guid, entry.raw) end)
        local absentFull = okF and tonumber(resF) == 0
        local absentRaw = okR and tonumber(resR) == 0
        local inComponent = containsTag(beforeTags, entry.raw, entry.full)
        line(lines, "control-known-" .. entry.name .. "-verdict",
             "absentFull=" .. stringify(absentFull), "absentRaw=" .. stringify(absentRaw),
             "inComponent=" .. stringify(inComponent))
        if not selected and absentFull and absentRaw and not inComponent and not beforeTruncated then
            selected = entry
        end
    end
    if selected then
        line(lines, "known-write-target", selected.name, "full=" .. selected.full, "raw=" .. selected.raw)
    elseif beforeTruncated then
        line(lines, "known-write-target", "none",
             "before-scan truncated at cap; absence unprovable; known-write skipped")
    else
        line(lines, "known-write-target", "none",
             "no engine-known absent tag; known-write phase will be skipped (read-only run)")
    end

    -- Evidence must exist before the first write ANYWHERE (including the side-effect-free
    -- arity probes). If it cannot be saved, fail closed.
    if not saveReport(lines, "before-write") then
        line(lines, "refused", "initial report could not be saved; no write attempted")
        -- One bounded re-save so the refusal itself is persisted when the failure was
        -- transient; the mod log recorded the failure either way.
        saveReport(lines, "refused-after-save-failure")
        log("chaos_tagprobe2: REFUSED - initial report save failed; no write attempted")
        return lines
    end

    -- ---- arity discrimination: aimed at a NONEXISTENT guid, never the real target ----
    local okA1 = call(lines, "arity-set-1arg", function ()
        return Osi.SetTag(NONEXISTENT_GUID) end)
    local okA3 = call(lines, "arity-set-3arg", function ()
        return Osi.SetTag(NONEXISTENT_GUID, CANDIDATE_TAG, "arity-probe") end)
    line(lines, "arity-verdict", "oneArg=" .. stringify(okA1 and "ok" or "error"),
         "threeArg=" .. stringify(okA3 and "ok" or "error"),
         "note=error means no matching overload; ok means a call path executed")
    saveReport(lines, "after-arity")

    -- ---- unknown-candidate write (v1 repeat, for same-run contrast) ----
    local unknownSet = "not-applicable"
    if not candidateBefore then
        log("chaos_tagprobe2: MUTATING unknown-candidate write on", guid)
        call(lines, "write-unknown-set", function () return Osi.SetTag(guid, CANDIDATE_TAG) end)
        local readyU, tagsU = snapshot(lines, "after-unknown-set-immediate", guid)
        local presentU = watchLine(lines, "after-unknown-set-immediate.watch", tagsU,
                                    CANDIDATE_UUID, CANDIDATE_TAG)
        call(lines, "after-unknown-set.isTagged-full", function ()
            return Osi.IsTagged(guid, CANDIDATE_TAG) end)
        call(lines, "after-unknown-set.isTagged-raw", function ()
            return Osi.IsTagged(guid, CANDIDATE_UUID) end)
        unknownSet = readyU and (presentU and "yes" or "no") or "unknown"
        line(lines, "unknown-set-result", unknownSet)
        saveReport(lines, "after-unknown-set-immediate")
    end

    -- ---- known-valid-absent tag write (the H1 discriminator) ----
    local knownSet = "not-tested"
    local knownTouched = false
    if selected then
        log("chaos_tagprobe2: MUTATING known-tag write on", guid, "tag", selected.name)
        call(lines, "write-known-set-full", function () return Osi.SetTag(guid, selected.full) end)
        local readyF, tagsF = snapshot(lines, "after-known-set-full", guid)
        local presentF = watchLine(lines, "after-known-set-full.watch", tagsF,
                                   selected.raw, selected.full)
        call(lines, "after-known-set-full.isTagged-full", function ()
            return Osi.IsTagged(guid, selected.full) end)
        call(lines, "after-known-set-full.isTagged-raw", function ()
            return Osi.IsTagged(guid, selected.raw) end)
        if readyF and not presentF then
            -- Full form did not take; try the raw UUID form once (bounded: at most one
            -- effective write attempt per shape).
            call(lines, "write-known-set-raw", function () return Osi.SetTag(guid, selected.raw) end)
            local readyR, tagsR = snapshot(lines, "after-known-set-raw", guid)
            local presentR = watchLine(lines, "after-known-set-raw.watch", tagsR,
                                       selected.raw, selected.full)
            call(lines, "after-known-set-raw.isTagged-full", function ()
                return Osi.IsTagged(guid, selected.full) end)
            call(lines, "after-known-set-raw.isTagged-raw", function ()
                return Osi.IsTagged(guid, selected.raw) end)
            knownTouched = presentR
            knownSet = readyR and (presentR and "yes" or "no") or "unknown"
        else
            knownTouched = presentF
            knownSet = readyF and (presentF and "yes" or "no") or "unknown"
        end
        line(lines, "known-set-result", knownSet, "tag=" .. selected.name)
        saveReport(lines, "after-known-set")
    else
        line(lines, "known-set-result", "not-tested", "no engine-known absent tag available")
    end

    -- ---- cleanup: synchronous, before every timer ----
    -- The candidate clear is unconditional (probe-minted UUID; see header). Known-tag
    -- clears run ONLY when our write was observed to take (knownTouched), so a pre-existing
    -- content tag is never removed even if selection evidence was wrong.
    call(lines, "write-clear-unknown", function () return Osi.ClearTag(guid, CANDIDATE_TAG) end)
    if selected and knownTouched then
        call(lines, "write-clear-known-full", function () return Osi.ClearTag(guid, selected.full) end)
        call(lines, "write-clear-known-raw", function () return Osi.ClearTag(guid, selected.raw) end)
    end
    local readyC, tagsC = snapshot(lines, "after-clear-immediate", guid)
    watchLine(lines, "after-clear-immediate.unknown-watch", tagsC, CANDIDATE_UUID, CANDIDATE_TAG)
    if selected then
        watchLine(lines, "after-clear-immediate.known-watch", tagsC, selected.raw, selected.full)
    end
    saveReport(lines, "after-clear-immediate")

    local function schedule(ms, label, retry)
        local ok, err = pcall(function ()
            Ext.Timer.WaitForRealtime(ms, function ()
                local okCallback, callbackErr = pcall(function ()
                    local readyNow, tagsNow = snapshot(lines, label, guid)
                    local unknownNow = watchLine(lines, label .. ".unknown-watch", tagsNow,
                                                 CANDIDATE_UUID, CANDIDATE_TAG)
                    local knownNow = false
                    if selected then
                        knownNow = watchLine(lines, label .. ".known-watch", tagsNow,
                                             selected.raw, selected.full)
                    end
                    if retry and readyNow and (unknownNow or knownNow) then
                        if unknownNow then
                            call(lines, "write-clear-retry-unknown", function ()
                                return Osi.ClearTag(guid, CANDIDATE_TAG) end)
                        end
                        if selected and knownNow then
                            call(lines, "write-clear-retry-known-full", function ()
                                return Osi.ClearTag(guid, selected.full) end)
                            call(lines, "write-clear-retry-known-raw", function ()
                                return Osi.ClearTag(guid, selected.raw) end)
                        end
                        local readyRetry, tagsRetry = snapshot(lines, label .. ".after-retry", guid)
                        watchLine(lines, label .. ".after-retry.unknown-watch", tagsRetry,
                                  CANDIDATE_UUID, CANDIDATE_TAG)
                        if selected then
                            watchLine(lines, label .. ".after-retry.known-watch", tagsRetry,
                                      selected.raw, selected.full)
                        end
                    end
                    if not retry then
                        local unknownClear = readyNow and (unknownNow and "RESIDUAL" or "CLEARED") or "UNKNOWN"
                        local knownClear = "not-tested"
                        if selected then
                            knownClear = readyNow and (knownNow and "RESIDUAL" or "CLEARED") or "UNKNOWN"
                        end
                        if knownClear == "RESIDUAL" or unknownClear == "RESIDUAL" then
                            log("chaos_tagprobe2: WARNING RESIDUAL tag on", guid,
                                "known-clear=" .. knownClear, "unknown-clear=" .. unknownClear)
                        end
                        line(lines, "RESULT",
                             "unknown-set=" .. unknownSet,
                             "known-set=" .. knownSet,
                             "unknown-clear=" .. unknownClear,
                             "known-clear=" .. knownClear,
                             "arity-1arg=" .. (okA1 and "ok" or "error"),
                             "arity-3arg=" .. (okA3 and "ok" or "error"),
                             "known-tag=" .. (selected and selected.name or "none"))
                        line(lines, "# end tag probe v2")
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

function TagProbe2ReadOnly(target)
    local lines = {}
    local okEpoch, epoch = pcall(function () return Ext.Timer.ClockEpoch() end)
    local runEpoch = okEpoch and epoch or "unavailable"
    line(lines, "# chaos tag probe v2 READ-ONLY", "mode=READ-ONLY-zero-writes",
         "vm=server-registered-command", "candidate=" .. CANDIDATE_TAG, "raw=" .. CANDIDATE_UUID,
         "runEpoch=" .. stringify(runEpoch))
    local guid = canonicalGuid(target)
    if not validUuid(guid) then
        line(lines, "refused", "usage=!chaos_tagprobe2 <raw-or-named-guid> readonly",
             "target=" .. stringify(target))
        saveReport(lines, "refused", READONLY_REPORT_FILE)
        return lines
    end
    line(lines, "target", guid)
    local okDead, dead = pcall(function () return Osi.IsDead(guid) end)
    line(lines, "target.dead", "ok=" .. stringify(okDead), "value=" .. stringify(dead))
    local ready, tags = snapshot(lines, "before", guid)
    if not ready then
        line(lines, "refused", "target entity/Tag.Tags unavailable; nothing read")
        saveReport(lines, "refused", READONLY_REPORT_FILE)
        return lines
    end
    local present, shape = containsTag(tags, CANDIDATE_UUID, CANDIDATE_TAG)
    line(lines, "candidate-in-component", "present=" .. stringify(present), "shape=" .. shape)
    -- Explicit engine-known witness (OBS036 semantics: nil = unknown name, 0 = known-absent,
    -- 1 = present; OBS037-4 proved the minted name answers 1 after a runtime write).
    call(lines, "candidate.isTagged-full", function () return Osi.IsTagged(guid, CANDIDATE_TAG) end)
    call(lines, "candidate.isTagged-raw", function () return Osi.IsTagged(guid, CANDIDATE_UUID) end)
    call(lines, "legacy-bare-name.isTagged", function () return Osi.IsTagged(guid, LEGACY_BARE_NAME) end)
    local ownTag = nil
    for _, text in ipairs(tags) do
        if validUuid(text) then
            ownTag = text
            break
        end
    end
    if ownTag then
        call(lines, "control-own-tag", function () return Osi.IsTagged(guid, ownTag) end)
        line(lines, "control-own-tag-value", ownTag)
    end
    for _, entry in ipairs(KNOWN_TAGS) do
        call(lines, "control-known-" .. entry.name .. "-full",
             function () return Osi.IsTagged(guid, entry.full) end)
        call(lines, "control-known-" .. entry.name .. "-raw",
             function () return Osi.IsTagged(guid, entry.raw) end)
    end
    line(lines, "writes", "none (read-only mode: no SetTag/ClearTag, no registry gate)")
    line(lines, "# end tag probe v2 READ-ONLY")
    saveReport(lines, "readonly-complete", READONLY_REPORT_FILE)
    return lines
end

Ext.RegisterConsoleCommand("chaos_tagprobe2", function (_, target, mode)
    if not probesEnabled() then log("chaos_tagprobe2: probes disabled (PROBES_ENABLED in Common.lua)") return end
    local fn, label = TagProbe2Start, "mutating"
    if tostring(mode or ""):lower() == "readonly" then
        fn, label = TagProbe2ReadOnly, "readonly"
    end
    local ok, err = pcall(fn, target)
    if not ok then log("chaos_tagprobe2 " .. label .. ": FAILED -", stringify(err)) end
end)

log("TagProbe2.lua loaded (!chaos_tagprobe2 <guid> [readonly] - MUTATING discriminating tag diagnostic + READ-ONLY zero-write witness mode)")
