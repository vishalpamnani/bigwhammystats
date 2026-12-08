from functools import cache
from typing import Any

import streamlit as st

from services.fpl_service import CACHE_TTL, fetch_all_league_standings, fetch_entry_history
from services.lps import LpsReplay, LpsReplayError, LpsScore, replay_lps


def latest_checked_lps_gw(bootstrap: dict[str, Any]) -> int:
    checked = {
        event["id"] for event in bootstrap.get("events") or []
        if event.get("finished") is True and event.get("data_checked") is True
    }
    gw = 0
    while gw + 1 in checked:
        gw += 1
    return gw


def load_lps_replay(
    league_id: int, through_gw: int
) -> tuple[dict[int, dict[str, Any]], LpsReplay]:
    try:
        standings = fetch_all_league_standings(league_id, require_complete=True)
        by_entry = {int(row["entry"]): row for row in standings}
    except (KeyError, TypeError, ValueError) as error:
        raise LpsReplayError(f"FPL standings for league {league_id} are incomplete.") from error
    if not by_entry or len(by_entry) != len(standings):
        raise LpsReplayError(f"FPL standings for league {league_id} are empty or contain duplicate entries.")

    @cache
    def history_by_gw(entry_id: int) -> dict[int, dict[str, Any]]:
        history = fetch_entry_history(entry_id).get("current") or []
        by_gw = {row["event"]: row for row in history}
        if len(by_gw) != len(history):
            raise ValueError("Duplicate gameweek scores")
        return by_gw

    def score_for(entry_id: int, gw: int) -> LpsScore:
        try:
            row = history_by_gw(entry_id)[gw]
            gross = row["points"]
            hits = row["event_transfers_cost"]
            total = row["total_points"]
            if any(type(value) is not int for value in (gross, hits, total)) or hits < 0:
                raise ValueError("Invalid score values")
        except (KeyError, TypeError, ValueError) as error:
            raise LpsReplayError(f"FPL score data is missing or incomplete for entry {entry_id} in GW{gw}.") from error
        # FPL supplies the cumulative points directly. Transfer hits apply once to the gross GW score.
        return LpsScore(entry_id, gross, hits, total)

    return by_entry, replay_lps(by_entry, through_gw, score_for)


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def cached_replay(league_id: int, through_gw: int, replay_cache_version: int):
    """Cache the replay by league, gameweek, and replay version."""
    return load_lps_replay(league_id, through_gw)
