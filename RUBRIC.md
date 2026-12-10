# Learning-Science Coding Rubric (`gta6_abcs_v1`)

This rubric operationalizes core learning mechanisms from **Schwartz, D. L., Tsang, J. M., & Blair, K. P. (2016), *The ABCs of How We Learn: 26 Scientifically Proven Approaches, How They Work, and When to Use Them*** (W. W. Norton & Company) for studying informal procedural and conceptual learning in **Grand Theft Auto VI (GTA 6)** glitch communities across YouTube, Reddit, and TikTok.

All artifacts and a stratified comment reliability panel are scored independently by three calibrated decision models (`gemini-decision-1`, `gpt-6-luna`, `jev-latest`). Binary dimensions report calibrated probabilities (`0–1`), score dimensions report expected values on their anchored ordinal scales, and categorical dimensions report the category maximizing mean probability across models.

---

## Part 1: Instructional & Inquiry Artifacts (15 Dimensions)

### 1. `is_informal_learning` (binary)
*ABCs grounding: P (Participation), T (Teaching), Q (Question Driven)*

Does this GTA 6 post or video genuinely involve informal learning around accomplishing a task, executing a glitch/exploit/workaround, understanding a game mechanic (such as registering restricted or unregisterable vehicles, bypassing trackers, duplicating items/money, out-of-bounds/god mode), or troubleshooting why something works or fails? Answer No for pure memes, comedy clips, news/trailers, generic gameplay reactions, or unrelated GTA 5 / non-GTA-6 content.

### 2. `glitch_domain` (choice)
*ABCs grounding: K (Knowledge), P (Participation)*

Select the primary GTA 6 task or glitch domain addressed by this artifact:
- `unregisterable_vehicles` — Bypassing restrictions to register, store, steal, or customize blocked/unregisterable vehicles (police cruisers, sheriff trucks, monster trucks, Rhino tanks, military vehicles, locked street-racing or mod-shop vehicles).
- `vehicle_registration_mechanics` — Understanding or troubleshooting standard/bugged vehicle registration systems in GTA 6 (Pay 'n' Spray, Moses, Randy's Keyless Cloner, tracker tiers, unique car warnings, disappearing cars, plates).
- `money_duplication` — Money glitches, cash/stash bag duplication, vehicle/van duplication, sell-price exploits, or rapid cash farming exploits.
- `combat_movement_oob` — God mode, invisibility, no-wanted-level exploits, wall breaches, out-of-bounds, teleportation, or mission/speedrun skips.
- `other_game_mechanic` — Other GTA 6 secret mechanics, hidden unlocks, progression/mission guides, general bugs, or non-vehicle/non-money exploits.

### 3. `artifact_role` (choice)
*ABCs grounding: T (Teaching), W (Worked Examples), Q (Question Driven), U (Undoing)*

Select the primary informal-learning role of this post or video:
- `procedural_tutorial` — Step-by-step tutorial, walkthrough, or written guide intentionally teaching viewers how to execute a glitch or accomplish a game task.
- `discovery_or_showcase` — Shares a newly discovered glitch, exploit proof-of-concept, or patch-status update without a complete novice-ready tutorial.
- `troubleshooting_inquiry` — Question-driven post asking how to perform a mechanic, why a glitch/registration failed, or whether an exploit still works.
- `debunk_or_warning` — Explicitly debunks a clickbait glitch, warns of save corruption/despawn risks, or corrects a widespread mechanic misconception.
- `meta_discussion_or_other` — General discussion, showcase compilation, comedy/reaction clip, rumor, or non-instructional content.

### 4. `worked_example_quality` (score 0–3)
*ABCs grounding: W (Worked Examples), O (Observation)*

How clearly and completely does the artifact break the procedure into reproducible, ordered steps with concrete preconditions (chapter, location, spawn cue, vehicle/tool, inputs)?
- `0` — No actionable procedure (pure reaction, vague claim, or question with no steps)
- `1` — Partial or underspecified steps; omits key preconditions or triggers so a novice would likely get stuck
- `2` — Clear, complete linear step-by-step recipe enabling routine replication
- `3` — High-craft worked example with explicit preconditions, subgoal chunking, exact triggers/cues, and error-prevention guidance

### 5. `procedural_complexity` (score 0–3)
*ABCs grounding: D (Deliberate Practice), H (Hands On)*

How operationally complex and brittle is the target GTA 6 procedure itself (number of chained steps, timing/spatial precision, state-machine dependencies, RNG spawn conditions, or mission/chapter setups)?
- `0` — Single straightforward action or standard intended mechanic (no exploit chain)
- `1` — Simple 1–2 step bug or static map pickup/workaround with low execution friction
- `2` — Multi-step exploit (3–5 steps) with specific preconditions (e.g., RNG trailer spawn, safehouse boundary, chapter trigger, swap timing)
- `3` — Complex multi-stage glitch chain (5+ steps, tight timing/character-switch/duplication/mission-cancel exploits, or fragile state dependencies)

### 6. `causal_mechanism_depth` (score 0–3)
*ABCs grounding: S (Self-Explanation), E (Elaboration), K (Knowledge: Efficiency vs. Innovation)*

How deeply does the artifact explain **why** the glitch or game system behaves as it does under the hood—supporting conceptual understanding and adaptive innovation rather than blind "symbol pushing"?
- `0` — Pure blind recipe ("do X then Y") or no causal explanation of why it works or fails
- `1` — Brief surface hint of mechanism ("it tricks the game", "it resets the spawn/tracker")
- `2` — Clear causal explanation of how specific game-state flags, spawn tags, tracker tiers, or boundaries interact
- `3` — Systems-level mental model explaining underlying engine/rule interactions AND how constraints or variations follow from them

### 7. `contrasting_cases` (binary)
*ABCs grounding: C (Contrasting Cases)*

Does the artifact explicitly compare two or more concrete cases so learners can discern a critical feature (e.g., police truck *with* trailer vs. *without* trailer, standard vs. advanced tracker, real vs. glitched cop car, patched vs. unpatched behavior, Jason vs. Lucia, or method A vs. method B)?

### 8. `just_in_time_scaffolding` (score 0–3)
*ABCs grounding: J (Just-in-Time Telling), F (Feedback)*

How thoroughly does the artifact anticipate learner bottlenecks/failure modes and supply timely diagnostic scaffolding (e.g., "if it doesn't spawn, drive away and loop back", "if you get blocked, finish Randy's mission first")?
- `0` — No anticipation of failure modes or troubleshooting advice
- `1` — Brief generic caveat ("might take a few tries", "could be patched soon")
- `2` — Identifies a specific common failure point and gives a concrete recovery or prerequisite fix
- `3` — Anticipates multiple failure modes with conditional branching ("if X happens, do Y") or patch/platform troubleshooting

### 9. `undoing_misconceptions` (score 0–2)
*ABCs grounding: U (Undoing)*

To what extent does the artifact explicitly surface and correct a player misconception, false assumption, or misleading tutorial claim (e.g., clarifying that a "bugged" car actually requires Chapter 3 Keyless Cloner, or correcting false claims about how glitched cop cars behave)?
- `0` — Does not address any misconception
- `1` — Briefly warns against one common mistake or minor misunderstanding
- `2` — Explicitly confronts and refutes a widespread player misconception or false tutorial/clickbait claim with reasoning or evidence

### 10. `analogy_or_prior_knowledge` (binary)
*ABCs grounding: A (Analogy), E (Elaboration)*

Does the artifact explicitly draw an analogy to another game (e.g., GTA 5, GTA Online, RDR2), another in-game mechanic, or an everyday concept to help learners grasp the underlying principle?

### 11. `spatial_visual_structuring` (score 0–2)
*ABCs grounding: V (Visualization)*

How strongly does the artifact structure spatial, locational, or sequential cues for the learner (exact map landmarks/districts, visual alignment markers like garage lines, menu paths, or structured step/chapter organization)?
- `0` — No concrete spatial landmarks, visual cues, or structural signposting
- `1` — General location or basic visual/menu reference
- `2` — Precise map landmarks/routes, exact visual alignment cues, menu paths, or well-structured step/section signposting

### 12. `extrinsic_hype_vs_mastery` (score 0–3)
*ABCs grounding: R (Reward), X (eXcitement)*

How heavily does the artifact rely on sensationalist clickbait, artificial urgency, or extrinsic reward hype ("INSANE UNLIMITED MONEY!! DO THIS BEFORE PATCHED!!") versus calm, mastery-oriented instruction?
- `0` — Calm, matter-of-fact, curiosity- or mastery-oriented framing
- `1` — Mild enthusiasm or light urgency ("awesome trick", "try before Rockstar patches it")
- `2` — Noticeable clickbait/extrinsic-reward framing emphasizing easy money or overpowered gains
- `3` — Heavy hype/clickbait inflation, all-caps urgency, exaggerated promises, or engagement bait

### 13. `community_norms_epistemic` (score 0–2)
*ABCs grounding: N (Norms), P (Participation), B (Belonging)*

Rate the presence of constructive epistemic community norms: crediting the original glitch founder, specifying exact patch/version/platform, warning about save-file/despawn/ban risks, or explicitly inviting peer replication and verification.
- `0` — None of these epistemic community norms are present
- `1` — Enacts one clear norm (e.g., credits founder, states patch version, or warns about save/despawn risks)
- `2` — Enacts multiple strong epistemic norms (e.g., founder credit + patch/platform disclosure + risk/verification transparency)

### 14. `adaptive_transfer_prompt` (binary)
*ABCs grounding: G (Generation), K (Knowledge: Innovation)*

Does the artifact invite or show learners how to generalize, test variations, apply the glitch to other vehicles/locations/scenarios, or adapt the principle beyond the single demonstrated target?

### 15. `self_efficacy_framing` (score 0–2)
*ABCs grounding: Y (Yes I Can)*

How actively does the artifact support learner persistence and self-efficacy (normalizing failed attempts or RNG retries, reassuring novices that tricky steps are doable, or celebrating mastery)?
- `0` — No persistence or self-efficacy framing
- `1` — Brief reassurance ("pretty easy once you get the timing", "just reload if it doesn't spawn")
- `2` — Explicit growth/persistence scaffolding normalizing specific tricky failures and encouraging iterative mastery

---

## Part 2: Community Responses & Peer Discourse (9 Dimensions)

### 1. `learner_response_type` (choice)
*ABCs grounding: F (Feedback), T (Teaching), Q (Question Driven), S (Self-Explanation), U (Undoing), L (Listening and Sharing)*

- `replication_success` — Reports successfully executing/replicating the glitch or mechanic, often confirming it worked on their game.
- `troubleshooting_failure` — Reports getting stuck, failing a step, encountering a bug/despawn, or asking a specific procedural/mechanic question.
- `peer_teaching_scaffolding` — Teaches or helps other players: answers a question, supplies a missing prerequisite, shares a sharper tip/timing cue, or explains how to recover from failure.
- `patch_or_edge_case_audit` — Audits validity: reports whether it still works after a specific patch/platform, identifies an important caveat/limitation, or debunks clickbait/false claims.
- `causal_theorizing_or_transfer` — Explains WHY the glitch or restriction works under the hood, draws a cross-game analogy, or proposes/tests a new variation or transfer target (e.g., another vehicle or save).
- `social_appreciation_or_hype` — Thanks the creator, expresses excitement, humor, or gaming camaraderie without substantive procedural, diagnostic, or causal content.
- `off_topic_or_spam` — Spam, bot auto-moderation message, self-promotion, unrelated joke, or low-signal remark.

### 2. `provides_corrective_feedback` (binary)
*ABCs grounding: F (Feedback), T (Teaching), J (Just-in-Time Telling)*

Does this comment provide actionable diagnostic, corrective, or clarifying information that helps other learners succeed, avoid a mistake, or fix a broken step?

### 3. `reports_empirical_test` (binary)
*ABCs grounding: H (Hands On), F (Feedback)*

Does the commenter report firsthand empirical testing of the glitch or mechanic in their own playthrough (whether it succeeded, partially worked, or failed)?

### 4. `mentions_patch_or_version` (binary)
*ABCs grounding: K (Knowledge), N (Norms)*

Does the comment explicitly mention a game patch/version number, hotfix/update status, platform (PS5/Xbox/PC), or story chapter/mission prerequisite?

### 5. `challenges_or_debunks_claim` (binary)
*ABCs grounding: U (Undoing), C (Contrasting Cases)*

Does the commenter dispute, correct, debunk, or qualify a claim made in the tutorial/post (e.g., "patched", "clickbait", "sirens don't move traffic like real cop cars", "that's not a glitch")?

### 6. `shows_self_explanation_or_mechanism` (binary)
*ABCs grounding: S (Self-Explanation), E (Elaboration)*

Does the commenter explain or hypothesize WHY a glitch, bug, spawn rule, or registration restriction works in terms of underlying game logic, engine state, or design rules?

### 7. `shows_transfer_or_innovation` (binary)
*ABCs grounding: K (Knowledge: Innovation), G (Generation)*

Does the commenter extend the technique to a new target (another blocked car, mission, save, or setup), combine glitches, or propose a creative workaround/adaptation?

### 8. `self_efficacy_valence` (choice)
*ABCs grounding: Y (Yes I Can)*

- `mastery_confident` — Expresses success, mastery, or confidence ("got it!", "works every time", "figured it out").
- `persisting_engaged` — Actively trying, iterating, or constructively asking how to get it working.
- `frustrated_stuck` — Expresses frustration, giving up, or feeling stuck/punished by the bug or patch.
- `neutral_or_na` — No personal task-efficacy stance expressed (pure information, observation, joke, or meta-commentary).

### 9. `collaborative_norm_signal` (binary)
*ABCs grounding: L (Listening and Sharing), N (Norms), B (Belonging)*

Does the commenter explicitly collaborate with or support the community—e.g., building on another commenter's tip, crediting a discoverer, warning others to save them time/loss, or expressing genuine gratitude for help?
