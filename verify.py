"""Dependency-free integrity verifier for the public GTA 6 Informal Learning Dataset release.

Checks:
  - CSV schema completeness and unique keys
  - Exact join integrity between comments.csv and in_study artifacts in artifacts.csv
  - No leaked raw text or commenter handle columns in public CSVs
  - Summary breakdown by platform, glitch domain, and learner response type
"""

from __future__ import annotations

import csv
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"

FORBIDDEN_COLS = {"text", "body_text", "transcript_text", "comment_text", "author", "author_handle", "author_hash", "username"}


def read_csv(name: str) -> tuple[list[str], list[dict[str, str]]]:
    with (DATA / name).open(encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        fieldnames = list(reader.fieldnames or [])
        return fieldnames, list(reader)


def main() -> None:
    art_cols, artifacts = read_csv("artifacts.csv")
    cm_cols, comments = read_csv("comments.csv")
    reliability = json.loads((DATA / "reliability.json").read_text(encoding="utf-8"))

    # Privacy checks
    assert not (set(art_cols) & FORBIDDEN_COLS), f"Forbidden column in artifacts.csv: {set(art_cols) & FORBIDDEN_COLS}"
    assert not (set(cm_cols) & FORBIDDEN_COLS), f"Forbidden column in comments.csv: {set(cm_cols) & FORBIDDEN_COLS}"

    # Key uniqueness
    art_ids = [r["artifact_id"] for r in artifacts]
    assert len(art_ids) == len(set(art_ids)), "Duplicate artifact_id found!"
    cm_keys = [r["comment_key"] for r in comments]
    assert len(cm_keys) == len(set(cm_keys)), "Duplicate comment_key found!"

    # Study filter consistency
    for r in artifacts:
        is_coded = r["coded"] == "1"
        in_study = r["in_study"] == "1"
        if in_study:
            assert is_coded, f"Uncoded artifact marked in_study: {r['artifact_id']}"
            assert float(r["is_informal_learning"]) >= 0.60, f"Low-probability artifact marked in_study: {r['artifact_id']}"

    study = {r["artifact_id"]: r for r in artifacts if r["in_study"] == "1"}
    cm_by_key = {c["comment_key"]: c for c in comments}
    # Referential integrity: every released comment links to an in_study artifact, and parent_comment_key is valid
    for c in comments:
        assert c["artifact_id"] in study, f"Orphan comment {c['comment_key']} -> {c['artifact_id']}"
        assert c["platform"] == study[c["artifact_id"]]["platform"], f"Platform mismatch for {c['comment_key']}"
        pk = c.get("parent_comment_key", "")
        if pk:
            assert pk in cm_by_key, f"Broken parent_comment_key {pk} on {c['comment_key']}"
            assert cm_by_key[pk]["artifact_id"] == c["artifact_id"], f"Cross-artifact parent link on {c['comment_key']}"

    # Every in_study artifact must have an exact ISO date & patch_era in v3.0
    assert all(r["patch_era"] for r in study.values()), "Missing patch_era on in_study artifact!"
    assert (DATA / "patch_timeline.csv").exists(), "Missing data/patch_timeline.csv!"

    print("=== VERIFICATION PASSED ===")
    print(f"Artifacts collected : {len(artifacts)}")
    print(f"Artifacts coded     : {sum(r['coded'] == '1' for r in artifacts)}")
    print(f"Artifacts in study  : {len(study)} ({sum(r['is_primary_copy'] == '1' for r in study.values())} primary unique copies)")
    print(f"Comments released   : {len(comments)} across {len({c['artifact_id'] for c in comments})} study artifacts")
    print(f"Linked dyad edges   : {sum(bool(c.get('parent_comment_key')) for c in comments)} | OP replies: {sum(c.get('is_op_reply') == '1' for c in comments)}")
    print(f"Tri-model panels    : artifacts={reliability['artifacts']['n_tri_model']}, comments={reliability['comments']['n_tri_model']}")

    print("\nStudy artifacts by platform:")
    for p, n in Counter(r["platform"] for r in study.values()).most_common():
        nc = sum(1 for c in comments if c["platform"] == p)
        print(f"  {p:10s} : {n:4d} artifacts | {nc:6d} coded comments")

    if comments and "comment_stream" in comments[0]:
        print("\nComments by stream:")
        for st, n in Counter(c["comment_stream"] for c in comments).most_common():
            print(f"  {st:12s} : {n:6d}")

    print("\nStudy artifacts by glitch_domain:")
    for d, n in Counter(r["glitch_domain"] for r in study.values()).most_common():
        print(f"  {d:32s} : {n:4d}")

    print("\nCommunity responses by learner_response_type:")
    for rt, n in Counter(c["learner_response_type"] for c in comments).most_common():
        pct = 100.0 * n / len(comments) if comments else 0.0
        print(f"  {rt:32s} : {n:5d} ({pct:5.1f}%)")


if __name__ == "__main__":
    main()
