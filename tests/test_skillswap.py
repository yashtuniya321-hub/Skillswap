"""Comprehensive automated tests for SkillSwap business rules and HTTP API."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT_DIR))

import app  # noqa: E402
import db  # noqa: E402


class SkillSwapDomainTests(unittest.TestCase):
    """Tests all booking, wallet, cancellation, completion, rating, and filter rules."""

    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp_dir.name, "test.db")
        self.fixed_now = datetime(2026, 12, 14, 10, 0, 0, tzinfo=timezone.utc)
        db.init_db(self.db_path, seed=False)
        self.conn = db.get_connection(self.db_path)
        db.seed_demo_data(self.conn, ref_now=self.fixed_now)

    def tearDown(self) -> None:
        self.conn.close()
        self.tmp_dir.cleanup()

    def _member_id(self, name: str) -> int:
        row = self.conn.execute("SELECT id FROM members WHERE name = ?", (name,)).fetchone()
        return int(row["id"])

    def _offer_by_title(self, title: str) -> dict:
        offers = db.list_offers(self.conn, ref_now=self.fixed_now)
        for o in offers:
            if o["title"] == title:
                return o
        raise AssertionError(f"Offer {title} not found")

    def test_seed_requirements_and_ledger_consistency(self) -> None:
        offers = db.list_offers(self.conn, ref_now=self.fixed_now)
        self.assertGreaterEqual(len(offers), 12)

        required = {
            "Python fundamentals": (60, 3),
            "Design in Figma": (30, 2),
            "Speak with confidence": (30, 2),
            "Java programming": (60, 4),
        }
        for title, (dur, cost) in required.items():
            o = self._offer_by_title(title)
            self.assertEqual(o["duration_minutes"], dur)
            self.assertEqual(o["credit_cost"], cost)

        fully_booked = self._offer_by_title("SQL & Data Modeling")
        self.assertTrue(fully_booked["is_fully_booked"])
        self.assertEqual(fully_booked["available_slot_count"], 0)

        # Every seeded booking must have a matching booking_debit
        bookings = self.conn.execute("SELECT id, learner_id, credit_cost FROM bookings").fetchall()
        self.assertGreaterEqual(len(bookings), 3)
        for b in bookings:
            debit = self.conn.execute(
                "SELECT amount FROM ledger_entries WHERE booking_id = ? AND entry_type = 'booking_debit'",
                (b["id"],),
            ).fetchone()
            self.assertIsNotNone(debit)
            self.assertEqual(int(debit["amount"]), -int(b["credit_cost"]))

        # Verify every member's balance == 10 + SUM(ledger_entries)
        for m in db.list_members(self.conn):
            net = self.conn.execute(
                "SELECT COALESCE(SUM(amount), 0) FROM ledger_entries WHERE member_id = ?",
                (m["id"],),
            ).fetchone()[0]
            self.assertEqual(m["balance"], 10 + int(net))

    def test_five_booking_blocks_and_touching_slots(self) -> None:
        aarav_id = self._member_id("Aarav Sharma")
        liam_id = self._member_id("Liam O'Connor")
        maya_id = self._member_id("Maya Lin")

        # 1. Reject self-booking (Aarav mentors Java programming)
        java_offer = self._offer_by_title("Java programming")
        with self.assertRaises(db.DomainError) as ctx:
            db.book_session(
                self.conn,
                learner_id=aarav_id,
                offer_id=java_offer["id"],
                slot_id=java_offer["available_slots"][0]["id"],
                ref_now=self.fixed_now,
            )
        self.assertIn("own", ctx.exception.message.lower())

        # 2. Reject taken slot (SQL & Data Modeling slot is already booked)
        taken_slot_id = self.conn.execute(
            "SELECT s.id, s.offer_id FROM slots s JOIN offers o ON o.id = s.offer_id WHERE o.title = 'SQL & Data Modeling'"
        ).fetchone()
        with self.assertRaises(db.DomainError) as ctx:
            db.book_session(
                self.conn,
                learner_id=liam_id,
                offer_id=int(taken_slot_id["offer_id"]),
                slot_id=int(taken_slot_id["id"]),
                ref_now=self.fixed_now,
            )
        self.assertIn("already been booked", ctx.exception.message.lower())

        # 2b. Reject past slot
        past_slot_id = self.conn.execute(
            "SELECT s.id, s.offer_id FROM slots s JOIN offers o ON o.id = s.offer_id WHERE o.title = 'Typography & Layout' AND s.start_time < ?",
            (db.to_iso(self.fixed_now),),
        ).fetchone()
        # Make a fresh past unbooked slot to test past rejection directly
        cur = self.conn.execute(
            "INSERT INTO slots (offer_id, start_time, end_time, is_booked) VALUES (?, ?, ?, 0)",
            (
                int(past_slot_id["offer_id"]),
                db.to_iso(self.fixed_now - timedelta(minutes=30)),
                db.to_iso(self.fixed_now),
            ),
        )
        with self.assertRaises(db.DomainError) as ctx:
            db.book_session(
                self.conn,
                learner_id=liam_id,
                offer_id=int(past_slot_id["offer_id"]),
                slot_id=int(cur.lastrowid),
                ref_now=self.fixed_now,
            )
        self.assertIn("past", ctx.exception.message.lower())

        # 3. Reject insufficient credits (Aarav has 5 credits; book a 4-credit -> 1 left, then try 2-credit -> fail)
        # First test overlap and touching on Liam (10 credits)
        speak_offer = self._offer_by_title("Speak with confidence")
        figma_offer = self._offer_by_title("Design in Figma")
        # Create two touching slots and one overlapping slot on different offers
        s1_start = self.fixed_now + timedelta(days=2, hours=1)
        s1_id = int(
            self.conn.execute(
                "INSERT INTO slots (offer_id, start_time, end_time, is_booked) VALUES (?, ?, ?, 0)",
                (figma_offer["id"], db.to_iso(s1_start), db.to_iso(s1_start + timedelta(minutes=30))),
            ).lastrowid
        )
        s_overlap_id = int(
            self.conn.execute(
                "INSERT INTO slots (offer_id, start_time, end_time, is_booked) VALUES (?, ?, ?, 0)",
                (
                    java_offer["id"],
                    db.to_iso(s1_start + timedelta(minutes=15)),
                    db.to_iso(s1_start + timedelta(minutes=75)),
                ),
            ).lastrowid
        )
        s_touch_id = int(
            self.conn.execute(
                "INSERT INTO slots (offer_id, start_time, end_time, is_booked) VALUES (?, ?, ?, 0)",
                (
                    java_offer["id"],
                    db.to_iso(s1_start + timedelta(minutes=30)),
                    db.to_iso(s1_start + timedelta(minutes=90)),
                ),
            ).lastrowid
        )

        # Book s1 (Design in Figma, 2 credits) for Maya
        res1 = db.book_session(self.conn, learner_id=maya_id, offer_id=figma_offer["id"], slot_id=s1_id, ref_now=self.fixed_now)
        self.assertTrue(res1["booking_code"].startswith("SS-"))

        # 4. Reject overlapping active booking for Maya
        with self.assertRaises(db.DomainError) as ctx:
            db.book_session(
                self.conn, learner_id=maya_id, offer_id=java_offer["id"], slot_id=s_overlap_id, ref_now=self.fixed_now
            )
        self.assertIn("overlap", ctx.exception.message.lower())

        # Touching end/start time MUST succeed! (Maya has 6 - 2 = 4 credits, Java costs 4 -> 0 left)
        res2 = db.book_session(
            self.conn, learner_id=maya_id, offer_id=java_offer["id"], slot_id=s_touch_id, ref_now=self.fixed_now
        )
        self.assertEqual(res2["new_balance"], 0)

        # Maya now has 3 active bookings (seeded Java + Figma + touching Java) AND 0 credits.
        # 5a. Insufficient credits check on Liam vs Maya:
        git_offer = self._offer_by_title("Git & GitHub Workflows")  # 1 credit
        # Give Maya 1 more slot check: since she has 0 credits, insufficient credits triggers first (or 4th active)
        with self.assertRaises(db.DomainError) as ctx:
            db.book_session(
                self.conn,
                learner_id=maya_id,
                offer_id=git_offer["id"],
                slot_id=git_offer["available_slots"][0]["id"],
                ref_now=self.fixed_now,
            )
        self.assertIn("insufficient credits", ctx.exception.message.lower())

        # 5b. Fourth active booking check (Liam has 10 credits, books 3 cheap 1-2 credit offers, 4th must fail)
        css_offer = self._offer_by_title("CSS Grid & Flexbox")
        prompt_offer = self._offer_by_title("Prompt Engineering Lab")
        writing_offer = self._offer_by_title("Academic Writing Clinic")
        db.book_session(self.conn, liam_id, git_offer["id"], git_offer["available_slots"][0]["id"], ref_now=self.fixed_now)
        db.book_session(self.conn, liam_id, css_offer["id"], css_offer["available_slots"][0]["id"], ref_now=self.fixed_now)
        db.book_session(self.conn, liam_id, prompt_offer["id"], prompt_offer["available_slots"][0]["id"], ref_now=self.fixed_now)
        with self.assertRaises(db.DomainError) as ctx:
            db.book_session(
                self.conn, liam_id, writing_offer["id"], writing_offer["available_slots"][0]["id"], ref_now=self.fixed_now
            )
        self.assertIn("3 active bookings", ctx.exception.message.lower())

    def test_marketplace_search_filters_and_sorting(self) -> None:
        # Search by title + category + level + sort cost_asc
        results = db.list_offers(
            self.conn, search="Python", category="Coding", level="Beginner", sort="cost_asc", ref_now=self.fixed_now
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["title"], "Python fundamentals")

        # Search by mentor name + category
        priya_design = db.list_offers(
            self.conn, search="Priya", category="Design", sort="cost_asc", ref_now=self.fixed_now
        )
        self.assertEqual(len(priya_design), 3)
        costs = [o["credit_cost"] for o in priya_design]
        self.assertEqual(costs, sorted(costs))

    def test_cancellation_refunds_and_reopened_slots(self) -> None:
        aarav_id = self._member_id("Aarav Sharma")
        bookings = db.list_learner_bookings(self.conn, aarav_id)
        by_title = {b["skill_title"]: b for b in bookings}

        # 1. Late refund on 3-credit booking (< 2 hours): 3 // 2 == 1 credit
        py_booking = by_title["Python fundamentals"]
        late_res = db.cancel_booking(self.conn, py_booking["id"], aarav_id, ref_now=self.fixed_now)
        self.assertEqual(late_res["policy"], "late_half")
        self.assertEqual(late_res["refund_amount"], 1)
        self.assertTrue(late_res["slot_reopened"])

        # Verify slot is reopened in marketplace
        py_offer = self._offer_by_title("Python fundamentals")
        reopened_ids = [s["id"] for s in py_offer["available_slots"]]
        self.assertIn(py_booking["slot_id"], reopened_ids)

        # 2. Full refund at EXACTLY two hours before start
        figma_booking = by_title["Design in Figma"]
        exact_two_hours_before = db.parse_iso(figma_booking["start_time"]) - timedelta(hours=2)
        full_res = db.cancel_booking(self.conn, figma_booking["id"], aarav_id, ref_now=exact_two_hours_before)
        self.assertEqual(full_res["policy"], "full")
        self.assertEqual(full_res["refund_amount"], figma_booking["credit_cost"])

        # Duplicate cancellation rejected
        with self.assertRaises(db.DomainError):
            db.cancel_booking(self.conn, figma_booking["id"], aarav_id, ref_now=exact_two_hours_before)

    def test_completion_earnings_and_ratings(self) -> None:
        aarav_id = self._member_id("Aarav Sharma")
        maya_id = self._member_id("Maya Lin")

        mentor_bookings = db.list_mentor_bookings(self.conn, aarav_id)
        started = [b for b in mentor_bookings if b["skill_title"] == "Java programming" and b["status"] == "Booked"][0]

        # Block completion before start time
        before_start = db.parse_iso(started["start_time"]) - timedelta(minutes=5)
        with self.assertRaises(db.DomainError):
            db.complete_booking(self.conn, started["id"], aarav_id, ref_now=before_start)

        # Block non-mentor from completing
        with self.assertRaises(db.DomainError):
            db.complete_booking(self.conn, started["id"], maya_id, ref_now=self.fixed_now)

        # Block rating before completion
        with self.assertRaises(db.DomainError):
            db.rate_booking(self.conn, started["id"], maya_id, 5, ref_now=self.fixed_now)

        # Complete once start time arrived
        balance_before = db.get_member_balance(self.conn, aarav_id)
        comp_res = db.complete_booking(self.conn, started["id"], aarav_id, ref_now=self.fixed_now)
        self.assertEqual(comp_res["earned_credits"], 4)
        self.assertEqual(comp_res["new_balance"], balance_before + 4)

        # Reject duplicate completion
        with self.assertRaises(db.DomainError):
            db.complete_booking(self.conn, started["id"], aarav_id, ref_now=self.fixed_now)

        # Rate 1-5 once
        rate_res = db.rate_booking(self.conn, started["id"], maya_id, 4, "Very clear explanation", ref_now=self.fixed_now)
        self.assertEqual(rate_res["offer_avg_rating"], 4.0)

        # Reject duplicate rating
        with self.assertRaises(db.DomainError):
            db.rate_booking(self.conn, started["id"], maya_id, 5, ref_now=self.fixed_now)

    def test_create_offer_validation(self) -> None:
        noah_id = self._member_id("Noah Kim")
        future_iso = db.to_iso(self.fixed_now + timedelta(days=2))
        res = db.create_offer(
            self.conn,
            mentor_id=noah_id,
            title="Docker Basics",
            category="Coding",
            level="Beginner",
            duration_minutes=30,
            credit_cost=2,
            slot_starts=[future_iso],
            ref_now=self.fixed_now,
        )
        self.assertEqual(res["slot_count"], 1)

        # Reject past slot
        with self.assertRaises(db.DomainError):
            db.create_offer(
                self.conn,
                mentor_id=noah_id,
                title="Bad Offer",
                category="Coding",
                level="Beginner",
                duration_minutes=30,
                credit_cost=2,
                slot_starts=[db.to_iso(self.fixed_now - timedelta(hours=1))],
                ref_now=self.fixed_now,
            )


class SkillSwapHttpTests(unittest.TestCase):
    """End-to-end HTTP tests against a live ThreadingHTTPServer."""

    def setUp(self) -> None:
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tmp_dir.name, "http_test.db")
        os.environ["SKILLSWAP_QUIET"] = "1"
        self.server = app.create_server(host="127.0.0.1", port=0, db_path=self.db_path)
        self.port = self.server.server_address[1]
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.tmp_dir.cleanup()

    def _get(self, path: str) -> tuple[int, str]:
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}") as resp:
            return resp.status, resp.read().decode("utf-8")

    def _post_json(self, path: str, payload: dict) -> tuple[int, dict]:
        req = urllib.request.Request(
            f"http://127.0.0.1:{self.port}{path}",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as err:
            return err.code, json.loads(err.read().decode("utf-8"))

    def test_pages_and_persistence_across_requests(self) -> None:
        for route in ["/", "/marketplace", "/wallet", "/my-sessions", "/mentor-desk"]:
            status, html = self._get(route)
            self.assertEqual(status, 200)
            self.assertIn("SkillSwap", html)
            if route == "/":
                self.assertIn("Roll no. 2601040044", html)

        # Verify booking persists across separate HTTP requests (refresh simulation)
        _, offers_raw = self._get("/api/offers?search=Speak%20with%20confidence")
        speak = json.loads(offers_raw)["offers"][0]
        slot_id = speak["available_slots"][0]["id"]

        status, booked = self._post_json(
            "/api/bookings", {"learner_id": 1, "offer_id": speak["id"], "slot_id": slot_id}
        )
        self.assertEqual(status, 201)

        _, wallet_raw = self._get("/api/wallet?member_id=1")
        wallet = json.loads(wallet_raw)
        codes = [e["booking_code"] for e in wallet["entries"]]
        self.assertIn(booked["booking_code"], codes)

        # Verify new member receives exactly 10 initial credits
        status, new_member = self._post_json(
            "/api/members", {"name": "Riya Patel", "major": "Design", "year": "Sophomore"}
        )
        self.assertEqual(status, 201)
        self.assertEqual(new_member["balance"], 10)

        # Verify wishlist toggle & persistence
        status, wish = self._post_json("/api/wishlist", {"member_id": 1, "offer_id": speak["id"]})
        self.assertEqual(status, 200)
        self.assertTrue(wish["saved"])
        _, wish_get = self._get("/api/wishlist?member_id=1")
        self.assertIn(speak["id"], json.loads(wish_get)["wishlist_ids"])

        # Verify notifications & mark-all-read
        _, notifs_raw = self._get("/api/notifications?member_id=1")
        notifs = json.loads(notifs_raw)["notifications"]
        self.assertGreaterEqual(len(notifs), 1)
        status, _ = self._post_json("/api/notifications/read-all", {"member_id": 1})
        self.assertEqual(status, 200)

        # Verify dashboard & leaderboard & messages endpoints
        for ep in ["/api/dashboard?member_id=1", "/api/leaderboard", "/api/messages?member_id=1"]:
            st, _ = self._get(ep)
            self.assertEqual(st, 200)


if __name__ == "__main__":
    unittest.main(verbosity=2)
