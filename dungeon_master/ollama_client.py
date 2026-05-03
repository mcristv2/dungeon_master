"""Minimal HTTP client for Ollama's /api/chat endpoint."""

from __future__ import annotations

import os
import time
from typing import Any

import httpx

from dungeon_master.config import DEFAULT_OLLAMA_BASE_URL, DEFAULT_OLLAMA_MODEL


def _truthy_env(name: str) -> bool:
    return os.environ.get(name, "").strip().lower() in ("1", "true", "yes", "on")


class OllamaClient:
    def __init__(
        self,
        base_url: str | None = None,
        model: str | None = None,
        timeout: float = 180.0,
        *,
        debug: bool | None = None,
        default_chat_options: dict[str, Any] | None = None,
        default_keep_alive: str | None = None,
    ) -> None:
        self.base_url = (base_url or DEFAULT_OLLAMA_BASE_URL).rstrip("/")
        self.model = model or DEFAULT_OLLAMA_MODEL
        self.timeout = timeout
        if debug is None:
            debug = _truthy_env("OLLAMA_DEBUG")
        self.debug = bool(debug)
        self.default_chat_options: dict[str, Any] = dict(default_chat_options or {})
        # Ollama: duration model stays loaded after a request (e.g. "30m", "240h", "-1" forever).
        self.default_keep_alive = (
            default_keep_alive
            if default_keep_alive is not None
            else os.environ.get("OLLAMA_KEEP_ALIVE")
        )

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        system: str | None = None,
        temperature: float = 0.7,
        format_json: bool = False,
        options: dict[str, Any] | None = None,
        keep_alive: str | None = None,
    ) -> str:
        """
        Send a chat completion request; return assistant message content.

        ``messages`` are Ollama-style: ``{"role": "user"|"assistant", "content": "..."}``.
        If ``system`` is set, it is prepended as a system message.

        ``options`` merges into Ollama's ``options`` object (e.g. ``num_predict`` to cap tokens,
        ``num_ctx`` for context size). ``keep_alive`` keeps the model loaded after the call
        (Ollama duration string, e.g. ``"30m"``).
        """
        opts: dict[str, Any] = dict(self.default_chat_options)
        opts["temperature"] = temperature
        if options:
            opts.update(options)

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": [],
            "stream": False,
            "options": opts,
        }
        if system:
            payload["messages"].append({"role": "system", "content": system})
        payload["messages"].extend(messages)
        if format_json:
            payload["format"] = "json"

        ka = keep_alive if keep_alive is not None else self.default_keep_alive
        if ka:
            payload["keep_alive"] = ka

        url = f"{self.base_url}/api/chat"
        sys_chars = len(system) if system else 0
        user_chars = sum(len(m.get("content") or "") for m in messages)
        if self.debug:
            print(
                f"[ollama] POST {url}\n"
                f"  model={self.model!r} temperature={temperature} format_json={format_json}\n"
                f"  timeout={self.timeout}s  system_chars={sys_chars} user_chars={user_chars}\n"
                f"  options={opts!r} keep_alive={ka!r}",
                flush=True,
            )
        t0 = time.monotonic()
        try:
            with httpx.Client(timeout=self.timeout) as client:
                if self.debug:
                    print("[ollama] request sent, waiting for response body...", flush=True)
                resp = client.post(url, json=payload)
                resp.raise_for_status()
                data = resp.json()
        except httpx.HTTPError as e:
            if self.debug:
                print(f"[ollama] HTTP error after {time.monotonic() - t0:.2f}s: {e}", flush=True)
            raise
        finally:
            if self.debug:
                elapsed = time.monotonic() - t0
                print(f"[ollama] round-trip {elapsed:.2f}s (until JSON parsed)", flush=True)

        msg = data.get("message") or {}
        content = msg.get("content")
        if not isinstance(content, str):
            raise RuntimeError(f"unexpected Ollama response: {data!r}")
        if self.debug:
            print(f"[ollama] assistant message length={len(content)} chars", flush=True)
        return content
