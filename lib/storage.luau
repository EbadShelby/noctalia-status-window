--!nonstrict
-- Persistent JSON storage + cross-entry state broadcast + alert banner dispatch.

local Rpg = require("./rpg.luau")

local Storage = {}

local function statePath()
    return noctalia.pluginDataDir() .. "/state.json"
end

function Storage.load()
    local raw = noctalia.readFile(statePath())
    local parsed = nil
    if raw and raw ~= "" then
        local ok, data = pcall(noctalia.json.decode, raw)
        if ok and type(data) == "table" then
            parsed = data
        end
    end
    local state, migrated = Rpg.ensureSchema(parsed)

    -- Seed from Plugin Settings only if user hasn't set a custom name in Settings Panel
    local cfgName = noctalia.getConfig("player_name")
    if not state.customNameSet and cfgName and cfgName ~= "" and cfgName ~= "Player" then
        state.playerName = cfgName
    end

    if migrated and raw and raw ~= "" then
        noctalia.writeFile(statePath(), noctalia.json.encode(state))
    end

    return state
end

function Storage.publishSummary(state)
    local done, total = Rpg.dailyProgress(state)
    noctalia.state.set("summary", {
        rev = state.rev,
        level = state.level,
        rank = Rpg.rankForLevel(state.level),
        xp = state.xp,
        xpNeeded = Rpg.xpNeeded(state.level),
        dailyDone = done,
        dailyTotal = total,
        fatigued = state.fatigued == true,
        playerName = state.playerName,
    })
    noctalia.state.set("rev", state.rev)
end

function Storage.save(state)
    state.rev = (state.rev or 0) + 1
    local encoded = noctalia.json.encode(state)
    noctalia.writeFile(statePath(), encoded)
    Storage.publishSummary(state)
    return state
end

function Storage.triggerBanner(event)
    if not event then return end
    local showBanners = noctalia.getConfig("show_banners")
    if showBanners == false then return end

    local bannerPayload = {
        id = tostring(noctalia.nowMs()),
        kind = event.kind or "info",
        rank = event.rank,
        title = event.title or "[ SYSTEM ]",
        subtitle = event.subtitle or "",
    }
    noctalia.state.set("banner", bannerPayload)
    noctalia.layer.show("banner")
end

-- Helper: load -> mutate(state) -> save -> dispatch highest-priority banner event
function Storage.mutate(fn)
    local state = Storage.load()
    local events = fn(state)
    Storage.save(state)
    if type(events) == "table" and #events > 0 then
        -- Prefer level_up banner when multiple events fire together
        local chosen = events[#events]
        for _, ev in ipairs(events) do
            if ev.kind == "level_up" then
                chosen = ev
                break
            end
        end
        Storage.triggerBanner(chosen)
    end
    return state, events
end

return Storage
