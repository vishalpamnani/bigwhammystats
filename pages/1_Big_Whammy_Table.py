# pages/1_Big_Whammy_Table.py
import streamlit as st
import pandas as pd

from services.fpl_service import fetch_all_league_standings
from utils import add_logo_fixed
import config

LEAGUE_ID = getattr(config, "LEAGUE_ID", 1324562)
CURRENT_SEASON = getattr(config, "CURRENT_SEASON", "2026/27")


# --- CONFIG ---
st.set_page_config(page_title="Big Whammy Dashboard", layout="wide")

add_logo_fixed("TBWlogo.png", width=120, top=20, left=16)

st.title("📊 Big Whammy League Standings")


def season_award(rank: int) -> str:
    awards = {
        1: "🥇 Manager of the Season",
        2: "🥈 2nd Place",
        3: "🥉 3rd Place",
        4: "4th Place",
        5: "Europa 1",
        6: "Europa 2",
    }
    return awards.get(rank, "")

# Fetch all league standings (all pages)
with st.spinner("Loading full league standings…"):
    standings = fetch_all_league_standings(LEAGUE_ID)

if not standings:
    st.info(f"The {CURRENT_SEASON} standings will be available once the league has active entries and the season begins.")
    st.stop()

# Build DataFrame
df = pd.DataFrame([{
    "Overall Rank": m["rank"],
    "Award": season_award(int(m["rank"])),
    "Manager": m["player_name"],
    "Team": m["entry_name"],
    "Overall Points": m["total"]
} for m in standings])

# Sort, reset index, and drop the index column
df = df.sort_values("Overall Rank").reset_index(drop=True)

# ✅ Display without index
st.dataframe(df, use_container_width=True, hide_index=True)
