import pandas as pd
import streamlit as st

from config import CURRENT_SEASON, SLAMMER_PRIZES_WC_BY_SEASON
from services.slammers import SLAMMER_TITLES
from utils import add_logo_fixed


st.set_page_config(page_title="Awards & Rules", layout="wide")
add_logo_fixed("TBWlogo.png", width=120, top=20, left=16)

st.title(f"🏆 The Big Whammy {CURRENT_SEASON.replace('/', '-')}")
st.caption("Awards, rules, and prize distribution")

st.subheader("Awards & Prize Money")
st.caption("WC = Whammy Coins")

slammer_prizes = SLAMMER_PRIZES_WC_BY_SEASON[CURRENT_SEASON]
awards = [
    {
        "award": SLAMMER_TITLES[0],
        "prize": f"{slammer_prizes[0]:,} WC × 38",
        "rules": [
            "This award will be given to the Participant who gets the highest net points (GW score minus transfer hits) in a Gameweek.",
            "The points will be strictly calculated based on the game week (GW) on the Fantasy Premier League (FPL) website.",
            "Tied Slammers share the prizes for the winning positions their group occupies. Each share is rounded down to the nearest whole WC, and any remainder is left unawarded.",
        ],
    },
    {
        "award": SLAMMER_TITLES[1],
        "prize": f"{slammer_prizes[1]:,} WC × 38",
        "rules": [
            "This award goes to the participant or tied group ranked second on net gameweek points.",
            "In case of a tie for the second GW Slammer, the aforementioned TIE system will be used.",
        ],
    },
    {
        "award": SLAMMER_TITLES[2],
        "prize": f"{slammer_prizes[2]:,} WC × 38",
        "rules": [
            "This award goes to the participant or tied group ranked third on net gameweek points.",
            "In case of a tie for the third GW Slammer, the aforementioned TIE system will be used.",
        ],
    },
    {
        "award": "Knockout Cup Winner",
        "prize": "5,000 WC",
        "rules": [
            "All participants will enter the Knockout Cup at the end of GW 32/GW 33 (Subject to change as per FPL website rules).",
            "FPL will randomly pair participants against each other in head-to-head matches, and the winner advances. In case of a tie, the FPL website rules apply.",
            "This will continue till there is a winner, a runner-up, and two semi-finalists.",
        ],
    },
    {
        "award": "Knockout Cup Runner-up",
        "prize": "2,500 WC",
        "rules": ["The runner-up from the Knockout Cup."],
    },
    {
        "award": "Knockout Cup Semi-finalist 1",
        "prize": "2,250 WC",
        "rules": [
            "This award will be given to the losing semi-finalist 1 of the Knockout Cup in that specific Gameweek."
        ],
    },
    {
        "award": "Knockout Cup Semi-finalist 2",
        "prize": "2,250 WC",
        "rules": [
            "This award will be given to the losing semi-finalist 2 of the Knockout Cup in that specific Gameweek."
        ],
    },
    {
        "award": "Iron Man Award",
        "prize": "5,000 WC",
        "rules": [
            "This award will be given to the participant who climbs the maximum ranks in The Big Whammy Table of 91 participants from GW 19 to GW 38.",
            "The participant's rank AFTER GW 19 will be noted, and the rank AFTER GW 38. The participant who has climbed the maximum ranks is the IRON MAN.",
        ],
    },
    {
        "award": "Iron Man Runner-up Award",
        "prize": "3,000 WC",
        "rules": ["The runner-up of the Iron Man award."],
    },
    {
        "award": "Everest Award (No Chips Edition)",
        "prize": "3,000 WC",
        "rules": [
            "This award will be given to the participant who scores the maximum points in a single Gameweek without the use of any chips (Wildcard, Bench Boost, Triple Captain, Free Hit, etc).",
            "This will be decided at the end of GW 38 to decide the highest-scored GW.",
        ],
    },
    {
        "award": "Last Person Standing",
        "prize": "5,000 WC",
        "rules": [
            "Every game week, 1, 2, or 3 players scoring the fewest points (including any transfer hit) will be eliminated from the last man standing award.",
            "In case of a tie between 2 or more bottom teams in a game week, the player with the least overall rank in the Big Whammy table will be eliminated. In case of a tie in overall rank, the team with the fewest minus points that week will go ahead, or else most goals, or else least goals conceded, or else Coin Toss in that order.",
            "Before the start of every game week, the number of eliminations expected will be announced on the WhatsApp group. The order of eliminations is also available on our Instagram page.",
        ],
    },
    {
        "award": "Second Last Person Standing",
        "prize": "3,500 WC",
        "rules": ["Second Last Person Standing in the above award."],
    },
    {
        "award": "Third Last Person Standing",
        "prize": "3,000 WC",
        "rules": ["Third Last Person Standing in the above award."],
    },
    {
        "award": "Late Surge Award",
        "prize": "2,100 WC",
        "rules": [
            "Biggest points haul in the last 5 gameweeks combined.",
            "If there is a tie, use these tie-breakers: the highest single GW score within the last 5 GWs wins. If still tied, the pot is split.",
        ],
    },
    {
        "award": "Wildcard Wizard",
        "prize": "2,500 WC",
        "rules": [
            "This award will be given to the participant who scores the highest number of points in a Gameweek that he/she has used a Wildcard.",
            "This will be decided at the end of GW 38 to decide the highest-scored GW with any of the Wildcards.",
        ],
    },
    {
        "award": "Europa 2",
        "prize": "3,000 WC",
        "rules": [
            "This award will be given to the participant who finished 6th at the end of GW 38 in The Big Whammy Table."
        ],
    },
    {
        "award": "Europa 1",
        "prize": "3,500 WC",
        "rules": [
            "This award will be given to the participant who finished 5th at the end of GW 38 in The Big Whammy Table."
        ],
    },
    {
        "award": "4th Place",
        "prize": "5,000 WC",
        "rules": [
            "This award will be given to the participant who finished 4th at the end of GW 38 in The Big Whammy Table."
        ],
    },
    {
        "award": "3rd Place",
        "prize": "8,000 WC",
        "rules": [
            "This award will be given to the participant who finished 3rd at the end of GW 38 in The Big Whammy Table."
        ],
    },
    {
        "award": "2nd Place",
        "prize": "10,000 WC",
        "rules": [
            "This award will be given to the participant who finished 2nd at the end of GW 38 in The Big Whammy Table."
        ],
    },
    {
        "award": "Manager of the Season",
        "prize": "15,000 WC",
        "rules": [
            "This award will be given to the participant who finished 1st at the end of GW 38 in The Big Whammy Table."
        ],
    },
]

st.dataframe(
    pd.DataFrame(
        [
            {
                "No.": f"{index:02d}",
                "Award": award["award"],
                "Prize": award["prize"],
            }
            for index, award in enumerate(awards, start=1)
        ]
    ),
    column_config={
        "No.": st.column_config.TextColumn("No.", width="small"),
    },
    use_container_width=True,
    hide_index=True,
)

st.subheader("Award Details")
for index, award in enumerate(awards, start=1):
    with st.expander(f"{index}. {award['award']} — {award['prize']}"):
        for rule in award["rules"]:
            st.write(rule)

st.subheader("General Rules & Regulations")
general_rules = [
    "All points calculated for ALL awards in The Big Whammy include the minus points taken from additional transfers.",
    "In case of a tie of points for any isolated award, the Prize will be split irrespective of the overall points or their position in the FPL table, or any other factor. The Prize Pot will be split, unless an overriding rule says otherwise.",
    "The Big Whammy TIE system: In case of a tie in positions where there are ranks or runner-ups, the total of the Prize money will be split.",
    "E.g.: If the 2nd and 3rd are tied at the same points, they will split the total prize money for 2nd and 3rd place between the two of them. The next prize will be directly in 4th place.",
    "For Weekly Slammers, two tied for first share the first and second prizes. Two tied for second share the second and third prizes. Managers tied for third share the third prize. The next rank follows the positions occupied by the tied group.",
    "The use of your wildcards, bench boost, triple captain, or Free Hit will not affect your liability to any of the awards in any way, except for No Chips Everest.",
    "Payment for all awards will be made online, and your confirmation emails to the same are expected.",
    "Participants may compete with multiple teams without compromising fairness, given that the prize pool is augmented accordingly.",
    "Any conflict with the Rules mentioned above or discrepancies arising in the season will be discussed by The Big Whammy management, and their decision on the same will be final and irrevocable.",
    "Apart from the 91 participants, no participant will be allowed to enter the competition at any later stage.",
]

for rule in general_rules:
    st.markdown(f"- {rule}")
