"""Self-contained Monid REST API client with async polling, signed-file unwrapping, and cost logging."""

from __future__ import annotations

import json
import os
import threading
import time
from pathlib import Path
from typing import Any

import requests
from dotenv import load_dotenv

BASE_URL = "https://api.monid.ai"
_LOG_LOCK = threading.Lock()
PROJECT_ROOT = Path(__file__).resolve().parent.parent
WORKSPACE_ENV = PROJECT_ROOT.parent / ".env"


class MonidClient:
    def __init__(self, api_key: str | None = None, log_path: Path | None = None):
        if WORKSPACE_ENV.exists():
            load_dotenv(WORKSPACE_ENV)
        load_dotenv(PROJECT_ROOT / ".env")
        self.api_key = api_key or os.environ.get("MONID_API_KEY")
        if not self.api_key:
            raise ValueError("MONID_API_KEY not found in environment or .env file.")
        self.session = requests.Session()
        self.session.headers.update(
            {
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            }
        )
        self.log_path = log_path or (PROJECT_ROOT / "raw" / "monid_calls.jsonl")

    def _request(
        self,
        method: str,
        path: str,
        payload: dict[str, Any] | None = None,
        timeout: int = 60,
    ) -> dict[str, Any]:
        url = f"{BASE_URL}{path}"
        resp = self.session.request(method, url, json=payload, timeout=timeout)
        if resp.status_code not in (200, 201, 202):
            raise RuntimeError(f"Monid API {method} {path} failed ({resp.status_code}): {resp.text[:800]}")
        return resp.json()

    def balance(self) -> dict[str, Any]:
        return self._request("GET", "/v1/wallet/balance")

    def discover(self, query: str, limit: int = 15) -> dict[str, Any]:
        return self._request("POST", "/v1/discover", {"query": query, "limit": limit})

    def inspect(self, provider: str, endpoint: str) -> dict[str, Any]:
        return self._request("POST", "/v1/inspect", {"provider": provider, "endpoint": endpoint})

    def get_run(self, run_id: str) -> dict[str, Any]:
        return self._request("GET", f"/v1/runs/{run_id}")

    def unwrap_output(self, run_response: dict[str, Any], timeout: int = 45) -> Any:
        """Extract output payload, downloading signed sfs.monid.ai JSON files automatically."""
        out = run_response.get("output")
        if isinstance(out, dict):
            # Check for nested download_link in out or out['data']
            dl = out.get("download_link")
            if not dl and isinstance(out.get("data"), dict):
                dl = out["data"].get("download_link")
            if dl:
                r = requests.get(dl, timeout=timeout)
                r.raise_for_status()
                return r.json()
        return out

    def run(
        self,
        provider: str,
        endpoint: str,
        input_data: dict[str, Any],
        poll_interval: float = 2.0,
        max_wait: float = 120.0,
        retries: int = 2,
    ) -> dict[str, Any]:
        body = {"provider": provider, "endpoint": endpoint, "input": input_data}
        url = f"{BASE_URL}/v1/run"
        last_err: Exception | None = None
        for attempt in range(retries + 1):
            try:
                resp = self.session.post(url, json=body, timeout=90)
                if resp.status_code in (429, 500, 502, 503, 504) and attempt < retries:
                    time.sleep(2.5 * (attempt + 1))
                    continue
                if resp.status_code not in (200, 201, 202):
                    raise RuntimeError(f"Monid run failed ({resp.status_code}): {resp.text[:800]}")
                data = resp.json()

                status = data.get("status")
                run_id = data.get("runId") or data.get("id")
                start = time.time()
                while status in ("QUEUED", "RUNNING", "PENDING", "IN_PROGRESS") and run_id:
                    if time.time() - start > max_wait:
                        raise TimeoutError(f"Run {run_id} timed out after {max_wait}s (last status: {status})")
                    time.sleep(poll_interval)
                    data = self.get_run(run_id)
                    status = data.get("status")

                self._log_call(provider, endpoint, input_data, data)
                return data
            except (requests.Timeout, requests.ConnectionError) as e:
                last_err = e
                if attempt < retries:
                    time.sleep(2.0 * (attempt + 1))
                    continue
                raise
        raise RuntimeError(f"Monid run failed after retries: {last_err}")

    def _log_call(self, provider: str, endpoint: str, input_data: dict[str, Any], response: dict[str, Any]) -> None:
        self.log_path.parent.mkdir(parents=True, exist_ok=True)
        billing = response.get("billing") or {}
        price = response.get("price") or {}
        cost_val = billing.get("amount") or billing.get("totalUsd")
        if cost_val is None and isinstance(price.get("amount"), dict):
            cost_val = price["amount"].get("value")
        record = {
            "ts": time.time(),
            "provider": provider,
            "endpoint": endpoint,
            "input": input_data,
            "runId": response.get("runId") or response.get("id"),
            "status": response.get("status"),
            "cost_usd": cost_val,
        }
        with _LOG_LOCK:
            with self.log_path.open("a", encoding="utf-8") as f:
                f.write(json.dumps(record, ensure_ascii=False) + "\n")
