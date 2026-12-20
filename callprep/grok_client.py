"""Grok Responses API client and fixture client. Stdlib only."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURE_DIR = ROOT / "fixtures" / "grok"
API_URL = "https://api.grok.com/v1/responses"
MODEL = "grok-4.7"


class GrokError(RuntimeError):
    pass


class LiveGrokClient:
    def __init__(self, api_key: str | None = None):
        self.api_key = api_key or os.environ.get("XAI_API_KEY", "")
        if not self.api_key:
            raise GrokError("XAI_API_KEY is missing")

    def complete(self, bot, customer_id, schema_name, schema, system, user, correction: str | None = None) -> dict:
        user_text = json.dumps(user, ensure_ascii=False)
        if correction:
            user_text += "\nCorrection: " + correction
        body = {
            "model": MODEL,
            "store": False,
            "input": [
                {"role": "system", "content": system},
                {"role": "user", "content": user_text},
            ],
            "text": {
                "format": {
                    "type": "json_schema",
                    "name": schema_name,
                    "schema": schema,
                }
            },
        }
        last_error = None
        for attempt in range(3):
            try:
                return self._post(body)
            except GrokError as exc:
                last_error = exc
                message = str(exc)
                retryable = "HTTP 429" in message or "HTTP 5" in message
                if not retryable or attempt == 2:
                    raise
                time.sleep(2 ** attempt)
        raise last_error or GrokError("Grok call failed")

    def _post(self, body: dict) -> dict:
        request = urllib.request.Request(
            API_URL,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=120) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace")
            raise GrokError(f"HTTP {exc.code}: {detail}") from exc
        except urllib.error.URLError as exc:
            raise GrokError(f"HTTP 503: {exc}") from exc
        text = _extract_text(payload)
        try:
            return json.loads(text)
        except json.JSONDecodeError as exc:
            raise GrokError(f"model returned non-JSON: {text[:200]}") from exc


class FixtureGrokClient:
    def __init__(self, fixture_dir: Path | None = None, override: dict | None = None):
        self.fixture_dir = fixture_dir or FIXTURE_DIR
        self.override = override or {}

    def complete(self, bot, customer_id, schema_name, schema, system, user, correction: str | None = None) -> dict:
        if correction and bot == "lead" and isinstance(user, dict) and "previous" in user:
            # Fixture retry still returns the recorded brief; tests inject bad output separately.
            pass
        key = f"{customer_id}:{bot}"
        if key in self.override:
            return json.loads(json.dumps(self.override[key]))
        path = self.fixture_dir / f"{customer_id}.{bot}.json"
        if not path.exists():
            raise GrokError(f"missing fixture {path}")
        return json.loads(path.read_text(encoding="utf-8"))


def _extract_text(payload: dict) -> str:
    if payload.get("output_text"):
        return payload["output_text"]
    chunks = []
    for item in payload.get("output") or []:
        for content in item.get("content") or []:
            if content.get("type") in {"output_text", "text"} and content.get("text"):
                chunks.append(content["text"])
    if chunks:
        return "".join(chunks)
    raise GrokError("Grok response had no text output")
