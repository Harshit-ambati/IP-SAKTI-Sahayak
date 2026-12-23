"""Regression checks for H-04 development isolation and frozen inputs."""
import importlib.util
import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from shutil import copyfile
from unittest.mock import patch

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


    def test_lookup_latency_excludes_ranking_inspection(self):
        case = {'prompt': 'traditional knowledge', 'jurisdiction_requested': 'India'}
        response = {'status': 'abstained', 'claims': []}
        with patch.object(h04.time, 'perf_counter', side_effect=[10.0, 10.125]), patch.object(h04, 'lookup', return_value=response) as lookup_call, patch.object(h04, 'retrieve_provisions', return_value=([], [], [])) as retrieval:
            result = h04.observe(None, case)
        self.assertEqual(result['elapsed_ms'], 125.0)
        lookup_call.assert_called_once()
        retrieval.assert_called_once()

    def test_multimode_report_and_exclusive_output(self):
        with tempfile.TemporaryDirectory() as directory:
            model = Path(directory) / 'checkpoint'
            (model / 'onnx').mkdir(parents=True)
            (model / 'onnx/model_quint8_avx2.onnx').write_bytes(b'test model')
            (model / 'tokenizer.json').write_bytes(b'test tokenizer')
            output = Path(directory) / 'report.json'
            observation = {'response': {'status': 'abstained'}, 'elapsed_ms': 0.0}
            with patch.object(h04, 'load_encoder', return_value=object()), patch.object(h04, 'observe', return_value=observation):
                h04.main(['--output', str(output), '--model-dir', str(model)])
                original = output.read_bytes()
                with self.assertRaises(FileExistsError):
                    h04.main(['--output', str(output), '--model-dir', str(model)])
                self.assertEqual(output.read_bytes(), original)
            report = json.loads(original)
            self.assertEqual(report['observations_by_mode'], {'exact': 60, 'hybrid': 60})
            self.assertEqual(report['status_counts'], {'exact': {'abstained': 60}, 'hybrid': {'abstained': 60}})
            self.assertEqual(report['models_by_mode']['exact']['identifier'], 'none')
            hashes = report['models_by_mode']['hybrid']['artifact_sha256']
            self.assertEqual(hashes['tokenizer.json'], hashlib.sha256(b'test tokenizer').hexdigest())
            self.assertNotIn('model_directory', report)
            for row in report['observations']:
                expected = 'none' if row['mode'] == 'exact' else 'all-MiniLM-L6-v2/onnx-quint8-avx2'
                self.assertEqual(row['model_identifier'], expected)


if __name__ == '__main__':
    unittest.main()
