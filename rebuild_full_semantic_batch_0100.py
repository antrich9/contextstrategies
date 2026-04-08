#!/usr/bin/env python3
from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

rows = []
for path in sorted(Path('semantic_full_chunks').glob('chunk_*_output.json')):
    name = path.name
    if name < 'chunk_0001_output.json' or name > 'chunk_0100_output.json':
        continue
    rows.extend(json.loads(path.read_text(encoding='utf-8')))

Path('strategy_semantic_full_batch.jsonl').write_text(
    ''.join(json.dumps(row, ensure_ascii=False) + '\n' for row in rows),
    encoding='utf-8',
)
pd.DataFrame(rows).to_csv('strategy_semantic_full_batch.csv', index=False)
print(f'batch_rows {len(rows)}')
