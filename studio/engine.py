"""Three-wave incremental simulator: straw, wood, brick, with a wolf deadline."""
from __future__ import annotations

import copy
import math
import random
import statistics
from dataclasses import dataclass

from .schema import GameSpec, Stage, clamp

STEP = 0.5


@dataclass
class StageRun:
    stage_id: str
    time: float
    completed: bool
    purchases: int
    unique_purchases: int
    final_production: float
    click_power: float
    strategy: str


@dataclass
class RunResult:
    stages: list[StageRun]
    total_time: float
    completed: bool
    stage_reached: int
    strategy: str


class Game:
    def __init__(self, stage: Stage):
        self.stage = stage
        self.goal = stage.goal
        self.resource = 0.0
        self.click_power = stage.click_power
        self.gen_counts = {g.id: 0 for g in stage.generators}
        self.gen_mult = {g.id: 1.0 for g in stage.generators}
        self.global_mult = 1.0
        self.owned = set()

    def generator_cost(self, gid: str) -> float:
        g = next(g for g in self.stage.generators if g.id == gid)
        return g.base_cost * (g.growth ** self.gen_counts[gid])

    def generator_production(self, gid: str) -> float:
        g = next(g for g in self.stage.generators if g.id == gid)
        return g.production * self.gen_counts[gid] * self.gen_mult[gid] * self.global_mult

    def total_production(self) -> float:
        return sum(self.generator_production(g.id) for g in self.stage.generators)

    def affordable_generators(self) -> list[str]:
        return [g.id for g in self.stage.generators if self.generator_cost(g.id) <= self.resource]

    def affordable_upgrades(self):
        return [u for u in self.stage.upgrades if u.id not in self.owned and u.cost <= self.resource]

    def buy_generator(self, gid: str) -> bool:
        cost = self.generator_cost(gid)
        if cost > self.resource:
            return False
        self.resource -= cost
        self.gen_counts[gid] += 1
        return True

    def buy_upgrade(self, uid: str) -> bool:
        u = next((x for x in self.stage.upgrades if x.id == uid), None)
        if not u or uid in self.owned or u.cost > self.resource:
            return False
        self.resource -= u.cost
        self.owned.add(uid)
        if u.kind == "click":
            self.click_power *= u.multiplier
        elif u.kind == "global":
            self.global_mult *= u.multiplier
        elif u.kind == "generator" and u.target in self.gen_mult:
            self.gen_mult[u.target] *= u.multiplier
        return True

    def tick(self, dt: float, click_rate: float) -> None:
        self.resource += self.total_production() * dt
        self.resource += self.click_power * click_rate * dt


def _score_candidates(game: Game, strategy: str, click_rate: float) -> list[tuple[float, str, str]]:
    cands = []
    for gid in game.affordable_generators():
        g = next(x for x in game.stage.generators if x.id == gid)
        gain = g.production * game.gen_mult[gid] * game.global_mult
        score = gain / max(1.0, game.generator_cost(gid))
        if strategy == "generator":
            score *= 1.5
        elif strategy == "clicker":
            score *= 0.55
        cands.append((score, "gen", gid))
    for u in game.affordable_upgrades():
        if u.kind == "click":
            gain = game.click_power * (u.multiplier - 1.0) * click_rate
            score = gain / max(1.0, u.cost)
            if strategy == "clicker":
                score *= 5.0
            elif strategy == "generator":
                score *= 0.4
        elif u.kind == "generator":
            gid = u.target or "g1"
            g = next(x for x in game.stage.generators if x.id == gid)
            gain = g.production * game.gen_counts[gid] * game.gen_mult[gid] * game.global_mult * (u.multiplier - 1.0)
            score = gain / max(1.0, u.cost)
        else:
            gain = game.total_production() * (u.multiplier - 1.0)
            gain += game.click_power * (u.multiplier - 1.0) * click_rate * 0.25
            score = gain / max(1.0, u.cost)
        cands.append((score, "up", u.id))
    return cands


def simulate_stage(stage: Stage, seed: int, strategy: str) -> StageRun:
    rng = random.Random(seed)
    if strategy == "clicker":
        click_rate = rng.uniform(2.8, 4.2)
    elif strategy == "generator":
        click_rate = rng.uniform(1.0, 2.0)
    else:
        click_rate = rng.uniform(1.6, 3.2)
    noise = rng.uniform(0.0, 0.18)
    game = Game(stage)
    t = 0.0
    purchases = 0
    unique = 0
    while t < stage.time_limit and game.resource < stage.goal:
        game.tick(STEP, click_rate)
        t += STEP
        if int(round(t / STEP)) % 2 == 0:
            cands = _score_candidates(game, strategy, click_rate)
            if cands and rng.random() > noise:
                cands.sort(reverse=True)
                _, kind, cid = cands[0]
                bought = game.buy_generator(cid) if kind == "gen" else game.buy_upgrade(cid)
                if bought:
                    purchases += 1
                    unique = len(game.owned) + sum(1 for c in game.gen_counts.values() if c > 0)
    return StageRun(
        stage_id=stage.id,
        time=round(t, 1),
        completed=game.resource >= stage.goal,
        purchases=purchases,
        unique_purchases=unique,
        final_production=round(game.total_production(), 2),
        click_power=round(game.click_power, 2),
        strategy=strategy,
    )


def simulate(spec: GameSpec, seed: int, strategy: str) -> RunResult:
    runs = []
    total = 0.0
    for i, stage in enumerate(spec.stages):
        r = simulate_stage(stage, seed + i * 101, strategy)
        runs.append(r)
        total += r.time
        if not r.completed:
            # add the remaining stage deadlines so a death is worse than a slow clear
            total += sum(s.time_limit for s in spec.stages[i + 1 :])
            break
    return RunResult(
        stages=runs,
        total_time=round(total, 1),
        completed=len(runs) == len(spec.stages) and all(r.completed for r in runs),
        stage_reached=sum(1 for r in runs if r.completed),
        strategy=strategy,
    )


def evaluate_spec(spec: GameSpec, runs: int = 120) -> dict:
    policies = ("greedy", "generator", "clicker")
    results: list[RunResult] = []
    n_per = max(1, runs // len(policies))
    for p in policies:
        for i in range(n_per):
            results.append(simulate(spec, seed=hash((p, i)) & 0xFFFF, strategy=p))
    completion = sum(1 for r in results if r.completed) / len(results)
    total_times = [r.total_time for r in results]
    median_total = statistics.median(total_times)
    stage_survival = {}
    stage_medians = {}
    for i, stage in enumerate(spec.stages):
        cleared = [r for r in results if len(r.stages) > i and r.stages[i].completed]
        stage_survival[stage.id] = round(len(cleared) / len(results), 3)
        vals = [r.stages[i].time for r in cleared]
        stage_medians[stage.id] = round(statistics.median(vals), 1) if vals else stage.time_limit
    balance = []
    for stage in spec.stages:
        balance.append(abs(stage_medians[stage.id] - stage.target_time) / stage.target_time)
    balance_error = statistics.mean(balance) if balance else 0.0
    if completion < 0.9:
        balance_error += (0.9 - completion) * 1.5
    policy_totals = {}
    for p in policies:
        vals = [r.total_time for r in results if r.strategy == p]
        policy_totals[p] = statistics.median(vals) if vals else 0
    spread = max(policy_totals.values()) - min(policy_totals.values())
    diversity = statistics.mean(
        statistics.mean([r.unique_purchases / 5.0 for r in res.stages]) if res.stages else 0
        for res in results
    )
    return {
        "runs": len(results),
        "completion": round(completion, 3),
        "stage_survival": stage_survival,
        "median_time": round(median_total, 1),
        "stage_medians": stage_medians,
        "p25": round(statistics.quantiles(total_times, n=4)[0], 1),
        "p75": round(statistics.quantiles(total_times, n=4)[2], 1),
        "balance_error": round(balance_error, 3),
        "policy_spread": round(spread, 1),
        "diversity": round(diversity, 3),
        "avg_purchases": round(statistics.mean(sum(s.purchases for s in r.stages) for r in results), 1),
        "policy_medians": {k: round(v, 1) for k, v in policy_totals.items()},
        "feedback": feedback_text(completion, stage_survival, stage_medians, spec),
    }


def feedback_text(completion: float, survival: dict, medians: dict, spec: GameSpec) -> str:
    bits = []
    if completion < 0.85:
        first_fail = next((s.id for s in spec.stages if survival.get(s.id, 0) < 0.9), spec.stages[-1].id)
        bits.append(f"The wolf wins too often; the {first_fail} wave is the wall.")
    elif completion > 0.995 and statistics.mean(medians.values()) < 90:
        bits.append("Too fast: the pigs finish before the wolf gets going.")
    else:
        bits.append("The three-wave pace is close to target.")
    spread = max(medians.values()) - min(medians.values()) if medians else 0
    if spread > 80:
        bits.append("Wave pacing swings too much; the middle act drags or rushes.")
    else:
        bits.append("Wave pacing is reasonably even.")
    return " ".join(bits)


def calibrate_spec(spec: GameSpec, runs: int = 24) -> tuple[GameSpec, dict]:
    """Tune each wave's production with a binary search on its own playtest."""
    out = copy.deepcopy(spec)
    for stage in out.stages:
        best_prod = None
        best_score = 1e9
        lo, hi = 0.05, 60.0
        for _ in range(11):
            mid = math.sqrt(lo * hi)
            cand = copy.deepcopy(stage)
            for g in cand.generators:
                g.production *= mid
            times = []
            cleared = 0
            for i in range(runs):
                r = simulate_stage(cand, seed=hash((stage.id, i)) & 0xFFFF, strategy=("greedy" if i % 3 == 0 else "generator" if i % 3 == 1 else "clicker"))
                times.append(r.time if r.completed else stage.time_limit)
                cleared += 1 if r.completed else 0
            med = statistics.median(times)
            completion = cleared / len(times)
            score = abs(med - stage.target_time) + (1 - completion) * 120
            if score < best_score:
                best_score = score
                best_prod = mid
            if med > stage.target_time or completion < 0.9:
                lo = mid
            else:
                hi = mid
        if best_prod:
            for g in stage.generators:
                g.production *= best_prod
            out.calibration = round(out.calibration * (best_prod ** (1 / 3)), 3)
    metrics = evaluate_spec(out, runs=max(90, runs * 3))
    return out, metrics
