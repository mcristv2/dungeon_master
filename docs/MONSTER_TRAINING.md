# Monster engine — separable training data

To import PDFs from `data/originals/` into chunk files this engine can read, run the pipeline in
[ORIGINALS_INGEST.md](ORIGINALS_INGEST.md) and `scripts/apply_derived_corpora.py`.

`dungeon_master.monster_engine.MonsterEngine` loads text from:

- `data/monsters/corpus/` — prose, example stat blocks, ecology tables
- `data/monsters/templates/` — JSON or text describing shapes you want the model to follow

Python code only defines the **JSON output contract** (see `monster_engine.MONSTER_JSON_INSTRUCTIONS`),
not the creative content.

## Workflow

1. Add or edit markdown in `corpus/` describing tone, power bands, and example monsters.
2. Add JSON templates under `templates/` for mechanical skeletons (optional but helps consistency).
3. Call `MonsterEngine(corpus_root, ollama_client).generate("...", game_system="adnd2e")`.
4. Persist results with `dungeon_master.persistence.save_monster(record, saves_dir)`.

## Saving and loading

```python
from pathlib import Path
from dungeon_master.config import MONSTERS_DATA_DIR, SAVES_DIR
from dungeon_master.monster_engine import MonsterEngine
from dungeon_master.ollama_client import OllamaClient
from dungeon_master.persistence import load_monster, save_monster

engine = MonsterEngine(MONSTERS_DATA_DIR, OllamaClient())
m = engine.generate("aquatic ambush predator for a sewer level", game_system="adnd2e")
path = save_monster(m, SAVES_DIR)
loaded = load_monster(m["monster_id"], SAVES_DIR)
```

## Validation

Generated documents should match `schemas/monster_record.schema.json` before long-term storage.
The generator may omit optional fields on weak models; re-prompt or post-process if needed.

## License and safety

Same guidance as rules: use your own words, OGL-safe stats, or licensed material you have permission
to store in your private corpus.
