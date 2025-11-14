"""Create database indexes for performance."""
from .client import db, messages_collection, sessions_collection, tool_calls_collection


async def create_indexes():
    """Create all necessary indexes."""
    # Messages collection indexes
    await messages_collection.create_index("sessionId")
    await messages_collection.create_index("userId")
    await messages_collection.create_index([("sessionId", 1), ("ts", -1)])
    await messages_collection.create_index([("userId", 1), ("ts", -1)])

    # Sessions collection indexes
    await sessions_collection.create_index("sessionId", unique=True)
    await sessions_collection.create_index("userId")
    await sessions_collection.create_index("updatedAt")

    # Tool calls collection indexes
    await tool_calls_collection.create_index("sessionId")
    await tool_calls_collection.create_index("userId")
    await tool_calls_collection.create_index("tool")
    await tool_calls_collection.create_index([("sessionId", 1), ("ts", -1)])

    print("Database indexes created successfully")


async def drop_indexes():
    """Drop all indexes (use with caution)."""
    await messages_collection.drop_indexes()
    await sessions_collection.drop_indexes()
    await tool_calls_collection.drop_indexes()
    print("All indexes dropped")

