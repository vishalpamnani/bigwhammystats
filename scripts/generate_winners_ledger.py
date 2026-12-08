import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config import CURRENT_WINNERS_LEDGER_PATH
from services.winners_ledger import save_winners_ledger


def main() -> None:
    try:
        ledger = save_winners_ledger()
    except ValueError as error:
        raise SystemExit(str(error)) from error
    print(f"Saved {len(ledger.get('entries', []))} ledger entries to {CURRENT_WINNERS_LEDGER_PATH}")


if __name__ == "__main__":
    main()
