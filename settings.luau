--!nonstrict
-- Dedicated Settings Panel ([[panel]] id = "settings").
-- Opened by right-clicking "Status Window" in the taskbar so the main Status Window stays clean.
-- Allows customizing, renaming, adding, removing, and resetting real-life stats.

local Rpg = require("./lib/rpg.luau")
local Storage = require("./lib/storage.luau")
local Theme = require("./lib/theme.luau")

local formSeq = 1
local playerNameSeq = 1
local playerNameDraft = ""
local playerNameMsg = ""
local editingKey = nil
local codeDraft = ""
local nameDraft = ""
local statusMsg = ""
local statusIsErr = false

local render -- forward declaration

local function savePlayerName(raw)
    local trimmed = string.gsub(tostring(raw or playerNameDraft or ""), "^%s*(.-)%s*$", "%1")
    if trimmed == "" then
        playerNameMsg = "Name cannot be empty."
        render()
        return
    end
    Storage.mutate(function(s)
        s.playerName = trimmed
        s.customNameSet = true
        return {}
    end)
    playerNameDraft = trimmed
    playerNameMsg = "Saved as " .. trimmed
    playerNameSeq = playerNameSeq + 1
    render()
end

local function clearEditor()
    editingKey = nil
    codeDraft = ""
    nameDraft = ""
    formSeq = formSeq + 1
end

local function submitForm()
    local ok, msg
    if editingKey then
        Storage.mutate(function(s)
            ok, msg = Rpg.updateStat(s, editingKey, codeDraft, nameDraft)
            return {}
        end)
    else
        Storage.mutate(function(s)
            ok, msg = Rpg.addStat(s, codeDraft, nameDraft)
            return {}
        end)
    end
    statusMsg = msg or ""
    statusIsErr = not ok
    if ok then
        clearEditor()
    end
    render()
end

render = function()
    local state = Storage.load()
    local t = Theme.get()
    local defs = Rpg.getStatDefs(state)

    local listNodes = {}
    for _, sd in ipairs(defs) do
        local key = sd.key
        local val = state.stats[key] or 1
        local isEditing = (editingKey == key)

        local actionBtns = {
            Theme.button(t, {
                text = isEditing and "Editing" or "Edit",
                variant = isEditing and "primary" or "default",
                compact = true,
                onClick = function()
                    editingKey = key
                    codeDraft = key
                    nameDraft = sd.name
                    statusMsg = ""
                    formSeq = formSeq + 1
                    render()
                end,
            }),
        }
        if #defs > 1 then
            table.insert(actionBtns, Theme.button(t, {
                text = "✕",
                variant = "danger",
                width = 30,
                compact = true,
                tooltip = "Remove " .. sd.name,
                onClick = function()
                    local ok, msg
                    Storage.mutate(function(s)
                        ok, msg = Rpg.removeStat(s, key)
                        return {}
                    end)
                    if editingKey == key then clearEditor() end
                    statusMsg = msg or ""
                    statusIsErr = not ok
                    render()
                end,
            }))
        end

        table.insert(listNodes, ui.row({
            fill = isEditing and t.cardFillStrong or t.cardFill,
            border = isEditing and t.accent or t.cardBorder,
            borderWidth = 1,
            radius = t.cardRadius,
            paddingH = 10,
            paddingV = 7,
            gap = 8,
            align = "center",
            justify = "space_between",
        }, {
            ui.row({ gap = 8, align = "center", flexGrow = 1 }, {
                ui.label({ text = key, fontSize = 13, fontWeight = "bold", color = t.accent }),
                ui.label({ text = sd.name, fontSize = 13, color = t.textBright }),
                ui.label({ text = "Lv." .. tostring(val), fontSize = 11, color = t.muted }),
            }),
            ui.row({ gap = 6, align = "center" }, actionBtns),
        }))
    end

    local formButtons = {
        Theme.button(t, {
            text = editingKey and "Save Stat" or "Add Stat",
            variant = "primary",
            flexGrow = 1,
            onClick = submitForm,
        }),
    }
    if editingKey then
        table.insert(formButtons, Theme.button(t, {
            text = "Cancel",
            onClick = function()
                clearEditor()
                statusMsg = ""
                render()
            end,
        }))
    end

    local formChildren = {
        ui.label({
            text = editingKey and ("EDIT STAT [" .. editingKey .. "]") or "+ ADD CUSTOM STAT",
            fontSize = 12,
            fontWeight = "bold",
            color = t.accent,
        }),
        ui.row({ gap = 8, align = "center" }, {
            Theme.input(t, {
                key = "stat_code_" .. tostring(formSeq),
                value = codeDraft,
                placeholder = "Code (auto)",
                width = 110,
                onChange = function(v) codeDraft = v end,
                onSubmit = function(v)
                    codeDraft = v
                    submitForm()
                end,
            }),
            Theme.input(t, {
                key = "stat_name_" .. tostring(formSeq),
                value = nameDraft,
                placeholder = "Name (e.g., Articulate, Finance)...",
                flexGrow = 1,
                onChange = function(v) nameDraft = v end,
                onSubmit = function(v)
                    nameDraft = v
                    submitForm()
                end,
            }),
        }),
        ui.label({
            text = "Tip: Leave Code empty to auto-generate 3 letters from Name.",
            fontSize = 10,
            color = t.muted,
        }),
        ui.row({ gap = 8 }, formButtons),
    }

    if statusMsg ~= "" then
        table.insert(formChildren, ui.label({
            text = statusMsg,
            fontSize = 11,
            fontWeight = "bold",
            color = statusIsErr and t.danger or t.success,
        }))
    end

    local currentView = (state.statsView == "radar") and "radar" or "bars"

    local nameCardChildren = {
        ui.label({ text = "PLAYER NAME", fontSize = 12, fontWeight = "bold", color = t.accent }),
        ui.row({ gap = 8, align = "center" }, {
            Theme.input(t, {
                key = "settings_player_name_" .. tostring(playerNameSeq),
                value = state.playerName or "Player",
                placeholder = "Enter player name...",
                flexGrow = 1,
                onChange = function(v) playerNameDraft = v end,
                onSubmit = function(v) savePlayerName(v) end,
            }),
            Theme.button(t, {
                text = "Save",
                variant = "primary",
                width = 68,
                onClick = function() savePlayerName(playerNameDraft) end,
            }),
        }),
    }
    if playerNameMsg ~= "" then
        table.insert(nameCardChildren, ui.label({
            text = playerNameMsg,
            fontSize = 11,
            fontWeight = "bold",
            color = (playerNameMsg == "Name cannot be empty.") and t.danger or t.success,
        }))
    end

    local scrollChildren = {
        -- Player Name Card
        ui.column({
            fill = t.cardFillStrong,
            border = t.cardBorder,
            borderWidth = 1,
            radius = t.cardRadius,
            padding = 12,
            gap = 8,
        }, nameCardChildren),

        -- Stats View Mode Switcher (Bars vs Radar Web)
        ui.column({
            fill = t.cardFillStrong,
            border = t.cardBorder,
            borderWidth = 1,
            radius = t.cardRadius,
            padding = 12,
            gap = 8,
        }, {
            ui.row({ justify = "space_between", align = "center" }, {
                ui.label({ text = "STATS DISPLAY VIEW", fontSize = 12, fontWeight = "bold", color = t.accent }),
                ui.label({
                    text = (currentView == "radar") and "Radar Web" or "Progress Bars",
                    fontSize = 11,
                    color = t.muted,
                }),
            }),
            ui.row({ gap = 8 }, {
                Theme.button(t, {
                    text = "Bars View",
                    variant = (currentView == "bars") and "primary" or "default",
                    flexGrow = 1,
                    onClick = function()
                        Storage.mutate(function(s)
                            s.statsView = "bars"
                            return {}
                        end)
                        render()
                    end,
                }),
                Theme.button(t, {
                    text = "Radar View",
                    variant = (currentView == "radar") and "primary" or "default",
                    flexGrow = 1,
                    onClick = function()
                        Storage.mutate(function(s)
                            s.statsView = "radar"
                            return {}
                        end)
                        render()
                    end,
                }),
            }),
        }),

        ui.row({ justify = "space_between", align = "center" }, {
            ui.label({ text = "CUSTOM STATS (" .. tostring(#defs) .. ")", fontSize = 12, fontWeight = "bold", color = t.accent }),
            Theme.button(t, {
                text = "Reset Defaults",
                compact = true,
                onClick = function()
                    local ok, msg
                    Storage.mutate(function(s)
                        ok, msg = Rpg.resetDefaultStats(s)
                        return {}
                    end)
                    clearEditor()
                    statusMsg = msg or ""
                    statusIsErr = not ok
                    render()
                end,
            }),
        }),
    }

    for _, row in ipairs(listNodes) do
        table.insert(scrollChildren, row)
    end

    table.insert(scrollChildren, ui.column({
        fill = t.cardFillStrong,
        border = t.cardBorder,
        borderWidth = 1,
        radius = t.cardRadius,
        padding = 12,
        gap = 8,
    }, formChildren))

    table.insert(scrollChildren, ui.label({
        text = "Theme, Penalties & Alert Banners: Middle-click 'Status Window' on bar.",
        fontSize = 10,
        color = t.muted,
    }))

    local framed = Theme.wrapFrame(t, {
        isPanel = true,
        height = 556,
        paddingH = 14,
        paddingV = 10,
        gap = 8,
    }, {
        ui.row({ justify = "space_between", align = "center" }, {
            ui.label({ text = "[ SETTINGS ]", fontSize = 15, fontWeight = "bold", color = t.textBright }),
            ui.label({ text = "Status Window", fontSize = 11, color = t.muted }),
        }),
        ui.scroll({ height = 468, flexGrow = 1 }, {
            ui.column({ gap = 8 }, scrollChildren),
        }),
    })

    panel.render(framed)
end

noctalia.state.watch("rev", function()
    render()
end)

function onOpen()
    local st = Storage.load()
    playerNameDraft = st.playerName or "Player"
    playerNameMsg = ""
    playerNameSeq = playerNameSeq + 1
    statusMsg = ""
    render()
end

function onClose()
    clearEditor()
end
