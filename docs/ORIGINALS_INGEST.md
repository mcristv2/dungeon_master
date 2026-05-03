# Ingesting `data/originals` into agent training corpora

`data/originals/` is **gitignored** and must never be modified by tooling. Treat it as read-only
source material (PDFs, EPUBs, plain text, or zip-of-text). A long file copy can take tens of
minutes; the ingest script is safe to re-run and skips files whose SHA-256 matches the last run.

## Outputs (also gitignored by default)

All generated material goes to `data/derived/`:

| Path | Purpose |
|------|---------|
| `manifest.json` | Per-file hash, chunk counts, image counts, last error |
| `by_agent/<agent>/<game_system>/` | Markdown chunks with YAML front matter (rules, monsters, npcs, dm_lore) |
| `images/<doc_slug>/` | Binary images extracted from PDFs |
| `image_index.jsonl` | One JSON object per image (path, source, page) for future vision pipelines |

`game_system` is inferred from the relative path (e.g. `DandD 5E` → `dnd5e`, `3.5e` → `dnd35`) or
set explicitly in `data/ingest_routing.yaml`.

## Install parsers

```bash
pip install -r requirements-ingest.txt
```

(`PyYAML` is already in the main `requirements.txt`; ingest adds PyMuPDF, EPUB helpers, etc.)

## Run ingest

Once:

```bash
python scripts/ingest_originals.py
```

While new PDFs are still copying (retry locked files automatically):

```bash
python scripts/ingest_originals.py --watch 120
```

Options:

- `--originals` / `--derived` — override directories
- `--routing path/to.yaml` — defaults to `data/ingest_routing.yaml` when present
- `--force` — ignore manifest and reprocess everything
- `--chunk-size` / `--chunk-overlap` — retrieval chunking
- `--shard-every N` — create `part_XXX/` subfolders every *N* chunks (keeps single-agent folders smaller)

## Routing and “new agents”

`data/ingest_routing.yaml` lists `path_rules` (substring match on the relative path). Each rule can
set `agents` and `game_system`. Default agents are `rules` and `dm_lore`.

To add a **new specialist agent** (e.g. `magic_items`):

1. Add a YAML rule or default agent name.
2. Map it in `scripts/apply_derived_corpora.py` (`dest_for_agent`).
3. Point any new runtime code at the synced corpus directory.

Large libraries automatically fan out into `part_XXX/` shards when `--shard-every` is set; each
shard is still under the same logical agent for retrieval.

## Sync into engines

The Python agents load markdown from `data/rules/<system>/`, `data/monsters/corpus/`, etc. After
ingest, copy derived text into those trees:

```bash
python scripts/apply_derived_corpora.py
```

This writes to e.g. `data/rules/dnd5e/ingested/…`, `data/monsters/corpus/dnd5e/ingested/…`,
`data/npcs/corpus/ingested/<system>/…`, `data/dm_lore/<system>/ingested/…`.

Point `DungeonMasterAgent` lore retrieval at `data/dm_lore/<system>/ingested` via
`lore_corpus_dirs=[ DM_LORE_DIR / "dnd5e" / "ingested" ]` (or the whole `dm_lore/<system>` tree).

Use `RulesEngine(RULES_DATA_DIR, client=…)` with `game_system="dnd5e"` once those folders exist.

## Images and future multimodal tools

`image_index.jsonl` references files under `data/derived/images/`. Vision or image-generation
pipelines can join these paths with PDF page metadata when you add tools; nothing is uploaded by
default.

## Export for true fine-tuning (optional)

The main project assumes **RAG-style** corpora. For full model fine-tuning, export flattened text:

```bash
python scripts/export_training_jsonl.py --out build/rules_dnd5e.jsonl --agent rules --game-system dnd5e
```

Feed the JSONL to your trainer (e.g. `text` field per line). Licensing and redistribution of
derived text remain your responsibility.

## Copyright

Only you should run ingest on material you have the right to process. Generated excerpts live in
`data/derived/`, which is gitignored so they are not pushed accidentally.
