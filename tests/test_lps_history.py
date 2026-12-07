import unittest
from unittest.mock import patch

import streamlit as st
from streamlit.testing.v1 import AppTest

from config import LEAGUE_ID
from services.lps import (
    LPS_REPLAY_CACHE_VERSION,
    LpsReplayError,
    LpsScore,
    _select_eliminations,
    elimination_schedule,
    replay_lps,
)
from services.lps_fpl import load_lps_replay
from services.lps_history import elimination_history, filter_elimination_history


def history_fixture():
    standings = {
        entry: {
            "player_name": "Zoë Silva" if entry == 1 else f"Manager {entry}",
            "entry_name": "United Eleven" if entry == 3 else f"Team {entry}",
            "rank": entry,
            "total": 1000 - entry,
        }
        for entry in range(1, 8)
    }
    replay = replay_lps(standings, 4, lambda entry, gw: LpsScore(entry, entry, 0, 20 * gw + entry))
    return standings, replay


class HistoryRowsTests(unittest.TestCase):
    def test_history_has_one_row_per_elimination_in_gameweek_order(self):
        standings, replay = history_fixture()
        history = elimination_history(replay, standings)
        self.assertEqual([row.gameweek for row in history], [4, 4, 3, 3])
        self.assertEqual([row.score.entry_id for row in history], [3, 4, 1, 2])
        self.assertEqual(len(history), len({row.score.entry_id for row in history}))
        for gw in replay.eliminations:
            self.assertEqual(sum(row.gameweek == gw for row in history), elimination_schedule(gw))
        self.assertEqual(len(standings), len(history) + len(replay.survivors))
        self.assertEqual(replay.survivors_after(3), {3, 4, 5, 6, 7})
        self.assertEqual(replay.survivors_after(4), replay.survivors)

    def test_history_search_filters_manager_and_team_names_and_combines_with_gameweek(self):
        standings, replay = history_fixture()
        history = elimination_history(replay, standings)
        self.assertEqual([row.score.entry_id for row in filter_elimination_history(history, " ZOË ")], [1])
        self.assertEqual([row.score.entry_id for row in filter_elimination_history(history, "eleven", 4)], [3])
        self.assertEqual(filter_elimination_history(history, "eleven", 3), [])
        self.assertEqual(filter_elimination_history(history, "not in the league"), [])

    def test_cutoff_labels_distinguish_cumulative_points_and_hits_from_net_points(self):
        scores = [
            LpsScore(1, 29, 0, 500),
            LpsScore(2, 30, 0, 400),
            LpsScore(3, 34, 4, 450),
            LpsScore(4, 30, 0, 450),
        ]
        eliminated = _select_eliminations(scores, 3, 9)
        self.assertEqual([(s.entry_id, s.tie_breaker) for s in eliminated], [
            (1, None), (2, "Cumulative overall points"), (3, "Transfer hits"),
        ])
        self.assertTrue(all(s.tie_breaker is None for s in _select_eliminations(
            scores[:3] + [LpsScore(4, 31, 0, 450)], 3, 9
        )))

    def test_goal_and_coin_toss_labels_apply_only_to_relevant_eliminations(self):
        scores = [
            LpsScore(1, 30, 0, 400, 1, 1),
            LpsScore(2, 30, 0, 400, 2, 5),
            LpsScore(3, 30, 0, 400, 2, 4),
            LpsScore(4, 30, 0, 400, 2, 4),
        ]
        eliminated = _select_eliminations(scores, 3, 9)
        self.assertEqual([(s.entry_id, s.tie_breaker) for s in eliminated[:2]], [
            (1, "Goals scored"), (2, "Goals conceded"),
        ])
        self.assertIn(eliminated[2].entry_id, {3, 4})
        self.assertEqual(eliminated[2].tie_breaker, "Coin toss")


class HistoryPageTests(unittest.TestCase):
    def setUp(self):
        st.cache_data.clear()
        self.addCleanup(st.cache_data.clear)
        self.standings, self.replay = history_fixture()
        self.bootstrap = {"events": [
            {"id": gw, "finished": True, "data_checked": gw < 5}
            for gw in range(1, 6)
        ]}

    def app(self):
        return AppTest.from_file("pages/3_Last_Person_Standing.py")

    def assert_metrics(self, app):
        self.assertEqual({metric.label: metric.value for metric in app.tabs[1].metric}, {
            "Starting participants": "7", "Surviving participants": "3", "Eliminated participants": "4",
        })

    def test_tabs_filters_sorting_metrics_and_cached_replay(self):
        with (
            patch("services.fpl_service.fetch_bootstrap_static", return_value=self.bootstrap),
            patch("services.lps_fpl.load_lps_replay", return_value=(self.standings, self.replay)) as load,
        ):
            app = self.app().run()
            self.assertFalse(app.exception)
            self.assertEqual([tab.label for tab in app.tabs], ["Gameweek Results", "Elimination History"])
            self.assert_metrics(app)
            self.assertEqual(app.tabs[1].selectbox[0].options[0], "All Gameweeks")
            self.assertEqual(app.tabs[1].dataframe[0].value["Eliminated in GW"].tolist(), [4, 4, 3, 3])
            self.assertEqual(app.tabs[1].caption[-1].value, "4 matching records")

            app.tabs[1].selectbox[1].select("Net Points")
            app.tabs[1].selectbox[2].select("Ascending").run()
            self.assertEqual(app.tabs[1].dataframe[0].value["Net Points"].tolist(), [1, 2, 3, 4])

            app.tabs[1].selectbox[0].select(4).run()
            app.tabs[1].text_input[0].set_value("UNITED").run()
            self.assertEqual(app.tabs[1].dataframe[0].value["Team Name"].tolist(), ["United Eleven"])
            self.assertEqual(app.tabs[1].caption[-1].value, "1 matching record")
            self.assert_metrics(app)

            app.tabs[1].text_input[0].set_value("missing").run()
            self.assertEqual(app.tabs[1].caption[-1].value, "0 matching records")
            self.assertEqual(app.tabs[1].info[0].value, "No eliminations match your filters.")
            self.assert_metrics(app)

            app.tabs[0].selectbox[0].select(3).run()
            self.assertEqual(app.tabs[0].dataframe[0].value["Manager"].tolist(), ["Zoë Silva", "Manager 2"])
            self.assertEqual(len(app.tabs[0].dataframe[1].value), 5)
            app.tabs[0].selectbox[0].select(5).run()
            self.assertIn("not yet completed", app.tabs[0].header[0].value)
            self.assert_metrics(app)
            load.assert_called_once_with(LEAGUE_ID, 4)

    def test_history_before_first_elimination_shows_zero_and_all_starters(self):
        bootstrap = {"events": self.bootstrap["events"][:2]}
        early = replay_lps(self.standings, 2, lambda *_: self.fail("No scores required in GW1 or GW2"))
        with (
            patch("services.fpl_service.fetch_bootstrap_static", return_value=bootstrap),
            patch("services.lps_fpl.load_lps_replay", return_value=(self.standings, early)),
        ):
            app = self.app().run()
        self.assertFalse(app.exception)
        history = app.tabs[1]
        self.assertEqual([metric.value for metric in history.metric], ["7", "7", "0"])
        self.assertEqual(history.info[0].value, "No eliminations yet.")
        self.assertFalse(history.dataframe)

    def test_replay_version_rebuilds_once_and_reuses_warm_fpl_inputs(self):
        def fpl_response(url):
            if url.endswith("/bootstrap-static/"):
                return self.bootstrap
            if url.endswith("/history/"):
                entry = int(url.split("/")[-3])
                return {"current": [
                    {"event": gw, "points": entry, "event_transfers_cost": 0, "total_points": 20 * gw + entry}
                    for gw in (3, 4)
                ]}
            self.assertTrue(url.endswith(f"/{LEAGUE_ID}/standings/?page_standings=1"))
            return {"standings": {
                "results": [dict(row, entry=entry) for entry, row in self.standings.items()],
                "has_next": False,
            }}

        with (
            patch("services.fpl_service.safe_request", side_effect=fpl_response) as request,
            patch("services.lps_fpl.load_lps_replay", wraps=load_lps_replay) as load,
        ):
            app = self.app().run()
            self.assertFalse(app.exception)
            self.assert_metrics(app)
            load.assert_called_once_with(LEAGUE_ID, 4)
            warm_request_count = request.call_count
            self.assertEqual(warm_request_count, len(self.standings) + 2)

            app.run()
            load.assert_called_once_with(LEAGUE_ID, 4)
            with patch("services.lps.LPS_REPLAY_CACHE_VERSION", LPS_REPLAY_CACHE_VERSION + 1):
                app.run()
                self.assertFalse(app.exception)
                self.assert_metrics(app)
                self.assertEqual(load.call_count, 2)
                self.assertEqual(request.call_count, warm_request_count)
                app.run()
                self.assertEqual(load.call_count, 2)
                self.assertEqual(request.call_count, warm_request_count)

    def test_later_incomplete_data_leaves_earlier_results_available(self):
        def load(_league_id, gw):
            if gw == 4:
                raise LpsReplayError("FPL score data is missing or incomplete in GW4.")
            earlier = replay_lps(
                self.standings, gw, lambda entry, event: LpsScore(entry, entry, 0, event * 20 + entry)
            )
            return self.standings, earlier

        with (
            patch("services.fpl_service.fetch_bootstrap_static", return_value=self.bootstrap),
            patch("services.lps_fpl.load_lps_replay", side_effect=load),
        ):
            app = self.app().run()
            app.tabs[0].selectbox[0].select(3).run()
            self.assertFalse(app.exception)
            self.assertEqual(len(app.tabs[0].dataframe[0].value), 2)
            self.assertEqual(app.tabs[1].warning[0].value, "FPL score data is missing or incomplete in GW4.")
            self.assertFalse(app.tabs[1].metric)
            self.assertFalse(app.tabs[1].dataframe)
