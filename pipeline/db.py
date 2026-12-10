"""Resumable SQLite store for the GTA 6 multi-platform informal learning dataset."""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_PATH = PROJECT_ROOT / "raw" / "gta6_dataset.sqlite"


def get_conn(db_path: Path = DB_PATH) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=30.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA foreign_keys=ON;")
    init_schema(conn)
    return conn


def init_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS artifacts (
            artifact_id TEXT PRIMARY KEY,        -- e.g. 'yt:<video_id>', 'rd:<post_id>', 'tt:<aweme_id>'
            platform TEXT NOT NULL,              -- 'youtube' | 'reddit' | 'tiktok'
            platform_native_id TEXT NOT NULL,
            url TEXT,
            creator_handle TEXT,
            community TEXT,                      -- subreddit for reddit, channel/handle otherwise
            title TEXT,
            body_text TEXT,                      -- reddit selftext, youtube description, tiktok caption
            transcript_text TEXT,                -- spoken transcript for youtube/tiktok
            transcript_status TEXT,              -- 'ok' | 'none' | 'not_applicable' | 'error'
            transcript_language TEXT,
            posted_at TEXT,                      -- ISO 8601 UTC or platform string
            duration_sec REAL,                   -- video length in seconds (youtube/tiktok)
            views INTEGER,
            likes_or_score INTEGER,
            comments_count INTEGER,
            shares INTEGER,
            saves INTEGER,
            upvote_ratio REAL,
            query_group TEXT,                    -- sampling stratum tag (e.g. 'unregisterable_cars', 'general_glitches')
            discovery_query TEXT,
            collected_at REAL,
            comments_fetched INTEGER DEFAULT 0,
            comments_newest_fetched INTEGER DEFAULT 0,
            raw_json TEXT
        );

        CREATE TABLE IF NOT EXISTS comments (
            comment_id TEXT PRIMARY KEY,         -- e.g. 'yt:<cid>', 'rd:<cid>', 'tt:<cid>', 'x:<cid>'
            artifact_id TEXT NOT NULL,
            platform TEXT NOT NULL,
            parent_comment_id TEXT,              -- for nested reddit/x replies
            reply_depth INTEGER DEFAULT 0,
            comment_stream TEXT DEFAULT 'top',   -- 'top' | 'newest' | 'thread' | 'replies'
            author_hash TEXT,                    -- salted non-reversible local handle hash (not exported as username)
            text TEXT NOT NULL,
            likes_or_score INTEGER DEFAULT 0,
            reply_count INTEGER DEFAULT 0,
            posted_at TEXT,
            collected_at REAL,
            FOREIGN KEY (artifact_id) REFERENCES artifacts(artifact_id)
        );

        CREATE INDEX IF NOT EXISTS idx_comments_artifact ON comments(artifact_id);
        CREATE INDEX IF NOT EXISTS idx_artifacts_platform ON artifacts(platform);

        CREATE TABLE IF NOT EXISTS decision_artifact_codes (
            artifact_id TEXT NOT NULL,
            provider TEXT NOT NULL,
            rubric_version TEXT NOT NULL,
            model_name TEXT,
            answers_json TEXT NOT NULL,
            input_tokens INTEGER,
            cached_tokens INTEGER,
            output_tokens INTEGER,
            coded_at REAL,
            PRIMARY KEY (artifact_id, provider, rubric_version)
        );

        CREATE TABLE IF NOT EXISTS decision_comment_codes (
            comment_id TEXT NOT NULL,
            artifact_id TEXT NOT NULL,
            provider TEXT NOT NULL,
            rubric_version TEXT NOT NULL,
            model_name TEXT,
            answers_json TEXT NOT NULL,
            input_tokens INTEGER,
            cached_tokens INTEGER,
            output_tokens INTEGER,
            coded_at REAL,
            PRIMARY KEY (comment_id, provider, rubric_version)
        );
        """
    )
    # Safe migrations for existing SQLite databases
    art_cols = {r[1] for r in conn.execute("PRAGMA table_info(artifacts)").fetchall()}
    if "comments_newest_fetched" not in art_cols:
        conn.execute("ALTER TABLE artifacts ADD COLUMN comments_newest_fetched INTEGER DEFAULT 0;")
    if "channel_subscribers" not in art_cols:
        conn.execute("ALTER TABLE artifacts ADD COLUMN channel_subscribers INTEGER;")
    if "meta_enriched" not in art_cols:
        conn.execute("ALTER TABLE artifacts ADD COLUMN meta_enriched INTEGER DEFAULT 0;")
    if "replies_fetched" not in art_cols:
        conn.execute("ALTER TABLE artifacts ADD COLUMN replies_fetched INTEGER DEFAULT 0;")
    cm_cols = {r[1] for r in conn.execute("PRAGMA table_info(comments)").fetchall()}
    if "comment_stream" not in cm_cols:
        conn.execute("ALTER TABLE comments ADD COLUMN comment_stream TEXT DEFAULT 'top';")
        conn.execute("UPDATE comments SET comment_stream = 'thread' WHERE platform = 'reddit';")
    if "is_op_reply" not in cm_cols:
        conn.execute("ALTER TABLE comments ADD COLUMN is_op_reply INTEGER DEFAULT 0;")
    conn.commit()


def upsert_artifact(conn: sqlite3.Connection, rec: dict[str, Any]) -> bool:
    """Insert new artifact or update missing metadata fields. Returns True if newly inserted."""
    exists = conn.execute(
        "SELECT 1 FROM artifacts WHERE artifact_id = ?", (rec["artifact_id"],)
    ).fetchone()
    now = time.time()
    if exists:
        conn.execute(
            """
            UPDATE artifacts SET
                url = COALESCE(url, ?),
                creator_handle = COALESCE(creator_handle, ?),
                community = COALESCE(community, ?),
                title = COALESCE(title, ?),
                body_text = CASE WHEN body_text IS NULL OR body_text = '' THEN ? ELSE body_text END,
                posted_at = COALESCE(posted_at, ?),
                duration_sec = COALESCE(duration_sec, ?),
                views = COALESCE(views, ?),
                likes_or_score = COALESCE(likes_or_score, ?),
                comments_count = COALESCE(comments_count, ?),
                shares = COALESCE(shares, ?),
                saves = COALESCE(saves, ?),
                upvote_ratio = COALESCE(upvote_ratio, ?)
            WHERE artifact_id = ?
            """,
            (
                rec.get("url"),
                rec.get("creator_handle"),
                rec.get("community"),
                rec.get("title"),
                rec.get("body_text"),
                rec.get("posted_at"),
                rec.get("duration_sec"),
                rec.get("views"),
                rec.get("likes_or_score"),
                rec.get("comments_count"),
                rec.get("shares"),
                rec.get("saves"),
                rec.get("upvote_ratio"),
                rec["artifact_id"],
            ),
        )
        return False

    conn.execute(
        """
        INSERT INTO artifacts (
            artifact_id, platform, platform_native_id, url, creator_handle, community,
            title, body_text, transcript_text, transcript_status, transcript_language,
            posted_at, duration_sec, views, likes_or_score, comments_count, shares, saves,
            upvote_ratio, query_group, discovery_query, collected_at, comments_fetched, raw_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            rec["artifact_id"],
            rec["platform"],
            rec["platform_native_id"],
            rec.get("url"),
            rec.get("creator_handle"),
            rec.get("community"),
            rec.get("title"),
            rec.get("body_text"),
            rec.get("transcript_text"),
            rec.get("transcript_status"),
            rec.get("transcript_language"),
            rec.get("posted_at"),
            rec.get("duration_sec"),
            rec.get("views"),
            rec.get("likes_or_score"),
            rec.get("comments_count"),
            rec.get("shares"),
            rec.get("saves"),
            rec.get("upvote_ratio"),
            rec.get("query_group"),
            rec.get("discovery_query"),
            now,
            0,
            json.dumps(rec.get("raw"), ensure_ascii=False) if rec.get("raw") is not None else None,
        ),
    )
    return True


def insert_comment(conn: sqlite3.Connection, rec: dict[str, Any]) -> bool:
    cur = conn.execute(
        """
        INSERT OR IGNORE INTO comments (
            comment_id, artifact_id, platform, parent_comment_id, reply_depth, comment_stream,
            author_hash, text, likes_or_score, reply_count, posted_at, collected_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            rec["comment_id"],
            rec["artifact_id"],
            rec["platform"],
            rec.get("parent_comment_id"),
            rec.get("reply_depth", 0),
            rec.get("comment_stream", "top"),
            rec.get("author_hash"),
            rec["text"],
            rec.get("likes_or_score", 0),
            rec.get("reply_count", 0),
            rec.get("posted_at"),
            time.time(),
        ),
    )
    return cur.rowcount > 0
