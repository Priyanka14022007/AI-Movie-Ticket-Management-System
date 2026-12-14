"""CineBook - AI-powered movie booking (Streamlit)."""
from __future__ import annotations

import html

import pandas as pd
import streamlit as st

import booking as bk
import movies as mv
import styles

st.set_page_config(page_title="CineBook", page_icon="🎬", layout="wide")

PAGES = ["🎞️ Now Showing", "✨ For You", "🎟️ Book Tickets", "🧾 My Bookings", "👤 Profile"]
PAGE_SIZE = 12
GRID_COLS = 4

ss = st.session_state
ss.setdefault("page", PAGES[0])
ss.setdefault("movie_id", None)
ss.setdefault("grid_page", 1)
ss.setdefault("profile", {"name": "", "email": "", "phone": ""})
ss.setdefault("last_booking", None)

df = mv.load_movies()

# Deferred navigation / resets (widget state can only change before the widget is drawn).
if "_goto" in ss:
    ss.page = ss.pop("_goto")
if ss.pop("_clear_seats", False):
    ss["seat_pick"] = []


def go(page: str, movie_id: int | None = None) -> None:
    """Callback: switch page (and optionally preselect a movie)."""
    ss.page = page
    if movie_id is not None:
        ss.movie_id = int(movie_id)


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.markdown("## 🎬 CineBook")
    theme = st.selectbox("Theme", list(styles.THEMES), key="theme")
    city = st.selectbox("City area", list(bk.CINEMAS), key="city")
    language = st.selectbox("Preferred language", bk.LANGUAGES, key="language")
    st.divider()
    p = ss.profile
    st.caption(f"Signed in as **{p['name']}**" if p["name"] else "Add your details in 👤 Profile")

styles.apply(theme)
st.markdown(
    '<div class="hero"><h1>🎬 CineBook</h1>'
    "<p>Discover movies, get smart recommendations and book your seats in seconds.</p></div>",
    unsafe_allow_html=True,
)
st.segmented_control("Navigate", PAGES, key="page", label_visibility="collapsed")
if ss.page is None:  # segmented_control can be deselected
    ss.page = PAGES[0]
    st.rerun()


# ------------------------------------------------------------------ helpers
def movie_card(row: pd.Series, key: str, score: float | None = None) -> None:
    with st.container(border=True):
        st.markdown(styles.poster_html(row["poster"], row["name"]), unsafe_allow_html=True)
        st.markdown(f'<div class="mtitle">{html.escape(row["name"])}</div>', unsafe_allow_html=True)
        year = "" if pd.isna(row["year"]) else row["year"]
        extra = f" · {score:.0%} match" if score is not None else ""
        st.markdown(f'<div class="myear">{year}{extra}</div>', unsafe_allow_html=True)
        st.markdown(styles.chips(row["genre_list"]), unsafe_allow_html=True)
        st.button("Book now", key=f"{key}_{row['movie_id']}", use_container_width=True,
                  on_click=go, args=(PAGES[2], row["movie_id"]))


def movie_grid(frame: pd.DataFrame, key: str, show_score: bool = False) -> None:
    rows = list(frame.iterrows())
    for i in range(0, len(rows), GRID_COLS):
        cols = st.columns(GRID_COLS)
        for col, (_, r) in zip(cols, rows[i:i + GRID_COLS]):
            with col:
                movie_card(r, key, r["score"] if show_score else None)


def seat_map(taken: set[str], selected: set[str]) -> str:
    out = ['<div class="screen"></div><div style="text-align:center;font-size:.7rem;'
           'color:var(--muted);margin-bottom:8px">ALL EYES THIS WAY · SCREEN</div>']
    for r in bk.SEAT_ROWS:
        cells = [f'<div class="rowlbl">{r}</div>']
        for n in range(1, bk.SEATS_PER_ROW + 1):
            s = f"{r}{n}"
            cls = "taken" if s in taken else "sel" if s in selected else "free"
            cells.append(f'<div class="seat {cls}">{n}</div>')
            if n == bk.SEATS_PER_ROW // 2:
                cells.append('<div style="width:14px"></div>')  # aisle
        out.append(f'<div class="seatrow">{"".join(cells)}'
                   f'<div class="rowlbl" style="width:90px;font-weight:400">₹{bk.ROW_PRICE[r]} {bk.ROW_TIER[r]}</div></div>')
    out.append('<div class="legend" style="text-align:center;margin-top:10px">'
               '<span>⬜ Available</span><span>🟧 Selected</span><span>▫️ Sold</span></div>')
    return "".join(out)


# ------------------------------------------------------------------ page: now showing
def page_browse() -> None:
    c1, c2, c3 = st.columns([3, 3, 2])
    query = c1.text_input("Search", placeholder="Search by title…", key="q")
    genres = c2.multiselect("Genres", mv.all_genres(df), key="genre_filter")
    sort = c3.selectbox("Sort by", ["Newest first", "Oldest first", "Title A–Z"], key="sort")

    view = df
    if query:
        view = view[view["title"].str.contains(query, case=False, regex=False)]
    if genres:
        view = view[view["genre_list"].apply(lambda gl: set(genres) <= set(gl))]
    view = {
        "Newest first": view.sort_values("year", ascending=False),
        "Oldest first": view.sort_values("year"),
        "Title A–Z": view.sort_values("name"),
    }[sort]

    if view.empty:
        st.info("No movies match your filters. Try clearing some.")
        return

    pages = max(1, -(-len(view) // PAGE_SIZE))
    ss.grid_page = min(ss.grid_page, pages)
    st.caption(f"{len(view)} movies")
    start = (ss.grid_page - 1) * PAGE_SIZE
    movie_grid(view.iloc[start:start + PAGE_SIZE], "browse")
    if pages > 1:
        _, mid, _ = st.columns([2, 3, 2])
        mid.number_input("Page", 1, pages, key="grid_page", help=f"{pages} pages")


# ------------------------------------------------------------------ page: recommendations
def page_recommend() -> None:
    st.subheader("✨ Movies picked for you")
    mode = st.radio("Recommend by", ["A movie I liked", "My favourite genres"], horizontal=True)
    if mode == "A movie I liked":
        liked = st.selectbox("Pick a movie you enjoyed", df["movie_id"],
                             format_func=lambda i: df.loc[df["movie_id"] == i, "title"].iloc[0])
        recs = mv.recommend_similar(df, liked, n=8)
    else:
        picks = st.multiselect("Choose genres", mv.all_genres(df), default=["Comedy", "Romance"])
        recs = mv.recommend_by_genres(df, picks, n=8)
    if recs.empty:
        st.info("Nothing to recommend yet — pick a movie or some genres.")
    else:
        st.caption("Ranked by genre similarity (TF-IDF + cosine similarity).")
        movie_grid(recs, "rec", show_score=True)


# ------------------------------------------------------------------ page: booking
def page_book() -> None:
    st.subheader("🎟️ Book tickets")
    if ss.movie_id is None:
        ss.movie_id = int(df["movie_id"].iloc[0])
    ids = list(df["movie_id"])
    mid = st.selectbox("Movie", ids, index=ids.index(ss.movie_id),
                       format_func=lambda i: df.loc[df["movie_id"] == i, "title"].iloc[0], key="movie_pick")
    ss.movie_id = int(mid)
    movie = df[df["movie_id"] == mid].iloc[0]

    c1, c2, c3, c4 = st.columns(4)
    day = c1.selectbox("Date", bk.available_dates(), format_func=lambda d: d.strftime("%a, %d %b"))
    cinema = c2.selectbox("Cinema", bk.CINEMAS[city])
    times = bk.upcoming_times(day)
    if not times:
        st.warning("All shows for today are over — pick another date.")
        return
    time = c3.selectbox("Show time", times)
    lang = c4.selectbox("Language", bk.LANGUAGES, index=bk.LANGUAGES.index(language))

    key = bk.show_key(int(mid), cinema, day, time)
    taken = bk.taken_seats(key)
    left, right = st.columns([3, 2], gap="large")

    with left:
        free = [s for s in bk.all_seats() if s not in taken]
        # Drop stale selections if the show changed.
        ss["seat_pick"] = [s for s in ss.get("seat_pick", []) if s in free]
        chosen = st.multiselect(f"Choose seats (max {bk.MAX_SEATS})", free, key="seat_pick",
                                max_selections=bk.MAX_SEATS)
        st.markdown(seat_map(taken, set(chosen)), unsafe_allow_html=True)

    with right:
        st.markdown(f"#### {movie['name']}")
        st.caption(f"{cinema}, {city} · {day:%a %d %b} · {time} · {lang}")
        if not chosen:
            st.info("Select seats to see the price.")
            return
        pr = bk.price_breakdown(chosen)
        st.markdown(f"**Seats:** {', '.join(sorted(chosen))}")
        st.write(f"Tickets: ₹{pr['base']:,.2f}")
        st.write(f"Convenience fee: ₹{pr['fee']:,.2f}")
        st.write(f"GST on fee (18%): ₹{pr['gst']:,.2f}")
        st.markdown(f"### Total: ₹{pr['total']:,.2f}")
        st.divider()
        payment_form(movie, key, cinema, day, time, lang, sorted(chosen), pr["total"])


def payment_form(movie, key, cinema, day, time, lang, seats, total) -> None:
    prof = ss.profile
    st.markdown("**Your details**")
    name = st.text_input("Full name", value=prof["name"], key="b_name")
    email = st.text_input("Email", value=prof["email"], key="b_email")
    phone = st.text_input("Phone", value=prof["phone"], key="b_phone", placeholder="10-digit mobile")

    method = st.radio("Payment method", bk.PAYMENT_METHODS, horizontal=True)
    errors: list[str] = []
    if not name.strip():
        errors.append("Enter your name.")
    if not bk.valid_email(email):
        errors.append("Enter a valid email.")
    if not bk.valid_phone(phone):
        errors.append("Enter a valid 10-digit Indian mobile number.")

    if method == "UPI":
        upi = st.text_input("UPI ID", placeholder="name@bank")
        if not bk.valid_upi(upi):
            errors.append("Enter a valid UPI ID (e.g. name@okhdfc).")
    elif method == "Credit / Debit Card":
        st.caption("🔒 Demo checkout: card details are validated here but never stored or sent anywhere.")
        card = st.text_input("Card number", max_chars=23)
        c1, c2 = st.columns(2)
        exp = c1.text_input("Expiry (MM/YY)", max_chars=5)
        cvv = c2.text_input("CVV", type="password", max_chars=4)
        if not bk.luhn_ok(card):
            errors.append("Card number looks invalid.")
        if not bk.valid_expiry(exp):
            errors.append("Expiry must be a future MM/YY.")
        if not (cvv.isdigit() and len(cvv) in (3, 4)):
            errors.append("CVV must be 3–4 digits.")
    else:
        st.selectbox("Bank", ["HDFC", "ICICI", "SBI", "Axis Bank", "Kotak Mahindra"])
        st.caption("You'd be redirected to your bank in a live system.")

    if errors:
        with st.expander(f"{len(errors)} thing(s) to fix before paying", expanded=False):
            for e in errors:
                st.write("• " + e)

    if st.button(f"Pay ₹{total:,.2f}", type="primary", disabled=bool(errors), use_container_width=True):
        try:
            with st.spinner("Processing payment…"):
                b = bk.create_booking(
                    show_key=key, movie=movie["title"], cinema=cinema, city=city, language=lang,
                    date=day.isoformat(), time=time, seats=seats, amount=total,
                    customer=name.strip(), email=email.strip(), phone=phone.strip(), payment=method,
                )
        except ValueError as e:
            st.error(str(e))
            return
        ss.profile = {"name": name.strip(), "email": email.strip(), "phone": phone.strip()}
        ss.last_booking = bk.asdict(b)
        ss["_goto"] = PAGES[3]  # applied before widgets are built on the next run
        ss["_clear_seats"] = True
        st.rerun()


# ------------------------------------------------------------------ page: my bookings
def page_my_bookings() -> None:
    st.subheader("🧾 My bookings")
    email = st.text_input("Look up by email", value=ss.profile["email"], key="lookup_email")
    if ss.last_booking:
        st.success(f"Booking confirmed! ID **{ss.last_booking['booking_id']}** 🎉")
        st.balloons()
        ss.last_booking = None
    if not bk.valid_email(email):
        st.info("Enter the email you booked with to see your tickets.")
        return
    rows = bk.bookings_for(email)
    if not rows:
        st.info("No bookings found for this email yet.")
        return
    for b in rows:
        active = b["status"] == "Confirmed"
        st.markdown(
            f'<div class="ticket"><b>{html.escape(b["movie"])}</b> '
            f'{"✅" if active else "❌ Cancelled"}<br>'
            f'{html.escape(b["cinema"])}, {html.escape(b["city"])} · {b["date"]} · {b["time"]} · {html.escape(b["language"])}<br>'
            f'Seats: <b>{", ".join(b["seats"])}</b> · ₹{b["amount"]:,.2f} · ID {b["booking_id"]}</div>',
            unsafe_allow_html=True,
        )
        c1, c2, _ = st.columns([1, 1, 4])
        if active:
            c1.download_button("Ticket", bk.ticket_text(b), f"{b['booking_id']}.txt", key=f"dl_{b['booking_id']}")
            if c2.button("Cancel", key=f"cx_{b['booking_id']}"):
                bk.cancel_booking(b["booking_id"], email)
                st.rerun()
        st.write("")


# ------------------------------------------------------------------ page: profile
def page_profile() -> None:
    st.subheader("👤 Profile")
    with st.form("profile_form"):
        name = st.text_input("Full name", value=ss.profile["name"])
        email = st.text_input("Email", value=ss.profile["email"])
        phone = st.text_input("Phone", value=ss.profile["phone"])
        saved = st.form_submit_button("Save profile")
    if saved:
        if not name.strip():
            st.error("Please enter your name.")
        elif not bk.valid_email(email):
            st.error("Please enter a valid email address.")
        elif not bk.valid_phone(phone):
            st.error("Please enter a valid 10-digit Indian mobile number.")
        else:
            ss.profile = {"name": name.strip(), "email": email.strip(), "phone": phone.strip()}
            st.success("Profile saved. It will pre-fill your bookings.")
    photo = st.file_uploader("Profile photo (optional)", type=["jpg", "jpeg", "png"])
    if photo:
        st.image(photo, width=160)


{
    PAGES[0]: page_browse,
    PAGES[1]: page_recommend,
    PAGES[2]: page_book,
    PAGES[3]: page_my_bookings,
    PAGES[4]: page_profile,
}[ss.page]()
