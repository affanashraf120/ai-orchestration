import os
from motor.motor_asyncio import AsyncIOMotorClient


MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017")
mongo_client = AsyncIOMotorClient(MONGO_URI)


db = mongo_client["ai_orch"]
messages_collection = db["messages"]
sessions_collection = db["sessions"]
tool_calls_collection = db["tool_calls"]
suggestions_collection = db["suggestions"]