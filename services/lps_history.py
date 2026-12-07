from collections.abc import Iterable, Mapping
from dataclasses import dataclass

from services.lps import LpsReplay, LpsScore


@dataclass(frozen=True)
class LpsHistoryRow:
    gameweek: int
    manager_name: str
    team_name: str
    score: LpsScore


def elimination_history(
    replay: LpsReplay, standings: Mapping[int, Mapping[str, str]]
) -> list[LpsHistoryRow]:
    rows = []
    for gw in sorted(replay.eliminations, reverse=True):
        for score in replay.eliminations[gw]:
            team = standings[score.entry_id]
            rows.append(LpsHistoryRow(gw, team.get("player_name", ""), team.get("entry_name", ""), score))
    return rows


def filter_elimination_history(
    rows: Iterable[LpsHistoryRow], search: str = "", gameweek: int | None = None
) -> list[LpsHistoryRow]:
    query = search.strip().casefold()
    return [
        row for row in rows
        if (gameweek is None or row.gameweek == gameweek)
        and (query in row.manager_name.casefold() or query in row.team_name.casefold())
    ]
