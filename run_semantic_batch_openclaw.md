# OpenClaw-native semantic batch workflow

This avoids external API keys and uses the existing OpenClaw runtime instead.

## Goal

Process `semantic_batch_sample.jsonl` through the current OpenClaw model/runtime, then save structured semantic outputs to local files.

## Approach

Use OpenClaw sessions/subagents to process the semantic prompts in small batches.

### Suggested execution pattern

1. Read `semantic_batch_sample.jsonl`
2. Split into small chunks, for example 5 to 10 scripts at a time
3. For each chunk, send a structured task to a sub-session asking for JSON-only outputs
4. Save the returned JSON objects into:
   - `strategy_semantic_catalog_sample.jsonl`
   - `strategy_semantic_catalog_sample.csv`
5. Review quality before scaling

## Why this is better here

- Uses the existing OpenClaw model access
- No vendor API key management
- Keeps execution inside your current assistant environment
- Easier to iterate on prompt/schema after inspecting early outputs

## Recommended next implementation

Build a small local helper that:
- reads the sample batch
- chunks it
- writes chunk files
- lets the main agent or subagents process each chunk

Then merge chunk outputs into a single semantic catalog.

## Important constraint

This is best done in small batches first. Full-corpus semantic parsing should only happen after validating consistency on the sample set.
