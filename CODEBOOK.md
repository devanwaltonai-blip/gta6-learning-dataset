# Codebook & Field Definitions (v3.0)

All CSV files are UTF-8 encoded with header rows. Import `artifact_id`, `comment_key`, and `parent_comment_key` as strings. Empty cells denote unavailable or inapplicable measurements (not zero). Filter `artifacts.csv` to `in_study == 1` (and optionally `is_primary_copy == 1` to exclude cross-posted exact duplicates) to reproduce primary learning-science analyses.

---

## 1. `data/artifacts.csv`

One row per unique public GTA 6 post or video collected across YouTube, Reddit, TikTok, and X/Twitter.

| Field | Type | Description |
| --- | --- | --- |
| `artifact_id` | string | Unique cross-platform identifier prefixed by platform: `yt:<video_id>`, `rd:<post_id>`, `tt:<aweme_id>`, or `x:<tweet_id>`. Primary join key for `comments.csv`. |
| `platform` | string | Source platform: `youtube`, `reddit`, `tiktok`, or `x`. |
| `url` | string | Public canonical URL at collection time. |
| `creator_or_community` | string | Public YouTube channel name, TikTok/X creator handle, or Reddit subreddit (`r/GTAVI`, `r/gtaglitches`, `r/GTA6`, etc.). Individual Reddit post authors are omitted for privacy. |
| `posted_at` | string | Exact ISO 8601 UTC publication timestamp (100% coverage across all `in_study = 1` rows). |
| `days_since_launch` | float | Days elapsed since GTA 6 official launch (`2026-11-19T00:00:00Z`). Negative values indicate pre-launch posts. |
| `patch_era` | string | Rockstar Title Update era at publication time (see `data/patch_timeline.csv`): `pre_launch`, `launch_1_002` (Nov 19–29), `patch_1_003_000` (Nov 30–Dec 7), or `patch_1_003_001` (Dec 8+). |
| `query_group` | string | Discovery stratum label (`unregisterable_cars`, `vehicle_registration`, `complex_glitches`, `how_to_mechanics`, `gtaglitches_community`, `debunk_warning`, `deep_mechanism`, `technical_benchmark`, `combat_movement_oob`, `creator_catalog`). Sampling metadata, not experimental assignment. |
| `duration_sec` | float | Video running time in seconds (`youtube` and `tiktok`; blank for `reddit`/`x`). |
| `views` | int | Snapshot view count (`youtube`, `tiktok`, `x`). |
| `likes_or_score` | int | Snapshot likes (`youtube`, `tiktok`, `x`) or upvote score (`reddit`). |
| `comments_count_platform` | int | Platform-reported total comment/reply count at collection time. |
| `comments_collected` | int | Number of non-bot comments retrieved for this artifact before length filtering. |
| `like_rate`, `comment_rate` | float | `likes_or_score / views * 100` and `comments_count_platform / views * 100` where views > 0. |
| `shares`, `saves` | int | Snapshot share/retweet and bookmark/save counts (`tiktok`, `x`). |
| `upvote_ratio` | float | Reddit post upvote ratio (`0–1`). |
| `transcript_status`, `transcript_language` | string | `ok`, `none`, `error`, or `not_applicable` (`reddit`/`x`), and reported language code. |
| `total_word_count`, `transcript_word_count` | int | Word counts computed locally prior to text redaction. |
| `words_per_sec` | float | Approximate spoken pacing (`transcript_word_count / duration_sec`). |
| `mentions_patch_kw`, `mentions_prereq_kw` | 0/1 | Lexical indicators for patch/version terms (`patch`, `hotfix`, `1.003`, etc.) and GTA 6 progression/registration prerequisites (`chapter`, `Randy`, `Keyless Cloner`, `Pay 'n' Spray`, `Moses`). |
| `procedural_cue_count` | int | Count of English sequential markers (`step`, `first`, `second`, `next`, `then`, `finally`, `make sure`). |
| `you_ratio_per_100w` | float | Second-person address rate (`you`, `your`, `you're`, `yourself`) per 100 words. |
| `duplicate_group_id`, `is_primary_copy` | str / 0-1 | Exact normalized-title duplicate/cross-post group label; `is_primary_copy = 1` marks the canonical highest-engagement copy so researchers can cleanly deduplicate cross-posts. |
| `script_clone_cluster_id` | string | Candidate shared-script cluster linked transitively by Jaccard similarity `>= 0.28` across filtered content tokens (≥ 25 unique tokens). A match indicates high lexical overlap, not proven copying. |
| `coded`, `in_study`, `models_present` | int | `coded = 1` if scored; `in_study = 1` if `coded == 1`, ensemble `is_informal_learning >= 0.60`, and not a generic weekly megathread; `models_present` = contributing models (`0–3`). |
| `<dim>`, `<dim>_sd`, `<dim>_prob`, `<dim>_agree3`, `<dim>_{gemini,openai,typesafe}` | float/str | Ensemble and per-provider scores for all 15 informal-learning dimensions defined in [RUBRIC.md](RUBRIC.md). |
| `mean_uncertainty` | float | Descriptive dispersion index averaging normalized SDs (numeric dimensions) and `1 - winning_prob` (choice dimensions). |

---

## 2. `data/comments.csv`

One row per coded substantive community comment (`>= 18` characters, non-bot) linked to an `in_study == 1` artifact. Raw comment text and commenter usernames are omitted for privacy.

| Field | Type | Description |
| --- | --- | --- |
| `comment_key` | string | Release-local sequential row identifier (`c_00001`, ...). Cannot link commenters across threads. |
| `parent_comment_key` | string | Anonymized `comment_key` of the parent comment within the same thread when present (`reddit`, `youtube`, and `tiktok` nested replies), enabling multi-turn peer-tutoring dyad analysis without exposing platform comment IDs. Blank for top-level comments or orphan replies. |
| `artifact_id` | string | Parent artifact ID matching `artifacts.csv`. |
| `platform` | string | `youtube`, `reddit`, `tiktok`, or `x`. |
| `comment_stream` | string | Collection stream: `top` (top-ranked YouTube/TikTok comments), `newest` (newest post-patch YouTube comments not already in `top`), `reply` (matched nested `depth = 1` YouTube/TikTok replies), `thread` (Reddit comment tree), or `replies` (X/Twitter replies). |
| `reply_depth` | int | Thread nesting depth (`0` for top-level comments; `1–2` for nested replies). |
| `is_op_reply` | 0/1 | `1` if the commenter matched the artifact's original poster / creator handle locally prior to anonymization; `0` otherwise. |
| `likes_or_score`, `reply_count`, `word_count` | int | Snapshot likes/score, observed reply count, and locally computed comment word count. |
| `models_present` | int | `1` (Gemini) or `3` (Gemini + OpenAI + TypeSafe tri-model reliability panel). |
| `learner_response_type`, `learner_response_type_prob` | str/float | Winning informal-learning response category (7 classes; see [RUBRIC.md](RUBRIC.md)) and mean probability. |
| `provides_corrective_feedback` | float | Probability (`0–1`) of actionable diagnostic/corrective help for other learners. |
| `reports_empirical_test` | float | Probability (`0–1`) of firsthand empirical testing in the commenter's own game. |
| `mentions_patch_or_version` | float | Probability (`0–1`) of citing a patch/version, platform, or story prerequisite. |
| `challenges_or_debunks_claim` | float | Probability (`0–1`) of refuting, qualifying, or debunking the tutorial/post. |
| `shows_self_explanation_or_mechanism` | float | Probability (`0–1`) of explaining *why* a glitch or rule works under the hood. |
| `shows_transfer_or_innovation` | float | Probability (`0–1`) of extending the glitch to a new vehicle/target or proposing a workaround. |
| `self_efficacy_valence`, `self_efficacy_valence_prob` | str/float | Task self-efficacy category (`mastery_confident`, `persisting_engaged`, `frustrated_stuck`, `neutral_or_na`) and mean probability. |
| `collaborative_norm_signal` | float | Probability (`0–1`) of constructive community collaboration, crediting, or peer warning. |

---

## 3. Auxiliary Reference Tables

- **`data/patch_timeline.csv`**: Verified dates, console version numbers, and summaries for GTA 6 launch and Rockstar Title Updates (`1.002.000`, `1.002.001`, `1.003.000`, `1.003.001`).
- **`data/reliability.json`**: Tri-model inter-rater reliability (`krippendorff_alpha`, pairwise `r`, exact agreement, and **per-provider calibration means**) across all 1,317 artifacts and 4,252 comments.
- **`data/analysis_summary.json`**: Precomputed statistical tables reproducing all numbers in `README.md` and `figures/`.
