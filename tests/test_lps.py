import unittest
from unittest.mock import patch

from services.fpl_service import _fetch_league_standings_pages, fetch_all_league_standings
from services.lps import LPS_STARTERS, LpsReplayError, LpsScore, _select_eliminations, replay_lps
from services.lps_fpl import latest_checked_lps_gw, load_lps_replay
from services.winners_ledger import _lps_entries


def entry_ids(scores):
    return [score.entry_id for score in scores]


class EliminationTests(unittest.TestCase):
    def test_normal_elimination(self):
        scores = [
            LpsScore(1, 40, 0, 100),
            LpsScore(2, 32, 0, 200),
            LpsScore(3, 50, 4, 90),
        ]
        self.assertEqual(entry_ids(_select_eliminations(scores, 1, 3)), [2])

    def test_all_tied_managers_fit(self):
        scores = [
            LpsScore(1, 40, 0, 100),
            LpsScore(2, 40, 0, 100),
            LpsScore(3, 41, 0, 100),
        ]
        self.assertEqual(set(entry_ids(_select_eliminations(scores, 2, 3))), {1, 2})

    def test_cumulative_points_resolve_tie_before_transfer_hits(self):
        scores = [LpsScore(1, 44, 4, 120), LpsScore(2, 40, 0, 105)]
        with patch("services.lps.random.Random") as random_source:
            self.assertEqual(entry_ids(_select_eliminations(scores, 1, 3)), [2])
        random_source.assert_not_called()

    def test_transfer_hits_resolve_tie_when_totals_match(self):
        scores = [LpsScore(1, 40, 0, 100), LpsScore(2, 44, 4, 100)]
        with patch("services.lps.random.Random") as random_source:
            self.assertEqual(entry_ids(_select_eliminations(scores, 1, 3)), [2])
        random_source.assert_not_called()

    def test_unavailable_goals_block_a_cutoff_tie(self):
        scores = [LpsScore(1, 40, 0, 100), LpsScore(2, 40, 0, 100)]
        with patch("services.lps.random.Random") as random_source:
            with self.assertRaisesRegex(LpsReplayError, "GW3.*requires verified goals scored"):
                _select_eliminations(scores, 1, 3)
        random_source.assert_not_called()

    def test_goals_scored_then_goals_conceded(self):
        fewer_goals = LpsScore(1, 40, 0, 100, goals_scored=1)
        more_conceded = LpsScore(2, 40, 0, 100, goals_scored=2, goals_conceded=5)
        fewer_conceded = LpsScore(3, 40, 0, 100, goals_scored=2, goals_conceded=4)
        with patch("services.lps.random.Random") as random_source:
            self.assertEqual(entry_ids(_select_eliminations([fewer_conceded, fewer_goals], 1, 3)), [1])
            self.assertEqual(entry_ids(_select_eliminations([fewer_conceded, more_conceded], 1, 3)), [2])
            with self.assertRaisesRegex(LpsReplayError, "requires verified goals conceded"):
                _select_eliminations([fewer_goals, LpsScore(4, 40, 0, 100, goals_scored=1)], 1, 3)
        random_source.assert_not_called()

    def test_coin_toss_applies_only_to_fully_tied_entries(self):
        scores = [
            LpsScore(1, 39, 0, 120),
            LpsScore(2, 40, 0, 100, 2, 1),
            LpsScore(3, 40, 0, 100, 2, 1),
            LpsScore(4, 40, 0, 100, 3, 5),
        ]
        result = entry_ids(_select_eliminations(scores, 2, 9))
        self.assertEqual(result[0], 1)
        self.assertIn(result[1], {2, 3})
        self.assertEqual(result, entry_ids(_select_eliminations(scores[::-1], 2, 9)))

    def test_audited_cutoff_ties(self):
        cases = [
            (8, LpsScore(7980820, 29, 0, 447), LpsScore(1394372, 29, 0, 506), 7980820),
            (9, LpsScore(2499622, 45, 8, 561), LpsScore(710748, 37, 0, 521), 710748),
            (11, LpsScore(1715447, 24, 0, 569), LpsScore(7118956, 24, 0, 608), 1715447),
        ]
        for gw, first, second, expected in cases:
            with self.subTest(gw=gw):
                self.assertEqual(entry_ids(_select_eliminations([first, second], 1, gw)), [expected])

    def test_replay_excludes_previously_eliminated_entries_and_tracks_counts(self):
        def score_for(entry_id, gw):
            if gw > 3:
                self.assertNotIn(entry_id, {1, 2})
            return LpsScore(entry_id, entry_id, 0, entry_id * gw)

        replay = replay_lps(range(1, 6), 4, score_for)
        self.assertEqual([entry_ids(eliminated) for eliminated in replay.eliminations.values()], [[], [], [1, 2], [3, 4]])
        self.assertEqual(replay.survivors, {5})


class FplReplayTests(unittest.TestCase):
    def setUp(self):
        self.standings = [{"entry": entry, "rank": entry, "total": 500 - entry} for entry in range(1, 5)]
        self.histories = {
            1: {"current": [{"event": 3, "points": 0, "event_transfers_cost": 0, "total_points": 70}]},
            2: {"current": [{"event": 3, "points": 30, "event_transfers_cost": 0, "total_points": 140}]},
            3: {"current": [{"event": 3, "points": 30, "event_transfers_cost": 0, "total_points": 125}]},
            4: {"current": [{"event": 3, "points": 40, "event_transfers_cost": 0, "total_points": 110}]},
        }

    def load(self):
        with (
            patch("services.lps_fpl.fetch_all_league_standings", return_value=self.standings),
            patch("services.lps_fpl.fetch_entry_history", side_effect=self.histories.__getitem__),
        ):
            return load_lps_replay(1, 3)[1]

    def test_historical_result_ignores_later_standings_and_accepts_real_zero(self):
        first = self.load()
        for row in self.standings:
            row["rank"] = 5 - row["rank"]
            row["total"] = 1000 - row["total"]
        self.assertEqual(first, self.load())
        self.assertEqual(entry_ids(first.eliminations[3]), [1, 3])
        self.assertEqual(first.eliminations[3][0].net_points, 0)

    def test_missing_or_incomplete_scores_reject_the_round(self):
        for payload in ({}, {"current": []}, {"current": [{"event": 3, "points": 0}]}):
            with self.subTest(payload=payload):
                self.histories[1] = payload
                with self.assertRaisesRegex(LpsReplayError, "entry 1 in GW3"):
                    self.load()

    def test_incomplete_standings_reject_the_replay(self):
        with patch("services.lps_fpl.fetch_all_league_standings", side_effect=ValueError):
            with self.assertRaisesRegex(LpsReplayError, "standings.*incomplete"):
                load_lps_replay(1, 3)

    def test_failed_standings_page_keeps_existing_fallback_but_lps_rejects_it(self):
        first_page = {"standings": {"results": self.standings, "has_next": True}}
        with patch("services.fpl_service.safe_request", side_effect=[first_page, {}]):
            partial = _fetch_league_standings_pages.__wrapped__(1)
        with patch("services.fpl_service._fetch_league_standings_pages", return_value=partial):
            self.assertEqual(fetch_all_league_standings(1), self.standings)
            with self.assertRaisesRegex(LpsReplayError, "standings.*incomplete"):
                load_lps_replay(1, 3)

    def test_only_consecutive_finished_and_checked_rounds_are_eligible(self):
        bootstrap = {"events": [
            {"id": 1, "finished": True, "data_checked": True},
            {"id": 2, "finished": True, "data_checked": False},
            {"id": 3, "finished": True, "data_checked": True},
        ]}
        self.assertEqual(latest_checked_lps_gw(bootstrap), 1)

    def test_final_ledger_podium_uses_the_shared_replay(self):
        standings = [{"entry": entry, "player_name": str(entry)} for entry in range(1, LPS_STARTERS + 1)]
        bootstrap = {"events": [
            {"id": gw, "finished": True, "data_checked": True} for gw in range(1, 39)
        ]}

        def history(entry):
            return {"current": [
                {"event": gw, "points": entry, "event_transfers_cost": 0, "total_points": gw * entry}
                for gw in range(1, 39)
            ]}

        with (
            patch("services.winners_ledger.fetch_bootstrap_static", return_value=bootstrap),
            patch("services.lps_fpl.fetch_all_league_standings", return_value=standings),
            patch("services.lps_fpl.fetch_entry_history", side_effect=history),
        ):
            _, replay = load_lps_replay(1, 38)
            podium = _lps_entries(1)

        self.assertEqual([int(row["manager"]) for row in podium], [
            replay.eliminations[37][0].entry_id,
            replay.eliminations[38][0].entry_id,
            next(iter(replay.survivors)),
        ])
        self.assertEqual(sum(len(out) for out in replay.eliminations.values()), LPS_STARTERS - 1)
