"""Bounded offline hard-label distillation for the French byte-MLP laboratory.

No network, no automatic device actions, no changes to the historical weights.
A teacher's JSONL must be independently reviewed before this program consumes it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
import unicodedata

import numpy as np

MAX_ROWS = 10_000
MAX_FILE_BYTES = 16 * 1024 * 1024
MAX_TOTAL_TARGETS = 2_000_000
MAX_ROUNDS = 8
CONTEXT = 8


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def clean_key(text: str) -> str:
    return ' '.join(unicodedata.normalize('NFKC', text).casefold().split())


@dataclass(frozen=True)
class Row:
    family: str
    domain: str
    prompt: str
    response: str
    provenance: str


def load_rows(path: Path) -> tuple[list[Row], str]:
    with path.open('rb') as stream:
        raw = stream.read(MAX_FILE_BYTES + 1)
    require(len(raw) <= MAX_FILE_BYTES, 'dataset exceeds byte budget')
    rows = []
    for number, line in enumerate(raw.decode('utf-8').splitlines(), 1):
        if not line.strip():
            continue
        obj = json.loads(line)
        require(isinstance(obj, dict) and set(obj) == set(Row.__annotations__),
                f'row {number}: expected exact row schema')
        require(all(isinstance(value, str) and value.strip() for value in obj.values()),
                f'row {number}: expected nonempty strings')
        require(len(obj['prompt'].encode()) <= 4096 and len(obj['response'].encode()) <= 4096,
                f'row {number}: example too large')
        rows.append(Row(**obj))
        require(len(rows) <= MAX_ROWS, 'dataset exceeds row budget')
    require(bool(rows), 'empty dataset')
    require(len({clean_key(row.prompt) for row in rows}) == len(rows), 'duplicate prompt')
    return rows, hashlib.sha256(raw).hexdigest()


def validate_splits(groups: list[list[Row]]) -> None:
    families, prompts = set(), set()
    targets = 0
    for rows in groups:
        require(bool(rows), 'empty split')
        split_families = {clean_key(row.family) for row in rows}
        split_prompts = {clean_key(row.prompt) for row in rows}
        require(len(split_prompts) == len(rows), 'duplicate prompt in split')
        require(not families & split_families, 'family overlap between splits')
        require(not prompts & split_prompts, 'prompt overlap between splits')
        families.update(split_families)
        prompts.update(split_prompts)
        targets += sum(len(row.response.encode('utf-8')) + 1 for row in rows)
    require(targets <= MAX_TOTAL_TARGETS, 'total target byte budget exceeded')


def pairs(rows: list[Row]) -> np.ndarray:
    windows = []
    for row in rows:
        prefix = (row.prompt + '\n').encode('utf-8')[-CONTEXT:].rjust(CONTEXT, b' ')
        text = prefix + row.response.encode('utf-8') + b'\n'
        sequence = np.frombuffer(text, dtype=np.uint8)
        windows.append(np.lib.stride_tricks.sliding_window_view(sequence, CONTEXT + 1))
    return np.concatenate(windows).astype(np.int32)


class Student:
    """Historical 25,600-parameter topology; fresh state, not imported weights."""
    def __init__(self, seed: int = 0) -> None:
        rng = np.random.default_rng(seed)
        self.arrays = [rng.normal(0, .1, shape).astype(np.float32)
                       for shape in ((256, 12), (96, 64), (64, 256))]

    def copy(self) -> Student:
        clone = Student()
        clone.arrays = [array.copy() for array in self.arrays]
        return clone

    def fingerprint(self) -> str:
        return hashlib.sha256(b''.join(array.astype('<f4').tobytes()
                                      for array in self.arrays)).hexdigest()

    def save(self, path: Path) -> None:
        # Never overwrite a historical checkpoint.
        with path.open('xb') as stream:
            np.savez(stream, embedding=self.arrays[0], hidden=self.arrays[1],
                     output=self.arrays[2])

    @classmethod
    def load(cls, path: Path) -> Student:
        model = cls()
        with np.load(path, allow_pickle=False) as archive:
            require(set(archive.files) == {'embedding', 'hidden', 'output'},
                    'invalid checkpoint fields')
            arrays = [archive[key] for key in ('embedding', 'hidden', 'output')]
        require(all(a.shape == b.shape and a.dtype == np.float32
                    and np.isfinite(a).all() for a, b in zip(arrays, model.arrays)),
                'invalid checkpoint shape, dtype or values')
        model.arrays = arrays
        return model

    def forward(self, batch: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        emb, hidden, output = self.arrays
        features = emb[batch[:, :CONTEXT]].reshape(-1, 96)
        state = np.tanh(features @ hidden)
        logits = state @ output
        prob = np.exp(logits - logits.max(axis=1, keepdims=True))
        prob /= prob.sum(axis=1, keepdims=True)
        return features, state, prob

    def fit(self, rows: list[Row], *, seed: int, epochs: int) -> None:
        require(1 <= epochs <= 5, 'epoch budget must be 1..5')
        data = pairs(rows)
        rng = np.random.default_rng(seed)
        moment = [np.zeros_like(param) for param in self.arrays]
        second = [np.zeros_like(param) for param in self.arrays]
        step = 0
        for _ in range(epochs):
            for offset in range(0, len(data), 256):
                if offset == 0:
                    rng.shuffle(data)
                batch = data[offset:offset + 256]
                emb, hidden, output = self.arrays
                features, state, grad = self.forward(batch)
                grad[np.arange(len(batch)), batch[:, -1]] -= 1
                grad /= len(batch)
                state_grad = (grad @ output.T) * (1 - state * state)
                emb_grad = np.zeros_like(emb)
                np.add.at(emb_grad, batch[:, :CONTEXT],
                          (state_grad @ hidden.T).reshape(-1, CONTEXT, 12))
                step += 1
                for param, m, v, g in zip(self.arrays, moment, second,
                                        (emb_grad, features.T @ state_grad, state.T @ grad)):
                    m *= .9
                    m += .1 * g
                    v *= .999
                    v += .001 * g * g
                    param -= .004 * m / (1 - .9 ** step) / (np.sqrt(v / (1 - .999 ** step)) + 1e-8)
        require(all(np.isfinite(param).all() for param in self.arrays), 'nonfinite model')

    def evaluate(self, rows: list[Row]) -> dict[str, dict[str, float | int]]:
        scores = {}
        for domain in sorted({row.domain for row in rows}):
            data = pairs([row for row in rows if row.domain == domain])
            loss, count = 0., 0
            for offset in range(0, len(data), 256):
                batch = data[offset:offset + 256]
                probs = self.forward(batch)[2]
                chosen = probs[np.arange(len(batch)), batch[:, -1]]
                require(bool(np.isfinite(chosen).all()) and bool((chosen > 0).all()),
                        'nonfinite or zero evaluation probability')
                loss -= float(np.log2(chosen.astype(np.float64)).sum())
                count += int((probs.argmax(axis=1) == batch[:, -1]).sum())
            scores[domain] = {'bits_per_byte': loss / len(data),
                              'top1': count / len(data), 'targets': len(data)}
        return scores


def gate(original: dict, parent: dict, candidate: dict, *, min_gain: float = .01,
         loss_tolerance: float = .03, accuracy_tolerance: float = .01) -> tuple[bool, list[str]]:
    require(bool(parent) and set(original) == set(parent) == set(candidate), 'domain mismatch')
    for scores in (original, parent, candidate):
        for domain, score in scores.items():
            require(np.isfinite([score['bits_per_byte'], score['top1']]).all()
                    and 0 <= score['top1'] <= 1 and score['bits_per_byte'] >= 0
                    and score['targets'] == parent[domain]['targets'] > 0,
                    'invalid score or target count')
    failures = []
    gain = sum(parent[d]['bits_per_byte'] - candidate[d]['bits_per_byte'] for d in parent) / len(parent)
    if gain < min_gain:
        failures.append('no macro improvement')
    for domain in parent:
        for label, reference in (('original', original), ('parent', parent)):
            if candidate[domain]['bits_per_byte'] > reference[domain]['bits_per_byte'] + loss_tolerance:
                failures.append(f'{domain}: {label} loss regression')
            if candidate[domain]['top1'] + accuracy_tolerance < reference[domain]['top1']:
                failures.append(f'{domain}: {label} accuracy regression')
    return not failures, failures


def run(anchor: list[Row], dev: list[Row], test: list[Row], rounds: list[list[Row]], *,
        seed: int = 0, epochs: int = 2) -> tuple[Student, dict]:
    require(1 <= len(rounds) <= MAX_ROUNDS, 'round budget must be 1..8')
    validate_splits([anchor, dev, test, *rounds])
    require({row.domain for row in test} == {row.domain for row in dev}, 'test domains differ')
    parent = Student(seed)
    parent.fit(anchor, seed=seed, epochs=epochs)
    baseline = parent.copy()
    original = parent.evaluate(dev)
    initial_hash = parent.fingerprint()
    parent_score = original
    replay = list(anchor)
    history = []
    for step, teacher_rows in enumerate(rounds, 1):
        # Every accepted candidate keeps original anchors and prior admitted data.
        candidate = parent.copy()
        candidate.fit(replay + teacher_rows, seed=seed + step, epochs=epochs)
        score = candidate.evaluate(dev)
        accept, why = gate(original, parent_score, score)
        history.append({'round': step, 'parent': parent.fingerprint(),
                        'candidate': candidate.fingerprint(), 'accepted': accept,
                        'reasons': why, 'dev': score})
        if not accept:
            break  # plateau/regression: do not recycle the rejected data or weights
        parent, parent_score = candidate, score
        replay.extend(teacher_rows)
    # Final holdout is read for metrics only, after candidate selection ends.
    original_test = baseline.evaluate(test)
    final_test = parent.evaluate(test)
    changed = parent.fingerprint() != initial_hash
    qualified, test_reasons = gate(original_test, original_test, final_test) if changed else (False, ['no admitted candidate'])
    # Do not export the candidate if it fails the one-time independent check.
    candidate_hash = parent.fingerprint()
    if not qualified:
        parent = baseline
    return parent, {'initial': initial_hash, 'selected': parent.fingerprint(),
                    'final_candidate': candidate_hash, 'qualified': qualified,
                    'test_reasons': test_reasons, 'baseline_test': original_test,
                    'baseline_dev': original, 'rounds': history, 'final_test': final_test,
                    'parameters': sum(value.size for value in parent.arrays),
                    'scope': 'byte prediction; no free-dialogue or hardware validation'}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('anchor', 'dev', 'test'):
        parser.add_argument('--' + name, type=Path, required=True)
    parser.add_argument('--teacher', type=Path, action='append', required=True)
    parser.add_argument('--epochs', type=int, default=2)
    parser.add_argument('--seed', type=int, default=0)
    parser.add_argument('--weights', type=Path, help='optional fresh checkpoint path; only written on qualification')
    parser.add_argument('--report', type=Path, required=True)
    args = parser.parse_args()
    require(1 <= len(args.teacher) <= MAX_ROUNDS, 'round budget must be 1..8')
    paths = [args.anchor, args.dev, args.test, *args.teacher]
    require(not args.report.exists(), 'report exists; choose a fresh path')
    if args.weights:
        require(not args.weights.exists() and args.weights.resolve() != args.report.resolve(),
                'weights must be a distinct fresh path')
    loaded = [load_rows(path) for path in paths]
    student, report = run(*(rows for rows, _ in loaded[:3]),
                          [rows for rows, _ in loaded[3:]], seed=args.seed, epochs=args.epochs)
    report['input_sha256'] = [digest for _, digest in loaded]
    report['checkpoint_written'] = False
    if args.weights and report['qualified']:
        student.save(args.weights)
        require(Student.load(args.weights).fingerprint() == report['selected'], 'checkpoint readback mismatch')
        report['checkpoint_written'] = True
    with args.report.open('x', encoding='utf-8') as output:
        json.dump(report, output, ensure_ascii=False, indent=2, allow_nan=False)
        output.write('\n')


if __name__ == '__main__':
    main()
