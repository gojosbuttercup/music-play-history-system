import pandas as pd
from pymongo import MongoClient

# -----------------------------
# CONNECT TO MONGODB
# -----------------------------
client = MongoClient("mongodb://localhost:27017/")

db = client["music_play_history"]

songs_collection = db["songs"]

# -----------------------------
# LOAD CSV
# -----------------------------
df = pd.read_csv("data/data.csv")

# -----------------------------
# KEEP IMPORTANT COLUMNS ONLY
# -----------------------------
songs_df = df[
    [
        "id",
        "name",
        "artists",
        "year",
        "popularity",
        "tempo",
        "danceability",
        "energy"
    ]
]

# -----------------------------
# CONVERT DATAFRAME TO DICTIONARY
# -----------------------------
songs_data = songs_df.to_dict(orient="records")

# -----------------------------
# INSERT INTO MONGODB
# -----------------------------
songs_collection.insert_many(songs_data)

print("Songs inserted successfully!")

print("Total songs inserted:", len(songs_data))