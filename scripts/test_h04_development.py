"""Regression checks for H-04 development isolation and frozen inputs."""
import importlib.util
import tempfile
import unittest
from pathlib import Path
from shutil import copyfile

SPEC = importlib.util.spec_from_file_location('h04', Path(__file__).with_name('evaluate_h04_development.py'))
h04 = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(h04)


class DevelopmentIsolationTests(unittest.TestCase):
    def test_runtime_inputs_exclude_expected_labels_and_holdout_cases(self):
        cases = h04.development_cases()
        self.assertEqual(len(cases), 60)
        self.assertNotIn('SYN-CASE-002', {row['case_id'] for row in cases})
        for row in cases:
            self.assertEqual(set(row), {'case_id', 'prompt', 'language', 'jurisdiction_requested'})

    def test_changed_frozen_benchmark_is_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            benchmark = root / 'data/benchmark'
            benchmark.mkdir(parents=True)
            for filename in ('frozen_split_manifest.json', 'canonical_scenarios.csv', 'results_template.csv', 'safety_test_matrix.csv'):
                copyfile(h04.ROOT / 'data/benchmark' / filename, benchmark / filename)
            with (benchmark / 'canonical_scenarios.csv').open('a') as stream:
                stream.write('\nchanged benchmark\n')
            with self.assertRaisesRegex(ValueError, 'Frozen benchmark changed'):
                h04.development_cases(root)


if __name__ == '__main__':
    unittest.main()
