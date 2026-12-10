# How Gamers Learn Complex Exploits: A Multi-Platform Informal Learning Dataset of GTA 6 Glitches (v3.0)

[Explore the interactive guide](https://devanwaltonai-blip.github.io/gta6-learning-dataset/) · [Download v3.0 bundle (ZIP)](https://devanwaltonai-blip.github.io/gta6-learning-dataset/gta6-learning-v3.zip) · [Codebook](CODEBOOK.md) · [Learning-Science Rubric](RUBRIC.md) · [Dataset Card & Ethics](DATASET_CARD.md) · [Patch Timeline](data/patch_timeline.csv) · [Quickstart Explorer](examples/explore_dataset.py)

How do players informally teach, debug, verify, and generalize complex, brittle procedures in the wild—such as registering normally **unregisterable vehicles** (police cruisers, sheriff trucks, monster trucks, Rhino tanks, military vehicles, locked street-racing cars) in *Grand Theft Auto VI* while Rockstar actively patches exploits?

This open learning-science dataset pairs **1,489 collected GTA 6 artifacts** (**1,317 text-complete artifacts coded across three independent decision models; 922 in the primary learning study**, **100% with exact ISO 8601 UTC timestamps** aligned to Rockstar's launch and patch log) across **YouTube, Reddit (including `r/gtaglitches`), TikTok, and X/Twitter** with **15,956 coded community responses** across 618 artifacts—including **145 matched YouTube videos with dual `top` vs. `newest` comment streams** and **3,427 anonymized parent → reply peer-tutoring dyads** symmetrically spanning Reddit, YouTube, and TikTok. Every pedagogical and discourse dimension is grounded directly in **Schwartz, Tsang, & Blair (2016), *The ABCs of How We Learn: 26 Scientifically Proven Approaches, How They Work, and When to Use Them***.

---

## Dataset at a Glance

| File | Unit of Analysis | Coverage |
| --- | --- | --- |
| [data/artifacts.csv](data/artifacts.csv) | One public YouTube video, Reddit post, TikTok video, or X post | **1,489 collected**, **1,317 tri-model coded**, **922 in study** (`431` YouTube, `243` TikTok, `196` Reddit, `52` X; `902` primary unique copies; `922/922` exact ISO timestamps) |
| [data/comments.csv](data/comments.csv) | One coded substantive community response (top-level + matched nested replies across platforms) | **15,956 coded responses** (`9,363` YouTube, `3,945` TikTok, `2,101` Reddit, `547` X) across **618 study artifacts**, with **3,427 linked `parent_comment_key` tutoring edges** and **532 OP/creator replies** |
| [data/patch_timeline.csv](data/patch_timeline.csv) | Verified Rockstar GTA 6 launch & Title Update log | Official launch (`2026-11-19`), Patch `1.003.000` (`2026-11-30`), Patch `1.003.001` (`2026-12-08`), and snapshot (`2026-12-10`) |
| [data/reliability.json](data/reliability.json) | Tri-model inter-rater reliability + per-provider calibration means | **1,317 artifacts** and a stratified **4,252-comment 4-platform reliability panel** (`4,052` in-study released) |
| [data/analysis_summary.json](data/analysis_summary.json) | Precomputed statistical tables | 4-platform profiles, patch-era ratchet, Top-vs-Newest decay, `r/gtaglitches` tests, depth-0 controlled & depth-1 tutoring lift, dyad transitions, Spearman correlations |

### Study Sample by Glitch Domain (`in_study = 1`, N = 922)

| Glitch / Task Domain | Artifacts | Coded Comments | Mean Procedural Complexity (0–3) | Mean Worked Example Quality (0–3) | Mean Causal Mechanism Depth (0–3) |
| --- | ---: | ---: | ---: | ---: | ---: |
| `unregisterable_vehicles` (police cars, tanks, monster trucks, locked race cars) | 144 | 2,778 | 2.03 | 1.37 | 0.34 |
| `vehicle_registration_mechanics` (Pay 'n' Spray, Keyless Cloner, tracker tiers, warnings) | 143 | 2,101 | 1.18 | 1.04 | 0.40 |
| `money_duplication` (bag/van/car duplication, infinite cash) | 266 | 5,307 | 2.26 | 1.43 | 0.35 |
| `combat_movement_oob` (god mode, invisibility, wall breaches, speedrun skips, OOB) | 116 | 890 | 1.87 | 1.20 | 0.28 |
| `other_game_mechanic` (hidden unlocks, technical/engine breakdowns, mythbusters) | 253 | 4,880 | 1.19 | 1.11 | 0.41 |

---

## Key Learning-Science Findings

### 1. The "Symbol Pushing" Gap & Technical Benchmark Stress Test (*ABCs* Ch. K & W)
- **57.4%** of study artifacts (529/922) tackle **high-complexity multi-step procedures** (`procedural_complexity >= 1.5`), yet **94.0%** of those high-complexity artifacts score below `1.0 / 3.0` on **Causal Mechanism Depth** and **0.0%** reach a deep systems-level mental model (`>= 2.0`).
- **Stress test against sampling bias**: Explicitly targeting speedrun/engine/despawn breakdowns (`n = 110` technical benchmark artifacts) **more than doubles Causal Mechanism Depth** (`0.73` vs. `0.34`, Welch `t = 5.89`, **`p = 3.9 × 10⁻⁸`**) and yields `7.3%` deep-causal (`>= 2.0`) explainers—proving that deep systems explanations *do* exist in GTA 6's ecosystem, but are almost completely decoupled from high-complexity glitch recipes.

![Efficiency vs. Innovation Gap](figures/fig2_efficiency_vs_innovation.png)

### 2. The Patch Complexity Ratchet & Post-Patch Temporal Decay
Using exact ISO 8601 timestamps across all 922 study artifacts (`data/patch_timeline.csv`):
- Across Rockstar's three eras (**Launch `1.002`**, `n = 374` → **Patch `1.003.000`**, `n = 253` → **Patch `1.003.001`**, `n = 273`), **Procedural Complexity escalates monotonically** (`1.43 → 1.73 → 1.98`) and **patch mentions climb** (`20.6% → 33.6% → 50.9%`), yet **Causal Mechanism Depth drops monotonically** (`0.46 → 0.35 → 0.30`).
- On **145 matched dual-stream YouTube videos** (`top` vs. `newest` comments), **Patch / Edge-Case Auditing nearly doubles** (`13.7% → 25.9%`, **`p = 6.0 × 10⁻²⁹`**), **Claim Debunking jumps** (`18.1% → 26.8%`), and **Frustrated / Stuck efficacy surges** (`10.7% → 15.9%`), while **Peer Teaching collapses** (`19.0% → 11.1%`, **`p = 7.2 × 10⁻¹³`**).

![Temporal Post-Patch Decay on YouTube Glitch Tutorials](figures/fig5_top_vs_newest_patch_decay.png)

### 3. Reply-Depth Symmetry, TikTok's "Hidden Peer Tutoring," & 3,427 Multi-Turn Dyads
Collecting matched `reply_depth = 1` nested replies on YouTube (`1,233`) and TikTok (`1,409`) alongside Reddit (`912` depth 1–2) eliminates the top-level-only reply confound and reveals two striking CSCW/learning-science dynamics:
- **TikTok's hidden peer tutoring**: Top-level TikTok comments show only `6.2%` peer teaching, but nested TikTok replies jump **2.5× to `15.4%`** (`z = 9.51`, **`p = 1.8 × 10⁻²¹`**), with corrective feedback rising `15.3% → 18.2%` (`p = 4.4 × 10⁻⁵`).
- **OP/creator engagement drives platform differences**: Even at matched reply depths, Reddit leads in peer teaching (`20.9%` d0, `24.0%` d≥1), largely because **34.8% of nested Reddit replies come from the original poster**, compared with just `6.0%` on TikTok and `3.2%` on YouTube.
- **Multi-turn peer-tutoring dyads (`N = 3,427` linked edges)**: When a learner posts a **Stuck / Question** comment (`n = 934` direct replies), **`35.4%`** of replies deliver **Peer Teaching / Scaffolding** (`30.5%` corrective feedback). **Patch Audits** (`n = 551`) trigger **`31.9%`** peer cross-audits, and **Causal / Transfer Ideas** (`n = 230`) trigger **`28.7%`** empirical edge-case tests.

![Reply-Depth Symmetry and Multi-Turn Peer-Tutoring Dyads](figures/fig6_depth_symmetry_and_dyads.png)

### 4. Four-Platform Profiles, `r/gtaglitches` Community of Practice, & Pedagogy → Discourse
- **Four platforms (`p < 0.001` across all 13 numeric ABCs dimensions)**: YouTube (`n = 431`) leads in Worked Examples (`1.50`), JIT Scaffolding (`1.77`), and Contrasting Cases (`54.5%`); TikTok (`n = 243`) has the highest Procedural Complexity (`2.06`) and Clickbait Hype (`1.86`); Reddit (`n = 196`) has the lowest Hype (`0.56`) and highest peer teaching; X/Twitter (`n = 52`, `547` replies) functions as a high-hype viral discovery channel.
- **`r/gtaglitches` vs. general GTA 6 subreddits**: `r/gtaglitches` posts score **3.4× higher in Worked Example Quality** (`1.46` vs. `0.43`, `p < 10⁻⁸`) and **2.2× stronger in Epistemic Norms** (`0.65` vs. `0.30`, `p = 0.0013`), yet still show low Causal Mechanism Depth (`0.21` vs. `0.24`, `p = 0.47`).
- **Pedagogy → Discourse**: Contrasting Cases and Undoing Misconceptions significantly reduce learner stuck/troubleshooting rates while raising peer teaching; Causal Mechanism Depth, Worked Examples, and JIT Scaffolding predict Learner Transfer / Innovation; Extrinsic Clickbait Hype triggers heavy Claim Debunking (`ρ = +0.36***`) and suppresses Causal Self-Explanation.

![Cross-Platform ABCs Learning Mechanics](figures/fig1_platform_abcs.png)

![Community Learner Discourse](figures/fig3_learner_discourse.png)

![Artifact Pedagogy vs Community Responses](figures/fig4_pedagogy_to_outcomes.png)

---

## Tri-Model Inter-Rater Reliability & Human Validation Protocol

Three independent calibrated decision models (`gemini-decision-1`, `gpt-6-luna`, `jev-latest`) scored all **1,317 text-complete artifacts** and a stratified **4,252-comment 4-platform panel** (`4,052` in-study). Full metrics—including **per-provider calibration means**—live in [data/reliability.json](data/reliability.json).

| Artifact Dimension (N = 1,317) | Krippendorff's α | Comment Dimension (N = 4,252) | Krippendorff's α |
| --- | ---: | --- | ---: |
| `just_in_time_scaffolding` | 0.901 | `reports_empirical_test` | 0.896 |
| `glitch_domain` (5-class) | 0.888 | `mentions_patch_or_version` | 0.852 |
| `extrinsic_hype_vs_mastery` | 0.882 | `challenges_or_debunks_claim` | 0.757 |
| `spatial_visual_structuring` | 0.871 | `shows_transfer_or_innovation` | 0.742 |
| `worked_example_quality` | 0.850 | `collaborative_norm_signal` | 0.723 |
| `adaptive_transfer_prompt` | 0.846 | `self_efficacy_valence` (4-class) | 0.713 |
| `self_efficacy_framing` | 0.839 | `learner_response_type` (7-class) | 0.711 |
| `procedural_complexity` | 0.834 | `provides_corrective_feedback` | 0.705 |
| `undoing_misconceptions` | 0.825 | `shows_self_explanation_or_mechanism` | 0.520 *(exploratory)* |
| `analogy_or_prior_knowledge` | 0.780 | | |
| `artifact_role` (5-class) | 0.762 | | |
| `causal_mechanism_depth` | 0.760 | | |
| `contrasting_cases` | 0.612 | | |
| `community_norms_epistemic` | 0.584 *(exploratory)* | | |

**Blind Human Ground-Truth Validation**: Running `pipeline/export_and_analyze.py` generates blind stratified human-audit sheets (`raw/human_audit_artifacts.csv`, `n = 100` oversampling borderline/high-uncertainty items; `raw/human_audit_comments.csv`, `n = 150`). After blind human annotation, run `python -m pipeline.eval_human_audit` to compute human-vs-ensemble Krippendorff's α, Cohen's κ, Pearson `r`, MAE, and per-provider calibration bias.

---

## Quickstart

Validate release integrity and reproduce counts with zero external dependencies (Python 3.9+):

```bash
python verify.py
python examples/explore_dataset.py
```

Or analyze in pandas:

```python
import pandas as pd

artifacts = pd.read_csv("data/artifacts.csv", dtype={"artifact_id": "string"})
comments = pd.read_csv("data/comments.csv", dtype={"artifact_id": "string", "comment_key": "string", "parent_comment_key": "string"})

# Deduplicated primary study sample with exact patch eras
study = artifacts.query("in_study == 1 and is_primary_copy == 1")
print(study.groupby("patch_era")[["procedural_complexity", "causal_mechanism_depth"]].mean().round(3))

# Trace multi-turn peer-tutoring dyads (parent -> direct reply)
dyads = comments.merge(
    comments[["comment_key", "learner_response_type"]].rename(
        columns={"comment_key": "parent_comment_key", "learner_response_type": "parent_type"}
    ),
    on="parent_comment_key",
    how="inner",
)
print(pd.crosstab(dyads["parent_type"], dyads["learner_response_type"], normalize="index").round(3))
```

---

## Privacy & Citation

- **Privacy**: Public creator/channel handles, subreddit names, and canonical URLs are retained for provenance. Individual Reddit post authors, commenter usernames, original comment IDs, raw transcripts, raw comment text, and media files are **omitted** from the public release (local raw data and blind audit sheets in `raw/` are gitignored).
- **Theoretical Reference**: Schwartz, D. L., Tsang, J. M., & Blair, K. P. (2016). *The ABCs of How We Learn: 26 Scientifically Proven Approaches, How They Work, and When to Use Them*. W. W. Norton & Company.
- **Suggested Dataset Citation**: *How Gamers Learn Complex Exploits: A Multi-Platform Informal Learning Dataset of GTA 6 Glitches (v3.0, December 2026)*.
