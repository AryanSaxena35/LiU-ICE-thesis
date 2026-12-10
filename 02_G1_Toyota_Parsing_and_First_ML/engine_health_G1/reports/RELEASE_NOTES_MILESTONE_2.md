# Integrated Milestone 2 — executed and verified

## What was actually implemented

- Toyota: separate, trained 11-sensor Isolation Forest on all available 129 recordings; 26 held-out sessions; scored output and regime analysis.
- VED: original 22-week compressed archive fully streamed; 10,236,957 rows, metadata-eligible ICE-candidate rows, independently held-out vehicles, four-signal Isolation Forest. The portable `--static-json` ingestion path produced exactly the same result as the first metadata-driven run.
- LiU-ICE: additional fault-onset shortcut sensitivity across nominal holdout rotations and exploratory sensor fault-family diagnosis with real training/evaluation. Earlier CNN, GRU and classical RF checkpoints carried forward.
- Source-aware unified inference, FastAPI HTTP endpoints, browser dashboard, CSV replay and read-only OBD mock.
- 26 unit/integration tests plus model-artifact verification, input-schema rejections, source counts, split checking.

## Research gate: NOT SATISFIED for real-car fault diagnosis

- Time-only baseline continues to outperform sensor-based models on original LiU benchmark, strongly indicating fault-onset timing shortcut/confounding.
- Pressure/airflow fault-family recalls are poor; real vehicle sensor signals cannot be assumed to correspond to lab bench signals.
- Neither Toyota nor VED includes verified physical mechanical-fault labels. VED ICE subtype is not uniformly verified as petrol.
- No actual OBD dongle, car, safety assessment or physical trials are connected/tested.

**Therefore this is a functioning experimental research software milestone, not a finished deployed petrol-car diagnostic product.**
