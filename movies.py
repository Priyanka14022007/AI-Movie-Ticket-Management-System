
"""Movie catalogue loading and a content-based recommender."""
from __future__ import annotations

import re
from pathlib import Path

import pandas as pd
import streamlit as st
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

# Dataset location
BASE_DIR = Path(__file__).resolve().parent
DATA_FILE = BASE_DIR / "movies.csv"

_YEAR_RE = re.compile(r"\((\d{4})\)\s*$")


@st.cache_data(show_spinner=False)
def load_movies() -> pd.DataFrame:

    if not DATA_FILE.exists():
        raise FileNotFoundError(
            f"Movie dataset not found at: {DATA_FILE}"
        )

    df = pd.read_csv(DATA_FILE)

    df = df.dropna(subset=["title"])
    df = df.drop_duplicates("movie_id")

    df["genres"] = df["genres"].fillna("").str.replace(
        "(no genres listed)", "", regex=False
    )

    df["genre_list"] = df["genres"].apply(
        lambda g: [x for x in g.split("|") if x]
    )

    df["year"] = df["title"].str.extract(_YEAR_RE)[0].astype("Int64")

    df["name"] = df["title"].str.replace(
        _YEAR_RE, "", regex=True
    ).str.strip()

    df["poster"] = df["poster"].fillna("").str.strip()

    return df.reset_index(drop=True)


def all_genres(df: pd.DataFrame) -> list[str]:
    return sorted({
        g for gl in df["genre_list"] for g in gl
    })


@st.cache_resource(show_spinner=False)
def _similarity_matrix(genres: tuple[str, ...]):

    """TF-IDF over genre tokens -> cosine similarity between every pair of movies."""

    vec = TfidfVectorizer(
        tokenizer=lambda s: s.split("|"),
        token_pattern=None,
        lowercase=False
    )

    return cosine_similarity(vec.fit_transform(genres))


def recommend_similar(
    df: pd.DataFrame,
    movie_id: int,
    n: int = 8
) -> pd.DataFrame:

    """Movies most similar to movie_id by genre profile."""

    sim = _similarity_matrix(tuple(df["genres"]))

    idx = df.index[df["movie_id"] == movie_id][0]

    out = df.assign(score=sim[idx]).drop(index=idx)

    out = out.sort_values(
        ["score", "year"],
        ascending=[False, False]
    ).head(n)

    return out[out["score"] > 0]


def recommend_by_genres(
    df: pd.DataFrame,
    genres: list[str],
    n: int = 8
) -> pd.DataFrame:

    """Movies matching the most of the chosen genres."""

    if not genres:
        return df.head(0)

    wanted = set(genres)

    score = df["genre_list"].apply(
        lambda gl: len(wanted & set(gl)) / len(wanted)
    )

    out = df.assign(score=score)

    return out[out["score"] > 0].sort_values(
        ["score", "year"],
        ascending=False
    ).head(n)
