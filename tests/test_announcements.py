import unittest
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

import streamlit as st
from streamlit.testing.v1 import AppTest

from config import CURRENT_SEASON, SLAMMER_PRIZES_WC_BY_SEASON
from services.announcements import AnnouncementType, finalized_gameweeks, format_announcement, whatsapp_share_url
from services.lps import LpsReplayError, LpsScore, replay_lps
from services.slammers import SlammerDataError, SlammerScore, net_gameweek_points, rank_slammers
from services.slammers_fpl import load_slammers


CURRENT_PRIZES = SLAMMER_PRIZES_WC_BY_SEASON[CURRENT_SEASON]


def slammers(points):
    scores = [SlammerScore(i, f"Manager {i}", f"Team {i}", points, i) for i, points in enumerate(points, 1)]
    return rank_slammers(scores, CURRENT_PRIZES)


class SlammerTests(unittest.TestCase):
    def test_competition_ranking_and_all_approved_prize_splits(self):
        cases = [
            ([90, 80, 70, 60], [1, 2, 3, 4], [1900, 1200, 700, 0]),
            ([90, 90, 80, 70], [1, 1, 3, 4], [1550, 1550, 700, 0]),
            ([90, 80, 80, 70], [1, 2, 2, 4], [1900, 950, 950, 0]),
            ([90, 80, 70, 70], [1, 2, 3, 3], [1900, 1200, 350, 350]),
            ([90, 90, 90, 70], [1, 1, 1, 4], [1266, 1266, 1266, 0]),
            ([90, 90, 90, 90, 70], [1, 1, 1, 1, 5], [950, 950, 950, 950, 0]),
            ([90, 80, 80, 80, 70], [1, 2, 2, 2, 5], [1900, 633, 633, 633, 0]),
            ([90, 80, 70, 70, 70], [1, 2, 3, 3, 3], [1900, 1200, 233, 233, 233]),
            ([90, 90, 80, 80, 80, 80], [1, 1, 3, 3, 3, 3], [1550, 1550, 175, 175, 175, 175]),
            ([90] * 6 + [80], [1] * 6 + [7], [633] * 6 + [0]),
        ]
        for points, positions, payouts in cases:
            with self.subTest(points=points):
                result = slammers(points)
                self.assertEqual([row.position for row in result], positions)
                self.assertEqual([row.payout_wc for row in result], payouts)
                self.assertEqual(len({row.score.entry_id for row in result}), len(points))
                self.assertLessEqual(sum(payouts), sum(CURRENT_PRIZES))

    def test_net_scores_allow_zero_and_reject_missing_or_invalid_hits(self):
        self.assertEqual(net_gameweek_points(50, 8), 42)
        self.assertEqual(net_gameweek_points(0, 4), -4)
        for invalid in (None, "4", -4, True):
            with self.subTest(invalid=invalid), self.assertRaises(SlammerDataError):
                net_gameweek_points(50, invalid)

    def test_current_score_loader_fails_closed_and_checks_late_fpl_start(self):
        standings = [
            {"entry": 1, "player_name": "Manager 1", "entry_name": "One", "total": 40},
            {"entry": 2, "player_name": "Manager 2", "entry_name": "Two", "total": 51},
        ]
        good = {"current": [{"event": 1, "points": 50, "event_transfers_cost": 8}]}
        with (
            patch("services.slammers_fpl.fetch_all_league_standings", return_value=standings),
            patch("services.slammers_fpl.fetch_entry_history", side_effect=[good, {}, good, {}]),
            patch("services.slammers_fpl.fetch_entry_start", side_effect=[1, 2]),
        ):
            st.cache_data.clear()
            self.addCleanup(st.cache_data.clear)
            with self.assertRaisesRegex(SlammerDataError, "entry 2 in GW1"):
                load_slammers(1, 1, CURRENT_PRIZES)
            result = load_slammers(1, 1, CURRENT_PRIZES)
            self.assertEqual([(row.score.entry_id, row.score.net_points) for row in result], [(1, 42)])

    def test_duplicate_entries_reject_payouts(self):
        score = SlammerScore(1, "Manager", "Team", 50, 100)
        with self.assertRaisesRegex(SlammerDataError, "duplicate"):
            rank_slammers([score, score], CURRENT_PRIZES)


class MessageTests(unittest.TestCase):
    def setUp(self):
        self.standings = {
            i: {"player_name": f"Manager {i}", "entry_name": f"Team {i}"}
            for i in range(1, 7)
        }
        self.replay = replay_lps(self.standings, 4, lambda i, gw: LpsScore(i, i + 20, 4, 50 * gw + i))

    def test_combined_and_individual_messages_use_selected_week(self):
        lps = self.standings, self.replay
        podium = slammers([70, 67, 64, 64])
        combined = format_announcement(3, AnnouncementType.COMBINED, slammers=podium, lps=lps)
        weekly = format_announcement(3, AnnouncementType.SLAMMERS, slammers=podium)
        survival = format_announcement(3, AnnouncementType.LPS, lps=lps)
        self.assertTrue(combined.startswith(weekly + "\n\nAnd here are"))
        self.assertTrue(survival.startswith("Here are"))
        self.assertIn("just six points", weekly)
        self.assertIn("Third Gameweek Slammer (Tie, pot split):\n\n", weekly)
        self.assertIn("64 points - 350WC", weekly)
        self.assertIn("- Manager 1 (Team 1) - 17 Points", survival)
        self.assertTrue(survival.endswith("4 managers remain!"))
        self.assertNotIn("Manager 3", survival)
        self.assertNotIn("Slammer", survival)
        self.assertNotIn("Last Person Standing", weekly)

    def test_tie_opening_and_headings_respect_occupied_ranks(self):
        message = format_announcement(9, AnnouncementType.SLAMMERS, slammers=slammers([80, 80, 75, 71]))
        self.assertIn("tied on 80 points", message)
        self.assertIn("Gameweek Slammer (Tie, pot split):", message)
        self.assertNotIn("Second Gameweek Slammer", message)
        self.assertIn("Third Gameweek Slammer:", message)

    def test_no_scheduled_eliminations_and_no_partial_draft(self):
        lps = self.standings, self.replay
        early = format_announcement(1, AnnouncementType.LPS, lps=lps)
        self.assertIn("no scheduled eliminations", early)
        self.assertTrue(early.endswith("6 managers remain!"))
        with self.assertRaises(LpsReplayError):
            format_announcement(5, AnnouncementType.COMBINED, lps=lps, slammers=slammers([70, 67, 64]))
        with self.assertRaises(SlammerDataError):
            format_announcement(3, AnnouncementType.COMBINED, lps=lps)

    def test_whatsapp_share_url_round_trip(self):
        message = "Joãs & Co + 100%!\n🎊 #GW14"
        url = urlsplit(whatsapp_share_url(message))
        self.assertEqual(url.netloc, "wa.me")
        self.assertEqual(parse_qs(url.query), {"text": [message]})
        self.assertIn("%0A", url.query)
        self.assertIn("%26", url.query)

    def test_completion_requires_both_flags(self):
        bootstrap = {"events": [
            {"id": 4, "finished": True, "data_checked": False},
            {"id": 3, "finished": True, "data_checked": True},
            {"id": 2, "finished": False, "data_checked": True},
            {"id": 1, "finished": True, "data_checked": True},
        ]}
        self.assertEqual(finalized_gameweeks(bootstrap), [1, 3])


class AnnouncementPageTests(unittest.TestCase):
    def setUp(self):
        self.bootstrap = {"events": [
            {"id": gw, "finished": True, "data_checked": gw < 3} for gw in range(1, 4)
        ]}
        self.scores = slammers([70, 67, 64, 64])
        self.path = "pages/11_Announcement_Centre.py"

    def test_component_registers_when_navigating_from_home(self):
        standings = {i: {} for i in range(1, 5)}
        replay = replay_lps(standings, 2, lambda *_: self.fail("No scheduled eliminations"))
        with (
            patch("services.fpl_service.fetch_bootstrap_static", return_value=self.bootstrap),
            patch("services.fpl_service.fetch_all_league_standings", return_value=[]),
            patch("services.slammers_fpl.load_slammers", return_value=self.scores),
            patch("services.lps_fpl.cached_replay", return_value=(standings, replay)),
        ):
            app = AppTest.from_file("Home.py").run()
            self.assertFalse(app.exception)
            app.switch_page(self.path).run()
            self.assertFalse(app.exception)
            self.assertEqual(app.selectbox[0].value, 2)
            components = app.get("component_instance")
            self.assertEqual(len(components), 1)
            self.assertEqual(components[0].proto.component_name, "components.announcement_editor.announcement_editor")

    def test_default_latest_gw_editor_and_agreement_with_awards(self):
        standings = {i: {} for i in range(1, 5)}
        replay = replay_lps(standings, 2, lambda *_: self.fail("No scheduled eliminations"))
        with (
            patch("services.fpl_service.fetch_bootstrap_static", return_value=self.bootstrap),
            patch("services.slammers_fpl.load_slammers", return_value=self.scores) as load,
            patch("services.lps_fpl.cached_replay", return_value=(standings, replay)),
            patch("streamlit.components.v1.declare_component", return_value=lambda **args: st.text(args["generated"])),
        ):
            app = AppTest.from_file(self.path).run()
            self.assertFalse(app.exception)
            self.assertEqual(app.selectbox[0].value, 2)
            self.assertEqual(app.selectbox[1].value, AnnouncementType.COMBINED.value)
            self.assertEqual(app.selectbox[0].options, ["GW 1", "GW 2"])
            generated = app.text[-1].value
            awards = AppTest.from_file("pages/2_Gameweek_Slammers.py").run()
            awards.selectbox[0].select(2).run()
            self.assertFalse(awards.exception)
            for _, row in awards.dataframe[0].value.iterrows():
                expected = f"{row['Manager']} ({row['Team']}) - {row['GW Points']} points - {row['Prize (WC)']}WC"
                self.assertIn(expected, generated)
            self.assertIn("no scheduled eliminations", generated)
            self.assertTrue(all(call.args[1] in (1, 2) for call in load.call_args_list))
            self.assertTrue(all(call.args[2] == CURRENT_PRIZES for call in load.call_args_list))

    def test_incomplete_combined_results_hide_editor(self):
        with (
            patch("services.fpl_service.fetch_bootstrap_static", return_value=self.bootstrap),
            patch("services.slammers_fpl.load_slammers", return_value=self.scores),
            patch("services.lps_fpl.cached_replay", side_effect=LpsReplayError("Incomplete LPS results.")),
            patch("streamlit.components.v1.declare_component") as declare,
        ):
            app = AppTest.from_file(self.path).run()
            self.assertFalse(app.exception)
            self.assertEqual(app.warning[0].value, "Incomplete LPS results.")
            declare.return_value.assert_not_called()

    def test_draft_stays_when_switching_gameweek_and_reset_clears_it(self):
        # Exercise the browser component's string-return contract through the real page.
        def fake_editor(**args):
            return st.text_area("Test editor", value=args["initial"], key=args["key"])
        with (
            patch("services.fpl_service.fetch_bootstrap_static", return_value=self.bootstrap),
            patch("services.slammers_fpl.load_slammers", return_value=self.scores),
            patch("streamlit.components.v1.declare_component", return_value=fake_editor),
        ):
            app = AppTest.from_file(self.path)
            # Set the mode on the first render via the selector, with an LPS result available.
            standings = {1: {}}
            replay = replay_lps(standings, 2, lambda *_: self.fail("No scheduled eliminations"))
            with patch("services.lps_fpl.cached_replay", return_value=(standings, replay)):
                app.run()
            app.selectbox[1].select(AnnouncementType.SLAMMERS.value).run()
            default = app.text_area[0].value
            app.text_area[0].set_value("My edit & 🎊").run()
            app.selectbox[0].select(1).run()
            self.assertNotEqual(app.text_area[0].value, "My edit & 🎊")
            app.selectbox[0].select(2).run()
            self.assertEqual(app.text_area[0].value, "My edit & 🎊")
            app.text_area[0].set_value(default).run()
            self.assertNotIn((2, AnnouncementType.SLAMMERS.value), app.session_state["announcement_drafts"])
