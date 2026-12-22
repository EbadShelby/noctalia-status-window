# Status Window — Noctalia Shell Plugin

A clean, manhwa-inspired RPG `[ STATUS ]` plugin for **Noctalia v5** (`plugin_api = 36`), accessed directly from your taskbar.

## Features
- **Customizable Real-Life Stats:** Starts with `SPI` (Spirit), `MND` (Mind), `SKL` (Skill), `BDY` (Body), and `DIS` (Discipline) at `1`. Add, rename, or remove your own stats anytime.
- **2 Stats Display Views:**
  - **Bars View:** Clean progress bars showing exact `0/30` XP toward the next stat level.
  - **Radar View:** Glowing anti-aliased N-gon spider chart that adapts to any number of stats and shows a subtle dashed weekly-growth ghost outline as your stats expand.
- **8-Tier Rank System (`E` → `SSS`):** Color-coded player ranks and fixed-XP task difficulty ranks (`E = 10`, `D = 20`, `C = 35`, `B = 60`, `A = 100`, `S = 160`, `SS = 250`, `SSS = 400`).
- **Quests & Quick Habits (with Full Edit & Undo):**
  - **Daily Quests:** Repeat every day with midnight auto-reset, Daily Clear Bonus, and optional `[FATIGUED]` penalty. Unchecking cleanly subtracts XP & stat gains.
  - **One-Off Quests:** Non-repeating tasks with safe undo and automatic cleanup of completed items.
  - **Quick Habits:** 1-click `+1` / `-1` repeatable habit counters.
- **16-Week Consistency Heatmap (`ACTIVITY` tab):** GitHub-style 112-day contribution grid with 5 glowing intensity shades matching your HUD theme, hover tooltips on every day, summary metrics, and recent active days log.
- **Unified Right-Click `[ SETTINGS ]` Panel:**
  - **Player Name**, **Bars / Radar View**, **Taskbar Display (`Text` / `Icon` / `Both` + icon picker)**, **5 HUD Color Schemes** (`Cyan`, `Violet`, `Emerald`, `Crimson`, `Native`), **Alert Banners**, **System Sound Chimes**, **Daily Fatigue Penalty**, **Reset Progress**, and **Custom Stats**.

## Usage

Symlinked at `~/.local/share/noctalia/plugins/status-window` → `~/dev/noctalia-status-window`.

- **Left-click `Status Window`** on the bar: open/close the Status Window (`STATUS` | `QUESTS` | `HABITS` | `ACTIVITY`).
- **Right-click `Status Window`** on the bar: open/close `[ SETTINGS ]` (`GENERAL` | `STATS`).

```bash
# Reload Noctalia after manifest changes
noctalia msg config-reload

# Optional keybind commands
noctalia msg panel-toggle ebadshelby/status-window:panel
noctalia msg panel-toggle ebadshelby/status-window:settings

# Preview the [ LEVEL UP! ] alert banner anytime
noctalia msg plugin ebadshelby/status-window:engine all test-banner
```
