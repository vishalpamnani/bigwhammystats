from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import re
import unittest
from unittest.mock import Mock, patch

import pandas as pd
import streamlit as st
from streamlit.testing.v1 import AppTest

from config import CURRENT_SEASON, CURRENT_WINNERS_LEDGER_PATH, LEAGUE_ID, SLAMMER_PRIZES_WC_BY_SEASON, WINNERS_LEDGER_ARCHIVES
from services import winners_ledger
from services.slammers import SlammerScore, rank_slammers
from services.slammers_fpl import load_slammers


class SlammerSeasonTests(unittest.TestCase):
    def test_prizes_are_season_specific_and_calculator_accepts_new_amounts(self):
        self.assertEqual(SLAMMER_PRIZES_WC_BY_SEASON["2025/26"], (1800, 1100, 700))
        self.assertEqual(SLAMMER_PRIZES_WC_BY_SEASON["2026/27"], (1900, 1200, 700))
        scores = [SlammerScore(i, f"Manager {i}", f"Team {i}", 70, i) for i in range(1, 6)]
        results = rank_slammers(scores, (2000, 1300, 702))
        self.assertEqual([row.position for row in results], [1] * 5)
        self.assertEqual([row.payout_wc for row in results], [800] * 5)

    def test_legacy_calculator_reproduces_all_archived_slammer_awards(self):
        archive = winners_ledger.load_winners_ledger(WINNERS_LEDGER_ARCHIVES["2025/26"])
        entries = [row for row in archive["entries"] if row["source"] == "Gameweek Slammers"]
        weeks = defaultdict(list)
        for row in entries:
            gw = int(re.search(r"GW(\d+)$", row["award"])[1])
            weeks[gw].append({
                "GWPoints": int(row["detail"].split()[0]),
                "Manager": row["manager"],
                "Team": row["team"],
            })

        def archived_scores(_league_id, gw):
            return pd.DataFrame(weeks[gw]).sort_values(
                "GWPoints", ascending=False, kind="stable"
            ).reset_index(drop=True)

        self.assertEqual(archive["season"], "2025-26")
        self.assertEqual(len(weeks), 38)
        self.assertEqual(len(entries), 126)
        with patch.object(winners_ledger, "_gw_points_rows", side_effect=archived_scores):
            calculated = winners_ledger._legacy_gameweek_slammer_entries(archive["league_id"])
        self.assertCountEqual(calculated, entries)

    def test_live_ledger_reuses_shared_slammer_results_and_warm_fpl_inputs(self):
        st.cache_data.clear()
        self.addCleanup(st.cache_data.clear)
        totals = {1: 85, 2: 77, 3: 77, 4: 77, 5: 70}

        def response(url):
            if url.endswith("/history/"):
                entry = int(url.split("/")[-3])
                return {"current": [{"event": 7, "points": totals[entry], "event_transfers_cost": 0}]}
            self.assertTrue(url.endswith(f"/{LEAGUE_ID}/standings/?page_standings=1"))
            return {"standings": {"has_next": False, "results": [
                {"entry": entry, "player_name": str(entry), "entry_name": f"Team {entry}", "total": score}
                for entry, score in totals.items()
            ]}}

        with patch("services.fpl_service.safe_request", side_effect=response) as request:
            results = load_slammers(LEAGUE_ID, 7, SLAMMER_PRIZES_WC_BY_SEASON[CURRENT_SEASON])
            self.assertEqual(request.call_count, len(totals) + 1)
            ledger = winners_ledger._gameweek_slammer_entries(LEAGUE_ID, [7])
            alternate = load_slammers(LEAGUE_ID, 7, (1500, 1000, 500))
            self.assertEqual(request.call_count, len(totals) + 1)
        self.assertEqual([row["wc"] for row in ledger], [1900, 633, 633, 633])
        self.assertEqual([row["wc"] for row in ledger], [row.payout_wc for row in results if row.payout_wc])
        self.assertEqual([row.payout_wc for row in alternate], [1500, 500, 500, 500, 0])

    def test_archived_file_and_unfinished_season_cannot_be_written(self):
        self.assertNotIn(CURRENT_WINNERS_LEDGER_PATH, WINNERS_LEDGER_ARCHIVES.values())
        with patch.object(winners_ledger, "build_winners_ledger") as build:
            with self.assertRaisesRegex(ValueError, "read-only"):
                winners_ledger.save_winners_ledger(WINNERS_LEDGER_ARCHIVES["2025/26"])
            build.assert_not_called()

        with (
            TemporaryDirectory() as directory,
            patch.object(winners_ledger, "fetch_bootstrap_static", return_value={"events": []}),
            patch.object(winners_ledger, "load_slammers") as load,
        ):
            path = Path(directory) / "ledger.json"
            with self.assertRaisesRegex(ValueError, "all gameweeks"):
                winners_ledger.save_winners_ledger(path)
            self.assertFalse(path.exists())
            load.assert_not_called()

    def test_final_export_labels_current_season_and_uses_current_slammer_prizes(self):
        bootstrap = {"events": [
            {"id": gw, "finished": True, "data_checked": True} for gw in range(1, 39)
        ]}
        prizes = SLAMMER_PRIZES_WC_BY_SEASON[CURRENT_SEASON]
        podium = rank_slammers([SlammerScore(1, "Manager", "Team", 85, 800)], prizes)
        with (
            TemporaryDirectory() as directory,
            patch.object(winners_ledger, "fetch_bootstrap_static", return_value=bootstrap),
            patch.object(winners_ledger, "load_slammers", return_value=podium) as load,
            patch.multiple(
                winners_ledger,
                _overall_entries=Mock(return_value=[]),
                _iron_man_entries=Mock(return_value=[]),
                _lps_entries=Mock(return_value=[]),
                wildcard_wizard_table=Mock(return_value=pd.DataFrame()),
                late_surge_table=Mock(return_value=pd.DataFrame()),
                everest_table=Mock(return_value=pd.DataFrame()),
                knockout_cup_rows=Mock(return_value=[]),
            ),
        ):
            path = Path(directory) / CURRENT_WINNERS_LEDGER_PATH.name
            generated = winners_ledger.save_winners_ledger(path)
            self.assertEqual(json.loads(path.read_text()), generated)
        self.assertEqual(generated["season"], CURRENT_SEASON.replace("/", "-"))
        self.assertEqual(len(generated["entries"]), 38)
        self.assertEqual({entry["wc"] for entry in generated["entries"]}, {1900})
        load.assert_called_with(LEAGUE_ID, 38, prizes)

    def test_current_ledger_tally_uses_only_an_explicitly_published_file(self):
        path = "pages/9_Winners_Tally.py"
        app = AppTest.from_file(path).run()
        self.assertIn("after the season is complete", app.info[0].value)
        self.assertFalse(app.dataframe)

        published = {**WINNERS_LEDGER_ARCHIVES, CURRENT_SEASON: CURRENT_WINNERS_LEDGER_PATH}
        entry = winners_ledger._entry("Manager", "Team", "Gameweek Slammer GW38", "85 net points",
                                      "Winner", 1900, "Gameweek Slammers")
        with (
            patch("config.WINNERS_LEDGER_ARCHIVES", published),
            patch("services.winners_ledger.load_winners_ledger", return_value={"entries": [entry]}) as load,
        ):
            app = AppTest.from_file(path).run()
        self.assertFalse(app.exception)
        self.assertEqual(app.selectbox[0].options.count(CURRENT_SEASON), 1)
        self.assertEqual(app.dataframe[0].value["WC Won"].tolist(), [1900])
        load.assert_called_once_with(CURRENT_WINNERS_LEDGER_PATH)

    def test_awards_page_reads_current_prizes_from_configuration(self):
        configured = {**SLAMMER_PRIZES_WC_BY_SEASON, CURRENT_SEASON: (2000, 1300, 800)}
        with patch("config.SLAMMER_PRIZES_WC_BY_SEASON", configured):
            app = AppTest.from_file("pages/0_Awards_and_Rules.py").run()
        self.assertFalse(app.exception)
        self.assertEqual(app.dataframe[0].value["Prize"].tolist()[:3],
                         ["2,000 WC × 38", "1,300 WC × 38", "800 WC × 38"])
