"""Local FSRS state for cards whose lecture evidence has been verified."""

import json
from datetime import datetime
from uuid import NAMESPACE_URL, uuid4, uuid5

from fsrs import Card, Rating, Scheduler

SCHEDULER = Scheduler(enable_fuzzing=False)


def initialize(db):
    db.execute("""
        CREATE TABLE IF NOT EXISTS practice_cards (
            lecture_id TEXT NOT NULL REFERENCES lectures(id) ON DELETE CASCADE,
            card_id TEXT NOT NULL,
            token TEXT NOT NULL,
            due TEXT,
            fsrs_card TEXT,
            ratings INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (lecture_id, card_id)
        )
    """)


def _token(lecture_id, card_id, state):
    # Approved cards from older libraries are due without a database migration per card.
    return state["token"] if state else uuid5(NAMESPACE_URL, f"openstudy:practice:{lecture_id}/{card_id}").hex


def card_changed(db, lecture_id, card_id, *, edited):
    if edited:
        db.execute("DELETE FROM practice_cards WHERE lecture_id = ? AND card_id = ?", (lecture_id, card_id))
    db.execute("""
        INSERT INTO practice_cards (lecture_id, card_id, token) VALUES (?, ?, ?)
        ON CONFLICT (lecture_id, card_id) DO UPDATE SET token = excluded.token
    """, (lecture_id, card_id, uuid4().hex))


def queue(db, now, *, current_token=None):
    states = {
        (row["lecture_id"], row["card_id"]): row
        for row in db.execute("""
            SELECT practice_cards.lecture_id, card_id, token, due, ratings FROM practice_cards
            JOIN lectures ON lectures.id = practice_cards.lecture_id
            WHERE lectures.status = 'ready' AND lectures.verified_count > 0
        """)
    }
    lectures = db.execute("""
        SELECT id, title, details FROM lectures WHERE status = 'ready' AND verified_count > 0
        ORDER BY created, id
    """)
    eligible = scheduled = ratings = due = 0
    current_card_due = False
    earliest_due = next_due = None
    candidate = None
    for lecture in lectures:
        details = json.loads(lecture["details"])
        for card in details["cards"]:
            if not card["verified"]:
                continue
            eligible += 1
            state = states.get((lecture["id"], card["id"]))
            if state and state["due"]:
                scheduled += 1
                ratings += state["ratings"]
                card_due = datetime.fromisoformat(state["due"])
                if card_due > now:
                    if next_due is None or card_due < next_due:
                        next_due = card_due
                    continue
                if earliest_due is None or card_due < earliest_due:
                    earliest_due = card_due
                    candidate = (lecture, details, card, state)
            elif candidate is None:
                candidate = (lecture, details, card, state)
            due += 1
            if current_token and not current_card_due:
                current_card_due = current_token == _token(lecture["id"], card["id"], state)
    result = {
        "due": due,
        "eligible": eligible,
        "scheduled": scheduled,
        "ratings": ratings,
        "nextDue": next_due.isoformat() if next_due else None,
        "card": _public_card(*candidate) if candidate else None,
    }
    if current_token is not None:
        result["currentCardDue"] = current_card_due
    return result


def _public_card(lecture, details, card, state):
    return {
        "lectureId": lecture["id"],
        "lectureTitle": lecture["title"],
        **{key: card[key] for key in ("id", "front", "back", "source")},
        "quote": card.get("quote") or next(
            (segment["text"] for segment in details["segments"] if segment["id"] == card["source"]), "",
        ),
        "token": _token(lecture["id"], card["id"], state),
    }


def rate(db, lecture_id, card_id, rating, token, now):
    row = db.execute("""
        SELECT details FROM lectures WHERE id = ? AND status = 'ready' AND verified_count > 0
    """, (lecture_id,)).fetchone()
    if row is None or not any(
        card["id"] == card_id and card["verified"] for card in json.loads(row["details"])["cards"]
    ):
        return None
    state = db.execute("""
        SELECT token, due, fsrs_card FROM practice_cards WHERE lecture_id = ? AND card_id = ?
    """, (lecture_id, card_id)).fetchone()
    if token != _token(lecture_id, card_id, state):
        return None
    if state and state["due"] and datetime.fromisoformat(state["due"]) > now:
        return None

    current = Card.from_json(state["fsrs_card"]) if state and state["fsrs_card"] else Card(due=now)
    updated, _ = SCHEDULER.review_card(current, Rating(rating), now)
    due = updated.due.isoformat()
    db.execute("""
        INSERT INTO practice_cards (lecture_id, card_id, token, due, fsrs_card, ratings)
        VALUES (?, ?, ?, ?, ?, 1)
        ON CONFLICT (lecture_id, card_id) DO UPDATE SET token = excluded.token, due = excluded.due,
            fsrs_card = excluded.fsrs_card, ratings = practice_cards.ratings + 1
    """, (lecture_id, card_id, uuid4().hex, due, updated.to_json()))
    return due
