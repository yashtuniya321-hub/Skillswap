"""Database schema, seed data, and transactional business logic for SkillSwap."""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

BASE_DIR = Path(__file__).resolve().parent
STARTING_CREDITS = 10
MAX_ACTIVE_BOOKINGS = 3
VALID_LEVELS = ("Beginner", "Intermediate", "Advanced")
VALID_DURATIONS = (30, 60)
VALID_CATEGORIES = ("Coding", "Design", "Communication", "Data & AI", "Academics")


class DomainError(Exception):
    """Raised when a business rule or validation check fails."""

    def __init__(self, message: str, status_code: int = 400) -> None:
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def get_db_path() -> str:
    """Return the SQLite database path from env, default workspace file, or /tmp fallback."""
    env_path = os.environ.get("SKILLSWAP_DB_PATH")
    if env_path:
        return env_path
    default_path = BASE_DIR / "skillswap.db"
    if os.access(BASE_DIR, os.W_OK):
        return str(default_path)
    return "/tmp/skillswap.db"


def now_utc() -> datetime:
    """Return current UTC datetime."""
    return datetime.now(timezone.utc)


def to_iso(dt: datetime) -> str:
    """Format a datetime as an ISO-8601 UTC string."""
    return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(value: str) -> datetime:
    """Parse an ISO-8601 datetime string into a timezone-aware UTC datetime."""
    if not value or not isinstance(value, str):
        raise DomainError("Invalid date/time format.")
    cleaned = value.strip()
    if cleaned.endswith("Z"):
        cleaned = cleaned[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(cleaned)
    except ValueError as exc:
        raise DomainError("Invalid date/time format.") from exc
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def get_connection(db_path: str | None = None) -> sqlite3.Connection:
    """Create a configured SQLite connection."""
    conn = sqlite3.connect(db_path or get_db_path(), timeout=15.0, isolation_level=None)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def init_db(db_path: str | None = None, seed: bool = True) -> None:
    """Create tables if needed and seed demo data when the database is empty."""
    path = db_path or get_db_path()
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    conn = get_connection(path)
    try:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                initials TEXT NOT NULL,
                major TEXT NOT NULL,
                year TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS offers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                mentor_id INTEGER NOT NULL REFERENCES members(id),
                title TEXT NOT NULL,
                category TEXT NOT NULL,
                level TEXT NOT NULL CHECK(level IN ('Beginner', 'Intermediate', 'Advanced')),
                duration_minutes INTEGER NOT NULL CHECK(duration_minutes IN (30, 60)),
                credit_cost INTEGER NOT NULL CHECK(credit_cost BETWEEN 1 AND 5),
                description TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS slots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                offer_id INTEGER NOT NULL REFERENCES offers(id) ON DELETE CASCADE,
                start_time TEXT NOT NULL,
                end_time TEXT NOT NULL,
                is_booked INTEGER NOT NULL DEFAULT 0 CHECK(is_booked IN (0, 1))
            );

            CREATE TABLE IF NOT EXISTS bookings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                booking_code TEXT NOT NULL UNIQUE,
                offer_id INTEGER NOT NULL REFERENCES offers(id),
                slot_id INTEGER NOT NULL REFERENCES slots(id),
                learner_id INTEGER NOT NULL REFERENCES members(id),
                mentor_id INTEGER NOT NULL REFERENCES members(id),
                credit_cost INTEGER NOT NULL,
                status TEXT NOT NULL CHECK(status IN ('Booked', 'Completed', 'Cancelled')),
                created_at TEXT NOT NULL,
                cancelled_at TEXT,
                completed_at TEXT
            );

            CREATE TABLE IF NOT EXISTS ledger_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id INTEGER NOT NULL REFERENCES members(id),
                booking_id INTEGER REFERENCES bookings(id),
                entry_type TEXT NOT NULL CHECK(entry_type IN ('booking_debit', 'refund', 'mentor_earning')),
                amount INTEGER NOT NULL,
                description TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS ratings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                booking_id INTEGER NOT NULL UNIQUE REFERENCES bookings(id),
                offer_id INTEGER NOT NULL REFERENCES offers(id),
                learner_id INTEGER NOT NULL REFERENCES members(id),
                score INTEGER NOT NULL CHECK(score BETWEEN 1 AND 5),
                comment TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender_id INTEGER NOT NULL REFERENCES members(id),
                recipient_id INTEGER NOT NULL REFERENCES members(id),
                body TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS wishlists (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
                offer_id INTEGER NOT NULL REFERENCES offers(id) ON DELETE CASCADE,
                created_at TEXT NOT NULL,
                UNIQUE(member_id, offer_id)
            );

            CREATE TABLE IF NOT EXISTS notifications (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                member_id INTEGER NOT NULL REFERENCES members(id) ON DELETE CASCADE,
                kind TEXT NOT NULL,
                title TEXT NOT NULL,
                body TEXT NOT NULL,
                is_read INTEGER NOT NULL DEFAULT 0 CHECK(is_read IN (0, 1)),
                created_at TEXT NOT NULL
            );
            """
        )
        if seed:
            count = conn.execute("SELECT COUNT(*) FROM members").fetchone()[0]
            if count == 0:
                seed_demo_data(conn)
            else:
                msg_count = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
                if msg_count == 0:
                    _seed_messages(conn)
    finally:
        conn.close()


def _next_booking_code(conn: sqlite3.Connection) -> str:
    row = conn.execute("SELECT COALESCE(MAX(id), 0) + 1 AS next_id FROM bookings").fetchone()
    return f"SS-{1000 + int(row['next_id'])}"


def seed_demo_data(conn: sqlite3.Connection, ref_now: datetime | None = None) -> None:
    """Populate fictional demo members, 13 offers, slots, and required demo bookings."""
    now = (ref_now or now_utc()).replace(second=0, microsecond=0)
    created_iso = to_iso(now - timedelta(days=2))

    conn.execute("BEGIN IMMEDIATE")
    try:
        members_data = [
            ("Aarav Sharma", "AS", "Computer Science", "Junior"),
            ("Maya Lin", "ML", "Data Science", "Senior"),
            ("Liam O'Connor", "LO", "Communications", "Junior"),
            ("Priya Nair", "PN", "Interaction Design", "Senior"),
            ("Noah Kim", "NK", "AI & Systems", "Sophomore"),
            ("Sofia Rossi", "SR", "Applied Math", "Senior"),
        ]
        member_ids: dict[str, int] = {}
        for name, initials, major, year in members_data:
            cur = conn.execute(
                "INSERT INTO members (name, initials, major, year) VALUES (?, ?, ?, ?)",
                (name, initials, major, year),
            )
            member_ids[name] = int(cur.lastrowid)

        offers_spec = [
            (
                "Maya Lin",
                "Python fundamentals",
                "Coding",
                "Beginner",
                60,
                3,
                "Variables, loops, functions, and clean problem-solving habits for coursework.",
            ),
            (
                "Priya Nair",
                "Design in Figma",
                "Design",
                "Beginner",
                30,
                2,
                "Auto-layout, reusable components, and rapid wireframing for student projects.",
            ),
            (
                "Liam O'Connor",
                "Speak with confidence",
                "Communication",
                "Beginner",
                30,
                2,
                "Structure class presentations, steady your pacing, and handle Q&A calmly.",
            ),
            (
                "Aarav Sharma",
                "Java programming",
                "Coding",
                "Intermediate",
                60,
                4,
                "Object-oriented design, collections, and debugging common assignment pitfalls.",
            ),
            (
                "Noah Kim",
                "SQL & Data Modeling",
                "Data & AI",
                "Intermediate",
                60,
                3,
                "Normalized schemas, joins, indexing basics, and transactional queries.",
            ),
            (
                "Maya Lin",
                "React State Patterns",
                "Coding",
                "Advanced",
                60,
                4,
                "Context, reducer patterns, and avoiding unnecessary re-renders.",
            ),
            (
                "Priya Nair",
                "Typography & Layout",
                "Design",
                "Intermediate",
                30,
                2,
                "Pairing serif and sans typefaces with balanced visual hierarchy.",
            ),
            (
                "Liam O'Connor",
                "Technical Interview Prep",
                "Communication",
                "Advanced",
                60,
                5,
                "Mock behavioral and system walkthroughs with actionable feedback.",
            ),
            (
                "Aarav Sharma",
                "Git & GitHub Workflows",
                "Coding",
                "Beginner",
                30,
                1,
                "Branching, clean commits, resolving merge conflicts, and pull requests.",
            ),
            (
                "Noah Kim",
                "Prompt Engineering Lab",
                "Data & AI",
                "Intermediate",
                30,
                2,
                "Structured prompting, evaluation rubrics, and reliable tool workflows.",
            ),
            (
                "Sofia Rossi",
                "Academic Writing Clinic",
                "Academics",
                "Beginner",
                60,
                3,
                "Tightening thesis statements, paragraph flow, and clear citations.",
            ),
            (
                "Sofia Rossi",
                "Linear Algebra Intuition",
                "Academics",
                "Advanced",
                60,
                4,
                "Eigenvalues, transformations, and geometric intuition for exams.",
            ),
            (
                "Priya Nair",
                "CSS Grid & Flexbox",
                "Design",
                "Beginner",
                30,
                1,
                "Responsive two-column layouts, alignment, and mobile-first breakpoints.",
            ),
        ]

        offer_ids: dict[str, int] = {}
        offer_meta: dict[str, tuple[int, int, int]] = {}
        for mentor_name, title, category, level, duration, cost, desc in offers_spec:
            mentor_id = member_ids[mentor_name]
            cur = conn.execute(
                """
                INSERT INTO offers (mentor_id, title, category, level, duration_minutes, credit_cost, description, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (mentor_id, title, category, level, duration, cost, desc, created_iso),
            )
            oid = int(cur.lastrowid)
            offer_ids[title] = oid
            offer_meta[title] = (mentor_id, duration, cost)

        def add_slot(title: str, start_dt: datetime, is_booked: int = 0) -> int:
            oid = offer_ids[title]
            _, duration, _ = offer_meta[title]
            end_dt = start_dt + timedelta(minutes=duration)
            cur = conn.execute(
                "INSERT INTO slots (offer_id, start_time, end_time, is_booked) VALUES (?, ?, ?, ?)",
                (oid, to_iso(start_dt), to_iso(end_dt), is_booked),
            )
            return int(cur.lastrowid)

        def add_seeded_booking(
            title: str,
            learner_name: str,
            slot_id: int,
            status: str,
            created_dt: datetime,
            completed_dt: datetime | None = None,
        ) -> int:
            oid = offer_ids[title]
            mentor_id, _, cost = offer_meta[title]
            learner_id = member_ids[learner_name]
            code = _next_booking_code(conn)
            cur = conn.execute(
                """
                INSERT INTO bookings
                    (booking_code, offer_id, slot_id, learner_id, mentor_id, credit_cost, status, created_at, completed_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    code,
                    oid,
                    slot_id,
                    learner_id,
                    mentor_id,
                    cost,
                    status,
                    to_iso(created_dt),
                    to_iso(completed_dt) if completed_dt else None,
                ),
            )
            booking_id = int(cur.lastrowid)
            conn.execute(
                """
                INSERT INTO ledger_entries (member_id, booking_id, entry_type, amount, description, created_at)
                VALUES (?, ?, 'booking_debit', ?, ?, ?)
                """,
                (learner_id, booking_id, -cost, f"Booked {title} ({code})", to_iso(created_dt)),
            )
            if status == "Completed" and completed_dt is not None:
                conn.execute(
                    """
                    INSERT INTO ledger_entries (member_id, booking_id, entry_type, amount, description, created_at)
                    VALUES (?, ?, 'mentor_earning', ?, ?, ?)
                    """,
                    (mentor_id, booking_id, cost, f"Completed {title} ({code})", to_iso(completed_dt)),
                )
            return booking_id

        # 1. Seeded future 3-credit booking less than 2 hours away (Aarav learns Python fundamentals)
        py_late_slot = add_slot("Python fundamentals", now + timedelta(minutes=65), is_booked=1)
        add_seeded_booking("Python fundamentals", "Aarav Sharma", py_late_slot, "Booked", now - timedelta(hours=3))
        # Extra available slots for Python fundamentals
        add_slot("Python fundamentals", now + timedelta(hours=26))
        add_slot("Python fundamentals", now + timedelta(days=2, hours=4))
        add_slot("Python fundamentals", now + timedelta(days=4, hours=2))

        # 2. Seeded future booking more than 2 hours away (Aarav learns Design in Figma)
        figma_future_slot = add_slot("Design in Figma", now + timedelta(hours=5), is_booked=1)
        add_seeded_booking("Design in Figma", "Aarav Sharma", figma_future_slot, "Booked", now - timedelta(hours=2))
        add_slot("Design in Figma", now + timedelta(hours=28))
        add_slot("Design in Figma", now + timedelta(days=3, hours=3))

        # 3. Seeded already-started booking for completion demo (Maya learns Java programming from Aarav)
        java_started_slot = add_slot("Java programming", now - timedelta(minutes=20), is_booked=1)
        add_seeded_booking("Java programming", "Maya Lin", java_started_slot, "Booked", now - timedelta(hours=6))
        add_slot("Java programming", now + timedelta(days=1, hours=5))
        add_slot("Java programming", now + timedelta(days=3, hours=6))

        # 4. Fully booked offer: SQL & Data Modeling (only future slot is already booked)
        sql_booked_slot = add_slot("SQL & Data Modeling", now + timedelta(days=1, hours=2), is_booked=1)
        add_seeded_booking("SQL & Data Modeling", "Sofia Rossi", sql_booked_slot, "Booked", now - timedelta(hours=5))

        # 5. Historical completed & rated booking so marketplace shows real ratings
        typo_past_slot = add_slot("Typography & Layout", now - timedelta(days=1, hours=2), is_booked=1)
        typo_booking_id = add_seeded_booking(
            "Typography & Layout",
            "Sofia Rossi",
            typo_past_slot,
            "Completed",
            now - timedelta(days=2),
            completed_dt=now - timedelta(days=1, hours=1),
        )
        conn.execute(
            """
            INSERT INTO ratings (booking_id, offer_id, learner_id, score, comment, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                typo_booking_id,
                offer_ids["Typography & Layout"],
                member_ids["Sofia Rossi"],
                5,
                "Super clear layout critique and practical spacing tips.",
                to_iso(now - timedelta(days=1)),
            ),
        )
        add_slot("Typography & Layout", now + timedelta(days=2, hours=1))
        add_slot("Typography & Layout", now + timedelta(days=4, hours=4))

        # Remaining offers with future slots within next 7 days
        future_slots_map = {
            "Speak with confidence": [timedelta(hours=6), timedelta(days=1, hours=4), timedelta(days=3, hours=1)],
            "React State Patterns": [timedelta(hours=18), timedelta(days=2, hours=6)],
            "Technical Interview Prep": [timedelta(days=1, hours=3), timedelta(days=4, hours=5)],
            "Git & GitHub Workflows": [timedelta(hours=4), timedelta(days=2, hours=2), timedelta(days=5, hours=1)],
            "Prompt Engineering Lab": [timedelta(hours=8), timedelta(days=3, hours=2)],
            "Academic Writing Clinic": [timedelta(days=1, hours=6), timedelta(days=4, hours=3)],
            "Linear Algebra Intuition": [timedelta(days=2, hours=5), timedelta(days=5, hours=4)],
            "CSS Grid & Flexbox": [timedelta(hours=7), timedelta(days=2, hours=3), timedelta(days=6, hours=1)],
        }
        for title, offsets in future_slots_map.items():
            for offset in offsets:
                add_slot(title, now + offset)

        conn.commit()
        _seed_messages(conn, ref_now=now)
    except Exception:
        conn.rollback()
        raise


def get_member_balance(conn: sqlite3.Connection, member_id: int) -> int:
    """Compute member balance as 10 + sum of signed ledger entries."""
    row = conn.execute(
        "SELECT COALESCE(SUM(amount), 0) AS net FROM ledger_entries WHERE member_id = ?",
        (member_id,),
    ).fetchone()
    return STARTING_CREDITS + int(row["net"])


def get_member_active_bookings_count(conn: sqlite3.Connection, member_id: int) -> int:
    """Return count of active Booked sessions for a member."""
    row = conn.execute(
        "SELECT COUNT(*) FROM bookings WHERE learner_id = ? AND status = 'Booked'",
        (member_id,),
    ).fetchone()
    return int(row[0])


def list_members(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Return all demo members with their current computed credit balance."""
    rows = conn.execute("SELECT id, name, initials, major, year FROM members ORDER BY id ASC").fetchall()
    result = []
    for row in rows:
        item = dict(row)
        mid = int(row["id"])
        item["balance"] = get_member_balance(conn, mid)
        item["active_bookings_count"] = get_member_active_bookings_count(conn, mid)
        result.append(item)
    return result


def _create_notification(
    conn: sqlite3.Connection,
    member_id: int,
    kind: str,
    title: str,
    body: str,
    created_at: str | None = None,
) -> None:
    """Insert an in-app notification for a member."""
    conn.execute(
        """
        INSERT INTO notifications (member_id, kind, title, body, is_read, created_at)
        VALUES (?, ?, ?, ?, 0, ?)
        """,
        (member_id, kind, title, body, created_at or to_iso(now_utc())),
    )


def create_member(
    conn: sqlite3.Connection,
    name: str,
    major: str = "Computer Science",
    year: str = "Freshman",
) -> dict[str, Any]:
    """Create a new member who automatically receives 10 initial credits."""
    clean_name = (name or "").strip()
    if len(clean_name) < 2 or len(clean_name) > 60:
        raise DomainError("Member name must be between 2 and 60 characters.")
    parts = [p for p in clean_name.split() if p]
    initials = (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()
    conn.execute("BEGIN IMMEDIATE")
    try:
        cur = conn.execute(
            "INSERT INTO members (name, initials, major, year) VALUES (?, ?, ?, ?)",
            (clean_name, initials, (major or "General").strip()[:50], (year or "Freshman").strip()[:30]),
        )
        member_id = int(cur.lastrowid)
        _create_notification(
            conn,
            member_id,
            "welcome",
            "Welcome to SkillSwap",
            f"You received {STARTING_CREDITS} initial credits to start learning.",
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return get_member(conn, member_id)


def get_wishlist_ids(conn: sqlite3.Connection, member_id: int) -> list[int]:
    """Return offer IDs saved in a member's wishlist."""
    rows = conn.execute(
        "SELECT offer_id FROM wishlists WHERE member_id = ? ORDER BY created_at DESC",
        (member_id,),
    ).fetchall()
    return [int(r["offer_id"]) for r in rows]


def toggle_wishlist(conn: sqlite3.Connection, member_id: int, offer_id: int) -> dict[str, Any]:
    """Add or remove an offer from a member's wishlist."""
    get_member(conn, member_id)
    offer = conn.execute("SELECT id FROM offers WHERE id = ?", (offer_id,)).fetchone()
    if not offer:
        raise DomainError("Offer not found.", 404)
    conn.execute("BEGIN IMMEDIATE")
    try:
        existing = conn.execute(
            "SELECT id FROM wishlists WHERE member_id = ? AND offer_id = ?",
            (member_id, offer_id),
        ).fetchone()
        if existing:
            conn.execute("DELETE FROM wishlists WHERE id = ?", (int(existing["id"]),))
            saved = False
        else:
            conn.execute(
                "INSERT INTO wishlists (member_id, offer_id, created_at) VALUES (?, ?, ?)",
                (member_id, offer_id, to_iso(now_utc())),
            )
            saved = True
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return {"offer_id": offer_id, "saved": saved, "wishlist_ids": get_wishlist_ids(conn, member_id)}


def list_notifications(conn: sqlite3.Connection, member_id: int) -> list[dict[str, Any]]:
    """Return notifications for a member, newest first."""
    get_member(conn, member_id)
    rows = conn.execute(
        """
        SELECT id, kind, title, body, is_read, created_at
        FROM notifications
        WHERE member_id = ?
        ORDER BY created_at DESC, id DESC
        LIMIT 25
        """,
        (member_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def mark_all_notifications_read(conn: sqlite3.Connection, member_id: int) -> dict[str, Any]:
    """Mark all notifications as read for a member."""
    get_member(conn, member_id)
    conn.execute("BEGIN IMMEDIATE")
    try:
        conn.execute("UPDATE notifications SET is_read = 1 WHERE member_id = ?", (member_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return {"ok": True}


def get_dashboard_summary(conn: sqlite3.Connection, member_id: int) -> dict[str, Any]:
    """Compute real learning/teaching stats, achievements, and recommendations for a member."""
    member = get_member(conn, member_id)
    upcoming_count = get_member_active_bookings_count(conn, member_id)
    completed_learned = int(
        conn.execute(
            "SELECT COUNT(*) FROM bookings WHERE learner_id = ? AND status = 'Completed'",
            (member_id,),
        ).fetchone()[0]
    )
    completed_taught = int(
        conn.execute(
            "SELECT COUNT(*) FROM bookings WHERE mentor_id = ? AND status = 'Completed'",
            (member_id,),
        ).fetchone()[0]
    )
    distinct_categories = int(
        conn.execute(
            """
            SELECT COUNT(DISTINCT o.category)
            FROM bookings b
            JOIN offers o ON o.id = b.offer_id
            WHERE b.learner_id = ? AND b.status != 'Cancelled'
            """,
            (member_id,),
        ).fetchone()[0]
    )
    total_completed = completed_learned + completed_taught
    credits_earned = int(
        conn.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM ledger_entries WHERE member_id = ? AND entry_type = 'mentor_earning'",
            (member_id,),
        ).fetchone()[0]
    )

    achievements = [
        {
            "id": "first_learn",
            "title": "First Learning Session",
            "description": "Complete your first session as a learner.",
            "unlocked": completed_learned >= 1,
            "progress": f"{min(completed_learned, 1)}/1",
        },
        {
            "id": "first_teach",
            "title": "First Teaching Session",
            "description": "Complete your first session as a mentor.",
            "unlocked": completed_taught >= 1,
            "progress": f"{min(completed_taught, 1)}/1",
        },
        {
            "id": "five_sessions",
            "title": "Five Sessions Completed",
            "description": "Complete 5 total learning or teaching sessions.",
            "unlocked": total_completed >= 5,
            "progress": f"{min(total_completed, 5)}/5",
        },
        {
            "id": "skill_explorer",
            "title": "Skill Explorer",
            "description": "Book sessions across 3+ different categories.",
            "unlocked": distinct_categories >= 3,
            "progress": f"{min(distinct_categories, 3)}/3",
        },
    ]

    return {
        "member": member,
        "stats": {
            "available_credits": member["balance"],
            "upcoming_sessions": upcoming_count,
            "completed_learned": completed_learned,
            "completed_taught": completed_taught,
            "credits_earned": credits_earned,
            "streak_days": max(1, total_completed + upcoming_count),
        },
        "achievements": achievements,
    }


def get_member(conn: sqlite3.Connection, member_id: int) -> dict[str, Any]:
    """Fetch one member with balance or raise DomainError."""
    row = conn.execute("SELECT id, name, initials, major, year FROM members WHERE id = ?", (member_id,)).fetchone()
    if not row:
        raise DomainError("Selected member not found.", 404)
    item = dict(row)
    item["balance"] = get_member_balance(conn, member_id)
    item["active_bookings_count"] = get_member_active_bookings_count(conn, member_id)
    return item


def list_offers(
    conn: sqlite3.Connection,
    search: str = "",
    category: str = "",
    level: str = "",
    sort: str = "rating_desc",
    ref_now: datetime | None = None,
) -> list[dict[str, Any]]:
    """List marketplace offers with search, category/level filters, sorting, and future slots."""
    now_iso = to_iso(ref_now or now_utc())
    query = """
        SELECT
            o.id,
            o.mentor_id,
            m.name AS mentor_name,
            m.initials AS mentor_initials,
            m.major AS mentor_major,
            o.title,
            o.category,
            o.level,
            o.duration_minutes,
            o.credit_cost,
            o.description,
            o.created_at,
            ROUND(AVG(r.score), 2) AS avg_rating,
            COUNT(DISTINCT r.id) AS rating_count
        FROM offers o
        JOIN members m ON m.id = o.mentor_id
        LEFT JOIN ratings r ON r.offer_id = o.id
        WHERE 1 = 1
    """
    params: list[Any] = []

    if search.strip():
        like = f"%{search.strip()}%"
        query += " AND (LOWER(o.title) LIKE LOWER(?) OR LOWER(m.name) LIKE LOWER(?))"
        params.extend([like, like])

    if category.strip() and category.strip().lower() != "all":
        query += " AND o.category = ?"
        params.append(category.strip())

    if level.strip() and level.strip().lower() != "all":
        query += " AND o.level = ?"
        params.append(level.strip())

    query += " GROUP BY o.id"

    sort_map = {
        "cost_asc": "o.credit_cost ASC, COALESCE(avg_rating, 0) DESC, o.id ASC",
        "cost_desc": "o.credit_cost DESC, COALESCE(avg_rating, 0) DESC, o.id ASC",
        "rating_desc": "COALESCE(avg_rating, 0) DESC, rating_count DESC, o.id ASC",
        "rating_asc": "COALESCE(avg_rating, 0) ASC, o.id ASC",
    }
    order_clause = sort_map.get(sort, sort_map["rating_desc"])
    query += f" ORDER BY {order_clause}"

    offers = [dict(r) for r in conn.execute(query, params).fetchall()]
    if not offers:
        return []

    offer_ids = [o["id"] for o in offers]
    placeholders = ",".join("?" for _ in offer_ids)
    slots_rows = conn.execute(
        f"""
        SELECT id, offer_id, start_time, end_time, is_booked
        FROM slots
        WHERE offer_id IN ({placeholders})
          AND is_booked = 0
          AND start_time > ?
        ORDER BY start_time ASC
        """,
        (*offer_ids, now_iso),
    ).fetchall()

    slots_by_offer: dict[int, list[dict[str, Any]]] = {oid: [] for oid in offer_ids}
    for s in slots_rows:
        slots_by_offer[int(s["offer_id"])].append(dict(s))

    for o in offers:
        avail = slots_by_offer.get(o["id"], [])
        o["available_slots"] = avail
        o["available_slot_count"] = len(avail)
        o["is_fully_booked"] = len(avail) == 0
        o["avg_rating"] = float(o["avg_rating"]) if o["avg_rating"] is not None else None

    return offers


def book_session(
    conn: sqlite3.Connection,
    learner_id: int,
    offer_id: int,
    slot_id: int,
    ref_now: datetime | None = None,
) -> dict[str, Any]:
    """Book a session atomically with all 5 business rule validations and ledger debit."""
    now = ref_now or now_utc()
    now_iso = to_iso(now)
    max_horizon = now + timedelta(days=7)

    conn.execute("BEGIN IMMEDIATE")
    try:
        learner = conn.execute("SELECT id, name FROM members WHERE id = ?", (learner_id,)).fetchone()
        if not learner:
            raise DomainError("Selected member not found.", 404)

        offer = conn.execute(
            "SELECT id, mentor_id, title, duration_minutes, credit_cost FROM offers WHERE id = ?",
            (offer_id,),
        ).fetchone()
        if not offer:
            raise DomainError("Offer not found.", 404)

        slot = conn.execute(
            "SELECT id, offer_id, start_time, end_time, is_booked FROM slots WHERE id = ?",
            (slot_id,),
        ).fetchone()
        if not slot or int(slot["offer_id"]) != int(offer_id):
            raise DomainError("Selected slot does not belong to this offer.", 404)

        # 1. Reject self-booking
        if int(offer["mentor_id"]) == int(learner_id):
            raise DomainError("You cannot book your own skill offer.")

        # 2. Reject taken or past slots (and enforce 7-day booking window)
        slot_start = parse_iso(slot["start_time"])
        slot_end = parse_iso(slot["end_time"])
        if int(slot["is_booked"]) == 1:
            raise DomainError("This time slot has already been booked.")
        if slot_start <= now:
            raise DomainError("This time slot is in the past and cannot be booked.")
        if slot_start > max_horizon:
            raise DomainError("Slots can only be booked within the next seven days.")

        # 3. Reject insufficient credits
        cost = int(offer["credit_cost"])
        balance = get_member_balance(conn, learner_id)
        if balance < cost:
            raise DomainError(
                f"Insufficient credits: this session costs {cost} credits, but you have {balance}."
            )

        # 4. Reject a fourth active booking
        active_bookings = conn.execute(
            """
            SELECT b.id, s.start_time, s.end_time
            FROM bookings b
            JOIN slots s ON s.id = b.slot_id
            WHERE b.learner_id = ? AND b.status = 'Booked'
            """,
            (learner_id,),
        ).fetchall()
        if len(active_bookings) >= MAX_ACTIVE_BOOKINGS:
            raise DomainError("Active booking limit reached: you can have at most 3 active bookings.")

        # 5. Reject overlaps with another active booking (touching end/start is allowed)
        for existing in active_bookings:
            ex_start = parse_iso(existing["start_time"])
            ex_end = parse_iso(existing["end_time"])
            if ex_start < slot_end and slot_start < ex_end:
                raise DomainError("This slot overlaps with one of your existing active bookings.")

        # Reserve slot, create booking, and record debit in the same transaction
        booking_code = _next_booking_code(conn)
        conn.execute("UPDATE slots SET is_booked = 1 WHERE id = ?", (slot_id,))
        cur = conn.execute(
            """
            INSERT INTO bookings
                (booking_code, offer_id, slot_id, learner_id, mentor_id, credit_cost, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'Booked', ?)
            """,
            (booking_code, offer_id, slot_id, learner_id, int(offer["mentor_id"]), cost, now_iso),
        )
        booking_id = int(cur.lastrowid)
        conn.execute(
            """
            INSERT INTO ledger_entries (member_id, booking_id, entry_type, amount, description, created_at)
            VALUES (?, ?, 'booking_debit', ?, ?, ?)
            """,
            (learner_id, booking_id, -cost, f"Booked {offer['title']} ({booking_code})", now_iso),
        )
        _create_notification(
            conn,
            learner_id,
            "booking",
            "Session Booked",
            f"Confirmed {offer['title']} ({booking_code}) for {cost} credits.",
            now_iso,
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    return {
        "booking_id": booking_id,
        "booking_code": booking_code,
        "credit_cost": cost,
        "new_balance": get_member_balance(conn, learner_id),
    }


def list_learner_bookings(conn: sqlite3.Connection, learner_id: int) -> list[dict[str, Any]]:
    """List all bookings for a learner with offer, mentor, slot, and rating details."""
    rows = conn.execute(
        """
        SELECT
            b.id,
            b.booking_code,
            b.offer_id,
            b.slot_id,
            b.learner_id,
            b.mentor_id,
            b.credit_cost,
            b.status,
            b.created_at,
            b.cancelled_at,
            b.completed_at,
            o.title AS skill_title,
            o.category,
            o.level,
            o.duration_minutes,
            m.name AS mentor_name,
            m.initials AS mentor_initials,
            s.start_time,
            s.end_time,
            r.score AS rating_score,
            r.comment AS rating_comment
        FROM bookings b
        JOIN offers o ON o.id = b.offer_id
        JOIN members m ON m.id = b.mentor_id
        JOIN slots s ON s.id = b.slot_id
        LEFT JOIN ratings r ON r.booking_id = b.id
        WHERE b.learner_id = ?
        ORDER BY s.start_time DESC, b.id DESC
        """,
        (learner_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def cancel_booking(
    conn: sqlite3.Connection,
    booking_id: int,
    member_id: int,
    ref_now: datetime | None = None,
) -> dict[str, Any]:
    """Cancel a Booked session, apply full/half refund policy, and reopen future slots."""
    now = ref_now or now_utc()
    now_iso = to_iso(now)

    conn.execute("BEGIN IMMEDIATE")
    try:
        row = conn.execute(
            """
            SELECT b.*, s.start_time, o.title AS skill_title
            FROM bookings b
            JOIN slots s ON s.id = b.slot_id
            JOIN offers o ON o.id = b.offer_id
            WHERE b.id = ?
            """,
            (booking_id,),
        ).fetchone()
        if not row:
            raise DomainError("Booking not found.", 404)
        if int(row["learner_id"]) != int(member_id):
            raise DomainError("Only the learner who booked this session can cancel it.", 403)
        if row["status"] != "Booked":
            raise DomainError(f"Only Booked sessions can be cancelled (current status: {row['status']}).")

        start_dt = parse_iso(row["start_time"])
        cost = int(row["credit_cost"])
        time_until_start = start_dt - now
        if time_until_start >= timedelta(hours=2):
            refund_amount = cost
            policy = "full"
        else:
            refund_amount = cost // 2
            policy = "late_half"

        conn.execute(
            "UPDATE bookings SET status = 'Cancelled', cancelled_at = ? WHERE id = ?",
            (now_iso, booking_id),
        )

        slot_reopened = False
        if start_dt > now:
            conn.execute("UPDATE slots SET is_booked = 0 WHERE id = ?", (int(row["slot_id"]),))
            slot_reopened = True

        conn.execute(
            """
            INSERT INTO ledger_entries (member_id, booking_id, entry_type, amount, description, created_at)
            VALUES (?, ?, 'refund', ?, ?, ?)
            """,
            (
                member_id,
                booking_id,
                refund_amount,
                f"Refund ({'full' if policy == 'full' else 'late 50%'}) for {row['skill_title']} ({row['booking_code']})",
                now_iso,
            ),
        )
        _create_notification(
            conn,
            member_id,
            "refund",
            "Booking Cancelled",
            f"Cancelled {row['skill_title']} ({row['booking_code']}). Refunded +{refund_amount} credits.",
            now_iso,
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    return {
        "booking_id": booking_id,
        "booking_code": row["booking_code"],
        "refund_amount": refund_amount,
        "policy": policy,
        "slot_reopened": slot_reopened,
        "new_balance": get_member_balance(conn, member_id),
    }


def rate_booking(
    conn: sqlite3.Connection,
    booking_id: int,
    learner_id: int,
    score: int,
    comment: str = "",
    ref_now: datetime | None = None,
) -> dict[str, Any]:
    """Rate a Completed booking from 1 to 5 exactly once."""
    if not isinstance(score, int) or isinstance(score, bool) or score < 1 or score > 5:
        raise DomainError("Rating score must be an integer between 1 and 5.")

    now_iso = to_iso(ref_now or now_utc())
    conn.execute("BEGIN IMMEDIATE")
    try:
        booking = conn.execute(
            "SELECT id, offer_id, learner_id, status FROM bookings WHERE id = ?",
            (booking_id,),
        ).fetchone()
        if not booking:
            raise DomainError("Booking not found.", 404)
        if int(booking["learner_id"]) != int(learner_id):
            raise DomainError("Only the learner who attended can rate this session.", 403)
        if booking["status"] != "Completed":
            raise DomainError("You can only rate a session after it is Completed.")

        existing = conn.execute("SELECT id FROM ratings WHERE booking_id = ?", (booking_id,)).fetchone()
        if existing:
            raise DomainError("You have already rated this session.")

        conn.execute(
            """
            INSERT INTO ratings (booking_id, offer_id, learner_id, score, comment, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (booking_id, int(booking["offer_id"]), learner_id, score, comment.strip()[:300], now_iso),
        )
        avg_row = conn.execute(
            "SELECT ROUND(AVG(score), 2) AS avg_rating, COUNT(*) AS cnt FROM ratings WHERE offer_id = ?",
            (int(booking["offer_id"]),),
        ).fetchone()
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    return {
        "booking_id": booking_id,
        "offer_id": int(booking["offer_id"]),
        "score": score,
        "offer_avg_rating": float(avg_row["avg_rating"]),
        "offer_rating_count": int(avg_row["cnt"]),
    }


def list_mentor_bookings(conn: sqlite3.Connection, mentor_id: int) -> list[dict[str, Any]]:
    """List bookings for the selected mentor's offers in start-time order."""
    rows = conn.execute(
        """
        SELECT
            b.id,
            b.booking_code,
            b.offer_id,
            b.slot_id,
            b.learner_id,
            b.mentor_id,
            b.credit_cost,
            b.status,
            b.created_at,
            b.cancelled_at,
            b.completed_at,
            o.title AS skill_title,
            o.category,
            o.level,
            o.duration_minutes,
            l.name AS learner_name,
            l.initials AS learner_initials,
            s.start_time,
            s.end_time
        FROM bookings b
        JOIN offers o ON o.id = b.offer_id
        JOIN members l ON l.id = b.learner_id
        JOIN slots s ON s.id = b.slot_id
        WHERE b.mentor_id = ?
        ORDER BY s.start_time ASC, b.id ASC
        """,
        (mentor_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def complete_booking(
    conn: sqlite3.Connection,
    booking_id: int,
    mentor_id: int,
    ref_now: datetime | None = None,
) -> dict[str, Any]:
    """Mark a Booked session Completed once start time arrives and credit the mentor once."""
    now = ref_now or now_utc()
    now_iso = to_iso(now)

    conn.execute("BEGIN IMMEDIATE")
    try:
        row = conn.execute(
            """
            SELECT b.*, s.start_time, o.title AS skill_title
            FROM bookings b
            JOIN slots s ON s.id = b.slot_id
            JOIN offers o ON o.id = b.offer_id
            WHERE b.id = ?
            """,
            (booking_id,),
        ).fetchone()
        if not row:
            raise DomainError("Booking not found.", 404)
        if int(row["mentor_id"]) != int(mentor_id):
            raise DomainError("Only the assigned mentor can mark this session Completed.", 403)
        if row["status"] != "Booked":
            raise DomainError(f"Cannot complete a {row['status']} session.")

        start_dt = parse_iso(row["start_time"])
        if now < start_dt:
            raise DomainError("Cannot mark Completed before the session start time arrives.")

        already_earned = conn.execute(
            "SELECT id FROM ledger_entries WHERE booking_id = ? AND entry_type = 'mentor_earning'",
            (booking_id,),
        ).fetchone()
        if already_earned:
            raise DomainError("Mentor earnings have already been credited for this booking.")

        cost = int(row["credit_cost"])
        conn.execute(
            "UPDATE bookings SET status = 'Completed', completed_at = ? WHERE id = ?",
            (now_iso, booking_id),
        )
        conn.execute(
            """
            INSERT INTO ledger_entries (member_id, booking_id, entry_type, amount, description, created_at)
            VALUES (?, ?, 'mentor_earning', ?, ?, ?)
            """,
            (mentor_id, booking_id, cost, f"Completed {row['skill_title']} ({row['booking_code']})", now_iso),
        )
        _create_notification(
            conn,
            mentor_id,
            "earning",
            "Session Completed",
            f"Earned +{cost} credits for teaching {row['skill_title']} ({row['booking_code']}).",
            now_iso,
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    return {
        "booking_id": booking_id,
        "booking_code": row["booking_code"],
        "earned_credits": cost,
        "new_balance": get_member_balance(conn, mentor_id),
    }


def create_offer(
    conn: sqlite3.Connection,
    mentor_id: int,
    title: str,
    category: str,
    level: str,
    duration_minutes: int,
    credit_cost: int,
    slot_starts: list[str],
    description: str = "",
    ref_now: datetime | None = None,
) -> dict[str, Any]:
    """Create a new mentor offer with at least one valid future slot within 7 days."""
    now = ref_now or now_utc()
    now_iso = to_iso(now)
    horizon = now + timedelta(days=7)

    clean_title = (title or "").strip()
    if len(clean_title) < 3 or len(clean_title) > 80:
        raise DomainError("Offer title must be between 3 and 80 characters.")

    clean_category = (category or "").strip()
    if clean_category not in VALID_CATEGORIES:
        raise DomainError(f"Category must be one of: {', '.join(VALID_CATEGORIES)}.")

    if level not in VALID_LEVELS:
        raise DomainError(f"Level must be one of: {', '.join(VALID_LEVELS)}.")

    if duration_minutes not in VALID_DURATIONS:
        raise DomainError("Duration must be 30 or 60 minutes.")

    if not isinstance(credit_cost, int) or isinstance(credit_cost, bool) or credit_cost < 1 or credit_cost > 5:
        raise DomainError("Credit cost must be an integer between 1 and 5.")

    if not slot_starts or not isinstance(slot_starts, list):
        raise DomainError("Please provide at least one valid future time slot.")

    parsed_slots: list[tuple[datetime, datetime]] = []
    seen_starts: set[str] = set()
    for raw in slot_starts:
        start_dt = parse_iso(raw)
        if start_dt <= now:
            raise DomainError("All time slots must be in the future.")
        if start_dt > horizon:
            raise DomainError("All time slots must be within the next seven days.")
        key = to_iso(start_dt)
        if key in seen_starts:
            raise DomainError("Duplicate time slots are not allowed.")
        seen_starts.add(key)
        parsed_slots.append((start_dt, start_dt + timedelta(minutes=duration_minutes)))

    conn.execute("BEGIN IMMEDIATE")
    try:
        mentor = conn.execute("SELECT id FROM members WHERE id = ?", (mentor_id,)).fetchone()
        if not mentor:
            raise DomainError("Selected mentor not found.", 404)

        cur = conn.execute(
            """
            INSERT INTO offers (mentor_id, title, category, level, duration_minutes, credit_cost, description, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (mentor_id, clean_title, clean_category, level, duration_minutes, credit_cost, description.strip()[:240], now_iso),
        )
        offer_id = int(cur.lastrowid)
        for s_dt, e_dt in parsed_slots:
            conn.execute(
                "INSERT INTO slots (offer_id, start_time, end_time, is_booked) VALUES (?, ?, ?, 0)",
                (offer_id, to_iso(s_dt), to_iso(e_dt)),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise

    return {"offer_id": offer_id, "title": clean_title, "slot_count": len(parsed_slots)}


def get_wallet_summary(conn: sqlite3.Connection, member_id: int) -> dict[str, Any]:
    """Return starting credits, computed balance, and ledger entries with booking codes."""
    member = get_member(conn, member_id)
    rows = conn.execute(
        """
        SELECT
            le.id,
            le.entry_type,
            le.amount,
            le.description,
            le.created_at,
            b.booking_code
        FROM ledger_entries le
        LEFT JOIN bookings b ON b.id = le.booking_id
        WHERE le.member_id = ?
        ORDER BY le.created_at DESC, le.id DESC
        """,
        (member_id,),
    ).fetchall()
    return {
        "member": member,
        "starting_credits": STARTING_CREDITS,
        "balance": member["balance"],
        "entries": [dict(r) for r in rows],
    }


def _seed_messages(conn: sqlite3.Connection, ref_now: datetime | None = None) -> None:
    """Seed initial peer-to-peer campus messages if the messages table is empty."""
    existing = conn.execute("SELECT COUNT(*) FROM messages").fetchone()[0]
    if existing > 0:
        return
    now = ref_now or now_utc()
    rows = conn.execute("SELECT id, name FROM members").fetchall()
    by_name = {r["name"]: int(r["id"]) for r in rows}
    if not by_name:
        return
    aarav = by_name.get("Aarav Sharma", 1)
    maya = by_name.get("Maya Lin", 2)
    priya = by_name.get("Priya Nair", 4)
    liam = by_name.get("Liam O'Connor", 3)

    samples = [
        (maya, aarav, "Hey Aarav! Looking forward to our Python fundamentals session. Bring any lab questions.", to_iso(now - timedelta(hours=2))),
        (priya, aarav, "Hi! For Design in Figma, feel free to share your project link before we start.", to_iso(now - timedelta(hours=1))),
        (aarav, maya, "Thanks Maya! I'll bring my recursion exercises. Also your Java session is ready to start.", to_iso(now - timedelta(minutes=30))),
        (liam, aarav, "Let me know if you want to practice your capstone pitch this week!", to_iso(now - timedelta(minutes=15))),
    ]
    conn.execute("BEGIN IMMEDIATE")
    try:
        for s_id, r_id, body, ts in samples:
            conn.execute(
                "INSERT INTO messages (sender_id, recipient_id, body, created_at) VALUES (?, ?, ?, ?)",
                (s_id, r_id, body, ts),
            )
        conn.commit()
    except Exception:
        conn.rollback()
        raise


def list_messages(conn: sqlite3.Connection, member_id: int) -> list[dict[str, Any]]:
    """List messages sent to or from a member."""
    get_member(conn, member_id)
    rows = conn.execute(
        """
        SELECT
            msg.id,
            msg.sender_id,
            s.name AS sender_name,
            s.initials AS sender_initials,
            msg.recipient_id,
            r.name AS recipient_name,
            r.initials AS recipient_initials,
            msg.body,
            msg.created_at
        FROM messages msg
        JOIN members s ON s.id = msg.sender_id
        JOIN members r ON r.id = msg.recipient_id
        WHERE msg.sender_id = ? OR msg.recipient_id = ?
        ORDER BY msg.created_at DESC, msg.id DESC
        """,
        (member_id, member_id),
    ).fetchall()
    return [dict(row) for row in rows]


def send_message_db(
    conn: sqlite3.Connection,
    sender_id: int,
    recipient_id: int,
    body: str,
    ref_now: datetime | None = None,
) -> dict[str, Any]:
    """Send a peer message between two members."""
    if sender_id == recipient_id:
        raise DomainError("Select another member to message.")
    clean_body = (body or "").strip()
    if len(clean_body) < 2 or len(clean_body) > 400:
        raise DomainError("Message must be between 2 and 400 characters.")
    get_member(conn, sender_id)
    get_member(conn, recipient_id)
    now_iso = to_iso(ref_now or now_utc())
    conn.execute("BEGIN IMMEDIATE")
    try:
        cur = conn.execute(
            "INSERT INTO messages (sender_id, recipient_id, body, created_at) VALUES (?, ?, ?, ?)",
            (sender_id, recipient_id, clean_body, now_iso),
        )
        msg_id = int(cur.lastrowid)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return {"id": msg_id, "created_at": now_iso}


def get_leaderboard(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Compute campus mentor & learner leaderboard from live SQLite records."""
    rows = conn.execute(
        """
        SELECT
            m.id,
            m.name,
            m.initials,
            m.major,
            m.year,
            (SELECT COUNT(*) FROM offers o WHERE o.mentor_id = m.id) AS offers_count,
            (SELECT COUNT(*) FROM bookings b WHERE b.mentor_id = m.id AND b.status = 'Completed') AS completed_taught,
            (SELECT COALESCE(SUM(le.amount), 0) FROM ledger_entries le WHERE le.member_id = m.id AND le.entry_type = 'mentor_earning') AS credits_earned,
            (SELECT ROUND(AVG(r.score), 2) FROM ratings r JOIN offers o2 ON o2.id = r.offer_id WHERE o2.mentor_id = m.id) AS avg_rating
        FROM members m
        ORDER BY credits_earned DESC, completed_taught DESC, offers_count DESC, m.id ASC
        """
    ).fetchall()
    result = []
    for row in rows:
        item = dict(row)
        item["balance"] = get_member_balance(conn, int(row["id"]))
        item["avg_rating"] = float(item["avg_rating"]) if item["avg_rating"] is not None else None
        result.append(item)
    return result


def _create_notification(
    conn: sqlite3.Connection,
    member_id: int,
    kind: str,
    title: str,
    body: str,
    created_at: str | None = None,
) -> None:
    """Insert an in-app notification for a member."""
    conn.execute(
        """
        INSERT INTO notifications (member_id, kind, title, body, is_read, created_at)
        VALUES (?, ?, ?, ?, 0, ?)
        """,
        (member_id, kind, title, body, created_at or to_iso(now_utc())),
    )


def create_member(
    conn: sqlite3.Connection,
    name: str,
    major: str = "Computer Science",
    year: str = "Freshman",
) -> dict[str, Any]:
    """Create a new member who automatically receives 10 initial credits."""
    clean_name = (name or "").strip()
    if len(clean_name) < 2 or len(clean_name) > 60:
        raise DomainError("Member name must be between 2 and 60 characters.")
    parts = [p for p in clean_name.split() if p]
    initials = (parts[0][0] + (parts[-1][0] if len(parts) > 1 else "")).upper()
    conn.execute("BEGIN IMMEDIATE")
    try:
        cur = conn.execute(
            "INSERT INTO members (name, initials, major, year) VALUES (?, ?, ?, ?)",
            (clean_name, initials, (major or "General").strip()[:50], (year or "Freshman").strip()[:30]),
        )
        member_id = int(cur.lastrowid)
        _create_notification(
            conn,
            member_id,
            "welcome",
            "Welcome to SkillSwap",
            f"You received {STARTING_CREDITS} initial credits to start learning.",
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return get_member(conn, member_id)


def get_wishlist_ids(conn: sqlite3.Connection, member_id: int) -> list[int]:
    """Return offer IDs saved in a member's wishlist."""
    rows = conn.execute(
        "SELECT offer_id FROM wishlists WHERE member_id = ? ORDER BY created_at DESC",
        (member_id,),
    ).fetchall()
    return [int(r["offer_id"]) for r in rows]


def toggle_wishlist(conn: sqlite3.Connection, member_id: int, offer_id: int) -> dict[str, Any]:
    """Add or remove an offer from a member's wishlist."""
    get_member(conn, member_id)
    offer = conn.execute("SELECT id FROM offers WHERE id = ?", (offer_id,)).fetchone()
    if not offer:
        raise DomainError("Offer not found.", 404)
    conn.execute("BEGIN IMMEDIATE")
    try:
        existing = conn.execute(
            "SELECT id FROM wishlists WHERE member_id = ? AND offer_id = ?",
            (member_id, offer_id),
        ).fetchone()
        if existing:
            conn.execute("DELETE FROM wishlists WHERE id = ?", (int(existing["id"]),))
            saved = False
        else:
            conn.execute(
                "INSERT INTO wishlists (member_id, offer_id, created_at) VALUES (?, ?, ?)",
                (member_id, offer_id, to_iso(now_utc())),
            )
            saved = True
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return {"offer_id": offer_id, "saved": saved, "wishlist_ids": get_wishlist_ids(conn, member_id)}


def list_notifications(conn: sqlite3.Connection, member_id: int) -> list[dict[str, Any]]:
    """Return notifications for a member, newest first."""
    get_member(conn, member_id)
    rows = conn.execute(
        """
        SELECT id, kind, title, body, is_read, created_at
        FROM notifications
        WHERE member_id = ?
        ORDER BY created_at DESC, id DESC
        LIMIT 25
        """,
        (member_id,),
    ).fetchall()
    return [dict(r) for r in rows]


def mark_all_notifications_read(conn: sqlite3.Connection, member_id: int) -> dict[str, Any]:
    """Mark all notifications as read for a member."""
    get_member(conn, member_id)
    conn.execute("BEGIN IMMEDIATE")
    try:
        conn.execute("UPDATE notifications SET is_read = 1 WHERE member_id = ?", (member_id,))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    return {"ok": True}


def get_dashboard_summary(conn: sqlite3.Connection, member_id: int) -> dict[str, Any]:
    """Compute real learning/teaching stats, achievements, and recommendations for a member."""
    member = get_member(conn, member_id)
    upcoming_count = get_member_active_bookings_count(conn, member_id)
    completed_learned = int(
        conn.execute(
            "SELECT COUNT(*) FROM bookings WHERE learner_id = ? AND status = 'Completed'",
            (member_id,),
        ).fetchone()[0]
    )
    completed_taught = int(
        conn.execute(
            "SELECT COUNT(*) FROM bookings WHERE mentor_id = ? AND status = 'Completed'",
            (member_id,),
        ).fetchone()[0]
    )
    distinct_categories = int(
        conn.execute(
            """
            SELECT COUNT(DISTINCT o.category)
            FROM bookings b
            JOIN offers o ON o.id = b.offer_id
            WHERE b.learner_id = ? AND b.status != 'Cancelled'
            """,
            (member_id,),
        ).fetchone()[0]
    )
    total_completed = completed_learned + completed_taught
    credits_earned = int(
        conn.execute(
            "SELECT COALESCE(SUM(amount), 0) FROM ledger_entries WHERE member_id = ? AND entry_type = 'mentor_earning'",
            (member_id,),
        ).fetchone()[0]
    )

    achievements = [
        {
            "id": "first_learn",
            "title": "First Learning Session",
            "description": "Complete your first session as a learner.",
            "unlocked": completed_learned >= 1,
            "progress": f"{min(completed_learned, 1)}/1",
        },
        {
            "id": "first_teach",
            "title": "First Teaching Session",
            "description": "Complete your first session as a mentor.",
            "unlocked": completed_taught >= 1,
            "progress": f"{min(completed_taught, 1)}/1",
        },
        {
            "id": "five_sessions",
            "title": "Five Sessions Completed",
            "description": "Complete 5 total learning or teaching sessions.",
            "unlocked": total_completed >= 5,
            "progress": f"{min(total_completed, 5)}/5",
        },
        {
            "id": "skill_explorer",
            "title": "Skill Explorer",
            "description": "Book sessions across 3+ different categories.",
            "unlocked": distinct_categories >= 3,
            "progress": f"{min(distinct_categories, 3)}/3",
        },
    ]

    return {
        "member": member,
        "stats": {
            "available_credits": member["balance"],
            "upcoming_sessions": upcoming_count,
            "completed_learned": completed_learned,
            "completed_taught": completed_taught,
            "credits_earned": credits_earned,
            "streak_days": max(1, total_completed + upcoming_count),
        },
        "achievements": achievements,
    }
