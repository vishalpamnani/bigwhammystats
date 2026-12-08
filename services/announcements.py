from collections.abc import Mapping, Sequence
from enum import Enum
from itertools import groupby
from urllib.parse import quote

from services.lps import LpsReplay, LpsReplayError, elimination_schedule
from services.slammers import SLAMMER_TITLES, SlammerDataError, SlammerResult


class AnnouncementType(str, Enum):
    COMBINED = "Weekly Slammers + LPS"
    SLAMMERS = "Weekly Slammers only"
    LPS = "LPS only"


def finalized_gameweeks(bootstrap: dict) -> list[int]:
    return sorted(
        event["id"] for event in bootstrap.get("events") or []
        if event.get("finished") is True and event.get("data_checked") is True
    )


def whatsapp_share_url(message: str) -> str:
    return "https://wa.me/?text=" + quote(message, safe="")


def _slammer_message(gw: int, slammers: Sequence[SlammerResult]) -> str:
    podium = [row for row in slammers if row.position <= len(SLAMMER_TITLES)]
    if not podium:
        raise SlammerDataError(f"No verified Slammer results for GW{gw}.")

    top_score = podium[0].score.net_points
    spread = top_score - podium[-1].score.net_points
    if sum(row.position == 1 for row in podium) > 1:
        opening = f"This week's top Slammers were tied on {top_score} points."
    elif 0 < spread <= 10:
        number = ("", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten")[spread]
        opening = f"This week's Slammers were separated by just {number} {'point' if spread == 1 else 'points'} at the top."
    else:
        opening = "This week's Slammers are in."
    sections = [f"We are now {gw} {'Gameweek' if gw == 1 else 'Gameweeks'} down!! {opening} Here are the top performers:"]
    for position, group in groupby(podium, key=lambda row: row.position):
        tied = list(group)
        heading = SLAMMER_TITLES[position - 1] + (" (Tie, pot split)" if len(tied) > 1 else "")
        lines = [
            f"- {row.score.manager} ({row.score.team}) - {row.score.net_points} points - {row.payout_wc}WC"
            for row in tied
        ]
        sections.append(heading + ":\n\n" + "\n".join(lines))
    sections.append("Congratulations to the winners! 👏🎊")
    return "\n\n".join(sections)


def _lps_message(gw: int, lps: tuple[Mapping[int, Mapping], LpsReplay], combined: bool) -> str:
    standings, replay = lps
    if gw not in replay.eliminations:
        raise LpsReplayError(f"LPS results are unavailable for GW{gw}.")
    eliminated = replay.eliminations[gw]
    survivors = replay.survivors_after(gw)
    if not eliminated:
        period = "this week" if combined else f"in Gameweek {gw}"
        opening = (
            f"There were no scheduled eliminations {period} in the Last Person Standing Award."
            if elimination_schedule(gw) == 0 else
            f"There were no eliminations {period} in the Last Person Standing Award."
        )
        sections = [opening]
    else:
        opening = "And here are this week's" if combined else f"Here are the Gameweek {gw}"
        lines = []
        for score in eliminated:
            team = standings.get(score.entry_id, {})
            manager, name = team.get("player_name"), team.get("entry_name")
            if not isinstance(manager, str) or not manager.strip() or not isinstance(name, str) or not name.strip():
                raise LpsReplayError(f"FPL identification is incomplete for LPS entry {score.entry_id}.")
            lines.append(f"- {manager.strip()} ({name.strip()}) - {score.net_points} Points")
        sections = [
            f"{opening} eliminations in the Last Person Standing Award:",
            "\n".join(lines),
        ]
    remaining = len(survivors)
    sections.append(f"{remaining} {'manager remains' if remaining == 1 else 'managers remain'}!")
    return "\n\n".join(sections)


def format_announcement(
    gw: int,
    kind: AnnouncementType,
    *,
    slammers: Sequence[SlammerResult] = (),
    lps: tuple[Mapping[int, Mapping], LpsReplay] | None = None,
) -> str:
    sections = []
    if kind != AnnouncementType.LPS:
        sections.append(_slammer_message(gw, slammers))
    if kind != AnnouncementType.SLAMMERS:
        if lps is None:
            raise LpsReplayError(f"LPS results are unavailable for GW{gw}.")
        sections.append(_lps_message(gw, lps, kind == AnnouncementType.COMBINED))
    return "\n\n".join(sections)
