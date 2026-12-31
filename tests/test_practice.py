import json
import sqlite3
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from threading import Barrier
from unittest.mock import patch

from app import create_app

MUTATION = {"X-OpenStudy": "1"}
START = datetime(2026, 1, 1, 12, tzinfo=timezone.utc)


class PracticeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.config = {"TESTING": True, "DATA_DIRECTORY": Path(temp.name), "DEMO_DIRECTORY": None}
        self.app = create_app(self.config)
        self.client = self.app.test_client()
        clock = self.enterContext(patch("app.datetime", wraps=datetime))
        self.now = clock.now
        self.now.return_value = START

    def add(self, text="A polymer is a molecule made of repeating units."):
        response = self.client.post("/api/lectures", data={"text": text}, headers=MUTATION)
        self.assertEqual(response.status_code, 201)
        lecture = self.client.get(f"/api/lectures/{response.json['id']}").json
        return lecture, f"/api/lectures/{lecture['id']}/cards/{lecture['cards'][0]['id']}"

    def card_update(self, path, **updates):
        response = self.client.patch(path, json=updates, headers=MUTATION)
        self.assertEqual(response.status_code, 200, response.json)

    def queue(self, token=None):
        headers = {} if token is None else {"X-Practice-Card": token}
        response = self.client.get("/api/reviews", headers=headers)
        self.assertEqual(response.status_code, 200)
        return response.json

    def rate(self, path, token, rating=3):
        return self.client.post(f"{path}/review", json={"token": token, "rating": rating}, headers=MUTATION)

    def test_source_verification_and_legacy_cards_are_due(self):
        lecture, _ = self.add()
        self.assertEqual(self.queue(), {
            "due": 0, "eligible": 0, "scheduled": 0, "ratings": 0, "nextDue": None, "card": None,
        })
        card = lecture["cards"][0]
        card["verified"] = True
        with closing(sqlite3.connect(self.config["DATA_DIRECTORY"] / "library.sqlite3")) as db, db:
            db.execute("UPDATE lectures SET details = ?, verified_count = 1 WHERE id = ?", (
                json.dumps({key: lecture[key] for key in ("segments", "notes", "cards")}), lecture["id"],
            ))
        self.client = create_app(self.config).test_client()
        result = self.queue()
        self.assertEqual(result["due"], 1)
        self.assertEqual(result["eligible"], 1)
        self.assertEqual(result["card"], {
            "lectureId": lecture["id"], "lectureTitle": lecture["title"],
            "id": card["id"], "front": card["front"], "back": card["back"], "source": card["source"],
            "quote": lecture["segments"][0]["text"], "token": self.queue()["card"]["token"],
        })

    def test_schedule_survives_restart_and_due_reviews_precede_new_cards(self):
        first, path = self.add()
        self.card_update(path, verified=True)
        token = self.queue()["card"]["token"]
        response = self.rate(path, token)
        self.assertEqual(response.status_code, 200, response.json)
        due = START + timedelta(minutes=10)
        self.assertEqual(response.json, {
            "due": 0, "eligible": 1, "scheduled": 1, "ratings": 1, "nextDue": due.isoformat(),
            "card": None, "ratedDue": due.isoformat(),
        })
        self.assertEqual(self.rate(path, token).status_code, 409)

        self.client = create_app(self.config).test_client()
        self.assertEqual(self.queue()["nextDue"], due.isoformat())
        second, second_path = self.add("An enzyme is a biological catalyst.")
        self.card_update(second_path, verified=True)
        self.assertEqual(self.queue()["card"]["lectureId"], second["id"])
        self.now.return_value = due
        queue = self.queue()
        self.assertEqual(queue["due"], 2)
        self.assertEqual(queue["card"]["lectureId"], first["id"])
        self.assertNotEqual(queue["card"]["token"], token)
        later = self.rate(path, queue["card"]["token"])
        self.assertEqual(later.status_code, 200, later.json)
        self.assertEqual(later.json["ratings"], 2)
        self.assertGreater(datetime.fromisoformat(later.json["ratedDue"]), due + timedelta(days=1))

    def test_current_card_status_tracks_due_revision_independently_of_queue_order(self):
        first, first_path = self.add()
        self.card_update(first_path, verified=True)
        self.rate(first_path, self.queue()["card"]["token"])
        second, second_path = self.add("An enzyme is a biological catalyst.")
        self.card_update(second_path, verified=True)
        current = self.queue()["card"]["token"]
        self.assertEqual(self.queue("malformed"), self.queue())

        self.now.return_value = START + timedelta(minutes=10)
        queue = self.queue(current)
        self.assertEqual(queue["due"], 2)
        self.assertEqual(queue["card"]["lectureId"], first["id"])
        self.assertIs(queue["currentCardDue"], True)

        self.card_update(second_path, verified=False)
        self.assertIs(self.queue(current)["currentCardDue"], False)
        self.card_update(second_path, verified=True)
        self.assertIs(self.queue(current)["currentCardDue"], False)
        self.rate(first_path, queue["card"]["token"])

        current = self.queue()["card"]["token"]
        self.card_update(second_path, front="What is an enzyme?", back="A biological catalyst.")
        self.assertIs(self.queue(current)["currentCardDue"], False)
        self.card_update(second_path, verified=True)
        current = self.queue()["card"]["token"]
        self.assertEqual(self.rate(second_path, current).status_code, 200)
        self.assertIs(self.queue(current)["currentCardDue"], False)
        self.now.return_value += timedelta(minutes=10)
        current = self.queue()["card"]["token"]
        self.assertEqual(self.client.delete(f"/api/lectures/{second['id']}", headers=MUTATION).status_code, 200)
        self.assertIs(self.queue(current)["currentCardDue"], False)

    def test_verification_pauses_schedule_and_edit_resets_it(self):
        lecture, path = self.add()
        self.card_update(path, verified=True)
        token = self.queue()["card"]["token"]
        self.rate(path, token, rating=1)
        self.now.return_value = START + timedelta(minutes=1)
        latest = self.queue()["card"]["token"]
        self.card_update(path, verified=False)
        self.assertEqual(self.queue()["eligible"], 0)
        self.assertEqual(self.rate(path, latest).status_code, 409)
        self.card_update(path, verified=True)
        queue = self.queue()
        self.assertEqual((queue["due"], queue["scheduled"], queue["ratings"]), (1, 1, 1))
        self.assertEqual(self.rate(path, latest).status_code, 409)

        self.card_update(path, front="What is a polymer?", back="A molecule made of repeating units.")
        self.card_update(path, verified=True)
        queue = self.queue()
        self.assertEqual((queue["due"], queue["scheduled"], queue["ratings"]), (1, 0, 0))
        self.assertEqual(queue["card"]["front"], "What is a polymer?")
        edit_token = queue["card"]["token"]
        self.assertEqual(self.client.delete(f"/api/lectures/{lecture['id']}", headers=MUTATION).status_code, 200)
        self.assertEqual(self.rate(path, edit_token).status_code, 409)
        with closing(sqlite3.connect(self.config["DATA_DIRECTORY"] / "library.sqlite3")) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM practice_cards").fetchone()[0], 0)

    def test_invalid_review_and_rating_before_due(self):
        _, path = self.add()
        self.card_update(path, verified=True)
        token = self.queue()["card"]["token"]
        for value in (0, 5, True, 3.0, "3", None):
            with self.subTest(rating=value):
                self.assertEqual(self.rate(path, token, rating=value).status_code, 400)
        self.assertEqual(self.rate(path, "different").status_code, 409)
        self.assertEqual(self.rate(path, token).status_code, 200)
        with closing(sqlite3.connect(self.config["DATA_DIRECTORY"] / "library.sqlite3")) as db:
            current = db.execute("SELECT token FROM practice_cards").fetchone()[0]
        self.assertIs(self.queue(current)["currentCardDue"], False)
        self.assertEqual(self.rate(path, current).status_code, 409)
        self.assertEqual(self.client.post(f"{path}/review", json={"rating": 3, "token": current}).status_code, 403)
        self.assertEqual(self.queue()["ratings"], 1)

    def test_concurrent_rating_commits_once(self):
        _, path = self.add()
        self.card_update(path, verified=True)
        token = self.queue()["card"]["token"]
        ready = Barrier(2, timeout=5)

        def submit(_):
            client = self.app.test_client()
            ready.wait()
            return client.post(f"{path}/review", json={"rating": 3, "token": token}, headers=MUTATION).status_code

        with ThreadPoolExecutor(max_workers=2) as workers:
            self.assertEqual(sorted(workers.map(submit, range(2))), [200, 409])
        self.assertEqual(self.queue()["ratings"], 1)
