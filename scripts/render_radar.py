#!/usr/bin/env python3
"""Render a crisp anti-aliased glowing radar/spider stat chart PNG for Status Window.
Supports all HUD color presets and an optional weekly-growth ghost polygon."""

import argparse
import glob
import json
import math
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont


def hex_to_rgb(h: str, fallback=(0, 224, 255)):
    h = (h or "").strip().lstrip("#")
    if len(h) >= 6:
        try:
            return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
        except ValueError:
            pass
    return fallback


def load_font(size: int, bold: bool = False):
    var_candidates = [
        "/usr/share/fonts/google-noto-vf/NotoSans[wght].ttf",
        "/usr/share/fonts/google-noto-vf/NotoSansMono[wght].ttf",
    ]
    for path in var_candidates:
        if os.path.exists(path):
            try:
                f = ImageFont.truetype(path, size)
                try:
                    f.set_variation_by_name("Bold" if bold else "Regular")
                except Exception:
                    try:
                        f.set_variation_by_axes([700 if bold else 400, 100])
                    except Exception:
                        pass
                return f
            except OSError:
                continue

    static_candidates = (
        [
            "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/noto/NotoSans-Bold.ttf",
            "/usr/share/fonts/liberation-sans-fonts/LiberationSans-Bold.ttf",
        ]
        if bold
        else [
            "/usr/share/fonts/TTF/DejaVuSans.ttf",
            "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf",
            "/usr/share/fonts/noto/NotoSans-Regular.ttf",
            "/usr/share/fonts/liberation-sans-fonts/LiberationSans-Regular.ttf",
        ]
    )
    for path in static_candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue

    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def polygon_points(cx, cy, radius, n, scale_fn=None):
    pts = []
    for i in range(n):
        angle = -math.pi / 2 + (2 * math.pi * i / n)
        r = radius * (scale_fn(i) if scale_fn else 1.0)
        pts.append((cx + r * math.cos(angle), cy + r * math.sin(angle)))
    return pts


def draw_dashed_polygon(draw, pts, color, width=3, dash=14, gap=10):
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        dx, dy = x2 - x1, y2 - y1
        dist = math.hypot(dx, dy)
        if dist < 1:
            continue
        ux, uy = dx / dist, dy / dist
        pos = 0.0
        while pos < dist:
            end = min(dist, pos + dash)
            draw.line(
                [(x1 + ux * pos, y1 + uy * pos), (x1 + ux * end, y1 + uy * end)],
                fill=color,
                width=width,
            )
            pos += dash + gap


def render_radar(items, out_path, mode="manhwa_cyan", accent_hex="#00E0FF", web_hex="#56E8FF",
                 text_hex="#FFFFFF", muted_hex="#96DAF8"):
    W, H = 1230, 840
    cx, cy = W / 2, H / 2 + 12
    radius = 272

    n = len(items)
    if n < 3:
        return

    accent = hex_to_rgb(accent_hex, (0, 224, 255))
    core = tuple(min(255, int(c + (255 - c) * 0.62)) for c in accent)
    text_rgb = hex_to_rgb(text_hex, (255, 255, 255))
    muted_rgb = hex_to_rgb(muted_hex, (150, 218, 248))
    web_rgb = hex_to_rgb(web_hex, accent) if mode != "noctalia" else text_rgb
    fill_alpha = 82 if mode == "noctalia" else 92

    eff_vals = []
    base_vals = []
    has_growth = False
    for it in items:
        v = float(it.get("value", 1))
        p = float(it.get("progress", 0)) / 30.0
        eff = max(0.0, v + p)
        bv = float(it.get("baseValue", v))
        bp = float(it.get("baseProgress", p * 30.0)) / 30.0
        base = max(0.0, bv + bp)
        eff_vals.append(eff)
        base_vals.append(base)
        if eff - base > 0.08:
            has_growth = True

    max_val = max(eff_vals + base_vals) if eff_vals else 1.0
    scale_max = max(5.0, math.ceil(max_val * 1.2))

    def norm(v):
        ratio = min(1.0, v / scale_max)
        return 0.16 + 0.84 * ratio

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # 1. Concentric 4-tier polygon web rings
    rings = [0.25, 0.50, 0.75, 1.0]
    for idx, rf in enumerate(rings):
        pts = polygon_points(cx, cy, radius * rf, n)
        is_outer = (idx == len(rings) - 1)
        alpha = 140 if is_outer else 68
        lw = 3 if is_outer else 2
        draw.polygon(pts, outline=(*web_rgb, alpha), width=lw)

    # 2. Radial axis spokes
    outer_pts = polygon_points(cx, cy, radius, n)
    for (vx, vy) in outer_pts:
        draw.line([(cx, cy), (vx, vy)], fill=(*web_rgb, 64), width=2)

    # 3. Optional subtle dashed weekly-baseline ghost polygon (visible once you grow this week!)
    if has_growth:
        ghost_pts = polygon_points(cx, cy, radius, n, lambda i: norm(base_vals[i]))
        ghost_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gd = ImageDraw.Draw(ghost_layer)
        gd.polygon(ghost_pts, fill=(*text_rgb, 24))
        draw_dashed_polygon(gd, ghost_pts, (*text_rgb, 145), width=3, dash=14, gap=10)
        img.alpha_composite(ghost_layer)

    # 4. Current glowing data polygon
    data_pts = polygon_points(cx, cy, radius, n, lambda i: norm(eff_vals[i]))

    poly_fill = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(poly_fill).polygon(data_pts, fill=(*accent, fill_alpha))
    img.alpha_composite(poly_fill)

    glow_wide = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gwd = ImageDraw.Draw(glow_wide)
    gwd.polygon(data_pts, outline=(*accent, 235), width=14)
    for (dx, dy) in data_pts:
        gwd.ellipse([dx - 13, dy - 13, dx + 13, dy + 13], fill=(*accent, 240))
    glow_wide = glow_wide.filter(ImageFilter.GaussianBlur(15))
    img.alpha_composite(glow_wide)

    glow_mid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gmd = ImageDraw.Draw(glow_mid)
    gmd.polygon(data_pts, outline=(*accent, 255), width=7)
    for (dx, dy) in data_pts:
        gmd.ellipse([dx - 9, dy - 9, dx + 9, dy + 9], fill=(*accent, 255))
    glow_mid = glow_mid.filter(ImageFilter.GaussianBlur(4))
    img.alpha_composite(glow_mid)

    core_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    cd = ImageDraw.Draw(core_layer)
    cd.polygon(data_pts, outline=(*core, 255), width=4)
    for (dx, dy) in data_pts:
        cd.ellipse([dx - 6, dy - 6, dx + 6, dy + 6], fill=(*core, 255))
    img.alpha_composite(core_layer)

    # 5. Crisp Vertex Labels (adapt font size gently if user has 7+ custom stats)
    font_code = load_font(30 if n >= 7 else 34, bold=True)
    font_val = load_font(30 if n >= 7 else 34, bold=True)
    font_name = load_font(20 if n >= 7 else 22, bold=False)

    label_layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ld = ImageDraw.Draw(label_layer)

    for i, it in enumerate(items):
        angle = -math.pi / 2 + (2 * math.pi * i / n)
        ca, sa = math.cos(angle), math.sin(angle)
        pad_x = 114 if abs(ca) > 0.35 else 60
        pad_y = 66 if abs(sa) > 0.35 else 48
        lx = cx + (radius + pad_x) * ca
        ly = cy + (radius + pad_y) * sa

        code_txt = str(it.get("key", ""))
        val_txt = str(int(it.get("value", 1)))
        name_txt = str(it.get("name", ""))

        cb = ld.textbbox((0, 0), code_txt, font=font_code)
        vb = ld.textbbox((0, 0), val_txt, font=font_val)
        nb = ld.textbbox((0, 0), name_txt, font=font_name)
        cw = cb[2] - cb[0]
        vw = vb[2] - vb[0]
        nw = nb[2] - nb[0]
        gap = 12
        top_w = cw + gap + vw
        top_h = max(cb[3] - cb[1], vb[3] - vb[1])

        tx = max(18, min(W - top_w - 18, lx - top_w / 2))
        ty = max(14, min(H - top_h - 40, ly - top_h / 2 - 12))

        ld.text((tx + 2, ty + 2), code_txt, font=font_code, fill=(0, 10, 26, 200))
        ld.text((tx + cw + gap + 2, ty + 2), val_txt, font=font_val, fill=(0, 10, 26, 200))
        ld.text((tx, ty), code_txt, font=font_code, fill=(*accent, 255))
        ld.text((tx + cw + gap, ty), val_txt, font=font_val, fill=(*text_rgb, 255))

        nx = max(18, min(W - nw - 18, tx + (top_w - nw) / 2))
        ny = ty + top_h + 8
        ld.text((nx + 1, ny + 1), name_txt, font=font_name, fill=(0, 10, 26, 175))
        ld.text((nx, ny), name_txt, font=font_name, fill=(*muted_rgb, 240))

    img.alpha_composite(label_layer)

    final_img = img.resize((820, 560), Image.Resampling.LANCZOS)

    out_dir = os.path.dirname(os.path.abspath(out_path))
    os.makedirs(out_dir, exist_ok=True)
    tmp_path = out_path + ".tmp.png"
    final_img.save(tmp_path)
    os.replace(tmp_path, out_path)

    for old in glob.glob(os.path.join(out_dir, "radar_*.png")):
        if os.path.abspath(old) != os.path.abspath(out_path):
            try:
                os.remove(old)
            except OSError:
                pass


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--data", required=True, help="JSON list of {key, name, value, progress, baseValue, baseProgress}")
    p.add_argument("--out", required=True, help="Output PNG path")
    p.add_argument("--mode", default="manhwa_cyan")
    p.add_argument("--accent", default="#00E0FF")
    p.add_argument("--web", default="#56E8FF")
    p.add_argument("--text", default="#FFFFFF")
    p.add_argument("--muted", default="#96DAF8")
    args = p.parse_args()

    items = json.loads(args.data)
    render_radar(
        items,
        args.out,
        mode=args.mode,
        accent_hex=args.accent,
        web_hex=args.web,
        text_hex=args.text,
        muted_hex=args.muted,
    )


if __name__ == "__main__":
    main()
