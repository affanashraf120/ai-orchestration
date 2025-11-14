"""Seed script to populate database with sample data."""
import asyncio
import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.db.client import messages_collection, sessions_collection
from src.db.indexes import create_indexes
import time


async def seed_data(force: bool = False):
    """Seed database with sample data.
    
    Args:
        force: If True, seed even if data already exists. Default: False (only seed if empty)
    """
    print("Creating indexes...")
    await create_indexes()
    
    # Check if data already exists
    if not force:
        existing_session = await sessions_collection.find_one({"sessionId": "s1"})
        if existing_session:
            print("Sample data already exists. Skipping seed. Use force=True to re-seed.")
            return
    
    print("Seeding sample sessions...")
    sample_sessions = [
        {
            "sessionId": "s1",
            "userId": "user_1",
            "running_summary": "User is exploring AI orchestration capabilities and asking about multi-agent systems.",
            "createdAt": time.time() - 3600,  # 1 hour ago
            "updatedAt": time.time() - 300,  # 5 minutes ago
        },
        {
            "sessionId": "s2",
            "userId": "user_1",
            "running_summary": None,
            "createdAt": time.time() - 1800,  # 30 minutes ago
            "updatedAt": time.time() - 1800,
        },
    ]
    
    for session in sample_sessions:
        await sessions_collection.update_one(
            {"sessionId": session["sessionId"]},
            {"$set": session},
            upsert=True
        )
    
    print("Seeding sample messages...")
    sample_messages = [
        {
            "sessionId": "s1",
            "userId": "user_1",
            "role": "user",
            "text": "What is a multi-agent system?",
            "ts": time.time() - 3600,
        },
        {
            "sessionId": "s1",
            "userId": "user_1",
            "role": "assistant",
            "text": "A multi-agent system is a computational system composed of multiple interacting intelligent agents that work together to solve complex problems.",
            "suggestions": [
                "Explain agent communication protocols",
                "Show examples of agent coordination",
                "Discuss real-world applications"
            ],
            "timings": {
                "requestStart": "2024-01-01T00:00:00Z",
                "firstTokenAt": "2024-01-01T00:00:01Z",
                "completedAt": "2024-01-01T00:00:03Z",
                "ttftMs": 1000,
                "totalMs": 3000,
            },
            "ts": time.time() - 3500,
        },
        {
            "sessionId": "s1",
            "userId": "user_1",
            "role": "user",
            "text": "How does context-aware memory work?",
            "ts": time.time() - 3000,
        },
        {
            "sessionId": "s1",
            "userId": "user_1",
            "role": "assistant",
            "text": "Context-aware memory maintains conversation history through short-term memory (recent turns) and long-term summaries, enabling the system to reference prior context in responses.",
            "suggestions": [
                "Explain token budgeting",
                "Show memory packing strategy",
                "Discuss summarization techniques"
            ],
            "timings": {
                "requestStart": "2024-01-01T00:00:00Z",
                "firstTokenAt": "2024-01-01T00:00:01Z",
                "completedAt": "2024-01-01T00:00:04Z",
                "ttftMs": 1200,
                "totalMs": 4000,
            },
            "ts": time.time() - 2900,
        },
    ]
    
    for message in sample_messages:
        # Check if message already exists before inserting
        existing = await messages_collection.find_one({
            "sessionId": message["sessionId"],
            "text": message["text"],
            "ts": message["ts"]
        })
        if not existing:
            await messages_collection.insert_one(message)
    
    print(f"Seeded {len(sample_sessions)} sessions and {len(sample_messages)} messages")
    print("Seed complete!")


if __name__ == "__main__":
    import sys
    force = "--force" in sys.argv
    asyncio.run(seed_data(force=force))

