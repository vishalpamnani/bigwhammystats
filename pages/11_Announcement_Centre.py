from pathlib import Path

import streamlit as st
from streamlit.components.v1 import declare_component

from config import CURRENT_SEASON, LEAGUE_ID, SLAMMER_PRIZES_WC_BY_SEASON
from services.announcements import AnnouncementType, finalized_gameweeks, format_announcement, whatsapp_share_url
from services.fpl_service import fetch_bootstrap_static
from services.lps import LPS_REPLAY_CACHE_VERSION, LpsReplayError
from services.lps_fpl import cached_replay
from services.slammers import SlammerDataError
from services.slammers_fpl import load_slammers
from utils import add_logo_fixed


announcement_editor = declare_component(
    "announcement_editor",
    path=str(Path(__file__).resolve().parents[1] / "components" / "announcement_editor"),
)


@st.fragment
def show_editor(gw: int, kind: AnnouncementType, generated: str):
    draft_key = (gw, kind.value)
    drafts = st.session_state.setdefault("announcement_drafts", {})
    edited = announcement_editor(
        generated=generated,
        initial=drafts.get(draft_key, generated),
        share_base=whatsapp_share_url(""),
        key=f"announcement_editor_{gw}_{kind.name}",
    )
    if isinstance(edited, str):
        if edited == generated:
            drafts.pop(draft_key, None)
        else:
            drafts[draft_key] = edited


st.set_page_config(page_title="Announcement Centre", layout="wide")
add_logo_fixed("TBWlogo.png", width=120, top=20, left=16)
st.title("📣 Whammy Announcement Centre")

try:
    completed = finalized_gameweeks(fetch_bootstrap_static())
except (AttributeError, KeyError, TypeError, ValueError):
    completed = []
if not completed:
    st.info("Announcements are available once FPL has finished and data-checked a gameweek.")
    st.stop()

week, mode = st.columns(2)
gw = week.selectbox("Gameweek", completed, index=len(completed) - 1, format_func=lambda value: f"GW {value}")
kind = AnnouncementType(mode.selectbox("Announcement type", [value.value for value in AnnouncementType]))

try:
    with st.spinner(f"Loading verified Gameweek {gw} results…"):
        slammers = (
            load_slammers(LEAGUE_ID, gw, SLAMMER_PRIZES_WC_BY_SEASON[CURRENT_SEASON])
            if kind != AnnouncementType.LPS else ()
        )
        lps = cached_replay(LEAGUE_ID, gw, LPS_REPLAY_CACHE_VERSION) if kind != AnnouncementType.SLAMMERS else None
        generated = format_announcement(gw, kind, slammers=slammers, lps=lps)
except (SlammerDataError, LpsReplayError) as error:
    st.warning(str(error))
    st.stop()

show_editor(gw, kind, generated)
