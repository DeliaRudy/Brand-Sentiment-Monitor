"""Thin async client for the Apify API.

Uses the run-sync-get-dataset-items endpoint, which starts an Actor run, waits
for it to finish (up to 300 seconds) and returns the dataset items in one call.
Docs: https://docs.apify.com/api/v2/act-run-sync-get-dataset-items-post
"""

from __future__ import annotations

from typing import Any

import httpx

APIFY_BASE_URL = "https://api.apify.com/v2"


class ApifyError(RuntimeError):
    pass


class ApifyClient:
    def __init__(self, token: str, timeout_secs: int = 240, base_url: str = APIFY_BASE_URL):
        if not token:
            raise ApifyError("APIFY_TOKEN is not set")
        self._token = token
        self._timeout_secs = min(timeout_secs, 295)  # sync endpoint hard limit is 300s
        self._base_url = base_url.rstrip("/")

    async def run_actor(self, actor_id: str, run_input: dict[str, Any], max_items: int | None = None) -> list[dict]:
        """Run an Actor and return its dataset items."""
        actor_path = actor_id.replace("/", "~")
        params: dict[str, Any] = {"timeout": self._timeout_secs, "clean": "true", "format": "json"}
        if max_items:
            params["maxItems"] = max_items  # caps pay-per-result Actors so a run can't overspend
        url = f"{self._base_url}/acts/{actor_path}/run-sync-get-dataset-items"
        headers = {"Authorization": f"Bearer {self._token}"}
        async with httpx.AsyncClient(timeout=self._timeout_secs + 30) as client:
            try:
                resp = await client.post(url, params=params, json=run_input, headers=headers)
            except httpx.HTTPError as exc:
                raise ApifyError(f"Could not reach Apify: {exc}") from exc
        if resp.status_code == 408:
            raise ApifyError(f"{actor_id} took too long; try fewer posts per source")
        if resp.status_code in (401, 403):
            raise ApifyError("Apify rejected the token; check APIFY_TOKEN")
        if resp.status_code >= 400:
            raise ApifyError(f"{actor_id} failed ({resp.status_code}): {resp.text[:300]}")
        data = resp.json()
        if not isinstance(data, list):
            raise ApifyError(f"Unexpected response from {actor_id}")
        return data
