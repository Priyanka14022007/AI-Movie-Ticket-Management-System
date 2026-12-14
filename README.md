# 🎬 CineBook – AI-Based Movie Booking System

Streamlit app to browse movies, get AI recommendations, pick seats on a live seat map and book tickets.

## Features
- **Now Showing** – search, multi-genre filter, sorting, pagination, poster fallback for dead links
- **For You** – content-based recommender (TF-IDF on genres + cosine similarity), by movie or by genres
- **Book Tickets** – date / cinema / time / language, interactive seat map (sold seats, tiered pricing, aisle),
  price breakdown (tickets + convenience fee + GST), double-booking protection
- **Payments (demo)** – UPI, card (Luhn + expiry + CVV validation), net banking. Card details are never stored
- **My Bookings** – look up by email, download e-ticket, cancel
- **Profile** – validated details that pre-fill checkout
- 6 colour themes incl. dark mode

## Run
```bash
pip install -r requirements.txt
streamlit run app.py
python -m pytest -q      # tests
```

## Structure
| File | Purpose |
|---|---|
| `app.py` | UI and page flow |
| `movies.py` | catalogue loading + recommender |
| `booking.py` | seats, pricing, validation, bookings storage (`data/bookings.json`) |
| `styles.py` | themes and CSS |
| `data/movies.csv` | cleaned catalogue (240 movies) |

> Real payment gateway integration (Razorpay/Stripe) is the natural next step; bookings are stored in a JSON file,
> swap `booking.py` persistence for a database for production.
