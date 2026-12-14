"""SkillSwap HTTP server and REST API using Python standard library."""

from __future__ import annotations

import io
import json
import mimetypes
import os
import re
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

import db

BASE_DIR = Path(__file__).resolve().parent
PAGES_DIR = BASE_DIR / "pages"
STATIC_DIR = BASE_DIR / "static"

PAGE_ROUTES = {
    "/": "index.html",
    "/marketplace": "marketplace.html",
    "/wallet": "wallet.html",
    "/my-sessions": "my_sessions.html",
    "/mentor-desk": "mentor_desk.html",
    "/leaderboard": "leaderboard.html",
    "/messages": "messages.html",
}


def get_roll_number() -> str:
    """Return configured roll number, defaulting to 2601040044."""
    return os.environ.get("SKILLSWAP_ROLL_NO") or os.environ.get("ROLL_NUMBER") or "2601040044"


_INITIALIZED_DBS: set[str] = set()


def _resolve_db_path(server: Any) -> str:
    db_path = getattr(server, "db_path", None) or db.get_db_path()
    if db_path not in _INITIALIZED_DBS:
        db.init_db(db_path, seed=True)
        _INITIALIZED_DBS.add(db_path)
    return db_path


class SkillSwapHandler(BaseHTTPRequestHandler):
    """HTTP request handler for SkillSwap pages, static assets, and JSON API."""

    server_version = "SkillSwap/1.0"

    def log_message(self, format: str, *args: Any) -> None:
        if os.environ.get("SKILLSWAP_QUIET") == "1":
            return
        super().log_message(format, *args)

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, filename: str) -> None:
        file_path = PAGES_DIR / filename
        if not file_path.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Page not found."})
            return
        html = file_path.read_text(encoding="utf-8")
        html = html.replace("{{ROLL_NUMBER}}", get_roll_number())
        body = html.encode("utf-8")
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_static(self, rel_path: str) -> None:
        safe_path = (STATIC_DIR / rel_path.lstrip("/")).resolve()
        if not str(safe_path).startswith(str(STATIC_DIR.resolve())) or not safe_path.is_file():
            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Static file not found."})
            return
        mime_type, _ = mimetypes.guess_type(str(safe_path))
        data = safe_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", f"{mime_type or 'application/octet-stream'}; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _read_json_body(self) -> dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            data = json.loads(raw.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise db.DomainError("Invalid JSON request body.") from exc
        if not isinstance(data, dict):
            raise db.DomainError("JSON body must be an object.")
        return data

    def _parse_int(self, value: Any, field_name: str) -> int:
        try:
            if isinstance(value, bool):
                raise ValueError
            return int(value)
        except (TypeError, ValueError) as exc:
            raise db.DomainError(f"Invalid {field_name}.") from exc

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path
        qs = parse_qs(parsed.query)

        if path in PAGE_ROUTES:
            self._send_html(PAGE_ROUTES[path])
            return

        if path.startswith("/static/"):
            self._send_static(path[len("/static/") :])
            return

        if path == "/api/health":
            self._send_json(HTTPStatus.OK, {"status": "ok", "roll_number": get_roll_number()})
            return

        db_path = _resolve_db_path(getattr(self, "server", None))
        conn = db.get_connection(db_path)
        try:
            if path == "/api/members":
                self._send_json(
                    HTTPStatus.OK,
                    {"members": db.list_members(conn), "roll_number": get_roll_number()},
                )
                return

            if path == "/api/offers":
                search = qs.get("search", [""])[0]
                category = qs.get("category", [""])[0]
                level = qs.get("level", [""])[0]
                sort = qs.get("sort", ["rating_desc"])[0]
                offers = db.list_offers(conn, search=search, category=category, level=level, sort=sort)
                self._send_json(HTTPStatus.OK, {"offers": offers})
                return

            if path == "/api/wallet":
                member_id = self._parse_int(qs.get("member_id", ["1"])[0], "member_id")
                summary = db.get_wallet_summary(conn, member_id)
                self._send_json(HTTPStatus.OK, summary)
                return

            if path == "/api/my-sessions":
                member_id = self._parse_int(qs.get("member_id", ["1"])[0], "member_id")
                member = db.get_member(conn, member_id)
                bookings = db.list_learner_bookings(conn, member_id)
                self._send_json(HTTPStatus.OK, {"member": member, "bookings": bookings})
                return

            if path == "/api/mentor-desk":
                member_id = self._parse_int(qs.get("member_id", ["1"])[0], "member_id")
                member = db.get_member(conn, member_id)
                all_offers = db.list_offers(conn)
                mentor_offers = [o for o in all_offers if int(o["mentor_id"]) == member_id]
                bookings = db.list_mentor_bookings(conn, member_id)
                self._send_json(
                    HTTPStatus.OK,
                    {"member": member, "offers": mentor_offers, "bookings": bookings},
                )
                return

            if path == "/api/leaderboard":
                self._send_json(HTTPStatus.OK, {"leaderboard": db.get_leaderboard(conn)})
                return

            if path == "/api/messages":
                member_id = self._parse_int(qs.get("member_id", ["1"])[0], "member_id")
                messages = db.list_messages(conn, member_id)
                self._send_json(HTTPStatus.OK, {"messages": messages})
                return

            if path == "/api/wishlist":
                member_id = self._parse_int(qs.get("member_id", ["1"])[0], "member_id")
                self._send_json(HTTPStatus.OK, {"wishlist_ids": db.get_wishlist_ids(conn, member_id)})
                return

            if path == "/api/notifications":
                member_id = self._parse_int(qs.get("member_id", ["1"])[0], "member_id")
                self._send_json(HTTPStatus.OK, {"notifications": db.list_notifications(conn, member_id)})
                return

            if path == "/api/dashboard":
                member_id = self._parse_int(qs.get("member_id", ["1"])[0], "member_id")
                self._send_json(HTTPStatus.OK, db.get_dashboard_summary(conn, member_id))
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})
        except db.DomainError as err:
            self._send_json(err.status_code, {"error": err.message})
        finally:
            conn.close()

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        path = parsed.path

        db_path = _resolve_db_path(getattr(self, "server", None))
        conn = db.get_connection(db_path)
        try:
            body = self._read_json_body()

            if path == "/api/bookings":
                learner_id = self._parse_int(body.get("learner_id"), "learner_id")
                offer_id = self._parse_int(body.get("offer_id"), "offer_id")
                slot_id = self._parse_int(body.get("slot_id"), "slot_id")
                result = db.book_session(conn, learner_id=learner_id, offer_id=offer_id, slot_id=slot_id)
                self._send_json(HTTPStatus.CREATED, result)
                return

            cancel_match = re.fullmatch(r"/api/bookings/(\d+)/cancel", path)
            if cancel_match:
                booking_id = int(cancel_match.group(1))
                member_id = self._parse_int(body.get("member_id"), "member_id")
                result = db.cancel_booking(conn, booking_id=booking_id, member_id=member_id)
                self._send_json(HTTPStatus.OK, result)
                return

            complete_match = re.fullmatch(r"/api/bookings/(\d+)/complete", path)
            if complete_match:
                booking_id = int(complete_match.group(1))
                mentor_id = self._parse_int(body.get("mentor_id"), "mentor_id")
                result = db.complete_booking(conn, booking_id=booking_id, mentor_id=mentor_id)
                self._send_json(HTTPStatus.OK, result)
                return

            rate_match = re.fullmatch(r"/api/bookings/(\d+)/rate", path)
            if rate_match:
                booking_id = int(rate_match.group(1))
                learner_id = self._parse_int(body.get("learner_id"), "learner_id")
                score = self._parse_int(body.get("score"), "score")
                comment = str(body.get("comment", ""))
                result = db.rate_booking(
                    conn, booking_id=booking_id, learner_id=learner_id, score=score, comment=comment
                )
                self._send_json(HTTPStatus.CREATED, result)
                return

            if path == "/api/offers":
                mentor_id = self._parse_int(body.get("mentor_id"), "mentor_id")
                duration = self._parse_int(body.get("duration_minutes"), "duration_minutes")
                cost = self._parse_int(body.get("credit_cost"), "credit_cost")
                slot_starts = body.get("slot_starts")
                if not isinstance(slot_starts, list):
                    raise db.DomainError("slot_starts must be a list of date/time strings.")
                result = db.create_offer(
                    conn,
                    mentor_id=mentor_id,
                    title=str(body.get("title", "")),
                    category=str(body.get("category", "")),
                    level=str(body.get("level", "")),
                    duration_minutes=duration,
                    credit_cost=cost,
                    slot_starts=[str(s) for s in slot_starts],
                    description=str(body.get("description", "")),
                )
                self._send_json(HTTPStatus.CREATED, result)
                return

            if path == "/api/messages":
                sender_id = self._parse_int(body.get("sender_id"), "sender_id")
                recipient_id = self._parse_int(body.get("recipient_id"), "recipient_id")
                msg_body = str(body.get("body", ""))
                result = db.send_message_db(conn, sender_id=sender_id, recipient_id=recipient_id, body=msg_body)
                self._send_json(HTTPStatus.CREATED, result)
                return

            if path == "/api/members":
                result = db.create_member(
                    conn,
                    name=str(body.get("name", "")),
                    major=str(body.get("major", "Computer Science")),
                    year=str(body.get("year", "Freshman")),
                )
                self._send_json(HTTPStatus.CREATED, result)
                return

            if path == "/api/wishlist":
                member_id = self._parse_int(body.get("member_id"), "member_id")
                offer_id = self._parse_int(body.get("offer_id"), "offer_id")
                result = db.toggle_wishlist(conn, member_id=member_id, offer_id=offer_id)
                self._send_json(HTTPStatus.OK, result)
                return

            if path == "/api/notifications/read-all":
                member_id = self._parse_int(body.get("member_id"), "member_id")
                result = db.mark_all_notifications_read(conn, member_id=member_id)
                self._send_json(HTTPStatus.OK, result)
                return

            self._send_json(HTTPStatus.NOT_FOUND, {"error": "Endpoint not found."})
        except db.DomainError as err:
            self._send_json(err.status_code, {"error": err.message})
        finally:
            conn.close()


def create_server(host: str = "0.0.0.0", port: int = 8000, db_path: str | None = None) -> ThreadingHTTPServer:
    """Initialize SQLite and create a configured ThreadingHTTPServer."""
    resolved_db = db_path or db.get_db_path()
    db.init_db(resolved_db, seed=True)
    _INITIALIZED_DBS.add(resolved_db)
    server = ThreadingHTTPServer((host, port), SkillSwapHandler)
    server.db_path = resolved_db  # type: ignore[attr-defined]
    return server


# Export Vercel BaseHTTPRequestHandler entrypoint
handler = SkillSwapHandler


class _WsgiAdapter(SkillSwapHandler):
    """Lightweight WSGI adapter around SkillSwapHandler for Gunicorn/WSGI/Vercel hosts."""

    def __init__(self, method: str, path: str, headers: dict[str, str], body: bytes) -> None:
        self.command = method
        self.path = path
        self.request_version = "HTTP/1.1"
        self.headers = headers  # type: ignore[assignment]
        self.rfile = io.BytesIO(body)
        self.wfile = io.BytesIO()
        self.server = None  # type: ignore[assignment]
        self._status = 200
        self._resp_headers: list[tuple[str, str]] = []

    def send_response(self, code: int, message: str | None = None) -> None:
        self._status = int(code)

    def send_header(self, keyword: str, value: str) -> None:
        self._resp_headers.append((keyword, value))

    def end_headers(self) -> None:
        pass


def application(environ: dict[str, Any], start_response: Any) -> list[bytes]:
    """WSGI entrypoint compatible with Gunicorn, Render, and Vercel Python runtime."""
    method = environ.get("REQUEST_METHOD", "GET").upper()
    path = environ.get("PATH_INFO", "/")
    query = environ.get("QUERY_STRING", "")
    full_path = f"{path}?{query}" if query else path
    length = int(environ.get("CONTENT_LENGTH") or "0")
    body = environ["wsgi.input"].read(length) if length > 0 and "wsgi.input" in environ else b""
    headers = {"Content-Length": str(len(body))}
    req_handler = _WsgiAdapter(method, full_path, headers, body)
    if method == "POST":
        req_handler.do_POST()
    else:
        req_handler.do_GET()
    reason = HTTPStatus(req_handler._status).phrase
    start_response(f"{req_handler._status} {reason}", req_handler._resp_headers)
    return [req_handler.wfile.getvalue()]


app = application


def main() -> None:
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", "8000"))
    server = create_server(host=host, port=port)
    print(f"SkillSwap running at http://localhost:{port} (Roll no. {get_roll_number()})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down SkillSwap...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
