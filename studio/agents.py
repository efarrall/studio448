"""Studio 448 agents for the three-wave Pig vs Wolf game."""
from __future__ import annotations

import copy
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field

from .engine import calibrate_spec, evaluate_spec
from .llm import LLM
from .schema import GameSpec, STAGE_IDS, VARIANT_BY_ID, fallback_spec, normalize_spec


def _brief(variant_id: str) -> str:
    v = VARIANT_BY_ID[variant_id]
    return (
        f"Art direction: {v['name']}.\n{v['brief']}\n"
        "The game is a three-wave boss rush: the straw house, the wood house, the brick house. "
        "Each wave has its own pig, resource, economy and wolf deadline. The player must clear all three."
    )


def _spec_summary(spec: GameSpec) -> str:
    bits = []
    for st in spec.stages:
        gens = ", ".join(f"{g.name} {g.base_cost:.0f}/{g.production:.1f}" for g in st.generators)
        bits.append(
            f"{st.id}: pig {st.pig_name}, house {st.house_name}, resource {st.resource_name}, "
            f"goal {st.goal:.0f}, deadline {st.time_limit:.0f}s, target {st.target_time:.0f}s, gens [{gens}]"
        )
    return " | ".join(bits)


@dataclass
class StudioResult:
    spec: GameSpec
    initial: GameSpec
    metrics: dict
    initial_metrics: dict
    transcript: list[dict] = field(default_factory=list)
    calls: int = 0
    source: str = "studio"


class Studio:
    def __init__(self, llm: LLM | None = None):
        self.llm = llm or LLM()

    def _director(self, variant_id: str) -> dict:
        system = (
            "You are the Creative Director of Studio 448. We ship a short, juicy three-wave incremental "
            "boss rush about the three little pigs building straw, wood, and brick houses before the wolf "
            "arrives. You have taste: a strong art direction, one clear verb, a visible threat, and a fable "
            "with a wink. Return ONLY valid JSON."
        )
        user = (
            f"{_brief(variant_id)}\n\n"
            "Return JSON with exactly these keys:\n"
            '{"title":"...","tagline":"...","narrative":"2-3 sentences","antagonist_name":"...",'
            '"palette_hint":["#111111","#222222","#333333"]}\n'
            "Constraints: title <= 32 chars; tagline <= 80; narrative <= 320; palette_hint 3 hex colors. "
            "The wolf must feel like a deadline, not a generic monster."
        )
        return self.llm.chat_json(system, user, max_tokens=800, temperature=0.9) or {}

    def _mechanics(self, variant_id: str, director: dict) -> dict:
        system = (
            "You are the Mechanics Designer of Studio 448. Design a three-wave incremental economy for "
            "the three little pigs. Each wave is a separate mini-economy: three generators, two upgrades, "
            "two milestones, one house goal, and a wolf deadline. A greedy player clicking twice a second "
            "should clear each wave in about 90-130 seconds. Return ONLY valid JSON."
        )
        user = (
            f"{_brief(variant_id)}\nDirector: {director}\n\n"
            "Return JSON:\n"
            '{"stages":[{"pig_name":"...","house_name":"...","resource_name":"...",'
            '"goal":2600,"click_power":1.0,"time_limit":150,"target_time":100,'
            '"generators":[{"name":"...","desc":"...","base_cost":12,"growth":1.14,'
            '"production":0.6}, ... three total],'
            '"upgrades":[{"name":"...","desc":"...","cost":120,"kind":"click|generator|global",'
            '"target":"g1 or null","multiplier":2.0}, ... two total],'
            '"milestones":[{"at":0.5,"text":"..."},{"at":0.95,"text":"..."}]}, ... three stages]}\n'
            "Stage order: straw, wood, brick. Goals should scale roughly 2.5-3x per wave "
            "(e.g. 2600, 7500, 16000). time_limit 120-180; target_time 90-135; click_power 1-2. "
            "Generator costs 10-3000; growth 1.10-1.22; production 0.3-80. Upgrade costs 50-5000; "
            "multipliers 1.3-3.0. Pig/house/resource names <= 20 chars; descriptions <= 80."
        )
        return self.llm.chat_json(system, user, max_tokens=3200, temperature=0.7) or {}

    def _narrative(self, variant_id: str, director: dict, mechanics: dict) -> dict:
        system = (
            "You are the Narrative Designer of Studio 448. Give the three waves a voice: a short intro, "
            "two milestone beats, and a win line per pig. Keep it specific to the fable, funny, and "
            " escalating as the wolf gets closer. Return ONLY valid JSON."
        )
        stages = mechanics.get("stages", []) if isinstance(mechanics.get("stages"), list) else []
        summary = []
        for i, st in enumerate(stages[:3]):
            summary.append(f"{STAGE_IDS[i]}: pig {st.get('pig_name','?')}, house {st.get('house_name','?')}")
        user = (
            f"{_brief(variant_id)}\nDirector: {director}\nStages: {'; '.join(summary)}\n\n"
            "Return JSON:\n"
            '{"stage_flavor":{"straw":{"intro":"...","win_text":"...","milestones":["...","..."]},'
            '"wood":{...},"brick":{...}},"final_win_text":"..."}\n'
            "Each intro <= 180 chars; win line <= 140; milestone beats <= 90. The final win line closes the fable."
        )
        return self.llm.chat_json(system, user, max_tokens=1200, temperature=0.85) or {}

    def _ui(self, variant_id: str, director: dict, mechanics: dict) -> dict:
        system = (
            "You are the UI and Pixel Artist of Studio 448. Design a cohesive 6-color palette and eleven "
            "readable 8x8 sprites for a three-wave pig-vs-wolf incremental: pig, wolf, the three houses, "
            "three resource icons, and three generic generator icons. Use palette indices 0-5; 0 is "
            "transparent. Palette order is semantic: 0 = dark background, 1 = panel, "
            "2 = accent, 3 = secondary, 4 = danger/wolf, 5 = light ink. Return ONLY valid JSON."
        )
        user = (
            f"{_brief(variant_id)}\nDirector: {director}\nMechanics: {_spec_summary(normalize_spec(mechanics, variant_id))}\n\n"
            "Return JSON (palette order: background, panel, accent, secondary, danger/wolf, ink):\n"
            '{"palette":["#0b0f14","#1a2230","#39e6ff","#ff4fa3","#ffe36a","#e8f0ff"],'
            '"ui_notes":"1-2 sentences about layout, borders and glow",'
            '"sprites":{"pig":["00000000", ... 8 strings of 8 digits],"wolf":[...],'
            '"house_straw":[...],"house_wood":[...],"house_brick":[...],'
            '"res_straw":[...],"res_wood":[...],"res_brick":[...],'
            '"gen_a":[...],"gen_b":[...],"gen_c":[...]}}\n'
            "Each sprite is exactly 8 strings of 8 digits (0-5). Pig = small hero. Wolf = looming threat. "
            "Houses should read as straw/wood/brick. Resource icons should read as straw/sticks/bricks. "
            "Generator icons should read as gatherer, workshop, wonder."
        )
        return self.llm.chat_json(system, user, max_tokens=3000, temperature=0.65) or {}

    def _balancer(self, spec: GameSpec, metrics: dict) -> dict:
        system = (
            "You are the Balancer of Studio 448. Read the three-wave playtest report and explain which "
            "wave needs help. The target is a 100/115/130 second wave pace, >=90% survival per wave, "
            "and no bot strategy more than 2x slower than another. Return ONLY valid JSON."
        )
        user = (
            f"Spec: {_spec_summary(spec)}\nPlaytest: {metrics}\n\n"
            'Return JSON: {"commentary":"1-2 sentences","priority_wave":"straw|wood|brick|none"} '
            "The calibration tool will tune production; your job is to name the real problem."
        )
        return self.llm.chat_json(system, user, max_tokens=450, temperature=0.3) or {}

    def generate(self, variant_id: str) -> StudioResult:
        transcript: list[dict] = []
        director = self._director(variant_id)
        transcript.append({"agent": "Director", "output": director, "summary": "Set the art direction and the fable."})
        mechanics = self._mechanics(variant_id, director)
        transcript.append({"agent": "Mechanics", "output": mechanics, "summary": "Designed three waves and their economies."})
        with ThreadPoolExecutor(max_workers=2) as pool:
            fn = pool.submit(self._narrative, variant_id, director, mechanics)
            fu = pool.submit(self._ui, variant_id, director, mechanics)
            narrative = fn.result()
            ui = fu.result()
        transcript.append({"agent": "Narrative", "output": narrative, "summary": "Wrote the three wave beats."})
        transcript.append({"agent": "UI Designer", "output": ui, "summary": "Chose the palette and drew eleven sprites."})

        raw = dict(director)
        raw.update(mechanics)
        if isinstance(narrative.get("stage_flavor"), dict):
            for i, st in enumerate(raw.get("stages", [])[:3]):
                sid = STAGE_IDS[i]
                flavor = narrative["stage_flavor"].get(sid, {})
                if isinstance(flavor, dict):
                    for key in ("intro", "win_text"):
                        if flavor.get(key):
                            st[key] = flavor[key]
                    if isinstance(flavor.get("milestones"), list):
                        for j, m in enumerate(st.get("milestones", [])[:2]):
                            if j < len(flavor["milestones"]):
                                m["text"] = flavor["milestones"][j]
        if narrative.get("final_win_text"):
            raw["final_win_text"] = narrative["final_win_text"]
        raw["palette"] = ui.get("palette", [])
        raw["sprites"] = ui.get("sprites", {})
        raw["ui_notes"] = ui.get("ui_notes", "")

        spec = normalize_spec(raw, variant_id, source="studio", calls=self.llm.calls)
        initial = copy.deepcopy(spec)
        initial_metrics = evaluate_spec(initial, runs=60)
        transcript.append({"agent": "Playtester", "output": initial_metrics, "summary": initial_metrics["feedback"]})

        balance = self._balancer(spec, initial_metrics)
        transcript.append({
            "agent": "Balancer",
            "output": balance,
            "summary": balance.get("commentary", "Calibrated each wave against the playtest."),
        })
        tuned, final_metrics = calibrate_spec(spec, runs=24)
        transcript.append({"agent": "Playtester", "output": final_metrics, "summary": final_metrics["feedback"]})
        final_metrics = evaluate_spec(tuned, runs=120)
        tuned.calls = self.llm.calls
        tuned.source = "studio"
        return StudioResult(tuned, initial, final_metrics, initial_metrics, transcript, self.llm.calls, "studio")


class SoloDesigner:
    def __init__(self, llm: LLM | None = None):
        self.llm = llm or LLM()

    def generate(self, variant_id: str) -> StudioResult:
        system = (
            "You are a solo game designer. You have one shot: design the whole three-wave incremental "
            "game about the three little pigs, including the art direction, economy, narrative, palette, "
            "and pixel sprites. There is no playtesting, no critic, and no balancing loop. "
            "Return ONLY valid JSON."
        )
        user = (
            f"{_brief(variant_id)}\n\n"
            "Return one JSON object:\n"
            '{"title":"...","tagline":"...","narrative":"2-3 sentences","antagonist_name":"...",'
            '"stages":[{"pig_name":"...","house_name":"...","resource_name":"...",'
            '"goal":2600,"click_power":1.0,"time_limit":150,"target_time":100,'
            '"intro":"...","win_text":"...",'
            '"generators":[{"name":"...","desc":"...","base_cost":12,"growth":1.14,"production":0.6} x3],'
            '"upgrades":[{"name":"...","desc":"...","cost":120,"kind":"click|generator|global",'
            '"target":"g1 or null","multiplier":2.0} x2],'
            '"milestones":[{"at":0.5,"text":"..."},{"at":0.95,"text":"..."}]} x3]}\n'
            "Stage order straw, wood, brick. Goals scale roughly 2.5-3x: 2600, 7500, 16000. "
            "time_limit 120-180; target_time 90-135. Generator costs 10-3000; growth 1.10-1.22; "
            "production 0.3-80. Upgrade costs 50-5000; multipliers 1.3-3.0. Names <= 20; descriptions <= 80."
        )
        design = self.llm.chat_json(system, user, max_tokens=3200, temperature=0.85) or {}
        ui_system = (
            "You are the same solo designer, now doing the art pass. Design a 6-color palette and eleven "
            "8x8 sprites (pig, wolf, three houses, three resources, three generator icons). "
            "Palette order is semantic: 0 = dark background, 1 = panel, 2 = accent, 3 = secondary, "
            "4 = danger/wolf, 5 = light ink. Return ONLY valid JSON."
        )
        ui_user = (
            f"{_brief(variant_id)}\nDesign: {design.get('title','')} / {design.get('narrative','')}\n"
            'Return {"palette":["#..." x6] (background, panel, accent, secondary, danger/wolf, ink),"ui_notes":"...","sprites":{"pig":[...],"wolf":[...],'
            '"house_straw":[...],"house_wood":[...],"house_brick":[...],'
            '"res_straw":[...],"res_wood":[...],"res_brick":[...],'
            '"gen_a":[...],"gen_b":[...],"gen_c":[...]}} with 8 strings of 8 digits per sprite.'
        )
        ui = self.llm.chat_json(ui_system, ui_user, max_tokens=3000, temperature=0.7) or {}
        design["palette"] = ui.get("palette", [])
        design["sprites"] = ui.get("sprites", {})
        design["ui_notes"] = ui.get("ui_notes", "")
        spec = normalize_spec(design, variant_id, source="solo", calls=self.llm.calls)
        metrics = evaluate_spec(spec, runs=120)
        transcript = [
            {"agent": "Solo Designer", "output": design, "summary": "Designed all three waves and the art in one pass."},
            {"agent": "Playtester", "output": metrics, "summary": metrics["feedback"]},
        ]
        return StudioResult(spec, copy.deepcopy(spec), metrics, metrics, transcript, self.llm.calls, "solo")


class SoloLoopDesigner:
    """One generalist with the same playtest/calibration tool as the studio."""

    def __init__(self, llm: LLM | None = None):
        self.llm = llm or LLM()

    def generate(self, variant_id: str) -> StudioResult:
        base = SoloDesigner(self.llm).generate(variant_id)
        initial = copy.deepcopy(base.spec)
        initial_metrics = base.metrics
        tuned, _ = calibrate_spec(base.spec, runs=24)
        final_metrics = evaluate_spec(tuned, runs=120)
        tuned.source = "solo_loop"
        transcript = list(base.transcript)
        transcript.append({
            "agent": "Solo Designer",
            "output": final_metrics,
            "summary": "Used the playtest tool alone and calibrated each wave.",
        })
        return StudioResult(tuned, initial, final_metrics, initial_metrics, transcript, base.calls, "solo_loop")
