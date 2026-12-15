"""Advisor scoring model.

Game-agnostic. Given the player's current build and a set of candidate
upgrades, rank the offers by marginal value.

Design notes
------------
* Everything is scored in LOG space. Multiplicative upgrades then add, which
  makes "+15% damage" comparable to "+10% attack speed" without hand-tuned
  fudge factors, and makes stacking order-independent.
* The weapon terms multiply, so they add in log space too: +1 projectile is a
  multiplier on hits per second, penetration is a multiplier on targets per
  projectile, and radius is a multiplier on the crowd one blast covers. The
  card data gives no base counts, so the base is 1 projectile, 1 target and
  1.0 radius, and each card is priced as a multiple of that. The base is
  labelled, not hidden: see BASE_ASSUMPTION below.
* Capped stats (crit chance) are clamped when applied, so an upgrade that
  overflows the cap correctly scores ~0 instead of scoring full.
* Diminishing returns fall out of the maths: EHP = HP*(1 + armor/K), so the
  nth point of armor is worth a smaller percentage than the first.
  No special-casing.
* Stats with zero weight (e.g. economy when you're not farming) contribute
  nothing, which is the honest answer.

Weights are the one place a human opinion enters. Defaults assume a
survival-first roguelite; retune per game in WEIGHTS.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field, replace
from typing import Iterable, Mapping, Sequence

# --- stat model -------------------------------------------------------------

DEFAULTS: dict[str, float] = {
    "damage": 10.0,       # per hit, per projectile
    "attack_speed": 1.0,  # shots per second
    "crit_chance": 0.05,  # 0..1
    "crit_mult": 1.5,     # damage multiplier on crit
    "projectiles": 1.0,   # hits per shot: bullets, missiles, drones, fields
    "penetration": 0.0,   # extra targets each projectile passes through
    "area": 1.0,          # effect radius as a multiple of the base radius
    "hp": 100.0,
    "armor": 0.0,         # armor POINTS; reduction = armor/(armor+K)
    "regen": 0.0,         # hp per second
    "economy": 1.0,       # gold / xp multiplier
}

CAPS: dict[str, float] = {
    "crit_chance": 1.0,
}

# The card data never states how many bullets, targets or pixels a weapon starts
# with, so the model starts every weapon at one of each and prices a card as the
# ratio (base + N) / base. That is exact for "+1 bullet" only when the weapon
# fires one; on a weapon that already fires three, the same card is worth less.
# Direction is right either way, size is an upper bound.
BASE_ASSUMPTION: str = "1 projectile, 1 target per projectile, 1.0 radius"

# Armor constant. Reduction = armor/(armor+K), so EHP = hp*(1+armor/K):
# each point adds a fixed absolute amount but a shrinking percentage —
# genuine diminishing returns, no arbitrary cap needed.
ARMOR_K: float = 100.0

# A blast covers area, so the enemies it catches scale with radius squared. The
# model uses the radius percentage linearly (exponent 1), which is the LOW end of
# that range: an area card is priced at the smallest gain the geometry allows, so
# it is never the card the advisor overvalues. Raise it to 2.0 for the dense-crowd
# case if you want the other end.
AREA_EXPONENT: float = 1.0

# Objective weights. dps dominates, ehp is close behind, economy only matters
# if you are still farming, sustain is a tiebreaker. `clear` is crowd throughput:
# single-target dps times the targets each projectile reaches (penetration and
# area). Most of a wave is trash, but bosses pay the bills, so it is weighted
# below single-target dps rather than beside it.
WEIGHTS: dict[str, float] = {
    "dps": 1.0,
    "ehp": 0.7,
    "econ": 0.25,
    "sustain": 0.1,
    "clear": 0.35,
}


@dataclass(frozen=True)
class Op:
    """One effect of one upgrade."""

    stat: str
    mode: str  # "add" | "mul"
    value: float


@dataclass(frozen=True)
class Upgrade:
    id: str
    name: str
    ops: tuple[Op, ...]
    rarity: str = "common"
    tags: tuple[str, ...] = ()
    cost: float = 0.0  # picks/gold; 0 = free pick
    weight: float = 1.0  # the game's own draw weight, when the KB knows it
    central_ban: int = 0  # >0 means the game bans it in GlobalDefense

    def __post_init__(self) -> None:
        for op in self.ops:
            if op.mode not in ("add", "mul"):
                raise ValueError(f"{self.id}: bad mode {op.mode!r}")
            if op.stat not in DEFAULTS:
                raise ValueError(f"{self.id}: unknown stat {op.stat!r}")


@dataclass
class Build:
    stats: dict[str, float] = field(default_factory=lambda: dict(DEFAULTS))

    def get(self, stat: str) -> float:
        return self.stats.get(stat, DEFAULTS[stat])


# --- derived quantities -----------------------------------------------------

def dps(b: Build) -> float:
    """Damage per second into ONE target."""
    crit_amp = 1.0 + min(b.get("crit_chance"), CAPS["crit_chance"]) * (
        b.get("crit_mult") - 1.0
    )
    return (
        b.get("damage")
        * b.get("attack_speed")
        * b.get("projectiles")
        * crit_amp
    )


def area_factor(b: Build) -> float:
    """How many times more of a crowd one blast covers than at base radius."""
    return max(b.get("area"), 1e-9) ** AREA_EXPONENT


def targets(b: Build) -> float:
    """Targets one projectile reaches: itself, plus whatever it passes through,
    times the crowd a single blast covers."""
    return (1.0 + max(b.get("penetration"), 0.0)) * area_factor(b)


def clear(b: Build) -> float:
    """Crowd throughput: single-target dps times targets per projectile."""
    return dps(b) * targets(b)


def ehp(b: Build) -> float:
    return b.get("hp") * (1.0 + max(b.get("armor"), 0.0) / ARMOR_K)


def sustain(b: Build) -> float:
    # regen as a fraction of max hp per second; a full heal pool is ~1.0
    return 1.0 + b.get("regen") / max(b.get("hp"), 1e-9)


def objective(b: Build, weights: Mapping[str, float] = WEIGHTS) -> float:
    """Log of the weighted objective. Higher is better; differences are scores."""
    parts = {
        "dps": max(dps(b), 1e-9),
        "ehp": max(ehp(b), 1e-9),
        "econ": max(b.get("economy"), 1e-9),
        "sustain": max(sustain(b), 1e-9),
        "clear": max(clear(b), 1e-9),
    }
    return sum(weights.get(k, 0.0) * math.log(v) for k, v in parts.items())


# --- application ------------------------------------------------------------

def apply(b: Build, ops: Iterable[Op]) -> Build:
    """Return a new Build with ops applied, clamping capped stats."""
    stats = dict(b.stats)
    for op in ops:
        cur = stats.get(op.stat, DEFAULTS[op.stat])
        new = cur + op.value if op.mode == "add" else cur * op.value
        if op.stat in CAPS:
            new = min(new, CAPS[op.stat])
        stats[op.stat] = new
    return Build(stats)


def score(b: Build, up: Upgrade, weights: Mapping[str, float] = WEIGHTS) -> float:
    """Marginal value of taking `up` now, in log units. ~0 means no gain."""
    after = apply(b, up.ops)
    return objective(after, weights) - objective(b, weights)


def rank(
    b: Build,
    offers: Sequence[Upgrade],
    weights: Mapping[str, float] = WEIGHTS,
) -> list[tuple[Upgrade, float]]:
    """Offers sorted best-first by marginal value (or value per cost if priced)."""
    scored = []
    for up in offers:
        s = score(b, up, weights)
        # free picks: rank by raw gain. priced: rank by gain per unit cost.
        key = s if up.cost <= 0 else s / up.cost
        scored.append((up, s, key))
    scored.sort(key=lambda t: t[2], reverse=True)
    return [(up, s) for up, s, _ in scored]


def rank_offers(
    b: Build,
    offers: Sequence[Upgrade],
    *,
    mode: str | None = None,
    weights: Mapping[str, float] = WEIGHTS,
) -> list[tuple[Upgrade, float]]:
    """Rank one real in-battle hand of offers.

    Two rules read straight out of the shipped bytecode:

    * In GlobalDefense, `BattleRougePool.initOriginPool` skips any card whose
      `_centralBanCard` is truthy, so such a card can never be offered there.
    * When two offers are worth exactly the same to the model, the game's own
      draw weight decides which you will see more often, so it breaks the tie.
      It never overrides a real difference in value.
    """
    pool = [u for u in offers if not (mode == "global_defense" and u.central_ban > 0)]
    scored = [(u, score(b, u, weights)) for u in pool]
    scored.sort(key=lambda t: (t[1], t[0].weight), reverse=True)
    return [(u, s) for u, s in scored]


def explain(b: Build, up: Upgrade, weights: Mapping[str, float] = WEIGHTS) -> str:
    """One-line human justification for a pick."""
    before, after = b, apply(b, up.ops)
    deltas = []
    for name, fn in (("dps", dps), ("ehp", ehp), ("crowd", clear),
                     ("econ", lambda x: x.get("economy"))):
        a, z = fn(before), fn(after)
        if abs(z - a) > 1e-9:
            deltas.append(f"{name} {a:.1f}->{z:.1f} ({(z / a - 1) * 100:+.1f}%)")
    return f"{up.name}: " + ", ".join(deltas) if deltas else f"{up.name}: no measurable gain"


# --- convenience ------------------------------------------------------------

def add(stat: str, value: float) -> Op:
    return Op(stat, "add", value)


def mul(stat: str, value: float) -> Op:
    return Op(stat, "mul", value)


def _with(b: Build, **kw: float) -> Build:
    return Build({**b.stats, **kw})


__all__ = [
    "Build", "Op", "Upgrade", "DEFAULTS", "CAPS", "WEIGHTS", "ARMOR_K",
    "AREA_EXPONENT",
    "add", "mul", "apply", "score", "rank", "rank_offers", "explain",
    "dps", "ehp", "clear", "targets", "area_factor", "objective", "_with",
    "replace",
]
