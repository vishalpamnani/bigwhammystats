# bigwhammystats
Streamlit app to track The Big Whammy league stats, awards, and standings.

## LPS deployments

Start a fresh Streamlit worker whenever a deployment changes shared LPS modules.
On Streamlit Community Cloud, use **Reboot app** after the new revision is deployed
if the update reused the running worker. Verify both LPS tabs after the worker starts.

Increment `LPS_REPLAY_CACHE_VERSION` in [services/lps.py](services/lps.py)
whenever the replay structure, elimination calculation logic, or tie-breaker
metadata changes. The version invalidates the derived replay cache. It leaves
the FPL bootstrap, standings, and entry history cache keys intact.

## Slammer prizes and the Winners' Tally

Set each season's first, second, and third Slammer prizes in
`SLAMMER_PRIZES_WC_BY_SEASON` in [config.py](config.py).
Once all gameweeks are finished and data-checked, run
`python scripts/generate_winners_ledger.py` to export the current season's ledger
to its own JSON file.
Review the complete ledger, including other awards, before adding it to
`WINNERS_LEDGER_ARCHIVES` to publish it in the Winners' Tally.

## Articles

Articles are Markdown files stored in `articles/`.

To publish a new article:

1. Copy `articles/_template.md`.
2. Rename it using a URL-friendly slug, for example `gw20-review.md`.
3. Update the front matter at the top.
4. Change `status: "draft"` to `status: "published"`.
5. Add optional images under `articles/images/` and reference them from the article.

Suggested categories:

- Gameweek Review
- Awards
- Last Person Standing
- Iron Man
- Announcements
