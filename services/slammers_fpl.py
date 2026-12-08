import streamlit as st

from services.fpl_service import CACHE_TTL, fetch_all_league_standings, fetch_entry_history, safe_request
from services.slammers import SlammerDataError, SlammerResult, SlammerScore, net_gameweek_points, rank_slammers


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def fetch_entry_start(entry_id: int) -> int | None:
    return safe_request(f"https://fantasy.premierleague.com/api/entry/{entry_id}/").get("started_event")


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def load_slammers(league_id: int, gw: int, prizes_wc: tuple[int, int, int]) -> list[SlammerResult]:
    try:
        standings = fetch_all_league_standings(league_id, require_complete=True)
        entry_ids = [int(team["entry"]) for team in standings]
    except (KeyError, TypeError, ValueError) as error:
        raise SlammerDataError("FPL league standings are incomplete.") from error
    if not entry_ids or len(set(entry_ids)) != len(entry_ids):
        raise SlammerDataError("FPL league standings are empty or contain duplicate entries.")

    scores = []
    for entry_id, team in zip(entry_ids, standings):
        try:
            history = fetch_entry_history(entry_id).get("current") or []
            matches = [week for week in history if week["event"] == gw]
            if not matches:
                started = fetch_entry_start(entry_id)
                if type(started) is int and started > gw:
                    continue
            row, = matches
            net = net_gameweek_points(row["points"], row["event_transfers_cost"])
            manager, name = team["player_name"].strip(), team["entry_name"].strip()
            if not manager or not name:
                raise ValueError("Missing manager or team name")
            scores.append(SlammerScore(entry_id, manager, name, net, int(team["total"])))
        except (AttributeError, KeyError, TypeError, ValueError, SlammerDataError) as error:
            raise SlammerDataError(f"FPL score data is incomplete for entry {entry_id} in GW{gw}.") from error
    return rank_slammers(scores, prizes_wc)
