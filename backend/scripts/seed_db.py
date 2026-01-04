"""
Script to seed MongoDB with dummy session data (with embedded messages).
Run this script to populate the database for testing.
"""
import asyncio
import sys
import os
from datetime import datetime, timedelta
import uuid

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from motor.motor_asyncio import AsyncIOMotorClient

# MongoDB settings
MONGO_URI = "mongodb+srv://admin:admin123@cluster0.qwbco9c.mongodb.net/"
DB_NAME = "MCP-CHATBOT"
SESSIONS_COLLECTION = "sessions"


def generate_message(role: str, content: str, minutes_ago: int) -> dict:
    """Generate a message document."""
    return {
        "id": str(uuid.uuid4()),
        "role": role,
        "content": content,
        "timestamp": (datetime.utcnow() - timedelta(minutes=minutes_ago)).isoformat(),
        "metadata": None
    }


# Dummy sessions with embedded messages
DUMMY_SESSIONS = [
    {
        "id": "chat-1001",
        "user_id": "user-default",
        "page_title": "Google Search Session",
        "current_url": "https://www.google.com",
        "created_at": (datetime.utcnow() - timedelta(hours=2)).isoformat(),
        "last_activity_at": (datetime.utcnow() - timedelta(minutes=30)).isoformat(),
        "status": "active",
        "messages": [
            generate_message("user", "Go to google.com", 120),
            generate_message("assistant", "I've navigated to **google.com**. The page has loaded successfully. You can see the Google search homepage with the search bar ready for your query.", 119),
            generate_message("user", "Search for Python tutorials", 90),
            generate_message("assistant", "I've searched for **Python tutorials** on Google. Here are the search results showing various Python learning resources including:\n\n- Official Python documentation\n- W3Schools Python Tutorial\n- Real Python tutorials\n- Codecademy Python course\n\nWould you like me to click on any of these results?", 89),
        ]
    },
    {
        "id": "chat-1002",
        "user_id": "user-default",
        "page_title": "GitHub Repository",
        "current_url": "https://github.com/anthropics/claude-code",
        "created_at": (datetime.utcnow() - timedelta(days=1)).isoformat(),
        "last_activity_at": (datetime.utcnow() - timedelta(hours=5)).isoformat(),
        "status": "active",
        "messages": [
            generate_message("user", "Navigate to GitHub", 1440),
            generate_message("assistant", "I've navigated to **GitHub.com**. The homepage is now loaded. You can see trending repositories and the main navigation menu.", 1439),
            generate_message("user", "Search for claude-code repository", 360),
            generate_message("assistant", "I've searched for **claude-code** on GitHub. Found the repository `anthropics/claude-code`. It appears to be the official Claude Code CLI tool from Anthropic.", 359),
            generate_message("user", "Click on the repository", 330),
            generate_message("assistant", "I've clicked on the **anthropics/claude-code** repository. The repository page is now open showing:\n\n- README with installation instructions\n- Source code files\n- Stars and forks count\n- Recent commits\n\nWhat would you like to do next?", 329),
        ]
    },
    {
        "id": "chat-1003",
        "user_id": "user-default",
        "page_title": "Stack Overflow",
        "current_url": "https://stackoverflow.com/questions",
        "created_at": (datetime.utcnow() - timedelta(days=2)).isoformat(),
        "last_activity_at": (datetime.utcnow() - timedelta(days=1)).isoformat(),
        "status": "active",
        "messages": [
            generate_message("user", "Go to Stack Overflow", 2880),
            generate_message("assistant", "I've navigated to **Stack Overflow**. The homepage shows featured questions and hot network questions.", 2879),
            generate_message("user", "Search for React hooks questions", 1500),
        ]
    },
    {
        "id": "chat-1004",
        "user_id": "user-default",
        "page_title": "Amazon Shopping",
        "current_url": "https://www.amazon.com",
        "created_at": (datetime.utcnow() - timedelta(hours=6)).isoformat(),
        "last_activity_at": (datetime.utcnow() - timedelta(hours=1)).isoformat(),
        "status": "active",
        "messages": [
            generate_message("user", "Open Amazon.com", 360),
            generate_message("assistant", "I've opened **Amazon.com**. The homepage is displaying with:\n\n- Today's deals section\n- Product categories\n- Search bar at the top\n- Your account and cart options\n\nWhat would you like to search for?", 359),
            generate_message("user", "Search for mechanical keyboards", 180),
            generate_message("assistant", "I've searched for **mechanical keyboards** on Amazon. The search results show various options:\n\n- Gaming keyboards with RGB lighting\n- Compact 60% and 75% keyboards\n- Full-size keyboards with number pad\n- Popular brands like Keychron, Logitech, and Razer\n\nPrices range from $30 to $200+. Would you like me to filter by any specific criteria?", 179),
            generate_message("user", "Filter by price under $100", 60),
        ]
    }
]


async def seed_database():
    """Seed the database with dummy data."""
    print("Connecting to MongoDB...")
    client = AsyncIOMotorClient(MONGO_URI)
    db = client[DB_NAME]

    try:
        # Test connection
        await client.admin.command('ping')
        print("Successfully connected to MongoDB!")

        # Clear existing data
        print("\nClearing existing sessions...")
        await db[SESSIONS_COLLECTION].delete_many({})
        print("Existing data cleared.")

        # Insert sessions with embedded messages
        print(f"\nInserting {len(DUMMY_SESSIONS)} sessions...")
        result = await db[SESSIONS_COLLECTION].insert_many(DUMMY_SESSIONS)
        print(f"Inserted {len(result.inserted_ids)} sessions.")

        # Verify data
        print("\n--- Verification ---")
        session_count = await db[SESSIONS_COLLECTION].count_documents({})
        print(f"Total sessions in database: {session_count}")

        # List sessions with message counts
        print("\nSessions:")
        async for session in db[SESSIONS_COLLECTION].find():
            msg_count = len(session.get('messages', []))
            print(f"  - {session['id']}: {session['page_title']} ({msg_count} messages)")

        print("\nDatabase seeded successfully!")

    except Exception as e:
        print(f"Error: {e}")
        raise
    finally:
        client.close()


if __name__ == "__main__":
    asyncio.run(seed_database())
