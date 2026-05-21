import random
from datetime import datetime, timedelta

from pymongo import MongoClient

# -----------------------------------
# CONNECT TO MONGODB
# -----------------------------------
client = MongoClient("mongodb://localhost:27017/")

db = client["music_play_history"]

songs_collection = db["songs"]

stream_logs_collection = db["stream_logs"]

# -----------------------------------
# GET SONG IDS FROM DATABASE
# -----------------------------------
songs = list(songs_collection.find())

# -----------------------------------
# CREATE FAKE USERS
# -----------------------------------
users = [f"USER{i}" for i in range(1, 101)]

# -----------------------------------
# GENERATE STREAM LOGS
# -----------------------------------
logs = []

for _ in range(10000):

    user = random.choice(users)

    song = random.choice(songs)

    timestamp = datetime.now() - timedelta(
        minutes=random.randint(0, 100000)
    )

    log = {
        "user_id": user,
        "played_at": timestamp,
        "song_id": song["id"],
        "song_name": song["name"],
        "artist": song["artists"]
    }

    logs.append(log)

# -----------------------------------
# INSERT INTO MONGODB
# -----------------------------------
stream_logs_collection.insert_many(logs)

print("Stream logs inserted successfully!")

print("Total logs inserted:", len(logs))