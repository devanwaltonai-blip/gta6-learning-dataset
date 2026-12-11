"""v3.0 Publication-Hardened Export, IRR, Statistical Analysis, Audit-Sheet Generator & 6 Figures.

Enhancements over v2.0:
  - Exact ISO dates & patch-era mapping (GTA 6 Launch Nov 19, Patch 1.003.000 Nov 30, Patch 1.003.001 Dec 8)
  - Engagement rates (like_rate, comment_rate) across YouTube, TikTok, and X
  - Cross-post deduplication (`duplicate_group_id`, `is_primary_copy`) & `script_clone_cluster_id` (Jaccard >= 0.25)
  - Anonymized reply-tree edges (`parent_comment_key`) & `is_op_reply` across Reddit, YouTube, TikTok, and X
  - Depth-0-controlled platform comparison + Depth-0 vs. Depth-1 peer-tutoring lift across platforms
  - Multi-turn peer-tutoring dyad transition matrix (parent -> direct reply)
  - Technical/speedrun benchmark stress test of the Efficiency-vs-Innovation gap
  - Per-provider calibration diagnostics in reliability.json
  - Blind human-validation audit sheets exported locally to raw/human_audit_{artifacts,comments}.csv
  - 6 publication-grade figures (PNG + PDF)
"""

from __future__ import annotations

import csv
import datetime as dt
import json
import math
import re
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from pipeline.db import get_conn
from pipeline.rubric import ARTIFACT_QUESTIONS, COMMENT_QUESTIONS, RUBRIC_VERSION

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = PROJECT_ROOT / "raw"
FIG_DIR = PROJECT_ROOT / "figures"
PROVIDERS = ["gemini", "openai", "typesafe"]
PLATFORMS_ORDER = ["youtube", "reddit", "tiktok", "x"]

LAUNCH_DT = dt.datetime(2026, 11, 19, 0, 0, 0, tzinfo=dt.timezone.utc)
PATCH_1003_000_DT = dt.datetime(2026, 11, 30, 0, 0, 0, tzinfo=dt.timezone.utc)
PATCH_1003_001_DT = dt.datetime(2026, 12, 8, 0, 0, 0, tzinfo=dt.timezone.utc)

STOPWORDS = {
    "the", "and", "for", "that", "this", "with", "you", "your", "are", "have", "from", "they", "will",
    "just", "can", "all", "not", "but", "what", "how", "get", "gta", "gtavi", "gta6", "six", "video",
    "guys", "here", "going", "like", "then", "into", "out", "when", "one", "want", "make", "sure",
    "there", "their", "about", "right", "now", "back", "over", "some", "more", "very", "really", "actually",
}


def _rankdata(arr: np.ndarray) -> np.ndarray:
    n = len(arr)
    order = np.argsort(arr, kind="mergesort")
    ranks = np.empty(n, dtype=float)
    s = arr[order]
    i = 0
    while i < n:
        j = i
        while j + 1 < n and s[j + 1] == s[i]:
            j += 1
        avg_rank = 0.5 * (i + j) + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg_rank
        i = j + 1
    return ranks


def _student_t_two_sided_p(t_abs: float, df: int) -> float:
    if t_abs <= 0:
        return 1.0
    if df > 120:
        return float(math.erfc(t_abs / math.sqrt(2.0)))
    c = math.exp(math.lgamma(0.5 * (df + 1)) - math.lgamma(0.5 * df)) / math.sqrt(df * math.pi)
    steps = 400
    h = t_abs / steps
    acc = 0.0
    for i in range(steps + 1):
        u = i * h
        f = c * (1.0 + (u * u) / df) ** (-0.5 * (df + 1))
        w = 1.0 if (i == 0 or i == steps) else (4.0 if i % 2 == 1 else 2.0)
        acc += w * f
    return max(0.0, min(1.0, 1.0 - 2.0 * acc * h / 3.0))


def _spearmanr(x: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    n = len(x)
    if n < 5:
        return 0.0, 1.0
    rx, ry = _rankdata(x), _rankdata(y)
    if np.std(rx) <= 1e-12 or np.std(ry) <= 1e-12:
        return 0.0, 1.0
    rho = max(-0.999999, min(0.999999, float(np.corrcoef(rx, ry)[0, 1])))
    t_val = abs(rho) * math.sqrt((n - 2) / max(1e-12, 1.0 - rho * rho))
    return rho, _student_t_two_sided_p(t_val, n - 2)


def _chi2_sf(x: float, df: int) -> float:
    if x <= 0:
        return 1.0
    if df == 1:
        return float(math.erfc(math.sqrt(x / 2.0)))
    if df == 2:
        return float(math.exp(-0.5 * x))
    if df == 3:
        return float(min(1.0, math.erfc(math.sqrt(x / 2.0)) + math.sqrt(2.0 * x / math.pi) * math.exp(-0.5 * x)))
    z = ((x / df) ** (1.0 / 3.0) - (1.0 - 2.0 / (9.0 * df))) / math.sqrt(2.0 / (9.0 * df))
    return float(0.5 * math.erfc(z / math.sqrt(2.0)))


def _kruskal_wallis(groups: list[np.ndarray]) -> tuple[float, float]:
    k = len(groups)
    all_vals = np.concatenate(groups)
    n = len(all_vals)
    if n < 6 or k < 2:
        return 0.0, 1.0
    ranks = _rankdata(all_vals)
    _, counts = np.unique(all_vals, return_counts=True)
    tie_corr = 1.0 - float(np.sum(counts ** 3 - counts)) / float(n ** 3 - n) if n > 1 else 1.0
    idx, ss = 0, 0.0
    for g in groups:
        m = len(g)
        r_sum = float(np.sum(ranks[idx : idx + m]))
        ss += (r_sum * r_sum) / m
        idx += m
    h = (12.0 / (n * (n + 1))) * ss - 3.0 * (n + 1)
    if tie_corr > 1e-12:
        h /= tie_corr
    h = max(0.0, h)
    return float(h), _chi2_sf(h, k - 1)


def _two_prop_ztest(k1: int, n1: int, k2: int, n2: int) -> tuple[float, float]:
    if n1 == 0 or n2 == 0:
        return 0.0, 1.0
    p1, p2 = k1 / n1, k2 / n2
    p_pool = (k1 + k2) / (n1 + n2)
    se = math.sqrt(max(1e-12, p_pool * (1.0 - p_pool) * (1.0 / n1 + 1.0 / n2)))
    z = (p1 - p2) / se
    return z, float(math.erfc(abs(z) / math.sqrt(2.0)))


def _welch_t_test(a: np.ndarray, b: np.ndarray) -> tuple[float, float]:
    if len(a) < 3 or len(b) < 3:
        return 0.0, 1.0
    va, vb = float(np.var(a, ddof=1)), float(np.var(b, ddof=1))
    se = math.sqrt(max(1e-12, va / len(a) + vb / len(b)))
    t_val = (float(np.mean(a)) - float(np.mean(b))) / se
    num = (va / len(a) + vb / len(b)) ** 2
    den = ((va / len(a)) ** 2) / (len(a) - 1) + ((vb / len(b)) ** 2) / (len(b) - 1)
    df = max(2, int(round(num / max(1e-12, den))))
    return t_val, _student_t_two_sided_p(abs(t_val), df)


def _krippendorff_alpha_interval(matrix: np.ndarray) -> float | None:
    if matrix.size == 0:
        return None
    num_do, den_do = 0.0, 0.0
    all_vals: list[float] = []
    for row in matrix:
        vals = row[~np.isnan(row)]
        m = len(vals)
        if m < 2:
            continue
        all_vals.extend(vals.tolist())
        diffs = vals[:, None] - vals[None, :]
        num_do += float(np.sum(diffs ** 2)) / (m - 1)
        den_do += m
    if den_do == 0 or len(all_vals) < 4:
        return None
    do = num_do / den_do
    de = 2.0 * float(np.var(np.array(all_vals, dtype=float), ddof=1))
    if de <= 1e-12:
        return 1.0 if do <= 1e-12 else 0.0
    return float(1.0 - (do / de))


def _krippendorff_alpha_nominal(rows_labels: list[list[str | None]]) -> float | None:
    num_do, total_n = 0.0, 0
    counts: Counter[str] = Counter()
    for row in rows_labels:
        vals = [v for v in row if v is not None and v != ""]
        m = len(vals)
        if m < 2:
            continue
        counts.update(vals)
        total_n += m
        c_row = Counter(vals)
        agree_pairs = sum(k * (k - 1) for k in c_row.values())
        num_do += (m * (m - 1) - agree_pairs) / (m - 1)
    if total_n < 4:
        return None
    do = num_do / total_n
    total_pairs = total_n * (total_n - 1)
    agree_exp = sum(k * (k - 1) for k in counts.values())
    de = (total_pairs - agree_exp) / total_pairs if total_pairs > 0 else 0.0
    if de <= 1e-12:
        return 1.0 if do <= 1e-12 else 0.0
    return float(1.0 - (do / de))


def _compute_panel_reliability(
    by_item: dict[str, dict[str, dict[str, Any]]],
    questions: list[dict[str, Any]],
) -> dict[str, Any]:
    panel_ids = [iid for iid, pmap in by_item.items() if len(pmap) >= 2]
    panel3_ids = [iid for iid, pmap in by_item.items() if all(p in pmap for p in PROVIDERS)]
    dims: dict[str, Any] = {}
    for q in questions:
        qname, qkind = q["name"], q["kind"]
        if qkind in ("binary", "score"):
            mat = np.full((len(panel_ids), len(PROVIDERS)), np.nan, dtype=float)
            for i, iid in enumerate(panel_ids):
                for j, p in enumerate(PROVIDERS):
                    ans = by_item[iid].get(p, {}).get(qname)
                    if ans and ans.get("value") is not None:
                        mat[i, j] = float(ans["value"])
            alpha = _krippendorff_alpha_interval(mat)
            pair_r: dict[str, float | None] = {}
            prov_means: dict[str, float | None] = {}
            for j, p in enumerate(PROVIDERS):
                col = mat[:, j][~np.isnan(mat[:, j])]
                prov_means[p] = round(float(np.mean(col)), 4) if len(col) else None
            for i1 in range(len(PROVIDERS)):
                for i2 in range(i1 + 1, len(PROVIDERS)):
                    p1, p2 = PROVIDERS[i1], PROVIDERS[i2]
                    mask = ~np.isnan(mat[:, i1]) & ~np.isnan(mat[:, i2])
                    if np.sum(mask) >= 5 and np.std(mat[mask, i1]) > 1e-9 and np.std(mat[mask, i2]) > 1e-9:
                        r_val = float(np.corrcoef(mat[mask, i1], mat[mask, i2])[0, 1])
                    else:
                        r_val = None
                    pair_r[f"{p1}_vs_{p2}"] = round(r_val, 4) if r_val is not None else None
            valid_rs = [v for v in pair_r.values() if v is not None]
            dims[qname] = {
                "kind": qkind,
                "learning_constructs": q.get("learning_constructs", []),
                "n_panel": len(panel_ids),
                "n_tri_model": len(panel3_ids),
                "krippendorff_alpha": round(alpha, 4) if alpha is not None else None,
                "mean_pairwise_r": round(float(np.mean(valid_rs)), 4) if valid_rs else None,
                "pairwise_r": pair_r,
                "provider_means": prov_means,
            }
        else:
            rows_labels = [
                [by_item[iid].get(p, {}).get(qname, {}).get("value") for p in PROVIDERS]
                for iid in panel_ids
            ]
            alpha = _krippendorff_alpha_nominal(rows_labels)
            pair_exact: dict[str, float | None] = {}
            for i1 in range(len(PROVIDERS)):
                for i2 in range(i1 + 1, len(PROVIDERS)):
                    p1, p2 = PROVIDERS[i1], PROVIDERS[i2]
                    matches = [r[i1] == r[i2] for r in rows_labels if r[i1] and r[i2]]
                    pair_exact[f"{p1}_vs_{p2}"] = round(sum(matches) / len(matches), 4) if matches else None
            exact3 = [r[0] == r[1] == r[2] for r in rows_labels if r[0] and r[1] and r[2]]
            valid_ex = [v for v in pair_exact.values() if v is not None]
            dims[qname] = {
                "kind": qkind,
                "learning_constructs": q.get("learning_constructs", []),
                "n_panel": len(panel_ids),
                "n_tri_model": len(panel3_ids),
                "krippendorff_alpha": round(alpha, 4) if alpha is not None else None,
                "mean_pairwise_exact": round(float(np.mean(valid_ex)), 4) if valid_ex else None,
                "exact_agree_3": round(sum(exact3) / len(exact3), 4) if exact3 else None,
                "pairwise_exact": pair_exact,
            }
    return {"n_panel_ge2": len(panel_ids), "n_tri_model": len(panel3_ids), "dimensions": dims}


def _aggregate_item_answers(
    pmap: dict[str, dict[str, Any]],
    questions: list[dict[str, Any]],
    include_providers: bool = True,
) -> dict[str, Any]:
    out: dict[str, Any] = {"models_present": len(pmap)}
    uncertainties: list[float] = []
    for q in questions:
        qname, qkind = q["name"], q["kind"]
        if qkind in ("binary", "score"):
            vals: list[float] = []
            for p in PROVIDERS:
                v = pmap.get(p, {}).get(qname, {}).get("value")
                if v is not None:
                    fv = float(v)
                    vals.append(fv)
                    if include_providers:
                        out[f"{qname}_{p}"] = round(fv, 4)
                elif include_providers:
                    out[f"{qname}_{p}"] = ""
            if vals:
                mean_v = float(np.mean(vals))
                sd_v = float(np.std(vals, ddof=0)) if len(vals) > 1 else 0.0
                out[qname] = round(mean_v, 4)
                if include_providers:
                    out[f"{qname}_sd"] = round(sd_v, 4)
                scale = 1.0 if qkind == "binary" else float(len(q["levels"]) - 1)
                if len(vals) > 1 and scale > 0:
                    uncertainties.append(sd_v / scale)
            else:
                out[qname] = ""
                if include_providers:
                    out[f"{qname}_sd"] = ""
        else:
            prob_sums: defaultdict[str, float] = defaultdict(float)
            n_with_probs = 0
            top_choices: list[str] = []
            for p in PROVIDERS:
                ans = pmap.get(p, {}).get(qname)
                if ans:
                    ch = ans.get("value")
                    if ch:
                        top_choices.append(ch)
                    if include_providers:
                        out[f"{qname}_{p}"] = ch or ""
                    probs = ans.get("probabilities") or {}
                    if probs:
                        n_with_probs += 1
                        for k, pv in probs.items():
                            prob_sums[k] += float(pv)
                elif include_providers:
                    out[f"{qname}_{p}"] = ""
            if prob_sums and n_with_probs > 0:
                avg_probs = {k: v / n_with_probs for k, v in prob_sums.items()}
                best_k, best_p = max(avg_probs.items(), key=lambda kv: kv[1])
                out[qname] = best_k
                out[f"{qname}_prob"] = round(best_p, 4)
                if include_providers:
                    out[f"{qname}_agree3"] = 1 if (len(top_choices) == 3 and len(set(top_choices)) == 1) else (0 if len(top_choices) == 3 else "")
                uncertainties.append(1.0 - best_p)
            elif top_choices:
                out[qname] = Counter(top_choices).most_common(1)[0][0]
                out[f"{qname}_prob"] = ""
                if include_providers:
                    out[f"{qname}_agree3"] = 1 if (len(top_choices) == 3 and len(set(top_choices)) == 1) else ""
            else:
                out[qname] = ""
                out[f"{qname}_prob"] = ""
                if include_providers:
                    out[f"{qname}_agree3"] = ""
    out["mean_uncertainty"] = round(float(np.mean(uncertainties)), 4) if uncertainties else ""
    return out


def _parse_iso_dt(s: str | None) -> dt.datetime | None:
    if not s or "T" not in str(s):
        return None
    try:
        return dt.datetime.fromisoformat(str(s).replace("Z", "+00:00")).astimezone(dt.timezone.utc)
    except Exception:
        return None


def _patch_era_and_days(posted_at: str | None) -> tuple[Any, str]:
    d = _parse_iso_dt(posted_at)
    if d is None:
        return "", ""
    days = round((d - LAUNCH_DT).total_seconds() / 86400.0, 2)
    if d < LAUNCH_DT:
        era = "pre_launch"
    elif d < PATCH_1003_000_DT:
        era = "launch_1_002"
    elif d < PATCH_1003_001_DT:
        era = "patch_1_003_000"
    else:
        era = "patch_1_003_001"
    return days, era


def _structural_text_features(title: str | None, body: str | None, transcript: str | None, duration_sec: float | None) -> dict[str, Any]:
    primary_text = " ".join(x for x in [title or "", body or "", transcript or ""] if x).strip()
    words = re.findall(r"[A-Za-z0-9']+", primary_text)
    wc = len(words)
    tr_words = re.findall(r"[A-Za-z0-9']+", transcript or "")
    tr_wc = len(tr_words)
    wps = round(tr_wc / duration_sec, 2) if (tr_wc > 0 and duration_sec and duration_sec > 1) else ""
    lower = primary_text.lower()
    mentions_patch = 1 if re.search(r"\b(patch|patched|hotfix|update|1\.0\.\d|1\.003|3\.0\d|after patch)\b", lower) else 0
    mentions_chapter_or_req = 1 if re.search(r"\b(chapter\s*[1-6]|ch\.?\s*[1-6]|randy|keyless cloner|pay\s*'?n'?\s*spray|moses|mission)\b", lower) else 0
    mentions_step_markers = len(re.findall(r"\b(step\s*\d|first|second|third|next|then|finally|make sure)\b", lower))
    you_count = len(re.findall(r"\b(you|your|you're|yourself)\b", lower))
    you_ratio = round(100.0 * you_count / wc, 2) if wc > 0 else ""
    return {
        "total_word_count": wc,
        "transcript_word_count": tr_wc if tr_wc > 0 else "",
        "words_per_sec": wps,
        "mentions_patch_kw": mentions_patch,
        "mentions_prereq_kw": mentions_chapter_or_req,
        "procedural_cue_count": mentions_step_markers,
        "you_ratio_per_100w": you_ratio,
    }


def _compute_duplicates_and_clones(raw_artifacts: list[Any]) -> tuple[dict[str, str], dict[str, int], dict[str, str]]:
    """Compute exact/near-duplicate cross-post groups & Jaccard >= 0.25 script-clone clusters."""
    # 1. Exact/normalized title duplicates (> 24 chars)
    by_norm_title: defaultdict[str, list[Any]] = defaultdict(list)
    for r in raw_artifacts:
        t = re.sub(r"[^a-z0-9]+", " ", (r["title"] or "").lower()).strip()
        if len(t) >= 24:
            by_norm_title[t].append(r)

    dup_group: dict[str, str] = {}
    is_primary: dict[str, int] = {r["artifact_id"]: 1 for r in raw_artifacts}
    g_idx = 0
    for t, grp in by_norm_title.items():
        if len(grp) > 1:
            g_idx += 1
            gid = f"dup_{g_idx:03d}"
            # Highest views/score is primary copy
            grp_sorted = sorted(grp, key=lambda x: (x["views"] or x["likes_or_score"] or 0, x["comments_count"] or 0), reverse=True)
            for idx_item, r in enumerate(grp_sorted):
                dup_group[r["artifact_id"]] = gid
                is_primary[r["artifact_id"]] = 1 if idx_item == 0 else 0

    # 2. Script-clone clusters (Jaccard >= 0.28 on filtered tokens of spoken transcripts / long bodies >= 45 words)
    token_sets: dict[str, set[str]] = {}
    for r in raw_artifacts:
        txt = (r["transcript_text"] or r["body_text"] or "").lower()
        toks = {w for w in re.findall(r"[a-z]{3,}", txt) if w not in STOPWORDS}
        if len(toks) >= 25:
            token_sets[r["artifact_id"]] = toks

    ids = list(token_sets.keys())
    parent = {i: i for i in ids}

    def _find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def _union(a: str, b: str) -> None:
        ra, rb = _find(a), _find(b)
        if ra != rb:
            parent[rb] = ra

    # Inverted index to speed up Jaccard candidate pairs
    inv: defaultdict[str, list[str]] = defaultdict(list)
    for aid, tset in token_sets.items():
        for w in tset:
            inv[w].append(aid)

    cand_counts: Counter[tuple[str, str]] = Counter()
    for w, lst in inv.items():
        if len(lst) > 120:
            continue
        for i in range(len(lst)):
            for j in range(i + 1, len(lst)):
                a, b = (lst[i], lst[j]) if lst[i] < lst[j] else (lst[j], lst[i])
                cand_counts[(a, b)] += 1

    for (a, b), inter in cand_counts.items():
        if inter < 12:
            continue
        union_sz = len(token_sets[a]) + len(token_sets[b]) - inter
        if union_sz > 0 and (inter / union_sz) >= 0.28:
            _union(a, b)

    clusters: defaultdict[str, list[str]] = defaultdict(list)
    for aid in ids:
        clusters[_find(aid)].append(aid)

    clone_cluster: dict[str, str] = {}
    c_idx = 0
    for root, members in sorted(clusters.items(), key=lambda kv: len(kv[1]), reverse=True):
        if len(members) >= 2:
            c_idx += 1
            cid = f"cl_{c_idx:03d}"
            for m in members:
                clone_cluster[m] = cid

    return dup_group, is_primary, clone_cluster


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        return
    fieldnames = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)


def _export_human_audit_sheets(conn, art_rows: list[dict[str, Any]], cm_rows: list[dict[str, Any]], cm_id_to_key: dict[str, str]) -> None:
    """Export blind stratified human-validation sheets locally into raw/ (gitignored)."""
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    raw_arts = {r["artifact_id"]: r for r in conn.execute("SELECT artifact_id, title, body_text, transcript_text FROM artifacts")}
    raw_cms = {r["comment_id"]: r for r in conn.execute("SELECT comment_id, text FROM comments")}
    key_to_cid = {v: k for k, v in cm_id_to_key.items()}

    # 100 stratified artifacts: 40 highest-uncertainty/borderline + 60 stratified across platforms & domains
    coded = [r for r in art_rows if r["coded"] == 1]
    borderline = sorted(
        coded,
        key=lambda r: (
            0 if (0.35 <= float(r["is_informal_learning"] or 0) <= 0.72) else 1,
            -float(r["mean_uncertainty"] or 0),
        ),
    )[:40]
    picked_ids = {r["artifact_id"] for r in borderline}
    picked = list(borderline)
    for p in PLATFORMS_ORDER:
        sub = [r for r in coded if r["platform"] == p and r["artifact_id"] not in picked_ids and r["in_study"] == 1]
        k = 18 if p != "x" else 6
        step = max(1, len(sub) // max(1, k))
        for r in sub[::step][:k]:
            picked.append(r)
            picked_ids.add(r["artifact_id"])
    picked = picked[:100]

    art_sheet = []
    for r in picked:
        raw = raw_arts.get(r["artifact_id"])
        rec = {
            "artifact_id": r["artifact_id"],
            "platform": r["platform"],
            "url": r["url"],
            "title": (raw["title"] or "")[:240] if raw else "",
            "body_excerpt": (raw["body_text"] or "")[:1200] if raw else "",
            "transcript_excerpt": (raw["transcript_text"] or "")[:2500] if raw else "",
        }
        for q in ARTIFACT_QUESTIONS:
            rec[f"human_{q['name']}"] = ""
        art_sheet.append(rec)
    _write_csv(RAW_DIR / "human_audit_artifacts.csv", art_sheet)

    # 150 stratified comments across platforms & reply depths
    cm_picked: list[dict[str, Any]] = []
    cm_seen: set[str] = set()
    for p in PLATFORMS_ORDER:
        sub = [c for c in cm_rows if c["platform"] == p]
        if not sub:
            continue
        k = 42 if p != "x" else 24
        step = max(1, len(sub) // max(1, k))
        for c in sub[::step][:k]:
            if c["comment_key"] not in cm_seen:
                cm_picked.append(c)
                cm_seen.add(c["comment_key"])
    cm_picked = cm_picked[:150]

    cm_sheet = []
    for c in cm_picked:
        cid = key_to_cid.get(c["comment_key"])
        raw_c = raw_cms.get(cid) if cid else None
        raw_a = raw_arts.get(c["artifact_id"])
        rec = {
            "comment_key": c["comment_key"],
            "artifact_id": c["artifact_id"],
            "platform": c["platform"],
            "reply_depth": c["reply_depth"],
            "comment_stream": c["comment_stream"],
            "parent_title": (raw_a["title"] or "")[:200] if raw_a else "",
            "comment_text": (raw_c["text"] or "")[:1200] if raw_c else "",
        }
        for q in COMMENT_QUESTIONS:
            rec[f"human_{q['name']}"] = ""
        cm_sheet.append(rec)
    _write_csv(RAW_DIR / "human_audit_comments.csv", cm_sheet)


def export_tables_and_reliability(conn) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    art_codes: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    for r in conn.execute(
        "SELECT artifact_id, provider, answers_json FROM decision_artifact_codes WHERE rubric_version = ?",
        (RUBRIC_VERSION,),
    ):
        art_codes[r["artifact_id"]][r["provider"]] = json.loads(r["answers_json"])

    cm_codes: dict[str, dict[str, dict[str, Any]]] = defaultdict(dict)
    for r in conn.execute(
        "SELECT comment_id, provider, answers_json FROM decision_comment_codes WHERE rubric_version = ?",
        (RUBRIC_VERSION,),
    ):
        cm_codes[r["comment_id"]][r["provider"]] = json.loads(r["answers_json"])

    cm_counts = dict(conn.execute("SELECT artifact_id, COUNT(*) FROM comments GROUP BY artifact_id").fetchall())
    raw_artifacts = conn.execute("SELECT * FROM artifacts ORDER BY platform, artifact_id").fetchall()
    dup_group, is_primary, clone_cluster = _compute_duplicates_and_clones(raw_artifacts)

    art_rows: list[dict[str, Any]] = []
    for r in raw_artifacts:
        aid = r["artifact_id"]
        pmap = art_codes.get(aid, {})
        coded = 1 if len(pmap) > 0 else 0
        agg = _aggregate_item_answers(pmap, ARTIFACT_QUESTIONS, include_providers=True) if coded else {}
        is_learn = float(agg["is_informal_learning"]) if coded and agg.get("is_informal_learning") != "" else 0.0
        # Exclude generic recurring weekly megathreads from primary study
        is_megathread = 1 if "weekly questions thread" in (r["title"] or "").lower() else 0
        in_study = 1 if (coded == 1 and is_learn >= 0.60 and not is_megathread) else 0
        feats = _structural_text_features(r["title"], r["body_text"], r["transcript_text"], r["duration_sec"])
        days_since, patch_era = _patch_era_and_days(r["posted_at"])

        views = r["views"]
        likes = r["likes_or_score"]
        cm_plat = r["comments_count"]
        like_rate = round(100.0 * likes / views, 3) if (views and views > 0 and likes is not None) else ""
        comment_rate = round(100.0 * cm_plat / views, 3) if (views and views > 0 and cm_plat is not None) else ""

        row_dict: dict[str, Any] = {
            "artifact_id": aid,
            "platform": r["platform"],
            "url": r["url"] or "",
            "creator_or_community": r["community"] if r["platform"] == "reddit" else (r["creator_handle"] or ""),
            "posted_at": r["posted_at"] or "",
            "days_since_launch": days_since,
            "patch_era": patch_era,
            "query_group": r["query_group"] or "",
            "duration_sec": round(float(r["duration_sec"]), 1) if r["duration_sec"] is not None else "",
            "views": views if views is not None else "",
            "likes_or_score": likes if likes is not None else "",
            "comments_count_platform": cm_plat if cm_plat is not None else "",
            "comments_collected": cm_counts.get(aid, 0),
            "like_rate": like_rate,
            "comment_rate": comment_rate,
            "shares": r["shares"] if r["shares"] is not None else "",
            "saves": r["saves"] if r["saves"] is not None else "",
            "upvote_ratio": r["upvote_ratio"] if r["upvote_ratio"] is not None else "",
            "transcript_status": r["transcript_status"] or "",
            "transcript_language": r["transcript_language"] or "",
            **feats,
            "duplicate_group_id": dup_group.get(aid, ""),
            "is_primary_copy": is_primary.get(aid, 1),
            "script_clone_cluster_id": clone_cluster.get(aid, ""),
            "coded": coded,
            "in_study": in_study,
            "models_present": agg.get("models_present", 0),
        }
        for q in ARTIFACT_QUESTIONS:
            qn = q["name"]
            if q["kind"] in ("binary", "score"):
                row_dict[qn] = agg.get(qn, "")
                row_dict[f"{qn}_sd"] = agg.get(f"{qn}_sd", "")
                for p in PROVIDERS:
                    row_dict[f"{qn}_{p}"] = agg.get(f"{qn}_{p}", "")
            else:
                row_dict[qn] = agg.get(qn, "")
                row_dict[f"{qn}_prob"] = agg.get(f"{qn}_prob", "")
                row_dict[f"{qn}_agree3"] = agg.get(f"{qn}_agree3", "")
                for p in PROVIDERS:
                    row_dict[f"{qn}_{p}"] = agg.get(f"{qn}_{p}", "")
        row_dict["mean_uncertainty"] = agg.get("mean_uncertainty", "")
        art_rows.append(row_dict)

    _write_csv(DATA_DIR / "artifacts.csv", art_rows)

    study_ids = {r["artifact_id"] for r in art_rows if r["in_study"] == 1}
    raw_cm_rows = conn.execute(
        "SELECT comment_id, artifact_id, platform, parent_comment_id, reply_depth, "
        "COALESCE(comment_stream, 'top') AS comment_stream, COALESCE(is_op_reply, 0) AS is_op_reply, "
        "likes_or_score, reply_count, posted_at, text "
        "FROM comments ORDER BY platform, artifact_id, reply_depth, comment_id"
    ).fetchall()

    # Two-pass mapping so parent_comment_key resolves cleanly to anonymized release-local keys
    included_cms = [r for r in raw_cm_rows if r["artifact_id"] in study_ids and r["comment_id"] in cm_codes]
    cm_id_to_key = {r["comment_id"]: f"c_{i:05d}" for i, r in enumerate(included_cms, 1)}

    cm_rows: list[dict[str, Any]] = []
    for r in included_cms:
        cid = r["comment_id"]
        ckey = cm_id_to_key[cid]
        pkey = cm_id_to_key.get(r["parent_comment_id"], "") if r["parent_comment_id"] else ""
        agg = _aggregate_item_answers(cm_codes[cid], COMMENT_QUESTIONS, include_providers=False)
        words = re.findall(r"[A-Za-z0-9']+", r["text"] or "")
        row_dict = {
            "comment_key": ckey,
            "parent_comment_key": pkey,
            "artifact_id": r["artifact_id"],
            "platform": r["platform"],
            "comment_stream": r["comment_stream"],
            "reply_depth": int(r["reply_depth"] or 0),
            "is_op_reply": int(r["is_op_reply"] or 0),
            "likes_or_score": int(r["likes_or_score"] or 0),
            "reply_count": int(r["reply_count"] or 0),
            "word_count": len(words),
            "models_present": agg["models_present"],
        }
        for q in COMMENT_QUESTIONS:
            qn = q["name"]
            row_dict[qn] = agg.get(qn, "")
            if q["kind"] == "choice":
                row_dict[f"{qn}_prob"] = agg.get(f"{qn}_prob", "")
        cm_rows.append(row_dict)

    _write_csv(DATA_DIR / "comments.csv", cm_rows)

    reliability = {
        "rubric_version": RUBRIC_VERSION,
        "models": {"gemini": "gemini-decision-1", "openai": "gpt-6-luna", "typesafe": "jev-latest"},
        "artifacts": _compute_panel_reliability(art_codes, ARTIFACT_QUESTIONS),
        "comments": _compute_panel_reliability(cm_codes, COMMENT_QUESTIONS),
    }
    (DATA_DIR / "reliability.json").write_text(json.dumps(reliability, indent=2), encoding="utf-8")

    _export_human_audit_sheets(conn, art_rows, cm_rows, cm_id_to_key)
    return art_rows, cm_rows, reliability


def _fval(row: dict[str, Any], key: str) -> float | None:
    v = row.get(key)
    return None if (v is None or v == "") else float(v)


def run_statistical_analysis(art_rows: list[dict[str, Any]], cm_rows: list[dict[str, Any]]) -> dict[str, Any]:
    study = [r for r in art_rows if r["in_study"] == 1]
    study_by_id = {r["artifact_id"]: r for r in study}
    num_art_cols = [q["name"] for q in ARTIFACT_QUESTIONS if q["kind"] in ("binary", "score")]
    num_cm_cols = [q["name"] for q in COMMENT_QUESTIONS if q["kind"] in ("binary", "score")]
    present_plats = [p for p in PLATFORMS_ORDER if any(r["platform"] == p for r in study)]

    summary: dict[str, Any] = {
        "corpus_counts": {
            "artifacts_collected": len(art_rows),
            "artifacts_coded": sum(1 for r in art_rows if r["coded"] == 1),
            "artifacts_in_study": len(study),
            "artifacts_primary_unique_in_study": sum(1 for r in study if r["is_primary_copy"] == 1),
            "artifacts_with_iso_date_in_study": sum(1 for r in study if r["patch_era"] != ""),
            "script_clone_clusters_found": len({r["script_clone_cluster_id"] for r in art_rows if r["script_clone_cluster_id"]}),
            "artifacts_by_platform_collected": dict(Counter(r["platform"] for r in art_rows)),
            "artifacts_by_platform_study": dict(Counter(r["platform"] for r in study)),
            "artifacts_by_domain_study": dict(Counter(r["glitch_domain"] for r in study)),
            "artifacts_by_role_study": dict(Counter(r["artifact_role"] for r in study)),
            "artifacts_by_patch_era_study": dict(Counter(r["patch_era"] for r in study if r["patch_era"])),
            "comments_in_release": len(cm_rows),
            "comments_by_platform": dict(Counter(c["platform"] for c in cm_rows)),
            "comments_by_stream": dict(Counter(c["comment_stream"] for c in cm_rows)),
            "comments_by_depth": dict(Counter(f"{c['platform']}_d{c['reply_depth']}" for c in cm_rows)),
            "linked_parent_child_edges": sum(1 for c in cm_rows if c["parent_comment_key"]),
            "op_replies_in_release": sum(1 for c in cm_rows if c["is_op_reply"] == 1),
            "unique_artifacts_with_comments": len({c["artifact_id"] for c in cm_rows}),
            "comments_tri_model_panel": sum(1 for c in cm_rows if c["models_present"] == 3),
        }
    }

    # 1. Platform comparison + Kruskal-Wallis
    plat_stats: dict[str, Any] = {}
    kw_tests: dict[str, Any] = {}
    for col in num_art_cols:
        plat_stats[col] = {}
        groups = []
        for p in present_plats:
            vals = np.array([v for r in study if r["platform"] == p and (v := _fval(r, col)) is not None], dtype=float)
            if len(vals) > 0:
                plat_stats[col][p] = {
                    "n": int(len(vals)),
                    "mean": round(float(np.mean(vals)), 4),
                    "sd": round(float(np.std(vals, ddof=1)) if len(vals) > 1 else 0.0, 4),
                    "median": round(float(np.median(vals)), 4),
                }
                groups.append(vals)
        if len(groups) >= 2 and all(len(g) >= 3 for g in groups):
            h_stat, p_val = _kruskal_wallis(groups)
            kw_tests[col] = {"H": round(h_stat, 3), "df": len(groups) - 1, "p": float(f"{p_val:.4g}")}
    summary["platform_learning_profiles"] = plat_stats
    summary["platform_kruskal_wallis"] = kw_tests

    # 2. Glitch domain profiles
    dom_stats: dict[str, Any] = {}
    dom_cols = [
        "worked_example_quality", "procedural_complexity", "causal_mechanism_depth",
        "contrasting_cases", "just_in_time_scaffolding", "undoing_misconceptions",
        "extrinsic_hype_vs_mastery", "community_norms_epistemic", "adaptive_transfer_prompt", "self_efficacy_framing",
    ]
    for dom in sorted({r["glitch_domain"] for r in study}):
        grp = [r for r in study if r["glitch_domain"] == dom]
        dom_stats[dom] = {"n": len(grp)}
        for col in dom_cols:
            vals = [v for r in grp if (v := _fval(r, col)) is not None]
            dom_stats[dom][col] = round(float(np.mean(vals)), 4) if vals else None
    summary["domain_learning_profiles"] = dom_stats

    # 3. Efficiency vs. Innovation gap + Technical Benchmark Stress Test
    pc_all = [v for r in study if (v := _fval(r, "procedural_complexity")) is not None]
    cm_all = [v for r in study if (v := _fval(r, "causal_mechanism_depth")) is not None]
    we_all = [v for r in study if (v := _fval(r, "worked_example_quality")) is not None]
    high_comp = [r for r in study if (_fval(r, "procedural_complexity") or 0.0) >= 1.5]
    tech_bench = [r for r in study if r["query_group"] in ("technical_benchmark", "deep_mechanism")]
    non_tech = [r for r in study if r["query_group"] not in ("technical_benchmark", "deep_mechanism")]
    t_tb, p_tb = _welch_t_test(
        np.array([_fval(r, "causal_mechanism_depth") or 0.0 for r in tech_bench]),
        np.array([_fval(r, "causal_mechanism_depth") or 0.0 for r in non_tech]),
    )
    summary["efficiency_innovation_gap"] = {
        "overall_mean_procedural_complexity": round(float(np.mean(pc_all)), 4) if pc_all else 0.0,
        "overall_mean_causal_mechanism_depth": round(float(np.mean(cm_all)), 4) if cm_all else 0.0,
        "overall_mean_worked_example_quality": round(float(np.mean(we_all)), 4) if we_all else 0.0,
        "n_high_complexity_artifacts": len(high_comp),
        "pct_high_complexity_artifacts": round(100.0 * len(high_comp) / len(study), 2) if study else 0.0,
        "pct_high_complexity_with_low_causal_lt1": (
            round(100.0 * sum(1 for r in high_comp if (_fval(r, "causal_mechanism_depth") or 0.0) < 1.0) / len(high_comp), 2) if high_comp else 0.0
        ),
        "pct_high_complexity_with_deep_causal_ge2": (
            round(100.0 * sum(1 for r in high_comp if (_fval(r, "causal_mechanism_depth") or 0.0) >= 2.0) / len(high_comp), 2) if high_comp else 0.0
        ),
        "technical_benchmark_stress_test": {
            "n_technical_benchmark": len(tech_bench),
            "technical_mean_causal_depth": round(float(np.mean([_fval(r, "causal_mechanism_depth") or 0.0 for r in tech_bench])), 4) if tech_bench else None,
            "mainstream_mean_causal_depth": round(float(np.mean([_fval(r, "causal_mechanism_depth") or 0.0 for r in non_tech])), 4) if non_tech else None,
            "pct_technical_ge2_causal": round(100.0 * sum(1 for r in tech_bench if (_fval(r, "causal_mechanism_depth") or 0.0) >= 2.0) / len(tech_bench), 2) if tech_bench else 0.0,
            "welch_t": round(t_tb, 3),
            "p": float(f"{p_tb:.4g}"),
        },
    }

    # 4. Patch-era comparison (exact ISO upload dates!)
    era_stats: dict[str, Any] = {}
    for era in ("launch_1_002", "patch_1_003_000", "patch_1_003_001"):
        sub = [r for r in study if r["patch_era"] == era]
        if sub:
            era_stats[era] = {
                "n": len(sub),
                "mean_procedural_complexity": round(float(np.mean([_fval(r, "procedural_complexity") or 0.0 for r in sub])), 3),
                "mean_causal_depth": round(float(np.mean([_fval(r, "causal_mechanism_depth") or 0.0 for r in sub])), 3),
                "mean_jit_scaffolding": round(float(np.mean([_fval(r, "just_in_time_scaffolding") or 0.0 for r in sub])), 3),
                "mean_epistemic_norms": round(float(np.mean([_fval(r, "community_norms_epistemic") or 0.0 for r in sub])), 3),
                "pct_mentions_patch_kw": round(100.0 * float(np.mean([int(r["mentions_patch_kw"]) for r in sub])), 1),
            }
    summary["patch_era_artifact_profiles"] = era_stats

    # 5. r/gtaglitches vs Other Reddit
    rd_study = [r for r in study if r["platform"] == "reddit"]
    gtagl = [r for r in rd_study if (r["creator_or_community"] or "").lower() == "r/gtaglitches"]
    other_rd = [r for r in rd_study if (r["creator_or_community"] or "").lower() != "r/gtaglitches"]
    if len(gtagl) >= 3 and len(other_rd) >= 5:
        cop_cmp: dict[str, Any] = {"n_gtaglitches": len(gtagl), "n_other_reddit": len(other_rd), "dimensions": {}}
        for col in [
            "worked_example_quality", "procedural_complexity", "causal_mechanism_depth",
            "just_in_time_scaffolding", "community_norms_epistemic", "undoing_misconceptions",
            "contrasting_cases", "extrinsic_hype_vs_mastery",
        ]:
            a = np.array([_fval(r, col) for r in gtagl if _fval(r, col) is not None], dtype=float)
            b = np.array([_fval(r, col) for r in other_rd if _fval(r, col) is not None], dtype=float)
            t_v, p_v = _welch_t_test(a, b)
            cop_cmp["dimensions"][col] = {
                "gtaglitches_mean": round(float(np.mean(a)), 4),
                "other_reddit_mean": round(float(np.mean(b)), 4),
                "welch_t": round(t_v, 3),
                "p": float(f"{p_v:.4g}"),
            }
        summary["gtaglitches_community_of_practice"] = cop_cmp

    # 6. Comment discourse + Depth-0 controlled + Depth-0 vs Depth-1 lift + Multi-turn Dyad Transitions + Top vs Newest
    if cm_rows:
        def _prop_dist(items: list[dict[str, Any]], key: str) -> dict[str, float]:
            c = Counter(it[key] for it in items)
            tot = len(items)
            return {k: round(v / tot, 4) for k, v in c.most_common()} if tot else {}

        summary["comment_response_type_overall"] = _prop_dist(cm_rows, "learner_response_type")
        summary["comment_response_type_by_platform_all"] = {
            p: _prop_dist([c for c in cm_rows if c["platform"] == p], "learner_response_type")
            for p in PLATFORMS_ORDER
            if any(c["platform"] == p for c in cm_rows)
        }
        # Depth-0 ONLY controlled platform comparison (eliminates Reddit nested-reply confound!)
        summary["comment_response_type_by_platform_depth0_only"] = {
            p: {
                "n": len(sub := [c for c in cm_rows if c["platform"] == p and c["reply_depth"] == 0]),
                "dist": _prop_dist(sub, "learner_response_type"),
                "mean_corrective_fb": round(float(np.mean([_fval(c, "provides_corrective_feedback") or 0.0 for c in sub])), 4) if sub else None,
            }
            for p in ("reddit", "youtube", "tiktok")
            if any(c["platform"] == p and c["reply_depth"] == 0 for c in cm_rows)
        }
        # Depth-0 vs Depth>=1 Peer-Tutoring Lift by platform!
        depth_lift: dict[str, Any] = {}
        for p in ("reddit", "youtube", "tiktok"):
            d0 = [c for c in cm_rows if c["platform"] == p and c["reply_depth"] == 0]
            d1 = [c for c in cm_rows if c["platform"] == p and c["reply_depth"] >= 1]
            if len(d0) >= 20 and len(d1) >= 20:
                k0_pt = sum(1 for c in d0 if c["learner_response_type"] == "peer_teaching_scaffolding")
                k1_pt = sum(1 for c in d1 if c["learner_response_type"] == "peer_teaching_scaffolding")
                z_pt, p_pt = _two_prop_ztest(k1_pt, len(d1), k0_pt, len(d0))
                fb0 = np.array([_fval(c, "provides_corrective_feedback") or 0.0 for c in d0])
                fb1 = np.array([_fval(c, "provides_corrective_feedback") or 0.0 for c in d1])
                t_fb, p_fb = _welch_t_test(fb1, fb0)
                depth_lift[p] = {
                    "n_depth0": len(d0),
                    "n_depth1plus": len(d1),
                    "peer_teaching_d0_pct": round(100.0 * k0_pt / len(d0), 2),
                    "peer_teaching_d1_pct": round(100.0 * k1_pt / len(d1), 2),
                    "peer_teaching_z": round(z_pt, 3),
                    "peer_teaching_p": float(f"{p_pt:.4g}"),
                    "corrective_fb_d0_pct": round(100.0 * float(np.mean(fb0)), 2),
                    "corrective_fb_d1_pct": round(100.0 * float(np.mean(fb1)), 2),
                    "corrective_fb_t": round(t_fb, 3),
                    "corrective_fb_p": float(f"{p_fb:.4g}"),
                    "op_reply_d1_pct": round(100.0 * sum(1 for c in d1 if c["is_op_reply"] == 1) / len(d1), 2),
                }
        summary["depth0_vs_depth1_peer_tutoring_lift"] = depth_lift

        # Multi-turn Peer-Tutoring Dyad Transition Matrix (parent_comment_key -> child)
        cm_by_key = {c["comment_key"]: c for c in cm_rows}
        dyads = [(cm_by_key[c["parent_comment_key"]], c) for c in cm_rows if c["parent_comment_key"] in cm_by_key]
        if dyads:
            trans: dict[str, dict[str, Any]] = {}
            for ptype in sorted({par["learner_response_type"] for par, _ in dyads}):
                sub = [ch for par, ch in dyads if par["learner_response_type"] == ptype]
                trans[ptype] = {
                    "n_replies": len(sub),
                    "child_dist": _prop_dist(sub, "learner_response_type"),
                    "child_corrective_fb_pct": round(100.0 * float(np.mean([_fval(ch, "provides_corrective_feedback") or 0.0 for ch in sub])), 2),
                    "child_op_reply_pct": round(100.0 * sum(1 for ch in sub if ch["is_op_reply"] == 1) / len(sub), 2),
                }
            summary["peer_tutoring_dyad_transitions"] = {
                "n_linked_dyads": len(dyads),
                "dyads_by_platform": dict(Counter(ch["platform"] for _, ch in dyads)),
                "by_parent_type": trans,
            }

        summary["comment_response_type_by_domain"] = {
            d: _prop_dist([c for c in cm_rows if study_by_id[c["artifact_id"]]["glitch_domain"] == d], "learner_response_type")
            for d in sorted({study_by_id[c["artifact_id"]]["glitch_domain"] for c in cm_rows})
        }
        summary["comment_binary_means_by_platform"] = {
            p: {
                col: round(float(np.mean([_fval(c, col) for c in cm_rows if c["platform"] == p and _fval(c, col) is not None])), 4)
                for col in num_cm_cols
            }
            for p in PLATFORMS_ORDER
            if any(c["platform"] == p for c in cm_rows)
        }
        summary["comment_binary_means_by_domain"] = {
            d: {
                col: round(
                    float(np.mean([_fval(c, col) for c in cm_rows if study_by_id[c["artifact_id"]]["glitch_domain"] == d and _fval(c, col) is not None])),
                    4,
                )
                for col in num_cm_cols
            }
            for d in sorted({study_by_id[c["artifact_id"]]["glitch_domain"] for c in cm_rows})
        }

        # YouTube Top vs. Newest Temporal Comparison (restricted to top-level depth=0 streams on matched dual-stream videos!)
        yt_top_by_v = defaultdict(list)
        yt_new_by_v = defaultdict(list)
        for c in cm_rows:
            if c["platform"] == "youtube" and c["reply_depth"] == 0:
                if c["comment_stream"] == "top":
                    yt_top_by_v[c["artifact_id"]].append(c)
                elif c["comment_stream"] == "newest":
                    yt_new_by_v[c["artifact_id"]].append(c)
        dual_vids = sorted(set(yt_top_by_v.keys()) & set(yt_new_by_v.keys()))
        if dual_vids:
            top_c = [c for vid in dual_vids for c in yt_top_by_v[vid]]
            new_c = [c for vid in dual_vids for c in yt_new_by_v[vid]]
            tn_out: dict[str, Any] = {
                "n_dual_stream_videos": len(dual_vids),
                "n_top_comments": len(top_c),
                "n_newest_comments": len(new_c),
                "response_types": {},
                "binary_metrics": {},
                "efficacy": {},
            }
            for rt in [
                "troubleshooting_failure", "patch_or_edge_case_audit", "replication_success",
                "peer_teaching_scaffolding", "causal_theorizing_or_transfer", "social_appreciation_or_hype",
            ]:
                k1 = sum(1 for c in top_c if c["learner_response_type"] == rt)
                k2 = sum(1 for c in new_c if c["learner_response_type"] == rt)
                z, pv = _two_prop_ztest(k2, len(new_c), k1, len(top_c))
                tn_out["response_types"][rt] = {
                    "top_pct": round(100.0 * k1 / len(top_c), 2),
                    "newest_pct": round(100.0 * k2 / len(new_c), 2),
                    "diff_pp": round(100.0 * (k2 / len(new_c) - k1 / len(top_c)), 2),
                    "z": round(z, 3),
                    "p": float(f"{pv:.4g}"),
                }
            for col in num_cm_cols:
                a = np.array([_fval(c, col) for c in new_c if _fval(c, col) is not None], dtype=float)
                b = np.array([_fval(c, col) for c in top_c if _fval(c, col) is not None], dtype=float)
                tv, pv = _welch_t_test(a, b)
                tn_out["binary_metrics"][col] = {
                    "top_pct": round(100.0 * float(np.mean(b)), 2),
                    "newest_pct": round(100.0 * float(np.mean(a)), 2),
                    "diff_pp": round(100.0 * (float(np.mean(a)) - float(np.mean(b))), 2),
                    "welch_t": round(tv, 3),
                    "p": float(f"{pv:.4g}"),
                }
            for ef in ["mastery_confident", "persisting_engaged", "frustrated_stuck", "neutral_or_na"]:
                k1 = sum(1 for c in top_c if c["self_efficacy_valence"] == ef)
                k2 = sum(1 for c in new_c if c["self_efficacy_valence"] == ef)
                z, pv = _two_prop_ztest(k2, len(new_c), k1, len(top_c))
                tn_out["efficacy"][ef] = {
                    "top_pct": round(100.0 * k1 / len(top_c), 2),
                    "newest_pct": round(100.0 * k2 / len(new_c), 2),
                    "diff_pp": round(100.0 * (k2 / len(new_c) - k1 / len(top_c)), 2),
                    "z": round(z, 3),
                    "p": float(f"{pv:.4g}"),
                }
            summary["youtube_top_vs_newest_patch_decay"] = tn_out

        # Artifact-level pedagogy -> aggregated community response correlations (n >= 5 comments)
        cm_by_art: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for c in cm_rows:
            cm_by_art[c["artifact_id"]].append(c)

        agg_rows: list[dict[str, Any]] = []
        for aid, clist in cm_by_art.items():
            if len(clist) < 5 or aid not in study_by_id:
                continue
            art = study_by_id[aid]
            agg_rows.append(
                {
                    **art,
                    "n_cm": len(clist),
                    "rate_success": float(np.mean([c["learner_response_type"] == "replication_success" for c in clist])),
                    "rate_troubleshoot": float(np.mean([c["learner_response_type"] == "troubleshooting_failure" for c in clist])),
                    "rate_peer_teach": float(np.mean([c["learner_response_type"] == "peer_teaching_scaffolding" for c in clist])),
                    "rate_audit": float(np.mean([c["learner_response_type"] == "patch_or_edge_case_audit" for c in clist])),
                    "rate_causal_transfer": float(np.mean([c["learner_response_type"] == "causal_theorizing_or_transfer" for c in clist])),
                    "mean_corrective_fb": float(np.mean([_fval(c, "provides_corrective_feedback") or 0.0 for c in clist])),
                    "mean_empirical_test": float(np.mean([_fval(c, "reports_empirical_test") or 0.0 for c in clist])),
                    "mean_patch_mention": float(np.mean([_fval(c, "mentions_patch_or_version") or 0.0 for c in clist])),
                    "mean_debunk": float(np.mean([_fval(c, "challenges_or_debunks_claim") or 0.0 for c in clist])),
                    "mean_self_explain": float(np.mean([_fval(c, "shows_self_explanation_or_mechanism") or 0.0 for c in clist])),
                    "mean_transfer": float(np.mean([_fval(c, "shows_transfer_or_innovation") or 0.0 for c in clist])),
                    "rate_mastery": float(np.mean([c["self_efficacy_valence"] == "mastery_confident" for c in clist])),
                    "rate_frustrated": float(np.mean([c["self_efficacy_valence"] == "frustrated_stuck" for c in clist])),
                }
            )

        predictors = [
            "worked_example_quality", "procedural_complexity", "causal_mechanism_depth",
            "contrasting_cases", "just_in_time_scaffolding", "undoing_misconceptions",
            "extrinsic_hype_vs_mastery", "community_norms_epistemic", "adaptive_transfer_prompt",
        ]
        outcomes = [
            "rate_success", "rate_troubleshoot", "rate_peer_teach", "rate_audit",
            "rate_causal_transfer", "mean_corrective_fb", "mean_empirical_test",
            "mean_debunk", "mean_self_explain", "mean_transfer", "rate_mastery", "rate_frustrated",
        ]
        corr_records: list[dict[str, Any]] = []
        if len(agg_rows) >= 10:
            for pred in predictors:
                for outc in outcomes:
                    pairs = [(_fval(r, pred), _fval(r, outc)) for r in agg_rows]
                    pairs = [(a, b) for a, b in pairs if a is not None and b is not None]
                    if len(pairs) >= 10:
                        xa = np.array([p[0] for p in pairs], dtype=float)
                        ya = np.array([p[1] for p in pairs], dtype=float)
                        rho, pval = _spearmanr(xa, ya)
                        corr_records.append(
                            {
                                "predictor": pred,
                                "outcome": outc,
                                "n_artifacts": len(pairs),
                                "spearman_rho": round(rho, 4),
                                "p_value": float(f"{pval:.4g}"),
                            }
                        )
        corr_records.sort(key=lambda x: abs(x["spearman_rho"]), reverse=True)
        summary["pedagogy_to_discourse_spearman_n_ge_5"] = {
            "n_artifacts_with_ge5_comments": len(agg_rows),
            "top_associations": corr_records[:25],
            "all_associations": corr_records,
        }

    (DATA_DIR / "analysis_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def make_figures(art_rows: list[dict[str, Any]], cm_rows: list[dict[str, Any]], summary: dict[str, Any]) -> None:
    FIG_DIR.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.25,
            "grid.linestyle": "--",
            "figure.dpi": 180,
        }
    )

    study = [r for r in art_rows if r["in_study"] == 1]
    study_by_id = {r["artifact_id"]: r for r in study}
    plat_colors = {"youtube": "#D62728", "reddit": "#FF6B00", "tiktok": "#1F77B4", "x": "#2F3542"}
    plat_labels = {"youtube": "YouTube", "reddit": "Reddit", "tiktok": "TikTok", "x": "X / Twitter"}
    present_plats = [p for p in PLATFORMS_ORDER if sum(1 for r in study if r["platform"] == p) >= 5]

    # --- FIG 1: Cross-Platform learning-science Learning-Mechanics Profile ---
    dims_fig1 = [
        ("worked_example_quality", 3.0, "Worked Example\n(Ch. W / O)"),
        ("procedural_complexity", 3.0, "Procedural\nComplexity (D / H)"),
        ("causal_mechanism_depth", 3.0, "Causal Mechanism\n(Ch. S / E / K)"),
        ("just_in_time_scaffolding", 3.0, "Just-in-Time\nScaffolding (J / F)"),
        ("contrasting_cases", 1.0, "Contrasting\nCases (Ch. C)"),
        ("undoing_misconceptions", 2.0, "Undoing\nMisconceptions (U)"),
        ("spatial_visual_structuring", 2.0, "Spatial / Visual\nStructure (Ch. V)"),
        ("community_norms_epistemic", 2.0, "Epistemic\nNorms (Ch. N / P)"),
        ("extrinsic_hype_vs_mastery", 3.0, "Extrinsic Hype\n/ Clickbait (R / X)"),
    ]
    fig, ax = plt.subplots(figsize=(12.4, 5.5))
    x = np.arange(len(dims_fig1))
    n_p = len(present_plats)
    width = 0.80 / max(1, n_p)
    offsets = (np.arange(n_p) - (n_p - 1) / 2.0) * width
    for off, p in zip(offsets, present_plats):
        sub = [r for r in study if r["platform"] == p]
        means, sems = [], []
        for d, scale, _ in dims_fig1:
            arr = np.array([_fval(r, d) for r in sub if _fval(r, d) is not None], dtype=float)
            means.append(float(np.mean(arr)) / scale)
            sems.append((float(np.std(arr, ddof=1)) / math.sqrt(len(arr)) / scale) if len(arr) > 1 else 0.0)
        ax.bar(
            x + off, means, width=width * 0.92, yerr=sems, capsize=2.0,
            color=plat_colors[p], alpha=0.88, label=f"{plat_labels[p]} (n={len(sub)})",
        )
    ax.set_xticks(x)
    ax.set_xticklabels([lbl for _, _, lbl in dims_fig1], fontsize=8.6)
    ax.set_ylabel("Normalized Mean Score (0 = Absent, 1 = Scale Max)", fontsize=10)
    ax.set_ylim(0, 1.04)
    ax.set_title("GTA 6 Informal Learning Mechanics Across 4 Platforms (informal learning principles", fontsize=12, fontweight="bold", pad=12)
    ax.legend(frameon=False, ncol=n_p, loc="upper right")
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig1_platform_styles.png", dpi=220)
    fig.savefig(FIG_DIR / "fig1_platform_styles.pdf")
    plt.close(fig)

    # --- FIG 2: Efficiency vs. Innovation Gap ---
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.0, 5.0))
    rng = np.random.default_rng(42)
    for p in present_plats:
        sub = [r for r in study if r["platform"] == p]
        xs = np.array([_fval(r, "procedural_complexity") or 0.0 for r in sub]) + rng.normal(0, 0.055, size=len(sub))
        ys = np.array([_fval(r, "causal_mechanism_depth") or 0.0 for r in sub]) + rng.normal(0, 0.055, size=len(sub))
        ax1.scatter(xs, ys, alpha=0.50, s=20, color=plat_colors[p], label=f"{plat_labels[p]} (n={len(sub)})", edgecolors="white", linewidth=0.25)
    ax1.axhline(1.5, color="#555", linestyle=":", linewidth=1)
    ax1.axvline(1.5, color="#555", linestyle=":", linewidth=1)
    ax1.text(
        2.96, 1.24, "Blind 'Symbol Pushing'\n(High Complexity, Low Why)",
        ha="right", va="center", fontsize=8.4, color="#8B0000", style="italic",
        bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#D8A0A0", alpha=0.9),
    )
    ax1.text(
        2.96, 2.74, "Adaptive Expertise\n(High Complexity + Mental Model)",
        ha="right", va="center", fontsize=8.4, color="#006400", style="italic",
        bbox=dict(boxstyle="round,pad=0.25", facecolor="white", edgecolor="#A0C8A0", alpha=0.9),
    )
    ax1.set_xlim(-0.2, 3.15)
    ax1.set_ylim(-0.2, 3.15)
    ax1.set_xlabel("Procedural Complexity of Glitch / Task (0–3)", fontsize=10)
    ax1.set_ylabel("Causal Mechanism Depth / 'Why It Works' (0–3)", fontsize=10)
    ax1.set_title("A. Efficiency vs. Innovation Gap (learning-science Ch. K & W)", fontsize=11, fontweight="bold")
    ax1.legend(frameon=True, facecolor="white", edgecolor="#DDD", loc="upper left", fontsize=8.3)

    dom_order = [
        ("unregisterable_vehicles", "Unregisterable\nVehicles"),
        ("vehicle_registration_mechanics", "Vehicle Reg.\nMechanics"),
        ("money_duplication", "Money / Bag\nDuplication"),
        ("combat_movement_oob", "God Mode /\nOOB / Combat"),
        ("other_game_mechanic", "Other Game\nMechanics"),
    ]
    dom_order = [(k, lbl) for k, lbl in dom_order if sum(1 for r in study if r["glitch_domain"] == k) >= 3]
    y_pos = np.arange(len(dom_order))
    h = 0.26
    for idx_m, (col, col_lbl, col_c) in enumerate([
        ("procedural_complexity", "Procedural Complexity", "#4C72B0"),
        ("worked_example_quality", "Worked Example Quality", "#55A868"),
        ("causal_mechanism_depth", "Causal Mechanism Depth", "#C44E52"),
    ]):
        vals = [float(np.mean([_fval(r, col) or 0.0 for r in study if r["glitch_domain"] == k])) for k, _ in dom_order]
        ax2.barh(y_pos + (idx_m - 1) * h, vals, height=h * 0.9, label=col_lbl, color=col_c, alpha=0.88)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels([f"{lbl}\n(n={sum(1 for r in study if r['glitch_domain']==k)})" for k, lbl in dom_order], fontsize=8.8)
    ax2.set_xlabel("Mean Score (0–3 Scale)", fontsize=10)
    ax2.set_xlim(0, 3.0)
    ax2.set_title("B. Complexity, Worked Examples & Causal Depth by Domain", fontsize=11, fontweight="bold")
    ax2.legend(frameon=True, facecolor="white", edgecolor="#DDD", loc="upper right", fontsize=8.3)
    fig.tight_layout()
    fig.savefig(FIG_DIR / "fig2_efficiency_vs_innovation.png", dpi=220)
    fig.savefig(FIG_DIR / "fig2_efficiency_vs_innovation.pdf")
    plt.close(fig)

    # --- FIG 3: Community Learner Discourse Taxonomy (4 Platforms + 5 Domains) ---
    if cm_rows:
        resp_order = [
            ("replication_success", "Replication Success", "#2CA02C"),
            ("peer_teaching_scaffolding", "Peer Teaching / Scaffolding", "#1F77B4"),
            ("troubleshooting_failure", "Troubleshooting / Stuck", "#FF7F0E"),
            ("patch_or_edge_case_audit", "Patch / Edge-Case Audit", "#D62728"),
            ("causal_theorizing_or_transfer", "Causal / Transfer Ideas", "#9467BD"),
            ("social_appreciation_or_hype", "Social / Hype", "#BCBD22"),
            ("off_topic_or_spam", "Off-Topic / Spam", "#7F7F7F"),
        ]
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.0, 5.0), sharey=True)
        plats_c = [p for p in ("reddit", "youtube", "tiktok", "x") if sum(1 for c in cm_rows if c["platform"] == p) >= 20]
        bottom = np.zeros(len(plats_c))
        xp = np.arange(len(plats_c))
        for key, lbl, col in resp_order:
            vals = [100.0 * sum(1 for c in cm_rows if c["platform"] == p and c["learner_response_type"] == key) / max(1, sum(1 for c in cm_rows if c["platform"] == p)) for p in plats_c]
            vals_arr = np.array(vals)
            ax1.bar(xp, vals_arr, bottom=bottom, label=lbl, color=col, alpha=0.9, width=0.58)
            bottom += vals_arr
        ax1.set_xticks(xp)
        ax1.set_xticklabels([f"{plat_labels[p]}\n(n={sum(1 for c in cm_rows if c['platform']==p)})" for p in plats_c], fontsize=8.8)
        ax1.set_ylabel("Share of Community Responses (%)", fontsize=10)
        ax1.set_title("A. Learner Discourse by Platform", fontsize=11, fontweight="bold")

        doms_c = [
            (k, lbl)
            for k, lbl in [
                ("unregisterable_vehicles", "Unreg.\nCars"),
                ("vehicle_registration_mechanics", "Reg.\nMech."),
                ("money_duplication", "Money\nDupe"),
                ("combat_movement_oob", "God/OOB"),
                ("other_game_mechanic", "Other"),
            ]
            if sum(1 for c in cm_rows if study_by_id[c["artifact_id"]]["glitch_domain"] == k) >= 20
        ]
        bottom2 = np.zeros(len(doms_c))
        xd = np.arange(len(doms_c))
        for key, lbl, col in resp_order:
            vals = [
                100.0 * sum(1 for c in cm_rows if study_by_id[c["artifact_id"]]["glitch_domain"] == k and c["learner_response_type"] == key)
                / max(1, sum(1 for c in cm_rows if study_by_id[c["artifact_id"]]["glitch_domain"] == k))
                for k, _ in doms_c
            ]
            vals_arr = np.array(vals)
            ax2.bar(xd, vals_arr, bottom=bottom2, label=lbl, color=col, alpha=0.9, width=0.6)
            bottom2 += vals_arr
        ax2.set_xticks(xd)
        ax2.set_xticklabels(
            [f"{lbl}\n(n={sum(1 for c in cm_rows if study_by_id[c['artifact_id']]['glitch_domain']==k)})" for k, lbl in doms_c],
            fontsize=8.6,
        )
        ax2.set_title("B. Learner Discourse by GTA 6 Glitch Domain", fontsize=11, fontweight="bold")
        ax2.legend(bbox_to_anchor=(1.02, 1.0), loc="upper left", frameon=False, fontsize=8.5)
        fig.suptitle("How Community Commenters Learn, Debug, Audit Patches, and Teach Each Other", fontsize=12, fontweight="bold", y=1.01)
        fig.tight_layout()
        fig.savefig(FIG_DIR / "fig3_learner_discourse.png", dpi=220, bbox_inches="tight")
        fig.savefig(FIG_DIR / "fig3_learner_discourse.pdf", bbox_inches="tight")
        plt.close(fig)

        # --- FIG 4: Heatmap of Artifact Pedagogy -> Aggregated Community Learning Responses ---
        assoc = summary.get("pedagogy_to_discourse_spearman_n_ge_5", {}).get("all_associations", [])
        if assoc:
            preds = [
                ("worked_example_quality", "Worked Example (W)"),
                ("procedural_complexity", "Proc. Complexity (D)"),
                ("causal_mechanism_depth", "Causal Mechanism (S/K)"),
                ("just_in_time_scaffolding", "JIT Scaffolding (J/F)"),
                ("contrasting_cases", "Contrasting Cases (C)"),
                ("undoing_misconceptions", "Undoing Misconc. (U)"),
                ("community_norms_epistemic", "Epistemic Norms (N)"),
                ("extrinsic_hype_vs_mastery", "Extrinsic Hype (R/X)"),
            ]
            outs = [
                ("rate_success", "Replication\nSuccess"),
                ("rate_troubleshoot", "Troubleshoot /\nStuck"),
                ("rate_peer_teach", "Peer\nTeaching"),
                ("mean_empirical_test", "Empirical\nTesting"),
                ("mean_debunk", "Challenge /\nDebunk"),
                ("mean_self_explain", "Causal Self-\nExplanation"),
                ("mean_transfer", "Transfer /\nInnovation"),
                ("rate_frustrated", "Frustrated /\nStuck"),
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
            fig, ax = plt.subplots(figsize=(10.6, 5.6))
            im = ax.imshow(mat, cmap="RdBu_r", vmin=-0.55, vmax=0.55, aspect="auto")
            ax.set_xticks(np.arange(len(outs)))
            ax.set_xticklabels([lbl for _, lbl in outs], fontsize=8.8)
            ax.set_yticks(np.arange(len(preds)))
            ax.set_yticklabels([lbl for _, lbl in preds], fontsize=9.2)
            for i in range(len(preds)):
                for j in range(len(outs)):
                    txt_c = "white" if abs(mat[i, j]) > 0.32 else "black"
                    ax.text(j, i, ann[i][j], ha="center", va="center", color=txt_c, fontsize=8.3, fontweight="bold" if "*" in ann[i][j] else "normal")
            fig.colorbar(im, ax=ax, shrink=0.85, label="Spearman ρ (Artifact-Level, n≥5 comments)")
            n_art_corr = summary["pedagogy_to_discourse_spearman_n_ge_5"]["n_artifacts_with_ge5_comments"]
            ax.set_title(f"Artifact Learning Mechanics vs. Community Learner Responses (N={n_art_corr} artifacts; *p<.05, **p<.01, ***p<.001)", fontsize=11, fontweight="bold", pad=12)
            ax.grid(False)
            fig.tight_layout()
            fig.savefig(FIG_DIR / "fig4_pedagogy_to_outcomes.png", dpi=220)
            fig.savefig(FIG_DIR / "fig4_pedagogy_to_outcomes.pdf")
            plt.close(fig)

        # --- FIG 5: YouTube Top vs. Newest Post-Patch Temporal Shift ---
        tn = summary.get("youtube_top_vs_newest_patch_decay")
        if tn and tn.get("n_dual_stream_videos", 0) >= 10:
            items_fig5 = [
                ("Reports Empirical\nTest", tn["binary_metrics"]["reports_empirical_test"]),
                ("Mentions Patch /\nVersion / Req", tn["binary_metrics"]["mentions_patch_or_version"]),
                ("Challenges /\nDebunks Claim", tn["binary_metrics"]["challenges_or_debunks_claim"]),
                ("Troubleshooting /\nStuck", tn["response_types"]["troubleshooting_failure"]),
                ("Patch / Edge-Case\nAudit", tn["response_types"]["patch_or_edge_case_audit"]),
                ("Peer Teaching /\nScaffolding", tn["response_types"]["peer_teaching_scaffolding"]),
                ("Replication\nSuccess", tn["response_types"]["replication_success"]),
                ("Frustrated /\nStuck Efficacy", tn["efficacy"]["frustrated_stuck"]),
            ]
            fig, ax = plt.subplots(figsize=(11.6, 4.9))
            x = np.arange(len(items_fig5))
            w = 0.35
            top_v = [it[1]["top_pct"] for it in items_fig5]
            new_v = [it[1]["newest_pct"] for it in items_fig5]
            ax.bar(x - w / 2, top_v, width=w, color="#4C72B0", alpha=0.9, label=f"Top Comments (Early/Upvoted, n={tn['n_top_comments']})")
            ax.bar(x + w / 2, new_v, width=w, color="#DD8452", alpha=0.9, label=f"Newest Comments (Later/Post-Patch, n={tn['n_newest_comments']})")
            for i, (_, d) in enumerate(items_fig5):
                pv = d["p"]
                stars = "***" if pv < 0.001 else ("**" if pv < 0.01 else ("*" if pv < 0.05 else ""))
                if stars:
                    ax.text(i, max(d["top_pct"], d["newest_pct"]) + 1.1, stars, ha="center", va="bottom", fontsize=10, fontweight="bold", color="#222")
            ax.set_xticks(x)
            ax.set_xticklabels([it[0] for it in items_fig5], fontsize=8.8)
            ax.set_ylabel("Prevalence in Comments (%)", fontsize=10)
            ax.set_ylim(0, max(max(top_v), max(new_v)) + 8)
            ax.set_title(
                f"Temporal Post-Patch Decay on YouTube Glitch Tutorials: Top vs. Newest Comments ({tn['n_dual_stream_videos']} Matched Videos)",
                fontsize=11.5, fontweight="bold", pad=12,
            )
            ax.legend(frameon=False, loc="upper right")
            fig.tight_layout()
            fig.savefig(FIG_DIR / "fig5_top_vs_newest_patch_decay.png", dpi=220)
            fig.savefig(FIG_DIR / "fig5_top_vs_newest_patch_decay.pdf")
            plt.close(fig)

        # --- FIG 6: Reply-Depth Symmetry (Depth 0 vs Depth >= 1) & Peer-Tutoring Dyad Transitions ---
        dl = summary.get("depth0_vs_depth1_peer_tutoring_lift", {})
        dy = summary.get("peer_tutoring_dyad_transitions", {})
        if dl and dy:
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12.6, 5.0))
            plats_dl = [p for p in ("reddit", "youtube", "tiktok") if p in dl]
            xp = np.arange(len(plats_dl))
            w = 0.20
            d0_pt = [dl[p]["peer_teaching_d0_pct"] for p in plats_dl]
            d1_pt = [dl[p]["peer_teaching_d1_pct"] for p in plats_dl]
            d0_fb = [dl[p]["corrective_fb_d0_pct"] for p in plats_dl]
            d1_fb = [dl[p]["corrective_fb_d1_pct"] for p in plats_dl]
            ax1.bar(xp - 1.5 * w, d0_pt, width=w, color="#6BAED6", label="Peer Teaching (Depth 0)")
            ax1.bar(xp - 0.5 * w, d1_pt, width=w, color="#08519C", label="Peer Teaching (Depth ≥1)")
            ax1.bar(xp + 0.5 * w, d0_fb, width=w, color="#FDAE6B", label="Corrective Feedback (Depth 0)")
            ax1.bar(xp + 1.5 * w, d1_fb, width=w, color="#D94801", label="Corrective Feedback (Depth ≥1)")
            ax1.set_xticks(xp)
            ax1.set_xticklabels(
                [f"{plat_labels[p]}\n(d0={dl[p]['n_depth0']}, d≥1={dl[p]['n_depth1plus']})" for p in plats_dl],
                fontsize=9.0,
            )
            ax1.set_ylabel("Prevalence in Comments (%)", fontsize=10)
            ax1.set_ylim(0, max(max(d0_pt + d1_pt + d0_fb + d1_fb) + 12, 50))
            ax1.set_title("A. Depth-0 vs. Nested Reply Peer-Tutoring Lift", fontsize=11, fontweight="bold")
            ax1.legend(frameon=False, fontsize=8.0, ncol=2, loc="upper right")

            # Panel B: Parent -> Direct Reply transition matrix
            p_order = [
                ("troubleshooting_failure", "Stuck / Question"),
                ("peer_teaching_scaffolding", "Peer Teaching"),
                ("patch_or_edge_case_audit", "Patch Audit"),
                ("replication_success", "Success Report"),
                ("causal_theorizing_or_transfer", "Causal / Transfer"),
            ]
            c_order = [
                ("peer_teaching_scaffolding", "Peer\nTeach"),
                ("troubleshooting_failure", "Stuck /\nFollow-up"),
                ("patch_or_edge_case_audit", "Patch\nAudit"),
                ("replication_success", "Success\nConfirm"),
                ("social_appreciation_or_hype", "Thanks /\nSocial"),
            ]
            by_par = dy.get("by_parent_type", {})
            p_order = [(k, lbl) for k, lbl in p_order if k in by_par and by_par[k]["n_replies"] >= 10]
            mat_d = np.zeros((len(p_order), len(c_order)))
            for i, (pk, _) in enumerate(p_order):
                dist = by_par[pk]["child_dist"]
                for j, (ck, _) in enumerate(c_order):
                    mat_d[i, j] = 100.0 * dist.get(ck, 0.0)
            im2 = ax2.imshow(mat_d, cmap="YlGnBu", vmin=0, vmax=55, aspect="auto")
            ax2.set_xticks(np.arange(len(c_order)))
            ax2.set_xticklabels([lbl for _, lbl in c_order], fontsize=8.5)
            ax2.set_yticks(np.arange(len(p_order)))
            ax2.set_yticklabels([f"{lbl}\n(n={by_par[k]['n_replies']})" for k, lbl in p_order], fontsize=8.5)
            for i in range(len(p_order)):
                for j in range(len(c_order)):
                    val = mat_d[i, j]
                    ax2.text(j, i, f"{val:.1f}%", ha="center", va="center", color="white" if val > 30 else "black", fontsize=8.6, fontweight="bold" if val >= 20 else "normal")
            fig.colorbar(im2, ax=ax2, shrink=0.85, label="Direct Reply Share (%)")
            ax2.set_title(f"B. Multi-Turn Peer-Tutoring Dyads (N={dy['n_linked_dyads']} Edges)", fontsize=11, fontweight="bold")
            ax2.set_xlabel("Direct Reply Move (Depth + 1)", fontsize=9.5)
            ax2.grid(False)
            fig.tight_layout()
            fig.savefig(FIG_DIR / "fig6_depth_symmetry_and_dyads.png", dpi=220)
            fig.savefig(FIG_DIR / "fig6_depth_symmetry_and_dyads.pdf")
            plt.close(fig)


def main() -> None:
    conn = get_conn()
    art_rows, cm_rows, rel = export_tables_and_reliability(conn)
    summary = run_statistical_analysis(art_rows, cm_rows)
    make_figures(art_rows, cm_rows, summary)
    print("=== EXPORT & ANALYSIS v3.0 COMPLETE ===")
    print(json.dumps(summary["corpus_counts"], indent=2))
    print("\nEfficiency vs. Innovation Gap + Technical Benchmark:")
    print(json.dumps(summary["efficiency_innovation_gap"], indent=2))
    if "depth0_vs_depth1_peer_tutoring_lift" in summary:
        print("\nDepth-0 vs Depth>=1 Peer-Tutoring Lift:")
        print(json.dumps(summary["depth0_vs_depth1_peer_tutoring_lift"], indent=2))
    if "peer_tutoring_dyad_transitions" in summary:
        print("\nPeer-Tutoring Dyads Summary:")
        print("  Total linked dyads:", summary["peer_tutoring_dyad_transitions"]["n_linked_dyads"], summary["peer_tutoring_dyad_transitions"]["dyads_by_platform"])
    if "patch_era_artifact_profiles" in summary:
        print("\nPatch Era Profiles:")
        print(json.dumps(summary["patch_era_artifact_profiles"], indent=2))


if __name__ == "__main__":
    main()
