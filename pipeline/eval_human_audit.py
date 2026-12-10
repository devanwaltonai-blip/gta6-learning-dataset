"""Evaluate blind human validation labels against the tri-model calibrated decision ensemble.

Usage:
  1. Open `raw/human_audit_artifacts.csv` (or `raw/human_audit_comments.csv`) and fill in
     the `human_*` columns blindly (ensemble predictions are withheld from the audit sheet).
  2. Run:
     python -m pipeline.eval_human_audit --artifacts raw/human_audit_artifacts.csv --comments raw/human_audit_comments.csv

Computes:
  - Human vs. Ensemble Pearson r, MAE, and Krippendorff's alpha (numeric/binary/score)
  - Human vs. Ensemble exact agreement & Cohen's kappa (categorical choice)
  - Per-provider calibration diagnostics (Gemini vs. OpenAI vs. TypeSafe bias vs. Human ground truth)
"""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any

import numpy as np

from pipeline.export_and_analyze import _krippendorff_alpha_interval, _krippendorff_alpha_nominal
from pipeline.rubric import ARTIFACT_QUESTIONS, COMMENT_QUESTIONS

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"


def _cohen_kappa(a: list[str], b: list[str]) -> float | None:
    if len(a) < 5:
        return None
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    ca, cb = Counter(a), Counter(b)
    labels = set(ca) | set(cb)
    pe = sum((ca[k] / n) * (cb[k] / n) for k in labels)
    if abs(1.0 - pe) <= 1e-12:
        return 1.0 if abs(1.0 - po) <= 1e-12 else 0.0
    return float((po - pe) / (1.0 - pe))


def evaluate_sheet(
    audit_path: Path,
    release_path: Path,
    id_col: str,
    questions: list[dict[str, Any]],
    has_providers: bool,
) -> dict[str, Any]:
    with audit_path.open(encoding="utf-8", newline="") as f:
        audit_rows = list(csv.DictReader(f))
    with release_path.open(encoding="utf-8", newline="") as f:
        rel_by_id = {r[id_col]: r for r in csv.DictReader(f)}

    out: dict[str, Any] = {"n_sheet_rows": len(audit_rows), "dimensions": {}}
    for q in questions:
        qn, qk = q["name"], q["kind"]
        hcol = f"human_{qn}"
        pairs_ens = []
        pairs_prov: dict[str, list[tuple[Any, Any]]] = {p: [] for p in ("gemini", "openai", "typesafe")}

        for ar in audit_rows:
            iid = ar.get(id_col)
            hv = (ar.get(hcol) or "").strip()
            if not iid or not hv or iid not in rel_by_id:
                continue
            rr = rel_by_id[iid]
            ev = (rr.get(qn) or "").strip()
            if not ev:
                continue
            if qk in ("binary", "score"):
                try:
                    hf, ef = float(hv), float(ev)
                except ValueError:
                    continue
                pairs_ens.append((hf, ef))
                if has_providers:
                    for p in ("gemini", "openai", "typesafe"):
                        pv = (rr.get(f"{qn}_{p}") or "").strip()
                        if pv:
                            pairs_prov[p].append((hf, float(pv)))
            else:
                pairs_ens.append((hv, ev))
                if has_providers:
                    for p in ("gemini", "openai", "typesafe"):
                        pv = (rr.get(f"{qn}_{p}") or "").strip()
                        if pv:
                            pairs_prov[p].append((hv, pv))

        if len(pairs_ens) < 5:
            out["dimensions"][qn] = {"n_labeled": len(pairs_ens), "status": "insufficient_human_labels"}
            continue

        if qk in ("binary", "score"):
            ha = np.array([x[0] for x in pairs_ens], dtype=float)
            ea = np.array([x[1] for x in pairs_ens], dtype=float)
            r_val = float(np.corrcoef(ha, ea)[0, 1]) if np.std(ha) > 1e-9 and np.std(ea) > 1e-9 else None
            mae = float(np.mean(np.abs(ha - ea)))
            bias = float(np.mean(ea - ha))
            alpha = _krippendorff_alpha_interval(np.column_stack([ha, ea]))
            dim_res: dict[str, Any] = {
                "n_labeled": len(pairs_ens),
                "pearson_r": round(r_val, 4) if r_val is not None else None,
                "mae": round(mae, 4),
                "ensemble_minus_human_bias": round(bias, 4),
                "krippendorff_alpha": round(alpha, 4) if alpha is not None else None,
            }
            if has_providers:
                dim_res["by_provider"] = {}
                for p, lst in pairs_prov.items():
                    if len(lst) >= 5:
                        hp = np.array([x[0] for x in lst], dtype=float)
                        pp = np.array([x[1] for x in lst], dtype=float)
                        rp = float(np.corrcoef(hp, pp)[0, 1]) if np.std(hp) > 1e-9 and np.std(pp) > 1e-9 else None
                        dim_res["by_provider"][p] = {
                            "pearson_r": round(rp, 4) if rp is not None else None,
                            "mae": round(float(np.mean(np.abs(hp - pp))), 4),
                            "bias": round(float(np.mean(pp - hp)), 4),
                        }
            out["dimensions"][qn] = dim_res
        else:
            hl = [x[0] for x in pairs_ens]
            el = [x[1] for x in pairs_ens]
            exact = sum(a == b for a, b in zip(hl, el)) / len(hl)
            kap = _cohen_kappa(hl, el)
            alpha = _krippendorff_alpha_nominal([[a, b] for a, b in zip(hl, el)])
            out["dimensions"][qn] = {
                "n_labeled": len(pairs_ens),
                "exact_agreement": round(exact, 4),
                "cohen_kappa": round(kap, 4) if kap is not None else None,
                "krippendorff_alpha": round(alpha, 4) if alpha is not None else None,
            }
    return out


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--artifacts", type=Path, default=PROJECT_ROOT / "raw" / "human_audit_artifacts.csv")
    parser.add_argument("--comments", type=Path, default=PROJECT_ROOT / "raw" / "human_audit_comments.csv")
    parser.add_argument("--out", type=Path, default=DATA_DIR / "human_validation.json")
    args = parser.parse_args()

    res: dict[str, Any] = {}
    if args.artifacts.exists():
        res["artifacts"] = evaluate_sheet(args.artifacts, DATA_DIR / "artifacts.csv", "artifact_id", ARTIFACT_QUESTIONS, True)
    if args.comments.exists():
        res["comments"] = evaluate_sheet(args.comments, DATA_DIR / "comments.csv", "comment_key", COMMENT_QUESTIONS, False)
    args.out.write_text(json.dumps(res, indent=2), encoding="utf-8")
    print(json.dumps(res, indent=2))


if __name__ == "__main__":
    main()
