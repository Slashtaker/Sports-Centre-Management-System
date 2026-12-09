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
        with tempfile.TemporaryDirectory() as directory:
            store = SportsCentreStore(Path(directory) / "data.json")
            store.data = data
            tab = object.__new__(RankingTab)
            tab.store = store

            tab.recalculate_rankings()
            first_result = [player["rating"] for player in store.data["players"]]
            tab.recalculate_rankings()
            second_result = [player["rating"] for player in store.data["players"]]

        self.assertEqual(first_result, second_result)
        self.assertGreater(first_result[0], 1000)
        self.assertLess(first_result[1], 1000)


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
        with tempfile.TemporaryDirectory() as directory:
            store = SportsCentreStore(Path(directory) / "data.json")
            store.data = {
                "next_id": 2,
                "members": [],
                "players": [
                    {"id": 1, "name": "A", "sport": "Badminton"},
                    {"id": 2, "name": "B", "sport": "Tennis"},
                ],
            }

            self.assertEqual(store.player_choices("Badminton"), ["1 - A (Badminton)"])
            self.assertEqual(len(store.player_choices()), 2)

    def test_store_data_is_a_detached_snapshot(self):
        with tempfile.TemporaryDirectory() as directory:
            store = SportsCentreStore(Path(directory) / "data.json")
            store.data = {"next_id": 1, "members": [{"id": 1, "name": "A"}]}

            snapshot = store.data
            snapshot["members"][0]["name"] = "Changed outside the store"
            snapshot["members"].append({"id": 2, "name": "B"})

            self.assertEqual(store.data["members"], [{"id": 1, "name": "A"}])

    def test_store_controls_member_and_booking_mutations(self):
        with tempfile.TemporaryDirectory() as directory:
            store = SportsCentreStore(Path(directory) / "data.json")
            store.data = {
                "next_id": 4,
                "members": [{"id": 1, "name": "A", "expires": "-"}],
                "players": [{"id": 2, "name": "A", "sport": "Tennis", "member": 1}],
                "bookings": [],
                "payments": [],
            }

            booking_id = store.create_booking("B1", store.today, 9, 1, 0, 20.0)
            booking_copy = store.get_booking(booking_id)
            assert booking_copy is not None
            booking_copy["paid"] = 1000.0
            saved_booking = store.get_booking(booking_id)
            assert saved_booking is not None
            self.assertEqual(saved_booking["paid"], 20.0)
            self.assertTrue(store.cancel_booking(booking_id))
            self.assertEqual([payment["amount"] for payment in store.data["payments"]], [20.0, -20.0])

            self.assertTrue(store.delete_member(1))
            self.assertEqual(store.data["players"][0]["member"], 0)

    def test_retail_sale_validates_all_stock_before_updating_anything(self):
        with tempfile.TemporaryDirectory() as directory:
            store = SportsCentreStore(Path(directory) / "data.json")
            store.data = {
                "next_id": 1,
                "members": [],
                "products": [
                    {"id": 1, "name": "Water", "price": 2.0, "stock": 2},
                    {"id": 2, "name": "Towel", "price": 18.0, "stock": 0},
                ],
                "payments": [],
            }

            with self.assertRaises(ValueError):
                store.complete_retail_sale([(1, 1), (2, 1)], "Test sale")

            data = store.data
            self.assertEqual(data["products"][0]["stock"], 2)
            self.assertEqual(data["payments"], [])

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
        tab._CoachingTab__selected_id = "S001"
        tab._CoachingTab__sessions = [session]
        tab.ask_yes_no = lambda title, message: True

        with patch("coaching.save_sessions", return_value=False):
            tab.delete_session()

        self.assertEqual([item.get_session_id() for item in tab.sessions], ["S001"])

    def test_checkout_rechecks_stock_before_charging(self):
        warnings = []
        tab = cast(Any, object.__new__(FinanceTab))
        tab._FinanceTab__cart = [(1, 2)]
        tab.method_box = SimpleNamespace(get=lambda: "Cash")
        tab.customer_box = SimpleNamespace(get=lambda: "0 - Walk-in guest")

        def fail_sale(_cart, _reference):
            raise ValueError("Not enough Water in stock.")

        tab.store = SimpleNamespace(
            member_name=lambda _member_id: "Walk-in guest",
            complete_retail_sale=fail_sale,
        )
        tab.show_warning = warnings.append

        tab.checkout()

        self.assertEqual(len(warnings), 1)
        self.assertIn("Not enough Water", warnings[0])


if __name__ == "__main__":
    unittest.main()
