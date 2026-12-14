# SkillSwap — Student Skill Exchange

SkillSwap is a peer-to-peer student skill exchange web application built with **Python (standard library HTTP server)**, **SQLite**, and **HTML, CSS, and vanilla JavaScript**.

## Local Run Command

```bash
cd /Users/yashtuniya/.gemini/antigravity/scratch/skillswap
python3 app.py
```

Open `http://localhost:8000` in your browser.

### Environment Variables
- `PORT`: HTTP port (default `8000`)
- `HOST`: Bind host (default `0.0.0.0`)
- `SKILLSWAP_DB_PATH`: Path to SQLite database file (default `./skillswap.db`)
- `ROLL_NUMBER` or `SKILLSWAP_ROLL_NO`: Displayed on the Home hero (default `2601040044`)

## Running Tests

```bash
python3 -m unittest discover -s tests -v
```

## Deployment Instructions (Python Host with Persistent SQLite)

### Option A: Render (Web Service + Persistent Disk)
1. Push this repository to GitHub.
2. In Render, create a **New Web Service** connected to the repository.
3. Set **Runtime** to `Python 3`.
4. Set **Build Command** to `pip install -r requirements.txt` (or leave empty, as SkillSwap uses Python stdlib).
5. Set **Start Command** to `python3 app.py`.
6. Add a **Persistent Disk** mounted at `/var/data`.
7. Add Environment Variable `SKILLSWAP_DB_PATH=/var/data/skillswap.db` (and optionally `ROLL_NUMBER=2601040044`).
8. Deploy — the public URL opens directly without sign-in.

### Option B: Railway (Service + Volume)
1. Push this repository to GitHub and create a new Railway project from the repo.
2. Attach a **Volume** mounted at `/data`.
3. Set `SKILLSWAP_DB_PATH=/data/skillswap.db`.
4. Set Start Command to `python3 app.py` (Railway automatically injects `PORT`).

## Submission Note

- **Completed Features**:
  - **Home**: Deep-pine rounded hero with Fraunces/DM Sans typography, pear-green & apricot overlapping floating cards, Roll no. `2601040044` badge (env-overridable), and "Find your next skill" featured cards.
  - **Marketplace**: 13 seeded offers (including Python fundamentals, Design in Figma, Speak with confidence, Java programming, and a Fully Booked offer), search by skill or mentor, Category & Level filters, sorting by cost or rating, and an accessible slot-picker `<dialog>`.
  - **Credit Wallet**: Balance computed as `10 + SUM(ledger_entries.amount)` with full ledger history showing booking debits, refunds, and mentor earnings with booking IDs.
  - **Session Booking**: Atomic SQLite `BEGIN IMMEDIATE` transactions enforcing all 5 validations (no self-booking, sufficient credits, future unbooked slot within 7 days, max 3 active bookings, no overlapping active bookings while allowing touching end/start times).
  - **My Sessions**: Full refund at `>= 2 hours` before start, `floor(cost / 2)` refund at `< 2 hours`, automatic reopening of future slots, and one-time 1–5 rating after completion.
  - **Mentor Desk**: Offer creation with future slots within 7 days, start-time-ordered mentor bookings list, and mentor-only completion once start time arrives (crediting the mentor once).
- **AI Tools Used**: Antigravity AI coding assistant for architecture, implementation, and test verification.
- **Known Issues**: None observed in automated tests; public cloud deployment cannot be executed from this local workspace without external hosting credentials.
