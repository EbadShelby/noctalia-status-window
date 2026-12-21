--!nonstrict
-- Interactive Quest & Profile Manager Panel ([[panel]]).
-- Tabs: STATUS | DAILY | HABITS

local Rpg = require("./lib/rpg.luau")
local Storage = require("./lib/storage.luau")
local Theme = require("./lib/theme.luau")

local activeTab = "status"

-- Form drafts (inputs are uncontrolled -> bump formSeq to clear input fields after submit)
local formSeq = 1
local dailyTitle = ""
local dailyStat = "DIS"
local dailyRank = "C"

local habitTitle = ""
local habitStat = "BDY"
local habitRank = "E"

-- Async radar chart PNG cache state
local radarSeq = 0
local radarImagePath = nil
local lastRadarSig = nil
local pendingRadarSig = nil

local render -- forward declaration

local function ensureRadarImage(state, t)
    local defs = Rpg.getStatDefs(state)
    if state.statsView ~= "radar" or #defs < 3 then
        return
    end

    local mode = t.isManhwa and "manhwa_cyan" or "noctalia"
    local accentHex = t.isManhwa and "#00E0FF" or (noctalia.getColor("primary") or "#89B4FA")
    local textHex = t.isManhwa and "#FFFFFF" or (noctalia.getColor("on_surface") or "#EBFBFF")
    local mutedHex = t.isManhwa and "#96DAF8" or (noctalia.getColor("on_surface_variant") or "#A0B0C8")

    local items = {}
    local sigParts = { mode, accentHex, textHex }
    for _, sd in ipairs(defs) do
        local v = state.stats[sd.key] or 1
        local p = state.statProgress[sd.key] or 0
        table.insert(items, { key = sd.key, name = sd.name, value = v, progress = p })
        table.insert(sigParts, sd.key .. ":" .. sd.name .. ":" .. tostring(v) .. ":" .. tostring(p))
    end
    local sig = table.concat(sigParts, "|")
    if sig == lastRadarSig or sig == pendingRadarSig then
        return
    end

    local pluginDir = noctalia.pluginDir()
    if not pluginDir then return end
    local scriptPath = pluginDir .. "/scripts/render_radar.py"
    radarSeq = radarSeq + 1
    local outPath = noctalia.pluginDataDir() .. "/radar_" .. tostring(radarSeq) .. ".png"
    local dataJson = noctalia.json.encode(items)
    pendingRadarSig = sig

    noctalia.runAsync({
        "python3", scriptPath,
        "--data", dataJson,
        "--out", outPath,
        "--mode", mode,
        "--accent", accentHex,
        "--text", textHex,
        "--muted", mutedHex,
    }, function(res)
        if pendingRadarSig == sig then
            pendingRadarSig = nil
        end
        if res and res.exitCode == 0 then
            radarImagePath = outPath
            lastRadarSig = sig
            render()
        end
    end)
end

local function statPickerRow(state, selected, onPick, t)
    local defs = Rpg.getStatDefs(state)
    local rows = {}
    local current = {}
    for _, sd in ipairs(defs) do
        local key = sd.key
        table.insert(current, Theme.button(t, {
            text = key,
            tooltip = sd.name,
            variant = (selected == key) and "primary" or "default",
            compact = true,
            flexGrow = 1,
            onClick = function()
                onPick(key)
                render()
            end,
        }))
        if #current >= 5 then
            table.insert(rows, ui.row({ gap = 6, align = "center" }, current))
            current = {}
        end
    end
    if #current > 0 then
        table.insert(rows, ui.row({ gap = 6, align = "center" }, current))
    end
    if #rows == 1 then
        return rows[1]
    end
    return ui.column({ gap = 6 }, rows)
end

local function difficultyPicker(selected, onPick, t)
    local row1, row2 = {}, {}
    for i, r in ipairs(Rpg.DIFFICULTY_RANKS) do
        local isSel = (selected == r)
        local rs = Theme.rankStyle(r)
        local opts = {
            text = r,
            variant = isSel and "primary" or "default",
            compact = true,
            flexGrow = 1,
            customFill = isSel and rs.activeFill or rs.fill,
            customBorder = isSel and rs.activeBorder or rs.border,
            customText = isSel and "#FFFFFF" or rs.text,
            onClick = function()
                onPick(r)
                render()
            end,
        }
        local btn = Theme.button(t, opts)
        if i <= 4 then
            table.insert(row1, btn)
        else
            table.insert(row2, btn)
        end
    end
    return ui.column({ gap = 6 }, {
        ui.row({ justify = "space_between", align = "center" }, {
            ui.label({ text = "DIFFICULTY", fontSize = 10, fontWeight = "bold", color = t.muted }),
            Theme.rankPill(t, selected, tostring(selected) .. "-RANK", true),
        }),
        ui.row({ gap = 6 }, row1),
        ui.row({ gap = 6 }, row2),
    })
end

local function buildStatusTab(state, t)
    local needed = Rpg.xpNeeded(state.level)
    local xpPct = math.min(1, (state.xp or 0) / math.max(1, needed))
    local rank = Rpg.rankForLevel(state.level)
    local done, total = Rpg.dailyProgress(state)

    local defs = Rpg.getStatDefs(state)
    local useRadar = (state.statsView == "radar") and (#defs >= 3)

    if useRadar then
        ensureRadarImage(state, t)
    end

    local statRows = {}
    if not useRadar then
        for _, sd in ipairs(defs) do
            local key = sd.key
            local val = state.stats[key] or 1
            local statXp = state.statProgress[key] or 0
            local prog = statXp / 30

            table.insert(statRows, ui.column({
                fill = t.cardFill,
                border = t.cardBorder,
                borderWidth = 1,
                radius = t.cardRadius,
                paddingH = 12,
                paddingV = 6,
                gap = 4,
            }, {
                ui.row({ justify = "space_between", align = "center" }, {
                    ui.row({ gap = 8, align = "center" }, {
                        ui.label({ text = key, fontSize = 14, fontWeight = "bold", color = t.accent }),
                        ui.label({ text = sd.name, fontSize = 12, color = t.muted }),
                    }),
                    ui.row({ gap = 8, align = "center" }, {
                        ui.label({
                            text = tostring(statXp) .. "/30",
                            fontSize = 11,
                            color = t.muted,
                        }),
                        ui.label({
                            text = tostring(val),
                            fontSize = 18,
                            fontWeight = "bold",
                            color = t.textBright,
                        }),
                    }),
                }),
                ui.progress({
                    progress = math.min(1, prog),
                    fill = t.xpFill,
                    track = t.track,
                    height = 4,
                    radius = 2,
                }),
            }))
        end
    else
        -- Glowing Radar Chart Card
        local radarContent
        if radarImagePath then
            radarContent = ui.image({
                path = radarImagePath,
                width = 410,
                height = 278,
                fit = "contain",
            })
        else
            radarContent = ui.label({
                text = "Generating stat web...",
                fontSize = 12,
                color = t.muted,
            })
        end

        table.insert(statRows, ui.column({
            fill = t.cardFill,
            border = t.cardBorder,
            borderWidth = 1,
            radius = t.cardRadius,
            paddingH = 8,
            paddingV = 6,
            align = "center",
            justify = "center",
            minHeight = 286,
        }, { radarContent }))

        -- Compact progress pills underneath so you still see exact XP toward +1 on each stat
        local pillRows = {}
        local rowBuf = {}
        for _, sd in ipairs(defs) do
            local statXp = state.statProgress[sd.key] or 0
            table.insert(rowBuf, ui.row({
                fill = t.cardFill,
                border = t.cardBorder,
                borderWidth = 1,
                radius = t.cardRadius,
                paddingH = 7,
                paddingV = 4,
                gap = 4,
                align = "center",
                justify = "center",
                flexGrow = 1,
            }, {
                ui.label({ text = sd.key, fontSize = 10, fontWeight = "bold", color = t.accent }),
                ui.label({ text = tostring(statXp) .. "/30", fontSize = 10, color = t.muted }),
            }))
            if #rowBuf >= 5 then
                table.insert(pillRows, ui.row({ gap = 5 }, rowBuf))
                rowBuf = {}
            end
        end
        if #rowBuf > 0 then
            table.insert(pillRows, ui.row({ gap = 5 }, rowBuf))
        end
        for _, pr in ipairs(pillRows) do
            table.insert(statRows, pr)
        end
    end

    local statusChildren = {
        -- Player Header Card
        ui.column({
            fill = t.cardFillStrong,
            border = t.cardBorder,
            borderWidth = 1,
            radius = t.cardRadius,
            padding = 12,
            gap = 8,
        }, {
            ui.row({ justify = "space_between", align = "center" }, {
                ui.column({ gap = 4, align = "start" }, {
                    ui.label({
                        text = state.playerName or "Player",
                        fontSize = 18,
                        fontWeight = "bold",
                        color = t.textBright,
                    }),
                    Theme.rankPill(t, rank, rank .. "-RANK", false),
                }),
                ui.label({
                    text = "LV. " .. tostring(state.level),
                    fontSize = 20,
                    fontWeight = "bold",
                    color = t.accent,
                }),
            }),
            ui.progress({
                progress = xpPct,
                fill = t.xpFill,
                track = t.track,
                height = 8,
                radius = 3,
            }),
            ui.row({ justify = "space_between", align = "center" }, {
                ui.label({
                    text = "XP " .. tostring(state.xp or 0) .. " / " .. tostring(needed),
                    fontSize = 11,
                    color = t.muted,
                }),
                ui.label({
                    text = state.fatigued and "[STATUS: FATIGUED]" or ("Daily: " .. tostring(done) .. "/" .. tostring(total)),
                    fontSize = 11,
                    fontWeight = "bold",
                    color = state.fatigued and t.danger or t.success,
                }),
            }),
        }),

        -- Attributes header
        ui.label({ text = "ATTRIBUTES", fontSize = 12, fontWeight = "bold", color = t.accent }),
    }

    for _, row in ipairs(statRows) do
        table.insert(statusChildren, row)
    end

    return ui.column({ gap = 8 }, statusChildren)
end

local function buildDailyTab(state, t)
    local done, total = Rpg.dailyProgress(state)
    local pct = total > 0 and (done / total) or 0

    local nodes = {
        ui.column({
            fill = t.cardFillStrong,
            border = t.cardBorder,
            borderWidth = 1,
            radius = t.cardRadius,
            padding = 10,
            gap = 6,
        }, {
            ui.row({ justify = "space_between", align = "center" }, {
                ui.label({ text = "[ DAILY QUESTS ]", fontSize = 13, fontWeight = "bold", color = t.accent }),
                ui.label({
                    text = tostring(done) .. " / " .. tostring(total) .. (state.dailyBonusClaimed and "  CLEARED!" or ("  (Bonus +" .. tostring(Rpg.DAILY_CLEAR_BONUS_XP) .. " XP)")),
                    fontSize = 11,
                    fontWeight = "bold",
                    color = state.dailyBonusClaimed and t.success or t.gold,
                }),
            }),
            ui.progress({
                progress = pct,
                fill = state.dailyBonusClaimed and t.success or t.xpFill,
                track = t.track,
                height = 6,
                radius = 3,
            }),
        }),
    }

    if #state.dailyQuests == 0 then
        table.insert(nodes, ui.label({ text = "No Daily Quests yet. Add one below!", fontSize = 12, color = t.muted }))
    else
        for _, q in ipairs(state.dailyQuests) do
            table.insert(nodes, ui.row({
                fill = t.cardFill,
                border = t.cardBorder,
                borderWidth = 1,
                radius = t.cardRadius,
                paddingH = 10,
                paddingV = 8,
                gap = 8,
                align = "center",
                justify = "space_between",
            }, {
                Theme.button(t, {
                    text = q.done and "✓" or " ",
                    variant = q.done and "primary" or "default",
                    width = 34,
                    compact = true,
                    onClick = function()
                        Storage.mutate(function(s)
                            return Rpg.toggleDailyQuest(s, q.id)
                        end)
                        render()
                    end,
                }),
                ui.column({ flexGrow = 1, gap = 2 }, {
                    ui.label({
                        text = q.title,
                        fontSize = 13,
                        fontWeight = q.done and "normal" or "bold",
                        color = q.done and t.muted or t.textBright,
                    }),
                    ui.row({ gap = 6, align = "center" }, {
                        Theme.rankPill(t, q.rank or "D", tostring(q.rank or "D") .. "-RANK", true),
                        ui.label({
                            text = "[" .. tostring(q.stat) .. "]",
                            fontSize = 11,
                            color = t.accent,
                        }),
                    }),
                }),
                Theme.button(t, {
                    text = "✕",
                    variant = "danger",
                    width = 30,
                    compact = true,
                    tooltip = "Remove Daily Quest",
                    onClick = function()
                        Storage.mutate(function(s)
                            Rpg.removeDailyQuest(s, q.id)
                            return {}
                        end)
                        render()
                    end,
                }),
            }))
        end
    end

    -- Add Daily Quest Form
    table.insert(nodes, ui.column({
        fill = t.cardFillStrong,
        border = t.cardBorder,
        borderWidth = 1,
        radius = t.cardRadius,
        padding = 12,
        gap = 8,
    }, {
        ui.label({ text = "+ NEW DAILY QUEST", fontSize = 12, fontWeight = "bold", color = t.accent }),
        Theme.input(t, {
            key = "daily_title_" .. tostring(formSeq),
            value = "",
            placeholder = "e.g., Workout 30m, Read 20 pages...",
            onChange = function(v) dailyTitle = v end,
            onSubmit = function(v)
                dailyTitle = v
                if dailyTitle ~= "" then
                    Storage.mutate(function(s)
                        Rpg.addDailyQuest(s, dailyTitle, dailyStat, dailyRank)
                        return {}
                    end)
                    dailyTitle = ""
                    formSeq = formSeq + 1
                    render()
                end
            end,
        }),
        statPickerRow(state, dailyStat, function(k) dailyStat = k end, t),
        difficultyPicker(dailyRank, function(r) dailyRank = r end, t),
        Theme.button(t, {
            text = "Add Daily Quest",
            variant = "primary",
            onClick = function()
                if dailyTitle ~= "" then
                    Storage.mutate(function(s)
                        Rpg.addDailyQuest(s, dailyTitle, dailyStat, dailyRank)
                        return {}
                    end)
                    dailyTitle = ""
                    formSeq = formSeq + 1
                    render()
                end
            end,
        }),
    }))

    return ui.column({ gap = 8 }, nodes)
end

local function buildHabitsTab(state, t)
    local nodes = {
        ui.label({
            text = "[ QUICK HABITS ]  Tap +1 anytime to log reps & earn instant XP",
            fontSize = 12,
            fontWeight = "bold",
            color = t.accent,
        }),
    }

    if #state.habits == 0 then
        table.insert(nodes, ui.label({ text = "No Quick Habits yet. Create one below!", fontSize = 12, color = t.muted }))
    else
        for _, h in ipairs(state.habits) do
            local habitActions = {}
            if (h.todayCount or 0) > 0 then
                table.insert(habitActions, Theme.button(t, {
                    text = "-1",
                    variant = "default",
                    width = 34,
                    compact = true,
                    tooltip = "Undo 1x " .. h.title,
                    onClick = function()
                        Storage.mutate(function(s)
                            Rpg.undoHabit(s, h.id)
                            return {}
                        end)
                        render()
                    end,
                }))
            end
            table.insert(habitActions, Theme.button(t, {
                text = "+1",
                variant = "primary",
                width = 38,
                compact = true,
                tooltip = "Log " .. h.title,
                onClick = function()
                    Storage.mutate(function(s)
                        return Rpg.triggerHabit(s, h.id)
                    end)
                    render()
                end,
            }))
            table.insert(habitActions, Theme.button(t, {
                text = "✕",
                variant = "danger",
                width = 30,
                compact = true,
                tooltip = "Remove Habit",
                onClick = function()
                    Storage.mutate(function(s)
                        Rpg.removeHabit(s, h.id)
                        return {}
                    end)
                    render()
                end,
            }))

            table.insert(nodes, ui.row({
                fill = t.cardFill,
                border = t.cardBorder,
                borderWidth = 1,
                radius = t.cardRadius,
                paddingH = 10,
                paddingV = 8,
                gap = 6,
                align = "center",
                justify = "space_between",
            }, {
                ui.column({ flexGrow = 1, gap = 2 }, {
                    ui.label({ text = h.title, fontSize = 13, fontWeight = "bold", color = t.textBright }),
                    ui.row({ gap = 6, align = "center" }, {
                        Theme.rankPill(t, h.rank or "E", tostring(h.rank or "E") .. "-RANK", true),
                        ui.label({
                            text = "[" .. tostring(h.stat) .. "]  •  Today: " .. tostring(h.todayCount or 0) .. "  (Total: " .. tostring(h.totalCount or 0) .. ")",
                            fontSize = 11,
                            color = t.muted,
                        }),
                    }),
                }),
                ui.row({ gap = 5, align = "center" }, habitActions),
            }))
        end
    end

    -- Add Habit Form
    table.insert(nodes, ui.column({
        fill = t.cardFillStrong,
        border = t.cardBorder,
        borderWidth = 1,
        radius = t.cardRadius,
        padding = 12,
        gap = 8,
    }, {
        ui.label({ text = "+ NEW QUICK HABIT", fontSize = 12, fontWeight = "bold", color = t.accent }),
        Theme.input(t, {
            key = "habit_title_" .. tostring(formSeq),
            value = "",
            placeholder = "e.g., +10 Pushups, +1 Water, +25m Focus...",
            onChange = function(v) habitTitle = v end,
            onSubmit = function(v)
                habitTitle = v
                if habitTitle ~= "" then
                    Storage.mutate(function(s)
                        Rpg.addHabit(s, habitTitle, habitStat, habitRank)
                        return {}
                    end)
                    habitTitle = ""
                    formSeq = formSeq + 1
                    render()
                end
            end,
        }),
        statPickerRow(state, habitStat, function(k) habitStat = k end, t),
        difficultyPicker(habitRank, function(r) habitRank = r end, t),
        Theme.button(t, {
            text = "Add Quick Habit",
            variant = "primary",
            onClick = function()
                if habitTitle ~= "" then
                    Storage.mutate(function(s)
                        Rpg.addHabit(s, habitTitle, habitStat, habitRank)
                        return {}
                    end)
                    habitTitle = ""
                    formSeq = formSeq + 1
                    render()
                end
            end,
        }),
    }))

    return ui.column({ gap = 8 }, nodes)
end

render = function()
    local state = Storage.load()
    local t = Theme.get()
    if not Rpg.hasStat(state, dailyStat) then dailyStat = Rpg.firstStatKey(state) end
    if not Rpg.hasStat(state, habitStat) then habitStat = Rpg.firstStatKey(state) end

    local tabDefs = {
        { id = "status", label = "STATUS" },
        { id = "daily",  label = "DAILY" },
        { id = "habits", label = "HABITS" },
    }
    local tabButtons = {}
    for _, td in ipairs(tabDefs) do
        table.insert(tabButtons, Theme.button(t, {
            text = td.label,
            variant = (activeTab == td.id) and "primary" or "default",
            flexGrow = 1,
            onClick = function()
                activeTab = td.id
                render()
            end,
        }))
    end

    local bodyNode
    if activeTab == "daily" then
        bodyNode = buildDailyTab(state, t)
    elseif activeTab == "habits" then
        bodyNode = buildHabitsTab(state, t)
    else
        bodyNode = buildStatusTab(state, t)
    end

    local framed = Theme.wrapFrame(t, {
        isPanel = true,
        height = 576,
        paddingH = 14,
        paddingV = 10,
        gap = 8,
    }, {
        ui.row({ gap = 6 }, tabButtons),
        ui.scroll({ height = 472, flexGrow = 1 }, { bodyNode }),
    })

    panel.render(framed)
end

noctalia.state.watch("rev", function()
    render()
end)

function onOpen()
    render()
end

function onClose()
end
