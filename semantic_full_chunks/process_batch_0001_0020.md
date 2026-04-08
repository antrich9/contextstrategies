Process semantic full-rollout chunk files chunk_0001.json through chunk_0020.json in /home/guiuser/.openclaw/workspace-secondary/semantic_full_chunks.

For each chunk file:
- read the JSON array
- for each item, read the embedded `prompt` field carefully
- return exactly one JSON object matching the semantic schema
- preserve input order
- save the final JSON array to a same-numbered output file, for example:
  - chunk_0001_output.json
  - chunk_0002_output.json
  - ...
  - chunk_0020_output.json

Requirements:
- no markdown fences
- no extra commentary inside output files
- confidence must be a number between 0 and 1
- be conservative when code is truncated or ambiguous
- prefer actual code behavior over names/comments

When all output files are written, report back briefly with how many chunk outputs were completed.
