# from config.variables import MONGO_URI_AZURE
from dotenv import load_dotenv
from pymongo import MongoClient

import os

load_dotenv()

database_url = os.getenv("MONGO_URI")

client = MongoClient(database_url)


db = client.dubbler


user_coll = db["users"]
character_recognizer = db["character_recognizer"]
characters_embeddings = db["characters_embeddings"]
dubbing_artists = db["dubbing_artists"]

# Social Media Collections
posts_coll = db["posts"]
comments_coll = db["comments"]
likes_coll = db["likes"]
follows_coll = db["follows"]
poll_coll = db["poll_votes"]


game_types_coll = db["game_types"]
game_sessions_coll = db["game_sessions"]
user_game_stats_coll = db["user_game_stats"]
game_results_coll = db["game_results"]
daily_coins_claims_coll = db["daily_coins_claims"]


# Dynamic function to get collection based on game type
def get_game_content_collection(collection_name: str):
    """Get collection for specific game type content"""
    return db[f"game_content_{collection_name.lower().replace(' ', '_')}"]
