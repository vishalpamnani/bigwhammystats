# pages/3_Last_Person_Standing.py
import streamlit as st
import pandas as pd
import random

from services.fpl_service import fetch_bootstrap_static
from services.lps import LpsReplayError
from services.lps_fpl import latest_checked_lps_gw, load_lps_replay
from utils import add_logo_fixed
from config import LEAGUE_ID

# ---------- CONFIG ----------
st.set_page_config(page_title="Last Person Standing", layout="wide")
try:
    add_logo_fixed("TBWlogo.png", width=120, top=20, left=16)
except Exception:
    pass

st.title("🪓 Last Person Standing")

# Gameweek selector
selected_gw = st.selectbox("Select Gameweek", options=list(range(1, 39)), index=0)

# Replay only after FPL has finalized scoring for every preceding gameweek.
try:
    latest_completed_gw = latest_checked_lps_gw(fetch_bootstrap_static())
except (KeyError, TypeError, ValueError):
    latest_completed_gw = 0

# If user selected a future GW, show playful message and STOP (prevent computing eliminations)
if selected_gw > latest_completed_gw:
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
    st.stop()

try:
    with st.spinner("Loading league standings…"):
        idx_by_entry, replay = load_lps_replay(LEAGUE_ID, selected_gw)
except LpsReplayError as error:
    st.warning(str(error))
    st.stop()


# ------- UI for selected GW -------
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
        use_container_width=True,
        hide_index=True,
    )


# Survivors after selected GW
survivor_rows = []
for e in replay.survivors:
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
    st.dataframe(survivor_df, use_container_width=True, hide_index=True)
