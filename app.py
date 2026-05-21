from datetime import datetime
from html import escape

import pandas as pd
import streamlit as st
from pymongo import DESCENDING, MongoClient
from pymongo.errors import PyMongoError, ServerSelectionTimeoutError


# -----------------------------
# PAGE CONFIGURATION
# -----------------------------
st.set_page_config(
    page_title="Music Play History System",
    page_icon=":musical_note:",
    layout="wide",
    initial_sidebar_state="expanded",
)


# -----------------------------
# CONSTANTS
# -----------------------------
MONGO_URI = "mongodb://localhost:27017/"
DB_NAME = "music_play_history"
SONGS_COLLECTION = "songs"
STREAM_LOGS_COLLECTION = "stream_logs"


# -----------------------------
# CUSTOM SPOTIFY-LIKE STYLING
# -----------------------------
st.markdown(
    """
    <style>
        :root {
            --spotify-green: #1DB954;
            --spotify-green-soft: rgba(29, 185, 84, 0.15);
            --panel: #181818;
            --panel-light: #222222;
            --text-muted: #B3B3B3;
        }

        .stApp {
            background: linear-gradient(180deg, #121212 0%, #0A0A0A 100%);
            color: #FFFFFF;
        }

        [data-testid="stSidebar"] {
            background: #000000;
            border-right: 1px solid #242424;
        }

        [data-testid="stSidebar"] * {
            color: #FFFFFF;
        }

        .main-title {
            font-size: 2.5rem;
            font-weight: 800;
            margin-bottom: 0.25rem;
            letter-spacing: 0;
        }

        .subtitle {
            color: var(--text-muted);
            margin-bottom: 1.5rem;
        }

        .metric-card {
            background: var(--panel);
            border: 1px solid #282828;
            border-radius: 8px;
            padding: 1rem;
            min-height: 96px;
        }

        .metric-label {
            color: var(--text-muted);
            font-size: 0.85rem;
            margin-bottom: 0.35rem;
        }

        .metric-value {
            color: #FFFFFF;
            font-size: 1.65rem;
            font-weight: 800;
        }

        .song-card {
            background: var(--panel);
            border: 1px solid #282828;
            border-radius: 8px;
            padding: 1rem 1.1rem;
            margin-bottom: 0.75rem;
            transition: border-color 0.15s ease, background 0.15s ease;
        }

        .song-card:hover {
            background: var(--panel-light);
            border-color: var(--spotify-green);
        }

        .song-title {
            font-size: 1.05rem;
            font-weight: 750;
            margin-bottom: 0.3rem;
            color: #FFFFFF;
        }

        .song-meta {
            color: var(--text-muted);
            font-size: 0.9rem;
            line-height: 1.55;
            overflow-wrap: anywhere;
        }

        .section-title {
            font-size: 1.4rem;
            font-weight: 800;
            margin: 1.2rem 0 0.8rem;
        }

        .footer {
            color: var(--text-muted);
            text-align: center;
            border-top: 1px solid #242424;
            margin-top: 2rem;
            padding-top: 1rem;
            font-size: 0.9rem;
        }

        div[data-testid="stMetric"] {
            background: var(--panel);
            border: 1px solid #282828;
            border-radius: 8px;
            padding: 1rem;
        }

        div[data-testid="stMetricValue"] {
            color: var(--spotify-green);
        }

        .stButton > button,
        .stDownloadButton > button {
            border-radius: 999px;
            border: 0;
            background: var(--spotify-green);
            color: #000000;
            font-weight: 800;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


# -----------------------------
# DATABASE HELPERS
# -----------------------------
@st.cache_resource(show_spinner=False)
def connect_db():
    """Connect to MongoDB and return the project database."""
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
    client.admin.command("ping")
    return client[DB_NAME]


def get_collection_counts(db):
    """Return high-level collection counts for the sidebar."""
    songs_count = db[SONGS_COLLECTION].count_documents({})
    stream_logs_count = db[STREAM_LOGS_COLLECTION].count_documents({})
    users_count = len(db[STREAM_LOGS_COLLECTION].distinct("user_id"))
    return songs_count, stream_logs_count, users_count


def get_users(db):
    """Fetch all known users from stream logs."""
    return sorted(user for user in db[STREAM_LOGS_COLLECTION].distinct("user_id") if user)


def get_recently_played(db, user_id, limit=10):
    """Fetch the latest played songs for one user."""
    return list(
        db[STREAM_LOGS_COLLECTION]
        .find(
            {"user_id": user_id},
            {
                "_id": 0,
                "user_id": 1,
                "played_at": 1,
                "song_id": 1,
                "song_name": 1,
                "artist": 1,
            },
        )
        .sort("played_at", DESCENDING)
        .limit(limit)
    )


def get_top_songs(db, user_id, limit=10):
    """Find the most played songs for the selected user."""
    pipeline = [
        {"$match": {"user_id": user_id}},
        {
            "$group": {
                "_id": {"song_id": "$song_id", "song_name": "$song_name", "artist": "$artist"},
                "plays": {"$sum": 1},
            }
        },
        {"$sort": {"plays": -1, "_id.song_name": 1}},
        {"$limit": limit},
        {
            "$project": {
                "_id": 0,
                "song_id": "$_id.song_id",
                "song_name": "$_id.song_name",
                "artist": "$_id.artist",
                "plays": 1,
            }
        },
    ]
    return list(db[STREAM_LOGS_COLLECTION].aggregate(pipeline))


def get_user_stats(db, user_id):
    """Return total streams, favorite artists, and activity over time."""
    stream_logs = db[STREAM_LOGS_COLLECTION]

    total_streams = stream_logs.count_documents({"user_id": user_id})

    favorite_artists = list(
        stream_logs.aggregate(
            [
                {"$match": {"user_id": user_id}},
                {"$group": {"_id": "$artist", "plays": {"$sum": 1}}},
                {"$sort": {"plays": -1, "_id": 1}},
                {"$limit": 10},
                {"$project": {"_id": 0, "artist": "$_id", "plays": 1}},
            ]
        )
    )

    activity = list(
        stream_logs.aggregate(
            [
                {"$match": {"user_id": user_id, "played_at": {"$type": "date"}}},
                {
                    "$group": {
                        "_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$played_at"}},
                        "streams": {"$sum": 1},
                    }
                },
                {"$sort": {"_id": 1}},
                {"$project": {"_id": 0, "date": "$_id", "streams": 1}},
            ]
        )
    )

    return {
        "total_streams": total_streams,
        "favorite_artists": favorite_artists,
        "activity": activity,
    }


def search_songs(db, song_query="", artist_query="", limit=25):
    """Search songs by name and artist across the songs collection."""
    filters = []

    if song_query.strip():
        filters.append({"name": {"$regex": song_query.strip(), "$options": "i"}})

    if artist_query.strip():
        filters.append({"artists": {"$regex": artist_query.strip(), "$options": "i"}})

    if not filters:
        return []

    query = {"$and": filters} if len(filters) > 1 else filters[0]
    return list(
        db[SONGS_COLLECTION]
        .find(
            query,
            {
                "_id": 0,
                "id": 1,
                "name": 1,
                "artists": 1,
                "year": 1,
                "popularity": 1,
            },
        )
        .limit(limit)
    )


# -----------------------------
# FORMAT HELPERS
# -----------------------------
def format_datetime(value):
    """Convert MongoDB datetime values into a clean UI string."""
    if isinstance(value, datetime):
        return value.strftime("%d %b %Y, %I:%M %p")
    return str(value) if value else "Unknown time"


def safe_text(value, fallback="Unknown"):
    """Escape text before inserting database values into custom HTML."""
    if value is None or value == "":
        return fallback
    return escape(str(value))


def dataframe_from_records(records):
    """Create a DataFrame safely from MongoDB records."""
    return pd.DataFrame(records) if records else pd.DataFrame()


# -----------------------------
# APPLICATION
# -----------------------------
st.markdown('<div class="main-title">Music Play History System</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="subtitle">MongoDB-powered playback history, recent streams, and listener analytics.</div>',
    unsafe_allow_html=True,
)

try:
    with st.spinner("Connecting to MongoDB..."):
        database = connect_db()
except (ServerSelectionTimeoutError, PyMongoError) as exc:
    st.error(
        "Could not connect to MongoDB. Make sure MongoDB is running locally at "
        "`mongodb://localhost:27017/`."
    )
    st.caption(f"Connection details: {exc}")
    st.stop()

try:
    with st.spinner("Loading dashboard data..."):
        total_songs, total_stream_logs, total_users = get_collection_counts(database)
        users = get_users(database)
except PyMongoError as exc:
    st.error("MongoDB query failed while loading dashboard data.")
    st.caption(f"Query details: {exc}")
    st.stop()

with st.sidebar:
    st.title("Library")

    if not users:
        st.warning("No users found in stream_logs.")
        selected_user = None
    else:
        selected_user = st.selectbox("Select user", users)

    st.markdown("---")
    st.metric("Total songs", f"{total_songs:,}")
    st.metric("Total stream logs", f"{total_stream_logs:,}")
    st.metric("Total users", f"{total_users:,}")

if not selected_user:
    st.info("Add stream logs with user IDs to start exploring listening history.")
    st.markdown('<div class="footer">Built using MongoDB + Streamlit</div>', unsafe_allow_html=True)
    st.stop()

try:
    with st.spinner(f"Fetching music history for {selected_user}..."):
        recent_songs = get_recently_played(database, selected_user)
        top_songs = get_top_songs(database, selected_user)
        user_stats = get_user_stats(database, selected_user)
except PyMongoError as exc:
    st.error("MongoDB query failed while loading the selected user.")
    st.caption(f"Query details: {exc}")
    st.stop()

stats_left, stats_middle, stats_right = st.columns(3)
stats_left.metric("Selected user", selected_user)
stats_middle.metric("Total streams", f"{user_stats['total_streams']:,}")
stats_right.metric("Recent songs shown", len(recent_songs))

st.markdown('<div class="section-title">Recently Played</div>', unsafe_allow_html=True)

if not recent_songs:
    st.info("This user has no recent streams yet.")
else:
    for song in recent_songs:
        song_name = safe_text(song.get("song_name"), "Unknown song")
        artist = safe_text(song.get("artist"), "Unknown artist")
        played_at = safe_text(format_datetime(song.get("played_at")), "Unknown time")
        song_id = safe_text(song.get("song_id"), "Unknown ID")

        st.markdown(
            f"""
            <div class="song-card">
                <div class="song-title">{song_name}</div>
                <div class="song-meta">
                    Artist: {artist}<br>
                    Played: {played_at}<br>
                    Song ID: {song_id}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

st.markdown('<div class="section-title">Analytics</div>', unsafe_allow_html=True)

analytics_left, analytics_right = st.columns([1, 1], gap="large")

with analytics_left:
    st.subheader("Most Played Songs")
    top_songs_df = dataframe_from_records(top_songs)

    if top_songs_df.empty:
        st.info("No song analytics available for this user.")
    else:
        chart_df = top_songs_df[["song_name", "plays"]].set_index("song_name")
        st.bar_chart(chart_df)
        st.dataframe(
            top_songs_df[["song_name", "artist", "plays", "song_id"]],
            hide_index=True,
            use_container_width=True,
        )

with analytics_right:
    st.subheader("Favorite Artists")
    favorite_artists_df = dataframe_from_records(user_stats["favorite_artists"])

    if favorite_artists_df.empty:
        st.info("No artist analytics available for this user.")
    else:
        st.dataframe(favorite_artists_df, hide_index=True, use_container_width=True)

st.subheader("Listening Activity Over Time")
activity_df = dataframe_from_records(user_stats["activity"])

if activity_df.empty:
    st.info("No dated listening activity available for this user.")
else:
    activity_df["date"] = pd.to_datetime(activity_df["date"])
    activity_df = activity_df.set_index("date")
    st.line_chart(activity_df)

st.markdown('<div class="section-title">Search Library</div>', unsafe_allow_html=True)

search_left, search_right = st.columns(2)
song_search = search_left.text_input("Search songs by name", placeholder="Type a song name")
artist_search = search_right.text_input("Search artists", placeholder="Type an artist name")

try:
    with st.spinner("Searching songs..."):
        search_results = search_songs(database, song_search, artist_search)
except PyMongoError as exc:
    st.error("MongoDB query failed while searching songs.")
    st.caption(f"Query details: {exc}")
    search_results = []

if song_search.strip() or artist_search.strip():
    if not search_results:
        st.warning("No songs matched your search.")
    else:
        results_df = dataframe_from_records(search_results)
        st.dataframe(results_df, hide_index=True, use_container_width=True)

st.markdown('<div class="footer">Built using MongoDB + Streamlit</div>', unsafe_allow_html=True)
