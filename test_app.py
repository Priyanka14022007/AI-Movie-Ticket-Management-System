"""Smoke tests: run with `python -m pytest -q` (needs pytest)."""
import booking as bk
import movies as mv
from streamlit.testing.v1 import AppTest


def test_luhn_and_validators():
    assert bk.luhn_ok("4111 1111 1111 1111") and not bk.luhn_ok("4111 1111 1111 1112")
    assert bk.valid_phone("9876543210") and not bk.valid_phone("12345")
    assert bk.valid_upi("ravi@okhdfc") and not bk.valid_upi("ravi")


def test_pricing():
    p = bk.price_breakdown(["A1", "E2"])
    assert p["base"] == 450 and p["fee"] == 40 and p["total"] == 497.2


def test_recommender():
    df = mv.load_movies()
    r = mv.recommend_similar(df, int(df.movie_id[0]))
    assert len(r) and (r.score <= 1).all()


def test_app_runs_all_pages():
    at = AppTest.from_file("app.py", default_timeout=30).run()
    assert not at.exception
    for page in ["✨ For You", "🎟️ Book Tickets", "🧾 My Bookings", "👤 Profile"]:
        at.session_state["page"] = page
        at.run()
        assert not at.exception, page
