# H-04 development evaluation progress

Harshit owns H-04, tracked in [issue #48](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/issues/48).
H-03 [PR #25](https://github.com/Harshit-ambati/IP-SAKTI-Sahayak/pull/25) merged into main at `75d3b64979c37deffa3eb4dcd14d8897c9f5ab62`.

Run `python -B scripts/evaluate_h04_development.py --output output/h04-development.json` from the repository root. Each output path must be new. Optional `--model-dir` enables the existing pinned local encoder alongside the exact baseline. The runner verifies frozen benchmark artifact hashes, selects the 60 development cases, and passes only user prompts and jurisdiction into the existing provision lookup. Expected labels and holdout prompts are excluded from runtime calls. Outputs include timing, runtime configuration, release and corpus versions, actual responses, retrieved IDs, emitted citation IDs and input errors. The database is isolated in memory with the existing three-passage H-02 activation.

## Initial observation

On the main baseline `5a1e49a`, the exact provision lookup recorded 35 input errors and 25 abstentions across 60 development prompts. The input errors reflect its 200-character maximum. Prompts were preserved in full. Only PASS-002, PASS-003 and PASS-004 were activated. No holdout cases ran. These observations expose the gap between the narrow provision lookup and the full benchmark scenarios. They do not establish classification, legal accuracy or multilingual quality. All scenario labels remain provisional and independent claim-support scoring is pending.

## Remaining phase work

- Evaluate through the integrated answer/classification API after the shared frontend and API PRs are reconciled.
- Run the exact/hybrid comparison with the pinned local model and record its artifact identity and actual performance.
- Integrate reviewed Hindi/Telugu variants with citation mappings preserved, then obtain independent language review.
- Record development metrics with explicit reviewed-label and activated-coverage denominators, raw outputs, failure analysis and reviewer disagreement.
- Suresh reviews runtime and technical integration, Thulasi reviews evidence support and domain routing, Deepshika reviews language fidelity, and Sabeena reviews benchmark protocol and split isolation.

H-04 remains in progress. Independent reviews and the outstanding integration deliverables are required before phase completion.

## Runner instrumentation revision

Suresh's two instrumentation findings are addressed. The timer covers one lookup call. A separate ranking inspection runs after timing and can warm caches for subsequent requests, so these are sequential warm-session measurements. Each mode has its own observation denominator, outcome counts and model identity. Hybrid reports record SHA-256 digests of the ONNX and tokenizer files under portable relative names. Absolute workstation model paths are excluded. Regression checks cover timing, both mode summaries, portable identity and refusal to overwrite an existing report. Mocked encoder tests exercise reporting only and do not count as measured hybrid model runs.

The branch incorporates main at `318e81a`. A fresh exact run on `t06-handover-v1.1` stages 21 sources and 40 passages, activates the same three H-02 passages, and records 35 input errors plus 25 abstentions across 60 development cases. Zero holdout cases executed. The new raw report is `data/benchmark/runs/h04-development-exact-t06.json`. The older baseline is preserved as historical evidence; its successful-request elapsed times included duplicate retrieval inspection and should not be used for latency comparisons with the corrected runner.
