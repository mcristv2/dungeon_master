# Langflow multi-agent dungeon master

Personal project: learn [Langflow](https://www.langflow.org/) by building a voice-oriented tabletop assistant for **AD&D 2e** or **Palladium Rifts**, with one orchestrating Dungeon Master and specialist flows/tools.

## Session variables

Set at campaign/session bootstrap and passed into every flow invocation:

| Variable | Values | Purpose |
|----------|--------|---------|
| `game_system` | `adnd2e`, `rifts` | Switches prompts, PC/NPC schemas, RAG filters |
| `rules_mode` | `strict`, `balanced`, `narrative` | How procedural vs fluid the DM behaves |
| `campaign_id` | string | Ties saves to a campaign |
| `scene_id` | string (optional) | Current fiction location / beat |

## Architecture: orchestrator + specialists

The **Dungeon Master** is the main conversational agent. Other capabilities are **sub-flows** or **Python tools** the DM invokes with structured inputs and outputs.

| Capability | Role | Langflow pattern |
|------------|------|------------------|
| Dungeon Master | Scene framing, fairness, when to call mechanics | Agent + router + memory |
| PC generation | Build a PC from concept + level | Sub-flow → PC sheet JSON |
| PC image | Portrait from appearance | Tool → image API |
| NPC generation | Encounter-focused character | Sub-flow → NPC sheet JSON |
| NPC image | Token / portrait | Same image tool, NPC prompt template |
| Story generation | Beats, locations, hooks | Sub-flow → structured story pack |
| Act as NPC | In-character speech from sheet + voice notes | Sub-flow; sheet snapshot in, dialogue out |
| Story image | Scene illustration | Image tool, scene prompt template |
| Save game | Persist campaign | Python tool → writes `campaign_state` |
| Restore game | Load campaign | Python tool → returns state + summary for context |

**NPC actor:** receives a **frozen** NPC sheet for that utterance so voice and facts stay aligned. It does not override world facts; the DM remains authoritative.

## AD&D 2e vs Rifts (one graph, two modes)

- **Shared:** orchestration, save/load envelope, image pipeline, story-pack shape.
- **Per `game_system`:** system prompt fragments, generator prompts, PC/NPC field expectations, RAG metadata filter (`game_system` on every chunk).
- **Optional rules helper:** small sub-flow that answers mechanical questions via RAG; DM calls it when `rules_mode` is `strict` or when needed.

## Game state

Canonical document: **`schemas/campaign_state.schema.json`**. Save/load tools read and write this structure (versioned via `schema_version`). See `schemas/examples/campaign_state.example.json`.

## Voice and multiple PCs

- **Client:** speech-to-text; each request includes `speaker_character_id` (and optionally player label).
- **Langflow:** DM prompt includes who is speaking; per-PC recent lines can be loaded from state.
- **NPC speech:** NPC actor outputs text; the **voice client** runs TTS using **`voice_notes`** (accent, personality) for *what* is said and **`tts_voice_id`** for *who it sounds like* (see TTS section below).

## Text-to-speech: Coqui TTS / XTTS (open source)

**Engine:** [Coqui TTS](https://github.com/coqui-ai/TTS), using the **XTTS** family of models for **multi-speaker / voice-cloning-style** output from **reference audio** (and optionally language control). Everything can run **locally** (CPU or GPU); no cloud TTS subscription required.

**How this maps to campaign state**

| Field | Role with XTTS |
|--------|------------------|
| `voice_notes.accent` / `personality_cues` | Fed to the **LLM (NPC actor)** so **word choice and rhythm** match the character. XTTS does not “do accent” by itself; keep dialogue text aligned with these notes. |
| `voice_notes.tts_voice_id` | **Your** stable key for routing: e.g. path to a **reference `.wav`** (6–30 s clean speech), or a **registry id** your client resolves to a reference file / cached speaker embedding. One reference (or embedding) per distinct NPC voice. |

**Suggested client flow**

1. Resolve `tts_voice_id` → reference audio path (or precomputed conditioning).
2. Call XTTS with **text** (NPC line) + **reference audio** (and language if needed).
3. Play/write WAV (or stream) to the table.

**Install / research**

- Upstream install and model cards change over time; follow the repo’s **Installation** and **XTTS** docs: [https://github.com/coqui-ai/TTS](https://github.com/coqui-ai/TTS).
- Optional project file: **`requirements-tts.txt`** documents a pip-based install path; PyTorch/CUDA versions are machine-specific, so expect to adjust pins.

**Scope of this repo**

- Campaign state and validation stay in **`dungeon_master`** / **`schemas/`**. A small **TTS wrapper script or service** can be added later (e.g. `scripts/tts_speak.py` or a FastAPI sidecar) that reads `tts_voice_id` and calls Coqui; Langflow remains responsible only for producing **text** unless you embed TTS as a custom tool node.

## Langflow build order

1. DM + memory + local save/restore (one `game_system`).
2. RAG with tagged chunks; filter by `game_system`.
3. PC/NPC generator sub-flows; validate output against sheet conventions in `campaign_state`.
4. NPC actor sub-flow (accent/personality from `voice_notes`).
5. Image tool with templates (PC, NPC, story).
6. Story generator sub-flow.
7. Second system: duplicate prompt/schema/RAG for `rifts`; same wires.
8. Expose DM as HTTP API for the voice client.

## Rules modes (prompt tuning)

- **strict:** invoke rules helper / RAG often for consequential rulings; state procedure briefly.
- **balanced:** deep lookup on disputes or high stakes; otherwise reasonable defaults for the active system.
- **narrative:** default to one clear ruling and keep moving; combine rolls when it helps pace.

## Repository layout (this repo)

| Path | Purpose |
|------|---------|
| `docs/PLAN.md` | This document |
| `dungeon_master/` | Python package (`validate` module for schema checks) |
| `schemas/campaign_state.schema.json` | JSON Schema for save files |
| `schemas/examples/` | Example JSON matching the schema |
| `scripts/validate_state.py` | CLI entry (adds repo root to `sys.path`) |
| `tests/` | Pytest suite |
| `requirements.txt` | Runtime: `jsonschema` |
| `requirements-dev.txt` | Dev: pytest + runtime deps |
| `requirements-tts.txt` | Notes for optional Coqui TTS / XTTS install |
| `pytest.ini` | Pytest config (`pythonpath = .`) |

**Tests:** from repo root, `pip install -r requirements-dev.txt` then `pytest`.

Langflow flow exports or custom Python can live alongside later (e.g. `langflow/`, `tools/`).
