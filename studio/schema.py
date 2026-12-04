"""Three-wave Pig vs Wolf game spec, validation and fallback content."""
from __future__ import annotations

import re
from dataclasses import dataclass, field, asdict

from .sprites import fallback_sprites, normalize_sprite

VARIANTS = [
    {
        "id": "storybook",
        "name": "Storybook Fable",
        "brief": (
            "A warm hand-painted storybook retelling of the three little pigs. Parchment, moss green, "
            "ember orange, charcoal, cream. The wolf is a real deadline, but the tone is cozy and witty. "
            "Three waves: straw, wood, brick."
        ),
    },
    {
        "id": "arcade",
        "name": "Arcade Cartridge",
        "brief": (
            "The three little pigs as an 8-bit arcade boss rush. Near-black, hot pink, cyan, acid yellow, "
            "white. CRT scanlines, chunky HUD, loud hit-stop energy. Three waves: straw, wood, brick."
        ),
    },
    {
        "id": "diorama",
        "name": "Papercraft Diorama",
        "brief": (
            "A tiny papercraft diorama of the fable. Dusty blue, sage, terracotta, cream, charcoal. "
            "Cut-paper shadows, miniature props, soft but tense. Three waves: straw, wood, brick."
        ),
    },
]
VARIANT_BY_ID = {v["id"]: v for v in VARIANTS}

STAGE_IDS = ("straw", "wood", "brick")


@dataclass
class Generator:
    id: str
    name: str
    desc: str
    base_cost: float
    growth: float
    production: float
    sprite: str


@dataclass
class Upgrade:
    id: str
    name: str
    desc: str
    cost: float
    kind: str
    target: str | None
    multiplier: float


@dataclass
class Milestone:
    at: float
    text: str


@dataclass
class Stage:
    id: str
    pig_name: str
    house_name: str
    resource_name: str
    goal: float
    click_power: float
    time_limit: float
    target_time: float
    generators: list[Generator]
    upgrades: list[Upgrade]
    milestones: list[Milestone]
    intro: str = ""
    win_text: str = ""

    @property
    def resource_sprite(self) -> str:
        return f"res_{self.id}"

    @property
    def house_sprite(self) -> str:
        return f"house_{self.id}"


@dataclass
class GameSpec:
    variant_id: str
    title: str
    tagline: str
    narrative: str
    antagonist_name: str
    palette: list[str]
    sprites: dict[str, list[list[int]]]
    ui_notes: str
    stages: list[Stage]
    final_win_text: str
    source: str = "fallback"
    calls: int = 0
    calibration: float = 1.0

    def to_dict(self) -> dict:
        return asdict(self)


def clamp(x: float, lo: float, hi: float) -> float:
    return max(lo, min(hi, x))


def _num(value, default: float, lo: float, hi: float) -> float:
    try:
        return clamp(float(value), lo, hi)
    except (TypeError, ValueError):
        return default


def _text(value, default: str, limit: int = 120) -> str:
    if not isinstance(value, str) or not value.strip():
        return default
    return re.sub(r"\s+", " ", value.strip())[:limit]


_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")


def _palette(value, fallback: list[str]) -> list[str]:
    if isinstance(value, list) and len(value) >= 6:
        colors = [str(c) for c in value[:6]]
        if all(_HEX.match(c) for c in colors):
            return colors
    return list(fallback)


STAGE_CONTENT = {
    "straw": {
        "pig": "Pip",
        "house": "Straw House",
        "resource": "Straw",
        "goal": 2600,
        "time_limit": 150,
        "target": 100,
        "generators": [
            ("Straw Bundle", "A quick twist of dry grass. Better than nothing.", 12, 1.14, 0.6),
            ("Twine Wheel", "Spins straw into rope, and rope into optimistic walls.", 100, 1.16, 3.0),
            ("Straw Frame", "The frame goes up. It is mostly vibes and twine.", 800, 1.18, 15.0),
        ],
        "upgrades": [
            ("Fast Hands", "Twice the straw per tap.", 120, "click", None, 2.0),
            ("Tighter Twine", "Straw Bundles work twice as fast.", 450, "generator", "g1", 2.0),
        ],
        "milestones": [
            (0.50, "The first wall leans in a worrying direction."),
            (0.95, "The straw house stands. The wolf is at the gate."),
        ],
        "intro": "Pip has a fistful of straw and a very short head start. The wolf is already on the hill.",
        "win": "The straw house holds. The wolf huffs, puffs, and moves on to the next pig.",
    },
    "wood": {
        "pig": "Bramble",
        "house": "Wood House",
        "resource": "Sticks",
        "goal": 7500,
        "time_limit": 150,
        "target": 115,
        "generators": [
            ("Stick Pile", "A useful heap of branches and bad decisions.", 18, 1.14, 0.9),
            ("Sawmill", "Turns crooked sticks into straight planks.", 150, 1.16, 4.0),
            ("Timber Frame", "A proper frame. The wolf will need a run-up.", 1200, 1.18, 20.0),
        ],
        "upgrades": [
            ("Sharp Axe", "Twice the sticks per chop.", 160, "click", None, 2.0),
            ("Fast Saw", "Stick Piles produce twice as fast.", 600, "generator", "g1", 2.0),
        ],
        "milestones": [
            (0.50, "The frame goes up; the pig allows himself a smirk."),
            (0.95, "The wooden house stands. The wolf is at the treeline."),
        ],
        "intro": "Bramble has learned something from the straw disaster: use more wood.",
        "win": "The wooden house holds. The wolf leaves with a splinter and a grudge.",
    },
    "brick": {
        "pig": "Brick",
        "house": "Brick House",
        "resource": "Bricks",
        "goal": 16000,
        "time_limit": 180,
        "target": 130,
        "generators": [
            ("Clay Pit", "Wet clay, strong back, no shortcuts.", 20, 1.15, 1.0),
            ("Brick Kiln", "Fires clay into bricks that mean something.", 180, 1.17, 4.5),
            ("Brick Frame", "The house the wolf has been dreading.", 1500, 1.19, 22.0),
        ],
        "upgrades": [
            ("Sturdy Gloves", "Twice the bricks per tap.", 180, "click", None, 2.0),
            ("Hot Kiln", "Clay Pits produce twice as fast.", 700, "generator", "g1", 2.0),
        ],
        "milestones": [
            (0.50, "The walls rise while the wolf paces outside."),
            (0.95, "The brick house stands. The wolf is at the chimney."),
        ],
        "intro": "Brick has watched two houses fall. This one will be slow, heavy, and worth it.",
        "win": "The brick house holds. The wolf climbs the chimney and meets the soup.",
    },
}


def _make_stage(stage_id: str) -> Stage:
    c = STAGE_CONTENT[stage_id]
    gens = [
        Generator(f"g{i+1}", name, desc, cost, growth, prod, ["gen_a", "gen_b", "gen_c"][i])
        for i, (name, desc, cost, growth, prod) in enumerate(c["generators"])
    ]
    ups = [
        Upgrade(f"u{i+1}", name, desc, cost, kind, target, mult)
        for i, (name, desc, cost, kind, target, mult) in enumerate(c["upgrades"])
    ]
    miles = [Milestone(at, text) for at, text in c["milestones"]]
    return Stage(
        id=stage_id,
        pig_name=c["pig"],
        house_name=c["house"],
        resource_name=c["resource"],
        goal=float(c["goal"]),
        click_power=1.0,
        time_limit=float(c["time_limit"]),
        target_time=float(c["target"]),
        generators=gens,
        upgrades=ups,
        milestones=miles,
        intro=c["intro"],
        win_text=c["win"],
    )


FALLBACK_PALETTES = {
    "storybook": ["#1a1410", "#2b2118", "#d9a441", "#b23a2e", "#8a8d91", "#f4e3c1"],
    "arcade": ["#08080f", "#14142a", "#ff3f8e", "#39e6ff", "#ffe36a", "#f4f4ff"],
    "diorama": ["#1b2024", "#2d3538", "#8fae9b", "#c47a5a", "#e7d8bd", "#f3ede1"],
}


def fallback_spec(variant_id: str) -> GameSpec:
    v = VARIANT_BY_ID.get(variant_id, VARIANTS[0])
    stages = [_make_stage(s) for s in STAGE_IDS]
    return GameSpec(
        variant_id=v["id"],
        title="Three Little Pigs: Boss Rush",
        tagline="Build three houses. Survive three wolves.",
        narrative=(
            "The wolf is on the hill, and the three pigs have one night to build. "
            "Straw first, then wood, then brick. Each wave is faster. Each house has to hold."
        ),
        antagonist_name="The Big Bad Wolf",
        palette=FALLBACK_PALETTES.get(v["id"], FALLBACK_PALETTES["storybook"]),
        sprites=fallback_sprites(v["id"]),
        ui_notes="Storybook panels, a visible wolf meter, three house slots, chunky pixel buttons.",
        stages=stages,
        final_win_text="Three houses. Three waves. The wolf is out of breath and out of ideas.",
        source="fallback",
    )


def _normalize_stage(data: dict, stage_id: str, base: Stage) -> Stage:
    gens_in = data.get("generators") if isinstance(data.get("generators"), list) else []
    gens = []
    for i in range(3):
        g = gens_in[i] if i < len(gens_in) and isinstance(gens_in[i], dict) else {}
        fb = base.generators[i]
        gens.append(Generator(
            id=f"g{i+1}",
            name=_text(g.get("name"), fb.name, 30),
            desc=_text(g.get("desc"), fb.desc, 110),
            base_cost=_num(g.get("base_cost"), fb.base_cost, 5, 50_000),
            growth=_num(g.get("growth"), fb.growth, 1.08, 1.35),
            production=_num(g.get("production"), fb.production, 0.05, 300),
            sprite=["gen_a", "gen_b", "gen_c"][i],
        ))
    ups_in = data.get("upgrades") if isinstance(data.get("upgrades"), list) else []
    ups = []
    for i in range(2):
        u = ups_in[i] if i < len(ups_in) and isinstance(ups_in[i], dict) else {}
        fb = base.upgrades[i]
        kind = u.get("kind") if u.get("kind") in ("click", "generator", "global") else fb.kind
        target = u.get("target") if kind == "generator" else None
        if target not in (None, "g1", "g2", "g3"):
            target = fb.target
        if kind == "generator" and target is None:
            target = fb.target or "g1"
        ups.append(Upgrade(
            id=f"u{i+1}",
            name=_text(u.get("name"), fb.name, 30),
            desc=_text(u.get("desc"), fb.desc, 110),
            cost=_num(u.get("cost"), fb.cost, 20, 80_000),
            kind=kind,
            target=target,
            multiplier=_num(u.get("multiplier"), fb.multiplier, 1.2, 4.0),
        ))
    miles_in = data.get("milestones") if isinstance(data.get("milestones"), list) else []
    miles = []
    for i in range(2):
        m = miles_in[i] if i < len(miles_in) else None
        fb = base.milestones[i]
        if isinstance(m, dict):
            at = _num(m.get("at"), fb.at, 0.1, 0.99)
            text = _text(m.get("text"), fb.text, 110)
        elif isinstance(m, str):
            at, text = fb.at, _text(m, fb.text, 110)
        else:
            at, text = fb.at, fb.text
        miles.append(Milestone(at, text))
    miles.sort(key=lambda x: x.at)
    return Stage(
        id=stage_id,
        pig_name=_text(data.get("pig_name"), base.pig_name, 24),
        house_name=_text(data.get("house_name"), base.house_name, 30),
        resource_name=_text(data.get("resource_name"), base.resource_name, 20),
        goal=_num(data.get("goal"), base.goal, 800, 40_000),
        click_power=_num(data.get("click_power"), base.click_power, 0.5, 10.0),
        time_limit=_num(data.get("time_limit"), base.time_limit, 100, 240),
        target_time=_num(data.get("target_time"), base.target_time, 60, 180),
        generators=gens,
        upgrades=ups,
        milestones=miles,
        intro=_text(data.get("intro"), base.intro, 220),
        win_text=_text(data.get("win_text"), base.win_text, 180),
    )


def normalize_spec(data: dict, variant_id: str, source: str = "llm", calls: int = 0) -> GameSpec:
    base = fallback_spec(variant_id)
    if not isinstance(data, dict):
        base.source = source
        base.calls = calls
        return base
    stages_in = data.get("stages") if isinstance(data.get("stages"), list) else []
    stages = []
    for i, sid in enumerate(STAGE_IDS):
        d = stages_in[i] if i < len(stages_in) and isinstance(stages_in[i], dict) else {}
        stages.append(_normalize_stage(d, sid, base.stages[i]))
    sprites_in = data.get("sprites") if isinstance(data.get("sprites"), dict) else {}
    sprites = {}
    # canonical silhouettes keep the hero, wolf and houses readable at 8x8;
    # the UI designer still owns the palette, resource icons, generator icons and layout.
    canonical = {"pig", "wolf", "house_straw", "house_wood", "house_brick"}
    for key in ("pig", "wolf", "house_straw", "house_wood", "house_brick",
                "res_straw", "res_wood", "res_brick", "gen_a", "gen_b", "gen_c"):
        raw = sprites_in.get(key)
        if key in canonical:
            sprites[key] = base.sprites[key]
        else:
            sprites[key] = normalize_sprite(raw) if isinstance(raw, list) else base.sprites[key]
    return GameSpec(
        variant_id=variant_id,
        title=_text(data.get("title"), base.title, 45),
        tagline=_text(data.get("tagline"), base.tagline, 110),
        narrative=_text(data.get("narrative"), base.narrative, 500),
        antagonist_name=_text(data.get("antagonist_name"), "The Big Bad Wolf", 40),
        palette=_palette(data.get("palette"), base.palette),
        sprites=sprites,
        ui_notes=_text(data.get("ui_notes"), base.ui_notes, 300),
        stages=stages,
        final_win_text=_text(data.get("final_win_text"), base.final_win_text, 200),
        source=source,
        calls=calls,
    )
