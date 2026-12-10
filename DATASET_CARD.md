# Dataset Card: GTA 6 Informal Glitch Learning Dataset (`gta6-learning-dataset`, v3.0)

## Dataset Summary

This dataset documents how gamers informally teach, learn, debug, verify, and adapt complex video-game exploits in **Grand Theft Auto VI (GTA 6)**—with a core focus on **registering normally unregisterable vehicles** (police cruisers, sheriff trucks, monster trucks, Rhino tanks, military vehicles, locked street-racing cars) alongside vehicle-registration mechanics, duplication glitches, combat/OOB exploits, and technical/speedrun breakdowns.

Artifacts were collected across **YouTube**, **Reddit** (`r/GTAVI`, `r/GTA6`, `r/gtaglitches`, `r/GTA6unmoderated`, `r/GTA`, etc.), **TikTok**, and **X/Twitter**, and annotated using a learning-science rubric (`gta6_abcs_v1`) grounded directly in **Schwartz, Tsang, & Blair (2016), *The ABCs of How We Learn: 26 Scientifically Proven Approaches, How They Work, and When to Use Them***. Three independent calibrated decision models (`gemini-decision-1`, `gpt-6-luna`, `jev-latest`) coded all **1,317 text-complete artifacts** and a stratified **4,252-comment 4-platform reliability panel**.

---

## Theoretical Motivation

Complex video-game glitches are a uniquely sharp natural laboratory for learning science:

1. **Procedural Brittleness vs. Adaptive Expertise (*ABCs* Ch. K & W)**: Glitch procedures require exact multi-step sequences, state-machine preconditions, and RNG triggers—and Rockstar actively patches them (`data/patch_timeline.csv`). Blindly imitating a worked example (*efficiency / symbol pushing*) breaks when a patch or spawn state shifts; explaining underlying game-state logic (*causal mechanism / self-explanation*) supports adaptive transfer (*innovation*).
2. **Cross-Platform Media Affordances (*ABCs* Ch. O, V, Q, L, R, X)**: Long-form video (YouTube), threaded text inquiry & communities of practice (Reddit / `r/gtaglitches`), short-form video (TikTok), and viral microblogging (X/Twitter) foster distinct profiles of worked examples, contrasting cases, misconception undoing, epistemic norms, and clickbait hype.
3. **Comment Trees as Distributed Peer-Tutoring Labs (*ABCs* Ch. F, T, L, N, U, Y)**: Commenters run firsthand empirical replications, audit patch compatibility, debunk false claims, offer just-in-time peer scaffolding inside nested reply threads (`parent_comment_key`), and test transfer across restricted vehicles.

---

## Sampling & Collection Methodology

- **Collection Date**: December 10, 2026 (~21 days after GTA 6's November 19 launch; ~48 hours after Rockstar Title Update `1.003.001`).
- **Discovery**: Stratified keyword, subreddit (`r/gtaglitches`, `r/GTAVI`, `r/GTA6`, `r/GTA6unmoderated`), creator-catalog, debunk/mythbuster, and technical/speedrun benchmark searches via [Monid AI](https://monid.ai).
- **Enrichment**: Spoken transcripts plus full video metadata (exact ISO 8601 UTC publish dates, likes, total comment counts, full descriptions) were retrieved for YouTube (`496/496` transcribed videos); spoken transcripts with AI fallback for TikTok (`314` videos); full post bodies and nested comment trees for Reddit (`378` threads); and post replies for X/Twitter (`101` active threads). To eliminate top-level-only reply confounds and capture temporal decay, we collected **dual `top` vs. `newest` comment streams** on 145 matched YouTube videos plus **matched `reply_depth = 1` nested replies** across 300 YouTube and 300 TikTok top-level comments (`3,427` anonymized `parent_comment_key` dyad edges total).
- **Study Inclusion**: All 1,317 text-complete artifacts were coded across 3 models. Records with ensemble `is_informal_learning >= 0.60` (excluding generic weekly megathreads) receive `in_study = 1` (`N = 922`; `902` primary unique copies after flagging cross-posts via `duplicate_group_id` / `is_primary_copy`).

---

## Privacy, Ethics & Licensing

- **No Viewer PII or Raw Redistributed Text**: This public release omits raw transcripts, raw post bodies, raw comment text, individual Reddit post authors, commenter usernames, original comment IDs, and audiovisual media files. Anonymized `comment_key` and `parent_comment_key` labels are release-local and cannot link commenters across threads.
- **Public Attribution Retained**: Public URLs, YouTube channel names, TikTok/X creator handles, and Reddit subreddit names are retained for provenance.
- **Non-Identification Covenant**: Users of this dataset should not attempt to re-identify anonymous commenters.
- **Intended Use**: Academic research, learning-science pedagogy analysis, game-studies / HCI / CSCW scholarship, and teaching materials.
- **Removal / Correction Requests**: Open a GitHub Issue with the relevant `artifact_id` without posting private personal information.

---

## Known Limitations & Human Validation Protocol

1. **Observational, Non-Probability Sample**: Stratified queries intentionally oversample unregisterable-vehicle glitches, complex tutorials, and technical/speedrun benchmarks; counts do not estimate platform-wide prevalence.
2. **Discourse Proxies vs. Measured Learning Gains**: Comment language captures expressed replication, troubleshooting, peer teaching, self-explanation, and self-efficacy, not controlled pre/post skill assessments.
3. **Nested Data Dependencies**: Comments cluster within artifacts and reply trees (`parent_comment_key`), and artifacts cluster within creators/subreddits. Inferential models should account for clustering.
4. **LLM-Assisted Coding & Calibration Drift**: All rubric dimensions are scored by three independent calibrated decision models rather than human raters. Per-provider calibration means are reported transparently in `data/reliability.json` (showing, e.g., stricter thresholds in Gemini for `is_informal_learning` and stricter thresholds in OpenAI for `causal_mechanism_depth` and `community_norms_epistemic`). Blind stratified human-validation audit sheets (`raw/human_audit_artifacts.csv`, `n = 100`; `raw/human_audit_comments.csv`, `n = 150`, gitignored locally) and `pipeline/eval_human_audit.py` are included so researchers can compute human-vs-ensemble Krippendorff's α, Cohen's κ, MAE, and calibration curves prior to journal submission.
5. **Snapshot Volatility**: Engagement counts and patch statuses reflect December 10, 2026 snapshots; public links may later become unavailable.
