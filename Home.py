# Home.py
import streamlit as st
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

from services.fpl_service import fetch_all_league_standings, fetch_bootstrap_static
from services.lps import elimination_schedule
from utils import add_logo_fixed
import config

# Use safe fallbacks while Streamlit Cloud rolls between deployments.
LEAGUE_ID = getattr(config, "LEAGUE_ID", 1324562)
CURRENT_SEASON = getattr(config, "CURRENT_SEASON", "2026/27")
REGISTRATION_FORM_URL = getattr(config, "REGISTRATION_FORM_URL", "https://forms.gle/aE3rdhP5qQaPdKCK6")
REGISTRATION_DEADLINE_IST = getattr(config, "REGISTRATION_DEADLINE_IST", "2026-08-21T17:00:00+05:30")

st.set_page_config(page_title="Big Whammy - Home", layout="wide")

add_logo_fixed("TBWlogo.png", width=120, top=20, left=16)

st.title("🏡 Welcome to The Big Whammy!")

# Intro text
st.markdown("""  
Track your weekly awards, eliminations, and overall table all in one place.
""")

# --- New season registration ---
registration_deadline = datetime.fromisoformat(REGISTRATION_DEADLINE_IST)
now_ist = datetime.now(ZoneInfo("Asia/Kolkata"))
if now_ist < registration_deadline:
    deadline_label = registration_deadline.strftime("%d %B, %I:%M %p IST")
    st.markdown(
        f"""
        <div style="
            margin: 1.2rem 0 2rem;
            padding: 1.35rem 1.5rem;
            border: 1px solid rgba(212, 175, 55, 0.52);
            border-radius: 14px;
            background: linear-gradient(115deg, #17243b, #253b57);
            box-shadow: 0 8px 24px rgba(14, 23, 38, 0.15);
            color: #ffffff;
        ">
            <div style="font-size: 0.78rem; font-weight: 700; letter-spacing: 0.12em; color: #f5d878;">
                THE BIG WHAMMY · {CURRENT_SEASON}
            </div>
            <div style="font-size: 1.5rem; font-weight: 700; margin: 0.25rem 0 0.35rem;">
                Registrations are open
            </div>
            <div style="font-size: 1rem; color: #e7edf6; margin-bottom: 1rem;">
                Get your entry in before {deadline_label}.
            </div>
            <a href="{REGISTRATION_FORM_URL}" target="_blank" rel="noopener noreferrer" style="
                display: inline-block;
                background: #f5d878;
                color: #17243b;
                text-decoration: none;
                font-weight: 700;
                padding: 0.65rem 1rem;
                border-radius: 8px;
            ">Register for the new season →</a>
        </div>
        """,
        unsafe_allow_html=True,
    )

# League summary
with st.spinner("Fetching league summary…"):
    standings = fetch_all_league_standings(LEAGUE_ID)

st.subheader("📊 League Summary")
if standings:
    st.write(f"**Total Managers:** {len(standings)}")
else:
    st.info(f"The {CURRENT_SEASON} league table will appear here once managers begin joining and scoring.")

# --- Season status ---
bs = fetch_bootstrap_static()
events = bs.get("events", []) or []
latest_completed_gw = max(
    (event.get("id", 0) for event in events if event.get("finished")), default=0
)
season_finished = latest_completed_gw >= 38

if standings:
    leader_label = "Winner" if season_finished else "Current Leader"
    points_label = "Winning Points" if season_finished else "Leader Points"
    st.write(f"**{leader_label}:** {standings[0]['player_name']} ({standings[0]['entry_name']})")
    st.write(f"**{points_label}:** {standings[0]['total']}")

now_utc = datetime.now(timezone.utc)

# --- Next Deadline (IST) ---
try:
    next_event = None
    for ev in events:
        dt_str = ev.get("deadline_time")
        if not dt_str:
            continue
        dt = datetime.fromisoformat(dt_str.replace("Z", "+00:00"))
        if dt > now_utc:
            next_event = ev
            break

    if next_event:
        dt_utc = datetime.fromisoformat(next_event["deadline_time"].replace("Z", "+00:00"))
        dt_ist = dt_utc.astimezone(ZoneInfo("Asia/Kolkata"))
        ist_str = dt_ist.strftime("%a, %d %b %Y • %I:%M %p IST")

        delta = dt_utc - now_utc
        total_seconds = int(delta.total_seconds())
        days, rem = divmod(total_seconds, 86400)
        hours, rem = divmod(rem, 3600)
        minutes, _ = divmod(rem, 60)
        if days > 0:
            countdown = f"{days}d {hours}h {minutes}m"
        elif hours > 0:
            countdown = f"{hours}h {minutes}m"
        else:
            countdown = f"{minutes}m"

        st.write(f"**Next Deadline:** {ist_str} — starts in {countdown}")
    else:
        st.write("**Next Deadline:** No upcoming deadline found.")
except Exception:
    st.write("**Next Deadline:** unavailable.")

next_lps_gw = latest_completed_gw + 1
if next_lps_gw <= 38:
    eliminations = elimination_schedule(next_lps_gw)
    elimination_label = "elimination" if eliminations == 1 else "eliminations"
    st.write(
        f"**LPS Schedule:** GW{next_lps_gw} — {eliminations} {elimination_label}"
    )
else:
    st.write("**LPS Schedule:** Complete")

# --- Season awards ---
st.subheader("🏆 Awards up for grabs")
st.caption("Go to Awards and Rules page for more details.")

awards = [
    ("Manager of the Season", "Finish first in the final Big Whammy table."),
    ("Second Place", "Finish second in the final Big Whammy table."),
    ("Third Place", "Finish third in the final Big Whammy table."),
    ("Fourth Place", "Finish fourth in the final Big Whammy table."),
    ("Europa 1", "Finish fifth in the final Big Whammy table."),
    ("Europa 2", "Finish sixth in the final Big Whammy table."),
    ("Gameweek Slammer", "Highest net score in a gameweek."),
    ("Second Gameweek Slammer", "Second-highest net score in a gameweek."),
    ("Third Gameweek Slammer", "Third-highest net score in a gameweek."),
    ("Knockout Cup", "Win the official FPL knockout cup."),
    ("Knockout Cup Runner-up", "Finish second in the official FPL knockout cup."),
    ("Knockout Cup Semi-finalist 1", "One of the two losing semi-finalists."),
    ("Knockout Cup Semi-finalist 2", "One of the two losing semi-finalists."),
    ("Iron Man", "Make the biggest rank climb from GW19 to GW38."),
    ("Iron Man Runner-up", "Make the second-biggest rank climb."),
    ("Everest Award", "Highest single-gameweek score without using a chip."),
    ("Last Person Standing", "Be the final survivor in the elimination race."),
    ("Second Last Person Standing", "Be the second-last survivor."),
    ("Third Last Person Standing", "Be the third-last survivor."),
    ("Wildcard Wizard", "Highest score in a gameweek using a Wildcard."),
    ("Late Surge Award", "Biggest combined points haul across GW34–GW38."),
]

st.markdown(
    """
    <style>
    .award-card {
        min-height: 104px;
        margin-bottom: 0.8rem;
        padding: 1rem 1.1rem;
        border: 1px solid rgba(49, 51, 63, 0.14);
        border-radius: 10px;
        background: rgba(255, 255, 255, 0.025);
    }
    .award-number {
        color: #b18a28;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.1em;
        margin-bottom: 0.35rem;
    }
    .award-title {
        font-size: 1rem;
        font-weight: 700;
        margin-bottom: 0.25rem;
    }
    .award-detail {
        font-size: 0.88rem;
        opacity: 0.72;
        line-height: 1.4;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

for start in range(0, len(awards), 3):
    columns = st.columns(3)
    for number, (column, (title, description)) in enumerate(
        zip(columns, awards[start : start + 3]), start=start + 1
    ):
        with column:
            st.markdown(
                f"""
                <div class="award-card">
                    <div class="award-number">{number:02d}</div>
                    <div class="award-title">{title}</div>
                    <div class="award-detail">{description}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )
