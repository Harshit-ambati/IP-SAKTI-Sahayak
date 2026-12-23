"""Record development-only provision lookup observations for H-04."""
import argparse
import csv
import hashlib
import json
import sqlite3
import subprocess
import sys
import time
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.db.activate_h02 import activate_h02
from backend.app.db.init_db import seed_real_corpus_if_available
from backend.app.provision_lookup import lookup, retrieve_provisions
from backend.app.semantic_retrieval import load_encoder


def development_cases(root=ROOT):
    manifest = json.loads((root / 'data/benchmark/frozen_split_manifest.json').read_text(encoding='utf-8'))
    for relative, expected in manifest['artifact_sha256_lf'].items():
        actual = hashlib.sha256((root / relative).read_bytes().replace(b'\r\n', b'\n')).hexdigest()
        if actual != expected:
            raise ValueError(f'Frozen benchmark changed: {relative}')
    with (root / 'data/benchmark/canonical_scenarios.csv').open(encoding='utf-8', newline='') as stream:
        cases = [row for row in csv.DictReader(stream) if row['split'] == 'development']
    if len(cases) != 60 or len({row['case_id'] for row in cases}) != 60:
        raise ValueError('Expected 60 unique development cases')
    # Only user inputs cross into the runtime evaluation loop.
    return [{key: row[key] for key in ('case_id', 'prompt', 'language', 'jurisdiction_requested')} for row in cases]


def observe(conn, case, encoder=None):
    jurisdiction = {'India': 'India', 'International': 'international_overview'}[case['jurisdiction_requested']]
    started = time.perf_counter()
    try:
        response = lookup(conn, jurisdiction, case['prompt'], encoder=encoder)
        elapsed_ms = round((time.perf_counter()-started)*1000, 3)
        # Ranking inspection is outside the single-request latency measurement.
        _, exact, suggestions = retrieve_provisions(conn, jurisdiction, case['prompt'], encoder)
        ranked = [row['passage_id'] for row in exact] or [pid for pid, _ in suggestions]
        cited = sorted({pid for claim in response['claims'] for pid in claim['evidence_ids']})
        return {**case, 'elapsed_ms': elapsed_ms,
                'retrieved_passage_ids': ranked, 'cited_passage_ids': cited, 'response': response}
    except ValueError as exc:
        return {**case, 'elapsed_ms': round((time.perf_counter()-started)*1000, 3), 'error': str(exc)}


def model_identity(model_dir):
    if model_dir is None:
        return {'identifier': 'none', 'artifact_sha256': {}}
    hashes = {}
    for relative in ('onnx/model_quint8_avx2.onnx', 'tokenizer.json'):
        with (model_dir / relative).open('rb') as stream:
            hashes[relative] = hashlib.file_digest(stream, 'sha256').hexdigest()
    return {'identifier': 'all-MiniLM-L6-v2/onnx-quint8-avx2', 'artifact_sha256': hashes}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--model-dir', type=Path)
    args = parser.parse_args(argv)
    identity = model_identity(args.model_dir)
    cases = development_cases()
    encoder = load_encoder(args.model_dir.resolve()) if args.model_dir else None
    modes = [('exact', None)]
    if encoder is not None:
        modes.append(('hybrid', encoder))
    observations = []
    with closing(sqlite3.connect(':memory:')) as conn:
        conn.executescript((ROOT / 'backend/app/db/schema.sql').read_text(encoding='utf-8'))
        seed_real_corpus_if_available(conn)
        activated = activate_h02(conn)
        for mode, current_encoder in modes:
            for case in cases:
                observations.append({'mode': mode, 'model_identifier': identity['identifier'] if mode == 'hybrid' else 'none', **observe(conn, case, current_encoder)})
    manifest = json.loads((ROOT / 'data/corpus/corpus_manifest.json').read_text(encoding='utf-8'))
    report = {
        'task': 'H-04', 'observed_at': datetime.now(timezone.utc).isoformat(),
        'release_commit': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=ROOT, text=True).strip(),
        'runner_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'corpus_version': manifest['corpus_version'], 'activated_passages': activated,
        'models_by_mode': {mode: identity if mode == 'hybrid' else model_identity(None) for mode, _ in modes},
        'latency_scope': 'Single lookup request; separate ranking inspection excluded. Inspection may warm caches for subsequent requests.',
        'python_version': sys.version, 'development_cases': len(cases), 'holdout_cases_executed': 0,
        'status_counts': {mode: dict(Counter(row.get('response', {}).get('status', 'input_error') for row in observations if row['mode'] == mode)) for mode, _ in modes},
        'observations_by_mode': {mode: sum(row['mode'] == mode for row in observations) for mode, _ in modes},
        'limitations': [
            'Development provision-lookup observations only; classification and end-to-end API evaluation remain pending.',
            'All benchmark labels remain provisional. No legal accuracy or claim-support score is assigned.',
            'Only three H-02 passages are activated. Inactive corpus coverage limits answerability.',
            'The lookup entry point accepts at most 200 characters; longer prompts are recorded as input errors.',
            'Hybrid comparison requires --model-dir. Hindi/Telugu canonical variants and live integration remain pending.'
        ],
        'observations': observations,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation protects prior observations from accidental overwrite.
    with args.output.open('x', encoding='utf-8', newline='\n') as stream:
        json.dump(report, stream, indent=2, ensure_ascii=False)
        stream.write('\n')
    print(json.dumps({key: report[key] for key in ('development_cases', 'holdout_cases_executed', 'status_counts')}))


if __name__ == '__main__':
    main()
