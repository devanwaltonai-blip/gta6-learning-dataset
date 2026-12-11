"""Stage 3: Resumable tri-model calibrated decision coding for GTA 6 artifacts and community comments.

Uses Google Gemini Decision 1, OpenAI GPT-6 Luna Decisions, and TypeSafe Jev with
the learning-science of How We Learn (2016) rubric in pipeline/rubric.py.

Usage:
  python -u -m pipeline.code_corpus --mode artifacts --providers gemini openai typesafe
  python -u -m pipeline.code_corpus --mode comments --providers gemini --limit 3500
  python -u -m pipeline.code_corpus --mode comments-irr --providers openai typesafe --limit 450
"""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import sqlite3
import threading
import time
from typing import Any

from pipeline.db import get_conn
from pipeline.decision_models import DecisionProviderClient
from pipeline.rubric import ARTIFACT_QUESTIONS, COMMENT_QUESTIONS, RUBRIC_VERSION

_DB_LOCK = threading.Lock()


def format_artifact_input(row: sqlite3.Row) -> str:
    platform = row["platform"].upper()
    title = (row["title"] or "").strip()
    body = (row["body_text"] or "").strip()
    transcript = (row["transcript_text"] or "").strip()
    dur = row["duration_sec"]
    community = row["community"] or row["creator_handle"] or "unknown"

    if len(body) > 4000:
        body = body[:4000] + " [truncated]"
    if len(transcript) > 10000:
        transcript = transcript[:10000] + " [truncated]"

    lines = [
        f"Platform: {platform}",
        f"Community/Creator: {community}",
    ]
    if dur is not None:
        lines.append(f"Duration: {int(round(dur))} seconds")
    if title:
        lines.append(f"Title: {title}")
    if body:
        label = "Post Body" if platform == "REDDIT" else "Caption / Description"
        lines.append(f"\n{label}:\n{body}")
    if transcript:
        lines.append(f"\nSpoken Transcript:\n{transcript}")
    return "\n".join(lines)


def format_comment_input(row: sqlite3.Row) -> str:
    platform = row["platform"].upper()
    title = (row["artifact_title"] or "").strip()[:220]
    text = (row["text"] or "").strip()[:900]
    depth = row["reply_depth"] or 0
    score = row["likes_or_score"] or 0
    return (
        f"Platform: {platform}\n"
        f"Parent Post/Video Title: {title}\n"
        f"Comment Metadata: reply_depth={depth}, likes_or_score={score}\n"
        f"Comment Text:\n{text}"
    )


def select_codable_artifacts(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    """Select text-complete artifacts to prevent missing-transcript bias:
      - YouTube: transcript_status = 'ok' (full spoken transcript)
      - Reddit: all collected posts (native text/title/body)
      - TikTok: transcript_status = 'ok' (full spoken transcript)
      - X: all collected posts (native text)
    """
    return conn.execute(
        """
        SELECT artifact_id, platform, creator_handle, community, title, body_text,
               transcript_text, transcript_status, duration_sec, views, likes_or_score,
               comments_count, query_group, comments_fetched
        FROM artifacts
        WHERE (platform = 'youtube' AND transcript_status = 'ok')
           OR (platform = 'reddit')
           OR (platform = 'tiktok' AND transcript_status = 'ok')
           OR (platform = 'x')
        ORDER BY
            CASE query_group
                WHEN 'unregisterable_cars' THEN 0
                WHEN 'gtaglitches_community' THEN 1
                WHEN 'debunk_warning' THEN 2
                WHEN 'deep_mechanism' THEN 3
                WHEN 'vehicle_registration' THEN 4
                WHEN 'complex_glitches' THEN 5
                ELSE 6
            END,
            COALESCE(views, likes_or_score, 0) DESC
        """
    ).fetchall()


def select_substantive_comments(conn: sqlite3.Connection, limit: int) -> list[sqlite3.Row]:
    """Select substantive comments (>= 18 chars) attached to study-eligible informal learning artifacts,
    balanced across platforms."""
    # Check if gemini artifact codes already exist to filter to is_informal_learning >= 0.55
    has_codes = conn.execute(
        "SELECT COUNT(*) FROM decision_artifact_codes WHERE rubric_version = ?", (RUBRIC_VERSION,)
    ).fetchone()[0]

    eligible_ids: set[str] | None = None
    if has_codes > 0:
        eligible_ids = set()
        rows = conn.execute(
            """
            SELECT artifact_id, answers_json
            FROM decision_artifact_codes
            WHERE rubric_version = ?
            """,
            (RUBRIC_VERSION,),
        ).fetchall()
        by_art: dict[str, list[float]] = {}
        for r in rows:
            ans = json.loads(r["answers_json"])
            p = ans.get("is_informal_learning", {}).get("value")
            if p is not None:
                by_art.setdefault(r["artifact_id"], []).append(float(p))
        for aid, vals in by_art.items():
            if sum(vals) / len(vals) >= 0.55:
                eligible_ids.add(aid)

    all_rows = conn.execute(
        """
        SELECT c.comment_id, c.artifact_id, c.platform, c.reply_depth, c.likes_or_score, c.text,
               a.title AS artifact_title, a.query_group
        FROM comments c
        JOIN artifacts a ON c.artifact_id = a.artifact_id
        WHERE length(trim(c.text)) >= 18
        ORDER BY
            CASE a.query_group
                WHEN 'unregisterable_cars' THEN 0
                WHEN 'vehicle_registration' THEN 1
                WHEN 'complex_glitches' THEN 2
                ELSE 3
            END,
            c.likes_or_score DESC,
            length(c.text) DESC
        """
    ).fetchall()

    if eligible_ids is not None:
        all_rows = [r for r in all_rows if r["artifact_id"] in eligible_ids]

    # Stratify cap across all 4 platforms (youtube, reddit, tiktok, x) so all are well-represented
    by_plat: dict[str, list[sqlite3.Row]] = {"youtube": [], "reddit": [], "tiktok": [], "x": []}
    for r in all_rows:
        if r["platform"] in by_plat:
            by_plat[r["platform"]].append(r)

    per_plat_cap = max(1, limit // 3)
    selected: list[sqlite3.Row] = []
    leftover: list[sqlite3.Row] = []
    for p in ("reddit", "youtube", "tiktok", "x"):
        selected.extend(by_plat[p][:per_plat_cap])
        leftover.extend(by_plat[p][per_plat_cap:])
    if len(selected) < limit:
        selected.extend(leftover[: limit - len(selected)])
    return selected[:limit]


def select_irr_comment_panel(conn: sqlite3.Connection, limit: int) -> list[sqlite3.Row]:
    """Select a stratified panel of already Gemini-coded comments across all platforms for tri-model IRR."""
    rows = conn.execute(
        """
        SELECT c.comment_id, c.artifact_id, c.platform, c.reply_depth, c.likes_or_score, c.text,
               a.title AS artifact_title, a.query_group
        FROM comments c
        JOIN artifacts a ON c.artifact_id = a.artifact_id
        JOIN decision_comment_codes d ON c.comment_id = d.comment_id
        WHERE d.provider = 'gemini' AND d.rubric_version = ?
        ORDER BY c.likes_or_score DESC, length(c.text) DESC
        """,
        (RUBRIC_VERSION,),
    ).fetchall()
    by_plat: dict[str, list[sqlite3.Row]] = {"youtube": [], "reddit": [], "tiktok": [], "x": []}
    for r in rows:
        if r["platform"] in by_plat:
            by_plat[r["platform"]].append(r)
    active = [p for p in ("reddit", "youtube", "tiktok", "x") if by_plat[p]]
    k = max(1, limit // max(1, len(active)))
    panel: list[sqlite3.Row] = []
    for p in active:
        lst = by_plat[p]
        step = max(1, len(lst) // k)
        panel.extend(lst[::step][:k])
    if len(panel) < limit:
        seen = {r["comment_id"] for r in panel}
        for r in rows:
            if r["comment_id"] not in seen:
                panel.append(r)
                seen.add(r["comment_id"])
            if len(panel) >= limit:
                break
    return panel[:limit]


def run_artifact_coding(conn: sqlite3.Connection, providers: list[str], workers: int, limit: int | None) -> None:
    artifacts = select_codable_artifacts(conn)
    if limit:
        artifacts = artifacts[:limit]
    print(f"Codable artifacts selected: {len(artifacts)}")

    for prov in providers:
        done_ids = {
            r[0]
            for r in conn.execute(
                "SELECT artifact_id FROM decision_artifact_codes WHERE provider = ? AND rubric_version = ?",
                (prov, RUBRIC_VERSION),
            ).fetchall()
        }
        todo = [a for a in artifacts if a["artifact_id"] not in done_ids]
        print(f"[{prov}] Artifacts remaining: {len(todo)} (already done: {len(done_ids)})")
        if not todo:
            continue

        client = DecisionProviderClient(prov)
        ok = 0
        err = 0
        t0 = time.time()

        def _work(row: sqlite3.Row) -> tuple[str, dict[str, Any] | None, str | None]:
            try:
                txt = format_artifact_input(row)
                res = client.evaluate(txt, ARTIFACT_QUESTIONS)
                return row["artifact_id"], res, None
            except Exception as e:
                return row["artifact_id"], None, str(e)

        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            for idx, (aid, res, err_msg) in enumerate(ex.map(_work, todo), 1):
                if res is not None:
                    with _DB_LOCK:
                        conn.execute(
                            """
                            INSERT OR REPLACE INTO decision_artifact_codes
                            (artifact_id, provider, rubric_version, model_name, answers_json,
                             input_tokens, cached_tokens, output_tokens, coded_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                aid,
                                prov,
                                RUBRIC_VERSION,
                                res["model"],
                                json.dumps(res["answers"], ensure_ascii=False),
                                res["input_tokens"],
                                res["cached_tokens"],
                                res["output_tokens"],
                                time.time(),
                            ),
                        )
                        if idx % 15 == 0 or idx == len(todo):
                            conn.commit()
                    ok += 1
                else:
                    err += 1
                    print(f"  [{prov} ERR] {aid}: {err_msg[:140]}")
                if idx % 25 == 0 or idx == len(todo):
                    elapsed = time.time() - t0
                    print(f"  [{prov}] {idx}/{len(todo)} done (ok={ok}, err={err}) in {elapsed:.1f}s")
        conn.commit()


def run_comment_coding(
    conn: sqlite3.Connection,
    providers: list[str],
    workers: int,
    limit: int,
    irr_panel: bool = False,
) -> None:
    comments = select_irr_comment_panel(conn, limit) if irr_panel else select_substantive_comments(conn, limit)
    print(f"Comments selected ({'IRR panel' if irr_panel else 'main'}): {len(comments)}")

    for prov in providers:
        done_ids = {
            r[0]
            for r in conn.execute(
                "SELECT comment_id FROM decision_comment_codes WHERE provider = ? AND rubric_version = ?",
                (prov, RUBRIC_VERSION),
            ).fetchall()
        }
        todo = [c for c in comments if c["comment_id"] not in done_ids]
        print(f"[{prov}] Comments remaining: {len(todo)} (already done: {len(done_ids)})")
        if not todo:
            continue

        client = DecisionProviderClient(prov)
        ok = 0
        err = 0
        t0 = time.time()

        def _work(row: sqlite3.Row) -> tuple[str, str, dict[str, Any] | None, str | None]:
            try:
                txt = format_comment_input(row)
                res = client.evaluate(txt, COMMENT_QUESTIONS)
                return row["comment_id"], row["artifact_id"], res, None
            except Exception as e:
                return row["comment_id"], row["artifact_id"], None, str(e)

        with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
            for idx, (cid, aid, res, err_msg) in enumerate(ex.map(_work, todo), 1):
                if res is not None:
                    with _DB_LOCK:
                        conn.execute(
                            """
                            INSERT OR REPLACE INTO decision_comment_codes
                            (comment_id, artifact_id, provider, rubric_version, model_name, answers_json,
                             input_tokens, cached_tokens, output_tokens, coded_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                            """,
                            (
                                cid,
                                aid,
                                prov,
                                RUBRIC_VERSION,
                                res["model"],
                                json.dumps(res["answers"], ensure_ascii=False),
                                res["input_tokens"],
                                res["cached_tokens"],
                                res["output_tokens"],
                                time.time(),
                            ),
                        )
                        if idx % 30 == 0 or idx == len(todo):
                            conn.commit()
                    ok += 1
                else:
                    err += 1
                    print(f"  [{prov} ERR] {cid}: {err_msg[:140]}")
                if idx % 100 == 0 or idx == len(todo):
                    elapsed = time.time() - t0
                    print(f"  [{prov}] {idx}/{len(todo)} done (ok={ok}, err={err}) in {elapsed:.1f}s")
        conn.commit()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--mode", choices=["artifacts", "comments", "comments-irr"], required=True)
    parser.add_argument("--providers", nargs="+", default=["gemini", "openai", "typesafe"])
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--limit", type=int, default=None)
    args = parser.parse_args()

    conn = get_conn()
    if args.mode == "artifacts":
        run_artifact_coding(conn, args.providers, args.workers, args.limit)
    elif args.mode == "comments":
        run_comment_coding(conn, args.providers, args.workers, args.limit or 3500, irr_panel=False)
    elif args.mode == "comments-irr":
        run_comment_coding(conn, args.providers, args.workers, args.limit or 450, irr_panel=True)


if __name__ == "__main__":
    main()
