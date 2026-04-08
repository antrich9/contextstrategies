Process the 5 items in `semantic_chunks/chunk_001.json`.

For each item:
- read the embedded `prompt` field carefully
- return exactly one JSON object matching the semantic schema
- do not add markdown fences
- do not omit the `script_id`

Return the final result as a JSON array of 5 objects, in the same order as the input items.

Quality bar:
- prefer code behavior over names/comments
- be conservative when uncertain
- use concise normalized labels
- include confidence as a number between 0 and 1
