"""Stage 2: Parallel, resumable enrichment of GTA 6 artifacts with transcripts & comment trees via Monid AI.

- YouTube: transcripts + top comments
- Reddit: full selftext + nested comment trees (preserving parent_comment_id & reply_depth)
- TikTok: transcripts (with AI fallback) + top comments

Privacy: Commenter handles are hashed locally and never stored raw or exported.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import hashlib
import re
import threading
import time
from typing import Any

from pipeline.db import get_conn, insert_comment
from pipeline.monid_client import MonidClient

HASH_SALT = "gta6-informal-learning-dataset-v1"
BOT_AUTHORS = {"automoderator", "bot", "[deleted]", "deleted", "remindmebot", "sneakpeekbot"}
_DB_LOCK = threading.Lock()


def _hash_author(author: str | None) -> str | None:
    if not author:
        return None
    a = str(author).strip().lower()
    if not a or a in ("[deleted]", "deleted"):
        return None
    return hashlib.sha256(f"{HASH_SALT}:{a}".encode("utf-8")).hexdigest()[:12]


def _is_bot_or_empty(author: str | None, text: str | None) -> bool:
    if not text:
        return True
    t = text.strip()
    if len(t) < 4 or t.lower() in ("[deleted]", "[removed]"):
        return True
    if author and str(author).strip().lower() in BOT_AUTHORS:
        return True
    if "i am a bot, and this action was performed automatically" in t.lower():
        return True
    if "thanks for posting in r/" in t.lower() and "report any rule-breaking" in t.lower():
        return True
    return False


def _extract_yt_transcript(out: Any) -> tuple[str | None, str | None, str]:
    if not isinstance(out, dict):
        return None, None, "none"
    txt = out.get("transcript_only_text")
    if not txt and isinstance(out.get("transcript"), list):
        parts = [str(seg.get("text") or "").strip() for seg in out["transcript"] if isinstance(seg, dict)]
        txt = " ".join(p for p in parts if p)
    elif not txt and isinstance(out.get("transcript"), str):
        txt = out["transcript"]
    if txt:
        txt = re.sub(r"\s+", " ", str(txt)).strip()
    lang = out.get("language") or "en"
    if txt and len(txt) >= 20:
        return txt, str(lang), "ok"
    return None, str(lang) if lang else None, "none"


def _extract_tt_transcript(out: Any) -> tuple[str | None, str | None, str]:
    if not isinstance(out, dict):
        return None, None, "none"
    raw_tr = out.get("transcript") or out.get("text") or out.get("transcript_only_text")
    txt = None
    if isinstance(raw_tr, str):
        lines = []
        for ln in raw_tr.splitlines():
            s = ln.strip()
            if not s or s.upper() == "WEBVTT" or "-->" in s or re.fullmatch(r"\d+", s):
                continue
            lines.append(s)
        txt = " ".join(lines)
    elif isinstance(raw_tr, list):
        parts = [str(seg.get("text") or "").strip() for seg in raw_tr if isinstance(seg, dict)]
        txt = " ".join(p for p in parts if p)
    if txt:
        txt = re.sub(r"\s+", " ", txt).strip()
    lang = out.get("language") or "en"
    if txt and len(txt) >= 15:
        return txt, str(lang), "ok"
    return None, str(lang) if lang else None, "none"


def _flatten_reddit_comments(
    comments: list[dict[str, Any]],
    artifact_id: str,
    parent_id: str | None = None,
    depth: int = 0,
    max_depth: int = 4,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not isinstance(comments, list) or depth > max_depth:
        return rows
    for c in comments:
        if not isinstance(c, dict):
            continue
        cid = c.get("id")
        body = (c.get("body") or "").strip()
        author = c.get("author")
        replies_raw = c.get("replies")
        replies_list: list[dict[str, Any]] = []
        if isinstance(replies_raw, list):
            replies_list = replies_raw
        elif isinstance(replies_raw, dict):
            replies_list = replies_raw.get("items") or replies_raw.get("comments") or []

        if cid and not _is_bot_or_empty(author, body):
            score = c.get("score")
            if score is None:
                score = c.get("ups") or 0
            rows.append(
                {
                    "comment_id": f"rd:{cid}",
                    "artifact_id": artifact_id,
                    "platform": "reddit",
                    "parent_comment_id": parent_id,
                    "reply_depth": depth,
                    "author_hash": _hash_author(author),
                    "text": body[:3000],
                    "likes_or_score": int(score or 0),
                    "reply_count": len(replies_list),
                    "posted_at": c.get("created_at_iso"),
                }
            )
            if replies_list:
                rows.extend(_flatten_reddit_comments(replies_list, artifact_id, f"rd:{cid}", depth + 1, max_depth))
        elif replies_list:
            rows.extend(_flatten_reddit_comments(replies_list, artifact_id, parent_id, depth + 1, max_depth))
    return rows


def enrich_youtube(conn, max_transcripts: int, max_comments: int, workers: int) -> None:
    rows = conn.execute(
        """
        SELECT artifact_id, url, title, query_group, views, transcript_status
        FROM artifacts
        WHERE platform = 'youtube' AND url IS NOT NULL AND transcript_status IS NULL
        ORDER BY
            CASE query_group
                WHEN 'unregisterable_cars' THEN 0
                WHEN 'vehicle_registration' THEN 1
                WHEN 'complex_glitches' THEN 2
                ELSE 3
            END,
            COALESCE(views, 0) DESC
        LIMIT ?
        """,
        (max_transcripts,),
    ).fetchall()

    print(f"[YT] Fetching transcripts for {len(rows)} videos (workers={workers})...")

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
                if idx % 10 == 0 or idx == len(rows):
                    conn.commit()
            if idx % 20 == 0 or idx == len(rows):
                print(f"  [YT TR] {idx}/{len(rows)} done (last={aid} {status})")

    c_rows = conn.execute(
        """
        SELECT artifact_id, url, title, query_group, views
        FROM artifacts
        WHERE platform = 'youtube' AND comments_fetched = 0 AND url IS NOT NULL
        ORDER BY
            CASE WHEN transcript_status = 'ok' THEN 0 ELSE 1 END,
            CASE query_group
                WHEN 'unregisterable_cars' THEN 0
                WHEN 'vehicle_registration' THEN 1
                WHEN 'complex_glitches' THEN 2
                ELSE 3
            END,
            COALESCE(views, 0) DESC
        LIMIT ?
        """,
        (max_comments,),
    ).fetchall()

    print(f"[YT] Fetching comments for {len(c_rows)} videos (workers={workers})...")

    def _yt_cm(r):
        cli = MonidClient()
        try:
            resp = cli.run("scrapecreators", "/youtube/video-comments", {"queryParams": {"url": r["url"], "order": "top"}})
            out = cli.unwrap_output(resp)
            comments = (out.get("comments") or []) if isinstance(out, dict) else []
            parsed = []
            for c in comments:
                cid = c.get("id")
                text = (c.get("content") or "").strip()
                author = (c.get("author") or {}).get("name") if isinstance(c.get("author"), dict) else c.get("author")
                if not cid or _is_bot_or_empty(author, text):
                    continue
                eng = c.get("engagement") or {}
                parsed.append(
                    {
                        "comment_id": f"yt:{cid}",
                        "artifact_id": r["artifact_id"],
                        "platform": "youtube",
                        "parent_comment_id": None,
                        "reply_depth": int(c.get("replyLevel") or 0),
                        "author_hash": _hash_author(author),
                        "text": text[:2500],
                        "likes_or_score": int(eng.get("likes") or 0),
                        "reply_count": int(eng.get("replies") or 0),
                        "posted_at": c.get("publishedTime"),
                    }
                )
            return r["artifact_id"], parsed, None
        except Exception as e:
            return r["artifact_id"], None, str(e)[:120]

    total_added = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for idx, (aid, parsed, err) in enumerate(ex.map(_yt_cm, c_rows), 1):
            if parsed is not None:
                with _DB_LOCK:
                    for rec in parsed:
                        if insert_comment(conn, rec):
                            total_added += 1
                    conn.execute("UPDATE artifacts SET comments_fetched = 1 WHERE artifact_id = ?", (aid,))
                    if idx % 10 == 0 or idx == len(c_rows):
                        conn.commit()
            if idx % 20 == 0 or idx == len(c_rows):
                print(f"  [YT CM] {idx}/{len(c_rows)} done (total comments added={total_added})")


def enrich_reddit(conn, max_posts: int, workers: int) -> None:
    rows = conn.execute(
        """
        SELECT artifact_id, url, title, query_group, comments_count, likes_or_score
        FROM artifacts
        WHERE platform = 'reddit' AND comments_fetched = 0 AND url IS NOT NULL
        ORDER BY
            CASE query_group
                WHEN 'unregisterable_cars' THEN 0
                WHEN 'vehicle_registration' THEN 1
                WHEN 'complex_glitches' THEN 2
                ELSE 3
            END,
            COALESCE(comments_count, 0) DESC,
            COALESCE(likes_or_score, 0) DESC
        LIMIT ?
        """,
        (max_posts,),
    ).fetchall()

    print(f"[RD] Fetching full posts + comment trees for {len(rows)} threads (workers={workers})...")

    def _rd_one(r):
        cli = MonidClient()
        try:
            resp = cli.run("scrapecreators", "/reddit/post-comments", {"queryParams": {"url": r["url"]}})
            out = cli.unwrap_output(resp)
            if not isinstance(out, dict):
                return r["artifact_id"], None, [], None
            post_obj = out.get("post") or {}
            flat = _flatten_reddit_comments(out.get("comments") or [], r["artifact_id"])
            return r["artifact_id"], post_obj, flat, None
        except Exception as e:
            return r["artifact_id"], None, None, str(e)[:120]

    total_added = 0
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
                            total_added += 1
                    conn.execute("UPDATE artifacts SET comments_fetched = 1 WHERE artifact_id = ?", (aid,))
                    if idx % 10 == 0 or idx == len(rows):
                        conn.commit()
            if idx % 20 == 0 or idx == len(rows):
                print(f"  [RD] {idx}/{len(rows)} done (total comments added={total_added})")


def enrich_tiktok(conn, max_transcripts: int, max_comments: int, workers: int) -> None:
    rows = conn.execute(
        """
        SELECT artifact_id, url, title, query_group, views, comments_count
        FROM artifacts
        WHERE platform = 'tiktok' AND url IS NOT NULL AND transcript_status IS NULL
        ORDER BY
            CASE query_group
                WHEN 'unregisterable_cars' THEN 0
                WHEN 'vehicle_registration' THEN 1
                WHEN 'complex_glitches' THEN 2
                ELSE 3
            END,
            COALESCE(views, 0) DESC
        LIMIT ?
        """,
        (max_transcripts,),
    ).fetchall()

    print(f"[TT] Fetching transcripts for {len(rows)} TikToks (workers={workers})...")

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
                if idx % 10 == 0 or idx == len(rows):
                    conn.commit()
            if idx % 20 == 0 or idx == len(rows):
                print(f"  [TT TR] {idx}/{len(rows)} done (last={aid} {status})")

    c_rows = conn.execute(
        """
        SELECT artifact_id, url, title, query_group, views, comments_count
        FROM artifacts
        WHERE platform = 'tiktok' AND comments_fetched = 0 AND url IS NOT NULL AND COALESCE(comments_count, 0) >= 3
        ORDER BY
            CASE WHEN transcript_status = 'ok' THEN 0 ELSE 1 END,
            CASE query_group
                WHEN 'unregisterable_cars' THEN 0
                WHEN 'vehicle_registration' THEN 1
                WHEN 'complex_glitches' THEN 2
                ELSE 3
            END,
            COALESCE(comments_count, 0) DESC
        LIMIT ?
        """,
        (max_comments,),
    ).fetchall()

    print(f"[TT] Fetching comments for {len(c_rows)} TikToks (workers={workers})...")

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

    total_added = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for idx, (aid, parsed, err) in enumerate(ex.map(_tt_cm, c_rows), 1):
            if parsed is not None:
                with _DB_LOCK:
                    for rec in parsed:
                        if insert_comment(conn, rec):
                            total_added += 1
                    conn.execute("UPDATE artifacts SET comments_fetched = 1 WHERE artifact_id = ?", (aid,))
                    if idx % 10 == 0 or idx == len(c_rows):
                        conn.commit()
            if idx % 20 == 0 or idx == len(c_rows):
                print(f"  [TT CM] {idx}/{len(c_rows)} done (total comments added={total_added})")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--yt-transcripts", type=int, default=140)
    parser.add_argument("--yt-comments", type=int, default=100)
    parser.add_argument("--rd-posts", type=int, default=145)
    parser.add_argument("--tt-transcripts", type=int, default=90)
    parser.add_argument("--tt-comments", type=int, default=75)
    parser.add_argument("--workers", type=int, default=5)
    parser.add_argument("--platforms", nargs="+", default=["youtube", "reddit", "tiktok"])
    args = parser.parse_args()

    cli = MonidClient()
    conn = get_conn()
    print("Starting balance:", cli.balance().get("balance"))
    t0 = time.time()
    if "youtube" in args.platforms:
        enrich_youtube(conn, args.yt_transcripts, args.yt_comments, args.workers)
    if "reddit" in args.platforms:
        enrich_reddit(conn, args.rd_posts, args.workers)
    if "tiktok" in args.platforms:
        enrich_tiktok(conn, args.tt_transcripts, args.tt_comments, args.workers)

    print(f"\n=== ENRICHMENT COMPLETE ({time.time()-t0:.1f}s) ===")
    for row in conn.execute(
        """
        SELECT platform,
               COUNT(*) as total,
               SUM(CASE WHEN transcript_status='ok' THEN 1 ELSE 0 END) as with_tr,
               SUM(CASE WHEN comments_fetched=1 THEN 1 ELSE 0 END) as with_cm
        FROM artifacts GROUP BY platform
        """
    ):
        print(f"  {row['platform']:8s} | total={row['total']:4d} | with_transcript={row['with_tr']:4d} | comments_fetched={row['with_cm']:4d}")
    for row in conn.execute("SELECT platform, COUNT(*) as n FROM comments GROUP BY platform"):
        print(f"  comments[{row['platform']:8s}] = {row['n']}")
    print("Ending balance:", cli.balance().get("balance"))


if __name__ == "__main__":
    main()
