"""Pixel-art helpers and fallback sprite library."""
from __future__ import annotations

import base64
import io
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

SPRITES = {
    "orb": [
        "00000000", "00011000", "00122100", "01233210",
        "01233210", "00122100", "00011000", "00000000",
    ],
    "mushroom": [
        "00011000", "00122100", "01233210", "01222210",
        "00133100", "00133100", "00011000", "00000000",
    ],
    "gear": [
        "00100100", "01111110", "01233210", "12333321",
        "12333321", "01233210", "01111110", "00100100",
    ],
    "tower": [
        "00011000", "00122100", "00122100", "01233210",
        "01233210", "01111110", "01111110", "00000000",
    ],
    "star": [
        "00011000", "00011000", "01111110", "00122100",
        "01233210", "01111110", "00100100", "01000010",
    ],
    "shop": [
        "00111100", "01222210", "12333321", "12222221",
        "12333321", "12222221", "12333321", "00000000",
    ],
    "coral": [
        "01000100", "01101100", "01211210", "01222210",
        "00122100", "00122100", "01111110", "00000000",
    ],
    "drone": [
        "00011000", "00111100", "01122110", "11233211",
        "01122110", "00111100", "01000010", "00000000",
    ],
    "lantern": [
        "00011000", "00122100", "01233210", "01233210",
        "01233210", "00122100", "00011000", "00000000",
    ],
    "pot": [
        "00111100", "01222210", "01233210", "00122100",
        "00122100", "00111100", "00000000", "00000000",
    ],
    "crystal": [
        "00011000", "00122100", "01233210", "12333321",
        "12222221", "01233210", "00122100", "00011000",
    ],
    "crown": [
        "01010100", "01111110", "01233210", "01233210",
        "00122100", "00122100", "01111110", "00000000",
    ],
    "wave": [
        "00000000", "00100100", "01311310", "13333331",
        "01233210", "00122100", "00000000", "00000000",
    ],
    "pig": [
        "00444400", "04444440", "44222244", "42522524",
        "42255224", "44222244", "04444440", "00000000",
    ],
    "wolf": [
        "40000004", "43000034", "03333330", "03555530",
        "03343330", "03555530", "03333330", "03000030",
    ],
    "house": [
        "00044000", "00444400", "04444440", "44444444",
        "02222220", "02522520", "02522520", "02255220",
    ],
}

VARIANT_SPRITES = {
    "storybook": ["mushroom", "coral", "pot"],
    "arcade": ["orb", "orb", "orb"],
    "diorama": ["mushroom", "coral", "pot"],
}


def grid_from_strings(rows: list[str] | None) -> list[list[int]] | None:
    if not isinstance(rows, list) or len(rows) != 8:
        return None
    out = []
    for row in rows:
        if not isinstance(row, str) or len(row) != 8 or any(c not in "012345" for c in row):
            return None
        out.append([int(c) for c in row])
    return out


def normalize_sprite(value) -> list[list[int]]:
    if isinstance(value, list) and len(value) == 8 and all(isinstance(r, str) for r in value):
        grid = grid_from_strings(value)
        if grid:
            return grid
    return grid_from_strings(SPRITES["orb"])


def fallback_sprites(variant_id: str) -> dict[str, list[list[int]]]:
    res = VARIANT_SPRITES.get(variant_id, VARIANT_SPRITES["storybook"])
    return {
        "pig": grid_from_strings(SPRITES["pig"]),
        "wolf": grid_from_strings(SPRITES["wolf"]),
        "house_straw": grid_from_strings(SPRITES["house"]),
        "house_wood": grid_from_strings(SPRITES["house"]),
        "house_brick": grid_from_strings(SPRITES["house"]),
        "res_straw": grid_from_strings(SPRITES[res[0]]),
        "res_wood": grid_from_strings(SPRITES[res[1]]),
        "res_brick": grid_from_strings(SPRITES[res[2]]),
        "gen_a": grid_from_strings(SPRITES["gear"]),
        "gen_b": grid_from_strings(SPRITES["shop"]),
        "gen_c": grid_from_strings(SPRITES["tower"]),
    }


def hex_rgb(value: str, fallback=(80, 90, 110)) -> tuple[int, int, int]:
    try:
        value = value.lstrip("#")
        if len(value) != 6:
            return fallback
        return tuple(int(value[i : i + 2], 16) for i in (0, 2, 4))
    except Exception:
        return fallback


def luminance(rgb: tuple[int, int, int]) -> float:
    vals = []
    for c in rgb:
        s = c / 255.0
        vals.append(s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4)
    return 0.2126 * vals[0] + 0.7152 * vals[1] + 0.0722 * vals[2]


def contrast(a: tuple[int, int, int], b: tuple[int, int, int]) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def render_sprite(grid: list[list[int]], palette: list[str], scale: int = 12, bg=None) -> Image.Image:
    colors = [hex_rgb(c) for c in palette]
    bg = bg if bg is not None else colors[0]
    img = Image.new("RGBA", (8 * scale, 8 * scale), (*bg, 255))
    d = ImageDraw.Draw(img)
    for y, row in enumerate(grid):
        for x, v in enumerate(row):
            if 1 <= v < len(colors):
                d.rectangle(
                    [x * scale, y * scale, (x + 1) * scale - 1, (y + 1) * scale - 1],
                    fill=(*colors[v], 255),
                )
    return img


def sprite_data_url(grid: list[list[int]], palette: list[str], scale: int = 12) -> str:
    img = render_sprite(grid, palette, scale)
    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


def visual_score(spec) -> float:
    colors = [hex_rgb(c) for c in spec.palette]
    distinct = len({tuple(c) for c in colors})
    bg = colors[0]
    contrast_score = min(1.0, contrast(bg, colors[2]) / 7.0) * 0.35 + min(1.0, contrast(bg, colors[3]) / 5.0) * 0.15
    palette_score = min(1.0, distinct / 6.0) * 0.2
    valid = 0
    for key in ["pig", "wolf", "house_straw", "house_wood", "house_brick", "res_straw", "res_wood", "res_brick", "gen_a", "gen_b", "gen_c"]:
        grid = spec.sprites.get(key)
        if isinstance(grid, list) and len(grid) == 8 and all(len(r) == 8 for r in grid):
            valid += 1
    sprite_score = valid / 11 * 0.2
    ui_score = 0.1 if len(spec.ui_notes) > 20 else 0.0
    return round(min(1.0, contrast_score + palette_score + sprite_score + ui_score), 3)


def render_preview(spec, path: str) -> None:
    """A polished mock of the playable game, used in the report."""
    colors = [hex_rgb(c) for c in spec.palette]
    bg, panel, ink = colors[0], colors[1], colors[4] if len(colors) > 4 else (240, 240, 240)
    accent, accent2 = colors[2], colors[3]
    W, H = 1200, 760
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    # subtle pixel grid
    for x in range(0, W, 24):
        for y in range(0, H, 24):
            if (x // 24 + y // 24) % 7 == 0:
                d.rectangle([x, y, x + 3, y + 3], fill=tuple(min(255, c + 18) for c in bg))
    # header
    d.rectangle([0, 0, W, 92], fill=panel)
    d.rectangle([0, 90, W, 96], fill=accent)
    d.text((34, 20), spec.title.upper(), font=ImageFont.truetype(BOLD, 38), fill=ink)
    d.text((36, 66), spec.tagline, font=ImageFont.truetype(FONT, 16), fill=tuple(int(c * 0.75 + bg[i] * 0.25) for i, c in enumerate(ink)))
    # resource
    res = render_sprite(spec.sprites["resource"], spec.palette, 8, panel)
    img.paste(res, (1010, 14), res)
    d.text((1074, 22), spec.resource_name.upper(), font=ImageFont.truetype(BOLD, 13), fill=accent2)
    d.text((1074, 40), "1.24K", font=ImageFont.truetype(BOLD, 24), fill=ink)
    # click card
    d.rounded_rectangle([34, 126, 380, 520], radius=10, fill=panel, outline=accent, width=3)
    d.text((58, 146), "GATHER", font=ImageFont.truetype(BOLD, 20), fill=accent2)
    orb = render_sprite(spec.sprites["resource"], spec.palette, 17, panel)
    img.paste(orb, (128, 190), orb)
    d.text((58, 370), f"+{spec.click_power:.0f} {spec.resource_name.lower()} / click", font=ImageFont.truetype(FONT, 18), fill=ink)
    d.rounded_rectangle([64, 420, 350, 474], radius=6, fill=accent, outline=ink, width=2)
    d.text((138, 432), "CLICK TO GATHER", font=ImageFont.truetype(BOLD, 17), fill=bg)
    # progress
    d.text((34, 548), spec.goal_name, font=ImageFont.truetype(BOLD, 19), fill=ink)
    d.rounded_rectangle([34, 580, 1166, 606], radius=8, fill=panel, outline=ink, width=2)
    d.rounded_rectangle([37, 583, 37 + int(1126 * 0.64), 603], radius=6, fill=accent2)
    d.text((1090, 548), "64%", font=ImageFont.truetype(BOLD, 18), fill=accent2)
    # generators
    d.text((414, 126), "AUTOMATE", font=ImageFont.truetype(BOLD, 20), fill=accent2)
    for i, g in enumerate(spec.generators[:4]):
        col, row = i % 2, i // 2
        x = 414 + col * 378
        y = 160 + row * 190
        d.rounded_rectangle([x, y, x + 356, y + 168], radius=8, fill=panel, outline=accent, width=2)
        sp = render_sprite(spec.sprites.get(g.id, spec.sprites["resource"]), spec.palette, 7, panel)
        img.paste(sp, (x + 16, y + 18), sp)
        d.text((x + 94, y + 20), g.name, font=ImageFont.truetype(BOLD, 16), fill=ink)
        d.text((x + 94, y + 44), f"+{g.production:.1f}/s", font=ImageFont.truetype(FONT, 14), fill=accent2)
        d.text((x + 16, y + 112), f"COST {int(g.base_cost):,}", font=ImageFont.truetype(BOLD, 13), fill=ink)
        d.rounded_rectangle([x + 214, y + 118, x + 338, y + 154], radius=5, fill=accent, outline=ink, width=2)
        d.text((x + 246, y + 126), "BUY", font=ImageFont.truetype(BOLD, 14), fill=bg)
    # upgrades
    d.text((34, 636), "UPGRADES", font=ImageFont.truetype(BOLD, 18), fill=accent2)
    for i, u in enumerate(spec.upgrades[:3]):
        x = 34 + i * 380
        d.rounded_rectangle([x, 666, x + 356, 728], radius=7, fill=panel, outline=accent2, width=2)
        d.text((x + 12, 676), u.name, font=ImageFont.truetype(BOLD, 14), fill=ink)
        d.text((x + 12, 698), f"{int(u.cost):,}  ×{u.multiplier:.1f}", font=ImageFont.truetype(FONT, 13), fill=accent2)
    img.save(path)
