"""v3.0 Publication-Hardening Collector:
  Stage A (--stage meta_and_bench):
    1. Enrich all transcribed YouTube videos with exact ISO dates, likes, comment counts & full descriptions ($0.00047/call)
    2. Collect Deep-Technical / Speedrun / Mechanics-Breakdown benchmark stratum (YouTube + Reddit + transcripts/comments)
    3. Expand X / Twitter glitch posts + fetch replies with fixed data.items parser
    4. Backfill is_op_reply on Reddit comments ($0.00)
  Stage B (--stage nested_replies):
    5. Collect matched reply_depth=1 nested replies on ~300 YouTube and ~300 TikTok top-level comments
       to eliminate the Reddit-vs-video reply-depth confound and enable cross-platform peer-tutoring dyads.
"""

from __future__ import annotations

import argparse
import concurrent.futures
import datetime as dt
import re
import threading
import time
from typing import Any

from pipeline.collect_discover import _is_gta6_relevant_text, _parse_duration_str, _parse_int
from pipeline.collect_enrich import (
    _extract_yt_transcript,
    _flatten_reddit_comments,
    _hash_author,
    _is_bot_or_empty,
)
from pipeline.collect_expand_b import _save_reddit_posts
from pipeline.db import get_conn, insert_comment, upsert_artifact
from pipeline.monid_client import MonidClient

_DB_LOCK = threading.Lock()

YT_TECH_BENCHMARK_QUERIES: list[tuple[str, str]] = [
    ("technical_benchmark", "GTA 6 glitch explained game engine how it works"),
    ("technical_benchmark", "GTA 6 speedrun mechanics strats breakdown"),
    ("technical_benchmark", "GTA 6 vehicle spawn despawn mechanics tested"),
    ("technical_benchmark", "GTA 6 physics bug engine breakdown"),
    ("technical_benchmark", "GTA 6 register cars system mechanics deep dive"),
    ("technical_benchmark", "GTA 6 patch 1.003 what got patched tested"),
    ("technical_benchmark", "GTA 6 speedrun any percent glitch explanation"),
    ("technical_benchmark", "GTA 6 hidden code datamine mechanics explained"),
]

RD_TECH_BENCHMARK_QUERIES: list[tuple[str, str, str | None]] = [
    ("technical_benchmark", "SPECULATION OR PSA OR DISCUSSION", "gtaglitches"),
    ("technical_benchmark", "tested OR mechanics OR despawn OR spawn logic OR breakdown", "GTAVI"),
    ("technical_benchmark", "patch 1.003 OR 1.0.3 OR patched glitch", "GTA6"),
    ("technical_benchmark", "patch 1.003 OR 1.0.3 OR patched glitch", "GTAVI"),
    ("technical_benchmark", "GTA 6 PSA OR mechanic breakdown OR tested how it works", None),
]

X_TOPUP_QUERIES: list[tuple[str, str, int]] = [
    ("unregisterable_cars", "GTA 6 glitch", 3),
    ("unregisterable_cars", "GTA 6 exploit", 2),
    ("unregisterable_cars", "GTA6 glitch register", 2),
    ("unregisterable_cars", "GTA 6 cop car OR police truck glitch", 2),
    ("complex_glitches", "GTA 6 money glitch", 3),
    ("complex_glitches", "GTA 6 duplication glitch", 2),
    ("combat_movement_oob", "GTA 6 god mode glitch", 2),
    ("combat_movement_oob", "GTA 6 speedrun glitch", 2),
    ("debunk_warning", "GTA 6 patch 1.003 OR patched glitch", 2),
    ("technical_benchmark", "GTA 6 bug how to", 2),
]


def _normalize_iso(date_str: str | None) -> str | None:
    if not date_str:
        return None
    s = str(date_str).strip()
    try:
        d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
        return d.astimezone(dt.timezone.utc).isoformat()
    except Exception:
        return s


def enrich_youtube_metadata(conn, workers: int = 8) -> None:
    rows = conn.execute(
        """
        SELECT artifact_id, url
        FROM artifacts
        WHERE platform = 'youtube' AND url IS NOT NULL AND transcript_status = 'ok'
              AND COALESCE(meta_enriched, 0) = 0
        ORDER BY COALESCE(views, 0) DESC
        """
    ).fetchall()
    print(f"[YT-META] Enriching full metadata (ISO date, likes, comments, full desc) for {len(rows)} YouTube videos...")

    def _one(r):
        cli = MonidClient()
        try:
            resp = cli.run("crawl4ai", "/youtube/video", {"body": {"video": r["url"]}})
            out = cli.unwrap_output(resp)
            row = (out.get("rows") or [None])[0] if isinstance(out, dict) else None
            return r["artifact_id"], row, None
        except Exception as e:
            return r["artifact_id"], None, str(e)[:120]

    ok = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for idx, (aid, row, err) in enumerate(ex.map(_one, rows), 1):
            if isinstance(row, dict):
                iso_pub = _normalize_iso(row.get("published"))
                likes = _parse_int(row.get("likes"))
                cm_cnt = _parse_int(row.get("comment_count"))
                views = _parse_int(row.get("views"))
                dur = row.get("length_s")
                desc = (row.get("description") or "").strip()
                with _DB_LOCK:
                    conn.execute(
                        """
                        UPDATE artifacts SET
                            posted_at = COALESCE(?, posted_at),
                            likes_or_score = COALESCE(?, likes_or_score),
                            comments_count = COALESCE(?, comments_count),
                            views = COALESCE(?, views),
                            duration_sec = COALESCE(?, duration_sec),
                            body_text = CASE WHEN ? != '' AND length(?) > length(COALESCE(body_text, '')) THEN ? ELSE body_text END,
                            meta_enriched = 1
                        WHERE artifact_id = ?
                        """,
                        (iso_pub, likes, cm_cnt, views, dur, desc, desc, desc, aid),
                    )
                    if idx % 20 == 0 or idx == len(rows):
                        conn.commit()
                ok += 1
            if idx % 40 == 0 or idx == len(rows):
                print(f"  [YT-META] {idx}/{len(rows)} done (ok={ok})")
    conn.commit()


def collect_technical_benchmark_and_x(conn, workers: int = 8) -> None:
    cli = MonidClient()
    # 1. YouTube technical/speedrun benchmark
    new_yt_ids: list[tuple[str, str]] = []
    for qgroup, query in YT_TECH_BENCHMARK_QUERIES:
        try:
            resp = cli.run("crawl4ai", "/youtube/search", {"body": {"query": query, "limit": 20}})
            out = cli.unwrap_output(resp)
            rows = (out.get("rows") or out.get("data") or []) if isinstance(out, dict) else []
            qn = 0
            for r in rows:
                vid = r.get("video_id")
                url = r.get("url") or (f"https://www.youtube.com/watch?v={vid}" if vid else None)
                if not vid and url:
                    m = re.search(r"v=([A-Za-z0-9_-]{6,})", url)
                    vid = m.group(1) if m else None
                if not vid:
                    continue
                title = (r.get("title") or "").strip()
                desc = (r.get("description") or "").strip()
                if not _is_gta6_relevant_text(f"{title} {desc}"):
                    continue
                rec = {
                    "artifact_id": f"yt:{vid}",
                    "platform": "youtube",
                    "platform_native_id": str(vid),
                    "url": url,
                    "creator_handle": (r.get("channel") or "").strip() or None,
                    "community": (r.get("channel") or "").strip() or None,
                    "title": title,
                    "body_text": desc,
                    "posted_at": r.get("published"),
                    "duration_sec": _parse_duration_str(r.get("length")),
                    "views": _parse_int(r.get("views")),
                    "query_group": qgroup,
                    "discovery_query": query,
                    "raw": r,
                }
                if upsert_artifact(conn, rec):
                    new_yt_ids.append((f"yt:{vid}", url))
                    qn += 1
            conn.commit()
            print(f"[TECH-YT] {query[:45]:45s} | rows={len(rows):2d} new={qn:2d}")
        except Exception as e:
            print(f"[TECH-YT ERR] {query}: {str(e)[:120]}")
        time.sleep(0.2)

    # Transcribe & get metadata for newly added technical YouTube videos (cap 75)
    todo_yt = new_yt_ids[:75]
    if todo_yt:
        print(f"[TECH-YT] Transcribing {len(todo_yt)} newly added technical/speedrun videos...")

        def _yt_tr(pair):
            aid, url = pair
            c = MonidClient()
            try:
                resp = c.run("scrapecreators", "/youtube/video-transcript", {"queryParams": {"url": url}})
                out = c.unwrap_output(resp)
                return aid, _extract_yt_transcript(out)
            except Exception:
                return aid, (None, None, "error")

        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            for idx, (aid, (txt, lang, status)) in enumerate(ex.map(_yt_tr, todo_yt), 1):
                with _DB_LOCK:
                    conn.execute(
                        "UPDATE artifacts SET transcript_text=?, transcript_language=?, transcript_status=? WHERE artifact_id=?",
                        (txt, lang, status, aid),
                    )
                    if idx % 15 == 0 or idx == len(todo_yt):
                        conn.commit()
        # Enrich full metadata on those newly transcribed videos too
        enrich_youtube_metadata(conn, workers=workers)

    # 2. Reddit technical/patch benchmark
    for qgroup, query, sub in RD_TECH_BENCHMARK_QUERIES:
        try:
            if sub:
                resp = cli.run(
                    "scrapecreators",
                    "/reddit/subreddit-search",
                    {"queryParams": {"subreddit": sub, "query": query, "sort": "relevance", "timeframe": "month"}},
                )
            else:
                resp = cli.run(
                    "scrapecreators",
                    "/reddit/search",
                    {"queryParams": {"query": query, "sort": "relevance", "timeframe": "month", "filter": "posts"}},
                )
            out = cli.unwrap_output(resp)
            posts = (out.get("posts") or []) if isinstance(out, dict) else []
            qn = _save_reddit_posts(conn, posts, qgroup, f"{sub or 'all'}:{query}", sub)
            conn.commit()
            print(f"[TECH-RD] {(sub or 'all')+':'+query[:35]:45s} | posts={len(posts):2d} new={qn:2d}")
        except Exception as e:
            print(f"[TECH-RD ERR] {sub}:{query}: {str(e)[:120]}")
        time.sleep(0.2)

    # Enrich any newly added Reddit posts (comments_fetched = 0)
    rd_new = conn.execute(
        "SELECT artifact_id, url, creator_handle FROM artifacts WHERE platform='reddit' AND comments_fetched=0 AND url IS NOT NULL LIMIT 80"
    ).fetchall()
    if rd_new:
        print(f"[TECH-RD] Fetching comments/bodies for {len(rd_new)} new Reddit threads...")

        def _rd_one(r):
            c = MonidClient()
            try:
                resp = c.run("scrapecreators", "/reddit/post-comments", {"queryParams": {"url": r["url"]}})
                out = c.unwrap_output(resp)
                if not isinstance(out, dict):
                    return r["artifact_id"], None, []
                return r["artifact_id"], out.get("post") or {}, _flatten_reddit_comments(out.get("comments") or [], r["artifact_id"])
            except Exception:
                return r["artifact_id"], None, None

        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            for aid, post_obj, flat in ex.map(_rd_one, rd_new):
                if flat is not None:
                    with _DB_LOCK:
                        if isinstance(post_obj, dict):
                            st = (post_obj.get("selftext") or "").strip()
                            if st:
                                conn.execute(
                                    "UPDATE artifacts SET body_text = CASE WHEN length(COALESCE(body_text,'')) < length(?) THEN ? ELSE body_text END WHERE artifact_id=?",
                                    (st, st, aid),
                                )
                        for rec in flat:
                            rec["comment_stream"] = "thread"
                            insert_comment(conn, rec)
                        conn.execute("UPDATE artifacts SET comments_fetched=1 WHERE artifact_id=?", (aid,))
        conn.commit()

    # 3. X / Twitter expansion + replies (fixed data.items parser!)
    new_x = 0
    for qgroup, query, pages in X_TOPUP_QUERIES:
        cursor = None
        for pg in range(1, pages + 1):
            try:
                qp: dict[str, Any] = {"query": query}
                if cursor:
                    qp["cursor"] = str(cursor)
                resp = cli.run("scrapecreators", "/twitter/search-posts", {"queryParams": qp})
                out = cli.unwrap_output(resp)
                posts = (out.get("posts") or []) if isinstance(out, dict) else []
                cursor = out.get("cursor") if isinstance(out, dict) else None
                qn = 0
                for p in posts:
                    if not isinstance(p, dict):
                        continue
                    tid = str(p.get("rest_id") or p.get("id") or "")
                    if not tid:
                        continue
                    leg = p.get("legacy") or {}
                    text = (leg.get("full_text") or p.get("text") or "").strip()
                    if not text or not _is_gta6_relevant_text(text):
                        continue
                    u = (p.get("core") or {}).get("user_results", {}).get("result", {})
                    sname = (u.get("core") or {}).get("screen_name") or (u.get("legacy") or {}).get("screen_name") or ""
                    url = f"https://x.com/{sname}/status/{tid}" if sname else f"https://x.com/i/web/status/{tid}"
                    views_cnt = _parse_int((p.get("views") or {}).get("count"))
                    created_raw = leg.get("created_at")
                    created_iso = created_raw
                    if created_raw:
                        try:
                            created_iso = dt.datetime.strptime(created_raw, "%a %b %d %H:%M:%S %z %Y").astimezone(dt.timezone.utc).isoformat()
                        except Exception:
                            pass
                    rec = {
                        "artifact_id": f"x:{tid}",
                        "platform": "x",
                        "platform_native_id": tid,
                        "url": url,
                        "creator_handle": sname or None,
                        "community": f"@{sname}" if sname else None,
                        "title": text[:140],
                        "body_text": text,
                        "transcript_status": "not_applicable",
                        "posted_at": created_iso,
                        "views": views_cnt,
                        "likes_or_score": _parse_int(leg.get("favorite_count")),
                        "comments_count": _parse_int(leg.get("reply_count")),
                        "shares": _parse_int(leg.get("retweet_count")),
                        "saves": _parse_int(leg.get("bookmark_count")),
                        "query_group": qgroup,
                        "discovery_query": f"{query}#p{pg}",
                        "raw": {"rest_id": tid, "screen_name": sname, "legacy": leg, "views": views_cnt},
                    }
                    if upsert_artifact(conn, rec):
                        new_x += 1
                        qn += 1
                conn.commit()
                print(f"[X-TOPUP p{pg}] {query[:38]:38s} | posts={len(posts):2d} new={qn:2d}")
                if not cursor or not posts:
                    break
            except Exception as e:
                print(f"[X-TOPUP ERR] {query} p{pg}: {str(e)[:120]}")
                break
            time.sleep(0.2)

    # Fetch replies on newly added X posts with reply_count >= 1
    x_rows = conn.execute(
        """
        SELECT artifact_id, url, creator_handle
        FROM artifacts
        WHERE platform='x' AND comments_fetched=0 AND url IS NOT NULL AND COALESCE(comments_count, 0) >= 1
        ORDER BY COALESCE(comments_count, 0) DESC, COALESCE(likes_or_score, 0) DESC
        LIMIT 120
        """
    ).fetchall()
    if x_rows:
        print(f"[X-REP] Fetching replies for {len(x_rows)} new X posts (anyapi $0.0003/call)...")

        def _x_rep(r):
            c = MonidClient()
            try:
                resp = c.run("anyapi", "/twitter.replies", {"body": {"url": r["url"], "limit": 36, "max_cost_usd": 0.001}})
                out = c.unwrap_output(resp)
                items = (out.get("data") or {}).get("items") or [] if isinstance(out, dict) else []
                parsed = []
                op_h = (r["creator_handle"] or "").lower()
                for it in items:
                    cid = str(it.get("id") or "")
                    if not cid or cid == r["artifact_id"].replace("x:", ""):
                        continue
                    text = (it.get("text") or "").strip()
                    author = (it.get("authorHandle") or "").strip()
                    if _is_bot_or_empty(author, text):
                        continue
                    ts = it.get("createdUtc")
                    iso = dt.datetime.fromtimestamp(float(ts), tz=dt.timezone.utc).isoformat() if ts else None
                    parsed.append(
                        (
                            {
                                "comment_id": f"x:{cid}",
                                "artifact_id": r["artifact_id"],
                                "platform": "x",
                                "parent_comment_id": None,
                                "reply_depth": 1,
                                "comment_stream": "replies",
                                "author_hash": _hash_author(author),
                                "text": text[:2500],
                                "likes_or_score": int(it.get("likeCount") or 0),
                                "reply_count": int(it.get("replyCount") or 0),
                                "posted_at": iso,
                            },
                            1 if (op_h and author.lower() == op_h) else 0,
                        )
                    )
                return r["artifact_id"], parsed
            except Exception:
                return r["artifact_id"], None

        x_added = 0
        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            for idx, (aid, parsed) in enumerate(ex.map(_x_rep, x_rows), 1):
                if parsed is not None:
                    with _DB_LOCK:
                        for rec, is_op in parsed:
                            if insert_comment(conn, rec):
                                x_added += 1
                                if is_op:
                                    conn.execute("UPDATE comments SET is_op_reply=1 WHERE comment_id=?", (rec["comment_id"],))
                        conn.execute("UPDATE artifacts SET comments_fetched=1 WHERE artifact_id=?", (aid,))
                        if idx % 20 == 0 or idx == len(x_rows):
                            conn.commit()
        print(f"  [X-REP] Added +{x_added} new X replies across {len(x_rows)} posts!")

    # 4. Backfill is_op_reply on ALL Reddit comments ($0.00!)
    op_hashes = {
        r["artifact_id"]: _hash_author(r["creator_handle"])
        for r in conn.execute("SELECT artifact_id, creator_handle FROM artifacts WHERE platform='reddit' AND creator_handle IS NOT NULL")
    }
    op_cnt = 0
    for aid, oh in op_hashes.items():
        if not oh:
            continue
        cur = conn.execute(
            "UPDATE comments SET is_op_reply=1 WHERE artifact_id=? AND author_hash=?",
            (aid, oh),
        )
        op_cnt += cur.rowcount
    conn.commit()
    print(f"[REDDIT OP-TAG] Tagged {op_cnt} Reddit comments as OP replies ($0.00)!")


def collect_nested_replies_yt_tt(conn, max_yt_parents: int = 300, max_tt_parents: int = 300, workers: int = 8) -> None:
    """Collect matched reply_depth=1 nested replies on YouTube and TikTok study videos."""
    # Select up to 3 top-replied comments per study YouTube video across diverse glitch videos
    yt_parents = conn.execute(
        """
        WITH ranked AS (
            SELECT c.comment_id, c.artifact_id, c.reply_count, c.likes_or_score,
                   a.url, a.creator_handle, a.query_group,
                   ROW_NUMBER() OVER (PARTITION BY c.artifact_id ORDER BY c.reply_count DESC, c.likes_or_score DESC) AS rn
            FROM comments c
            JOIN artifacts a ON c.artifact_id = a.artifact_id
            WHERE c.platform = 'youtube' AND c.reply_depth = 0 AND c.reply_count >= 1
                  AND a.transcript_status = 'ok' AND COALESCE(a.replies_fetched, 0) = 0
        )
        SELECT comment_id, artifact_id, url, creator_handle, reply_count
        FROM ranked
        WHERE rn <= 3
        ORDER BY
            CASE query_group
                WHEN 'unregisterable_cars' THEN 0
                WHEN 'vehicle_registration' THEN 1
                WHEN 'technical_benchmark' THEN 2
                WHEN 'debunk_warning' THEN 3
                ELSE 4
            END,
            reply_count DESC, likes_or_score DESC
        LIMIT ?
        """,
        (max_yt_parents,),
    ).fetchall()
    print(f"[YT-REPLIES] Fetching nested depth=1 replies for {len(yt_parents)} YouTube parent comments (everyinfra $0.00079/call)...")

    def _yt_rep(r):
        cli = MonidClient()
        native_cid = r["comment_id"].replace("yt:", "")
        try:
            resp = cli.run("everyinfra", "/youtube/comment_replies", {"body": {"url": r["url"], "comment_id": native_cid}})
            out = cli.unwrap_output(resp)
            results = (out.get("results") or []) if isinstance(out, dict) else []
            parsed = []
            ch_low = (r["creator_handle"] or "").strip().lower()
            for it in results:
                cid = str(it.get("id") or "")
                text = (it.get("text") or "").strip()
                author = (it.get("author_name") or it.get("author_username") or "").strip()
                if not cid or _is_bot_or_empty(author, text):
                    continue
                is_op = 1 if (ch_low and (author.lower() == ch_low or (it.get("author_username") or "").lower().lstrip("@") == ch_low)) else 0
                parsed.append(
                    (
                        {
                            "comment_id": f"yt:{cid}",
                            "artifact_id": r["artifact_id"],
                            "platform": "youtube",
                            "parent_comment_id": r["comment_id"],
                            "reply_depth": 1,
                            "comment_stream": "reply",
                            "author_hash": _hash_author(author),
                            "text": text[:2500],
                            "likes_or_score": int(it.get("like_count") or 0),
                            "reply_count": int(it.get("reply_count") or 0),
                            "posted_at": it.get("posted_at") or it.get("published_text"),
                        },
                        is_op,
                    )
                )
            return r["artifact_id"], parsed
        except Exception:
            return r["artifact_id"], None

    yt_added = 0
    touched_yt_arts: set[str] = set()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for idx, (aid, parsed) in enumerate(ex.map(_yt_rep, yt_parents), 1):
            if parsed is not None:
                touched_yt_arts.add(aid)
                with _DB_LOCK:
                    for rec, is_op in parsed:
                        if insert_comment(conn, rec):
                            yt_added += 1
                            if is_op:
                                conn.execute("UPDATE comments SET is_op_reply=1 WHERE comment_id=?", (rec["comment_id"],))
                    if idx % 25 == 0 or idx == len(yt_parents):
                        conn.commit()
            if idx % 50 == 0 or idx == len(yt_parents):
                print(f"  [YT-REPLIES] {idx}/{len(yt_parents)} parents done (+{yt_added} depth=1 replies)")
    for aid in touched_yt_arts:
        conn.execute("UPDATE artifacts SET replies_fetched=1 WHERE artifact_id=?", (aid,))
    conn.commit()

    # TikTok nested replies (litescrape $0.00015/call!)
    tt_parents = conn.execute(
        """
        WITH ranked AS (
            SELECT c.comment_id, c.artifact_id, c.reply_count, c.likes_or_score,
                   a.platform_native_id, a.creator_handle, a.query_group,
                   ROW_NUMBER() OVER (PARTITION BY c.artifact_id ORDER BY c.reply_count DESC, c.likes_or_score DESC) AS rn
            FROM comments c
            JOIN artifacts a ON c.artifact_id = a.artifact_id
            WHERE c.platform = 'tiktok' AND c.reply_depth = 0 AND c.reply_count >= 1
                  AND a.transcript_status = 'ok' AND COALESCE(a.replies_fetched, 0) = 0
        )
        SELECT comment_id, artifact_id, platform_native_id, creator_handle, reply_count
        FROM ranked
        WHERE rn <= 3
        ORDER BY
            CASE query_group
                WHEN 'unregisterable_cars' THEN 0
                WHEN 'vehicle_registration' THEN 1
                WHEN 'debunk_warning' THEN 2
                ELSE 3
            END,
            reply_count DESC, likes_or_score DESC
        LIMIT ?
        """,
        (max_tt_parents,),
    ).fetchall()
    print(f"[TT-REPLIES] Fetching nested depth=1 replies for {len(tt_parents)} TikTok parent comments (litescrape $0.00015/call)...")

    def _tt_rep(r):
        cli = MonidClient()
        native_cid = r["comment_id"].replace("tt:", "")
        try:
            resp = cli.run(
                "litescrape",
                "/tiktok/comment-replies",
                {"queryParams": {"video_id": str(r["platform_native_id"]), "comment_id": native_cid, "count": 20}},
            )
            out = cli.unwrap_output(resp)
            comments = (out.get("comments") or []) if isinstance(out, dict) else []
            parsed = []
            ch_low = (r["creator_handle"] or "").strip().lower()
            for it in comments:
                cid = str(it.get("cid") or "")
                text = (it.get("text") or "").strip()
                user = it.get("user") or {}
                author = (user.get("unique_id") or user.get("nickname") or "").strip() if isinstance(user, dict) else ""
                if not cid or _is_bot_or_empty(author, text):
                    continue
                iso = None
                if it.get("create_time"):
                    iso = dt.datetime.fromtimestamp(float(it["create_time"]), tz=dt.timezone.utc).isoformat()
                is_op = 1 if (ch_low and author.lower() == ch_low) else 0
                parsed.append(
                    (
                        {
                            "comment_id": f"tt:{cid}",
                            "artifact_id": r["artifact_id"],
                            "platform": "tiktok",
                            "parent_comment_id": r["comment_id"],
                            "reply_depth": 1,
                            "comment_stream": "reply",
                            "author_hash": _hash_author(author),
                            "text": text[:2500],
                            "likes_or_score": int(it.get("digg_count") or 0),
                            "reply_count": 0,
                            "posted_at": iso,
                        },
                        is_op,
                    )
                )
            return r["artifact_id"], parsed
        except Exception:
            return r["artifact_id"], None

    tt_added = 0
    touched_tt_arts: set[str] = set()
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for idx, (aid, parsed) in enumerate(ex.map(_tt_rep, tt_parents), 1):
            if parsed is not None:
                touched_tt_arts.add(aid)
                with _DB_LOCK:
                    for rec, is_op in parsed:
                        if insert_comment(conn, rec):
                            tt_added += 1
                            if is_op:
                                conn.execute("UPDATE comments SET is_op_reply=1 WHERE comment_id=?", (rec["comment_id"],))
                    if idx % 25 == 0 or idx == len(tt_parents):
                        conn.commit()
            if idx % 50 == 0 or idx == len(tt_parents):
                print(f"  [TT-REPLIES] {idx}/{len(tt_parents)} parents done (+{tt_added} depth=1 replies)")
    for aid in touched_tt_arts:
        conn.execute("UPDATE artifacts SET replies_fetched=1 WHERE artifact_id=?", (aid,))
    conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", choices=["meta_and_bench", "nested_replies", "all"], default="all")
    parser.add_argument("--workers", type=int, default=8)
    args = parser.parse_args()

    cli = MonidClient()
    conn = get_conn()
    print("Starting balance:", cli.balance().get("balance"))
    t0 = time.time()
    if args.stage in ("meta_and_bench", "all"):
        enrich_youtube_metadata(conn, workers=args.workers)
        collect_technical_benchmark_and_x(conn, workers=args.workers)
    if args.stage in ("nested_replies", "all"):
        collect_nested_replies_yt_tt(conn, max_yt_parents=300, max_tt_parents=300, workers=args.workers)

    print(f"\n=== v3.0 COLLECTION COMPLETE ({time.time()-t0:.1f}s) ===")
    for r in conn.execute(
        "SELECT platform, COUNT(*) as n, SUM(CASE WHEN transcript_status='ok' THEN 1 ELSE 0 END) as tr, SUM(COALESCE(meta_enriched,0)) as meta FROM artifacts GROUP BY platform ORDER BY platform"
    ):
        print(f"  artifacts[{r['platform']:8s}] total={r['n']:4d} | tr={r['tr']:4d} | meta_enriched={r['meta']:4d}")
    for r in conn.execute("SELECT platform, reply_depth, COUNT(*) as n FROM comments GROUP BY platform, reply_depth ORDER BY platform, reply_depth"):
        print(f"  comments[{r['platform']:8s} depth={r['reply_depth']}] = {r['n']}")
    print("Ending balance:", cli.balance().get("balance"))


if __name__ == "__main__":
    main()
