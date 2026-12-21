# Status Window — Noctalia Shell Plugin

A manhwa-style RPG `[ STATUS ]` plugin for **Noctalia v5** (`plugin_api = 36`), accessed directly from your bar.

## Features
- **5 Real-Life Stats (`SPI`, `MND`, `SKL`, `BDY`, `DIS`)** starting at `1`, with direct task-based growth: completing tasks and habits grows overall Level/Rank and raises the tagged stat automatically every 30 XP.
- **2 Quest Pillars:**
  - **Daily Quests** (auto-reset at midnight + Daily Clear Bonus + optional `[FATIGUED]` penalty toggle)
  - **Quick Repeatable Habits** (1-click `+1` counters for instant XP & stat progress)
- **Surfaces:**
  - **Bar Pill (`ebadshelby/status-window:bar`)**: Left-click opens the Status Window Panel; right-click opens the Settings Panel (customize/add/rename/remove stats).
  - **Status Window Panel (`panel`)**: Glowing cyan HUD with `STATUS`, `DAILY`, and `HABITS` tabs.
  - **Settings Panel (`settings`)**: Add, edit, remove, or reset custom real-life stats without cluttering the Status Window.
  - **Alert Banners (`banner`)**: Non-blocking click-through popups for `[ LEVEL UP! ]`, `[ DAILY QUEST CLEAR ]`, and `[ STATUS: FATIGUED ]`.
- **Theme Toggle:** Switch between **Manhwa Cyan** and **Native Noctalia** in plugin settings.

## Local Install & Commands

Symlinked at `~/.local/share/noctalia/plugins/status-window` → `~/dev/noctalia-status-window`.

```bash
# Enable / reload
noctalia msg plugins enable ebadshelby/status-window
noctalia msg config-reload

# Optional keybind to toggle the panel directly
noctalia msg panel-toggle ebadshelby/status-window:panel

# Preview the [ LEVEL UP! ] alert banner anytime
noctalia msg plugin ebadshelby/status-window:engine all test-banner
```
