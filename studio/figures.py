"""Report figures for Studio 448."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from .render import _font, _hex
from .schema import normalize_spec
from .sprites import hex_rgb, render_sprite

OUT = Path(__file__).resolve().parent.parent / "report"
RES = Path(__file__).resolve().parent.parent / "results"


def _load_spec(name="storybook_studio"):
    data = json.loads((Path(__file__).resolve().parent.parent / "games" / f"{name}.json").read_text())
    return normalize_spec(data, name.split("_")[0], source=data.get("source", "studio"))


def _box(d, xy, title, body, fill, edge, title_size=18, body_size=12):
    x0, y0, x1, y1 = xy
    d.rounded_rectangle(xy, radius=10, fill=fill, outline=edge, width=3)
    d.text((x0 + 14, y0 + 10), title, font=_font(title_size, True), fill=edge)
    lines = body.split("\n")
    y = y0 + 10 + title_size + 8
    for line in lines:
        d.text((x0 + 14, y), line, font=_font(body_size), fill=(230, 230, 230))
        y += body_size + 5


def _arrow(d, a, b, color, width=3):
    d.line([a, b], fill=color, width=width)
    x0, y0 = a
    x1, y1 = b
    if abs(x1 - x0) > abs(y1 - y0):
        s = 1 if x1 > x0 else -1
        d.polygon([(x1, y1), (x1 - 12 * s, y1 - 6), (x1 - 12 * s, y1 + 6)], fill=color)
    else:
        s = 1 if y1 > y0 else -1
        d.polygon([(x1, y1), (x1 - 6, y1 - 12 * s), (x1 + 6, y1 - 12 * s)], fill=color)


def architecture():
    spec = _load_spec()
    p = [hex_rgb(c) for c in spec.palette]
    bg, panel, accent, accent2, danger, ink = p
    W, H = 1240, 780
    img = Image.new("RGB", (W, H), bg)
    d = ImageDraw.Draw(img)
    d.text((44, 28), "STUDIO 448 · THREE-WAVE PIG VS WOLF", font=_font(26, True), fill=accent)
    d.text((46, 64), "One brief → six specialist agents → playtest → balance → a playable three-wave game.",
           font=_font(13), fill=ink)
    dark = tuple(max(0, c - 10) for c in panel)
    # flow
    _box(d, (40, 110, 250, 214), "BRIEF", "Art direction\n+ fable\n+ wolf deadline", dark, accent)
    _box(d, (300, 110, 560, 214), "DIRECTOR", "Title, tagline,\nnarrative, antagonist", dark, accent2)
    _box(d, (610, 110, 880, 214), "MECHANICS", "3 waves · 3 generators\n2 upgrades · wolf clocks", dark, accent)
    _box(d, (930, 110, 1200, 214), "NARRATIVE", "Pig voices, beats,\nwave win lines", dark, accent2)
    _box(d, (930, 240, 1200, 344), "UI / PIXEL ARTIST", "Palette · 6× colours\n8×8 sprites · HUD", dark, accent2)
    _box(d, (610, 250, 880, 372), "STRUCTURED SPEC", "one JSON contract\n3 waves · one engine", dark, accent)
    _box(d, (300, 400, 610, 516), "PLAYTESTER", "120 headless runs\n3 bot policies\nsurvival · pace · spread", dark, danger)
    _box(d, (660, 400, 960, 516), "BALANCER", "reads the report\nbinary-searches each wave\nto 100/115/130s", dark, accent2)
    _box(d, (990, 560, 1200, 690), "SHIP", "playable HTML\npixel-art build\nreport", dark, accent2)
    for a, b in [((250, 162), (300, 162)), ((560, 162), (610, 162)),
                 ((880, 162), (930, 162)), ((1065, 214), (1065, 240)),
                 ((930, 292), (880, 292)), ((880, 300), (880, 310)),
                 ((745, 372), (745, 400)), ((610, 458), (660, 458)),
                 ((960, 458), (1000, 590))]:
        _arrow(d, a, b, accent2, 2)
    _arrow(d, (660, 458), (610, 458), danger, 2)
    d.text((618, 440), "feedback", font=_font(9), fill=danger)
    _arrow(d, (810, 400), (810, 372), accent2, 2)
    d.text((820, 380), "tune", font=_font(9), fill=accent2)
    # wave cards
    y = 560
    d.text((44, y - 4), "THREE WAVES · ONE RUN", font=_font(12, True), fill=accent)
    for i, st in enumerate(spec.stages):
        x = 44 + i * 300
        d.rounded_rectangle([x, y + 22, x + 270, y + 200], radius=8, fill=dark, outline=accent if i < 2 else accent2, width=2)
        house = render_sprite(spec.sprites[f"house_{st.id}"], spec.palette, 5, dark)
        img.paste(house, (x + 12, y + 38), house)
        d.text((x + 62, y + 40), f"WAVE {i+1} · {st.id.upper()}", font=_font(10, True), fill=accent2)
        d.text((x + 62, y + 58), st.house_name, font=_font(13, True), fill=ink)
        d.text((x + 62, y + 80), f"{st.pig_name} · {st.resource_name}", font=_font(10), fill=ink)
        d.text((x + 62, y + 100), f"goal {int(st.goal):,}", font=_font(10), fill=ink)
        d.text((x + 12, y + 145), f"wolf {int(st.time_limit)}s · target {int(st.target_time)}s", font=_font(10), fill=danger)
        if i < 2:
            d.text((x + 274, y + 100), "→", font=_font(20, True), fill=accent)
    img.save(OUT / "architecture.png")


def results_chart():
    data = json.loads((RES / "eval.json").read_text())
    agg = data["aggregate"]
    conds = [("studio", "Studio 448"), ("solo_loop", "Solo + tool"), ("solo", "Solo one-shot")]
    W, H = 1200, 560
    img = Image.new("RGB", (W, H), (24, 20, 18))
    d = ImageDraw.Draw(img)
    d.text((36, 24), "STUDIO 448 EVALUATION · 3 ART DIRECTIONS", font=_font(24, True), fill=(232, 184, 75))
    d.text((38, 58), "Full-run completion and blind design score. One-shot designs look creative but miss the wolf deadline.",
           font=_font(13), fill=(244, 227, 193))

    def panel(x0, title, key, fmt, ymax, note):
        x1 = x0 + 530
        y0, y1 = 140, 440
        d.text((x0, 96), title, font=_font(17, True), fill=(232, 184, 75))
        d.text((x0, 118), note, font=_font(10), fill=(180, 180, 180))
        for g in range(5):
            yy = y1 - (y1 - y0) * g / 4
            d.line([(x0, yy), (x1, yy)], fill=(55, 50, 46), width=1)
            d.text((x0 - 6, yy), fmt(ymax * g / 4), font=_font(10), fill=(180, 180, 180), anchor="rm")
        slot = (x1 - x0) / 3
        for i, (cond, label) in enumerate(conds):
            val = agg[cond][key]["mean"]
            err = agg[cond][key]["std"]
            cx = x0 + slot * (i + 0.5)
            h = (y1 - y0) * min(1.0, val / ymax)
            d.rectangle([cx - 52, y1 - h, cx + 52, y1], fill=[(33, 199, 183), (255, 79, 163), (138, 141, 152)][i])
            if err:
                d.line([(cx, y1 - h - (y1 - y0) * err / ymax), (cx, y1 - h + (y1 - y0) * err / ymax)], fill=(244, 227, 193), width=2)
            d.text((cx, y1 - h - 16), fmt(val), font=_font(12, True), fill=(244, 227, 193), anchor="mb")
            for j, line in enumerate(label.split()):
                d.text((cx, y1 + 14 + j * 13), line, font=_font(10), fill=(200, 200, 200), anchor="ma")
        d.line([(x0, y1), (x1, y1)], fill=(244, 227, 193), width=2)

    panel(90, "Completion (all 3 waves)", "completion", lambda v: f"{v * 100:.0f}%", 1.0, "higher is better")
    panel(660, "Blind design score", "design_score", lambda v: f"{v:.2f}", 5.0, "1–5, blind judge")
    img.save(OUT / "results.png")


def stage_chart():
    data = json.loads((RES / "eval.json").read_text())
    rows = data["rows"]
    variants = ["storybook", "arcade", "diorama"]
    stages = ["straw", "wood", "brick"]
    W, H = 1200, 460
    img = Image.new("RGB", (W, H), (24, 20, 18))
    d = ImageDraw.Draw(img)
    d.text((36, 24), "WAVE SURVIVAL · STUDIO VS SOLO + TOOL", font=_font(22, True), fill=(232, 184, 75))
    d.text((38, 56), "Share of 120 bot runs that clear each wave. The third wave is where runs fail.",
           font=_font(12), fill=(244, 227, 193))
    x0, y0, x1, y1 = 90, 120, 1140, 370
    for g in range(5):
        yy = y1 - (y1 - y0) * g / 4
        d.line([(x0, yy), (x1, yy)], fill=(55, 50, 46), width=1)
        d.text((x0 - 6, yy), f"{g * 25}%", font=_font(10), fill=(180, 180, 180), anchor="rm")
    for vi, variant in enumerate(variants):
        for si, stage in enumerate(stages):
            for ci, cond in enumerate(["studio", "solo_loop"]):
                row = next(r for r in rows if r["variant"] == variant and r["condition"] == cond)
                val = row["stage_survival"][stage]
                cx = 120 + vi * 340 + si * 105 + ci * 48
                h = (y1 - y0) * val
                color = (33, 199, 183) if cond == "studio" else (255, 79, 163)
                d.rectangle([cx - 20, y1 - h, cx + 20, y1], fill=color)
                d.text((cx, y1 - h - 10), f"{val * 100:.0f}", font=_font(8), fill=(244, 227, 193), anchor="mb")
        for si, stage in enumerate(stages):
            d.text((120 + vi * 340 + si * 105 + 48, y1 + 14), stage.upper(), font=_font(8), fill=(180, 180, 180), anchor="ma")
        d.text((120 + vi * 340 + 155, y1 + 32), variant, font=_font(11, True), fill=(244, 227, 193), anchor="ma")
    d.rectangle([900, 420, 918, 432], fill=(33, 199, 183)); d.text((924, 418), "Studio", font=_font(10), fill=(220, 220, 220))
    d.rectangle([990, 420, 1008, 432], fill=(255, 79, 163)); d.text((1014, 418), "Solo + tool", font=_font(10), fill=(220, 220, 220))
    img.save(OUT / "stage_survival.png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    architecture()
    results_chart()
    stage_chart()
    print("figures written")
