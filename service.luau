--!nonstrict
-- Background singleton service: handles midnight Daily Quest resets,
-- fatigue checks, initial state sync, and IPC hotkey commands.

local Rpg = require("./lib/rpg.luau")
local Storage = require("./lib/storage.luau")

local function syncAndCheckReset()
    local state = Storage.load()
    local didReset, events = Rpg.checkDailyReset(state)
    if didReset then
        Storage.save(state)
        for _, ev in ipairs(events) do
            Storage.triggerBanner(ev, state)
        end
    else
        Storage.publishSummary(state)
    end
end

noctalia.setUpdateInterval(30000)

function update()
    syncAndCheckReset()
end

function onIpc(event, payload)
    if event == "toggle-panel" then
        noctalia.togglePanel("ebadshelby/status-window:panel")
    elseif event == "toggle-settings" then
        noctalia.togglePanel("ebadshelby/status-window:settings")
    elseif event == "test-banner" then
        Storage.triggerBanner({
            kind = "level_up",
            title = "[ LEVEL UP! ]",
            subtitle = (payload and payload ~= "" and payload) or "System HUD online  •  All stats responsive",
        })
    elseif event == "reset-daily" then
        Storage.mutate(function(state)
            state.lastResetDate = "1970-01-01"
            local _, evs = Rpg.checkDailyReset(state)
            return evs
        end)
    elseif event == "grant-xp" and type(payload) == "string" then
        local xpStr, statKey = string.match(payload, "^(%d+):?(%a*)$")
        local xpNum = tonumber(xpStr)
        if xpNum and xpNum > 0 then
            Storage.mutate(function(state)
                return Rpg.grantReward(state, xpNum, statKey ~= "" and string.upper(statKey) or nil)
            end)
        end
    end
end

-- Initial sync on load
syncAndCheckReset()
