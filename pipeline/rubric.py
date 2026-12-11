"""Learning-science coding rubric grounded in informal learning research
'informal learning principles

Defines 15 artifact-level dimensions (YouTube tutorials, Reddit guides/inquiries, TikTok tutorials)
and 9 community-response dimensions (learner comments and nested peer replies).
"""

from __future__ import annotations

from typing import Any

RUBRIC_VERSION = "gta6_learning_v1"

ARTIFACT_QUESTIONS: list[dict[str, Any]] = [
    {
        "name": "is_informal_learning",
        "kind": "binary",
        "learning_constructs": ["P: Participation", "T: Teaching", "Q: Question Driven"],
        "instructions": (
            "Does this GTA 6 post or video genuinely involve informal learning around accomplishing a task, "
            "executing a glitch/exploit/workaround, understanding a game mechanic (such as registering restricted "
            "or unregisterable vehicles, bypassing trackers, duplicating items/money, out-of-bounds/god mode), "
            "or troubleshooting why something works or fails? Answer No for pure memes, comedy clips, news/trailers, "
            "generic gameplay reactions, or unrelated GTA 5 / non-GTA-6 content."
        ),
    },
    {
        "name": "glitch_domain",
        "kind": "choice",
        "learning_constructs": ["K: Knowledge", "P: Participation"],
        "instructions": "Select the primary GTA 6 task or glitch domain addressed by this artifact.",
        "choices": {
            "unregisterable_vehicles": (
                "Bypassing restrictions to register, store, steal, or customize blocked/unregisterable vehicles "
                "(police cruisers, sheriff trucks, monster trucks, Rhino tanks, military vehicles, locked street-racing "
                "or mod-shop vehicles)."
            ),
            "vehicle_registration_mechanics": (
                "Understanding or troubleshooting standard/bugged vehicle registration systems in GTA 6 "
                "(Pay 'n' Spray, Moses, Randy's Keyless Cloner, tracker tiers, unique car warnings, disappearing cars, plates)."
            ),
            "money_duplication": (
                "Money glitches, cash/stash bag duplication, vehicle/van duplication, sell-price exploits, or rapid cash farming exploits."
            ),
            "combat_movement_oob": (
                "God mode, invisibility, no-wanted-level exploits, wall breaches, out-of-bounds, teleportation, or mission/speedrun skips."
            ),
            "other_game_mechanic": (
                "Other GTA 6 secret mechanics, hidden unlocks, progression/mission guides, general bugs, or non-vehicle/non-money exploits."
            ),
        },
    },
    {
        "name": "artifact_role",
        "kind": "choice",
        "learning_constructs": ["T: Teaching", "W: Worked Examples", "Q: Question Driven", "U: Undoing"],
        "instructions": "Select the primary informal-learning role of this post or video.",
        "choices": {
            "procedural_tutorial": (
                "Step-by-step tutorial, walkthrough, or written guide intentionally teaching viewers how to execute a glitch or accomplish a game task."
            ),
            "discovery_or_showcase": (
                "Shares a newly discovered glitch, exploit proof-of-concept, or patch-status update without a complete novice-ready tutorial."
            ),
            "troubleshooting_inquiry": (
                "Question-driven post asking how to perform a mechanic, why a glitch/registration failed, or whether an exploit still works."
            ),
            "debunk_or_warning": (
                "Explicitly debunks a clickbait glitch, warns of save corruption/despawn risks, or corrects a widespread mechanic misconception."
            ),
            "meta_discussion_or_other": (
                "General discussion, showcase compilation, comedy/reaction clip, rumor, or non-instructional content."
            ),
        },
    },
    {
        "name": "worked_example_quality",
        "kind": "score",
        "learning_constructs": ["W: Worked Examples", "O: Observation"],
        "instructions": (
            "Rate the quality of the Worked Example / procedural demonstration (learning-science Ch. W & O): "
            "How clearly and completely does the artifact break the procedure into reproducible, ordered steps "
            "with concrete preconditions (chapter, location, spawn cue, vehicle/tool, inputs)?"
        ),
        "levels": [
            "0: No actionable procedure (pure reaction, vague claim, or question with no steps)",
            "1: Partial or underspecified steps; omits key preconditions or triggers so a novice would likely get stuck",
            "2: Clear, complete linear step-by-step recipe enabling routine replication",
            "3: High-craft worked example with explicit preconditions, subgoal chunking, exact triggers/cues, and error-prevention guidance",
        ],
    },
    {
        "name": "procedural_complexity",
        "kind": "score",
        "learning_constructs": ["D: Deliberate Practice", "H: Hands On"],
        "instructions": (
            "Rate the operational complexity and brittleness of the target GTA 6 procedure itself "
            "(number of chained steps, timing/spatial precision, state-machine dependencies, RNG spawn conditions, or mission/chapter setups)."
        ),
        "levels": [
            "0: Single straightforward action or standard intended mechanic (no exploit chain)",
            "1: Simple 1-2 step bug or static map pickup/workaround with low execution friction",
            "2: Multi-step exploit (3-5 steps) with specific preconditions (e.g., RNG trailer spawn, safehouse boundary, chapter trigger, swap timing)",
            "3: Complex multi-stage glitch chain (5+ steps, tight timing/character-switch/duplication/mission-cancel exploits, or fragile state dependencies)",
        ],
    },
    {
        "name": "causal_mechanism_depth",
        "kind": "score",
        "learning_constructs": ["S: Self-Explanation", "E: Elaboration", "K: Knowledge (Efficiency vs. Innovation)"],
        "instructions": (
            "Rate how deeply the artifact explains WHY the glitch or game system behaves as it does under the hood "
            "(learning-science Ch. S, E, K — supporting conceptual understanding and adaptive innovation rather than blind 'symbol pushing')."
        ),
        "levels": [
            "0: Pure blind recipe ('do X then Y') or no causal explanation of why it works or fails",
            "1: Brief surface hint of mechanism ('it tricks the game', 'it resets the spawn/tracker')",
            "2: Clear causal explanation of how specific game-state flags, spawn tags, tracker tiers, or boundaries interact",
            "3: Systems-level mental model explaining underlying engine/rule interactions AND how constraints or variations follow from them",
        ],
    },
    {
        "name": "contrasting_cases",
        "kind": "binary",
        "learning_constructs": ["C: Contrasting Cases"],
        "instructions": (
            "Does the artifact explicitly compare two or more concrete cases so learners can discern a critical feature "
            "(learning-science Ch. C — e.g., police truck WITH trailer vs. WITHOUT trailer, standard vs. advanced tracker, real vs. glitched cop car, "
            "patched vs. unpatched behavior, Jason vs. Lucia, or method A vs. method B)?"
        ),
    },
    {
        "name": "just_in_time_scaffolding",
        "kind": "score",
        "learning_constructs": ["J: Just-in-Time Telling", "F: Feedback"],
        "instructions": (
            "Rate how thoroughly the artifact anticipates learner bottlenecks/failure modes and supplies timely diagnostic "
            "scaffolding (learning-science Ch. J & F — e.g., 'if it doesn't spawn, drive away and loop back', 'if you get blocked, finish Randy's mission first')."
        ),
        "levels": [
            "0: No anticipation of failure modes or troubleshooting advice",
            "1: Brief generic caveat ('might take a few tries', 'could be patched soon')",
            "2: Identifies a specific common failure point and gives a concrete recovery or prerequisite fix",
            "3: Anticipates multiple failure modes with conditional branching ('if X happens, do Y') or patch/platform troubleshooting",
        ],
    },
    {
        "name": "undoing_misconceptions",
        "kind": "score",
        "learning_constructs": ["U: Undoing"],
        "instructions": (
            "To what extent does the artifact explicitly surface and correct a player misconception, false assumption, "
            "or misleading tutorial claim (learning-science Ch. U — e.g., clarifying that a 'bugged' car actually requires Chapter 3 Keyless Cloner, "
            "or correcting false claims about how glitched cop cars behave)?"
        ),
        "levels": [
            "0: Does not address any misconception",
            "1: Briefly warns against one common mistake or minor misunderstanding",
            "2: Explicitly confronts and refutes a widespread player misconception or false tutorial/clickbait claim with reasoning or evidence",
        ],
    },
    {
        "name": "analogy_or_prior_knowledge",
        "kind": "binary",
        "learning_constructs": ["A: Analogy", "E: Elaboration"],
        "instructions": (
            "Does the artifact explicitly draw an analogy to another game (e.g., GTA 5, GTA Online, RDR2), "
            "another in-game mechanic, or an everyday concept to help learners grasp the underlying principle (learning-science Ch. A & E)?"
        ),
    },
    {
        "name": "spatial_visual_structuring",
        "kind": "score",
        "learning_constructs": ["V: Visualization"],
        "instructions": (
            "Rate how strongly the artifact structures spatial, locational, or sequential cues for the learner "
            "(learning-science Ch. V — exact map landmarks/districts, visual alignment markers like garage lines, menu paths, or structured step/chapter organization)."
        ),
        "levels": [
            "0: No concrete spatial landmarks, visual cues, or structural signposting",
            "1: General location or basic visual/menu reference",
            "2: Precise map landmarks/routes, exact visual alignment cues, menu paths, or well-structured step/section signposting",
        ],
    },
    {
        "name": "extrinsic_hype_vs_mastery",
        "kind": "score",
        "learning_constructs": ["R: Reward", "X: eXcitement"],
        "instructions": (
            "Rate how heavily the artifact relies on sensationalist clickbait, artificial urgency, or extrinsic reward hype "
            "(learning-science Ch. R & X — e.g., 'INSANE UNLIMITED MONEY!! DO THIS BEFORE PATCHED!!') versus calm, mastery-oriented instruction."
        ),
        "levels": [
            "0: Calm, matter-of-fact, curiosity- or mastery-oriented framing",
            "1: Mild enthusiasm or light urgency ('awesome trick', 'try before Rockstar patches it')",
            "2: Noticeable clickbait/extrinsic-reward framing emphasizing easy money or overpowered gains",
            "3: Heavy hype/clickbait inflation, all-caps urgency, exaggerated promises, or engagement bait",
        ],
    },
    {
        "name": "community_norms_epistemic",
        "kind": "score",
        "learning_constructs": ["N: Norms", "P: Participation", "B: Belonging"],
        "instructions": (
            "Rate the presence of constructive epistemic community norms (learning-science Ch. N & P): "
            "crediting the original glitch founder, specifying exact patch/version/platform, warning about save-file/despawn/ban risks, "
            "or explicitly inviting peer replication and verification."
        ),
        "levels": [
            "0: None of these epistemic community norms are present",
            "1: Enacts one clear norm (e.g., credits founder, states patch version, or warns about save/despawn risks)",
            "2: Enacts multiple strong epistemic norms (e.g., founder credit + patch/platform disclosure + risk/verification transparency)",
        ],
    },
    {
        "name": "adaptive_transfer_prompt",
        "kind": "binary",
        "learning_constructs": ["G: Generation", "K: Knowledge (Innovation)"],
        "instructions": (
            "Does the artifact invite or show learners how to generalize, test variations, apply the glitch to other "
            "vehicles/locations/scenarios, or adapt the principle beyond the single demonstrated target (learning-science Ch. G & K)?"
        ),
    },
    {
        "name": "self_efficacy_framing",
        "kind": "score",
        "learning_constructs": ["Y: Yes I Can"],
        "instructions": (
            "Rate how actively the artifact supports learner persistence and self-efficacy (learning-science Ch. Y — "
            "normalizing failed attempts or RNG retries, reassuring novices that tricky steps are doable, or celebrating mastery)."
        ),
        "levels": [
            "0: No persistence or self-efficacy framing",
            "1: Brief reassurance ('pretty easy once you get the timing', 'just reload if it doesn't spawn')",
            "2: Explicit growth/persistence scaffolding normalizing specific tricky failures and encouraging iterative mastery",
        ],
    },
]


COMMENT_QUESTIONS: list[dict[str, Any]] = [
    {
        "name": "learner_response_type",
        "kind": "choice",
        "learning_constructs": ["F: Feedback", "T: Teaching", "Q: Question Driven", "S: Self-Explanation", "U: Undoing", "L: Listening & Sharing"],
        "instructions": "Select the primary informal-learning or community response move made by this commenter.",
        "choices": {
            "replication_success": (
                "Reports successfully executing/replicating the glitch or mechanic, often confirming it worked on their game."
            ),
            "troubleshooting_failure": (
                "Reports getting stuck, failing a step, encountering a bug/despawn, or asking a specific procedural/mechanic question."
            ),
            "peer_teaching_scaffolding": (
                "Teaches or helps other players: answers a question, supplies a missing prerequisite, shares a sharper tip/timing cue, or explains how to recover from failure."
            ),
            "patch_or_edge_case_audit": (
                "Audits validity: reports whether it still works after a specific patch/platform, identifies an important caveat/limitation, or debunks clickbait/false claims."
            ),
            "causal_theorizing_or_transfer": (
                "Explains WHY the glitch or restriction works under the hood, draws a cross-game analogy, or proposes/tests a new variation or transfer target (e.g., another vehicle or save)."
            ),
            "social_appreciation_or_hype": (
                "Thanks the creator, expresses excitement, humor, or gaming camaraderie without substantive procedural, diagnostic, or causal content."
            ),
            "off_topic_or_spam": (
                "Spam, bot auto-moderation message, self-promotion, unrelated joke, or low-signal remark."
            ),
        },
    },
    {
        "name": "provides_corrective_feedback",
        "kind": "binary",
        "learning_constructs": ["F: Feedback", "T: Teaching", "J: Just-in-Time Telling"],
        "instructions": (
            "Does this comment provide actionable diagnostic, corrective, or clarifying information that helps other learners "
            "succeed, avoid a mistake, or fix a broken step?"
        ),
    },
    {
        "name": "reports_empirical_test",
        "kind": "binary",
        "learning_constructs": ["H: Hands On", "F: Feedback"],
        "instructions": (
            "Does the commenter report firsthand empirical testing of the glitch or mechanic in their own playthrough "
            "(whether it succeeded, partially worked, or failed)?"
        ),
    },
    {
        "name": "mentions_patch_or_version",
        "kind": "binary",
        "learning_constructs": ["K: Knowledge", "N: Norms"],
        "instructions": (
            "Does the comment explicitly mention a game patch/version number, hotfix/update status, platform (PS5/Xbox/PC), "
            "or story chapter/mission prerequisite?"
        ),
    },
    {
        "name": "challenges_or_debunks_claim",
        "kind": "binary",
        "learning_constructs": ["U: Undoing", "C: Contrasting Cases"],
        "instructions": (
            "Does the commenter dispute, correct, debunk, or qualify a claim made in the tutorial/post "
            "(e.g., 'patched', 'clickbait', 'sirens don't move traffic like real cop cars', 'that's not a glitch')?"
        ),
    },
    {
        "name": "shows_self_explanation_or_mechanism",
        "kind": "binary",
        "learning_constructs": ["S: Self-Explanation", "E: Elaboration"],
        "instructions": (
            "Does the commenter explain or hypothesize WHY a glitch, bug, spawn rule, or registration restriction works "
            "in terms of underlying game logic, engine state, or design rules?"
        ),
    },
    {
        "name": "shows_transfer_or_innovation",
        "kind": "binary",
        "learning_constructs": ["K: Knowledge (Innovation)", "G: Generation"],
        "instructions": (
            "Does the commenter extend the technique to a new target (another blocked car, mission, save, or setup), "
            "combine glitches, or propose a creative workaround/adaptation?"
        ),
    },
    {
        "name": "self_efficacy_valence",
        "kind": "choice",
        "learning_constructs": ["Y: Yes I Can"],
        "instructions": "Classify the commenter's expressed task self-efficacy or emotional stance toward executing the procedure.",
        "choices": {
            "mastery_confident": "Expresses success, mastery, or confidence ('got it!', 'works every time', 'figured it out').",
            "persisting_engaged": "Actively trying, iterating, or constructively asking how to get it working.",
            "frustrated_stuck": "Expresses frustration, giving up, or feeling stuck/punished by the bug or patch.",
            "neutral_or_na": "No personal task-efficacy stance expressed (pure information, observation, joke, or meta-commentary).",
        },
    },
    {
        "name": "collaborative_norm_signal",
        "kind": "binary",
        "learning_constructs": ["L: Listening and Sharing", "N: Norms", "B: Belonging"],
        "instructions": (
            "Does the commenter explicitly collaborate with or support the community — e.g., building on another commenter's tip, "
            "crediting a discoverer, warning others to save them time/loss, or expressing genuine gratitude for help?"
        ),
    },
]
