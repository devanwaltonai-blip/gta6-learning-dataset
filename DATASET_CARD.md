# Dataset Card: GTA 6 Informal Learning Dataset (`gta6-learning-dataset`, v3.0)

- **Author:** Devan Walton
- **DOI:** [10.5281/zenodo.25077457](https://doi.org/10.5281/zenodo.25077457)
- **License:** CC-BY-4.0

## Summary

This dataset documents how players informally teach, debug, fact-check, and adapt complex video-game glitches in **Grand Theft Auto VI (GTA 6)**—with a primary focus on **saving normally blocked or unregisterable vehicles** (police cruisers, sheriff trucks, monster trucks, Rhino tanks, military vehicles, locked street-racing cars) alongside car-registration rules, money-duplication glitches, god-mode/wall-breach exploits, and technical/speedrun breakdowns.

We collected posts and videos across **YouTube**, **Reddit** (`r/GTAVI`, `r/GTA6`, `r/gtaglitches`, `r/GTA6unmoderated`, `r/GTA`, etc.), **TikTok**, and **X/Twitter**, and scored them with a structured informal-learning rubric (`RUBRIC.md`). Three independent AI coding models (`gemini-decision-1`, `gpt-6-luna`, `jev-latest`) rated all **1,317 text-complete posts** and a stratified **4,252-comment** 4-platform verification panel.

---

## Research Motivation

Complex video-game glitches offer an unusually clear real-world setting for studying informal learning:

1. **Copying steps vs. understanding why a trick works:** Glitch tutorials often require five or more fragile steps—and Rockstar actively patches them (`data/patch_timeline.csv`). Copying steps blindly breaks the moment a patch or spawn condition shifts; understanding underlying game rules helps players troubleshoot and adapt.
2. **How platform design shapes informal teaching:** Long-form video (YouTube), threaded text communities (Reddit and `r/gtaglitches`), short-form video (TikTok), and rapid microblogging (X/Twitter) encourage sharply different balances of step-by-step demonstrations, error warnings, fact-checking norms, and clickbait hype.
3. **Comment sections as distributed peer-help spaces:** Players run firsthand tests in their own playthroughs, flag broken patches, debunk misleading videos, help stuck peers inside nested reply threads (`parent_comment_key`), and test variations on new vehicles.

---

## Sampling & Collection Methodology

- **Snapshot Date:** December 10, 2026 (~21 days after *GTA 6*’s November 19 launch; ~48 hours after Rockstar Hotfix `1.003.001`).
- **Discovery:** Stratified keyword, subreddit (`r/gtaglitches`, `r/GTAVI`, `r/GTA6`, `r/GTA6unmoderated`), creator-catalog, debunk/mythbuster, and technical/speedrun benchmark searches via [Monid AI](https://monid.ai).
- **Enrichment:** Spoken transcripts and full metadata (exact ISO 8601 UTC publish dates, likes, comment totals, full descriptions) were retrieved for YouTube (`496/496` transcribed videos); spoken transcripts with AI fallback for TikTok (`314` videos); full post bodies and nested comment trees for Reddit (`378` threads); and replies for X/Twitter (`101` active threads). To track post-patch decay and eliminate top-level-only reply bias, we collected **both early `top` and recent `newest` comment streams** on 145 matched YouTube videos plus **matched direct replies (`reply_depth = 1`)** across 300 YouTube and 300 TikTok top-level comments (`3,427` linked `parent_comment_key` pairs in total).
- **Study Inclusion:** All 1,317 text-complete posts were rated by all three models. Posts scoring at least `0.60` on `is_informal_learning` (excluding generic weekly megathreads) are marked `in_study = 1` (`922` posts; `902` primary unique copies after flagging cross-posts via `duplicate_group_id` / `is_primary_copy`).

---

## Privacy, Ethics & Intended Use

- **No Viewer PII or Raw Redistributed Text:** Public files omit raw transcripts, raw post bodies, raw comment text, individual Reddit post authors, commenter usernames, platform comment IDs, and media files. Anonymized `comment_key` and `parent_comment_key` IDs are local to this release and cannot link commenters across threads.
- **Public Attribution Kept:** Canonical public URLs, YouTube channel names, TikTok/X creator handles, and Reddit subreddit names are kept for provenance.
- **Non-Identification:** Users of this dataset should not attempt to re-identify anonymous commenters.
- **Intended Use:** Learning-science research, HCI / CSCW / game-studies analysis, and teaching materials.
- **Removal or Correction Requests:** Open a GitHub Issue citing the relevant `artifact_id` without posting private personal information.

---

## Known Limitations & Human Validation Protocol

1. **Targeted, Non-Random Sample:** Stratified queries intentionally oversample blocked-vehicle glitches, complex tutorials, and technical/speedrun breakdowns; counts should not be read as platform-wide prevalence estimates.
2. **Public Comments Are Not Controlled Learning Tests:** Comments reflect what players choose to write publicly—not private gameplay attempts or controlled pre/post skill assessments.
3. **Nested Structure:** Comments cluster within posts and reply trees (`parent_comment_key`), and posts cluster within creators and subreddits. Statistical models should account for clustering.
4. **AI-Assisted Coding & Calibration Differences:** All ratings come from three independent AI decision models rather than human raters. Per-model averages are reported transparently in `data/reliability.json` (for example, Gemini applies stricter thresholds on `is_informal_learning`, while OpenAI applies stricter thresholds on `causal_mechanism_depth` and `community_norms_epistemic`). Blind stratified human-audit sheets (`raw/human_audit_artifacts.csv`, `n = 100`; `raw/human_audit_comments.csv`, `n = 150`, gitignored locally) and `pipeline/eval_human_audit.py` are provided so researchers can measure human-vs-model agreement directly before publication.
5. **Snapshot Volatility:** Engagement metrics and patch status reflect December 10, 2026 snapshots; public links may later be edited or removed.
