# How Gamers Learn Complex Exploits: GTA 6 Informal Learning Dataset (v3.0)

[![DOI](https://zenodo.org/badge/github/1491906279.svg)](https://doi.org/10.5281/zenodo.25077457)

[Explore the interactive guide](https://devanwaltonai-blip.github.io/gta6-learning-dataset/) · [Download v3.0 bundle (ZIP)](https://devanwaltonai-blip.github.io/gta6-learning-dataset/gta6-learning-v3.zip) · [Codebook](CODEBOOK.md) · [Scoring Rubric](RUBRIC.md) · [Dataset Card & Limits](DATASET_CARD.md) · [Update Timeline](data/patch_timeline.csv) · [Quickstart Script](examples/explore_dataset.py)

When a trick in *Grand Theft Auto VI*—like saving a police cruiser, Rhino tank, or monster truck that the game refuses to let you keep—takes five fragile steps and breaks every time Rockstar ships a patch, how do players actually learn it?

This open dataset pairs **922 timestamped tutorials and discussions** across **YouTube, Reddit (including `r/gtaglitches`), TikTok, and X/Twitter** (selected from 1,489 collected posts; 1,317 rated across three independent models) with **15,956 coded player comments**. That includes **145 YouTube videos sampled twice** (early upvoted comments vs. recent post-patch comments) and **3,427 direct comment-to-reply conversations** spanning Reddit, YouTube, and TikTok.

---

## Key Findings at a Glance

### 1. Nine in Ten Complex Glitch Guides Never Explain Why They Work
When a glitch chains together a mission lock, a trailer spawn, and a garage boundary, blindly copying button presses leaves players helpless as soon as anything changes. Stated another way, players learn *what* to press, not *why* the game allows it.
- Across all **529 high-complexity tutorials** (rated `1.5` or higher on our 0-to-3 step-fragility scale), **94.0%** score below `1.0 / 3` on explaining the underlying game logic, and **0.0%** provide a deep systems explanation (`≥ 2.0`).
- **Sanity check against sampling bias:** To make sure our scoring could recognize deep explanations when present, we also collected **110 technical and speedrun breakdowns**. Their average explanation score more than doubles (`0.73` vs. `0.34`; Welch `t = 5.89`, `p < 0.000001`). Deep explainers exist in *GTA 6*—they are simply absent from mainstream glitch guides.

![Many Steps, Few Explanations](figures/fig2_efficiency_vs_innovation.png)

### 2. Patches Push Tricks Into Longer Chains While Peer Help Fades
Using exact UTC publication dates across all 922 posts aligned to Rockstar’s verified update log (`data/patch_timeline.csv`):
- Across **Game Launch** (`v1.002`, 374 posts) → **Update `1.003.000`** (253 posts) → **Hotfix `1.003.001`** (273 posts), step fragility climbs steadily (`1.43 → 1.73 → 1.98` out of 3) and patch mentions jump (`21% → 34% → 51%`), while explanations of why the trick works fall (`0.46 → 0.35 → 0.30`).
- Comparing early upvoted comments (`4,402`) against recent post-patch comments (`1,582`) on the **same 145 YouTube videos**, reports that a glitch is patched nearly double (`14% → 26%`), skeptical call-outs jump (`19% → 27%`), and frustration rises (`11% → 16%`)—at the exact moment peer help drops (`19% → 11%`).

![What Changes After a Game Patch](figures/fig5_top_vs_newest_patch_decay.png)

### 3. On TikTok, Most Peer Help Is Buried Inside Reply Threads
Reading only main, top-level comments makes TikTok look nearly devoid of peer help (`6.2%`). Collecting matched direct replies beneath those comments reveals a very different story:
- **Peer help jumps 2.5× inside TikTok replies** (`6.2% → 15.4%`), with concrete corrective tips also rising (`15.3% → 18.2%`).
- **Creator participation separates Reddit from video platforms:** Reddit maintains the highest peer-help rate (`20.9%` in main comments, `24.0%` in replies), largely because **34.8% of nested Reddit replies come directly from the original poster**, versus `6.0%` on TikTok and `3.2%` on YouTube.
- **How players reply to each other (`3,427` linked pairs):** When someone says they are stuck (`934` direct replies), **35%** of replies step in with peer help (`31%` give a concrete fix). Patch checks (`551` replies) draw **32%** cross-checks on other consoles/versions.

![Peer Help in Replies and How Players Respond](figures/fig6_depth_symmetry_and_dyads.png)

### 4. Each Platform Encourages a Different Teaching Style
- **YouTube** (`431` videos) leads in complete step-by-step walkthroughs (`1.49/3`), error warnings (`1.77/3`), and comparing what works vs. fails (`55%`).
- **TikTok** (`243` videos) packs in the most fragile glitch steps (`2.06/3`) alongside the heaviest clickbait hype (`1.86/3`).
- **Reddit** (`196` threads) stays calmest (lowest clickbait hype at `0.56/3`). Inside the dedicated `r/gtaglitches` subreddit (`24` posts), walkthrough quality is **3.4× higher** than in general *GTA 6* subreddits (`1.46` vs. `0.43`), yet explanations of why glitches work remain just as low (`0.21` vs. `0.24`).
- **X / Twitter** (`52` posts, `547` replies) acts mainly as a fast, high-hype discovery feed.
- **Tutorial style connects to reader reactions:** Across `512` posts with at least five comments, heavy clickbait hype is the strongest predictor of readers calling out or debunking a post (`+0.33`).

![How Teaching Style Differs Across Four Platforms](figures/fig1_platform_styles.png)

![What Players Talk About in Comments](figures/fig3_learner_discourse.png)

![How Tutorial Style Connects to Reader Reactions](figures/fig4_pedagogy_to_outcomes.png)

---

## Dataset Files

| File | What Each Row Represents | Coverage |
| --- | --- | --- |
| [data/artifacts.csv](data/artifacts.csv) | One public YouTube video, Reddit post, TikTok clip, or X post | **1,489 collected**, **1,317 rated by 3 models**, **922 in study** (`431` YouTube, `243` TikTok, `196` Reddit, `52` X; `902` unique primary copies; 100% exact UTC timestamps) |
| [data/comments.csv](data/comments.csv) | One coded player comment or nested reply | **15,956 comments** (`9,363` YouTube, `3,945` TikTok, `2,101` Reddit, `547` X) across **618 posts**, with **3,427 linked reply pairs** (`parent_comment_key`) and **532 creator/OP replies** |
| [data/patch_timeline.csv](data/patch_timeline.csv) | Verified *GTA 6* launch & update milestone | Launch (`2026-11-19`), Update `1.003.000` (`2026-11-30`), Hotfix `1.003.001` (`2026-12-08`), and snapshot (`2026-12-10`) |
| [data/reliability.json](data/reliability.json) | Three-model agreement metrics & calibration averages | All **1,317 posts** and a **4,252-comment** 4-platform verification panel |
| [data/analysis_summary.json](data/analysis_summary.json) | Precomputed summary tables | Reproduces every figure and comparison reported here |

### Study Posts by Topic (`in_study = 1`, 922 Posts)

| Topic | Posts | Coded Comments | Fragile Steps (0–3) | Walkthrough Quality (0–3) | Explains Why (0–3) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Blocked / unregisterable vehicles | 144 | 2,778 | 2.03 | 1.37 | 0.34 |
| Vehicle registration rules | 143 | 2,101 | 1.18 | 1.04 | 0.40 |
| Money & item duplication | 266 | 5,307 | 2.26 | 1.43 | 0.35 |
| God mode & wall breaches (OOB) | 116 | 890 | 1.87 | 1.20 | 0.28 |
| Other mechanics & technical deep dives | 253 | 4,880 | 1.19 | 1.11 | 0.41 |

---

## Rating Quality & Epistemic Limits

Three independent AI coding models (`gemini-decision-1`, `gpt-6-luna`, `jev-latest`) rated every text-complete post (`1,317`) and a stratified 4-platform comment panel (`4,252`). On Krippendorff’s `α` (`0` = chance, `1` = perfect agreement), core dimensions reach **0.76–0.90** for posts (`0.90` error warnings, `0.89` topic, `0.88` clickbait hype, `0.87` visual pointers, `0.85` walkthrough quality, `0.83` step fragility, `0.76` explaining why) and **0.71–0.90** for comments (`0.90` firsthand test, `0.85` patch mention, `0.76` call-out/debunk, `0.74` new variant, `0.71` main comment type, `0.71` concrete fix). Subtler cues (`0.52–0.61`, such as comparing cases or causal remarks inside short comments) are flagged as exploratory in [data/reliability.json](data/reliability.json).

We also highlight three important boundaries (detailed further in [DATASET_CARD.md](DATASET_CARD.md)):
1. **Public comments are not private gameplay:** Comments show what players choose to share publicly, not controlled pre/post skill tests.
2. **Targeted collection, not a random poll:** We intentionally oversampled blocked-vehicle glitches and technical deep dives to compare them directly.
3. **Human validation ready:** The pipeline exports blind stratified human-audit sheets (`raw/human_audit_artifacts.csv`, `n = 100`; `raw/human_audit_comments.csv`, `n = 150`, gitignored locally) and `python -m pipeline.eval_human_audit` for human-vs-model agreement checks.

---

## Quickstart

Check dataset integrity and print summary tables using Python 3.9+ (zero external libraries required):

```bash
python verify.py
python examples/explore_dataset.py
```

Or explore in `pandas`:

```python
import pandas as pd

artifacts = pd.read_csv("data/artifacts.csv", dtype={"artifact_id": "string"})
comments = pd.read_csv(
    "data/comments.csv",
    dtype={"artifact_id": "string", "comment_key": "string", "parent_comment_key": "string"},
)

# Compare step fragility vs. explanation depth across Rockstar update eras
study = artifacts.query("in_study == 1 and is_primary_copy == 1")
print(study.groupby("patch_era")[["procedural_complexity", "causal_mechanism_depth"]].mean().round(2))

# Trace direct comment -> reply pairs
pairs = comments.merge(
    comments[["comment_key", "learner_response_type"]].rename(
        columns={"comment_key": "parent_comment_key", "learner_response_type": "parent_type"}
    ),
    on="parent_comment_key",
    how="inner",
)
print(pd.crosstab(pairs["parent_type"], pairs["learner_response_type"], normalize="index").round(2))
```

---

## Privacy & Citation

- **Privacy:** Public URLs, channel names, creator handles, and subreddit names are kept for provenance. Individual Reddit post authors, commenter usernames, platform comment IDs, raw transcripts, raw comment text, and media files are **omitted** from the public release.
- **Citation:** Walton, D. (2026). *GTA 6 Informal Learning Dataset: Teaching Brittle Glitches Against a Live Patch Clock* (Version 3.0) [Data set]. Zenodo. https://doi.org/10.5281/zenodo.25077457 (machine-readable citation in [CITATION.cff](CITATION.cff)).

```bibtex
@dataset{walton_2026_gta6_learning,
  author    = {Walton, Devan},
  title     = {GTA 6 Informal Learning Dataset: Teaching Brittle Glitches Against a Live Patch Clock},
  version   = {3.0},
  year      = {2026},
  month     = dec,
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.25077457},
  url       = {https://doi.org/10.5281/zenodo.25077457},
  note      = {922 posts and videos, 15,956 coded comments, 3,427 direct reply pairs}
}
```
