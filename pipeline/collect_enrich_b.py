"""Option B Stage 2: Parallel, resumable full-scale enrichment across YouTube, Reddit, TikTok, and X/Twitter.

Includes:
  - Remaining & newly discovered YouTube transcripts
  - YouTube `top` comments (with Page-2 continuation on high-engagement videos)
  - YouTube `newest` comments (`comment_stream='newest'`) for Top-vs-Newest post-patch analysis
  - All newly discovered Reddit posts & nested comment trees (including r/gtaglitches)
  - Remaining & newly discovered TikTok transcripts + comments
  - X / Twitter replies via anyapi /twitter.replies ($0.0003/call)
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import threading
import time
from typing import Any

from pipeline.collect_enrich import (
    _extract_tt_transcript,
    _extract_yt_transcript,
    _flatten_reddit_comments,
    _hash_author,
    _is_bot_or_empty,
)
from pipeline.db import get_conn, insert_comment
from pipeline.monid_client import MonidClient

_DB_LOCK = threading.Lock()

PRIORITY_SQL = """
    CASE query_group
        WHEN 'unregisterable_cars' THEN 0
        WHEN 'gtaglitches_community' THEN 1
        WHEN 'debunk_warning' THEN 2
        WHEN 'deep_mechanism' THEN 3
        WHEN 'creator_catalog' THEN 4
        WHEN 'vehicle_registration' THEN 5
        WHEN 'combat_movement_oob' THEN 6
        WHEN 'complex_glitches' THEN 7
        ELSE 8
    END
"""


def _parse_yt_comments(comments: list[dict[str, Any]], artifact_id: str, stream: str) -> list[dict[str, Any]]:
    parsed = []
    for c in comments:
        if not isinstance(c, dict):
            continue
        cid = c.get("id")
        text = (c.get("content") or "").strip()
        author = (c.get("author") or {}).get("name") if isinstance(c.get("author"), dict) else c.get("author")
        if not cid or _is_bot_or_empty(author, text):
            continue
        eng = c.get("engagement") or {}
        parsed.append(
            {
                "comment_id": f"yt:{cid}",
                "artifact_id": artifact_id,
                "platform": "youtube",
                "parent_comment_id": None,
                "reply_depth": int(c.get("replyLevel") or 0),
                "comment_stream": stream,
                "author_hash": _hash_author(author),
                "text": text[:2500],
                "likes_or_score": int(eng.get("likes") or 0),
                "reply_count": int(eng.get("replies") or 0),
                "posted_at": c.get("publishedTime"),
            }
        )
    return parsed


def enrich_youtube_b(conn, max_tr: int, max_cm_top: int, max_cm_newest: int, workers: int) -> None:
    # 1. Transcripts
    rows = conn.execute(
        f"""
        SELECT artifact_id, url, title, query_group, views
        FROM artifacts
        WHERE platform = 'youtube' AND url IS NOT NULL AND transcript_status IS NULL
        ORDER BY {PRIORITY_SQL}, COALESCE(views, 0) DESC
        LIMIT ?
        """,
        (max_tr,),
    ).fetchall()
    print(f"[YT-B] Fetching transcripts for {len(rows)} videos (workers={workers})...")

    def _yt_tr(r):
        cli = MonidClient()
        try:
            resp = cli.run("scrapecreators", "/youtube/video-transcript", {"queryParams": {"url": r["url"]}})
            out = cli.unwrap_output(resp)
            return r["artifact_id"], _extract_yt_transcript(out), None
        except Exception as e:
            return r["artifact_id"], (None, None, "error"), str(e)[:120]

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for idx, (aid, (txt, lang, status), err) in enumerate(ex.map(_yt_tr, rows), 1):
            with _DB_LOCK:
                conn.execute(
                    "UPDATE artifacts SET transcript_text = ?, transcript_language = ?, transcript_status = ? WHERE artifact_id = ?",
                    (txt, lang, status, aid),
                )
                if idx % 15 == 0 or idx == len(rows):
                    conn.commit()
            if idx % 30 == 0 or idx == len(rows):
                print(f"  [YT TR] {idx}/{len(rows)} done (last={aid} {status})")

    # 2. Top comments (+ page 2 on high-view videos)
    c_rows = conn.execute(
        f"""
        SELECT artifact_id, url, title, query_group, views
        FROM artifacts
        WHERE platform = 'youtube' AND comments_fetched = 0 AND url IS NOT NULL AND transcript_status = 'ok'
        ORDER BY {PRIORITY_SQL}, COALESCE(views, 0) DESC
        LIMIT ?
        """,
        (max_cm_top,),
    ).fetchall()
    print(f"[YT-B] Fetching TOP comments for {len(c_rows)} transcribed videos (workers={workers})...")

    def _yt_cm_top(r):
        cli = MonidClient()
        try:
            resp = cli.run("scrapecreators", "/youtube/video-comments", {"queryParams": {"url": r["url"], "order": "top"}})
            out = cli.unwrap_output(resp)
            parsed = _parse_yt_comments((out.get("comments") or []) if isinstance(out, dict) else [], r["artifact_id"], "top")
            # Fetch Page 2 if high-engagement video (>= 15k views) and continuationToken present
            tok = out.get("continuationToken") if isinstance(out, dict) else None
            if tok and (r["views"] or 0) >= 15000 and len(parsed) >= 15:
                try:
                    resp2 = cli.run(
                        "scrapecreators",
                        "/youtube/video-comments",
                        {"queryParams": {"url": r["url"], "order": "top", "continuationToken": tok}},
                    )
                    out2 = cli.unwrap_output(resp2)
                    parsed.extend(
                        _parse_yt_comments((out2.get("comments") or []) if isinstance(out2, dict) else [], r["artifact_id"], "top")
                    )
                except Exception:
                    pass
            return r["artifact_id"], parsed, None
        except Exception as e:
            return r["artifact_id"], None, str(e)[:120]

    added_top = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for idx, (aid, parsed, err) in enumerate(ex.map(_yt_cm_top, c_rows), 1):
            if parsed is not None:
                with _DB_LOCK:
                    for rec in parsed:
                        if insert_comment(conn, rec):
                            added_top += 1
                    conn.execute("UPDATE artifacts SET comments_fetched = 1 WHERE artifact_id = ?", (aid,))
                    if idx % 15 == 0 or idx == len(c_rows):
                        conn.commit()
            if idx % 30 == 0 or idx == len(c_rows):
                print(f"  [YT CM-TOP] {idx}/{len(c_rows)} done (+{added_top} comments)")

    # 3. Newest comments (Top vs. Newest post-patch temporal stream!)
    n_rows = conn.execute(
        f"""
        SELECT artifact_id, url, title, query_group, views
        FROM artifacts
        WHERE platform = 'youtube' AND comments_fetched = 1 AND COALESCE(comments_newest_fetched, 0) = 0
              AND url IS NOT NULL AND transcript_status = 'ok'
        ORDER BY {PRIORITY_SQL}, COALESCE(views, 0) DESC
        LIMIT ?
        """,
        (max_cm_newest,),
    ).fetchall()
    print(f"[YT-B] Fetching NEWEST comments for {len(n_rows)} videos (Top vs. Newest study)...")

    def _yt_cm_newest(r):
        cli = MonidClient()
        try:
            resp = cli.run("scrapecreators", "/youtube/video-comments", {"queryParams": {"url": r["url"], "order": "newest"}})
            out = cli.unwrap_output(resp)
            parsed = _parse_yt_comments((out.get("comments") or []) if isinstance(out, dict) else [], r["artifact_id"], "newest")
            return r["artifact_id"], parsed, None
        except Exception as e:
            return r["artifact_id"], None, str(e)[:120]

    added_new = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for idx, (aid, parsed, err) in enumerate(ex.map(_yt_cm_newest, n_rows), 1):
            if parsed is not None:
                with _DB_LOCK:
                    for rec in parsed:
                        if insert_comment(conn, rec):
                            added_new += 1
                    conn.execute("UPDATE artifacts SET comments_newest_fetched = 1 WHERE artifact_id = ?", (aid,))
                    if idx % 15 == 0 or idx == len(n_rows):
                        conn.commit()
            if idx % 30 == 0 or idx == len(n_rows):
                print(f"  [YT CM-NEW] {idx}/{len(n_rows)} done (+{added_new} new post-patch comments)")


def enrich_reddit_b(conn, max_posts: int, workers: int) -> None:
    rows = conn.execute(
        f"""
        SELECT artifact_id, url, title, query_group, comments_count, likes_or_score
        FROM artifacts
        WHERE platform = 'reddit' AND comments_fetched = 0 AND url IS NOT NULL
        ORDER BY {PRIORITY_SQL}, COALESCE(comments_count, 0) DESC, COALESCE(likes_or_score, 0) DESC
        LIMIT ?
        """,
        (max_posts,),
    ).fetchall()
    print(f"[RD-B] Fetching full posts + nested comment trees for {len(rows)} threads (workers={workers})...")

    def _rd_one(r):
        cli = MonidClient()
        try:
            resp = cli.run("scrapecreators", "/reddit/post-comments", {"queryParams": {"url": r["url"]}})
            out = cli.unwrap_output(resp)
            if not isinstance(out, dict):
                return r["artifact_id"], None, [], None
            post_obj = out.get("post") or {}
            flat = _flatten_reddit_comments(out.get("comments") or [], r["artifact_id"])
            for c in flat:
                c["comment_stream"] = "thread"
            return r["artifact_id"], post_obj, flat, None
        except Exception as e:
            return r["artifact_id"], None, None, str(e)[:120]

    added = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for idx, (aid, post_obj, flat, err) in enumerate(ex.map(_rd_one, rows), 1):
            if flat is not None:
                with _DB_LOCK:
                    if isinstance(post_obj, dict):
                        selftext = (post_obj.get("selftext") or "").strip()
                        if selftext:
                            conn.execute(
                                "UPDATE artifacts SET body_text = CASE WHEN body_text IS NULL OR length(body_text) < length(?) THEN ? ELSE body_text END, "
                                "upvote_ratio = COALESCE(upvote_ratio, ?), comments_count = COALESCE(?, comments_count), likes_or_score = COALESCE(?, likes_or_score) "
                                "WHERE artifact_id = ?",
                                (
                                    selftext,
                                    selftext,
                                    post_obj.get("upvote_ratio"),
                                    post_obj.get("num_comments"),
                                    post_obj.get("score"),
                                    aid,
                                ),
                            )
                    for rec in flat:
                        if insert_comment(conn, rec):
                            added += 1
                    conn.execute("UPDATE artifacts SET comments_fetched = 1 WHERE artifact_id = ?", (aid,))
                    if idx % 15 == 0 or idx == len(rows):
                        conn.commit()
            if idx % 30 == 0 or idx == len(rows):
                print(f"  [RD] {idx}/{len(rows)} done (+{added} comments)")


def enrich_tiktok_b(conn, max_tr: int, max_cm: int, workers: int) -> None:
    rows = conn.execute(
        f"""
        SELECT artifact_id, url, title, query_group, views, comments_count
        FROM artifacts
        WHERE platform = 'tiktok' AND url IS NOT NULL AND transcript_status IS NULL
        ORDER BY {PRIORITY_SQL}, COALESCE(views, 0) DESC
        LIMIT ?
        """,
        (max_tr,),
    ).fetchall()
    print(f"[TT-B] Fetching transcripts for {len(rows)} TikToks (workers={workers})...")

    def _tt_tr(r):
        cli = MonidClient()
        try:
            resp = cli.run(
                "scrapecreators",
                "/tiktok/video-transcript",
                {"queryParams": {"url": r["url"], "language": "en", "use_ai_as_fallback": "true"}},
            )
            out = cli.unwrap_output(resp)
            return r["artifact_id"], _extract_tt_transcript(out), None
        except Exception as e:
            return r["artifact_id"], (None, None, "error"), str(e)[:120]

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for idx, (aid, (txt, lang, status), err) in enumerate(ex.map(_tt_tr, rows), 1):
            with _DB_LOCK:
                conn.execute(
                    "UPDATE artifacts SET transcript_text = ?, transcript_language = ?, transcript_status = ? WHERE artifact_id = ?",
                    (txt, lang, status, aid),
                )
                if idx % 15 == 0 or idx == len(rows):
                    conn.commit()
            if idx % 30 == 0 or idx == len(rows):
                print(f"  [TT TR] {idx}/{len(rows)} done (last={aid} {status})")

    c_rows = conn.execute(
        f"""
        SELECT artifact_id, url, title, query_group, views, comments_count
        FROM artifacts
        WHERE platform = 'tiktok' AND comments_fetched = 0 AND url IS NOT NULL
              AND transcript_status = 'ok' AND COALESCE(comments_count, 0) >= 3
        ORDER BY {PRIORITY_SQL}, COALESCE(comments_count, 0) DESC
        LIMIT ?
        """,
        (max_cm,),
    ).fetchall()
    print(f"[TT-B] Fetching comments for {len(c_rows)} transcribed TikToks (workers={workers})...")

    def _tt_cm(r):
        cli = MonidClient()
        try:
            resp = cli.run("scrapecreators", "/tiktok/video-comments", {"queryParams": {"url": r["url"]}})
            out = cli.unwrap_output(resp)
            comments = (out.get("comments") or []) if isinstance(out, dict) else []
            parsed = []
            for c in comments:
                cid = str(c.get("cid") or "")
                text = (c.get("text") or "").strip()
                user = c.get("user") or {}
                author = user.get("unique_id") if isinstance(user, dict) else None
                if not cid or _is_bot_or_empty(author, text):
                    continue
                created_iso = None
                if c.get("create_time"):
                    created_iso = dt.datetime.fromtimestamp(float(c["create_time"]), tz=dt.timezone.utc).isoformat()
                parsed.append(
                    {
                        "comment_id": f"tt:{cid}",
                        "artifact_id": r["artifact_id"],
                        "platform": "tiktok",
                        "parent_comment_id": None,
                        "reply_depth": 0,
                        "comment_stream": "top",
                        "author_hash": _hash_author(author),
                        "text": text[:2500],
                        "likes_or_score": int(c.get("digg_count") or 0),
                        "reply_count": int(c.get("reply_comment_total") or 0),
                        "posted_at": created_iso,
                    }
                )
            return r["artifact_id"], parsed, None
        except Exception as e:
            return r["artifact_id"], None, str(e)[:120]

    added = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for idx, (aid, parsed, err) in enumerate(ex.map(_tt_cm, c_rows), 1):
            if parsed is not None:
                with _DB_LOCK:
                    for rec in parsed:
                        if insert_comment(conn, rec):
                            added += 1
                    conn.execute("UPDATE artifacts SET comments_fetched = 1 WHERE artifact_id = ?", (aid,))
                    if idx % 15 == 0 or idx == len(c_rows):
                        conn.commit()
            if idx % 30 == 0 or idx == len(c_rows):
                print(f"  [TT CM] {idx}/{len(c_rows)} done (+{added} comments)")


def enrich_twitter_b(conn, max_posts: int, workers: int) -> None:
    rows = conn.execute(
        f"""
        SELECT artifact_id, url, title, query_group, comments_count, likes_or_score
        FROM artifacts
        WHERE platform = 'x' AND comments_fetched = 0 AND url IS NOT NULL AND COALESCE(comments_count, 0) >= 1
        ORDER BY {PRIORITY_SQL}, COALESCE(comments_count, 0) DESC, COALESCE(likes_or_score, 0) DESC
        LIMIT ?
        """,
        (max_posts,),
    ).fetchall()
    print(f"[X-B] Fetching replies for {len(rows)} X/Twitter posts via anyapi ($0.0003/call)...")

    def _x_one(r):
        cli = MonidClient()
        try:
            resp = cli.run(
                "anyapi",
                "/twitter.replies",
                {"body": {"url": r["url"], "limit": 36, "max_cost_usd": 0.001}},
            )
            out = cli.unwrap_output(resp)
            items = []
            if isinstance(out, dict):
                items = out.get("items") or out.get("replies") or out.get("tweets") or out.get("data") or []
            elif isinstance(out, list):
                items = out
            parsed = []
            for it in items:
                if not isinstance(it, dict):
                    continue
                cid = str(it.get("id") or it.get("rest_id") or it.get("tweet_id") or "")
                text = (it.get("text") or it.get("full_text") or (it.get("legacy") or {}).get("full_text") or "").strip()
                author_obj = it.get("author") or it.get("user") or {}
                author = author_obj.get("userName") or author_obj.get("screen_name") or author_obj.get("username") if isinstance(author_obj, dict) else str(author_obj or "")
                if not cid or _is_bot_or_empty(author, text):
                    continue
                likes = it.get("likeCount") or it.get("likes") or it.get("favorite_count") or (it.get("legacy") or {}).get("favorite_count") or 0
                reps = it.get("replyCount") or it.get("replies") or it.get("reply_count") or (it.get("legacy") or {}).get("reply_count") or 0
                parsed.append(
                    {
                        "comment_id": f"x:{cid}",
                        "artifact_id": r["artifact_id"],
                        "platform": "x",
                        "parent_comment_id": None,
                        "reply_depth": 1,
                        "comment_stream": "replies",
                        "author_hash": _hash_author(author),
                        "text": text[:2500],
                        "likes_or_score": int(likes or 0),
                        "reply_count": int(reps or 0),
                        "posted_at": it.get("createdAt") or it.get("created_at"),
                    }
                )
            return r["artifact_id"], parsed, None
        except Exception as e:
            return r["artifact_id"], None, str(e)[:120]

    added = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for idx, (aid, parsed, err) in enumerate(ex.map(_x_one, rows), 1):
            if parsed is not None:
                with _DB_LOCK:
                    for rec in parsed:
                        if insert_comment(conn, rec):
                            added += 1
                    conn.execute("UPDATE artifacts SET comments_fetched = 1 WHERE artifact_id = ?", (aid,))
                    if idx % 15 == 0 or idx == len(rows):
                        conn.commit()
            if idx % 30 == 0 or idx == len(rows):
                print(f"  [X REP] {idx}/{len(rows)} done (+{added} replies)")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--yt-tr", type=int, default=260)
    parser.add_argument("--yt-cm-top", type=int, default=180)
    parser.add_argument("--yt-cm-new", type=int, default=180)
    parser.add_argument("--rd-posts", type=int, default=260)
    parser.add_argument("--tt-tr", type=int, default=220)
    parser.add_argument("--tt-cm", type=int, default=180)
    parser.add_argument("--x-posts", type=int, default=150)
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()

    cli = MonidClient()
    conn = get_conn()
    print("Starting balance:", cli.balance().get("balance"))
    t0 = time.time()
    enrich_youtube_b(conn, args.yt_tr, args.yt_cm_top, args.yt_cm_new, args.workers)
    enrich_reddit_b(conn, args.rd_posts, args.workers)
    enrich_tiktok_b(conn, args.tt_tr, args.tt_cm, args.workers)
    enrich_twitter_b(conn, args.x_posts, args.workers)

    print(f"\n=== OPTION B ENRICHMENT COMPLETE ({time.time()-t0:.1f}s) ===")
    for row in conn.execute(
        """
        SELECT platform,
               COUNT(*) as total,
               SUM(CASE WHEN transcript_status='ok' THEN 1 ELSE 0 END) as with_tr,
               SUM(CASE WHEN comments_fetched=1 THEN 1 ELSE 0 END) as with_cm,
               SUM(CASE WHEN COALESCE(comments_newest_fetched,0)=1 THEN 1 ELSE 0 END) as with_new
        FROM artifacts GROUP BY platform ORDER BY platform
        """
    ):
        print(f"  {row['platform']:8s} | total={row['total']:4d} | tr={row['with_tr']:4d} | cm={row['with_cm']:4d} | newest={row['with_new']:4d}")
    for row in conn.execute("SELECT platform, comment_stream, COUNT(*) as n FROM comments GROUP BY platform, comment_stream ORDER BY platform, comment_stream"):
        print(f"  comments[{row['platform']:8s} / {row['comment_stream']:7s}] = {row['n']}")
    print("Grand total comments:", conn.execute("SELECT COUNT(*) FROM comments").fetchone()[0])
    print("Ending balance:", cli.balance().get("balance"))


if __name__ == "__main__":
    main()
