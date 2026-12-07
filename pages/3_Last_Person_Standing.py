import random

import pandas as pd
import streamlit as st

from config import LEAGUE_ID
from services.fpl_service import CACHE_TTL, fetch_bootstrap_static
from services.lps import LPS_REPLAY_CACHE_VERSION, LpsReplay, LpsReplayError
from services.lps_fpl import latest_checked_lps_gw, load_lps_replay
from services.lps_history import LpsHistoryRow, elimination_history, filter_elimination_history
from utils import add_logo_fixed


@st.cache_data(ttl=CACHE_TTL, show_spinner=False)
def cached_replay(league_id: int, through_gw: int, replay_cache_version: int):
    """Cache the replay by league, gameweek, and replay version."""
    return load_lps_replay(league_id, through_gw)


def show_unfinished_gameweek(selected_gw: int, latest_completed_gw: int):
    roasts = [
        "Don't get ahead of yourself — the transfer fairy hasn't ticked the boxes yet!",
        "Calm down, Pep hasn’t even benched your captain yet.",
        "Easy there, wildcard warrior — this GW isn’t cooked.",
        "Relax, VAR hasn’t ruined your clean sheet bonus yet.",
        "Hold up. Your minus 32 hit hasn’t been punished… yet.",
        "Steady. Auto-subs are still working their dark magic.",
        "Don’t rush it — your bench boost disaster is still loading.",
        "Oi, even Pep doesn’t rotate this early.",
        "Stop speedrunning, mate — FPL heartbreak needs time.",
        "Wait your turn. Bonus points thieves are still at work.",
    ]
    msg = random.choice(roasts)
    st.header(f"Gameweek {selected_gw} — not yet completed")
    st.warning(msg)
    st.info(f"The latest completed Gameweek is **GW {latest_completed_gw}**. Try selecting any GW up to that.")


def show_gameweek_results(selected_gw: int, idx_by_entry: dict, replay: LpsReplay):
    st.subheader(f"Gameweek {selected_gw} — Eliminations")

    gw_elims = replay.eliminations[selected_gw]
    if not gw_elims:
        st.info(f"No eliminations this week (GW {selected_gw}).")
    else:
        elim_df = pd.DataFrame([
            {
                "Manager": idx_by_entry[score.entry_id].get("player_name", ""),
                "Team": idx_by_entry[score.entry_id].get("entry_name", ""),
                "RawPoints": score.gross_points,
                "MinusPoints": score.transfer_hits,
                "NetPoints": score.net_points,
                "OverallPoints": idx_by_entry[score.entry_id].get("total"),
                "OverallRank": idx_by_entry[score.entry_id].get("rank"),
            }
            for score in gw_elims
        ])
        elim_df.insert(0, "Elim #", range(1, len(elim_df) + 1))

        display_cols = [
            "Elim #",
            "Manager",
            "Team",
            "RawPoints",
            "MinusPoints",
            "NetPoints",
            "OverallPoints",
            "OverallRank",
        ]
        rename_map = {
            "RawPoints": "Points",
            "NetPoints": "Net Points",
            "MinusPoints": "Minus Points",
            "OverallPoints": "Overall Points",
            "OverallRank": "Overall Rank",
        }

        st.dataframe(
            elim_df[display_cols].rename(columns=rename_map),
            width="stretch",
            hide_index=True,
        )

    # Survivors after selected GW
    survivor_rows = []
    for e in replay.survivors_after(selected_gw):
        s = idx_by_entry.get(e, {})
        survivor_rows.append(
            {
                "Manager": s.get("player_name", ""),
                "Team": s.get("entry_name", ""),
                "Overall Rank": s.get("rank", None),
                "Overall Points": s.get("total", None),
            }
        )
    survivor_df = pd.DataFrame(survivor_rows).sort_values(
        by=["Overall Rank", "Manager"], ascending=[True, True]
    )

    st.write(f"**Survivors after GW {selected_gw}: {len(survivor_df)} managers**")
    with st.expander("Show survivors list"):
        st.dataframe(survivor_df, width="stretch", hide_index=True)


@st.fragment
def show_history_table(history: list[LpsHistoryRow], gameweeks: list[int]):
    search_col, gameweek_col = st.columns([2, 1])
    search = search_col.text_input("Search by manager or team")
    gameweek = gameweek_col.selectbox(
        "Elimination gameweek",
        [None, *gameweeks],
        format_func=lambda gw: "All Gameweeks" if gw is None else f"GW {gw}",
    )

    history_columns = [
        "Manager Name", "Team Name", "Eliminated in GW", "Gross Points",
        "Transfer Hits", "Net Points", "Tie-breaker",
    ]
    sort_col, order_col = st.columns([2, 1])
    sort_column = sort_col.selectbox("Sort by", history_columns, index=2)
    descending = order_col.selectbox("Sort order", ["Descending", "Ascending"]) == "Descending"

    matches = filter_elimination_history(history, search, gameweek)
    st.caption(f"{len(matches)} matching {'record' if len(matches) == 1 else 'records'}")
    if not matches:
        st.info("No eliminations match your filters." if history else "No eliminations yet.")
        return

    table = pd.DataFrame(
        [
            (
                row.manager_name, row.team_name, row.gameweek,
                row.score.gross_points, row.score.transfer_hits, row.score.net_points, row.score.tie_breaker,
            )
            for row in matches
        ],
        columns=history_columns,
    ).sort_values(sort_column, ascending=not descending, kind="stable")
    st.dataframe(table, width="stretch", hide_index=True)


def show_history(latest_completed_gw: int, idx_by_entry: dict, replay: LpsReplay):
    history = elimination_history(replay, idx_by_entry)
    starters = len(idx_by_entry)
    surviving = len(replay.survivors)
    st.caption(f"Season totals through GW {latest_completed_gw}")
    starting_col, surviving_col, eliminated_col = st.columns(3)
    starting_col.metric("Starting participants", starters)
    surviving_col.metric("Surviving participants", surviving)
    eliminated_col.metric("Eliminated participants", len(history))
    st.progress(surviving / starters, text=f"{surviving} surviving · {len(history)} eliminated")
    show_history_table(history, sorted(replay.eliminations, reverse=True))


st.set_page_config(page_title="Last Person Standing", layout="wide")
try:
    add_logo_fixed("TBWlogo.png", width=120, top=20, left=16)
except Exception:
    pass

st.title("🪓 Last Person Standing")
results_tab, history_tab = st.tabs(["Gameweek Results", "Elimination History"])

try:
    bootstrap = fetch_bootstrap_static()
    gameweeks = sorted(event["id"] for event in bootstrap.get("events") or [])
    latest_completed_gw = latest_checked_lps_gw(bootstrap)
except (KeyError, TypeError, ValueError):
    gameweeks = []
    latest_completed_gw = 0

with results_tab:
    selected_gw = st.selectbox("Select Gameweek", gameweeks)

latest_replay = None
latest_error = None
if latest_completed_gw:
    try:
        with st.spinner("Loading league standings…"):
            latest_replay = cached_replay(LEAGUE_ID, latest_completed_gw, LPS_REPLAY_CACHE_VERSION)
    except LpsReplayError as error:
        latest_error = str(error)

with results_tab:
    if selected_gw is None:
        st.warning("FPL gameweek status is unavailable.")
    elif selected_gw > latest_completed_gw:
        show_unfinished_gameweek(selected_gw, latest_completed_gw)
    elif latest_replay is not None:
        show_gameweek_results(selected_gw, *latest_replay)
    elif selected_gw == latest_completed_gw:
        st.warning(latest_error)
    else:
        # An incomplete later round should not block a valid earlier gameweek.
        try:
            show_gameweek_results(
                selected_gw, *cached_replay(LEAGUE_ID, selected_gw, LPS_REPLAY_CACHE_VERSION)
            )
        except LpsReplayError as error:
            st.warning(str(error))

with history_tab:
    if latest_replay is not None:
        show_history(latest_completed_gw, *latest_replay)
    elif latest_error is not None:
        st.warning(latest_error)
    elif gameweeks:
        st.info("Elimination history will appear after the first gameweek is finalized.")
    else:
        st.warning("FPL gameweek status is unavailable.")
