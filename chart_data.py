"""Regenerate site_data.js (including all 922 real study artifact coordinates for the live SVG
Efficiency-vs-Innovation scatter explorer) and gta6-learning-v3.zip directly from public v3.0 files.

Runs with Python 3.9+ standard library only.
"""

from __future__ import annotations

import csv
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"

PLAT_IDX = {"youtube": 0, "reddit": 1, "tiktok": 2, "x": 3}
DOM_IDX = {
    "unregisterable_vehicles": 0,
    "vehicle_registration_mechanics": 1,
    "money_duplication": 2,
    "combat_movement_oob": 3,
    "other_game_mechanic": 4,
}
ERA_IDX = {"pre_launch": 0, "launch_1_002": 1, "patch_1_003_000": 2, "patch_1_003_001": 3}


def main() -> None:
    summary = json.loads((DATA / "analysis_summary.json").read_text(encoding="utf-8"))
    reliability = json.loads((DATA / "reliability.json").read_text(encoding="utf-8"))
    with (DATA / "patch_timeline.csv").open(encoding="utf-8", newline="") as f:
        patches = list(csv.DictReader(f))

    # Compact point array for all 922 in-study artifacts:
    # [plat_i, dom_i, era_i, complexity, causal, worked_ex, hype, flags_bitmask, creator_short, url]
    # flags_bitmask: bit0 = technical_benchmark/deep_mechanism, bit1 = r/gtaglitches
    points = []
    with (DATA / "artifacts.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            if r["in_study"] != "1":
                continue
            flags = 0
            if r["query_group"] in ("technical_benchmark", "deep_mechanism"):
                flags |= 1
            if (r["creator_or_community"] or "").lower() == "r/gtaglitches":
                flags |= 2
            points.append(
                [
                    PLAT_IDX.get(r["platform"], 0),
                    DOM_IDX.get(r["glitch_domain"], 4),
                    ERA_IDX.get(r["patch_era"], 1),
                    round(float(r["procedural_complexity"] or 0), 2),
                    round(float(r["causal_mechanism_depth"] or 0), 2),
                    round(float(r["worked_example_quality"] or 0), 2),
                    round(float(r["extrinsic_hype_vs_mastery"] or 0), 2),
                    flags,
                    (r["creator_or_community"] or "")[:28],
                    r["url"] or "",
                ]
            )

    payload = {
        "counts": summary["corpus_counts"],
        "efficiency_gap": summary["efficiency_innovation_gap"],
        "patch_eras": summary["patch_era_artifact_profiles"],
        "domains": summary["domain_learning_profiles"],
        "platforms": {
            k: summary["platform_learning_profiles"][k]
            for k in (
                "worked_example_quality",
                "procedural_complexity",
                "causal_mechanism_depth",
                "just_in_time_scaffolding",
                "contrasting_cases",
                "undoing_misconceptions",
                "spatial_visual_structuring",
                "community_norms_epistemic",
                "extrinsic_hype_vs_mastery",
            )
        },
        "top_vs_newest": summary["youtube_top_vs_newest_patch_decay"],
        "depth_lift": summary["depth0_vs_depth1_peer_tutoring_lift"],
        "dyads": summary["peer_tutoring_dyad_transitions"],
        "gtaglitches": summary.get("gtaglitches_community_of_practice", {}),
        "comments_by_platform": summary["comment_response_type_by_platform_all"],
        "comments_by_domain": summary["comment_response_type_by_domain"],
        "patches": patches,
        "points": points,
        "reliability": {
            "n_artifacts": reliability["artifacts"]["n_tri_model"],
            "n_comments": reliability["comments"]["n_tri_model"],
            "artifacts": {k: v["krippendorff_alpha"] for k, v in reliability["artifacts"]["dimensions"].items()},
            "comments": {k: v["krippendorff_alpha"] for k, v in reliability["comments"]["dimensions"].items()},
        },
    }

    js_text = "// Generated from public v3.0 release files by chart_data.py\n"
    js_text += "window.GTA6_DATA = " + json.dumps(payload, separators=(",", ":")) + ";\n"
    (ROOT / "site_data.js").write_text(js_text, encoding="utf-8")
    print(f"Wrote site_data.js ({len(js_text):,} bytes, {len(points)} study artifact points)")

    zip_path = ROOT / "gta6-learning-v3.zip"
    bundle_files = [
        "README.md",
        "CITATION.cff",
        "CODEBOOK.md",
        "RUBRIC.md",
        "DATASET_CARD.md",
        "verify.py",
        "examples/explore_dataset.py",
        "data/artifacts.csv",
        "data/comments.csv",
        "data/patch_timeline.csv",
        "data/reliability.json",
        "data/analysis_summary.json",
    ]
    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for rel in bundle_files:
            p = ROOT / rel
            if p.exists():
                zf.write(p, arcname=f"gta6-learning-v3/{rel}")
    print(f"Wrote {zip_path.name} ({zip_path.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
