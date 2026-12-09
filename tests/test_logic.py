import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast
from unittest.mock import patch

from Finance import FinanceTab
from PlayerRanking import RankingTab
from Utils import COACHING_FILE, DATA_FILE, REPORT_DIR, SPORTS, set_choices
from coaching import CoachingTab, make_session
from main import SportsCentreStore


class RankingLogicTests(unittest.TestCase):
    def test_refresh_replays_matches_from_a_stable_starting_rating(self):
        players = [
            {"id": 1, "name": "Player One", "sport": "Badminton", "rating": 1000},
            {"id": 2, "name": "Player Two", "sport": "Badminton", "rating": 1000},
        ]
        data = {
            "players": players,
            "matches": [
                {"id": 3, "sport": "Badminton", "date": "2026-01-01",
                 "p1": 1, "p2": 2, "s1": 21, "s2": 10}
            ],
            "rankings": {sport: [] for sport in SPORTS},
            "base_rankings": {sport: [] for sport in SPORTS},
        }
        store = SimpleNamespace(
            data=data,
            find_player=lambda player_id: next(
                (player for player in players if player["id"] == player_id), None
            ),
        )
        tab = object.__new__(RankingTab)
        tab.store = store

        tab.recalculate_rankings()
        first_result = [player["rating"] for player in players]
        tab.recalculate_rankings()
        second_result = [player["rating"] for player in players]

        self.assertEqual(first_result, second_result)
        self.assertGreater(players[0]["rating"], 1000)
        self.assertLess(players[1]["rating"], 1000)


class UserInputLogicTests(unittest.TestCase):
    def test_invalid_json_root_falls_back_to_demo_data(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "data.json"
            path.write_text(json.dumps(["not", "an", "object"]), encoding="utf-8")
            store = SportsCentreStore(path)

            self.assertIsInstance(store.load(), dict)
            self.assertIn("members", store.load())

    def test_demo_data_has_linked_records_for_each_sport(self):
        data = SportsCentreStore("unused.json").make_demo_data()
        players = {player["id"]: player for player in data["players"]}
        court_ids = {"B1", "B2", "B3", "T1", "T2"}

        self.assertGreaterEqual(len(data["members"]), 10)
        self.assertGreaterEqual(len(data["products"]), 5)
        self.assertEqual({player["sport"] for player in data["players"]}, set(SPORTS))
        self.assertTrue(all(booking["court"] in court_ids for booking in data["bookings"]))
        record_ids = [record["id"] for key in ("members", "bookings", "players", "matches")
                      for record in data[key]]
        self.assertEqual(len(record_ids), len(set(record_ids)))
        self.assertEqual(data["next_id"], max(record_ids))

        for match in data["matches"]:
            self.assertEqual(players[match["p1"]]["sport"], match["sport"])
            self.assertEqual(players[match["p2"]]["sport"], match["sport"])

        payments = {
            payment["reference"]: payment
            for payment in data["payments"]
            if payment["category"] == "Court Rental"
        }
        for booking in data["bookings"]:
            payment = payments[f"Booking #{booking['id']}"]
            self.assertEqual(payment["amount"], booking["paid"])
            self.assertEqual(payment["date"], booking["date"])

    def test_player_choices_can_be_limited_to_a_sport(self):
        store = cast(Any, object.__new__(SportsCentreStore))
        store._SportsCentreStore__data = {
            "players": [
                {"id": 1, "name": "A", "sport": "Badminton"},
                {"id": 2, "name": "B", "sport": "Tennis"},
            ]
        }

        self.assertEqual(store.player_choices("Badminton"), ["1 - A (Badminton)"])
        self.assertEqual(len(store.player_choices()), 2)

    def test_coaching_rejects_non_finite_hours(self):
        for hours in (float("nan"), float("inf"), float("-inf")):
            with self.subTest(hours=hours), self.assertRaises(ValueError):
                make_session("Private", "S001", "Coach", "Swimming",
                             "10-JAN-2026", hours, 1)

    def test_empty_dropdown_choices_clear_stale_selection(self):
        class ChoiceBox:
            def __init__(self):
                self.values = ["old"]
                self.value = "old"

            def __setitem__(self, key, value):
                if key == "values":
                    self.values = value

            def get(self):
                return self.value

            def set(self, value):
                self.value = value

        box = ChoiceBox()
        set_choices(box, [])
        self.assertEqual(box.value, "")

    def test_data_files_are_anchored_to_the_application_directory(self):
        app_dir = Path(__file__).resolve().parents[1]
        self.assertEqual(DATA_FILE, app_dir / "sports_centre_data.json")
        self.assertEqual(COACHING_FILE, app_dir / "coaching_data.txt")
        self.assertEqual(REPORT_DIR, app_dir)

    def test_failed_coaching_save_does_not_delete_session_in_memory(self):
        session = make_session("Private", "S001", "Coach", "Swimming",
                               "10-JAN-2026", 1, 1)
        tab = cast(Any, object.__new__(CoachingTab))
        tab.selected_id = "S001"
        tab.sessions = [session]
        tab.ask_yes_no = lambda title, message: True

        with patch("coaching.save_sessions", return_value=False):
            tab.delete_session()

        self.assertEqual(tab.sessions, [session])

    def test_checkout_rechecks_stock_before_charging(self):
        product = {"id": 1, "name": "Water", "price": 2.0, "stock": 1}
        warnings = []
        tab = cast(Any, object.__new__(FinanceTab))
        tab._FinanceTab__cart = [(1, 2)]
        tab.products = [product]
        tab.method_box = SimpleNamespace(get=lambda: "Cash")
        tab.customer_box = SimpleNamespace(get=lambda: "0 - Walk-in guest")
        tab.store = SimpleNamespace(
            member_name=lambda _member_id: "Walk-in guest",
            add_payment=lambda *_args: self.fail("An invalid checkout must not charge"),
        )
        tab.show_warning = warnings.append

        tab.checkout()

        self.assertEqual(product["stock"], 1)
        self.assertEqual(len(warnings), 1)


if __name__ == "__main__":
    unittest.main()
