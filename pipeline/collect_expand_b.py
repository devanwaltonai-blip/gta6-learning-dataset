"""Option B Stage 1: Expanded multi-platform discovery via Monid AI.

Adds:
  1. r/gtaglitches deep crawl (top/hot/new + pagination) & debunk/mechanism/speedrun Reddit strata
  2. YouTube creator longitudinal catalogs, debunk/mythbuster/speedrun/explainer queries, and cursor pagination
  3. TikTok debunk/mythbuster/speedrun/unregisterable-vehicle queries
  4. X / Twitter public GTA 6 glitch discovery posts
"""

from __future__ import annotations

import datetime as dt
import re
import time
from typing import Any

from pipeline.collect_discover import _is_gta6_relevant_text, _parse_duration_str, _parse_int
from pipeline.db import get_conn, upsert_artifact
from pipeline.monid_client import MonidClient

YT_EXPAND_QUERIES: list[tuple[str, str, int]] = [
    # (query_group, query, pages)
    ("unregisterable_cars", "GTA 6 glitch register police car", 2),
    ("unregisterable_cars", "GTA 6 police truck trailer glitch register", 1),
    ("unregisterable_cars", "GTA 6 keep locked cars unregisterable glitch", 2),
    ("unregisterable_cars", "GTA 6 glitch steal military jet tank boat", 1),
    ("debunk_warning", "GTA 6 mythbusters testing glitches myths", 2),
    ("debunk_warning", "GTA 6 fake glitch debunked patched warning", 2),
    ("debunk_warning", "GTA 6 glitches patched what still works", 1),
    ("deep_mechanism", "GTA 6 glitches explained how they work", 2),
    ("deep_mechanism", "GTA 6 speedrun glitch sequence break explained", 2),
    ("combat_movement_oob", "GTA 6 wall breach out of bounds glitch tutorial", 2),
    ("combat_movement_oob", "GTA 6 god mode no wanted level glitch after patch", 1),
    ("combat_movement_oob", "GTA 6 mission skip teleport glitch", 1),
    ("how_to_mechanics", "GTA 6 hidden mechanics tips secrets explained", 2),
    # Creator longitudinal catalogs (track v1 -> patched -> v2 workarounds within creator!)
    ("creator_catalog", "B Man GTA 6 glitch", 2),
    ("creator_catalog", "DPJ GTA 6 glitch", 2),
    ("creator_catalog", "Bubs GTA 6 glitch", 1),
    ("creator_catalog", "MrDalekJD GTA 6 glitch", 1),
    ("creator_catalog", "KhrazeGaming GTA 6 glitch", 1),
    ("creator_catalog", "Jay Dunna GTA 6 glitch", 1),
    ("creator_catalog", "Musty Sky GTA 6 glitch", 1),
    ("creator_catalog", "GriMzvX GTA 6 glitch", 1),
    ("creator_catalog", "Unknown Player GTA 6 glitch", 1),
]

REDDIT_SUB_LISTINGS: list[tuple[str, str, str, str, int]] = [
    # (query_group, subreddit, sort, timeframe, pages)
    ("gtaglitches_community", "gtaglitches", "top", "month", 3),
    ("gtaglitches_community", "gtaglitches", "hot", "month", 2),
    ("gtaglitches_community", "gtaglitches", "new", "month", 2),
    ("complex_glitches", "GTA6unmoderated", "top", "month", 2),
]

REDDIT_EXPAND_QUERIES: list[tuple[str, str, str | None]] = [
    ("gtaglitches_community", "GTA 6 OR GTAVI OR GTA6", "gtaglitches"),
    ("unregisterable_cars", "police OR cop OR sheriff OR tank OR monster truck glitch", "gtaglitches"),
    ("unregisterable_cars", "register OR garage OR blocked OR unstealable", "gtaglitches"),
    ("unregisterable_cars", "police truck trailer OR sheriff OR rhino tank OR monster truck", "GTAVI"),
    ("unregisterable_cars", "unmarked police OR cop car OR military vehicle register", "GTA6"),
    ("debunk_warning", "GTA 6 glitch fake OR debunked OR clickbait OR patched OR warning", None),
    ("debunk_warning", "patched OR fake OR myth OR warning bug", "GTAVI"),
    ("debunk_warning", "patched OR fake OR PSA warning glitch", "GTA6"),
    ("deep_mechanism", "GTA 6 how does glitch work OR why does bug happen OR spawn logic", None),
    ("deep_mechanism", "explained OR mechanic OR how it works OR spawn bug", "GTAVI"),
    ("combat_movement_oob", "GTA 6 speedrun OR sequence break OR out of bounds OR wall breach", None),
    ("combat_movement_oob", "god mode OR invincible OR wall breach OR out of bounds OR speedrun", "GTA6"),
    ("how_to_mechanics", "GTA 6 hidden mechanic OR secret trick OR guide tips", None),
    ("vehicle_registration", "keyless cloner OR pay n spray OR tracker OR moses register", "GTA6"),
]

TIKTOK_EXPAND_QUERIES: list[tuple[str, str]] = [
    ("unregisterable_cars", "GTA 6 police truck trailer glitch"),
    ("unregisterable_cars", "GTA 6 rhino tank monster truck glitch"),
    ("unregisterable_cars", "GTA 6 locked race car glitch"),
    ("debunk_warning", "GTA 6 mythbusters testing glitch"),
    ("debunk_warning", "GTA 6 glitch patched fake debunked"),
    ("combat_movement_oob", "GTA 6 speedrun glitch skip"),
    ("combat_movement_oob", "GTA 6 wall breach under map glitch"),
    ("deep_mechanism", "GTA 6 glitch explained how it works"),
]

TWITTER_QUERIES: list[tuple[str, str, int]] = [
    ("unregisterable_cars", "GTA 6 glitch register car", 2),
    ("unregisterable_cars", "GTA 6 police car glitch register", 2),
    ("unregisterable_cars", "GTA 6 steal locked car glitch", 2),
    ("unregisterable_cars", "GTA 6 monster truck OR tank glitch", 1),
    ("vehicle_registration", "GTA 6 register car tracker keyless cloner", 2),
    ("complex_glitches", "GTA 6 money duplication glitch after patch", 2),
    ("complex_glitches", "GTA 6 glitch tutorial how to", 2),
    ("combat_movement_oob", "GTA 6 god mode OR out of bounds OR speedrun glitch", 2),
    ("debunk_warning", "GTA 6 glitch patched OR fake OR debunked", 2),
    ("deep_mechanism", "GTA 6 glitch how it works OR bug explained", 1),
]


def _save_reddit_posts(conn, posts: list[dict[str, Any]], qgroup: str, query_label: str, default_sub: str | None) -> int:
    gta_sub_whitelist = {"gta6", "gtavi", "gta6unmoderated", "gta", "gta6rockstargames", "grandtheftauto", "gtacars", "gtaglitches", "gta6_playbook"}
    new_cnt = 0
    for p in posts:
        if not isinstance(p, dict):
            continue
        pid = p.get("id")
        permalink = p.get("permalink") or ""
        if not pid and permalink:
            m = re.search(r"/comments/([a-z0-9]+)/", permalink)
            pid = m.group(1) if m else None
        if not pid:
            continue
        subreddit = (p.get("subreddit") or default_sub or "").strip()
        title = (p.get("title") or "").strip()
        selftext = (p.get("selftext") or "").strip()
        full = f"{title} {selftext}"
        # For r/gtaglitches, require GTA 6 relevance (since r/gtaglitches also has GTA 5 Online posts!)
        if subreddit.lower() in ("gtaglitches", "gta", "grandtheftauto", "gtacars", "gtav"):
            if not _is_gta6_relevant_text(full):
                continue
        elif subreddit.lower() not in gta_sub_whitelist and not _is_gta6_relevant_text(full):
            continue
        url = f"https://www.reddit.com{permalink}" if permalink.startswith("/") else (p.get("url") or permalink)
        created_iso = p.get("created_at_iso")
        if not created_iso and p.get("created_utc"):
            created_iso = dt.datetime.fromtimestamp(float(p["created_utc"]), tz=dt.timezone.utc).isoformat()
        rec = {
            "artifact_id": f"rd:{pid}",
            "platform": "reddit",
            "platform_native_id": str(pid),
            "url": url,
            "creator_handle": p.get("author"),
            "community": f"r/{subreddit}" if subreddit else None,
            "title": title,
            "body_text": selftext,
            "transcript_status": "not_applicable",
            "posted_at": created_iso,
            "likes_or_score": _parse_int(p.get("score") if p.get("score") is not None else p.get("votes")),
            "comments_count": _parse_int(p.get("num_comments")),
            "upvote_ratio": p.get("upvote_ratio"),
            "query_group": qgroup,
            "discovery_query": query_label,
            "raw": p,
        }
        if upsert_artifact(conn, rec):
            new_cnt += 1
    return new_cnt


def expand_youtube(client: MonidClient, conn) -> int:
    inserted = 0
    for qgroup, query, pages in YT_EXPAND_QUERIES:
        cursor = None
        for pg in range(1, pages + 1):
            try:
                body: dict[str, Any] = {"query": query, "limit": 20}
                if cursor:
                    body["cursor"] = cursor
                resp = client.run("crawl4ai", "/youtube/search", {"body": body})
                out = client.unwrap_output(resp)
                rows = (out.get("rows") or out.get("data") or []) if isinstance(out, dict) else (out or [])
                cursor = out.get("next_cursor") if isinstance(out, dict) else None
                q_new = 0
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
                        "discovery_query": f"{query}#p{pg}",
                        "raw": r,
                    }
                    if upsert_artifact(conn, rec):
                        inserted += 1
                        q_new += 1
                conn.commit()
                print(f"[YT p{pg}] {qgroup:20s} | {query[:42]:42s} | rows={len(rows):2d} new={q_new:2d}")
                if not cursor or len(rows) == 0:
                    break
            except Exception as e:
                print(f"[YT ERR] {query} p{pg}: {str(e)[:120]}")
                break
            time.sleep(0.2)
    return inserted


def expand_reddit(client: MonidClient, conn) -> int:
    inserted = 0
    for qgroup, sub, sort, tf, pages in REDDIT_SUB_LISTINGS:
        after = None
        for pg in range(1, pages + 1):
            try:
                qp: dict[str, Any] = {"subreddit": sub, "sort": sort, "timeframe": tf}
                if after:
                    qp["after"] = after
                resp = client.run("scrapecreators", "/reddit/subreddit-posts", {"queryParams": qp})
                out = client.unwrap_output(resp)
                posts = (out.get("posts") or []) if isinstance(out, dict) else []
                after = out.get("after") if isinstance(out, dict) else None
                q_new = _save_reddit_posts(conn, posts, qgroup, f"r/{sub}:{sort}:{tf}:p{pg}", sub)
                inserted += q_new
                conn.commit()
                print(f"[RD-LIST p{pg}] {qgroup:22s} | r/{sub}:{sort:3s} | posts={len(posts):2d} new={q_new:2d}")
                if not after or not posts:
                    break
            except Exception as e:
                print(f"[RD-LIST ERR] r/{sub} p{pg}: {str(e)[:120]}")
                break
            time.sleep(0.2)

    for qgroup, query, sub in REDDIT_EXPAND_QUERIES:
        try:
            if sub:
                resp = client.run(
                    "scrapecreators",
                    "/reddit/subreddit-search",
                    {"queryParams": {"subreddit": sub, "query": query, "sort": "relevance", "timeframe": "month"}},
                )
            else:
                resp = client.run(
                    "scrapecreators",
                    "/reddit/search",
                    {"queryParams": {"query": query, "sort": "relevance", "timeframe": "month", "filter": "posts"}},
                )
            out = client.unwrap_output(resp)
            posts = (out.get("posts") or []) if isinstance(out, dict) else []
            q_new = _save_reddit_posts(conn, posts, qgroup, f"{sub or 'all'}:{query}", sub)
            inserted += q_new
            conn.commit()
            print(f"[RD-SRCH] {qgroup:22s} | {(sub or 'all')+':'+query[:35]:42s} | posts={len(posts):2d} new={q_new:2d}")
        except Exception as e:
            print(f"[RD-SRCH ERR] {sub}:{query}: {str(e)[:120]}")
        time.sleep(0.2)
    return inserted


def expand_tiktok(client: MonidClient, conn) -> int:
    inserted = 0
    for qgroup, query in TIKTOK_EXPAND_QUERIES:
        try:
            resp = client.run(
                "scrapecreators",
                "/tiktok/search-keyword",
                {"queryParams": {"query": query, "sort_by": "relevance", "date_posted": "this-month"}},
            )
            out = client.unwrap_output(resp)
            items = (out.get("search_item_list") or out.get("data") or []) if isinstance(out, dict) else (out or [])
            q_new = 0
            for it in items:
                a = it.get("aweme_info", it) if isinstance(it, dict) else {}
                aid = str(a.get("aweme_id") or "")
                if not aid:
                    continue
                desc = (a.get("desc") or "").strip()
                if not _is_gta6_relevant_text(desc):
                    continue
                author = (a.get("author") or {}).get("unique_id") or ""
                st = a.get("statistics") or {}
                vid = a.get("video") or {}
                dur_ms = vid.get("duration")
                dur_sec = (float(dur_ms) / 1000.0) if dur_ms and float(dur_ms) > 500 else (float(dur_ms) if dur_ms else None)
                url = a.get("share_url") or (f"https://www.tiktok.com/@{author}/video/{aid}" if author else f"https://www.tiktok.com/video/{aid}")
                if "?" in url:
                    url = url.split("?")[0]
                created_iso = None
                if a.get("create_time"):
                    created_iso = dt.datetime.fromtimestamp(float(a["create_time"]), tz=dt.timezone.utc).isoformat()
                rec = {
                    "artifact_id": f"tt:{aid}",
                    "platform": "tiktok",
                    "platform_native_id": aid,
                    "url": url,
                    "creator_handle": author or None,
                    "community": f"@{author}" if author else None,
                    "title": desc[:140],
                    "body_text": desc,
                    "posted_at": created_iso,
                    "duration_sec": dur_sec,
                    "views": _parse_int(st.get("play_count")),
                    "likes_or_score": _parse_int(st.get("digg_count")),
                    "comments_count": _parse_int(st.get("comment_count")),
                    "shares": _parse_int(st.get("share_count")),
                    "saves": _parse_int(st.get("collect_count")),
                    "query_group": qgroup,
                    "discovery_query": query,
                    "raw": {"aweme_id": aid, "author": author, "statistics": st, "desc": desc},
                }
                if upsert_artifact(conn, rec):
                    inserted += 1
                    q_new += 1
            conn.commit()
            print(f"[TT] {qgroup:22s} | {query[:42]:42s} | items={len(items):2d} new={q_new:2d}")
        except Exception as e:
            print(f"[TT ERR] {query}: {str(e)[:120]}")
        time.sleep(0.2)
    return inserted


def expand_twitter(client: MonidClient, conn) -> int:
    inserted = 0
    for qgroup, query, pages in TWITTER_QUERIES:
        cursor = None
        for pg in range(1, pages + 1):
            try:
                qp: dict[str, Any] = {"query": query}
                if cursor:
                    qp["cursor"] = str(cursor)
                resp = client.run("scrapecreators", "/twitter/search-posts", {"queryParams": qp})
                out = client.unwrap_output(resp)
                posts = (out.get("posts") or []) if isinstance(out, dict) else []
                cursor = out.get("cursor") if isinstance(out, dict) else None
                q_new = 0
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
                    # Parse Twitter date string to ISO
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
                        inserted += 1
                        q_new += 1
                conn.commit()
                print(f"[X p{pg}] {qgroup:21s} | {query[:42]:42s} | posts={len(posts):2d} new={q_new:2d}")
                if not cursor or not posts:
                    break
            except Exception as e:
                print(f"[X ERR] {query} p{pg}: {str(e)[:120]}")
                break
            time.sleep(0.2)
    return inserted


def main() -> None:
    client = MonidClient()
    conn = get_conn()
    print("Starting balance:", client.balance().get("balance"))
    n_yt = expand_youtube(client, conn)
    n_rd = expand_reddit(client, conn)
    n_tt = expand_tiktok(client, conn)
    n_x = expand_twitter(client, conn)
    print(f"\n=== OPTION B DISCOVERY COMPLETE ===")
    print(f"Newly added: YT={n_yt}, RD={n_rd}, TT={n_tt}, X={n_x} (Total new={n_yt+n_rd+n_tt+n_x})")
    for row in conn.execute("SELECT platform, COUNT(*) as n FROM artifacts GROUP BY platform ORDER BY platform"):
        print(f"  TOTAL[{row['platform']:8s}] = {row['n']}")
    print("Grand total artifacts:", conn.execute("SELECT COUNT(*) FROM artifacts").fetchone()[0])
    print("Ending balance:", client.balance().get("balance"))


if __name__ == "__main__":
    main()
