-- Read-only server-VM identity / entity-enumeration probe (owner-approved 2026-12-30).
-- One-shot and bounded: no spawn, delete, status, tag, equipment, level, or metadata writes.
-- Outputs: the normal mod log + Script Extender/Chaos_identity_probe.txt.
-- Raw console Lua is the CLIENT VM; this registered command is the server-VM acceptance probe.

local DEFAULT_RADIUS = 30
local DEFAULT_CAP = 5000
local SAMPLE_CAP = 25
local REPORT_FILE = "Chaos_identity_probe.txt"

local function stringify(value)
    local ok, text = pcall(tostring, value)
    if ok then return text end
    return "<" .. type(value) .. ">"
end

local function line(lines, ...)
    local parts = {}
    for i = 1, select("#", ...) do parts[i] = stringify(select(i, ...)) end
    lines[#lines + 1] = table.concat(parts, " ")
end

local function call(lines, label, fn)
    local ok, a, b, c = pcall(fn)
    line(lines, label, "ok=" .. stringify(ok), "a=" .. stringify(a),
         "b=" .. stringify(b), "c=" .. stringify(c))
    return ok, a, b, c
end

local function apiType(lines, owner, name)
    local ok, value = pcall(function () return owner[name] end)
    line(lines, "api", name, "ok=" .. stringify(ok),
         "type=" .. (ok and type(value) or "ERR"))
end

local function bounded(value, default, lo, hi)
    local n = tonumber(value) or default
    return math.max(lo, math.min(hi, n))
end

-- Return (guid, route, detail). Every handle access is inside this same execution;
-- only plain GUID strings are retained by the caller.
local function guidFromHandle(handle)
    local okH, guid = pcall(function () return Ext.Entity.HandleToUuid(handle) end)
    if okH and type(guid) == "string" and guid ~= "" then
        return guid, "HandleToUuid", nil
    end
    local detail = "HandleToUuid ok=" .. stringify(okH) .. " value=" .. stringify(guid)

    local okU, uuid = pcall(function () return handle.Uuid.EntityUuid end)
    if okU and type(uuid) == "string" and uuid ~= "" then
        return uuid, "handle.Uuid", nil
    end
    detail = detail .. "; handle.Uuid ok=" .. stringify(okU) .. " value=" .. stringify(uuid)

    local okE, ent = pcall(function () return Ext.Entity.Get(handle) end)
    if okE and type(ent) ~= "nil" then
        local okEU, entityUuid = pcall(function () return ent.Uuid.EntityUuid end)
        if okEU and type(entityUuid) == "string" and entityUuid ~= "" then
            return entityUuid, "entity.Uuid", nil
        end
        detail = detail .. "; entity.Uuid ok=" .. stringify(okEU) .. " value=" .. stringify(entityUuid)
    else
        detail = detail .. "; entity.Get ok=" .. stringify(okE) .. " value=" .. stringify(ent)
    end
    return nil, "unresolved", detail
end

local function scanHandles(lines, label, list, cap)
    local summary = { scanned = 0, tagged = 0, errors = 0, truncated = false, routes = {} }
    local samples = {}
    line(lines, label, "list-type=" .. type(list))
    local ok, err = pcall(function ()
        for _, handle in ipairs(list) do
            if summary.scanned >= cap then summary.truncated = true break end
            summary.scanned = summary.scanned + 1
            local okOne, errOne = pcall(function ()
                local guid, route, detail = guidFromHandle(handle)
                summary.routes[route] = (summary.routes[route] or 0) + 1
                if type(guid) ~= "string" or guid == "" then
                    summary.errors = summary.errors + 1
                    if summary.errors <= 3 then line(lines, label, "guid-error", detail) end
                    return
                end
                local okTag, tag = pcall(function () return Osi.IsTagged(guid, CHAOS_TAG) end)
                if not okTag then
                    summary.errors = summary.errors + 1
                    if summary.errors <= 3 then line(lines, label, "tag-error", guid, tag) end
                    return
                end
                if summary.scanned <= 3 then
                    line(lines, label, "sample", summary.scanned, "guid=" .. guid,
                         "route=" .. route, "tag=" .. stringify(tag))
                end
                if tonumber(tag) == 1 then
                    summary.tagged = summary.tagged + 1
                    if #samples < SAMPLE_CAP then
                        local okStat, stat = pcall(function () return Osi.GetStatString(guid) end)
                        samples[#samples + 1] = {
                            guid = guid,
                            stat = okStat and stringify(stat) or ("ERR:" .. stringify(stat)),
                            tag = stringify(tag),
                        }
                    end
                end
            end)
            if not okOne then
                summary.errors = summary.errors + 1
                if summary.errors <= 3 then line(lines, label, "handle-error", errOne) end
            end
        end
    end)
    if not ok then
        summary.errors = summary.errors + 1
        line(lines, label, "iterator-error", err)
    end
    for _, sample in ipairs(samples) do
        line(lines, label, "tagged-sample", "guid=" .. sample.guid,
             "stat=" .. sample.stat, "tag=" .. sample.tag)
    end
    local routeParts = {}
    for route, count in pairs(summary.routes) do
        routeParts[#routeParts + 1] = route .. "=" .. count
    end
    table.sort(routeParts)
    line(lines, label, "summary", "scanned=" .. summary.scanned,
         "tagged=" .. summary.tagged, "errors=" .. summary.errors,
         "truncated=" .. stringify(summary.truncated),
         "routes=" .. table.concat(routeParts, ","))
    return summary
end

local function scanUuidMap(lines, label, map, cap)
    local summary = { scanned = 0, errors = 0, truncated = false }
    line(lines, label, "map-type=" .. type(map))
    local ok, err = pcall(function ()
        for key, handle in pairs(map) do
            if summary.scanned >= cap then summary.truncated = true break end
            summary.scanned = summary.scanned + 1
            local okOne, errOne = pcall(function ()
                local handleGuid, route = guidFromHandle(handle)
                if summary.scanned <= 10 then
                    line(lines, label, "sample", summary.scanned,
                         "key=" .. stringify(key), "keyType=" .. type(key),
                         "handleGuid=" .. stringify(handleGuid), "route=" .. route)
                end
                if type(key) ~= "string" and type(handleGuid) ~= "string" then
                    summary.errors = summary.errors + 1
                end
            end)
            if not okOne then
                summary.errors = summary.errors + 1
                if summary.errors <= 3 then line(lines, label, "map-error", errOne) end
            end
        end
    end)
    if not ok then
        summary.errors = summary.errors + 1
        line(lines, label, "iterator-error", err)
    end
    line(lines, label, "summary", "scanned=" .. summary.scanned,
         "errors=" .. summary.errors, "truncated=" .. stringify(summary.truncated))
    return summary
end

local function probeVariable(lines, name, cap)
    local ok, list = call(lines, "variable " .. name, function ()
        return Ext.Vars.GetEntitiesWithVariable(name)
    end)
    if not ok then return end
    local count, errors, truncated = 0, 0, false
    local samples = {}
    local okIter, err = pcall(function ()
        for _, guid in ipairs(list) do
            if count >= cap then truncated = true break end
            count = count + 1
            if count <= 10 then samples[#samples + 1] = stringify(guid) end
        end
    end)
    if not okIter then errors = errors + 1 end
    line(lines, "variable-summary", name, "count=" .. count,
         "errors=" .. errors, "truncated=" .. stringify(truncated),
         "samples=" .. table.concat(samples, ","),
         "iteratorError=" .. (okIter and "nil" or stringify(err)))
    if okIter and count == 0 then
        line(lines, "variable-note", name,
             "empty is INCONCLUSIVE: current ledger backend may be modvar, not host user vars")
    end
end

function IdentityProbeReport(radius, scanCap)
    radius = bounded(radius, DEFAULT_RADIUS, 1, 200)
    scanCap = bounded(scanCap, DEFAULT_CAP, 1, 10000)
    local lines = {}
    line(lines, "# chaos identity probe", "radius=" .. radius,
         "cap=" .. scanCap, "mode=read-only", "vm=server-registered-command")

    for _, name in ipairs({
        "GetAllEntities", "GetAllEntitiesWithComponent", "GetAllEntitiesWithUuid",
        "GetEntitiesAroundPosition", "HandleToUuid", "UuidToHandle",
    }) do apiType(lines, Ext.Entity, name) end
    apiType(lines, Ext.Vars, "GetEntitiesWithVariable")
    apiType(lines, Ext.Timer, "ClockEpoch")
    apiType(lines, Osi, "HasPassive")
    apiType(lines, Osi, "IsTagged")
    call(lines, "clock-epoch", function () return Ext.Timer.ClockEpoch() end)

    local okHost, host = pcall(function () return Osi.GetHostCharacter() end)
    line(lines, "host", "ok=" .. stringify(okHost), "guid=" .. stringify(host))
    local hostValid = okHost and type(host) == "string" and host ~= ""
    if hostValid then
        call(lines, "passive-host-config", function ()
            return Osi.HasPassive(host, "Passive_CHAOS_Config") end)
        call(lines, "passive-host-negative", function ()
            return Osi.HasPassive(host, "CHAOS_NOPE") end)
        call(lines, "tag-host", function () return Osi.IsTagged(host, CHAOS_TAG) end)
    else
        line(lines, "host-controls", "SKIPPED: no valid host")
    end

    local okReg, guids = pcall(function ()
        if type(SpawnedRegistryGuids) ~= "function" then return {} end
        return SpawnedRegistryGuids()
    end)
    if okReg and type(guids) == "table" and #guids > 0 then
        table.sort(guids)
        call(lines, "tag-registry-positive", function ()
            return Osi.IsTagged(guids[1], CHAOS_TAG) end)
        line(lines, "registry-control", "guid=" .. stringify(guids[1]), "count=" .. #guids)
    else
        line(lines, "registry-control", "UNAVAILABLE/EMPTY", "ok=" .. stringify(okReg),
             "value=" .. stringify(guids))
    end

    local okComp, comp = call(lines, "get-all-server-characters", function ()
        return Ext.Entity.GetAllEntitiesWithComponent("ServerCharacter") end)
    if okComp then
        scanHandles(lines, "server-characters", comp, scanCap)
    else
        line(lines, "server-characters", "SKIPPED: call failed")
    end

    if hostValid then
        local okPos, x, y, z = pcall(function () return Osi.GetPosition(host) end)
        if okPos and tonumber(x) and tonumber(y) and tonumber(z) then
            local okAround, around = call(lines, "get-around-position", function ()
                return Ext.Entity.GetEntitiesAroundPosition({ x, y, z }, radius) end)
            if okAround then
                scanHandles(lines, "around-position", around, scanCap)
            else
                line(lines, "around-position", "SKIPPED: call failed")
            end
        else
            line(lines, "around-position", "SKIPPED: bad host position",
                 "ok=" .. stringify(okPos), "x=" .. stringify(x),
                 "y=" .. stringify(y), "z=" .. stringify(z))
        end
    end

    local okMap, map = call(lines, "get-all-with-uuid", function ()
        return Ext.Entity.GetAllEntitiesWithUuid() end)
    if okMap then
        scanUuidMap(lines, "uuid-map", map, scanCap)
    else
        line(lines, "uuid-map", "SKIPPED: call failed")
    end

    for _, name in ipairs({ "ChaosUL_Probe", "ChaosUL_Gear", "ChaosUL_Names", "ChaosUL_Groups" }) do
        probeVariable(lines, name, scanCap)
    end
    line(lines, "# end read-only identity probe")
    return lines
end

Ext.RegisterConsoleCommand("chaos_identityprobe", function (_, arg)
    if not probesEnabled() then log("chaos_identityprobe: probes disabled (PROBES_ENABLED in Common.lua)") return end
    local ok, lines = pcall(IdentityProbeReport, arg)
    if not ok then
        log("chaos_identityprobe: report FAILED -", lines)
        return
    end
    local okW, result = pcall(function ()
        return Ext.IO.SaveFile(REPORT_FILE, table.concat(lines, "\n"))
    end)
    if okW and result == false then okW = false end
    log("chaos_identityprobe:", okW and ("wrote Script Extender/" .. REPORT_FILE)
        or ("write FAILED - " .. stringify(result)), "lines", #lines)
    log("chaos_identityprobe: read-only complete; raw shapes/counts are in the report")
end)

log("IdentityProbe.lua loaded (!chaos_identityprobe [radius] - read-only server enumeration)")
