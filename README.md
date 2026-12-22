# Status Window — Noctalia Shell Plugin

A clean, manhwa-inspired RPG `[ STATUS ]` plugin for **Noctalia v5** (`plugin_api = 36`), accessed directly from your taskbar.

## Features
- **Custom Profile Portrait & Native Cropper:** Rank-framed avatar right beside your player name (`Square` or `Circle`), with a native Wayland file picker (`xdg-desktop-portal` / `luciole`) and an interactive GTK4 pan & zoom cropper.
- **Customizable Real-Life Stats:** Starts with `SPI` (Spirit), `MND` (Mind), `SKL` (Skill), `BDY` (Body), and `DIS` (Discipline) at `1`. Add, rename, remove, or drag-to-reorder stats anytime.
- **2 Stats Display Views:**
  - **Bars View:** Clean progress bars showing exact `0/30` XP toward the next stat level.
  - **Radar View:** Pixel-sharp glowing anti-aliased N-gon spider chart with smooth log-balanced scaling (so a dominant stat never flattens the rest of the web) and a dashed weekly-growth ghost outline.
- **8-Tier Rank System (`E` → `SSS`):** Color-coded player ranks and fixed-XP task difficulty tiers (`E = 10`, `D = 20`, `C = 35`, `B = 60`, `A = 100`, `S = 150`, `SS = 200`, `SSS = 300`).
- **Quests & Quick Habits (Multi-Stat, Drag-to-Reorder, & Exact Undo):**
  - **Daily Quests:** Optional active-day schedule (`Every Day`, `Weekdays`, `Weekends`, or custom `M–S`), midnight auto-reset, Daily Clear Bonus, and optional `[FATIGUED]` penalty (rest days never penalize you).
  - **One-Off Quests:** Non-repeating tasks with safe undo and automatic midnight cleanup of completed items.
  - **Quick Habits:** Pass (`✓`) & Fail (`−`) buttons that reward completions or deduct XP/stat progress on slips (even from `0`), with 2-tap delete safety across all quests, habits, and custom stats.
  - **Multi-Stat XP Splitting:** Tag one or multiple stats on any quest or habit; overall XP stays exact while stat XP splits across selected stats.
  - **Clean Collapsible Forms:** Add inputs stay collapsed into a single line until clicked, and drag any task/habit to reorder.
- **Interactive 16-Week Consistency Heatmap (`ACTIVITY` tab):** GitHub-style 112-day contribution grid synced to all 5 themes, 7-day stat level gains breakdown, clickable days to inspect every completed quest, habit, and failed habit, summary metrics, and recent activity list.
- **Unified Right-Click `[ SETTINGS ]` Panel:**
  - **Profile (Name + Picture + Crop + Shape)**, **Bars / Radar View**, **Taskbar Display (`Text` / `Icon` / `Both` + icon picker)**, **5 HUD Color Schemes** (`Cyan`, `Violet`, `Emerald`, `Crimson`, `Native`), **Alert Banners**, **System Sound Chimes**, **Daily Fatigue Penalty**, **Export / Import JSON Backup**, **Reset Progress**, and **Custom Stats**.

## Usage

Symlinked at `~/.local/share/noctalia/plugins/status-window` → `~/dev/noctalia-status-window`.

- **Left-click `Status Window`** on the bar: open/close the Status Window (`STATUS` | `QUESTS` | `HABITS` | `ACTIVITY`).
- **Right-click `Status Window`** (or click your avatar): open/close `[ SETTINGS ]` (`GENERAL` | `STATS`).

```bash
# Reload Noctalia after manifest changes (plugin.toml)
noctalia msg config-reload

# Optional keybind commands
noctalia msg panel-toggle ebadshelby/status-window:panel
noctalia msg panel-toggle ebadshelby/status-window:settings

# Preview the [ LEVEL UP! ] alert banner anytime
noctalia msg plugins ipc ebadshelby/status-window test-banner

# Set a profile avatar directly via CLI
noctalia msg plugins ipc ebadshelby/status-window set-avatar ~/Pictures/avatar.png
```
