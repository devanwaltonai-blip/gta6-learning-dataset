"""Stage 1: Stratified multi-platform discovery of GTA 6 informal-learning & glitch artifacts via Monid AI.

Collects candidates across YouTube, Reddit, and TikTok spanning:
  - unregisterable_cars: registering/keeping police cars, military vehicles, monster trucks, locked race cars
  - vehicle_registration: GTA 6 tracker tiers, Pay 'n' Spray, Keyless Cloner, registration bugs/warnings
  - complex_glitches: duplication, infinite money, god mode, out-of-bounds, post-patch workarounds
  - how_to_mechanics: hidden mechanics, secret unlocks, advanced tutorials & guides
"""

from __future__ import annotations

import datetime as dt
import re
import time
from typing import Any

from pipeline.db import get_conn, upsert_artifact
from pipeline.monid_client import MonidClient


YOUTUBE_QUERIES: list[tuple[str, str]] = [
    ("unregisterable_cars", "GTA 6 glitch register police car"),
    ("unregisterable_cars", "GTA 6 glitch register unregisterable car"),
    ("unregisterable_cars", "GTA 6 keep unstealable locked cars glitch"),
    ("unregisterable_cars", "GTA 6 bypass military vehicle tracker glitch"),
    ("unregisterable_cars", "GTA 6 custom rhino tank monster truck glitch"),
    ("unregisterable_cars", "GTA 6 steal restricted vehicles mod shop glitch"),
    ("vehicle_registration", "GTA 6 how to register stolen cars advanced tracker"),
    ("vehicle_registration", "GTA 6 keyless cloner register car guide"),
    ("complex_glitches", "GTA 6 money bag duplication glitch tutorial after patch"),
    ("complex_glitches", "GTA 6 car duplication glitch tutorial"),
    ("complex_glitches", "GTA 6 god mode invisibility glitch tutorial"),
    ("complex_glitches", "GTA 6 out of bounds wall breach glitch tutorial"),
    ("complex_glitches", "GTA 6 working glitch after patch how to"),
    ("how_to_mechanics", "GTA 6 hidden mechanics tips tricks guide how to"),
]

REDDIT_QUERIES: list[tuple[str, str, str | None]] = [
    # (query_group, query, subreddit_or_None)
    ("unregisterable_cars", "GTA 6 glitch register police car", None),
    ("unregisterable_cars", "GTA 6 register blocked vehicle monster truck tank", None),
    ("unregisterable_cars", "register police car glitch", "GTAVI"),
    ("unregisterable_cars", "register police car glitch", "GTA6"),
    ("unregisterable_cars", "unregisterable OR blocked vehicle register", "GTAVI"),
    ("unregisterable_cars", "unstealable OR restricted car glitch", "GTA6"),
    ("vehicle_registration", "GTA 6 register car tracker warning", None),
    ("vehicle_registration", "register car keyless cloner", "GTAVI"),
    ("vehicle_registration", "register car", "GTA6"),
    ("complex_glitches", "GTA 6 duplication glitch tutorial how to", None),
    ("complex_glitches", "glitch working after patch", "GTAVI"),
    ("complex_glitches", "glitch tutorial how to", "GTA6"),
    ("complex_glitches", "glitch", "GTA6unmoderated"),
    ("complex_glitches", "money glitch dupe", "GTAVI"),
    ("complex_glitches", "god mode OR wall breach OR out of bounds glitch", "GTAVI"),
    ("how_to_mechanics", "GTA 6 how to guide tips mechanics", "GTAVI"),
]

TIKTOK_QUERIES: list[tuple[str, str]] = [
    ("unregisterable_cars", "GTA 6 glitch register police car"),
    ("unregisterable_cars", "GTA 6 keep police car glitch"),
    ("unregisterable_cars", "GTA 6 register any car glitch"),
    ("unregisterable_cars", "GTA 6 secret car glitch how to"),
    ("vehicle_registration", "GTA 6 how to register stolen car"),
    ("vehicle_registration", "GTA 6 car tracker keyless cloner"),
    ("complex_glitches", "GTA 6 money duplication glitch tutorial"),
    ("complex_glitches", "GTA 6 glitch after patch how to"),
    ("complex_glitches", "GTA 6 god mode glitch tutorial"),
    ("complex_glitches", "GTA 6 out of bounds glitch"),
    ("how_to_mechanics", "GTA 6 tips tricks how to"),
]


def _parse_duration_str(length_str: Any) -> float | None:
    if length_str is None:
        return None
    if isinstance(length_str, (int, float)):
        return float(length_str)
    s = str(length_str).strip()
    parts = s.split(":")
    try:
        nums = [int(p) for p in parts]
    except ValueError:
        return None
    if len(nums) == 2:
        return float(nums[0] * 60 + nums[1])
    if len(nums) == 3:
        return float(nums[0] * 3600 + nums[1] * 60 + nums[2])
    return None


def _parse_int(val: Any) -> int | None:
    if val is None:
        return None
    if isinstance(val, int):
        return val
    if isinstance(val, float):
        return int(val)
    s = re.sub(r"[^\d]", "", str(val))
    return int(s) if s else None


def _is_gta6_relevant_text(text: str) -> bool:
    t = text.lower()
    if any(k in t for k in ("gta 6", "gta6", "gta vi", "gtavi", "leonida", "vice city", "jason", "lucia", "port gellhorn", "randy", "keyless cloner", "mariana county")):
        return True
    return False


def collect_youtube(client: MonidClient, conn) -> int:
    inserted = 0
    for qgroup, query in YOUTUBE_QUERIES:
        try:
            resp = client.run("crawl4ai", "/youtube/search", {"body": {"query": query, "limit": 20}})
            out = client.unwrap_output(resp)
            rows = (out.get("rows") or out.get("data") or []) if isinstance(out, dict) else (out or [])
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
                    "discovery_query": query,
                    "raw": r,
                }
                if upsert_artifact(conn, rec):
                    inserted += 1
                    q_new += 1
            conn.commit()
            print(f"[YT] {qgroup:22s} | {query[:44]:44s} | rows={len(rows):2d} new={q_new:2d}")
        except Exception as e:
            print(f"[YT ERROR] {query}: {e}")
        time.sleep(0.3)
    return inserted


def collect_reddit(client: MonidClient, conn) -> int:
    inserted = 0
    gta_sub_whitelist = {"gta6", "gtavi", "gta6unmoderated", "gta", "gta6rockstargames", "grandtheftauto", "gtacars", "gtav"}
    for qgroup, query, sub in REDDIT_QUERIES:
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
            q_new = 0
            for p in posts:
                pid = p.get("id")
                permalink = p.get("permalink") or ""
                if not pid and permalink:
                    m = re.search(r"/comments/([a-z0-9]+)/", permalink)
                    pid = m.group(1) if m else None
                if not pid:
                    continue
                subreddit = (p.get("subreddit") or sub or "").strip()
                title = (p.get("title") or "").strip()
                selftext = (p.get("selftext") or "").strip()
                # Keep if in a GTA6 subreddit OR mentions GTA 6 explicitly
                if subreddit.lower() not in gta_sub_whitelist and not _is_gta6_relevant_text(f"{title} {selftext}"):
                    continue
                if subreddit.lower() == "gtav" and not _is_gta6_relevant_text(f"{title} {selftext}"):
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
                    "discovery_query": f"{sub or 'all'}:{query}",
                    "raw": p,
                }
                if upsert_artifact(conn, rec):
                    inserted += 1
                    q_new += 1
            conn.commit()
            print(f"[RD] {qgroup:22s} | {(sub or 'all')+':'+query[:35]:44s} | posts={len(posts):2d} new={q_new:2d}")
        except Exception as e:
            print(f"[RD ERROR] {sub}:{query}: {e}")
        time.sleep(0.3)
    return inserted


def collect_tiktok(client: MonidClient, conn) -> int:
    inserted = 0
    for qgroup, query in TIKTOK_QUERIES:
        try:
            resp = client.run(
                "scrapecreators",
                "/tiktok/search-keyword",
                {"queryParams": {"query": query, "sort_by": "relevance", "date_posted": "this-month"}},
            )
            out = client.unwrap_output(resp)
            items = []
            if isinstance(out, dict):
                items = out.get("search_item_list") or out.get("data") or []
            elif isinstance(out, list):
                items = out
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
            print(f"[TT] {qgroup:22s} | {query[:44]:44s} | items={len(items):2d} new={q_new:2d}")
        except Exception as e:
            print(f"[TT ERROR] {query}: {e}")
        time.sleep(0.3)
    return inserted


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--platforms", nargs="+", default=["youtube", "reddit", "tiktok"])
    args = parser.parse_args()

    client = MonidClient()
    conn = get_conn()
    print("Starting balance:", client.balance().get("balance"))
    n_yt = collect_youtube(client, conn) if "youtube" in args.platforms else 0
    n_rd = collect_reddit(client, conn) if "reddit" in args.platforms else 0
    n_tt = collect_tiktok(client, conn) if "tiktok" in args.platforms else 0
    print(f"\nDiscovery complete! Newly inserted: YT={n_yt}, RD={n_rd}, TT={n_tt}")
    print("\nTotals in SQLite by platform & query_group:")
    for row in conn.execute(
        "SELECT platform, query_group, COUNT(*) as n FROM artifacts GROUP BY platform, query_group ORDER BY platform, query_group"
    ):
        print(f"  {row['platform']:8s} | {row['query_group']:22s} | {row['n']}")
    total = conn.execute("SELECT COUNT(*) FROM artifacts").fetchone()[0]
    print(f"Total unique artifacts: {total}")
    print("Ending balance:", client.balance().get("balance"))


if __name__ == "__main__":
    main()
