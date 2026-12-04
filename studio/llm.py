"""Minimal DeepSeek JSON client with the same local credential fallback as AlphaHerd."""
from __future__ import annotations

import json
import os
import re
import sqlite3
from pathlib import Path

import requests

DEFAULT_MODEL = "deepseek-flash"
DEFAULT_BASE = "https://api.deepseek.com/v1"


def load_key() -> str | None:
    if os.environ.get("STUDIO_API_KEY"):
        return os.environ["STUDIO_API_KEY"]
    if os.environ.get("ALPHAHERD_API_KEY"):
        return os.environ["ALPHAHERD_API_KEY"]
    db = Path.home() / ".local/share/opencode/opencode.db"
    if not db.exists():
        return None
    try:
        con = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
        row = con.execute(
            "select value from credential where integration_id='deepseek' and active=1 limit 1"
        ).fetchone()
        con.close()
        return json.loads(row[0])["key"] if row else None
    except Exception:
        return None


class LLM:
    def __init__(self, enabled: bool = True):
        self.enabled = enabled
        self.base = os.environ.get("STUDIO_BASE_URL", DEFAULT_BASE).rstrip("/")
        self.model = os.environ.get("STUDIO_MODEL", DEFAULT_MODEL)
        self.key = os.environ.get("STUDIO_API_KEY") or load_key()
        if not self.key:
            self.enabled = False
        self.calls = 0
        self.errors = 0
        self.last_error = None

    def chat(self, system: str, user: str, max_tokens: int = 1600, temperature: float = 0.7) -> str | None:
        if not self.enabled:
            return None
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "max_tokens": max_tokens,
            "temperature": temperature,
        }
        if "api.deepseek.com" in self.base:
            payload["thinking"] = {"type": "disabled"}
        else:
            payload["chat_template_kwargs"] = {"enable_thinking": False}
        headers = {"Content-Type": "application/json"}
        if self.key:
            headers["Authorization"] = f"Bearer {self.key}"
        err = None
        for _ in range(2):
            try:
                r = requests.post(f"{self.base}/chat/completions", json=payload, headers=headers, timeout=90)
                r.raise_for_status()
                data = r.json()
                self.calls += 1
                msg = data["choices"][0]["message"]
                return msg.get("content") or msg.get("reasoning_content")
            except Exception as exc:
                err = exc
        self.errors += 1
        self.last_error = str(err)
        return None

    def chat_json(self, system: str, user: str, max_tokens: int = 1600, temperature: float = 0.7) -> dict | None:
        text = self.chat(system, user, max_tokens=max_tokens, temperature=temperature)
        return parse_json(text)


def parse_json(text: str | None) -> dict | None:
    if not text:
        return None
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.MULTILINE)
    start, end = cleaned.find("{"), cleaned.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        data = json.loads(cleaned[start : end + 1])
        return data if isinstance(data, dict) else None
    except json.JSONDecodeError:
        return None
