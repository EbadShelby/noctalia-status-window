--!nonstrict
-- Compact bar pill displaying "Status Window".
-- Left-click toggles Status Window; right-click toggles Settings.

local Storage = require("./lib/storage.luau")

local function refreshFromSummary(summary)
    if type(summary) ~= "table" then
        local state = Storage.load()
        Storage.publishSummary(state)
        summary = noctalia.state.get("summary")
    end
    if type(summary) ~= "table" then return end

    barWidget.setText("Status Window")

    local rows = {
        { key = "Player", value = tostring(summary.playerName or "Player") .. "  (" .. tostring(summary.rank or "E") .. "-Rank)" },
        { key = "Level",  value = "LV. " .. tostring(summary.level or 1) .. "  (" .. tostring(summary.xp or 0) .. " / " .. tostring(summary.xpNeeded or 100) .. " XP)" },
        { key = "Daily",  value = tostring(summary.dailyDone or 0) .. " / " .. tostring(summary.dailyTotal or 0) .. ((summary.todayXp or 0) > 0 and ("  •  Today +" .. tostring(summary.todayXp) .. " XP") or "") },
    }
    if summary.fatigued then
        table.insert(rows, { key = "Status", value = "[FATIGUED] Clear today's dailies" })
    end
    table.insert(rows, { key = "Actions", value = "L-Click: Status Window  •  R-Click: Settings" })

    barWidget.setTooltip(rows)
end

noctalia.state.watch("summary", function(summary)
    refreshFromSummary(summary)
end)

function update()
    refreshFromSummary(noctalia.state.get("summary"))
end

function onClick()
    noctalia.togglePanel("ebadshelby/status-window:panel")
end

function onRightClick()
    noctalia.togglePanel("ebadshelby/status-window:settings")
end

refreshFromSummary(noctalia.state.get("summary"))
