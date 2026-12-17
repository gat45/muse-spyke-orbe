"""Convert explicitly reviewed Soup ChatML/Alpaca rows into byte-lab JSONL."""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path

from loop import MAX_FILE_BYTES, MAX_ROWS, Row, clean_key, require


def read_jsonl(path: Path):
    with path.open('rb') as stream:
        raw = stream.read(MAX_FILE_BYTES + 1)
    require(len(raw) <= MAX_FILE_BYTES, 'file byte budget exceeded')
    rows = {i: json.loads(line) for i, line in enumerate(raw.decode('utf-8').splitlines(), 1)
            if line.strip()}
    require(0 < len(rows) <= MAX_ROWS, 'invalid row count')
    return rows, hashlib.sha256(raw).hexdigest()


def extract(obj: dict) -> tuple[str, str]:
    require(isinstance(obj, dict), 'expected object')
    if 'messages' in obj:
        messages = obj['messages']
        require(isinstance(messages, list) and len(messages) == 2
                and all(isinstance(m, dict) and set(m) == {'role', 'content'} for m in messages)
                and [m['role'] for m in messages] == ['user', 'assistant'],
                'only single-turn textual ChatML is supported')
        prompt, response = (m['content'] for m in messages)
    else:
        require('instruction' in obj and 'output' in obj, 'expected Alpaca or ChatML')
        instruction, extra, response = obj['instruction'], obj.get('input', ''), obj['output']
        require(isinstance(instruction, str) and isinstance(extra, str), 'invalid Alpaca prompt')
        prompt = instruction + ('\n' + extra if extra else '')
    require(all(isinstance(x, str) and x.strip() and len(x.encode()) <= 4096
                for x in (prompt, response)), 'invalid text')
    return prompt, response


def convert(source: Path, review: Path, out: Path) -> int:
    records, digest = read_jsonl(source)
    decisions, _ = read_jsonl(review)
    rows, seen = [], set()
    for decision in decisions.values():
        require(isinstance(decision, dict) and set(decision) == {
            'source_sha256', 'line', 'family', 'domain', 'reviewer'}, 'invalid review schema')
        require(decision['source_sha256'] == digest, 'review source hash mismatch')
        line = decision['line']
        require(type(line) is int and line in records and line not in seen, 'invalid or duplicate line')
        require(all(isinstance(decision[k], str) and decision[k].strip()
                    for k in ('family', 'domain', 'reviewer')), 'missing review metadata')
        prompt, response = extract(records[line])
        rows.append(Row(decision['family'], decision['domain'], prompt, response,
                        f"Soup sha256={digest} line={line} reviewer={decision['reviewer']}"))
        seen.add(line)
    require(len({clean_key(r.prompt) for r in rows}) == len(rows), 'duplicate prompt')
    with out.open('x', encoding='utf-8') as stream:
        for row in rows:
            stream.write(json.dumps(row.__dict__, ensure_ascii=False) + '\n')
    return len(rows)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('source', 'review', 'out'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    print(f'{convert(args.source, args.review, args.out)} reviewed rows imported')
