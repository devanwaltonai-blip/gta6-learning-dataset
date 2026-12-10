"""Unified REST adapters for Google Gemini Decision 1, OpenAI GPT-6 Luna Decisions, and TypeSafe Jev."""

from __future__ import annotations

import os
import time
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if (PROJECT_ROOT.parent / ".env").exists():
    load_dotenv(PROJECT_ROOT.parent / ".env")
load_dotenv(PROJECT_ROOT / ".env")


def _post_with_retry(
    session: requests.Session,
    url: str,
    headers: dict[str, str],
    payload: dict[str, Any],
    max_retries: int = 5,
    timeout: int = 45,
) -> dict[str, Any]:
    last_err: Exception | None = None
    for attempt in range(max_retries):
        try:
            resp = session.post(url, headers=headers, json=payload, timeout=timeout)
            if resp.status_code == 200:
                return resp.json()
            if resp.status_code in (429, 500, 502, 503, 504):
                sleep_s = min(30.0, (1.7 ** attempt) * 1.2)
                time.sleep(sleep_s)
                last_err = RuntimeError(f"HTTP {resp.status_code}: {resp.text[:300]}")
                continue
            raise RuntimeError(f"HTTP {resp.status_code}: {resp.text[:500]}")
        except (requests.Timeout, requests.ConnectionError) as e:
            last_err = e
            time.sleep(min(20.0, (1.7 ** attempt) * 1.0))
    raise RuntimeError(f"Failed after {max_retries} retries: {last_err}")


def _build_gemini_questions(questions: list[dict[str, Any]]) -> dict[str, Any]:
    out: dict[str, Any] = {}
    for q in questions:
        if q["kind"] == "binary":
            out[q["name"]] = {"type": "noul", "instructions": q["instructions"]}
        elif q["kind"] == "choice":
            out[q["name"]] = {
                "type": "choice",
                "instructions": q["instructions"],
                "criteria": q["choices"],
            }
        elif q["kind"] == "score":
            out[q["name"]] = {
                "type": "score",
                "instructions": q["instructions"],
                "criteria": q["levels"],
            }
    return out


def _build_openai_questions(questions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for q in questions:
        if q["kind"] == "binary":
            out.append({"type": "predicate", "name": q["name"], "instructions": q["instructions"]})
        elif q["kind"] == "choice":
            out.append(
                {
                    "type": "choice",
                    "name": q["name"],
                    "instructions": q["instructions"],
                    "choices": [{"value": k, "description": v} for k, v in q["choices"].items()],
                }
            )
        elif q["kind"] == "score":
            out.append(
                {
                    "type": "score",
                    "name": q["name"],
                    "instructions": q["instructions"],
                    "levels": [{"label": f"level_{i}", "description": desc} for i, desc in enumerate(q["levels"])],
                }
            )
    return out


class DecisionProviderClient:
    def __init__(self, provider: str):
        self.provider = provider.lower()
        self.session = requests.Session()
        if self.provider == "gemini":
            self.api_key = os.environ["GEMINI_API_KEY"].strip()
            self.url = "https://generativelanguage.googleapis.com/v1beta/decisions"
            self.headers = {"x-goog-api-key": self.api_key, "Content-Type": "application/json"}
            self.model = "gemini-decision-1"
        elif self.provider == "openai":
            self.api_key = os.environ["OPENAI_API_KEY"].strip()
            self.url = "https://api.openai.com/v1/decisions"
            self.headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
            self.model = "gpt-6-luna"
        elif self.provider == "typesafe":
            self.api_key = os.environ["TYPESAFE_API_KEY"].strip()
            self.url = "https://api.typesafe.ai/v1/systemone"
            self.headers = {"Authorization": f"Bearer {self.api_key}", "Content-Type": "application/json"}
            self.model = "jev-latest"
        else:
            raise ValueError(f"Unknown decision provider: {provider}")

    def evaluate(self, text_input: str, questions: list[dict[str, Any]]) -> dict[str, Any]:
        if self.provider == "gemini":
            payload = {
                "model": self.model,
                "input": text_input,
                "questions": _build_gemini_questions(questions),
            }
            raw = _post_with_retry(self.session, self.url, self.headers, payload)
            return self._norm_gemini_or_typesafe(raw, questions, default_model=self.model)

        if self.provider == "typesafe":
            payload = {
                "model": self.model,
                "state": text_input,
                "questions": _build_gemini_questions(questions),
            }
            raw = _post_with_retry(self.session, self.url, self.headers, payload)
            return self._norm_gemini_or_typesafe(raw, questions, default_model=self.model)

        payload = {
            "model": self.model,
            "input": text_input,
            "questions": _build_openai_questions(questions),
        }
        raw = _post_with_retry(self.session, self.url, self.headers, payload)
        return self._norm_openai(raw, questions)

    def _norm_gemini_or_typesafe(
        self, raw: dict[str, Any], questions: list[dict[str, Any]], default_model: str
    ) -> dict[str, Any]:
        q_kind = {q["name"]: q["kind"] for q in questions}
        ans_raw = raw.get("answers") or {}
        norm_ans: dict[str, Any] = {}
        for name, kind in q_kind.items():
            a = ans_raw.get(name) or {}
            if kind == "binary":
                p = float(a.get("noul", 0.0))
                conf = float(a["confidence"]) if "confidence" in a and a["confidence"] is not None else max(p, 1.0 - p)
                norm_ans[name] = {"kind": "binary", "value": p, "confidence": conf, "probabilities": {"yes": p, "no": 1.0 - p}}
            elif kind == "choice":
                probs = a.get("probabilities") or {}
                norm_ans[name] = {
                    "kind": "choice",
                    "value": a.get("choice"),
                    "confidence": float(a.get("confidence", 0.0)),
                    "probabilities": probs,
                }
            elif kind == "score":
                probs = a.get("probabilities") or {}
                norm_ans[name] = {
                    "kind": "score",
                    "value": float(a.get("score", 0.0)),
                    "confidence": float(a.get("confidence", 0.0)),
                    "probabilities": probs,
                }
        usage = raw.get("usage") or {}
        in_tok = int(usage.get("total_input_tokens") or usage.get("input_tokens") or 0)
        out_tok = int(usage.get("total_output_tokens") or usage.get("output_tokens") or 0)
        return {
            "model": raw.get("model") or default_model,
            "answers": norm_ans,
            "input_tokens": in_tok,
            "cached_tokens": 0,
            "output_tokens": out_tok,
        }

    def _norm_openai(self, raw: dict[str, Any], questions: list[dict[str, Any]]) -> dict[str, Any]:
        q_kind = {q["name"]: q["kind"] for q in questions}
        ans_list = raw.get("answers") or []
        by_name = {a.get("name"): a for a in ans_list}
        norm_ans: dict[str, Any] = {}
        for name, kind in q_kind.items():
            a = by_name.get(name) or {}
            if kind == "binary":
                p = float(a.get("probability", 0.0))
                conf = max(p, 1.0 - p)
                norm_ans[name] = {"kind": "binary", "value": p, "confidence": conf, "probabilities": {"yes": p, "no": 1.0 - p}}
            elif kind == "choice":
                probs = {it["value"]: float(it["probability"]) for it in (a.get("probabilities") or [])}
                norm_ans[name] = {
                    "kind": "choice",
                    "value": a.get("choice"),
                    "confidence": float(a.get("confidence", 0.0)),
                    "probabilities": probs,
                }
            elif kind == "score":
                probs = {str(it["value"]): float(it["probability"]) for it in (a.get("probabilities") or [])}
                norm_ans[name] = {
                    "kind": "score",
                    "value": float(a.get("score", 0.0)),
                    "confidence": float(a.get("confidence", 0.0)),
                    "probabilities": probs,
                }
        usage = raw.get("usage") or {}
        in_tok = int(usage.get("input_tokens") or 0)
        cached = int((usage.get("input_tokens_details") or {}).get("cached_tokens") or 0)
        out_tok = int(usage.get("output_tokens") or 0)
        return {
            "model": raw.get("model") or self.model,
            "answers": norm_ans,
            "input_tokens": in_tok,
            "cached_tokens": cached,
            "output_tokens": out_tok,
        }
