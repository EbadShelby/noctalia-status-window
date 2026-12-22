#!/usr/bin/env python3
"""Native profile picture picker, interactive GTK4 cropper & crisp avatar processor.

Picker order:
  1. xdg-desktop-portal FileChooser.OpenFile via GLib/Gio D-Bus (opens Luciole / native Wayland chooser)
  2. GTK4 Gtk.FileDialog fallback
  3. Tkinter filedialog fallback

Interactive Crop (--crop):
  - Native Wayland GTK4 + Cairo window matching the Status Window dark HUD aesthetic
  - Drag to pan, scroll wheel or slider to zoom (1.0x - 4.0x), double-click or Reset to center
  - Live Square / Circle shape preview & toggle, Enter to apply, Esc to cancel

Processing:
  - EXIF auto-transpose (fixes rotated phone/camera JPEGs)
  - Saves capped original copy as avatar_orig.png (enables re-cropping anytime)
  - Sub-pixel Lanczos crop directly from original into 192x192 avatar_raw.png
  - Applies 3x supersampled anti-aliased alpha mask -> atomic avatar_<ms>.png
"""

import argparse
import glob
import json
import math
import os
import sys
import time
import urllib.parse

from PIL import Image, ImageDraw, ImageOps

AVATAR_SIZE = 192
MAX_ORIG_DIM = 1600
MAX_PREVIEW_DIM = 1200
CANVAS_SIZE = 360
CROP_SIZE = 280
MIN_ZOOM = 1.0
MAX_ZOOM = 4.0


def emit(payload: dict, exit_code: int = 0):
    sys.stdout.write(json.dumps(payload) + "\n")
    sys.stdout.flush()
    sys.exit(exit_code)


def default_pictures_dir() -> str:
    pics = os.path.expanduser("~/Pictures")
    if os.path.isdir(pics):
        return pics
    return os.path.expanduser("~")


def hex_to_rgb_f(hex_str: str, fallback=(0.337, 0.933, 1.0)):
    h = (hex_str or "").strip().lstrip("#")
    if len(h) >= 6:
        try:
            return (
                int(h[0:2], 16) / 255.0,
                int(h[2:4], 16) / 255.0,
                int(h[4:6], 16) / 255.0,
            )
        except ValueError:
            pass
    return fallback


def normalize_accent_hex(hex_str: str) -> str:
    h = (hex_str or "").strip().lstrip("#")
    if len(h) >= 6:
        try:
            int(h[:6], 16)
            return "#" + h[:6].upper()
        except ValueError:
            pass
    return "#56EEFF"


def pick_via_portal() -> tuple[bool, str | None, bool]:
    """Returns (supported, selected_path, cancelled)."""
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
    token = f"sw_avatar_{os.getpid()}_{int(time.time() * 1000)}"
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
        image_filter = (
            "Images",
            [
                (0, "*.png"), (0, "*.PNG"),
                (0, "*.jpg"), (0, "*.JPG"),
                (0, "*.jpeg"), (0, "*.JPEG"),
                (0, "*.webp"), (0, "*.WEBP"),
                (0, "*.bmp"), (0, "*.BMP"),
                (0, "*.gif"), (0, "*.GIF"),
            ],
        )
        all_filter = ("All Files", [(0, "*")])

        options = {
            "handle_token": GLib.Variant("s", token),
            "accept_label": GLib.Variant("s", "Select"),
            "multiple": GLib.Variant("b", False),
            "filters": GLib.Variant("a(sa(us))", [image_filter, all_filter]),
            "current_folder": GLib.Variant.new_bytestring(
                os.fsencode(default_pictures_dir())
            ),
        }

        bus.call_sync(
            "org.freedesktop.portal.Desktop",
            "/org/freedesktop/portal/desktop",
            "org.freedesktop.portal.FileChooser",
            "OpenFile",
            GLib.Variant("(ssa{sv})", ("", "Choose Profile Picture", options)),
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


def pick_via_gtk4() -> tuple[bool, str | None, bool]:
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
    dialog.set_title("Choose Profile Picture")
    try:
        dialog.set_initial_folder(Gio.File.new_for_path(default_pictures_dir()))
    except Exception:
        pass

    img_filter = Gtk.FileFilter()
    img_filter.set_name("Images")
    for pat in ("*.png", "*.jpg", "*.jpeg", "*.webp", "*.bmp", "*.gif"):
        img_filter.add_pattern(pat)
    filters = Gio.ListStore.new(Gtk.FileFilter)
    filters.append(img_filter)
    dialog.set_filters(filters)

    def on_finish(dlg, task):
        try:
            gfile = dlg.open_finish(task)
            if gfile:
                result["path"] = gfile.get_path()
            else:
                result["cancelled"] = True
        except Exception:
            result["cancelled"] = True
        loop.quit()

    dialog.open(None, None, on_finish)
    GLib.timeout_add_seconds(270, lambda: (loop.quit(), False)[1])
    loop.run()
    return (True, result["path"], result["cancelled"])


def pick_via_tkinter() -> tuple[bool, str | None, bool]:
    try:
        import tkinter as tk
        from tkinter import filedialog
    except Exception:
        return (False, None, False)

    try:
        root = tk.Tk()
        root.withdraw()
        path = filedialog.askopenfilename(
            title="Choose Profile Picture",
            initialdir=default_pictures_dir(),
            filetypes=[
                ("Images", "*.png *.jpg *.jpeg *.webp *.bmp *.gif"),
                ("All Files", "*.*"),
            ],
        )
        root.destroy()
        if not path:
            return (True, None, True)
        return (True, path, False)
    except Exception:
        return (False, None, False)


def pick_file() -> tuple[str | None, bool, str | None]:
    for picker in (pick_via_portal, pick_via_gtk4, pick_via_tkinter):
        supported, path, cancelled = picker()
        if supported:
            return (path, cancelled, None)
    return (None, False, "No desktop file picker available")


def compute_crop_box(src_w: int, src_h: int, zoom: float, off_x: float, off_y: float):
    """Map canvas pan/zoom state into exact floating-point (sx0, sy0, sx1, sy1) source pixels."""
    base_scale = max(CROP_SIZE / float(src_w), CROP_SIZE / float(src_h))
    scale = base_scale * max(MIN_ZOOM, min(MAX_ZOOM, float(zoom)))
    disp_w = src_w * scale
    disp_h = src_h * scale
    max_off_x = max(0.0, (disp_w - CROP_SIZE) / 2.0)
    max_off_y = max(0.0, (disp_h - CROP_SIZE) / 2.0)
    cx_off = max(-max_off_x, min(max_off_x, float(off_x)))
    cy_off = max(-max_off_y, min(max_off_y, float(off_y)))

    sx0 = (disp_w / 2.0 - cx_off - CROP_SIZE / 2.0) / scale
    sy0 = (disp_h / 2.0 - cy_off - CROP_SIZE / 2.0) / scale
    span = CROP_SIZE / scale
    sx0 = max(0.0, min(float(src_w) - span, sx0))
    sy0 = max(0.0, min(float(src_h) - span, sy0))
    return (sx0, sy0, min(float(src_w), sx0 + span), min(float(src_h), sy0 + span))


def add_rounded_rect_path(cr, x: float, y: float, w: float, h: float, r: float):
    r = min(r, w / 2.0, h / 2.0)
    cr.new_sub_path()
    cr.arc(x + w - r, y + r, r, -math.pi / 2.0, 0.0)
    cr.arc(x + w - r, y + h - r, r, 0.0, math.pi / 2.0)
    cr.arc(x + r, y + h - r, r, math.pi / 2.0, math.pi)
    cr.arc(x + r, y + r, r, math.pi, 3.0 * math.pi / 2.0)
    cr.close_path()


def pil_to_cairo_surface(pil_rgba: Image.Image):
    import cairo

    premul = pil_rgba.convert("RGBa")
    r, g, b, a = premul.split()
    buf = bytearray(Image.merge("RGBA", (b, g, r, a)).tobytes())
    surf = cairo.ImageSurface.create_for_data(
        buf,
        cairo.FORMAT_ARGB32,
        pil_rgba.width,
        pil_rgba.height,
        pil_rgba.width * 4,
    )
    return surf, buf


def run_crop_dialog(pil_rgba: Image.Image, initial_shape: str = "square", accent_hex: str = "#56EEFF"):
    """Open a native GTK4 crop window. Returns (accepted, crop_box, chosen_shape)."""
    try:
        import cairo
        import gi
        gi.require_version("Gtk", "4.0")
        from gi.repository import Gdk, GLib, Gtk
    except Exception:
        return (True, None, initial_shape)

    try:
        if not Gtk.init_check():
            return (True, None, initial_shape)
    except Exception:
        return (True, None, initial_shape)

    accent_hex = normalize_accent_hex(accent_hex)
    accent_rgb = hex_to_rgb_f(accent_hex)

    src_w, src_h = pil_rgba.size
    # Build a fast display surface capped at MAX_PREVIEW_DIM while computing exact coords in src pixels
    preview = pil_rgba
    if max(src_w, src_h) > MAX_PREVIEW_DIM:
        preview = pil_rgba.copy()
        preview.thumbnail((MAX_PREVIEW_DIM, MAX_PREVIEW_DIM), Image.Resampling.LANCZOS)
    prev_w, prev_h = preview.size
    surface, surface_buf = pil_to_cairo_surface(preview)

    state = {
        "zoom": 1.0,
        "off_x": 0.0,
        "off_y": 0.0,
        "shape": "circle" if initial_shape == "circle" else "square",
        "dragging": False,
        "drag_x0": 0.0,
        "drag_y0": 0.0,
        "mouse_x": CANVAS_SIZE / 2.0,
        "mouse_y": CANVAS_SIZE / 2.0,
        "updating_scale": False,
        "accepted": False,
        "done": False,
    }
    base_scale = max(CROP_SIZE / float(src_w), CROP_SIZE / float(src_h))

    def clamp_offsets():
        scale = base_scale * state["zoom"]
        disp_w = src_w * scale
        disp_h = src_h * scale
        max_x = max(0.0, (disp_w - CROP_SIZE) / 2.0)
        max_y = max(0.0, (disp_h - CROP_SIZE) / 2.0)
        state["off_x"] = max(-max_x, min(max_x, state["off_x"]))
        state["off_y"] = max(-max_y, min(max_y, state["off_y"]))

    # Dark HUD CSS matching Status Window aesthetics
    css = f"""
    window.sw-crop-win {{
        background-color: #071426;
        color: #EBFBFF;
    }}
    .sw-header-title {{
        font-weight: 700;
        font-size: 14px;
        color: #FFFFFF;
    }}
    .sw-hint {{
        font-size: 11px;
        color: #8FD3F4;
    }}
    .sw-zoom-val {{
        font-weight: 700;
        font-size: 12px;
        color: {accent_hex};
        min-width: 38px;
    }}
    .sw-canvas-frame {{
        border-radius: 8px;
        border: 1px solid alpha({accent_hex}, 0.45);
        background-color: #040D1A;
    }}
    button.sw-btn {{
        background-image: none;
        background-color: #0D2240;
        color: #D8F5FF;
        border: 1px solid alpha({accent_hex}, 0.35);
        border-radius: 6px;
        padding: 6px 12px;
        font-weight: 600;
        font-size: 12px;
    }}
    button.sw-btn:hover {{
        background-color: #14325C;
        border-color: {accent_hex};
    }}
    button.sw-btn-active {{
        background-image: none;
        background-color: alpha({accent_hex}, 0.22);
        color: #FFFFFF;
        border: 1px solid {accent_hex};
        border-radius: 6px;
        padding: 4px 10px;
        font-weight: 700;
        font-size: 11px;
    }}
    button.sw-btn-pill {{
        background-image: none;
        background-color: #0B1B33;
        color: #96CBE6;
        border: 1px solid alpha({accent_hex}, 0.25);
        border-radius: 6px;
        padding: 4px 10px;
        font-weight: 600;
        font-size: 11px;
    }}
    button.sw-btn-primary {{
        background-image: none;
        background-color: {accent_hex};
        color: #041224;
        border: 1px solid {accent_hex};
        border-radius: 6px;
        padding: 6px 16px;
        font-weight: 700;
        font-size: 12px;
    }}
    button.sw-btn-primary:hover {{
        opacity: 0.92;
    }}
    scale trough {{
        background-color: #0D2240;
        min-height: 6px;
        border-radius: 3px;
    }}
    scale highlight {{
        background-color: {accent_hex};
        border-radius: 3px;
    }}
    scale slider {{
        background-color: #FFFFFF;
        border: 2px solid {accent_hex};
        min-width: 14px;
        min-height: 14px;
        border-radius: 99px;
    }}
    """

    provider = Gtk.CssProvider()
    provider.load_from_string(css)
    display = Gdk.Display.get_default()
    if display:
        Gtk.StyleContext.add_provider_for_display(
            display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    loop = GLib.MainLoop()
    win = Gtk.Window(title="Crop Profile Picture")
    win.add_css_class("sw-crop-win")
    win.set_resizable(False)
    win.set_default_size(400, 505)

    root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
    root.set_margin_top(14)
    root.set_margin_bottom(14)
    root.set_margin_start(16)
    root.set_margin_end(16)
    win.set_child(root)

    # Top row: hint + Square / Circle live shape switcher
    top_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    hint_lbl = Gtk.Label(label="Drag to pan  •  Scroll to zoom")
    hint_lbl.add_css_class("sw-hint")
    hint_lbl.set_hexpand(True)
    hint_lbl.set_xalign(0.0)
    top_row.append(hint_lbl)

    btn_square = Gtk.Button(label="Square")
    btn_circle = Gtk.Button(label="Circle")
    top_row.append(btn_square)
    top_row.append(btn_circle)
    root.append(top_row)

    def refresh_shape_btns():
        is_circle = state["shape"] == "circle"
        btn_square.set_css_classes(["sw-btn-pill" if is_circle else "sw-btn-active"])
        btn_circle.set_css_classes(["sw-btn-active" if is_circle else "sw-btn-pill"])

    refresh_shape_btns()

    # Canvas drawing area
    canvas_frame = Gtk.Box()
    canvas_frame.add_css_class("sw-canvas-frame")
    canvas_frame.set_halign(Gtk.Align.CENTER)
    canvas_frame.set_overflow(Gtk.Overflow.HIDDEN)

    area = Gtk.DrawingArea()
    area.set_content_width(CANVAS_SIZE)
    area.set_content_height(CANVAS_SIZE)
    area.set_cursor(Gdk.Cursor.new_from_name("grab"))
    canvas_frame.append(area)
    root.append(canvas_frame)

    # Keep buffer alive on widget reference
    area._sw_surface_buf = surface_buf

    def on_draw(_area, cr, width, height):
        cx, cy = width / 2.0, height / 2.0
        crop_x = cx - CROP_SIZE / 2.0
        crop_y = cy - CROP_SIZE / 2.0

        # 1. Subtle dark checkerboard background (for transparent PNGs)
        cell = 12
        cr.set_source_rgb(0.04, 0.09, 0.16)
        cr.rectangle(0, 0, width, height)
        cr.fill()
        cr.set_source_rgb(0.06, 0.13, 0.22)
        for y in range(0, height, cell):
            for x in range(0, width, cell):
                if ((x // cell) + (y // cell)) % 2 == 0:
                    cr.rectangle(x, y, cell, cell)
        cr.fill()

        # 2. Draw positioned & zoomed photo
        scale = base_scale * state["zoom"]
        disp_w = src_w * scale
        disp_h = src_h * scale
        img_x = cx + state["off_x"] - disp_w / 2.0
        img_y = cy + state["off_y"] - disp_h / 2.0

        cr.save()
        cr.translate(img_x, img_y)
        cr.scale(disp_w / float(prev_w), disp_h / float(prev_h))
        cr.set_source_surface(surface, 0, 0)
        pat = cr.get_source()
        pat.set_filter(cairo.FILTER_BILINEAR)
        cr.paint()
        cr.restore()

        # 3. Dimmed overlay outside the crop shape (EVEN_ODD cutout)
        cr.save()
        cr.set_fill_rule(cairo.FILL_RULE_EVEN_ODD)
        cr.rectangle(0, 0, width, height)
        if state["shape"] == "circle":
            cr.new_sub_path()
            cr.arc(cx, cy, CROP_SIZE / 2.0, 0.0, 2.0 * math.pi)
        else:
            add_rounded_rect_path(cr, crop_x, crop_y, CROP_SIZE, CROP_SIZE, CROP_SIZE * 0.145)
        cr.set_source_rgba(0.02, 0.05, 0.11, 0.70)
        cr.fill()
        cr.restore()

        # 4. Subtle 3x3 framing grid inside crop area (brighter while dragging)
        cr.save()
        if state["shape"] == "circle":
            cr.arc(cx, cy, CROP_SIZE / 2.0, 0.0, 2.0 * math.pi)
        else:
            add_rounded_rect_path(cr, crop_x, crop_y, CROP_SIZE, CROP_SIZE, CROP_SIZE * 0.145)
        cr.clip()
        grid_alpha = 0.28 if state["dragging"] else 0.11
        cr.set_source_rgba(1.0, 1.0, 1.0, grid_alpha)
        cr.set_line_width(1.0)
        for frac in (1.0 / 3.0, 2.0 / 3.0):
            gx = crop_x + CROP_SIZE * frac
            gy = crop_y + CROP_SIZE * frac
            cr.move_to(gx, crop_y)
            cr.line_to(gx, crop_y + CROP_SIZE)
            cr.move_to(crop_x, gy)
            cr.line_to(crop_x + CROP_SIZE, gy)
        cr.stroke()
        cr.restore()

        # 5. Glowing accent crop outline
        cr.save()
        if state["shape"] == "circle":
            cr.arc(cx, cy, CROP_SIZE / 2.0, 0.0, 2.0 * math.pi)
        else:
            add_rounded_rect_path(cr, crop_x, crop_y, CROP_SIZE, CROP_SIZE, CROP_SIZE * 0.145)
        cr.set_source_rgba(accent_rgb[0], accent_rgb[1], accent_rgb[2], 0.95)
        cr.set_line_width(2.0)
        cr.stroke()
        cr.restore()

    area.set_draw_func(on_draw)

    # Zoom bar
    zoom_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    zoom_lbl = Gtk.Label(label="Zoom")
    zoom_lbl.add_css_class("sw-hint")
    zoom_scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, MIN_ZOOM, MAX_ZOOM, 0.01)
    zoom_scale.set_draw_value(False)
    zoom_scale.set_value(1.0)
    zoom_scale.set_hexpand(True)
    zoom_val = Gtk.Label(label="1.0×")
    zoom_val.add_css_class("sw-zoom-val")
    zoom_val.set_xalign(1.0)
    zoom_row.append(zoom_lbl)
    zoom_row.append(zoom_scale)
    zoom_row.append(zoom_val)
    root.append(zoom_row)

    def apply_zoom(new_zoom: float, anchor_x: float | None = None, anchor_y: float | None = None):
        old_zoom = state["zoom"]
        new_zoom = max(MIN_ZOOM, min(MAX_ZOOM, new_zoom))
        if abs(new_zoom - old_zoom) < 1e-4:
            return
        ratio = new_zoom / old_zoom
        if anchor_x is not None and anchor_y is not None:
            dx = anchor_x - CANVAS_SIZE / 2.0
            dy = anchor_y - CANVAS_SIZE / 2.0
            state["off_x"] = dx - (dx - state["off_x"]) * ratio
            state["off_y"] = dy - (dy - state["off_y"]) * ratio
        else:
            state["off_x"] *= ratio
            state["off_y"] *= ratio
        state["zoom"] = new_zoom
        clamp_offsets()
        state["updating_scale"] = True
        zoom_scale.set_value(new_zoom)
        state["updating_scale"] = False
        zoom_val.set_label(f"{new_zoom:.1f}×")
        area.queue_draw()

    def reset_view():
        state["zoom"] = 1.0
        state["off_x"] = 0.0
        state["off_y"] = 0.0
        state["updating_scale"] = True
        zoom_scale.set_value(1.0)
        state["updating_scale"] = False
        zoom_val.set_label("1.0×")
        area.queue_draw()

    def on_scale_changed(sc):
        if state["updating_scale"]:
            return
        apply_zoom(sc.get_value())

    zoom_scale.connect("value-changed", on_scale_changed)

    def set_shape(sh):
        state["shape"] = sh
        refresh_shape_btns()
        area.queue_draw()

    btn_square.connect("clicked", lambda _b: set_shape("square"))
    btn_circle.connect("clicked", lambda _b: set_shape("circle"))

    # Drag gesture to pan
    drag = Gtk.GestureDrag()

    def on_drag_begin(_g, _sx, _sy):
        state["dragging"] = True
        state["drag_x0"] = state["off_x"]
        state["drag_y0"] = state["off_y"]
        area.set_cursor(Gdk.Cursor.new_from_name("grabbing"))
        area.queue_draw()

    def on_drag_update(_g, ox, oy):
        state["off_x"] = state["drag_x0"] + ox
        state["off_y"] = state["drag_y0"] + oy
        clamp_offsets()
        area.queue_draw()

    def on_drag_end(_g, _ox, _oy):
        state["dragging"] = False
        area.set_cursor(Gdk.Cursor.new_from_name("grab"))
        area.queue_draw()

    drag.connect("drag-begin", on_drag_begin)
    drag.connect("drag-update", on_drag_update)
    drag.connect("drag-end", on_drag_end)
    area.add_controller(drag)

    # Track cursor for cursor-centered wheel zoom
    motion = Gtk.EventControllerMotion()

    def on_motion(_c, x, y):
        state["mouse_x"] = x
        state["mouse_y"] = y

    motion.connect("motion", on_motion)
    area.add_controller(motion)

    # Scroll wheel zoom
    scroll = Gtk.EventControllerScroll.new(Gtk.EventControllerScrollFlags.VERTICAL)

    def on_scroll(_c, _dx, dy):
        if dy == 0:
            return False
        factor = 1.12 if dy < 0 else (1.0 / 1.12)
        apply_zoom(state["zoom"] * factor, state["mouse_x"], state["mouse_y"])
        return True

    scroll.connect("scroll", on_scroll)
    area.add_controller(scroll)

    # Double-click resets zoom & pan
    dbl = Gtk.GestureClick()

    def on_pressed(_g, n_press, _x, _y):
        if n_press == 2:
            reset_view()

    dbl.connect("pressed", on_pressed)
    area.add_controller(dbl)

    # Action bar
    act_row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
    btn_reset = Gtk.Button(label="Reset")
    btn_reset.add_css_class("sw-btn")
    btn_reset.connect("clicked", lambda _b: reset_view())

    spacer = Gtk.Box()
    spacer.set_hexpand(True)

    btn_cancel = Gtk.Button(label="Cancel")
    btn_cancel.add_css_class("sw-btn")

    btn_apply = Gtk.Button(label="Apply")
    btn_apply.add_css_class("sw-btn-primary")

    act_row.append(btn_reset)
    act_row.append(spacer)
    act_row.append(btn_cancel)
    act_row.append(btn_apply)
    root.append(act_row)

    def finish(accepted: bool):
        if state["done"]:
            return
        state["accepted"] = accepted
        state["done"] = True
        win.close()
        loop.quit()

    btn_cancel.connect("clicked", lambda _b: finish(False))
    btn_apply.connect("clicked", lambda _b: finish(True))

    def on_close_request(_w):
        if not state["done"]:
            state["accepted"] = False
            state["done"] = True
            loop.quit()
        return False

    win.connect("close-request", on_close_request)

    # Keyboard shortcuts: Enter = Apply, Esc = Cancel
    key_ctrl = Gtk.EventControllerKey()

    def on_key(_c, keyval, _keycode, _mods):
        if keyval in (Gdk.KEY_Return, Gdk.KEY_KP_Enter):
            finish(True)
            return True
        if keyval == Gdk.KEY_Escape:
            finish(False)
            return True
        return False

    key_ctrl.connect("key-pressed", on_key)
    win.add_controller(key_ctrl)

    win.present()
    GLib.timeout_add_seconds(270, lambda: (finish(False), False)[1])
    loop.run()

    if not state["accepted"]:
        return (False, None, state["shape"])

    crop_box = compute_crop_box(src_w, src_h, state["zoom"], state["off_x"], state["off_y"])
    return (True, crop_box, state["shape"])


def make_alpha_mask(size: int, shape: str) -> Image.Image:
    ss = 3
    big = size * ss
    mask = Image.new("L", (big, big), 0)
    draw = ImageDraw.Draw(mask)
    if shape == "circle":
        draw.ellipse([0, 0, big - 1, big - 1], fill=255)
    else:
        rad = int(round(size * 0.145 * ss))
        draw.rounded_rectangle([0, 0, big - 1, big - 1], radius=rad, fill=255)
    return mask.resize((size, size), Image.Resampling.LANCZOS)


def process_avatar(
    source_path: str,
    data_dir: str,
    shape: str,
    interactive_crop: bool = False,
    accent_hex: str = "#56EEFF",
) -> dict:
    src = os.path.abspath(os.path.expanduser(source_path))
    if not os.path.isfile(src):
        return {"ok": False, "error": "Image file not found"}

    os.makedirs(data_dir, exist_ok=True)
    raw_path = os.path.join(data_dir, "avatar_raw.png")
    orig_path = os.path.join(data_dir, "avatar_orig.png")

    try:
        with Image.open(src) as opened:
            img = ImageOps.exif_transpose(opened).convert("RGBA")
    except Exception as e:
        return {"ok": False, "error": f"Unsupported image: {e}"}

    crop_box = None
    final_shape = "circle" if shape == "circle" else "square"
    if interactive_crop:
        accepted, crop_box, final_shape = run_crop_dialog(img, final_shape, accent_hex)
        if not accepted:
            return {"ok": False, "cancelled": True}

    # Cache capped original image so the user can re-crop anytime without re-picking the file
    if os.path.abspath(src) != os.path.abspath(raw_path):
        if os.path.abspath(src) != os.path.abspath(orig_path):
            orig_copy = img.copy()
            if max(orig_copy.width, orig_copy.height) > MAX_ORIG_DIM:
                orig_copy.thumbnail((MAX_ORIG_DIM, MAX_ORIG_DIM), Image.Resampling.LANCZOS)
            tmp_orig = orig_path + ".tmp.png"
            orig_copy.save(tmp_orig, "PNG")
            os.replace(tmp_orig, orig_path)

    if crop_box is not None:
        square = img.resize((AVATAR_SIZE, AVATAR_SIZE), resample=Image.Resampling.LANCZOS, box=crop_box)
    else:
        square = ImageOps.fit(img, (AVATAR_SIZE, AVATAR_SIZE), method=Image.Resampling.LANCZOS)

    if os.path.abspath(src) != os.path.abspath(raw_path) or crop_box is not None:
        tmp_raw = raw_path + ".tmp.png"
        square.save(tmp_raw, "PNG")
        os.replace(tmp_raw, raw_path)

    mask = make_alpha_mask(AVATAR_SIZE, final_shape)
    r, g, b, a = square.split()
    combined_alpha = Image.composite(a, Image.new("L", (AVATAR_SIZE, AVATAR_SIZE), 0), mask)
    out_img = Image.merge("RGBA", (r, g, b, combined_alpha))

    out_path = os.path.join(data_dir, f"avatar_{int(time.time() * 1000)}.png")
    tmp_out = out_path + ".tmp.png"
    out_img.save(tmp_out, "PNG")
    os.replace(tmp_out, out_path)

    # Clean up previous rendered avatar_*.png (preserve avatar_raw.png & avatar_orig.png)
    keep = {os.path.abspath(out_path), os.path.abspath(raw_path), os.path.abspath(orig_path)}
    for old in glob.glob(os.path.join(data_dir, "avatar_*.png")):
        if os.path.abspath(old) not in keep:
            try:
                os.remove(old)
            except OSError:
                pass

    return {
        "ok": True,
        "path": out_path,
        "rawPath": raw_path,
        "origPath": orig_path if os.path.isfile(orig_path) else raw_path,
        "shape": final_shape,
    }


def clear_avatars(data_dir: str) -> dict:
    for path in glob.glob(os.path.join(data_dir, "avatar_*.png")):
        try:
            os.remove(path)
        except OSError:
            pass
    return {"ok": True}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data-dir", required=True, help="Plugin data directory")
    p.add_argument("--shape", default="square", choices=["square", "circle"])
    p.add_argument("--crop", action="store_true", help="Open interactive GTK4 cropper")
    p.add_argument("--accent", default="#56EEFF", help="Theme accent hex color")
    group = p.add_mutually_exclusive_group(required=True)
    group.add_argument("--pick", action="store_true", help="Open native file chooser")
    group.add_argument("--source", help="Process an existing image path directly")
    group.add_argument("--clear", action="store_true", help="Delete cached avatar PNGs")
    args = p.parse_args()

    if args.clear:
        emit(clear_avatars(args.data_dir))

    if args.pick:
        chosen, cancelled, err = pick_file()
        if err:
            emit({"ok": False, "error": err})
        if cancelled or not chosen:
            emit({"ok": False, "cancelled": True})
        emit(
            process_avatar(
                chosen,
                args.data_dir,
                args.shape,
                interactive_crop=args.crop,
                accent_hex=args.accent,
            )
        )

    emit(
        process_avatar(
            args.source,
            args.data_dir,
            args.shape,
            interactive_crop=args.crop,
            accent_hex=args.accent,
        )
    )


if __name__ == "__main__":
    main()
