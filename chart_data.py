"""Regenerate site_data.js and gta6-learning-v3.zip directly from the public v3.0 release files.

Runs with Python 3.9+ standard library only so anyone cloning the repository can
reproduce every interactive chart count and the downloadable ZIP bundle.
"""

from __future__ import annotations

import csv
import json
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


def main() -> None:
    summary = json.loads((DATA / "analysis_summary.json").read_text(encoding="utf-8"))
    reliability = json.loads((DATA / "reliability.json").read_text(encoding="utf-8"))
    with (DATA / "patch_timeline.csv").open(encoding="utf-8", newline="") as f:
        patches = list(csv.DictReader(f))

    payload = {
        "counts": summary["corpus_counts"],
        "efficiency_gap": summary["efficiency_innovation_gap"],
        "patch_eras": summary["patch_era_artifact_profiles"],
        "domains": summary["domain_abcs_profiles"],
        "platforms": {
            "worked_example_quality": summary["platform_abcs_profiles"]["worked_example_quality"],
            "procedural_complexity": summary["platform_abcs_profiles"]["procedural_complexity"],
            "causal_mechanism_depth": summary["platform_abcs_profiles"]["causal_mechanism_depth"],
            "just_in_time_scaffolding": summary["platform_abcs_profiles"]["just_in_time_scaffolding"],
            "contrasting_cases": summary["platform_abcs_profiles"]["contrasting_cases"],
            "undoing_misconceptions": summary["platform_abcs_profiles"]["undoing_misconceptions"],
            "extrinsic_hype_vs_mastery": summary["platform_abcs_profiles"]["extrinsic_hype_vs_mastery"],
            "community_norms_epistemic": summary["platform_abcs_profiles"]["community_norms_epistemic"],
        },
        "top_vs_newest": summary["youtube_top_vs_newest_patch_decay"],
        "depth_lift": summary["depth0_vs_depth1_peer_tutoring_lift"],
        "dyads": summary["peer_tutoring_dyad_transitions"],
        "gtaglitches": summary.get("gtaglitches_community_of_practice", {}),
        "comments_by_platform": summary["comment_response_type_by_platform_all"],
        "comments_by_domain": summary["comment_response_type_by_domain"],
        "patches": patches,
        "reliability": {
            "n_artifacts": reliability["artifacts"]["n_tri_model"],
            "n_comments": reliability["comments"]["n_tri_model"],
            "artifacts": {k: v["krippendorff_alpha"] for k, v in reliability["artifacts"]["dimensions"].items()},
            "comments": {k: v["krippendorff_alpha"] for k, v in reliability["comments"]["dimensions"].items()},
        },
    }

    js_text = "// Generated from data/analysis_summary.json, data/reliability.json, and data/patch_timeline.csv by chart_data.py\n"
    js_text += "window.GTA6_DATA = " + json.dumps(payload, separators=(",", ":")) + ";\n"
    (ROOT / "site_data.js").write_text(js_text, encoding="utf-8")
    print(f"Wrote site_data.js ({len(js_text):,} bytes)")

    # Build clean public ZIP bundle (zero raw/ files!)
    zip_path = ROOT / "gta6-learning-v3.zip"
    bundle_files = [
        "README.md",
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
