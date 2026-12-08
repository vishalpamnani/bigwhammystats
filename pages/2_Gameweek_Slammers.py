# pages/2_Gameweek_Slammers.py
import streamlit as st
import pandas as pd
from services.announcements import finalized_gameweeks
from services.fpl_service import fetch_bootstrap_static
from services.slammers import SlammerDataError
from services.slammers_fpl import load_slammers
from utils import add_logo_fixed
from config import CURRENT_SEASON, LEAGUE_ID, SLAMMER_PRIZES_WC_BY_SEASON

st.set_page_config(page_title="Gameweek Slammers", layout="wide")
add_logo_fixed("TBWlogo.png", width=120, top=20, left=16)

st.title("🏆 Gameweek Slammers")

try:
    bootstrap = fetch_bootstrap_static()
    gameweeks = sorted(event["id"] for event in bootstrap.get("events") or [])
    completed = finalized_gameweeks(bootstrap)
except (AttributeError, KeyError, TypeError, ValueError):
    gameweeks, completed = [], []
gw = st.selectbox("Select Gameweek", gameweeks)
latest_completed_gw = max(completed, default=0)

# If selected GW is in the future, show fun message and skip fetching
if gw is None:
    st.warning("FPL gameweek status is unavailable.")
    st.stop()
if gw not in completed:
    st.header(f"Gameweek {gw} — not yet completed")
    st.markdown(
        """
        🚫 Hold on!! You can only view completed gameweeks. Try selecting any GW up to **GW {lcg}**.
        """.replace("{lcg}", str(latest_completed_gw))
    )
    st.info("Tip: come back after the GW is over — the slammers will be ready!")
    # Optional small playful message (customize as you like)
    st.markdown("> _Oi, even Pep doesn’t rotate this early._ ⚽️")
    st.stop()  # stops the rest of the page from executing

prizes = SLAMMER_PRIZES_WC_BY_SEASON[CURRENT_SEASON]
try:
    with st.spinner(f"Loading Gameweek {gw} points…"):
        results = load_slammers(LEAGUE_ID, gw, prizes)
except SlammerDataError as error:
    st.warning(str(error))
    st.stop()

medals = {1: "🥇", 2: "🥈", 3: "🥉"}
table = pd.DataFrame([
    {
        "Rank": row.position,
        "Medal": medals.get(row.position, ""),
        "Manager": row.score.manager,
        "Team": row.score.team,
        "GW Points": row.score.net_points,
        "Total Points": row.score.total_points,
        "Prize (WC)": row.payout_wc if row.position <= len(prizes) else None,
    }
    for row in results
]).set_index("Rank")
table["Prize (WC)"] = table["Prize (WC)"].astype("Int64")
st.caption(f"Payouts use the approved {CURRENT_SEASON} prize rules.")
st.dataframe(table, width="stretch")

# Legend for medal rules (updated)
st.markdown(
    """
    **🏅 Medal Rules with Ties**
    - Normal: 1 → 🥇, 2 → 🥈, 3 → 🥉  
    - Tie for **1st** (2 managers): both get 🥇, silver skipped, next rank → 🥉  
    - Tie for **1st** (3 or more managers): **all tied get 🥇**, silver & bronze are skipped.  
    - Tie for **2nd** (two or more): 1 → 🥇, tied group → 🥈, bronze skipped  
    - Tie for **3rd**: all tied at 3rd get 🥉
    """
)
