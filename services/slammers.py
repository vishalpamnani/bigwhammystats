from collections.abc import Iterable
from dataclasses import dataclass
from itertools import groupby

SLAMMER_TITLES = ("Gameweek Slammer", "Second Gameweek Slammer", "Third Gameweek Slammer")


class SlammerDataError(Exception):
    """The selected game's standings or scores could not be verified."""


@dataclass(frozen=True)
class SlammerScore:
    entry_id: int
    manager: str
    team: str
    net_points: int
    total_points: int


@dataclass(frozen=True)
class SlammerResult:
    score: SlammerScore
    position: int
    payout_wc: int


def net_gameweek_points(gross_points: int, transfer_hits: int) -> int:
    if type(gross_points) is not int or type(transfer_hits) is not int or transfer_hits < 0:
        raise SlammerDataError("Invalid gameweek score or transfer hits.")
    return gross_points - transfer_hits


def rank_slammers(scores: Iterable[SlammerScore], prizes_wc: tuple[int, int, int]) -> list[SlammerResult]:
    ordered = sorted(scores, key=lambda row: (-row.net_points, -row.total_points, row.entry_id))
    if not ordered or len({row.entry_id for row in ordered}) != len(ordered):
        raise SlammerDataError("Slammer standings are empty or contain duplicate entries.")

    results = []
    for _, group in groupby(ordered, key=lambda row: row.net_points):
        tied = list(group)
        start = len(results)
        # Ties occupy consecutive positions, including any below the paid places.
        payout = sum(prizes_wc[start:start + len(tied)]) // len(tied)
        results.extend(SlammerResult(row, start + 1, payout) for row in tied)
    return results
