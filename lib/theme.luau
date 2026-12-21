--!nonstrict
-- Shared theme palettes & pure-UI glowing manhwa components (zero PNG images).

local Theme = {}

function Theme.get()
    local mode = noctalia.getConfig("theme") or "manhwa_cyan"
    if mode == "noctalia" then
        return {
            isManhwa = false,
            auraFill = "primary/0.10",
            auraBorder = "primary/0.35",
            bodyFill = "surface/0.94",
            panelFill = "surface/0.0",
            frameBorder = "outline_variant",
            cardFill = "surface_variant/0.55",
            cardFillStrong = "surface_variant/0.82",
            cardBorder = "outline_variant",
            inputFill = "surface_variant/0.70",
            inputBorder = "outline",
            btnFill = "surface_variant",
            btnBorder = "outline_variant",
            btnText = "on_surface",
            btnPrimaryFill = "primary",
            btnPrimaryBorder = "primary",
            btnPrimaryText = "on_primary",
            btnDangerFill = "error/0.20",
            btnDangerBorder = "error/0.60",
            btnDangerText = "error",
            accent = "primary",
            accentBright = "primary",
            accentSoft = "primary/0.20",
            text = "on_surface",
            textBright = "on_surface",
            muted = "on_surface_variant",
            track = "surface_variant",
            xpFill = "primary",
            gold = "tertiary",
            success = "primary",
            danger = "error",
            radius = 10,
            cardRadius = 8,
        }
    end

    -- Cohesive Electric-Cyan Holographic System palette (zero Catppuccin mismatch)
    return {
        isManhwa = true,
        auraFill = "#00D8FF22",         -- soft outer cyan glow halo
        auraBorder = "#00E5FF66",       -- outer glow ring
        bodyFill = "#062958EA",         -- deep translucent cobalt-navy glass
        panelFill = "#062958EE",        -- consistent panel backdrop
        frameBorder = "#6CF4FF",        -- crisp glowing cyan frame border
        cardFill = "#041B3BD9",         -- sleek dark-blue cards
        cardFillStrong = "#05224AE6",   -- elevated header & form cards
        cardBorder = "#2EDBFF66",       -- subtle cyan card hairline
        inputFill = "#02132CEB",        -- abyssal navy text field
        inputBorder = "#3BE0FF88",      -- crisp cyan input border
        btnFill = "#06254FD9",          -- inactive button / chip
        btnBorder = "#35D6FF66",        -- subtle cyan button outline
        btnText = "#C8F3FF",            -- cool ice-cyan label
        btnPrimaryFill = "#0899DCEE",   -- active tab / selected chip / primary CTA
        btnPrimaryBorder = "#8CF9FF",   -- glowing bright cyan edge
        btnPrimaryText = "#FFFFFF",     -- pure white bold label
        btnDangerFill = "#2C1026C8",    -- subtle dark-crimson delete button
        btnDangerBorder = "#FF5E7E66",  -- crimson hairline
        btnDangerText = "#FF8FA3",      -- soft rose-red glyph
        accent = "#56EEFF",
        accentBright = "#C4FDFF",
        accentSoft = "#00E0FF38",
        text = "#EBFBFF",
        textBright = "#FFFFFF",
        muted = "#8FD3F4",
        track = "#021530E6",
        xpFill = "#52F0FF",
        gold = "#FFE26A",
        success = "#5CFFB5",
        danger = "#FF6B84",
        radius = 6,
        cardRadius = 4,
    }
end

-- Distinct 8-tier Rank color scheme (E -> SSS), vibrant on dark glass and clean in Noctalia mode.
local RANK_STYLES = {
    E   = { text = "#B8D0E4", border = "#7BA4C4AA", fill = "#142A44D9", activeFill = "#3A5A78EE", activeBorder = "#D2E6F7", aura = "#7BA4C455" },
    D   = { text = "#5CF2C2", border = "#3CE0AEBB", fill = "#0A3A38D9", activeFill = "#128C72EE", activeBorder = "#8CFFE0", aura = "#3CE0AE66" },
    C   = { text = "#4DD6FF", border = "#4DD6FFCC", fill = "#083862D9", activeFill = "#0A8AD6EE", activeBorder = "#9CEBFF", aura = "#4DD6FF66" },
    B   = { text = "#94ACFF", border = "#7C98FFCC", fill = "#182564D9", activeFill = "#3D55C9EE", activeBorder = "#C2D0FF", aura = "#7C98FF66" },
    A   = { text = "#D694FF", border = "#C778FFDD", fill = "#341862D9", activeFill = "#7C36C9EE", activeBorder = "#EBC4FF", aura = "#C778FF66" },
    S   = { text = "#FFE05C", border = "#FFD43BEE", fill = "#4A3408D9", activeFill = "#B8840EEE", activeBorder = "#FFF099", aura = "#FFD43B66" },
    SS  = { text = "#FF9A47", border = "#FF8C2EEE", fill = "#522108D9", activeFill = "#C95512EE", activeBorder = "#FFC085", aura = "#FF8C2E66" },
    SSS = { text = "#FF5C84", border = "#FF4D79FF", fill = "#560D26E6", activeFill = "#C91A48EE", activeBorder = "#FF9EB8", aura = "#FF4D7977" },
}

function Theme.rankStyle(rank)
    return RANK_STYLES[rank] or RANK_STYLES.E
end

function Theme.rankPill(t, rank, labelText, compact)
    local rs = Theme.rankStyle(rank)
    return ui.column({
        fill = rs.fill,
        border = rs.border,
        borderWidth = 1,
        radius = t.cardRadius,
        paddingH = compact and 6 or 8,
        paddingV = compact and 2 or 3,
        align = "center",
        justify = "center",
    }, {
        ui.label({
            text = labelText or (tostring(rank) .. "-RANK"),
            fontSize = compact and 10 or 11,
            fontWeight = "bold",
            color = rs.text,
        }),
    })
end

-- Sleek pure-UI top/bottom neon accent bar (glowing line + 3 tech dashes)
function Theme.accentRail(t, alignRight)
    local dashes = {
        ui.box({ width = 10, height = 3, fill = t.accentBright, radius = 1 }),
        ui.box({ width = 7,  height = 3, fill = t.accent,       radius = 1 }),
        ui.box({ width = 5,  height = 3, fill = t.accent,       radius = 1 }),
    }
    local line = ui.box({ flexGrow = 1, height = 2, fill = t.accent, radius = 1 })

    if alignRight then
        return ui.row({ gap = 5, align = "center" }, { line, dashes[1], dashes[2], dashes[3] })
    end
    return ui.row({ gap = 5, align = "center" }, { dashes[3], dashes[2], dashes[1], line })
end

-- Consistent themed button: custom glowing cyan control in Manhwa mode, native ui.button in Noctalia mode.
function Theme.button(t, opts)
    opts = opts or {}
    local variant = opts.variant or "default"

    if not t.isManhwa then
        local btnProps = {
            text = opts.text or "",
            variant = (variant == "danger") and "destructive" or variant,
            onClick = opts.onClick,
        }
        if opts.flexGrow then btnProps.flexGrow = opts.flexGrow end
        if opts.width then btnProps.width = opts.width end
        if opts.tooltip then btnProps.tooltip = opts.tooltip end
        return ui.button(btnProps)
    end

    local fill = t.btnFill
    local border = t.btnBorder
    local borderWidth = 1
    local textColor = t.btnText
    local fontWeight = opts.fontWeight or "bold"

    if variant == "primary" then
        fill = opts.customFill or t.btnPrimaryFill
        border = opts.customBorder or t.btnPrimaryBorder
        borderWidth = 1.5
        textColor = opts.customText or t.btnPrimaryText
    elseif variant == "danger" then
        fill = t.btnDangerFill
        border = t.btnDangerBorder
        textColor = t.btnDangerText
    else
        if opts.customFill then fill = opts.customFill end
        if opts.customBorder then border = opts.customBorder end
        if opts.customText then textColor = opts.customText end
    end

    local padH = opts.paddingH or (opts.compact and 8 or 10)
    local padV = opts.paddingV or (opts.compact and 5 or 7)

    local boxProps = {
        fill = fill,
        border = border,
        borderWidth = borderWidth,
        radius = t.cardRadius,
        paddingH = padH,
        paddingV = padV,
        align = "center",
        justify = "center",
        onClick = opts.onClick,
    }
    if opts.flexGrow then boxProps.flexGrow = opts.flexGrow end
    if opts.width then boxProps.width = opts.width end
    if opts.minWidth then boxProps.minWidth = opts.minWidth end
    if opts.tooltip then boxProps.tooltip = opts.tooltip end

    return ui.column(boxProps, {
        ui.label({
            text = opts.text or "",
            fontSize = opts.fontSize or 12,
            fontWeight = fontWeight,
            color = textColor,
        }),
    })
end

-- Consistent themed text input: strips native grey frame inside Manhwa mode and wraps in glowing cyan box.
function Theme.input(t, props)
    props = props or {}
    if not t.isManhwa then
        return ui.input(props)
    end

    local innerProps = {}
    for k, v in pairs(props) do
        if k ~= "flexGrow" and k ~= "width" then
            innerProps[k] = v
        end
    end
    innerProps.frameVisible = false

    local wrapProps = {
        fill = t.inputFill,
        border = t.inputBorder,
        borderWidth = 1,
        radius = t.cardRadius,
        paddingH = 10,
        paddingV = 6,
    }
    if props.flexGrow then wrapProps.flexGrow = props.flexGrow end
    if props.width then wrapProps.width = props.width end

    return ui.column(wrapProps, {
        ui.input(innerProps),
    })
end

-- Wrap content in a layered glowing cyan frame (Manhwa mode) or clean native frame (Noctalia mode).
function Theme.wrapFrame(t, opts, children)
    opts = opts or {}
    local padH = opts.paddingH or 16
    local padV = opts.paddingV or 14
    local gap = opts.gap or 10

    if not t.isManhwa then
        local props = {
            fill = opts.isPanel and t.panelFill or t.bodyFill,
            paddingH = padH,
            paddingV = padV,
            gap = gap,
            radius = t.radius,
        }
        if not opts.isPanel then
            props.border = opts.borderColor or t.frameBorder
            props.borderWidth = opts.borderWidth or 1
        end
        if opts.width then props.width = opts.width end
        if opts.height then props.height = opts.height end
        return ui.column(props, children)
    end

    local framedChildren = {}
    if opts.showRails ~= false then
        table.insert(framedChildren, Theme.accentRail(t, true))
    end
    for _, ch in ipairs(children) do
        table.insert(framedChildren, ch)
    end
    if opts.showRails ~= false then
        table.insert(framedChildren, Theme.accentRail(t, false))
    end

    local innerProps = {
        fill = opts.isPanel and t.panelFill or t.bodyFill,
        border = opts.borderColor or t.frameBorder,
        borderWidth = opts.borderWidth or 2,
        radius = t.radius,
        paddingH = padH,
        paddingV = padV,
        gap = gap,
        flexGrow = 1,
    }
    if opts.align then innerProps.align = opts.align end
    if opts.justify then innerProps.justify = opts.justify end

    local outerProps = {
        fill = t.auraFill,
        border = opts.auraColor or t.auraBorder,
        borderWidth = 1,
        radius = t.radius + 3,
        padding = 3,
    }
    if opts.width then outerProps.width = opts.width end
    if opts.height then
        outerProps.height = opts.height
        innerProps.height = opts.height - 8
    end

    return ui.column(outerProps, {
        ui.column(innerProps, framedChildren),
    })
end

return Theme
