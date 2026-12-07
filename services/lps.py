# services/lps.py
import random
from collections.abc import Callable, Iterable
from dataclasses import dataclass, replace
from typing import Any, Dict, List

LPS_STARTERS = 95

# Increment when replay structure, calculation logic, or tie-breaker metadata changes.
LPS_REPLAY_CACHE_VERSION = 1


def elimination_schedule(gw: int) -> int:
    """
    LPS schedule for 95 starters.

    After GW36 there are 3 managers left. GW37 decides Third Last Person
    Standing, GW38 decides Second Last Person Standing, and the final survivor
    is the winner.
    """
    if 1 <= gw <= 2:
        return 0
    if 3 <= gw <= 6:
        return 2
    if 7 <= gw <= 30:
        return 3
    if 31 <= gw <= 36:
        return 2
    if 37 <= gw <= 38:
        return 1
    return 0


def participants_left_after_gw(gw: int, starters: int = LPS_STARTERS) -> int:
    eliminations = sum(elimination_schedule(item) for item in range(1, gw + 1))
    return max(0, starters - eliminations)


def lps_schedule_rows() -> List[Dict[str, Any]]:
    """Return the published LPS schedule, one row for each Gameweek."""
    return [
        {
            "Gameweek": f"GW{gw}",
            "Eliminations": elimination_schedule(gw) or "—",
            "Teams Remaining": participants_left_after_gw(gw),
        }
        for gw in range(1, 39)
    ]


class LpsReplayError(Exception):
    """The available inputs cannot establish a valid LPS result."""


@dataclass(frozen=True)
class LpsScore:
    entry_id: int
    gross_points: int
    transfer_hits: int
    overall_points: int
    goals_scored: int | None = None
    goals_conceded: int | None = None
    tie_breaker: str | None = None

    @property
    def net_points(self) -> int:
        return self.gross_points - self.transfer_hits


@dataclass(frozen=True)
class LpsReplay:
    eliminations: dict[int, list[LpsScore]]
    survivors: set[int]

    def survivors_after(self, gw: int) -> set[int]:
        """Recover an earlier surviving field from the finalized replay."""
        return self.survivors | {
            score.entry_id
            for week, scores in self.eliminations.items()
            if week > gw
            for score in scores
        }


def _select_eliminations(scores: list[LpsScore], slots: int, gw: int) -> list[LpsScore]:
    def priority(score: LpsScore) -> tuple[int, int, int]:
        return score.net_points, score.overall_points, -score.transfer_hits

    ordered = sorted(scores, key=priority)
    cutoff = priority(ordered[slots - 1])
    first_survivor = ordered[slots]

    # A criterion is relevant only if it separates an eliminated entry from the surviving cutoff.
    def record_primary_tie_break(score: LpsScore) -> LpsScore:
        if score.net_points != first_survivor.net_points:
            return score
        criterion = (
            "Cumulative overall points" if score.overall_points != first_survivor.overall_points
            else "Transfer hits"
        )
        return replace(score, tie_breaker=criterion)

    if cutoff != priority(first_survivor):
        return [record_primary_tie_break(score) for score in ordered[:slots]]

    eliminated = [record_primary_tie_break(score) for score in ordered if priority(score) < cutoff]
    tied = [score for score in ordered if priority(score) == cutoff]
    for field, direction, criterion in (
        ("goals_scored", 1, "Goals scored"),
        ("goals_conceded", -1, "Goals conceded"),
    ):
        values = [getattr(score, field) for score in tied]
        if None in values:
            entries = ", ".join(str(score.entry_id) for score in tied)
            raise LpsReplayError(
                f"GW{gw} cutoff tie for entries {entries} requires verified "
                f"{field.replace('_', ' ')} under the published LPS rules."
            )

        ranked = sorted(zip(values, tied), key=lambda pair: direction * pair[0])
        remaining = slots - len(eliminated)
        cutoff_value = ranked[remaining - 1][0]
        if cutoff_value != ranked[remaining][0]:
            return eliminated + [replace(score, tie_breaker=criterion) for _, score in ranked[:remaining]]
        eliminated.extend(
            replace(score, tie_breaker=criterion)
            for value, score in ranked
            if direction * value < direction * cutoff_value
        )
        tied = [score for value, score in ranked if value == cutoff_value]

    # Stable input order and a gameweek seed make a full tie reproducible.
    tied.sort(key=lambda score: score.entry_id)
    random.Random(gw * 10_007).shuffle(tied)
    return eliminated + [replace(score, tie_breaker="Coin toss") for score in tied[:slots - len(eliminated)]]


def replay_lps(
    entry_ids: Iterable[int],
    through_gw: int,
    score_for: Callable[[int, int], LpsScore],
) -> LpsReplay:
    """Replay the published schedule using scores for each week and surviving entry."""
    survivors = set(entry_ids)
    eliminations: dict[int, list[LpsScore]] = {}
    for gw in range(1, through_gw + 1):
        slots = elimination_schedule(gw)
        if not slots or len(survivors) <= 1:
            eliminations[gw] = []
            continue
        if slots >= len(survivors):
            raise LpsReplayError(f"GW{gw} cannot eliminate {slots} entries from a field of {len(survivors)}.")

        scores = [score_for(entry_id, gw) for entry_id in sorted(survivors)]
        eliminated = _select_eliminations(scores, slots, gw)
        eliminations[gw] = eliminated
        survivors.difference_update(score.entry_id for score in eliminated)

    return LpsReplay(eliminations, survivors)
