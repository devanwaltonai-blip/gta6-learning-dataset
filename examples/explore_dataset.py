"""Dependency-free quickstart exploration script for the GTA 6 Informal Learning Dataset.

Runs with Python 3.9+ standard library only. Loads data/artifacts.csv and data/comments.csv,
prints cross-platform and glitch-domain ABCs profiles, and inspects learner responses on
unregisterable-vehicle glitches.
"""

from __future__ import annotations

import csv
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


def read_csv(name: str) -> list[dict[str, str]]:
    with (DATA / name).open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def mean_col(rows: list[dict[str, str]], col: str) -> float:
    vals = [float(r[col]) for r in rows if r.get(col) not in (None, "")]
    return sum(vals) / len(vals) if vals else 0.0


def main() -> None:
    artifacts = read_csv("artifacts.csv")
    comments = read_csv("comments.csv")
    study = [r for r in artifacts if r["in_study"] == "1"]
    study_by_id = {r["artifact_id"]: r for r in study}

    print(f"Collected artifacts : {len(artifacts)}")
    print(f"In-study artifacts  : {len(study)}")
    print(f"Coded comments      : {len(comments)} across {len({c['artifact_id'] for c in comments})} study artifacts\n")

    cols = [
        ("worked_example_quality", "WorkedEx"),
        ("procedural_complexity", "Complex"),
        ("causal_mechanism_depth", "Causal"),
        ("just_in_time_scaffolding", "JITScaf"),
        ("contrasting_cases", "Contrast"),
        ("extrinsic_hype_vs_mastery", "Hype"),
    ]
    print("=== 1. Cross-Platform ABCs Learning-Mechanics Means ===")
    header = f"{'Platform':10s} {'N':>4s} " + " ".join(f"{lbl:>9s}" for _, lbl in cols)
    print(header)
    for plat in ("youtube", "reddit", "tiktok", "x"):
        sub = [r for r in study if r["platform"] == plat]
        if not sub:
            continue
        vals = " ".join(f"{mean_col(sub, c):9.3f}" for c, _ in cols)
        print(f"{plat:10s} {len(sub):4d} {vals}")

    print("\n=== 2. Glitch-Domain Profiles ===")
    header2 = f"{'Domain':30s} {'N':>4s} " + " ".join(f"{lbl:>9s}" for _, lbl in cols[:4])
    print(header2)
    for dom in sorted({r["glitch_domain"] for r in study}):
        sub = [r for r in study if r["glitch_domain"] == dom]
        vals = " ".join(f"{mean_col(sub, c):9.3f}" for c, _ in cols[:4])
        print(f"{dom:30s} {len(sub):4d} {vals}")

    print("\n=== 3. Community Learner Responses by Platform (%) ===")
    types = [
        "replication_success",
        "peer_teaching_scaffolding",
        "troubleshooting_failure",
        "patch_or_edge_case_audit",
        "causal_theorizing_or_transfer",
        "social_appreciation_or_hype",
    ]
    for plat in ("reddit", "youtube", "tiktok", "x"):
        sub = [c for c in comments if c["platform"] == plat]
        if not sub:
            continue
        cnt = Counter(c["learner_response_type"] for c in sub)
        parts = [f"{t[:11]}={100*cnt[t]/len(sub):4.1f}%" for t in types]
        print(f"  {plat:8s} (n={len(sub):5d}): " + " | ".join(parts))

    yt_top = [c for c in comments if c["platform"] == "youtube" and c.get("comment_stream") == "top"]
    yt_new = [c for c in comments if c["platform"] == "youtube" and c.get("comment_stream") == "newest"]
    if yt_top and yt_new:
        print(f"\n=== 4. YouTube Top (n={len(yt_top)}) vs. Newest (n={len(yt_new)}) Post-Patch Shift ===")
        for col in ("mentions_patch_or_version", "challenges_or_debunks_claim", "reports_empirical_test", "provides_corrective_feedback"):
            print(f"  {col:34s}: top={100*mean_col(yt_top, col):5.1f}%  newest={100*mean_col(yt_new, col):5.1f}%")

    print("\n=== 5. Patch-Era Complexity Ratchet (Exact ISO Dates) ===")
    for era in ("launch_1_002", "patch_1_003_000", "patch_1_003_001"):
        sub = [r for r in study if r.get("patch_era") == era]
        if sub:
            print(
                f"  {era:16s} (n={len(sub):3d}): complexity={mean_col(sub, 'procedural_complexity'):.3f} | "
                f"causal={mean_col(sub, 'causal_mechanism_depth'):.3f} | patch_kw={100*mean_col(sub, 'mentions_patch_kw'):4.1f}%"
            )

    print("\n=== 6. Depth-0 vs. Nested Reply Peer-Teaching Lift ===")
    for plat in ("reddit", "youtube", "tiktok"):
        d0 = [c for c in comments if c["platform"] == plat and c["reply_depth"] == "0"]
        d1 = [c for c in comments if c["platform"] == plat and int(c["reply_depth"]) >= 1]
        if d0 and d1:
            pt0 = 100.0 * sum(c["learner_response_type"] == "peer_teaching_scaffolding" for c in d0) / len(d0)
            pt1 = 100.0 * sum(c["learner_response_type"] == "peer_teaching_scaffolding" for c in d1) / len(d1)
            print(f"  {plat:8s}: depth0={pt0:5.1f}% (n={len(d0):4d}) -> depth>=1={pt1:5.1f}% (n={len(d1):4d})")

    print("\n=== 7. Unregisterable-Vehicle Community Discourse Highlights ===")
    unreg = [c for c in comments if study_by_id[c["artifact_id"]]["glitch_domain"] == "unregisterable_vehicles"]
    bin_cols = [
        "reports_empirical_test",
        "provides_corrective_feedback",
        "mentions_patch_or_version",
        "challenges_or_debunks_claim",
        "shows_self_explanation_or_mechanism",
        "shows_transfer_or_innovation",
        "collaborative_norm_signal",
    ]
    print(f"N = {len(unreg)} comments on unregisterable-vehicle artifacts:")
    for col in bin_cols:
        print(f"  {col:38s}: {100 * mean_col(unreg, col):5.1f}%")


if __name__ == "__main__":
    main()
