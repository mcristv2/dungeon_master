"""Minimal HTTP client for Ollama's /api/chat endpoint."""

from __future__ import annotations

from typing import Any

import httpx

from dungeon_master.config import DEFAULT_OLLAMA_BASE_URL, DEFAULT_OLLAMA_MODEL


class OllamaClient:
    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float = 180.0,
    ) -> None:
        self.base_url = (base_url or DEFAULT_OLLAMA_BASE_URL).rstrip("/")
        self.model = model or DEFAULT_OLLAMA_MODEL
        self.timeout = timeout

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        system: str | None = None,
        temperature: float = 0.7,
        format_json: bool = False,
    ) -> str:
        """
        Send a chat completion request; return assistant message content.

        ``messages`` are Ollama-style: ``{"role": "user"|"assistant", "content": "..."}``.
        If ``system`` is set, it is prepended as a system message.
        """
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [],
            "stream": False,
            "options": {"temperature": temperature},
        }
        if system:
            payload["messages"].append({"role": "system", "content": system})
        payload["messages"].extend(messages)
        if format_json:
            payload["format"] = "json"

        url = f"{self.base_url}/api/chat"
        with httpx.Client(timeout=self.timeout) as client:
            resp = client.post(url, json=payload)
            resp.raise_for_status()
            data = resp.json()
        msg = data.get("message") or {}
        content = msg.get("content")
        if not isinstance(content, str):
            raise RuntimeError(f"unexpected Ollama response: {data!r}")
        return content
