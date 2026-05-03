#!/usr/bin/env python3
"""
Run a short tactical fight: 2 NPC agents vs 4 monsters, with DM narration each round.

Uses Ollama. For setup, one JSON roster call (faster than six separate generations).
"""

from __future__ import annotations

import argparse
import os
import random
import re
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from dungeon_master.config import (  # noqa: E402
    DEFAULT_OLLAMA_MODEL,
    DM_LORE_DIR,
    NPC_CORPUS_DIR,
    RULES_DATA_DIR,
)
from dungeon_master.dice import roll  # noqa: E402
from dungeon_master.dm_agent import DungeonMasterAgent  # noqa: E402
from dungeon_master.json_util import parse_json_object  # noqa: E402
from dungeon_master.npc_agent import NPCPlayerAgent  # noqa: E402
from dungeon_master.ollama_client import OllamaClient  # noqa: E402
from dungeon_master.rules_engine import RulesEngine  # noqa: E402
from dungeon_master.tts import TTSProcessor  # noqa: E402


class _OfflineDemoClient:
    """Rotating canned lines so DM/NPC calls work even when turns end early (no HTTP / Ollama)."""

    _POOL = (
        "The alley reeks of ozone and wet stone. Four shapes lurch from the rain—Brick and Asha "
        "tighten their line, breath steaming.",
        "Rain slicks the cobbles; steel whispers as stances shift and footing tries to betray you.",
        "Brick slams shield forward: 'Hold the mouth of the alley—nothing gets past.'",
        "Asha slips sideways, rapier weaving: 'Flank when I nod—make them pay for the mud.'",
        "The round ends in gasps and copper on the tongue; boots skid in runoff as the melee churns.",
        "The alley steadies. Survivors lean on wet brick, counting hurts—the rain keeps washing the stones.",
    )

    def __init__(self) -> None:
        self._i = 0
        self.model = "offline-demo"

    def chat(
        self,
        messages: list[dict[str, str]],
        *,
        system: str | None = None,
        temperature: float = 0.7,
        format_json: bool = False,
        **_: Any,
    ) -> str:
        if format_json:
            return '{"npcs":[],"monsters":[]}'
        pool = _OfflineDemoClient._POOL
        out = pool[self._i % len(pool)]
        self._i += 1
        return out


def _pick_hp(stats: Any) -> int:
    if isinstance(stats, dict):
        for k in ("hp", "HP", "hit_points", "hp_average"):
            v = stats.get(k)
            if isinstance(v, int):
                return max(1, v)
            if isinstance(v, str):
                m = re.search(r"(\d+)", v)
                if m:
                    return max(1, int(m.group(1)))
    return random.randint(10, 28)


def _pick_ac(stats: Any) -> int:
    if isinstance(stats, dict):
        for k in ("AC", "ac", "armor_class"):
            v = stats.get(k)
            if isinstance(v, int):
                return v
            if isinstance(v, str):
                m = re.search(r"(\d+)", v)
                if m:
                    return int(m.group(1))
    return 15


def _fallback_roster(game_system: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    npcs = [
        _fallback_npc("npc_brick", "Brick", game_system, "dwarven shield-fighter, gruff, protective"),
        _fallback_npc("npc_asha", "Asha", game_system, "human duelist, witty, rapier"),
    ]
    monsters = [
        _fallback_monster("m1", "Gutter-ghoul", game_system, 22, 14),
        _fallback_monster("m2", "Clubber Mang", game_system, 28, 12),
        _fallback_monster("m3", "Needle-rats", game_system, 18, 15),
        _fallback_monster("m4", "Rime-maw wolf", game_system, 26, 13),
    ]
    return npcs, monsters


def _fallback_npc(npc_id: str, name: str, game_system: str, summary: str) -> dict[str, Any]:
    return {
        "npc_id": npc_id,
        "name": name,
        "status": "active",
        "voice_notes": {
            "accent": "neutral",
            "personality_cues": "professional, combat-focused",
            "tts_voice_id": None,
        },
        "sheet": {
            "game_system": game_system,
            "summary": summary,
            "stats": {"hp": 26, "ac": 16},
            "inventory": [],
            "conditions": [],
            "extensions": {"class": "fighter", "level": 3},
        },
    }


def _fallback_monster(mid: str, name: str, game_system: str, hp: int, ac: int) -> dict[str, Any]:
    return {
        "monster_id": mid,
        "name": name,
        "game_system": game_system,
        "template_id": "fallback",
        "background": "A dangerous creature in the alley fight.",
        "statistics": {"hp": hp, "AC": ac},
        "abilities": ["pack tactics or brute force"],
        "tactics": "focus the weakest-looking foe",
        "treasure_notes": None,
    }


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


def _generate_roster_llm(client: OllamaClient, game_system: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    system = f"""You output ONLY valid JSON (no markdown). Shape:
{{
  "npcs": [
    {{
      "npc_id": "npc_brick",
      "name": "Brick",
      "status": "active",
      "voice_notes": {{"accent": "string", "personality_cues": "string", "tts_voice_id": null}},
      "sheet": {{
        "game_system": "{game_system}",
        "summary": "one line",
        "stats": {{"hp": 24, "ac": 16}},
        "inventory": [],
        "conditions": [],
        "extensions": {{}}
      }}
    }},
    {{ second distinct NPC }}
  ],
  "monsters": [ four distinct monsters with varied names; each has statistics hp and AC as integers ]
}}
Use game_system "{game_system}" on every sheet. Exactly 2 npcs and 4 monsters.
Monsters: include statistics object with integer hp (12-35) and AC (11-16)."""
    raw = client.chat(
        [
            {
                "role": "user",
                "content": (
                    "Create roster: dwarf shield-fighter Brick and human duelist Asha vs four urban horrors "
                    "in a rainy alley (beast, brute, swarm, elemental-ish wolf)."
                ),
            }
        ],
        system=system,
        temperature=0.55,
        format_json=True,
    )
    data = parse_json_object(raw)
    npcs = data.get("npcs") or []
    monsters = data.get("monsters") or []
    if len(npcs) != 2 or len(monsters) != 4:
        raise ValueError(f"roster size wrong: {len(npcs)} npcs, {len(monsters)} monsters")
    return npcs, monsters


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--game-system", default="dnd5e")
    ap.add_argument("--max-rounds", type=int, default=6)
    ap.add_argument(
        "--model",
        default=os.environ.get("OLLAMA_MODEL", "qwen3.6:latest"),
        help=f"default qwen3.6:latest or OLLAMA_MODEL (config default {DEFAULT_OLLAMA_MODEL})",
    )
    ap.add_argument("--timeout", type=float, default=720.0, help="Ollama HTTP timeout seconds")
    ap.add_argument(
        "--fixtures-only",
        action="store_true",
        help="skip LLM roster generation (instant setup)",
    )
    ap.add_argument(
        "--use-lore",
        action="store_true",
        help="inject sampled PDF-derived lore into DM prompts (slower; off by default for reliability)",
    )
    ap.add_argument(
        "--offline",
        action="store_true",
        help="no Ollama: fixture roster + canned DM/NPC lines (smoke test)",
    )
    ap.add_argument(
        "--base-url",
        default=None,
        help="Ollama base URL (default: OLLAMA_BASE_URL / config)",
    )
    ap.add_argument(
        "--num-predict",
        type=int,
        default=None,
        metavar="N",
        help="Ollama num_predict (e.g. 256); caps tokens per call for faster short replies",
    )
    ap.add_argument(
        "--keep-alive",
        default=None,
        metavar="DURATION",
        help='Ollama keep_alive (e.g. 30m) so the model stays loaded between many battle calls',
    )
    ap.add_argument(
        "-v",
        "--verbose",
        action="store_true",
        help="Ollama debug logging (OLLAMA_DEBUG)",
    )
    args = ap.parse_args()

    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (OSError, ValueError):
            pass

    game_system = args.game_system

    if args.offline:
        client = _OfflineDemoClient()
        print("Offline demo mode (no Ollama).", flush=True)
    else:
        os.environ["OLLAMA_MODEL"] = args.model
        default_opts: dict[str, Any] = {}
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
            print(f"  num_predict={args.num_predict}", flush=True)
        if args.keep_alive:
            print(f"  keep_alive={args.keep_alive!r}", flush=True)

    rules = RulesEngine(RULES_DATA_DIR, client=None if args.offline else client)
    lore = _lore_dirs(game_system) if args.use_lore else []
    _ = NPC_CORPUS_DIR  # optional corpus; rules engine still uses full rules tree on consult

    dm = DungeonMasterAgent(
        client,
        personality={
            "tone": "cinematic, clear stakes",
            "verbal_tics": "present tense; name combatants by name",
            "pacing": "short beats; keep math legible",
            "tts_delivery_cues": "crisp for blows",
            "dm_tts_voice_id": None,
        },
        rules_engine=rules,
        tts=TTSProcessor("noop", output_dir=REPO_ROOT / "saves" / "tts_demo"),
        game_system=game_system,
        rules_mode="balanced",
        lore_corpus_dirs=lore if lore else None,
        lore_context_chars=4000,
        lore_sample_max_files=24 if lore else None,
    )

    if not args.offline:
        print(f"Using Ollama model: {args.model} (timeout {args.timeout}s)", flush=True)
    print("--- Setup: roster (2 NPCs, 4 monsters) ---", flush=True)

    if args.offline:
        npc_records, monsters = _fallback_roster(game_system)
        print("  Using fixture roster (offline).", flush=True)
    elif args.fixtures_only:
        npc_records, monsters = _fallback_roster(game_system)
        print("  Using fixture roster.", flush=True)
    else:
        try:
            npc_records, monsters = _generate_roster_llm(client, game_system)
            print("  LLM roster OK.", flush=True)
        except Exception as e:
            print(f"  LLM roster failed ({e}); using fixtures.", flush=True)
            npc_records, monsters = _fallback_roster(game_system)

    npc_state = []
    for rec in npc_records:
        st = rec.get("sheet") or {}
        stats = st.get("stats") or {}
        hp = int(stats.get("hp", _pick_hp(stats)))
        ac = int(stats.get("ac", _pick_ac(stats)))
        npc_state.append({"rec": rec, "hp": hp, "max_hp": hp, "ac": ac})

    mon_state = []
    for m in monsters:
        stats = m.get("statistics") or {}
        hp = int(stats.get("hp", _pick_hp(stats)))
        ac = int(stats.get("AC", stats.get("ac", _pick_ac(stats))))
        mon_state.append({"rec": m, "hp": hp, "max_hp": hp, "ac": ac, "alive": True})

    tts = TTSProcessor("noop", output_dir=REPO_ROOT / "saves" / "tts_demo")
    npc_agents = [NPCPlayerAgent(ns["rec"], client, tts) for ns in npc_state]

    def scene_summary() -> str:
        parts = []
        for ns in npc_state:
            if ns["hp"] > 0:
                parts.append(f"{ns['rec']['name']}: {ns['hp']}/{ns['max_hp']} HP, AC {ns['ac']}")
        for i, ms in enumerate(mon_state):
            if ms["alive"] and ms["hp"] > 0:
                parts.append(f"{ms['rec'].get('name', f'M{i+1}')}: {ms['hp']}/{ms['max_hp']} HP, AC {ms['ac']}")
        return "; ".join(parts)

    print("\n========== BATTLE START ==========", flush=True)
    intro, _ = dm.narrate(
        "Open a short battle in a rain-slick alley: two allies face four threats. "
        f"Three sentences max. Combatants: {scene_summary()}",
        speak=False,
    )
    print(f"[DM — setup]\n{intro}\n", flush=True)

    rnd = random.Random(42)
    for r in range(1, args.max_rounds + 1):
        living_m = [i for i, ms in enumerate(mon_state) if ms["alive"] and ms["hp"] > 0]
        living_n = [i for i, ns in enumerate(npc_state) if ns["hp"] > 0]
        if not living_m or not living_n:
            break

        print(f"\n---------- ROUND {r} ----------", flush=True)
        ctx = scene_summary()

        beat, _ = dm.narrate(
            f"Round {r} begins. Combatants: {ctx}. One sentence of atmosphere.",
            session_context=ctx,
            speak=False,
        )
        print(f"[DM — round {r} opening]\n{beat}", flush=True)

        round_log: list[str] = []

        for agent, ns in zip(npc_agents, npc_state):
            if ns["hp"] <= 0:
                continue
            tgt_i = living_m[0]
            tgt = mon_state[tgt_i]["rec"].get("name", f"foe {tgt_i+1}")
            q = (
                f"Round {r}. Situation: {ctx}. Your turn—one target (suggest {tgt}), "
                "one attack or maneuver. Max two short sentences, in character."
            )
            speech, _ = agent.respond(q, scene_context=ctx, speak=False)
            print(f"[{ns['rec']['name']}]\n{speech}", flush=True)

            atk = roll("1d20+5", rng=rnd)
            dmg_roll = roll("1d8+3", rng=rnd)
            hit = atk.total >= mon_state[tgt_i]["ac"]
            line = (
                f"{ns['rec']['name']} vs {tgt}: {atk.summary} → "
                f"{'HIT' if hit else 'MISS'}; dmg {dmg_roll.summary if hit else '—'}"
            )
            if hit:
                mon_state[tgt_i]["hp"] -= dmg_roll.total
                line += f" → {tgt} {max(0, mon_state[tgt_i]['hp'])} HP"
                if mon_state[tgt_i]["hp"] <= 0:
                    mon_state[tgt_i]["alive"] = False
                    line += " (falls)"
            round_log.append(line)
            print(f"  [mechanics] {line}", flush=True)
            living_m = [i for i, ms in enumerate(mon_state) if ms["alive"] and ms["hp"] > 0]
            if not living_m:
                break

        for i in list(living_m):
            ms = mon_state[i]
            if ms["hp"] <= 0 or not ms["alive"]:
                continue
            candidates = [j for j, ns in enumerate(npc_state) if ns["hp"] > 0]
            if not candidates:
                break
            j = rnd.choice(candidates)
            ns = npc_state[j]
            atk = roll("1d20+4", rng=rnd)
            dmg = roll("1d6+2", rng=rnd)
            hit = atk.total >= ns["ac"]
            mname = ms["rec"].get("name", f"monster {i+1}")
            line = f"{mname} vs {ns['rec']['name']}: {atk.summary} → {'HIT' if hit else 'MISS'}"
            if hit:
                ns["hp"] -= dmg.total
                line += f"; {dmg.summary} → {ns['rec']['name']} {max(0, ns['hp'])} HP"
            round_log.append(line)
            print(f"  [monster] {line}", flush=True)

        wrap, _ = dm.narrate(
            "Round recap for players: 2–3 sentences. Mention blood, rain, footing. "
            f"Mechanics: {' | '.join(round_log)}",
            session_context=scene_summary(),
            speak=False,
        )
        print(f"[DM — round {r} summary]\n{wrap}", flush=True)

    print("\n========== RESOLUTION ==========", flush=True)
    fin, _ = dm.narrate(
        f"End fight. Final: {scene_summary()}. Who is standing, what did it cost? Two sentences.",
        speak=False,
    )
    print(fin, flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
