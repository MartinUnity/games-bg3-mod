-- Read-only, file-based spawn registry dump (owner-approved 2026-12-30).
-- !chaos_log writes Script Extender/Chaos_spawn_log.txt; the console gets only a summary.
-- The report is a union of our registries/ledgers, NOT a world iterator: tag-only orphans
-- need !chaos_identityprobe. Mutable HP/abilities/statuses/gear are read LIVE at dump time;
-- remembered names and group IDs are labelled as ledger evidence, not leader/boss proof.

local REPORT_FILE = "Chaos_spawn_log.txt"
local ABILITIES = { "Strength", "Dexterity", "Constitution", "Intelligence", "Wisdom", "Charisma" }
local STATUSES = { "CHAOS_HUMANOID_HP_GUARD", "HEALTHBOOST_HARDCORE", "CHAOS_HONOUR_BOOST" }
local SPELL_CAP = 40

local function stringify(value)
    local ok, text = pcall(tostring, value)
    if ok then return text end
    return "<" .. type(value) .. ">"
end

local function clean(value)
    local text = stringify(value)
    text = text:gsub("\r", "\\r"):gsub("\n", "\\n"):gsub("\t", "\\t")
    return text
end

-- Varargs are counted explicitly so a successful nil read remains the text "nil" rather
-- than disappearing from the middle of a row.
local function row(lines, kind, ...)
    local parts = { kind }
    for i = 1, select("#", ...) do
        parts[#parts + 1] = clean(select(i, ...))
    end
    lines[#lines + 1] = table.concat(parts, "\t")
end

local function read1(fn)
    local ok, value = pcall(fn)
    if not ok then return "ERR:" .. stringify(value) end
    return stringify(value)
end

local function sortedKeys(map)
    local out = {}
    for key in pairs(map) do out[#out + 1] = tostring(key) end
    table.sort(out)
    return out
end

local function joined(map)
    return table.concat(sortedKeys(map), ",")
end

local function rawOf(value)
    if type(value) == "nil" then return nil end
    local text = stringify(value)
    if text == "" or text == "nil" then return nil end
    if type(RawGuid) ~= "nil" then
        local ok, raw = pcall(RawGuid, value)
        if ok and type(raw) ~= "nil" and stringify(raw) ~= "" then return stringify(raw) end
    end
    return text:match("([0-9a-fA-F][0-9a-fA-F%-]+)$") or text
end

local function callExport(name)
    local fn = _G[name]
    if type(fn) == "nil" then return nil, name .. " unavailable" end
    return fn()
end

local function entityFor(guid)
    local ok, ent = pcall(function () return Ext.Entity.Get(guid) end)
    if not ok then return nil, "ERR:" .. stringify(ent) end
    if type(ent) == "nil" then return nil, "nil" end
    return ent, nil
end

local function componentField(ent, component, field)
    local ok, comp = pcall(function () return ent:GetComponent(component) end)
    if not ok then return "ERR:" .. stringify(comp) end
    if type(comp) == "nil" then return "nil" end
    return read1(function () return comp[field] end)
end

local function positionRead(guid, deadOk, dead)
    -- GetPosition can return true,nil for a dead/reaped actor. Do not even issue the read
    -- after a positive IsDead; otherwise preserve all three raw values in the report.
    if deadOk and (tonumber(dead) == 1 or dead == true) then return "SKIPPED:dead" end
    local ok, x, y, z = pcall(function () return Osi.GetPosition(guid) end)
    if not ok then return "ERR:" .. stringify(x) end
    if tonumber(x) and tonumber(y) and tonumber(z) then
        return string.format("%.3f,%.3f,%.3f", tonumber(x), tonumber(y), tonumber(z))
    end
    return "INVALID:x=" .. stringify(x) .. ",y=" .. stringify(y) .. ",z=" .. stringify(z)
end

local function spellbookRead(ent)
    if type(ent) == "nil" then return "UNAVAILABLE:entity" end
    local ok, book = pcall(function () return ent:GetComponent("SpellBook") end)
    if not ok then return "ERR:" .. stringify(book) end
    if type(book) == "nil" then return "nil" end
    local okS, spells = pcall(function () return book.Spells end)
    if not okS then return "ERR:" .. stringify(spells) end
    if type(spells) == "nil" then return "nil" end
    local seen, values = {}, {}
    local truncated = false
    local okIter, err = pcall(function ()
        for _, spell in pairs(spells) do
            local uuid = read1(function () return spell.SpellUUID end)
            local prototype = read1(function () return spell.Id.Prototype end)
            local text = uuid .. ":" .. prototype
            if not seen[text] then
                if #values >= SPELL_CAP then truncated = true break end
                seen[text] = true
                values[#values + 1] = text
            end
        end
    end)
    if not okIter then return "ERR:" .. stringify(err) end
    table.sort(values)
    return table.concat(values, ",") .. (truncated and ",..." or "")
end

-- OBS034 live SE v33: character stat objects expose DefaultBoosts and Passives, but
-- reading Boosts raises "Property does not exist: stats::Object::Boosts". Keep the
-- report column stable with an explicit marker instead of probing an invalid property.
local CHARACTER_BOOSTS_FIELD = "NOT_APPLICABLE:character-stat"

local function statsRead(statOk, stat)
    if not statOk or type(stat) == "nil" or stringify(stat) == "" then
        return "UNAVAILABLE:stat", "UNAVAILABLE:stat", "UNAVAILABLE:stat", 0
    end
    local ok, entry = pcall(function () return Ext.Stats.Get(stat) end)
    if not ok then
        local err = "ERR:" .. stringify(entry)
        return err, err, err, 1
    end
    if type(entry) == "nil" then return "NO_ENTRY", "NO_ENTRY", "NO_ENTRY", 0 end
    local defaultBoosts = read1(function () return entry.DefaultBoosts end)
    local passives = read1(function () return entry.Passives end)
    local errors = 0
    for _, value in ipairs({ defaultBoosts, passives }) do
        if type(value) == "string" and value:sub(1, 4) == "ERR:" then
            errors = errors + 1
        end
    end
    return defaultBoosts, CHARACTER_BOOSTS_FIELD, passives, errors
end

local function groupLedgerRead()
    if type(LedgerReadOnly) == "nil" then return nil, "LedgerReadOnly unavailable" end
    local ok, available, entries, note = pcall(LedgerReadOnly, "ChaosGroups")
    if not ok then return nil, stringify(available) end
    if not available then return nil, stringify(note or entries) end
    return entries, note
end

-- Build the complete report as plain strings. Every collector is isolated: a broken or
-- unavailable ledger is reported and never prevents the remaining sources being dumped.
function IdentityLogReport()
    local meta, body = {}, {}
    local records, sourceRefs, sourceUnique, sourceSkipped = {}, {}, {}, {}
    local sourceStatus, sourceNotes, names, templates, warnings = {}, {}, {}, {}, {}
    local gearRows = 0
    local statReadErrors = 0

    local hostOk, host = pcall(function () return Osi.GetHostCharacter() end)
    local hostRaw = hostOk and rawOf(host) or nil

    local function source(label)
        if type(sourceRefs[label]) == "nil" then
            sourceRefs[label] = 0
            sourceUnique[label] = {}
            sourceSkipped[label] = 0
            sourceStatus[label] = "ok"
        end
    end

    local function add(value, label, group)
        source(label)
        sourceRefs[label] = sourceRefs[label] + 1
        local raw = rawOf(value)
        if not raw then
            sourceSkipped[label] = sourceSkipped[label] + 1
            warn(label, "empty/invalid GUID")
            return nil
        end
        if hostRaw and raw == hostRaw then
            sourceSkipped[label] = sourceSkipped[label] + 1
            return nil
        end
        local rec = records[raw]
        if not rec then
            rec = { aliases = {}, sources = {}, groups = {} }
            records[raw] = rec
        end
        local original = stringify(value)
        rec.aliases[raw] = true
        rec.aliases[original] = true
        rec.sources[label] = true
        sourceUnique[label][raw] = true
        if group and stringify(group) ~= "" then rec.groups[group] = true end
        return raw
    end

    local function addName(value, label, name)
        local raw = add(value, label)
        if raw then names[#names + 1] = { guid = raw, source = label, name = stringify(name) } end
    end

    local function addTemplate(value, label, template)
        local raw = add(value, label)
        if raw then
            templates[#templates + 1] = { guid = raw, source = label, template = stringify(template) }
        end
    end

    local function warn(label, text)
        -- Keep the label delimiter literal while escaping tabs/newlines in the payload.
        warnings[#warnings + 1] = stringify(label) .. "\t" .. clean(text)
    end

    local function collect(label, fn, handler)
        source(label)
        local ok, result, note = pcall(fn)
        if not ok then
            sourceStatus[label] = "ERROR"
            sourceNotes[label] = stringify(result)
            return
        end
        if type(note) ~= "nil" and stringify(note) ~= "" then sourceNotes[label] = stringify(note) end
        if type(result) ~= "table" then
            sourceStatus[label] = "UNAVAILABLE"
            sourceNotes[label] = stringify(note or result)
            return
        end
        local okH, err = pcall(handler, result)
        if not okH then
            sourceStatus[label] = "ERROR"
            sourceNotes[label] = stringify(err)
        end
    end

    local function simple(label, exportName)
        collect(label, function () return callExport(exportName) end, function (list)
            for _, guid in ipairs(list) do add(guid, label) end
        end)
    end

    -- In-memory and persistent sources are intentionally separate labels. In particular,
    -- name-ledger is not a leaders filter: FlavorNameFix writes ordinary renamed mobs there.
    simple("registry", "SpawnedRegistryGuids")
    simple("nemesis", "NemesisGuidsSnapshot")
    simple("gear-ledger", "GearLedgerOwnersReadOnly")

    collect("spawn-names", function () return callExport("SpawnNameEntries") end, function (list)
        for _, entry in ipairs(list) do
            if type(entry) == "table" and entry.guid then
                addName(entry.guid, "spawn-names", entry.name)
            else
                warn("spawn-names", "malformed entry")
            end
        end
    end)

    collect("name-ledger", function () return callExport("LeaderNameEntries") end, function (list)
        for _, entry in ipairs(list) do
            if type(entry) == "table" and entry.guid then
                addName(entry.guid, "name-ledger", entry.name)
            elseif type(entry) == "table" and entry.malformed then
                warn("name-ledger", "malformed: " .. stringify(entry.malformed))
            else
                warn("name-ledger", "malformed entry")
            end
        end
    end)

    collect("persistence-probe", function () return callExport("ProbeSpawnEntries") end, function (list)
        for _, entry in ipairs(list) do
            if type(entry) == "table" and entry.guid then
                addTemplate(entry.guid, "persistence-probe", entry.template)
            elseif type(entry) == "table" and entry.malformed then
                warn("persistence-probe", "malformed: " .. stringify(entry.malformed))
            else
                warn("persistence-probe", "malformed entry")
            end
        end
    end)

    collect("wild-groups", function () return callExport("WildGroupsSnapshot") end, function (list)
        for _, group in ipairs(list) do
            if type(group) == "table" and type(group.members) == "table" then
                local id = group.id and ("wild:" .. stringify(group.id)) or nil
                for _, guid in ipairs(group.members) do add(guid, "wild-groups", id) end
            else
                warn("wild-groups", "malformed group")
            end
        end
    end)

    collect("wild-group-ledger", groupLedgerRead, function (list)
        for _, line in ipairs(list) do
            local id, _, _, _, members = tostring(line):match("^(%d+)|(%d+)|(%d+)|([^|]*)|(.+)$")
            if id then
                for guid in tostring(members):gmatch("[^,]+") do
                    add(guid, "wild-group-ledger", "wild:" .. id)
                end
            else
                warn("wild-group-ledger", "malformed: " .. stringify(line))
            end
        end
    end)

    meta[#meta + 1] = "# chaos spawn log v1"
    meta[#meta + 1] = "# read-only registry union; game/ledger state untouched (only this report + mod log written)"
    meta[#meta + 1] = "# scope: registered/ledger GUIDs only; tag-only world actors require !chaos_identityprobe"
    meta[#meta + 1] = "# mutable HP/abilities/statuses/gear/spells are LIVE reads at dump time"
    meta[#meta + 1] = "# name-ledger and spawn-names are naming evidence, NOT leader/boss role proof"
    meta[#meta + 1] = "# creation-template rows are ledger metadata; record rootTemplate is a LIVE entity read"
    meta[#meta + 1] = "# tabs separate fields; \\t \\r \\n in values are escaped"
    row(meta, "host", hostOk and stringify(host) or ("ERR:" .. stringify(host)), hostRaw or "nil", "skipped")

    local labels = sortedKeys(sourceRefs)
    for _, label in ipairs(labels) do
        row(meta, "source", label, sourceStatus[label] or "ok", sourceRefs[label] or 0,
            #sortedKeys(sourceUnique[label] or {}), sourceSkipped[label] or 0,
            sourceNotes[label] or "")
    end
    table.sort(warnings)
    for _, warning in ipairs(warnings) do
        local label, text = warning:match("^([^\t]+)\t(.*)$")
        row(meta, "warning", label or "general", text or warning)
    end

    table.sort(names, function (a, b)
        if a.guid ~= b.guid then return a.guid < b.guid end
        if a.source ~= b.source then return a.source < b.source end
        return a.name < b.name
    end)
    local previousName = nil
    local nameCount = 0
    for _, entry in ipairs(names) do
        local key = entry.guid .. "\30" .. entry.source .. "\30" .. entry.name
        if key ~= previousName then
            row(body, "name", entry.guid, entry.source, entry.name)
            nameCount = nameCount + 1
            previousName = key
        end
    end

    table.sort(templates, function (a, b)
        if a.guid ~= b.guid then return a.guid < b.guid end
        if a.source ~= b.source then return a.source < b.source end
        return a.template < b.template
    end)
    local previousTemplate = nil
    local templateCount = 0
    for _, entry in ipairs(templates) do
        local key = entry.guid .. "\30" .. entry.source .. "\30" .. entry.template
        if key ~= previousTemplate then
            row(body, "creation-template", entry.guid, entry.source, entry.template)
            templateCount = templateCount + 1
            previousTemplate = key
        end
    end

    local recordCount = 0
    for _, guid in ipairs(sortedKeys(records)) do
        recordCount = recordCount + 1
        local rec = records[guid]
        local statOk, stat = pcall(function () return Osi.GetStatString(guid) end)
        local statText = statOk and stringify(stat) or ("ERR:" .. stringify(stat))
        local level = read1(function () return Osi.GetLevel(guid) end)
        local race = read1(function () return Osi.GetRace(guid, 0) end)
        local deadOk, dead = pcall(function () return Osi.IsDead(guid) end)
        local deadText = deadOk and stringify(dead) or ("ERR:" .. stringify(dead))
        local hp = read1(function () return Osi.GetHitpoints(guid) end)
        local maxhp = read1(function () return Osi.GetMaxHitpoints(guid) end)
        local ent, entErr = entityFor(guid)
        local root, templateType, statsId, entityLevel, displayName, spells
        if ent then
            root = componentField(ent, "OriginalTemplate", "OriginalTemplate")
            templateType = componentField(ent, "OriginalTemplate", "TemplateType")
            statsId = componentField(ent, "Data", "StatsId")
            entityLevel = componentField(ent, "EocLevel", "Level")
            displayName = read1(function () return ent.DisplayName.Name:Get() end)
            spells = spellbookRead(ent)
        else
            root, templateType, statsId = "UNAVAILABLE:entity", "UNAVAILABLE:entity", "UNAVAILABLE:entity"
            entityLevel, displayName = "UNAVAILABLE:entity", "UNAVAILABLE:entity"
            spells = "UNAVAILABLE:entity"
        end
        local abilityValues = {}
        for _, ability in ipairs(ABILITIES) do
            abilityValues[#abilityValues + 1] = read1(function () return Osi.GetAbility(guid, ability) end)
        end
        local tag = read1(function () return Osi.IsTagged(guid, "CHAOS_Spawn") end)
        local statusValues = {}
        for _, status in ipairs(STATUSES) do
            statusValues[#statusValues + 1] = read1(function () return Osi.HasActiveStatus(guid, status) end)
            statusValues[#statusValues + 1] = read1(function () return Osi.HasAppliedStatus(guid, status) end)
        end
        local fields = { "record", guid, joined(rec.sources), joined(rec.aliases), joined(rec.groups),
            statText, level, entityLevel, race, deadText, hp, maxhp, root, templateType, statsId,
            displayName, positionRead(guid, deadOk, dead) }
        for _, value in ipairs(abilityValues) do fields[#fields + 1] = value end
        fields[#fields + 1] = tag
        for _, value in ipairs(statusValues) do fields[#fields + 1] = value end
        fields[#fields + 1] = ent and "ok" or ("ERR:" .. stringify(entErr))
        row(body, table.unpack(fields))
        row(body, "spells", guid, spells)

        local defaultBoosts, boostsField, passives, statErrors = statsRead(statOk, stat)
        statReadErrors = statReadErrors + statErrors
        row(body, "stats", guid, statText, defaultBoosts, boostsField, passives)

        local okGear, gear, gearErr = pcall(function ()
            if type(GearSnapshot) == "nil" then return nil, "GearSnapshot unavailable" end
            return GearSnapshot(guid)
        end)
        if not okGear or type(gear) ~= "table" then
            row(body, "gear", guid, "<snapshot>", "", "", "ERROR",
                stringify(gearErr or gear))
            gearRows = gearRows + 1
        else
            for _, item in ipairs(gear) do
                gearRows = gearRows + 1
                if type(item) == "table" then
                    local state = item.error and "error" or (item.empty and "empty" or "item")
                    row(body, "gear", guid, item.slot, item.item or "", item.template or "",
                        state, item.error or item.templateError or "")
                else
                    row(body, "gear", guid, "<row>", "", "", "ERROR", stringify(item))
                end
            end
        end
    end

    row(meta, "summary", "records=" .. recordCount, "names=" .. nameCount,
        "templates=" .. templateCount, "gearRows=" .. gearRows, "warnings=" .. #warnings,
        "statReadErrors=" .. statReadErrors)
    local lines = {}
    for _, line in ipairs(meta) do lines[#lines + 1] = line end
    for _, line in ipairs(body) do lines[#lines + 1] = line end
    return lines
end

Ext.RegisterConsoleCommand("chaos_log", function (_, arg)
    local option = tostring(arg or ""):lower()
    if option ~= "" and option ~= "all" then
        log("chaos_log: usage !chaos_log [all]; no leaders filter is inferred from name-ledger")
        return
    end
    local ok, lines = pcall(IdentityLogReport)
    if not ok then
        log("chaos_log: report FAILED -", stringify(lines))
        return
    end
    local okW, result = pcall(function ()
        return Ext.IO.SaveFile(REPORT_FILE, table.concat(lines, "\n"))
    end)
    if okW and result == false then okW = false end
    local summary = "lines=" .. #lines
    for _, line in ipairs(lines) do
        if line:match("^summary\t") then summary = line break end
    end
    log("chaos_log:", okW and ("wrote Script Extender/" .. REPORT_FILE)
        or ("write FAILED - " .. stringify(result)), summary)
end)

log("IdentityLog.lua loaded (!chaos_log - read-only GUID registry dump to " .. REPORT_FILE .. ")")
