"""Shows, seats, pricing, validation and booking persistence."""
from __future__ import annotations

import hashlib
import json
import random
import re
import threading
import uuid
from dataclasses import asdict, dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

CINEMAS = {
    "Ghatkopar": ["R-City Cinemas", "PVR Ghatkopar"],
    "Vikhroli": ["INOX Vikhroli", "Cinepolis Vikhroli"],
    "Andheri": ["PVR Andheri", "Cinepolis Andheri"],
    "Kurla": ["PVR Phoenix Kurla", "Carnival Kurla"],
}
LANGUAGES = ["Hindi", "English", "Marathi", "Telugu", "Kannada", "Malayalam", "Tamil"]
SHOW_TIMES = ["10:00 AM", "01:00 PM", "04:00 PM", "07:00 PM", "10:00 PM"]
PAYMENT_METHODS = ["UPI", "Credit / Debit Card", "Net Banking"]

SEAT_ROWS = "ABCDEF"
SEATS_PER_ROW = 8
ROW_PRICE = {"A": 150, "B": 150, "C": 200, "D": 250, "E": 300, "F": 300}
ROW_TIER = {"A": "Economy", "B": "Economy", "C": "Standard", "D": "Prime", "E": "Premium", "F": "Premium"}
CONVENIENCE_FEE = 20  # per ticket
MAX_SEATS = 6
GST_RATE = 0.18  # on convenience fee

BOOKINGS_FILE = Path(__file__).parent / "data" / "bookings.json"
_lock = threading.Lock()

EMAIL_RE = re.compile(r"^[\w.+-]+@[\w-]+(\.[\w-]+)+$")
PHONE_RE = re.compile(r"^(?:\+91[\s-]?)?[6-9]\d{9}$")
UPI_RE = re.compile(r"^[\w.-]{2,}@[a-zA-Z]{2,}$")


# ---------- validation ----------
def valid_email(s: str) -> bool:
    return bool(EMAIL_RE.match(s.strip()))


def valid_phone(s: str) -> bool:
    return bool(PHONE_RE.match(s.strip()))


def valid_upi(s: str) -> bool:
    return bool(UPI_RE.match(s.strip()))


def luhn_ok(number: str) -> bool:
    digits = [int(c) for c in re.sub(r"\D", "", number)]
    if not 13 <= len(digits) <= 19:
        return False
    total = 0
    for i, d in enumerate(reversed(digits)):
        if i % 2:
            d = d * 2 - 9 if d > 4 else d * 2
        total += d
    return total % 10 == 0


def valid_expiry(s: str) -> bool:
    m = re.fullmatch(r"(0[1-9]|1[0-2])/(\d{2})", s.strip())
    if not m:
        return False
    month, year = int(m[1]), 2000 + int(m[2])
    today = date.today()
    return (year, month) >= (today.year, today.month)


# ---------- seats & pricing ----------
def all_seats() -> list[str]:
    return [f"{r}{n}" for r in SEAT_ROWS for n in range(1, SEATS_PER_ROW + 1)]


def show_key(movie_id: int, cinema: str, day: date, time: str) -> str:
    return f"{movie_id}|{cinema}|{day.isoformat()}|{time}"


def _pre_booked(key: str) -> set[str]:
    """Deterministic 'already sold' seats so each show looks realistic and stable."""
    seed = int(hashlib.sha256(key.encode()).hexdigest(), 16) % (2**32)
    rng = random.Random(seed)
    seats = all_seats()
    return set(rng.sample(seats, k=rng.randint(8, 18)))


def taken_seats(key: str) -> set[str]:
    taken = _pre_booked(key)
    for b in load_bookings():
        if b["show_key"] == key and b["status"] == "Confirmed":
            taken.update(b["seats"])
    return taken


def price_breakdown(seats: list[str]) -> dict[str, float]:
    base = sum(ROW_PRICE[s[0]] for s in seats)
    fee = CONVENIENCE_FEE * len(seats)
    gst = round(fee * GST_RATE, 2)
    return {"base": base, "fee": fee, "gst": gst, "total": round(base + fee + gst, 2)}


def available_dates(days: int = 7) -> list[date]:
    today = date.today()
    return [today + timedelta(days=i) for i in range(days)]


def upcoming_times(day: date) -> list[str]:
    """Hide shows that have already started today."""
    if day != date.today():
        return SHOW_TIMES
    now = datetime.now()
    return [t for t in SHOW_TIMES if datetime.strptime(t, "%I:%M %p").time() > now.time()]


# ---------- persistence ----------
@dataclass
class Booking:
    booking_id: str
    show_key: str
    movie: str
    cinema: str
    city: str
    language: str
    date: str
    time: str
    seats: list[str]
    amount: float
    customer: str
    email: str
    phone: str
    payment: str
    created: str
    status: str = "Confirmed"


def load_bookings() -> list[dict]:
    try:
        return json.loads(BOOKINGS_FILE.read_text())
    except (FileNotFoundError, json.JSONDecodeError):
        return []


def _save(rows: list[dict]) -> None:
    BOOKINGS_FILE.parent.mkdir(exist_ok=True)
    tmp = BOOKINGS_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(rows, indent=2))
    tmp.replace(BOOKINGS_FILE)


def create_booking(**kw) -> Booking:
    """Atomically re-check seat availability, then persist. Raises ValueError on conflict."""
    with _lock:
        rows = load_bookings()
        taken = _pre_booked(kw["show_key"]) | {
            s for r in rows if r["show_key"] == kw["show_key"] and r["status"] == "Confirmed" for s in r["seats"]
        }
        clash = sorted(set(kw["seats"]) & taken)
        if clash:
            raise ValueError(f"Seat(s) {', '.join(clash)} were just taken. Please pick again.")
        b = Booking(
            booking_id="CB" + uuid.uuid4().hex[:8].upper(),
            created=datetime.now().strftime("%Y-%m-%d %H:%M"),
            **kw,
        )
        rows.append(asdict(b))
        _save(rows)
        return b


def cancel_booking(booking_id: str, email: str) -> bool:
    with _lock:
        rows = load_bookings()
        for r in rows:
            if r["booking_id"] == booking_id and r["email"].lower() == email.lower():
                r["status"] = "Cancelled"
                _save(rows)
                return True
    return False


def bookings_for(email: str) -> list[dict]:
    email = email.strip().lower()
    return [b for b in reversed(load_bookings()) if b["email"].lower() == email]


def ticket_text(b: dict) -> str:
    return (
        "=== CINEBOOK E-TICKET ===\n"
        f"Booking ID : {b['booking_id']}\n"
        f"Movie      : {b['movie']} ({b['language']})\n"
        f"Cinema     : {b['cinema']}, {b['city']}\n"
        f"Show       : {b['date']} at {b['time']}\n"
        f"Seats      : {', '.join(b['seats'])}\n"
        f"Paid       : Rs. {b['amount']:.2f} via {b['payment']}\n"
        f"Name       : {b['customer']}\n"
        "Show this ticket at the counter. Enjoy the movie!\n"
    )
