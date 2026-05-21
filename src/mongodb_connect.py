from pymongo import MongoClient

# Connect to MongoDB
client = MongoClient("mongodb://localhost:27017/")

# Create database
db = client["music_play_history"]

# Create collection
collection = db["songs"]

# Test insert
test_document = {
    "message": "MongoDB connection successful"
}

result = collection.insert_one(test_document)

print("Inserted document ID:", result.inserted_id)

print("Database created successfully!")