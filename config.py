from pathlib import Path

# FPL's public API uses the numeric league ID. The join code is retained here
# for links and communications, but must not be sent to the standings API.
LEAGUE_ID = 1324562
LEAGUE_JOIN_CODE = "5lecsp"
CURRENT_SEASON = "2026/27"
REGISTRATION_FORM_URL = "https://forms.gle/aE3rdhP5qQaPdKCK6"
REGISTRATION_DEADLINE_IST = "2026-08-21T17:00:00+05:30"
IRON_MAN_BASE_GW = 19

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
SNAPSHOT_DB_PATH = DATA_DIR / "big_whammy_snapshots.sqlite3"
ARTICLES_DIR = BASE_DIR / "articles"

# Completed-season ledgers stay immutable and are exposed in the tally archive.
WINNERS_LEDGER_ARCHIVES = {
    "2025/26": DATA_DIR / "winners_ledger_2025_26.json",
}
