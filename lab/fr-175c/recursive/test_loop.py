import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

from loop import Row, Student, gate, load_rows, pairs, run, validate_splits


def row(family, prompt, response='oui', domain='conversation'):
    return Row(family, domain, prompt, response, 'synthetic fixture only')


def score(loss, acc=.8, n=20):
    return {'bits_per_byte': loss, 'top1': acc, 'targets': n}


class LoopTests(unittest.TestCase):
    def test_paired_bytes_only_response(self):
        data = pairs([row('a', 'abcdefgh', 'é')])
        self.assertEqual(list(data[:, -1]), list('é\n'.encode()))
        self.assertEqual(data.shape, (3, 9))

    def test_duplicate_family_refused(self):
        with self.assertRaisesRegex(ValueError, 'family overlap'):
            validate_splits([[row('same', 'x')], [row('Same', 'y')]])

    def test_duplicate_prompt_refused(self):
        with self.assertRaisesRegex(ValueError, 'prompt overlap'):
            validate_splits([[row('x', 'Salut!')], [row('y', ' SALUT! ')]] )

    def test_gate_accepts_gain(self):
        before = {'conversation': score(3.), 'memoire': score(4.)}
        after = {'conversation': score(2.9), 'memoire': score(3.9)}
        self.assertEqual(gate(before, before, after), (True, []))

    def test_gate_rejects_repeated_small_regression_against_original(self):
        original = {'conversation': score(3.), 'memoire': score(4.)}
        parent = {'conversation': score(2.8), 'memoire': score(4.02)}
        candidate = {'conversation': score(2.4), 'memoire': score(4.04)}
        ok, why = gate(original, parent, candidate)
        self.assertFalse(ok)
        self.assertIn('memoire: original loss regression', why)
        self.assertNotIn('memoire: parent loss regression', why)

    def test_gate_rejects_top1_regression(self):
        original = {'conversation': score(3., .9)}
        ok, why = gate(original, original, {'conversation': score(2.5, .8)})
        self.assertFalse(ok)
        self.assertIn('conversation: original accuracy regression', why)

    def test_gate_rejects_plateau(self):
        before = {'conversation': score(3.)}
        self.assertFalse(gate(before, before, before)[0])

    def test_gate_rejects_wrong_denominator_and_nan(self):
        before = {'conversation': score(3.)}
        for candidate in (score(2., n=10), score(float('nan'))):
            with self.assertRaises(ValueError):
                gate(before, before, {'conversation': candidate})

    def test_load_schema_and_provenance(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'data.jsonl'
            path.write_text(json.dumps(row('a', 'salut').__dict__) + '\n')
            loaded, digest = load_rows(path)
            self.assertEqual(loaded, [row('a', 'salut')])
            self.assertEqual(len(digest), 64)
            path.write_text('{"prompt":"salut"}\n')
            with self.assertRaises(ValueError):
                load_rows(path)

    def test_model_topology_and_deterministic_replay(self):
        rows = [row('a', 'bonjour'), row('b', 'coucou')]
        one, two = Student(7), Student(7)
        self.assertEqual(sum(a.size for a in one.arrays), 25600)
        one.fit(rows, seed=13, epochs=2)
        two.fit(rows, seed=13, epochs=2)
        self.assertEqual(one.fingerprint(), two.fingerprint())
        self.assertTrue(all(np.isfinite(a).all() for a in one.arrays))

    def test_rejected_candidate_keeps_parent_exactly(self):
        source = [row('a', 'bonjour')]
        dev = [row('b', 'bonsoir')]
        test = [row('c', 'salutations')]
        teacher = [row('d', 'salut')]
        with patch('loop.gate', return_value=(False, ['fixture reject'])):
            selected, report = run(source, dev, test, [teacher], seed=2, epochs=1)
        self.assertEqual(report['initial'], selected.fingerprint())
        self.assertNotEqual(report['rounds'][0]['candidate'], selected.fingerprint())
        self.assertFalse(report['rounds'][0]['accepted'])

    def test_accepted_data_accumulates_and_stops_at_rejection(self):
        anchor = [row('a', 'bonjour')]
        dev, test = [row('b', 'bonsoir')], [row('c', 'salutations')]
        rounds = [[row('d', 'salut')], [row('e', 'hello')], [row('f', 'coucou')]]
        original_fit = Student.fit
        sizes = []
        def fit(model, rows, **kw):
            sizes.append(len(rows))
            original_fit(model, rows, **kw)
        with patch.object(Student, 'fit', fit), patch('loop.gate', side_effect=[(True, []), (False, ['test']), (True, [])]):
            selected, report = run(anchor, dev, test, rounds, epochs=1)
        self.assertEqual(sizes, [1, 2, 3])
        self.assertEqual(len(report['rounds']), 2)
        self.assertEqual(selected.fingerprint(), report['rounds'][0]['candidate'])

    def test_checkpoint_roundtrip_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder) / 'weights.npz'
            model = Student(42)
            model.save(out)
            self.assertEqual(model.fingerprint(), Student.load(out).fingerprint())
            with self.assertRaises(FileExistsError):
                model.save(out)

    def test_holdout_rejects_candidate(self):
        anchor, dev, test, teacher = [row('a', 'bonjour')], [row('b', 'bonsoir')], [row('c', 'salutations')], [row('d', 'salut')]
        with patch('loop.gate', side_effect=[(True, []), (False, ['holdout'])]):
            selected, report = run(anchor, dev, test, [teacher], epochs=1)
        self.assertFalse(report['qualified'])
        self.assertEqual(report['initial'], selected.fingerprint())
        self.assertNotEqual(report['final_candidate'], selected.fingerprint())

    def test_no_holdout_in_training(self):
        anchor, dev, test, teacher = [row('a', 'bonjour')], [row('b', 'bonsoir')], [row('c', 'salutations')], [row('d', 'salut')]
        original_fit = Student.fit
        seen = []
        def fit(model, rows, **kw):
            seen.extend(r.family for r in rows)
            original_fit(model, rows, **kw)
        with patch.object(Student, 'fit', fit):
            run(anchor, dev, test, [teacher], epochs=1)
        self.assertEqual(set(seen), {'a', 'd'})


if __name__ == '__main__':
    unittest.main()
