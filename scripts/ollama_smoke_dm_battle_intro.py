#!/usr/bin/env python3
r"""
Single Ollama request matching play_short_combat_game.py's first DM narrate (battle intro).

Examples (from repo root)::

  python scripts/ollama_smoke_dm_battle_intro.py
  python scripts/ollama_smoke_dm_battle_intro.py -v
  python scripts/ollama_smoke_dm_battle_intro.py --num-predict 192 --keep-alive 30m
  python scripts/ollama_smoke_dm_battle_intro.py --model llama3.2 --timeout 120 --probe-timeout 0
"""

from __future__ import annotations

import argparse
import os
import sys
import time
from pathlib import Path

import httpx

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from dungeon_master.config import (  # noqa: E402
    DEFAULT_OLLAMA_MODEL,
    DM_LORE_DIR,
    RULES_DATA_DIR,
)
from dungeon_master.dm_agent import DungeonMasterAgent  # noqa: E402
from dungeon_master.ollama_client import OllamaClient  # noqa: E402
from dungeon_master.rules_engine import RulesEngine  # noqa: E402
from dungeon_master.tts import TTSProcessor  # noqa: E402


# Matches fixture roster stats from play_short_combat_game._fallback_roster (any game_system).
_FIXTURE_SCENE_SUMMARY = (
    "Brick: 26/26 HP, AC 16; Asha: 26/26 HP, AC 16; "
    "Gutter-ghoul: 22/22 HP, AC 14; Clubber Mang: 28/28 HP, AC 12; "
    "Needle-rats: 18/18 HP, AC 15; Rime-maw wolf: 26/26 HP, AC 13"
)


def _lore_dirs(game_system: str) -> list[Path]:
    dirs: list[Path] = []
    for p in (
        DM_LORE_DIR / game_system / "ingested",
        RULES_DATA_DIR / game_system / "ingested",
        RULES_DATA_DIR / game_system,
    ):
        if p.is_dir():
            dirs.append(p)
    seen: set[str] = set()
    out: list[Path] = []
    for d in dirs:
        k = str(d.resolve())
        if k not in seen:
            seen.add(k)
            out.append(d)
    return out


def _log(msg: str) -> None:
    ts = time.strftime("%H:%M:%S")
    print(f"[{ts}] {msg}", flush=True)


def _snippet(label: str, text: str, head: int, tail: int) -> None:
    n = len(text)
    if n <= head + tail + 3:
        print(f"--- {label} ({n} chars) ---\n{text}\n", flush=True)
        return
    h = text[:head]
    t = text[-tail:] if tail else ""
    print(
        f"--- {label} ({n} chars; showing first {head} and last {tail}) ---\n"
        f"{h}\n…\n{t}\n",
        flush=True,
    )


def _probe_tags(base_url: str, timeout: float) -> None:
    url = f"{base_url.rstrip('/')}/api/tags"
    _log(f"probe GET {url} (timeout {timeout}s)")
    try:
        r = httpx.get(url, timeout=timeout)
        r.raise_for_status()
        data = r.json()
        models = data.get("models") if isinstance(data, dict) else None
        n = len(models) if isinstance(models, list) else 0
        _log(f"probe OK: /api/tags returned JSON ({n} models listed)")
        if models and isinstance(models, list):
            names = []
            for m in models[:12]:
                if isinstance(m, dict) and m.get("name"):
                    names.append(str(m["name"]))
            if names:
                _log("sample model names: " + ", ".join(names) + (" …" if n > len(names) else ""))
    except Exception as e:
        _log(f"probe FAILED (server unreachable or error): {type(e).__name__}: {e}")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--game-system", default="dnd5e")
    ap.add_argument(
        "--model",
        default=os.environ.get("OLLAMA_MODEL", "qwen3.6:latest"),
        help=f"default qwen3.6:latest or OLLAMA_MODEL (config default {DEFAULT_OLLAMA_MODEL})",
    )
    ap.add_argument("--timeout", type=float, default=720.0, help="Ollama HTTP timeout (seconds)")
    ap.add_argument(
        "--base-url",
        default=None,
        help="Ollama base URL (default: env OLLAMA_BASE_URL / config)",
    )
    ap.add_argument(
        "--use-lore",
        action="store_true",
        help="same as play_short_combat_game --use-lore (samples corpus into system prompt)",
    )
    ap.add_argument(
        "--scene",
        default=_FIXTURE_SCENE_SUMMARY,
        help="combatant summary line (default: fixture roster summary)",
    )
    ap.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="log prompt sizes, snippets, and Ollama client debug (or set OLLAMA_DEBUG=1)",
    )
    ap.add_argument(
        "--probe-timeout",
        type=float,
        default=8.0,
        help="seconds for GET /api/tags before the chat request (0 to skip)",
    )
    ap.add_argument(
        "--num-predict",
        type=int,
        default=None,
        metavar="N",
        help="Ollama num_predict: max new tokens (try 128–256 for short DM lines; lower is usually faster)",
    )
    ap.add_argument(
        "--keep-alive",
        default=None,
        metavar="DURATION",
        help='Ollama keep_alive for this client (e.g. 30m, -1). Speeds later calls if the model stays loaded. '
        "Also set OLLAMA_KEEP_ALIVE on the server or pass here.",
    )
    args = ap.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (OSError, ValueError):
            pass

    os.environ["OLLAMA_MODEL"] = args.model
    default_opts: dict = {}
    if args.num_predict is not None:
        default_opts["num_predict"] = args.num_predict
    client = OllamaClient(
        base_url=args.base_url,
        model=args.model,
        timeout=args.timeout,
        debug=args.verbose,
        default_chat_options=default_opts if default_opts else None,
        default_keep_alive=args.keep_alive,
    )
    if args.num_predict is not None:
        _log(f"using num_predict={args.num_predict} (smaller → faster for short answers)")
    if args.keep_alive:
        _log(f"using keep_alive={args.keep_alive!r} (reduces reload wait on subsequent requests)")
    game_system = args.game_system
    lore = _lore_dirs(game_system) if args.use_lore else []

    if args.probe_timeout > 0:
        _probe_tags(client.base_url, args.probe_timeout)

    dm = DungeonMasterAgent(
        client,
        personality={
            "tone": "cinematic, clear stakes",
            "verbal_tics": "present tense; name combatants by name",
            "pacing": "short beats; keep math legible",
            "tts_delivery_cues": "crisp for blows",
            "dm_tts_voice_id": None,
        },
        rules_engine=RulesEngine(RULES_DATA_DIR, client=client),
        tts=TTSProcessor("noop", output_dir=REPO_ROOT / "saves" / "tts_demo"),
        game_system=game_system,
        rules_mode="balanced",
        lore_corpus_dirs=lore if lore else None,
        lore_context_chars=4000,
        lore_sample_max_files=24 if lore else None,
    )

    user_msg = (
        "Open a short battle in a rain-slick alley: two allies face four threats. "
        f"Three sentences max. Combatants: {args.scene}"
    )

    _log(f"target POST {client.base_url}/api/chat  model={args.model!r}  httpx timeout={args.timeout}s")
    _log("building DM prompts (no network yet)…")
    t_build = time.monotonic()
    system_prompt, user_prompt = dm.narrate_prompts(user_msg)
    _log(
        f"prompts ready in {time.monotonic() - t_build:.3f}s — "
        f"system {len(system_prompt)} chars, user {len(user_prompt)} chars"
    )
    if args.verbose:
        _snippet("system prompt", system_prompt, head=600, tail=400)
        _snippet("user message", user_prompt, head=len(user_prompt), tail=0)

    _log(
        "calling dm.narrate → Ollama /api/chat (blocks until full response or timeout; Ctrl+C aborts client wait)"
    )
    try:
        intro, _audio = dm.narrate(user_msg, speak=False)
    except KeyboardInterrupt:
        print(
            "\nInterrupted during Ollama request. "
            "The server may still be generating; check `ollama ps` / GPU on the host. "
            "Typical causes: model load, queue, or network stall reading the response.",
            flush=True,
        )
        return 130

    print("--- assistant reply ---", flush=True)
    print(intro, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
