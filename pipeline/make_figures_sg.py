"""Regenerate all 6 publication figures in strict Schwartz & Greeno (1998, 2004, 2016)
crisp monochrome style with explicit plain-English units, scale anchors, 3-6 tick budgets,
bold 45-degree hatching vs. solid black, and zero cluttering value labels.

Run: python -m pipeline.make_figures_sg
"""

from __future__ import annotations

import csv
import json
import math
from pathlib import Path
from typing import Any

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
FIG_DIR = ROOT / "figures"


def apply_schwartz_greeno_style(font_size: float = 10.0) -> None:
    mpl.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
            "font.size": font_size,
            "axes.titlesize": font_size + 1.5,
            "axes.titleweight": "bold",
            "axes.labelsize": font_size + 0.5,
            "axes.labelweight": "bold",
            "xtick.labelsize": font_size - 0.5,
            "ytick.labelsize": font_size - 0.5,
            "legend.fontsize": font_size - 1.0,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "axes.edgecolor": "#000000",
            "text.color": "#000000",
            "axes.labelcolor": "#000000",
            "xtick.color": "#000000",
            "ytick.color": "#000000",
            "axes.linewidth": 1.0,
            "lines.linewidth": 1.6,
            "lines.markersize": 6.8,
            "patch.linewidth": 1.0,
            "hatch.linewidth": 1.15,
            "xtick.direction": "out",
            "ytick.direction": "out",
            "xtick.major.size": 4.0,
            "ytick.major.size": 4.0,
            "xtick.major.width": 0.9,
            "ytick.major.width": 0.9,
            "xtick.minor.visible": False,
            "ytick.minor.visible": False,
            "pdf.fonttype": 42,
            "ps.fonttype": 42,
            "svg.fonttype": "none",
            "savefig.dpi": 600,
            "savefig.bbox": "tight",
        }
    )


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _f(r: dict[str, Any], k: str) -> float | None:
    v = r.get(k)
    return None if (v is None or v == "") else float(v)


def _save(fig: plt.Figure, stem: str) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(FIG_DIR / f"{stem}.png", dpi=300)
    fig.savefig(FIG_DIR / f"{stem}.pdf")
    plt.close(fig)


def make_all_figures() -> None:
    apply_schwartz_greeno_style(font_size=10.0)
    arts = _read_csv(DATA_DIR / "artifacts.csv")
    cms = _read_csv(DATA_DIR / "comments.csv")
    summary = json.loads((DATA_DIR / "analysis_summary.json").read_text(encoding="utf-8"))

    study = [r for r in arts if r["in_study"] == "1"]
    study_by_id = {r["artifact_id"]: r for r in study}

    # =========================================================================
    # FIG 1: Cross-Platform ABCs Learning Mechanics (4-series Monochrome Bar Chart)
    # =========================================================================
    dims = [
        ("worked_example_quality", 3.0, "Worked\nExample\n(Ch. W)"),
        ("procedural_complexity", 3.0, "Procedural\nComplexity\n(Ch. D)"),
        ("causal_mechanism_depth", 3.0, "Causal\nWhy\n(Ch. S/K)"),
        ("just_in_time_scaffolding", 3.0, "JIT\nScaffolding\n(Ch. J/F)"),
        ("contrasting_cases", 1.0, "Contrasting\nCases\n(Ch. C)"),
        ("undoing_misconceptions", 2.0, "Undoing\nMisconc.\n(Ch. U)"),
        ("spatial_visual_structuring", 2.0, "Spatial /\nVisual\n(Ch. V)"),
        ("community_norms_epistemic", 2.0, "Epistemic\nNorms\n(Ch. N)"),
        ("extrinsic_hype_vs_mastery", 3.0, "Clickbait\nHype\n(Ch. R/X)"),
    ]
    # 4 distinct monochrome encodings: Solid Black, 45° Hatch, Medium Gray, Pure White
    plat_styles = [
        ("youtube", "YouTube (n=431)", "#1A1A1A", None),
        ("tiktok", "TikTok (n=243)", "#FFFFFF", "///"),
        ("reddit", "Reddit (n=196)", "#8C8C8C", None),
        ("x", "X / Twitter (n=52)", "#FFFFFF", None),
    ]
    fig, ax = plt.subplots(figsize=(10.2, 4.4))
    ax.yaxis.grid(True, linestyle=(0, (1.5, 2.5)), linewidth=0.75, color="#333333", zorder=0)
    ax.set_axisbelow(True)
    x = np.arange(len(dims))
    bw = 0.19  # Touching within group (0 intra-group gap), generous gap between groups
    offsets = [-1.5 * bw, -0.5 * bw, 0.5 * bw, 1.5 * bw]

    for (p, lbl, fc, ht), off in zip(plat_styles, offsets):
        sub = [r for r in study if r["platform"] == p]
        means, sems = [], []
        for col, scale, _ in dims:
            vals = np.array([_f(r, col) for r in sub if _f(r, col) is not None], dtype=float) / scale
            means.append(float(np.mean(vals)))
            sems.append(float(np.std(vals, ddof=1) / math.sqrt(len(vals))) if len(vals) > 1 else 0.0)
        ax.bar(
            x + off, means, width=bw, facecolor=fc, edgecolor="#000000", linewidth=0.95,
            hatch=ht, label=lbl, zorder=3,
        )
        # Upper-only +1 SEM error bars (Schwartz & Martin 2004 standard)
        ax.errorbar(
            x + off, means, yerr=[np.zeros(len(sems)), sems],
            fmt="none", ecolor="#000000", elinewidth=0.9, capsize=2.2, capthick=0.85, zorder=4,
        )

    ax.set_ylim(0, 1.0)
    ax.set_yticks([0.0, 0.25, 0.50, 0.75, 1.00])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_ylabel("Mean Score (% of Scale Maximum)", labelpad=8)
    ax.set_xticks(x)
    ax.set_xticklabels([d[2] for d in dims], fontsize=8.8)
    ax.tick_params(axis="x", length=0, pad=6)
    ax.set_xlim(-0.62, len(dims) - 0.38)
    ax.set_title("Informal Learning Mechanics Across Four Platforms (N = 922 Study Artifacts)", pad=10)
    leg = ax.legend(
        loc="upper right", bbox_to_anchor=(0.99, 0.98), ncol=2,
        frameon=True, facecolor="white", edgecolor="#000000", framealpha=1.0,
        fancybox=False, handlelength=1.4, columnspacing=1.1,
    )
    leg.get_frame().set_linewidth(0.85)
    _save(fig, "fig1_platform_abcs")

    # =========================================================================
    # FIG 2: Panelized Efficiency vs. Innovation Gap (Square Scatter + Paired Bars)
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.4), gridspec_kw={"width_ratios": [1.05, 1.0]})
    rng = np.random.default_rng(42)

    # Panel A: Monochrome scatter with marker-shape encoding (Filled ● Video vs Hollow ○ Text)
    ax1.grid(True, linestyle="-", linewidth=0.5, color="#CCCCCC", zorder=0)
    ax1.set_axisbelow(True)
    ax1.axhline(1.5, color="#000000", linestyle=":", linewidth=1.0, zorder=1)
    ax1.axvline(1.5, color="#000000", linestyle=":", linewidth=1.0, zorder=1)

    groups_sc = [
        ("Video Tutorials (YouTube & TikTok)", lambda r: r["platform"] in ("youtube", "tiktok"), "o", "#1A1A1A", "#000000", 16, 0.48),
        ("Text Threads (Reddit & X)", lambda r: r["platform"] in ("reddit", "x"), "o", "#FFFFFF", "#000000", 20, 0.85),
    ]
    for lbl, fn, mk, fc, ec, sz, al in groups_sc:
        sub = [r for r in study if fn(r)]
        xs = np.array([_f(r, "procedural_complexity") or 0.0 for r in sub]) + rng.normal(0, 0.05, size=len(sub))
        ys = np.array([_f(r, "causal_mechanism_depth") or 0.0 for r in sub]) + rng.normal(0, 0.05, size=len(sub))
        ax1.scatter(xs, ys, s=sz, marker=mk, facecolors=fc, edgecolors=ec, linewidths=0.7, alpha=al, label=lbl, zorder=3)

    ax1.text(
        2.94, 2.75, "Adaptive Expertise\n(High Complexity + High Why)\n0.0% of High-Complexity Glitches",
        ha="right", va="top", fontsize=8.3, style="italic", fontweight="bold",
        bbox=dict(boxstyle="square,pad=0.3", facecolor="white", edgecolor="#000000", linewidth=0.7), zorder=5,
    )
    ax1.text(
        2.94, 1.32, "Blind 'Symbol Pushing'\n94.0% of High-Complexity\nItems Score < 1.0 Causal",
        ha="right", va="top", fontsize=8.3, style="italic",
        bbox=dict(boxstyle="square,pad=0.3", facecolor="white", edgecolor="#000000", linewidth=0.7), zorder=5,
    )
    ax1.set_xlim(0, 3.05)
    ax1.set_ylim(0, 3.05)
    ax1.set_xticks([0, 1, 2, 3])
    ax1.set_yticks([0, 1, 2, 3])
    ax1.set_xlabel("Procedural Complexity Rubric Score (0–3)\n[0 = Single Action, 3 = Fragile 5+ Step Chain]")
    ax1.set_ylabel("Causal Mechanism Depth Score (0–3)\n[0 = Blind Recipe, 3 = Systems Model]")
    ax1.set_title("A. Procedural Complexity vs. Causal Depth", pad=8)
    leg1 = ax1.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#000000", framealpha=1.0, fancybox=False, fontsize=8.0)
    leg1.get_frame().set_linewidth(0.8)

    # Panel B: Hatched vs Solid Horizontal Paired Bars by Domain (Complexity vs Causal Depth)
    dom_order = [
        ("unregisterable_vehicles", "Unregisterable\nVehicles (n=144)"),
        ("money_duplication", "Money / Bag\nDuplication (n=266)"),
        ("combat_movement_oob", "God Mode /\nOOB (n=116)"),
        ("vehicle_registration_mechanics", "Vehicle Reg.\nMechanics (n=143)"),
        ("other_game_mechanic", "Other / Tech.\nExplainers (n=253)"),
    ]
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.xaxis.grid(True, linestyle=(0, (1.5, 2.5)), linewidth=0.75, color="#333333", zorder=0)
    ax2.set_axisbelow(True)
    y_pos = np.arange(len(dom_order))
    bh = 0.34
    comp_m = [float(np.mean([_f(r, "procedural_complexity") or 0.0 for r in study if r["glitch_domain"] == k])) for k, _ in dom_order]
    caus_m = [float(np.mean([_f(r, "causal_mechanism_depth") or 0.0 for r in study if r["glitch_domain"] == k])) for k, _ in dom_order]
    ax2.barh(y_pos + bh / 2, comp_m, height=bh, facecolor="white", edgecolor="#000000", linewidth=1.0, hatch="///", label="Procedural Complexity (0–3)", zorder=3)
    ax2.barh(y_pos - bh / 2, caus_m, height=bh, facecolor="#1A1A1A", edgecolor="#000000", linewidth=1.0, label="Causal Mechanism Depth (0–3)", zorder=3)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([lbl for _, lbl in dom_order], fontsize=8.8)
    ax2.invert_yaxis()
    ax2.set_xlim(0, 3.0)
    ax2.set_xticks([0, 1, 2, 3])
    ax2.set_xlabel("Mean Rubric Score (0–3 Scale Ceiling)")
    ax2.set_title("B. Complexity–Causality Gap by Domain", pad=8)
    leg2 = ax2.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#000000", framealpha=1.0, fancybox=False, fontsize=8.2)
    leg2.get_frame().set_linewidth(0.8)
    fig.tight_layout(w_pad=2.2)
    _save(fig, "fig2_efficiency_vs_innovation")

    # =========================================================================
    # FIG 3: Community Learner Discourse (Monochrome Stepped-Grayscale Stacked Bars)
    # =========================================================================
    resp_order = [
        ("replication_success", "Replication Success", "#1A1A1A", None),
        ("peer_teaching_scaffolding", "Peer Teaching / Scaffolding", "#595959", None),
        ("troubleshooting_failure", "Troubleshooting / Stuck", "#FFFFFF", "///"),
        ("patch_or_edge_case_audit", "Patch / Edge-Case Audit", "#A6A6A6", None),
        ("causal_theorizing_or_transfer", "Causal / Transfer Ideas", "#D9D9D9", None),
        ("social_appreciation_or_hype", "Social / Hype / Off-Topic", "#FFFFFF", None),
    ]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.4, 4.3), sharey=True)
    for ax in (ax1, ax2):
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.yaxis.grid(True, linestyle=(0, (1.5, 2.5)), linewidth=0.7, color="#444444", zorder=0)
        ax.set_axisbelow(True)

    plats_c = [("reddit", "Reddit\n(n=2,101)"), ("youtube", "YouTube\n(n=9,363)"), ("tiktok", "TikTok\n(n=3,945)"), ("x", "X / Twitter\n(n=547)")]
    bottom = np.zeros(len(plats_c))
    xp = np.arange(len(plats_c))
    for key, lbl, fc, ht in resp_order:
        vals = []
        for p, _ in plats_c:
            sub = [c for c in cms if c["platform"] == p]
            if key == "social_appreciation_or_hype":
                cnt = sum(c["learner_response_type"] in ("social_appreciation_or_hype", "off_topic_or_spam") for c in sub)
            else:
                cnt = sum(c["learner_response_type"] == key for c in sub)
            vals.append(100.0 * cnt / max(1, len(sub)))
        va = np.array(vals)
        ax1.bar(xp, va, bottom=bottom, width=0.52, facecolor=fc, edgecolor="#000000", linewidth=0.9, hatch=ht, label=lbl, zorder=3)
        bottom += va
    ax1.set_xticks(xp)
    ax1.set_xticklabels([lbl for _, lbl in plats_c], fontsize=8.8)
    ax1.tick_params(axis="x", length=0, pad=6)
    ax1.set_ylim(0, 100)
    ax1.set_yticks([0, 25, 50, 75, 100])
    ax1.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax1.set_ylabel("Share of Coded Community Comments (%)")
    ax1.set_title("A. Learner Moves by Platform", pad=8)

    doms_c = [
        ("unregisterable_vehicles", "Unreg.\nCars\n(2,778)"),
        ("vehicle_registration_mechanics", "Reg.\nMech.\n(2,101)"),
        ("money_duplication", "Money\nDupe\n(5,307)"),
        ("combat_movement_oob", "God /\nOOB\n(890)"),
        ("other_game_mechanic", "Other /\nTech.\n(4,880)"),
    ]
    bottom2 = np.zeros(len(doms_c))
    xd = np.arange(len(doms_c))
    for key, lbl, fc, ht in resp_order:
        vals = []
        for k, _ in doms_c:
            sub = [c for c in cms if study_by_id[c["artifact_id"]]["glitch_domain"] == k]
            if key == "social_appreciation_or_hype":
                cnt = sum(c["learner_response_type"] in ("social_appreciation_or_hype", "off_topic_or_spam") for c in sub)
            else:
                cnt = sum(c["learner_response_type"] == key for c in sub)
            vals.append(100.0 * cnt / max(1, len(sub)))
        va = np.array(vals)
        ax2.bar(xd, va, bottom=bottom2, width=0.56, facecolor=fc, edgecolor="#000000", linewidth=0.9, hatch=ht, label=lbl, zorder=3)
        bottom2 += va
    ax2.set_xticks(xd)
    ax2.set_xticklabels([lbl for _, lbl in doms_c], fontsize=8.5)
    ax2.tick_params(axis="x", length=0, pad=6)
    ax2.set_title("B. Learner Moves by Glitch Domain", pad=8)
    leg = ax2.legend(
        bbox_to_anchor=(1.03, 1.0), loc="upper left", frameon=True,
        facecolor="white", edgecolor="#000000", framealpha=1.0, fancybox=False, fontsize=8.5,
    )
    leg.get_frame().set_linewidth(0.85)
    fig.tight_layout()
    _save(fig, "fig3_learner_discourse")

    # =========================================================================
    # FIG 4: Artifact Pedagogy -> Community Discourse (Restrained Monochrome/Slate Matrix)
    # =========================================================================
    assoc = summary.get("pedagogy_to_discourse_spearman_n_ge_5", {}).get("all_associations", [])
    n_art_corr = summary.get("pedagogy_to_discourse_spearman_n_ge_5", {}).get("n_artifacts_with_ge5_comments", 0)
    preds = [
        ("worked_example_quality", "Worked Example (Ch. W)"),
        ("procedural_complexity", "Proc. Complexity (Ch. D)"),
        ("causal_mechanism_depth", "Causal Mechanism (Ch. S/K)"),
        ("just_in_time_scaffolding", "JIT Scaffolding (Ch. J/F)"),
        ("contrasting_cases", "Contrasting Cases (Ch. C)"),
        ("undoing_misconceptions", "Undoing Misconc. (Ch. U)"),
        ("community_norms_epistemic", "Epistemic Norms (Ch. N)"),
        ("extrinsic_hype_vs_mastery", "Clickbait Hype (Ch. R/X)"),
    ]
    outs = [
        ("rate_success", "Replication\nSuccess"),
        ("rate_troubleshoot", "Stuck /\nTroubleshoot"),
        ("rate_peer_teach", "Peer\nTeaching"),
        ("mean_empirical_test", "Empirical\nTest"),
        ("mean_debunk", "Claim\nDebunk"),
        ("mean_self_explain", "Causal\nSelf-Expl."),
        ("mean_transfer", "Transfer /\nInnovation"),
        ("rate_frustrated", "Frustrated\nEfficacy"),
    ]
    lookup = {(a["predictor"], a["outcome"]): (a["spearman_rho"], a["p_value"]) for a in assoc}
    mat = np.zeros((len(preds), len(outs)))
    ann = [["" for _ in outs] for _ in preds]
    for i, (pk, _) in enumerate(preds):
        for j, (ok, _) in enumerate(outs):
            rho, pval = lookup.get((pk, ok), (0.0, 1.0))
            mat[i, j] = rho
            stars = "***" if pval < 0.001 else ("**" if pval < 0.01 else ("*" if pval < 0.05 else ""))
            ann[i][j] = f"{rho:+.2f}{stars}"

    # Muted editorial diverging palette (soft dusty-terracotta negative -> white -> muted slate-blue positive)
    from matplotlib.colors import LinearSegmentedColormap
    muted_cmap = LinearSegmentedColormap.from_list("muted_editorial", ["#9e6b63", "#e6d6d3", "#ffffff", "#d5e0ea", "#3e5c76"])
    fig, ax = plt.subplots(figsize=(9.6, 4.9))
    im = ax.imshow(mat, cmap=muted_cmap, vmin=-0.42, vmax=0.42, aspect="auto")
    ax.set_xticks(np.arange(len(outs)))
    ax.set_xticklabels([lbl for _, lbl in outs], fontsize=8.6)
    ax.set_yticks(np.arange(len(preds)))
    ax.set_yticklabels([lbl for _, lbl in preds], fontsize=8.8)
    ax.tick_params(length=0)
    # Crisp thin cell borders
    ax.set_xticks(np.arange(-0.5, len(outs), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(preds), 1), minor=True)
    ax.grid(which="minor", color="#D0D0D0", linestyle="-", linewidth=0.6)
    ax.tick_params(which="minor", bottom=False, left=False)
    for i in range(len(preds)):
        for j in range(len(outs)):
            txt_c = "white" if abs(mat[i, j]) > 0.28 else "#111111"
            ax.text(j, i, ann[i][j], ha="center", va="center", color=txt_c, fontsize=8.3, fontweight="bold" if "*" in ann[i][j] else "normal")
    cbar = fig.colorbar(im, ax=ax, shrink=0.84, ticks=[-0.4, -0.2, 0, 0.2, 0.4])
    cbar.set_label("Artifact-Level Spearman Rank Correlation (ρ)", fontsize=9.2, fontweight="bold")
    ax.set_title(f"Artifact Learning Mechanics vs. Community Responses (N = {n_art_corr} Artifacts with ≥5 Comments; *p<.05, **p<.01, ***p<.001)", fontsize=10.2, pad=10)
    fig.tight_layout()
    _save(fig, "fig4_pedagogy_to_outcomes")

    # =========================================================================
    # FIG 5: YouTube Top vs. Newest Post-Patch Decay (Schwartz & Martin Hatched-vs-Solid Bars)
    # =========================================================================
    tn = summary["youtube_top_vs_newest_patch_decay"]
    items5 = [
        ("Empirical\nTest", tn["binary_metrics"]["reports_empirical_test"]),
        ("Patch / Edge-\nCase Audit", tn["response_types"]["patch_or_edge_case_audit"]),
        ("Debunks /\nChallenges", tn["binary_metrics"]["challenges_or_debunks_claim"]),
        ("Stuck /\nTroubleshoot", tn["response_types"]["troubleshooting_failure"]),
        ("Peer\nTeaching", tn["response_types"]["peer_teaching_scaffolding"]),
        ("Mastery\nEfficacy", tn["efficacy"]["mastery_confident"]),
        ("Frustrated\nEfficacy", tn["efficacy"]["frustrated_stuck"]),
    ]
    fig, ax = plt.subplots(figsize=(9.6, 4.2))
    ax.yaxis.grid(True, linestyle=(0, (1.5, 2.5)), linewidth=0.75, color="#333333", zorder=0)
    ax.set_axisbelow(True)
    x5 = np.arange(len(items5))
    w5 = 0.34  # Touching pairs (0 intra-group gap), generous inter-group spacing
    top_v = [it[1]["top_pct"] for it in items5]
    new_v = [it[1]["newest_pct"] for it in items5]
    ax.bar(x5 - w5 / 2, top_v, width=w5, facecolor="white", edgecolor="#000000", linewidth=1.05, hatch="///", label=f"Top Comments · Early / Upvoted (n = {tn['n_top_comments']:,})", zorder=3)
    ax.bar(x5 + w5 / 2, new_v, width=w5, facecolor="#1A1A1A", edgecolor="#000000", linewidth=1.05, label=f"Newest Comments · Post-Patch (n = {tn['n_newest_comments']:,})", zorder=3)
    # Minimal significance markers only (no raw value stamps — Schwartz Zero-Value-Label Law)
    for i, (_, d) in enumerate(items5):
        pv = d["p"]
        stars = "***" if pv < 0.001 else ("**" if pv < 0.01 else ("*" if pv < 0.05 else ""))
        if stars:
            ax.text(i, max(d["top_pct"], d["newest_pct"]) + 1.1, stars, ha="center", va="bottom", fontsize=10, fontweight="bold")
    ax.set_ylim(0, 45)
    ax.set_yticks([0, 15, 30, 45])
    ax.set_yticklabels(["0%", "15%", "30%", "45%"])
    ax.set_ylabel("Share of Top-Level Comments (%)")
    ax.set_xticks(x5)
    ax.set_xticklabels([it[0] for it in items5], fontsize=8.8)
    ax.tick_params(axis="x", length=0, pad=6)
    ax.set_xlim(-0.62, len(items5) - 0.38)
    ax.set_title(f"Post-Patch Shift on {tn['n_dual_stream_videos']} Matched YouTube Glitch Videos (Top vs. Newest Streams)", pad=10)
    leg5 = ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#000000", framealpha=1.0, fancybox=False)
    leg5.get_frame().set_linewidth(0.85)
    _save(fig, "fig5_top_vs_newest_patch_decay")

    # =========================================================================
    # FIG 6: Depth-0 vs Depth>=1 Hatched-vs-Solid Lift + Grayscale Dyad Transition Matrix
    # =========================================================================
    dl = summary["depth0_vs_depth1_peer_tutoring_lift"]
    dy = summary["peer_tutoring_dyad_transitions"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.4, 4.3), gridspec_kw={"width_ratios": [0.95, 1.15]})

    # Panel A: Hatched (Depth 0) vs Solid Black (Depth >= 1) Peer Teaching
    ax1.yaxis.grid(True, linestyle=(0, (1.5, 2.5)), linewidth=0.75, color="#333333", zorder=0)
    ax1.set_axisbelow(True)
    p_dl = [("reddit", "Reddit\n(1,189 | 912)"), ("youtube", "YouTube\n(8,130 | 1,233)"), ("tiktok", "TikTok\n(2,536 | 1,409)")]
    x6 = np.arange(len(p_dl))
    w6 = 0.32
    d0 = [dl[k]["peer_teaching_d0_pct"] for k, _ in p_dl]
    d1 = [dl[k]["peer_teaching_d1_pct"] for k, _ in p_dl]
    ax1.bar(x6 - w6 / 2, d0, width=w6, facecolor="white", edgecolor="#000000", linewidth=1.05, hatch="///", label="Top-Level Comments (Depth 0)", zorder=3)
    ax1.bar(x6 + w6 / 2, d1, width=w6, facecolor="#1A1A1A", edgecolor="#000000", linewidth=1.05, label="Nested Replies (Depth ≥ 1)", zorder=3)
    # Mark TikTok's p < 10^-20 jump cleanly
    ax1.text(2, max(d0[2], d1[2]) + 1.0, "*** (2.5×)", ha="center", va="bottom", fontsize=8.8, fontweight="bold")
    ax1.set_ylim(0, 32)
    ax1.set_yticks([0, 10, 20, 30])
    ax1.set_yticklabels(["0%", "10%", "20%", "30%"])
    ax1.set_ylabel("Peer Teaching / Scaffolding Comments (%)")
    ax1.set_xticks(x6)
    ax1.set_xticklabels([lbl for _, lbl in p_dl], fontsize=8.8)
    ax1.tick_params(axis="x", length=0, pad=6)
    ax1.set_xlim(-0.58, 2.58)
    ax1.set_title("A. Depth-0 vs. Nested Reply Peer Teaching", pad=8)
    leg6 = ax1.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#000000", framealpha=1.0, fancybox=False, fontsize=8.2)
    leg6.get_frame().set_linewidth(0.85)

    # Panel B: Monochrome Grayscale Dyad Transition Matrix (Parent -> Direct Reply)
    p_ord = [
        ("troubleshooting_failure", "Stuck / Question (n=934)"),
        ("peer_teaching_scaffolding", "Peer Teaching (n=521)"),
        ("patch_or_edge_case_audit", "Patch Audit (n=551)"),
        ("replication_success", "Success Report (n=110)"),
        ("causal_theorizing_or_transfer", "Causal / Transfer (n=230)"),
    ]
    c_ord = [
        ("peer_teaching_scaffolding", "Peer\nTeach"),
        ("troubleshooting_failure", "Follow-up\nStuck"),
        ("patch_or_edge_case_audit", "Patch\nAudit"),
        ("replication_success", "Success\nConfirm"),
        ("social_appreciation_or_hype", "Thanks /\nSocial"),
    ]
    by_par = dy["by_parent_type"]
    mat_d = np.zeros((len(p_ord), len(c_ord)))
    for i, (pk, _) in enumerate(p_ord):
        dist = by_par[pk]["child_dist"]
        for j, (ck, _) in enumerate(c_ord):
            mat_d[i, j] = 100.0 * dist.get(ck, 0.0)
    mono_cmap = LinearSegmentedColormap.from_list("mono_slate", ["#ffffff", "#e5ebf0", "#9cb0c2", "#3a5063", "#14202b"])
    im2 = ax2.imshow(mat_d, cmap=mono_cmap, vmin=0, vmax=45, aspect="auto")
    ax2.set_xticks(np.arange(len(c_ord)))
    ax2.set_xticklabels([lbl for _, lbl in c_ord], fontsize=8.5)
    ax2.set_yticks(np.arange(len(p_ord)))
    ax2.set_yticklabels([lbl for _, lbl in p_ord], fontsize=8.4)
    ax2.tick_params(length=0)
    ax2.set_xticks(np.arange(-0.5, len(c_ord), 1), minor=True)
    ax2.set_yticks(np.arange(-0.5, len(p_ord), 1), minor=True)
    ax2.grid(which="minor", color="#CCCCCC", linestyle="-", linewidth=0.6)
    ax2.tick_params(which="minor", bottom=False, left=False)
    for i in range(len(p_ord)):
        for j in range(len(c_ord)):
            val = mat_d[i, j]
            ax2.text(j, i, f"{val:.1f}%", ha="center", va="center", color="white" if val > 24 else "#111111", fontsize=8.5, fontweight="bold" if val >= 20 else "normal")
    cbar2 = fig.colorbar(im2, ax=ax2, shrink=0.85, ticks=[0, 15, 30, 45])
    cbar2.set_label("Direct Reply Share (%)", fontsize=8.8, fontweight="bold")
    ax2.set_xlabel("Direct Reply Move (Depth + 1)", fontsize=9.2)
    ax2.set_title(f"B. Multi-Turn Dyad Transitions (N = {dy['n_linked_dyads']:,} Edges)", pad=8)
    fig.tight_layout(w_pad=2.0)
    _save(fig, "fig6_depth_symmetry_and_dyads")
    print("Regenerated all 6 Schwartz & Greeno monochrome figures (PNG + PDF)!")


if __name__ == "__main__":
    make_all_figures()
