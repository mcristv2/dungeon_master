# Training the rules assistant (data-only path)

For bulk imports from PDFs under `data/originals/`, see [ORIGINALS_INGEST.md](ORIGINALS_INGEST.md).

The **rules engine** (`dungeon_master.rules_engine.RulesEngine`) never embeds rule text in Python.
It reads markdown and `.txt` files from disk and passes retrieved excerpts to the model (or returns
them verbatim if no LLM is configured).

## Directory layout

```
data/rules/
  adnd2e/     # one file or many; any depth
  rifts/
```

Set `game_system` to `adnd2e` or `rifts` when calling `answer()`; the engine loads only that
subfolder.

## Authoring corpus files

1. **Split by topic** — smaller files improve retrieval (e.g. `combat.md`, `saving_throws.md`).
2. **Use clear headings** — keyword overlap drives the cheap default retriever; synonyms help.
3. **Stay license-safe** — paste **your** summaries, OGL/SRD excerpts where applicable, or
   paraphrases. Do not commit full copyrighted books.
4. **House rules** — put them in clearly named files (`house_combat.md`) so the model can cite your table.

## Retrieval and “training”

There is **no fine-tuning step** in this repository: “training” means **maintaining the corpus**.
Optional future work: export chunks with embeddings to a vector DB; swap `select_context` for
semantic search without changing save formats.

## Offline / CI

If you construct `RulesEngine(corpus_root, client=None)`, `answer()` returns corpus excerpts only
(no HTTP). Useful for tests and air-gapped prep.

## Environment

- `OLLAMA_BASE_URL` — default `http://steambox:11434`
- `OLLAMA_MODEL` — e.g. `llama3.2`
- `DM_DATA_DIR` — override root for `data/` (optional)

## Smoke test (with Ollama running)

```python
from pathlib import Path
from dungeon_master.config import RULES_DATA_DIR
from dungeon_master.ollama_client import OllamaClient
from dungeon_master.rules_engine import RulesEngine

engine = RulesEngine(RULES_DATA_DIR, client=OllamaClient())
print(engine.answer("How do we roll initiative?", game_system="adnd2e", rules_mode="strict"))
```
