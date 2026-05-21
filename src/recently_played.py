from pymongo import MongoClient

# -----------------------------------
# CONNECT TO MONGODB
# -----------------------------------
client = MongoClient("mongodb://localhost:27017/")

db = client["music_play_history"]

stream_logs_collection = db["stream_logs"]

# -----------------------------------
# ENTER USER ID
# -----------------------------------
user_id = input("Enter User ID: ")

# -----------------------------------
# FETCH RECENTLY PLAYED SONGS
# -----------------------------------
recent_songs = (
    stream_logs_collection
    .find({"user_id": user_id})
    .sort("played_at", -1)
    .limit(10)
)

# -----------------------------------
# DISPLAY RESULTS
# -----------------------------------
print("\nRecently Played Songs:\n")

count = 1

for song in recent_songs:

    print(f"{count}. {song['song_name']}")

    print(f"   Artist: {song['artist']}")

    print(f"   Played At: {song['played_at']}")

    print()

    count += 1