#!/usr/bin/env python3
"""Native Export & Import backup helper for Status Window (state.json).

Uses xdg-desktop-portal FileChooser (SaveFile / OpenFile -> Luciole / Wayland native)
with automatic GTK4 Gtk.FileDialog and Tkinter fallbacks.
"""

import argparse
import datetime
import json
import os
import shutil
import sys
import time
import urllib.parse


def emit(payload: dict, exit_code: int = 0):
    sys.stdout.write(json.dumps(payload) + "\n")
    sys.stdout.flush()
    sys.exit(exit_code)


def default_backup_dir() -> str:
    for cand in ("~/Documents", "~/Downloads", "~"):
        p = os.path.expanduser(cand)
        if os.path.isdir(p):
            return p
    return os.path.expanduser("~")


def default_backup_name() -> str:
    today = datetime.date.today().isoformat()
    return f"status-window-backup-{today}.json"


def portal_choose(mode: str) -> tuple[bool, str | None, bool]:
    """mode: 'save' | 'open'. Returns (supported, path, cancelled)."""
    try:
        from gi.repository import Gio, GLib
    except Exception:
        return (False, None, False)

    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    except Exception:
        return (False, None, False)

    unique_name = bus.get_unique_name()
    if not unique_name:
        return (False, None, False)

    sender = unique_name.lstrip(":").replace(".", "_")
    token = f"sw_backup_{os.getpid()}_{int(time.time() * 1000)}"
    req_path = f"/org/freedesktop/portal/desktop/request/{sender}/{token}"

    result = {"done": False, "path": None, "cancelled": False}
    loop = GLib.MainLoop()

    def on_response(_conn, _sender, _obj_path, _iface, _signal, params):
        try:
            response_code, results = params.unpack()
            if response_code == 0:
                uris = results.get("uris") or []
                if uris:
                    parsed = urllib.parse.urlparse(uris[0])
                    if parsed.scheme == "file":
                        result["path"] = urllib.parse.unquote(parsed.path)
            else:
                result["cancelled"] = True
        except Exception:
            result["cancelled"] = True
        result["done"] = True
        loop.quit()

    sub_id = bus.signal_subscribe(
        "org.freedesktop.portal.Desktop",
        "org.freedesktop.portal.Request",
        "Response",
        req_path,
        None,
        Gio.DBusSignalFlags.NONE,
        on_response,
    )

    try:
        json_filter = ("JSON Backup", [(0, "*.json"), (0, "*.JSON")])
        all_filter = ("All Files", [(0, "*")])
        options = {
            "handle_token": GLib.Variant("s", token),
            "filters": GLib.Variant("a(sa(us))", [json_filter, all_filter]),
            "current_folder": GLib.Variant.new_bytestring(
                os.fsencode(default_backup_dir())
            ),
        }

        if mode == "save":
            method = "SaveFile"
            title = "Export Status Window Backup"
            options["accept_label"] = GLib.Variant("s", "Export")
            options["current_name"] = GLib.Variant("s", default_backup_name())
        else:
            method = "OpenFile"
            title = "Import Status Window Backup"
            options["accept_label"] = GLib.Variant("s", "Import")
            options["multiple"] = GLib.Variant("b", False)

        bus.call_sync(
            "org.freedesktop.portal.Desktop",
            "/org/freedesktop/portal/desktop",
            "org.freedesktop.portal.FileChooser",
            method,
            GLib.Variant("(ssa{sv})", ("", title, options)),
            GLib.VariantType("(o)"),
            Gio.DBusCallFlags.NONE,
            15000,
            None,
        )

        GLib.timeout_add_seconds(270, lambda: (loop.quit(), False)[1])
        loop.run()
    except Exception:
        bus.signal_unsubscribe(sub_id)
        return (False, None, False)

    bus.signal_unsubscribe(sub_id)
    if not result["done"]:
        return (True, None, True)
    return (True, result["path"], result["cancelled"])


def gtk4_choose(mode: str) -> tuple[bool, str | None, bool]:
    try:
        import gi
        gi.require_version("Gtk", "4.0")
        from gi.repository import Gio, GLib, Gtk
    except Exception:
        return (False, None, False)

    try:
        if not Gtk.init_check():
            return (False, None, False)
    except Exception:
        return (False, None, False)

    result = {"path": None, "cancelled": False}
    loop = GLib.MainLoop()

    dialog = Gtk.FileDialog()
    dialog.set_title("Export Status Window Backup" if mode == "save" else "Import Status Window Backup")
    try:
        dialog.set_initial_folder(Gio.File.new_for_path(default_backup_dir()))
    except Exception:
        pass
    if mode == "save":
        dialog.set_initial_name(default_backup_name())

    jf = Gtk.FileFilter()
    jf.set_name("JSON Backup")
    jf.add_pattern("*.json")
    filters = Gio.ListStore.new(Gtk.FileFilter)
    filters.append(jf)
    dialog.set_filters(filters)

    def on_finish(dlg, task):
        try:
            gfile = dlg.save_finish(task) if mode == "save" else dlg.open_finish(task)
            if gfile:
                result["path"] = gfile.get_path()
            else:
                result["cancelled"] = True
        except Exception:
            result["cancelled"] = True
        loop.quit()

    if mode == "save":
        dialog.save(None, None, on_finish)
    else:
        dialog.open(None, None, on_finish)

    GLib.timeout_add_seconds(270, lambda: (loop.quit(), False)[1])
    loop.run()
    return (True, result["path"], result["cancelled"])


def tkinter_choose(mode: str) -> tuple[bool, str | None, bool]:
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception:
        return (False, None, False)

    try:
        root = tk.Tk()
        root.withdraw()
        if mode == "save":
            path = filedialog.asksaveasfilename(
                title="Export Status Window Backup",
                initialdir=default_backup_dir(),
                initialfile=default_backup_name(),
                defaultextension=".json",
                filetypes=[("JSON Backup", "*.json"), ("All Files", "*.*")],
            )
        else:
            path = filedialog.askopenfilename(
                title="Import Status Window Backup",
                initialdir=default_backup_dir(),
                filetypes=[("JSON Backup", "*.json"), ("All Files", "*.*")],
            )
        root.destroy()
        if not path:
            return (True, None, True)
        return (True, path, False)
    except Exception:
        return (False, None, False)


def choose_path(mode: str) -> tuple[str | None, bool, str | None]:
    for fn in (portal_choose, gtk4_choose, tkinter_choose):
        supported, path, cancelled = fn(mode)
        if supported:
            return (path, cancelled, None)
    return (None, False, "No desktop file dialog available")


def validate_state_payload(raw_obj: dict) -> tuple[dict | None, str | None]:
    """Accept either a wrapped backup envelope or a raw state.json dict."""
    if not isinstance(raw_obj, dict):
        return (None, "Backup file must be a JSON object.")
    if raw_obj.get("plugin") == "ebadshelby/status-window" and isinstance(raw_obj.get("state"), dict):
        state = raw_obj["state"]
    else:
        state = raw_obj

    required_keys = ("level", "stats", "dailyQuests")
    if not all(k in state for k in required_keys):
        return (None, "Not a valid Status Window backup file.")
    if not isinstance(state.get("level"), (int, float)) or state["level"] < 1:
        return (None, "Invalid player level in backup.")
    if not isinstance(state.get("stats"), dict) or not isinstance(state.get("dailyQuests"), list):
        return (None, "Corrupted stats or quests in backup.")

    # Clear machine-specific avatar file paths if those files don't exist here
    for key in ("avatarPath", "avatarRawPath", "avatarOrigPath"):
        val = state.get(key)
        if isinstance(val, str) and val and not os.path.isfile(val):
            state[key] = ""

    return (state, None)


def do_export(state_file: str, dest_path: str) -> dict:
    src = os.path.abspath(os.path.expanduser(state_file))
    if not os.path.isfile(src):
        return {"ok": False, "error": "No saved state found yet."}
    try:
        with open(src, "r", encoding="utf-8") as f:
            state = json.load(f)
    except Exception as e:
        return {"ok": False, "error": f"Failed to read state: {e}"}

    dest = os.path.abspath(os.path.expanduser(dest_path))
    if not dest.lower().endswith(".json"):
        dest += ".json"

    bundle = {
        "plugin": "ebadshelby/status-window",
        "backupVersion": 1,
        "exportedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "state": state,
    }
    try:
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        tmp = dest + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(bundle, f, indent=2, ensure_ascii=False)
        os.replace(tmp, dest)
    except Exception as e:
        return {"ok": False, "error": f"Could not write backup: {e}"}

    return {"ok": True, "path": dest, "filename": os.path.basename(dest)}


def do_import(state_file: str, src_path: str) -> dict:
    src = os.path.abspath(os.path.expanduser(src_path))
    if not os.path.isfile(src):
        return {"ok": False, "error": "Selected backup file not found."}
    try:
        with open(src, "r", encoding="utf-8") as f:
            raw = json.load(f)
    except Exception as e:
        return {"ok": False, "error": f"Invalid JSON: {e}"}

    state, err = validate_state_payload(raw)
    if err or state is None:
        return {"ok": False, "error": err or "Invalid backup"}

    target = os.path.abspath(os.path.expanduser(state_file))
    try:
        os.makedirs(os.path.dirname(target), exist_ok=True)
        if os.path.isfile(target):
            shutil.copy2(target, os.path.join(os.path.dirname(target), "state.pre_import.json"))
        # Bump rev so every open panel refreshes immediately
        state["rev"] = int(state.get("rev", 1)) + 1
        tmp = target + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, ensure_ascii=False)
        os.replace(tmp, target)
    except Exception as e:
        return {"ok": False, "error": f"Could not restore backup: {e}"}

    name = str(state.get("playerName") or "Player")
    lvl = int(state.get("level") or 1)
    return {"ok": True, "summary": f"Restored {name} (LV. {lvl})"}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--state-file", required=True, help="Path to plugin state.json")
    p.add_argument("--file", help="Optional explicit file path (skips GUI dialog)")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--export", action="store_true", help="Export backup JSON")
    group.add_argument("--import", dest="do_import", action="store_true", help="Import backup JSON")
    args = p.parse_args()

    mode = "save" if args.export else "open"
    chosen = args.file
    if not chosen:
        chosen, cancelled, err = choose_path(mode)
        if err:
            emit({"ok": False, "error": err})
        if cancelled or not chosen:
            emit({"ok": False, "cancelled": True})

    if args.export:
        emit(do_export(args.state_file, chosen))
    emit(do_import(args.state_file, chosen))


if __name__ == "__main__":
    main()
