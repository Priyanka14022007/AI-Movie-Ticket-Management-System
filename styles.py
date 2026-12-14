"""Theme palettes and CSS."""
from __future__ import annotations

import html

import streamlit as st

# name -> (background, surface, accent)
THEMES = {
    "Midnight": ("#0F1320", "#171C2E", "#F5B544"),
    "Sky Blue": ("#F5F9FF", "#E5EFFB", "#2F7BD6"),
    "Mint": ("#F4FAF5", "#E1F1E5", "#3E8A59"),
    "Rose": ("#FFF6F8", "#F8E5EC", "#C95584"),
    "Cream": ("#FFFAF2", "#F3EBDD", "#A67A3D"),
    "Lavender": ("#F8F5FF", "#ECE5F8", "#7F5BB8"),
}
DARK = {"Midnight"}

def apply(theme: str) -> None:
    bg, surface, accent = THEMES[theme]
    text = "#EDEFF5" if theme in DARK else "#263449"
    muted = "#9AA3B8" if theme in DARK else "#6B7688"
    st.markdown(
        f"""
<style>
:root {{ --accent:{accent}; --surface:{surface}; --text:{text}; --muted:{muted}; }}
.stApp {{ background:{bg}; color:{text}; }}
[data-testid="stSidebar"] {{ background:{surface}; }}
h1,h2,h3,h4,label,.stMarkdown,p,span {{ color:{text}; }}
.stButton > button, .stDownloadButton > button {{
    background:{accent}; color:#fff; border:none; border-radius:10px; font-weight:600;
}}
.stButton > button:hover {{ filter:brightness(1.1); color:#fff; }}
.stButton > button:disabled {{ opacity:.45; }}
.hero {{ padding:1.2rem 1.5rem; border-radius:16px; margin-bottom:1rem;
        background:linear-gradient(120deg,{accent},{surface}); }}
.hero h1 {{ margin:0; color:#fff; font-size:2rem; }}
.hero p {{ margin:.2rem 0 0; color:#ffffffd0; }}
.pwrap {{ width:100%; aspect-ratio:2/3; border-radius:12px; overflow:hidden; position:relative;
         background:linear-gradient(160deg,#394150,#1f2430); display:flex; align-items:center;
         justify-content:center; color:#aab; font-size:.9rem; text-align:center; padding:8px; }}
.pwrap img {{ position:absolute; inset:0; width:100%; height:100%; object-fit:cover; }}
.pwrap img::after {{ content:"🎬 " attr(alt); position:absolute; inset:0; display:flex; align-items:center;
                    justify-content:center; text-align:center; padding:8px; background:#2a303d; color:#aab; }}
.chips {{ min-height:54px; }}
[data-testid="stHeader"] {{ background:transparent; }}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"] {{ background:{surface} !important; border:1px solid {accent}55 !important; }}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"] * {{ color:{text} !important; }}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"][aria-checked="true"] {{ background:{accent} !important; }}
[data-testid="stButtonGroup"] button[data-variant="segmented_control"][aria-checked="true"] * {{ color:#fff !important; }}
[data-testid="stAlert"] * {{ color:#1b2a41 !important; }}
.mtitle {{ font-weight:700; font-size:1.02rem; line-height:1.25; min-height:2.5em; margin:.5rem 0 .1rem;
          display:-webkit-box; -webkit-line-clamp:2; -webkit-box-orient:vertical; overflow:hidden; }}
.myear {{ color:{muted}; font-size:.85rem; }}
.chip {{ display:inline-block; padding:1px 9px; margin:2px 3px 2px 0; border-radius:999px;
        font-size:.72rem; background:{surface}; color:{text}; border:1px solid {accent}55; }}
.screen {{ height:8px; border-radius:50% 50% 0 0; margin:6px 12% 18px;
          background:linear-gradient({accent},transparent); }}
.seatrow {{ display:flex; gap:6px; justify-content:center; margin:5px 0; align-items:center; }}
.seat {{ width:34px; height:30px; border-radius:7px 7px 3px 3px; font-size:.7rem; display:flex;
        align-items:center; justify-content:center; font-weight:600; }}
.seat.free {{ background:{surface}; border:1px solid {accent}; color:{text}; }}
.seat.taken {{ background:#8885; color:#888; text-decoration:line-through; }}
.seat.sel {{ background:{accent}; color:#fff; }}
.rowlbl {{ width:20px; font-weight:700; color:{muted}; font-size:.8rem; }}
.legend span {{ margin-right:1rem; font-size:.8rem; color:{muted}; }}
.ticket {{ border:2px dashed {accent}; border-radius:14px; padding:1rem 1.3rem; background:{surface}; }}
</style>
""",
        unsafe_allow_html=True,
    )


def poster_html(url: str, title: str = "") -> str:
    """Poster with a styled fallback box if the image link is missing or dead."""
    label = html.escape(title)
    img = (f'<img loading="lazy" referrerpolicy="no-referrer" alt="{label}" '
           f'src="{html.escape(url, quote=True)}">') if url else ""
    return f'<div class="pwrap">🎬<br>{label}{img}</div>'


def chips(genres: list[str]) -> str:
    inner = "".join(f'<span class="chip">{html.escape(g)}</span>' for g in genres[:3])
    return f'<div class="chips">{inner}</div>'
