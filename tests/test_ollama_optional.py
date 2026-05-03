"""Live Ollama checks; opt-in via OLLAMA_LIVE=1."""

from __future__ import annotations

import os

import pytest

from dungeon_master.ollama_client import OllamaClient


@pytest.mark.skipif(
    os.environ.get("OLLAMA_LIVE") != "1",
    reason="Set OLLAMA_LIVE=1 to run against your Ollama server",
)
def test_ollama_roundtrip():
    client = OllamaClient()
    reply = client.chat(
        [{"role": "user", "content": "Reply with exactly: pong"}],
        system="Be terse.",
        temperature=0,
    )
    assert "pong" in reply.lower()
