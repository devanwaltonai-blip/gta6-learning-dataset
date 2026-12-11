"""Regenerate all 6 publication figures in crisp monochrome style with plain-English labels,
explicit scales, clean spacing, and zero textbook jargon or dense statistical clutter.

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
from matplotlib.colors import LinearSegmentedColormap
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
FIG_DIR = ROOT / "figures"


def apply_monochrome_style(font_size: float = 10.0) -> None:
    mpl.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
            "font.size": font_size,
            "axes.titlesize": font_size + 1.5,
            "axes.titleweight": "bold",
            "axes.labelsize": font_size + 0.4,
            "axes.labelweight": "bold",
            "xtick.labelsize": font_size - 0.4,
            "ytick.labelsize": font_size - 0.4,
            "legend.fontsize": font_size - 0.8,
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
            "savefig.dpi": 300,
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
    apply_monochrome_style(font_size=10.0)
    arts = _read_csv(DATA_DIR / "artifacts.csv")
    cms = _read_csv(DATA_DIR / "comments.csv")
    summary = json.loads((DATA_DIR / "analysis_summary.json").read_text(encoding="utf-8"))

    study = [r for r in arts if r["in_study"] == "1"]
    study_by_id = {r["artifact_id"]: r for r in study}

    # =========================================================================
    # FIG 1: How Instructional Style Differs Across Four Platforms
    # =========================================================================
    dims = [
        ("worked_example_quality", 3.0, "Step-by-Step\nWalkthrough"),
        ("procedural_complexity", 3.0, "Fragile\nSteps"),
        ("causal_mechanism_depth", 3.0, "Explains\nWhy"),
        ("just_in_time_scaffolding", 3.0, "Error\nWarnings"),
        ("contrasting_cases", 1.0, "Compares\nCases"),
        ("undoing_misconceptions", 2.0, "Corrects\nMyths"),
        ("spatial_visual_structuring", 2.0, "Visual\nPointers"),
        ("community_norms_epistemic", 2.0, "Fact-Check\nNorms"),
        ("extrinsic_hype_vs_mastery", 3.0, "Clickbait\nHype"),
    ]
    plat_styles = [
        ("youtube", "YouTube (431)", "#1A1A1A", None),
        ("tiktok", "TikTok (243)", "#FFFFFF", "///"),
        ("reddit", "Reddit (196)", "#8C8C8C", None),
        ("x", "X / Twitter (52)", "#FFFFFF", None),
    ]
    fig, ax = plt.subplots(figsize=(10.2, 4.3))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.grid(True, linestyle=(0, (1.5, 2.5)), linewidth=0.75, color="#555555", zorder=0)
    ax.set_axisbelow(True)
    x = np.arange(len(dims))
    bw = 0.19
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
        ax.errorbar(
            x + off, means, yerr=[np.zeros(len(sems)), sems],
            fmt="none", ecolor="#000000", elinewidth=0.9, capsize=2.2, capthick=0.85, zorder=4,
        )

    ax.set_ylim(0, 1.0)
    ax.set_yticks([0.0, 0.25, 0.50, 0.75, 1.00])
    ax.set_yticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_ylabel("Average Score (% of Top Rating)", labelpad=8)
    ax.set_xticks(x)
    ax.set_xticklabels([d[2] for d in dims], fontsize=8.8)
    ax.tick_params(axis="x", length=0, pad=6)
    ax.set_xlim(-0.62, len(dims) - 0.38)
    ax.set_title("How Teaching Style Differs Across Four Platforms (922 Posts & Videos)", pad=10)
    leg = ax.legend(
        loc="upper right", bbox_to_anchor=(0.99, 0.98), ncol=2,
        frameon=True, facecolor="white", edgecolor="#000000", framealpha=1.0,
        fancybox=False, handlelength=1.4, columnspacing=1.1,
    )
    leg.get_frame().set_linewidth(0.85)
    _save(fig, "fig1_platform_styles")

    # =========================================================================
    # FIG 2: Many Steps, Few Explanations (Scatter + Paired Domain Bars)
    # =========================================================================
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.4), gridspec_kw={"width_ratios": [1.05, 1.0]})
    rng = np.random.default_rng(42)

    ax1.grid(True, linestyle="-", linewidth=0.5, color="#D8D8D8", zorder=0)
    ax1.set_axisbelow(True)
    ax1.axhline(1.5, color="#444444", linestyle=":", linewidth=1.0, zorder=1)
    ax1.axvline(1.5, color="#444444", linestyle=":", linewidth=1.0, zorder=1)

    groups_sc = [
        ("Video Tutorials (YouTube & TikTok)", lambda r: r["platform"] in ("youtube", "tiktok"), "o", "#1A1A1A", "#000000", 16, 0.45),
        ("Text Threads (Reddit & X)", lambda r: r["platform"] in ("reddit", "x"), "o", "#FFFFFF", "#000000", 20, 0.85),
    ]
    for lbl, fn, mk, fc, ec, sz, al in groups_sc:
        sub = [r for r in study if fn(r)]
        xs = np.array([_f(r, "procedural_complexity") or 0.0 for r in sub]) + rng.normal(0, 0.05, size=len(sub))
        ys = np.array([_f(r, "causal_mechanism_depth") or 0.0 for r in sub]) + rng.normal(0, 0.05, size=len(sub))
        ax1.scatter(xs, ys, s=sz, marker=mk, facecolors=fc, edgecolors=ec, linewidths=0.7, alpha=al, label=lbl, zorder=3)

    ax1.text(
        2.94, 2.75, "Explains WHY It Works\n(0% of complex glitches)",
        ha="right", va="top", fontsize=8.4, fontweight="bold",
        bbox=dict(boxstyle="square,pad=0.35", facecolor="white", edgecolor="#000000", linewidth=0.7), zorder=5,
    )
    ax1.text(
        2.94, 1.36, "Steps Only — Breaks When Patched\n(94% of complex glitches)",
        ha="right", va="top", fontsize=8.4,
        bbox=dict(boxstyle="square,pad=0.35", facecolor="white", edgecolor="#000000", linewidth=0.7), zorder=5,
    )
    ax1.set_xlim(0, 3.05)
    ax1.set_ylim(0, 3.05)
    ax1.set_xticks([0, 1, 2, 3])
    ax1.set_yticks([0, 1, 2, 3])
    ax1.set_xlabel("How Many Fragile Steps? (0 = Simple, 3 = 5+ Step Chain)")
    ax1.set_ylabel("Explains Why It Works? (0 = Steps Only, 3 = Game Logic)")
    ax1.set_title("A. Every Post Plotted by Steps vs. Explanation", pad=8)
    leg1 = ax1.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#000000", framealpha=1.0, fancybox=False, fontsize=8.0)
    leg1.get_frame().set_linewidth(0.8)

    dom_order = [
        ("unregisterable_vehicles", "Unregisterable\nVehicles (144)"),
        ("money_duplication", "Money\nDuplication (266)"),
        ("combat_movement_oob", "God Mode &\nWall Breaches (116)"),
        ("vehicle_registration_mechanics", "Car Registration\nRules (143)"),
        ("other_game_mechanic", "Other Mechanics &\nDeep Dives (253)"),
    ]
    ax2.spines["top"].set_visible(False)
    ax2.spines["right"].set_visible(False)
    ax2.xaxis.grid(True, linestyle=(0, (1.5, 2.5)), linewidth=0.75, color="#555555", zorder=0)
    ax2.set_axisbelow(True)
    y_pos = np.arange(len(dom_order))
    bh = 0.34
    comp_m = [float(np.mean([_f(r, "procedural_complexity") or 0.0 for r in study if r["glitch_domain"] == k])) for k, _ in dom_order]
    caus_m = [float(np.mean([_f(r, "causal_mechanism_depth") or 0.0 for r in study if r["glitch_domain"] == k])) for k, _ in dom_order]
    ax2.barh(y_pos + bh / 2, comp_m, height=bh, facecolor="white", edgecolor="#000000", linewidth=1.0, hatch="///", label="How Many Fragile Steps (0–3)", zorder=3)
    ax2.barh(y_pos - bh / 2, caus_m, height=bh, facecolor="#1A1A1A", edgecolor="#000000", linewidth=1.0, label="Explains Why It Works (0–3)", zorder=3)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([lbl for _, lbl in dom_order], fontsize=8.8)
    ax2.invert_yaxis()
    ax2.set_xlim(0, 3.0)
    ax2.set_xticks([0, 1, 2, 3])
    ax2.set_xlabel("Average Rating (0 to 3 Scale)")
    ax2.set_title("B. The Explanation Gap Across Topics", pad=8)
    leg2 = ax2.legend(loc="lower right", frameon=True, facecolor="white", edgecolor="#000000", framealpha=1.0, fancybox=False, fontsize=8.2)
    leg2.get_frame().set_linewidth(0.8)
    fig.tight_layout(w_pad=2.2)
    _save(fig, "fig2_efficiency_vs_innovation")

    # =========================================================================
    # FIG 3: What Players Talk About in Comments (15,956 Coded Comments)
    # =========================================================================
    resp_order = [
        ("replication_success", "Says It Worked", "#1A1A1A", None),
        ("peer_teaching_scaffolding", "Helps Another Player", "#595959", None),
        ("troubleshooting_failure", "Stuck / Asking for Help", "#FFFFFF", "///"),
        ("patch_or_edge_case_audit", "Checks If Patched", "#A6A6A6", None),
        ("causal_theorizing_or_transfer", "Explains Why / New Ideas", "#D9D9D9", None),
        ("social_appreciation_or_hype", "Thanks / Hype / Chat", "#FFFFFF", None),
    ]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.4, 4.3), sharey=True)
    for ax in (ax1, ax2):
        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.yaxis.grid(True, linestyle=(0, (1.5, 2.5)), linewidth=0.7, color="#555555", zorder=0)
        ax.set_axisbelow(True)

    plats_c = [("reddit", "Reddit\n(2,101)"), ("youtube", "YouTube\n(9,363)"), ("tiktok", "TikTok\n(3,945)"), ("x", "X / Twitter\n(547)")]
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
    ax1.set_ylabel("Share of Community Comments (%)")
    ax1.set_title("A. Comment Types by Platform", pad=8)

    doms_c = [
        ("unregisterable_vehicles", "Blocked\nVehicles\n(2,778)"),
        ("vehicle_registration_mechanics", "Car Reg.\nRules\n(2,101)"),
        ("money_duplication", "Money\nGlitches\n(5,307)"),
        ("combat_movement_oob", "God Mode\n/ OOB\n(890)"),
        ("other_game_mechanic", "Other /\nDeep Dives\n(4,880)"),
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
    ax2.set_title("B. Comment Types by Glitch Topic", pad=8)
    leg = ax2.legend(
        bbox_to_anchor=(1.03, 1.0), loc="upper left", frameon=True,
        facecolor="white", edgecolor="#000000", framealpha=1.0, fancybox=False, fontsize=8.5,
    )
    leg.get_frame().set_linewidth(0.85)
    fig.tight_layout()
    _save(fig, "fig3_learner_discourse")

    # =========================================================================
    # FIG 4: How Tutorial Style Connects to Reader Reactions
    # =========================================================================
    assoc = summary.get("pedagogy_to_discourse_spearman_n_ge_5", {}).get("all_associations", [])
    n_art_corr = summary.get("pedagogy_to_discourse_spearman_n_ge_5", {}).get("n_artifacts_with_ge5_comments", 0)
    preds = [
        ("worked_example_quality", "Step-by-Step Walkthrough"),
        ("procedural_complexity", "Fragile Multi-Step Glitch"),
        ("causal_mechanism_depth", "Explains Why It Works"),
        ("just_in_time_scaffolding", "Error Warnings Included"),
        ("contrasting_cases", "Compares What Works vs. Fails"),
        ("undoing_misconceptions", "Corrects Common Myths"),
        ("community_norms_epistemic", "Fact-Checking & Patch Notes"),
        ("extrinsic_hype_vs_mastery", "Clickbait / Hype Framing"),
    ]
    outs = [
        ("rate_success", "Says It\nWorked"),
        ("rate_troubleshoot", "Stuck /\nAsking"),
        ("rate_peer_teach", "Peer\nHelp"),
        ("mean_empirical_test", "Tested\nIt"),
        ("mean_debunk", "Calls Out\nVideo"),
        ("mean_self_explain", "Explains\nWhy"),
        ("mean_transfer", "Tries New\nVariant"),
        ("rate_frustrated", "Feels\nFrustrated"),
    ]
    lookup = {(a["predictor"], a["outcome"]): (a["spearman_rho"], a["p_value"]) for a in assoc}
    mat = np.zeros((len(preds), len(outs)))
    ann = [["" for _ in outs] for _ in preds]
    bold_flags = [[False for _ in outs] for _ in preds]
    for i, (pk, _) in enumerate(preds):
        for j, (ok, _) in enumerate(outs):
            rho, pval = lookup.get((pk, ok), (0.0, 1.0))
            mat[i, j] = rho
            ann[i][j] = f"{rho:+.2f}"
            bold_flags[i][j] = pval < 0.01

    muted_cmap = LinearSegmentedColormap.from_list("muted_editorial", ["#9e6b63", "#e6d6d3", "#ffffff", "#d5e0ea", "#3e5c76"])
    fig, ax = plt.subplots(figsize=(9.6, 4.9))
    im = ax.imshow(mat, cmap=muted_cmap, vmin=-0.42, vmax=0.42, aspect="auto")
    ax.set_xticks(np.arange(len(outs)))
    ax.set_xticklabels([lbl for _, lbl in outs], fontsize=8.6)
    ax.set_yticks(np.arange(len(preds)))
    ax.set_yticklabels([lbl for _, lbl in preds], fontsize=8.8)
    ax.tick_params(length=0)
    ax.set_xticks(np.arange(-0.5, len(outs), 1), minor=True)
    ax.set_yticks(np.arange(-0.5, len(preds), 1), minor=True)
    ax.grid(which="minor", color="#D0D0D0", linestyle="-", linewidth=0.6)
    ax.tick_params(which="minor", bottom=False, left=False)
    for i in range(len(preds)):
        for j in range(len(outs)):
            txt_c = "white" if abs(mat[i, j]) > 0.28 else "#111111"
            ax.text(j, i, ann[i][j], ha="center", va="center", color=txt_c, fontsize=8.4, fontweight="bold" if bold_flags[i][j] else "normal")
    cbar = fig.colorbar(im, ax=ax, shrink=0.84, ticks=[-0.4, -0.2, 0, 0.2, 0.4])
    cbar.set_label("Link Strength (− = Fewer, + = More)", fontsize=9.0, fontweight="bold")
    ax.set_title(f"How Tutorial Style Connects to Reader Reactions ({n_art_corr} Posts with 5+ Comments; Bold = Strongest Links)", fontsize=10.0, pad=10)
    fig.tight_layout()
    _save(fig, "fig4_pedagogy_to_outcomes")

    # =========================================================================
    # FIG 5: What Changes After a Game Patch (145 Matched YouTube Videos)
    # =========================================================================
    tn = summary["youtube_top_vs_newest_patch_decay"]
    items5 = [
        ("Reports It's\nPatched", tn["response_types"]["patch_or_edge_case_audit"]),
        ("Calls Out\nVideo", tn["binary_metrics"]["challenges_or_debunks_claim"]),
        ("Feels\nFrustrated", tn["efficacy"]["frustrated_stuck"]),
        ("Says It\nWorked", tn["efficacy"]["mastery_confident"]),
        ("Peers\nHelping", tn["response_types"]["peer_teaching_scaffolding"]),
        ("Tested It\nThemselves", tn["binary_metrics"]["reports_empirical_test"]),
    ]
    fig, ax = plt.subplots(figsize=(9.2, 4.1))
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    ax.yaxis.grid(True, linestyle=(0, (1.5, 2.5)), linewidth=0.75, color="#555555", zorder=0)
    ax.set_axisbelow(True)
    x5 = np.arange(len(items5))
    w5 = 0.34
    top_v = [it[1]["top_pct"] for it in items5]
    new_v = [it[1]["newest_pct"] for it in items5]
    ax.bar(x5 - w5 / 2, top_v, width=w5, facecolor="white", edgecolor="#000000", linewidth=1.05, hatch="///", label=f"Early Top Comments ({tn['n_top_comments']:,})", zorder=3)
    ax.bar(x5 + w5 / 2, new_v, width=w5, facecolor="#1A1A1A", edgecolor="#000000", linewidth=1.05, label=f"Recent Post-Patch Comments ({tn['n_newest_comments']:,})", zorder=3)
    ax.set_ylim(0, 40)
    ax.set_yticks([0, 10, 20, 30, 40])
    ax.set_yticklabels(["0%", "10%", "20%", "30%", "40%"])
    ax.set_ylabel("Share of Top-Level Comments (%)")
    ax.set_xticks(x5)
    ax.set_xticklabels([it[0] for it in items5], fontsize=8.8)
    ax.tick_params(axis="x", length=0, pad=6)
    ax.set_xlim(-0.62, len(items5) - 0.38)
    ax.set_title(f"What Changes After a Patch on the Same {tn['n_dual_stream_videos']} YouTube Videos", pad=10)
    leg5 = ax.legend(loc="upper right", frameon=True, facecolor="white", edgecolor="#000000", framealpha=1.0, fancybox=False)
    leg5.get_frame().set_linewidth(0.85)
    _save(fig, "fig5_top_vs_newest_patch_decay")

    # =========================================================================
    # FIG 6: Hidden Peer Help in Replies + How Players Respond to Each Other
    # =========================================================================
    dl = summary["depth0_vs_depth1_peer_tutoring_lift"]
    dy = summary["peer_tutoring_dyad_transitions"]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.4, 4.3), gridspec_kw={"width_ratios": [0.95, 1.15]})

    ax1.spines["top"].set_visible(False)
    ax1.spines["right"].set_visible(False)
    ax1.yaxis.grid(True, linestyle=(0, (1.5, 2.5)), linewidth=0.75, color="#555555", zorder=0)
    ax1.set_axisbelow(True)
    p_dl = [("tiktok", "TikTok\n(3,945 comments)"), ("youtube", "YouTube\n(9,363 comments)"), ("reddit", "Reddit\n(2,101 comments)")]
    x6 = np.arange(len(p_dl))
    w6 = 0.32
    d0 = [dl[k]["peer_teaching_d0_pct"] for k, _ in p_dl]
    d1 = [dl[k]["peer_teaching_d1_pct"] for k, _ in p_dl]
    ax1.bar(x6 - w6 / 2, d0, width=w6, facecolor="white", edgecolor="#000000", linewidth=1.05, hatch="///", label="Top-Level Comments", zorder=3)
    ax1.bar(x6 + w6 / 2, d1, width=w6, facecolor="#1A1A1A", edgecolor="#000000", linewidth=1.05, label="Replies to Another Comment", zorder=3)
    ax1.text(0, max(d0[0], d1[0]) + 1.1, "2.5× more help", ha="center", va="bottom", fontsize=8.6, fontweight="bold")
    ax1.set_ylim(0, 30)
    ax1.set_yticks([0, 10, 20, 30])
    ax1.set_yticklabels(["0%", "10%", "20%", "30%"])
    ax1.set_ylabel("Comments Offering Peer Help (%)")
    ax1.set_xticks(x6)
    ax1.set_xticklabels([lbl for _, lbl in p_dl], fontsize=8.6)
    ax1.tick_params(axis="x", length=0, pad=6)
    ax1.set_xlim(-0.58, 2.58)
    ax1.set_title("A. Peer Help in Main Comments vs. Replies", pad=8)
    leg6 = ax1.legend(loc="upper left", frameon=True, facecolor="white", edgecolor="#000000", framealpha=1.0, fancybox=False, fontsize=8.2)
    leg6.get_frame().set_linewidth(0.85)

    p_ord = [
        ("troubleshooting_failure", "Stuck / Question (934)"),
        ("peer_teaching_scaffolding", "Peer Help (521)"),
        ("patch_or_edge_case_audit", "Patch Check (551)"),
        ("replication_success", "Says It Worked (110)"),
        ("causal_theorizing_or_transfer", "Why / New Idea (230)"),
    ]
    c_ord = [
        ("peer_teaching_scaffolding", "Peer\nHelp"),
        ("troubleshooting_failure", "Follow-Up\nQuestion"),
        ("patch_or_edge_case_audit", "Patch\nCheck"),
        ("replication_success", "Says It\nWorked"),
        ("social_appreciation_or_hype", "Thanks /\nChat"),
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
            ax2.text(j, i, f"{val:.0f}%", ha="center", va="center", color="white" if val > 24 else "#111111", fontsize=8.6, fontweight="bold" if val >= 20 else "normal")
    cbar2 = fig.colorbar(im2, ax=ax2, shrink=0.85, ticks=[0, 15, 30, 45])
    cbar2.set_label("Share of Direct Replies (%)", fontsize=8.8, fontweight="bold")
    ax2.set_xlabel("How the Next Player Replied", fontsize=9.2)
    ax2.set_title(f"B. How Players Reply to Each Other ({dy['n_linked_dyads']:,} Pairs)", pad=8)
    fig.tight_layout(w_pad=2.0)
    _save(fig, "fig6_depth_symmetry_and_dyads")
    print("Regenerated all 6 clean plain-English monochrome figures (PNG + PDF)!")


if __name__ == "__main__":
    make_all_figures()
