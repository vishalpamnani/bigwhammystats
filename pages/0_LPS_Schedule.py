import pandas as pd
import streamlit as st

from services.lps import lps_schedule_rows
from utils import add_logo_fixed


st.set_page_config(page_title="LPS Schedule & Rules", layout="wide")
add_logo_fixed("TBWlogo.png", width=120, top=20, left=16)

st.title("🪓 Last Person Standing")
st.caption("2026/27 schedule and rules")

st.subheader("LPS Schedule")
st.dataframe(
    pd.DataFrame(lps_schedule_rows()),
    use_container_width=True,
    hide_index=True,
)
st.caption("Total: 94 eliminated → 1 Last Person Standing.")

st.subheader("The Final Three")
st.markdown(
    """
- After GW36: 3 teams remain.
- GW37: one is eliminated → Third Last Person Standing.
- GW38: one is eliminated → Second Last Person Standing.
- Final survivor: Last Person Standing 🏆
"""
)

st.subheader("Rules")
rules = [
    "Every game week, 1, 2, or 3 players scoring the fewest points (including any transfer hit) will be eliminated from the Last Person Standing award.",
    "In case of a tie between 2 or more bottom teams in a game week, the player with the least overall rank in the Big Whammy table will be eliminated.",
    "In case of a tie in overall rank, the team with the fewest minus points that week will go ahead, or else most goals, or else least goals conceded, or else Coin Toss in that order.",
    "Before the start of every game week, the number of eliminations expected will be announced on the WhatsApp group. The order of eliminations is also available on our Instagram page.",
]
for rule in rules:
    st.markdown(f"- {rule}")
