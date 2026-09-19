from instagrapi import Client, exceptions
import sqlite3
from datetime import datetime
import os
from config import INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD
import outcome_tracker

def setup_database():
    conn   = sqlite3.connect("analytics.db")
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS follower_snapshots (
            id         INTEGER PRIMARY KEY,
            platform   TEXT,
            followers  INTEGER,
            following  INTEGER,
            timestamp  TEXT
        )
    """)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS follower_list (
            id         INTEGER PRIMARY KEY,
            platform   TEXT,
            username   TEXT,
            timestamp  TEXT
        )
    """)
    conn.commit()
    conn.close()

setup_database()

def get_instagram_client():
    instagram = Client()
    if os.path.exists("instagram_session.json"):
        try:
            instagram.load_settings("instagram_session.json")
        except OSError:
            pass
    instagram.login(INSTAGRAM_USERNAME, INSTAGRAM_PASSWORD)
    instagram.dump_settings("instagram_session.json")
    return instagram

@outcome_tracker.tracked("analytics/instagram_stats")
def get_instagram_stats():
    try:
        instagram = get_instagram_client()
        user_id   = instagram.user_id_from_username(
            INSTAGRAM_USERNAME
        )
        info = instagram.user_info(user_id)

        followers_count = info.follower_count
        following_count = info.following_count
        posts_count     = info.media_count

        # Save snapshot
        conn   = sqlite3.connect("analytics.db")
        cursor = conn.cursor()
        cursor.execute("""
            INSERT INTO follower_snapshots
            (platform, followers, following, timestamp)
            VALUES (?, ?, ?, ?)
        """, (
            "Instagram",
            followers_count,
            following_count,
            datetime.now().strftime("%Y-%m-%d %H:%M")
        ))
        conn.commit()
        conn.close()

        return {
            "followers": followers_count,
            "following": following_count,
            "posts"    : posts_count,
            "username" : INSTAGRAM_USERNAME
        }
    except sqlite3.Error as db_err:
        return {"error": f"Database error: {db_err}"}

def get_instagram_followers_list():
    try:
        instagram = get_instagram_client()
        user_id   = instagram.user_id_from_username(
            INSTAGRAM_USERNAME
        )
        followers = instagram.user_followers(user_id)
        return list(followers.keys())
    except exceptions.ClientError:
        return []

def detect_unfollowers():
    try:
        conn   = sqlite3.connect("analytics.db")
        cursor = conn.cursor()

        # Get previous follower list
        cursor.execute("""
            SELECT username FROM follower_list
            WHERE platform = 'Instagram'
        """)
        previous = set(
            row[0] for row in cursor.fetchall()
        )

        # Get current followers
        current_list = get_instagram_followers_list()
        current      = set(current_list)

        # Find unfollowers
        unfollowed = previous - current

        # Find new followers
        new_followers = current - previous

        # Update database
        cursor.execute(
            "DELETE FROM follower_list WHERE platform='Instagram'"
        )
        for username in current:
            cursor.execute("""
                INSERT INTO follower_list
                (platform, username, timestamp)
                VALUES (?, ?, ?)
            """, (
                "Instagram", username,
                datetime.now().strftime("%Y-%m-%d")
            ))

        conn.commit()
        conn.close()

        return {
            "new_followers": list(new_followers),
            "unfollowers"  : list(unfollowed),
            "total_current": len(current)
        }
    except sqlite3.Error as db_err:
        return {"error": f"Database error: {db_err}"}
    except exceptions.ClientError:
        return {"error": "Instagram API error"}

def get_follower_history():
    conn   = sqlite3.connect("analytics.db")
    cursor = conn.cursor()
    cursor.execute("""
        SELECT platform, followers, following, timestamp
        FROM follower_snapshots
        ORDER BY timestamp DESC
        LIMIT 10
    """)
    history = cursor.fetchall()
    conn.close()
    return history

