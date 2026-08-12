# Building Energy MVP Real-data Closeout Design

## Goal

Replace the main artificial-data demonstration with a reproducible, attributed subset of Building Data Genome Project 2 while preserving the deterministic tool-first evidence chain.

## Dataset boundary

Use Building Data Genome Project 2 v1.0, DOI `10.5281/zenodo.3887306`, licensed CC BY 4.0. The upstream archive is 595,266,464 bytes with MD5 `44393dc4cf61e84dec105e955368c890`; it is downloaded only into an ignored cache. A preparation script selects a documented building/meter and weather interval, normalizes it, and writes a small attributed CSV suitable for Git.

## Scope

- Add a reproducible preparation script, provenance manifest, checksum validation, and missing-value report.
- Make the committed public-data subset the default seed and interview-demo data.
- Keep artificial rows only as isolated unit-test fixtures.
- Extend evaluation with coverage, missingness, anomaly-count, and train/evaluation interval reporting; do not describe these checks as prediction accuracy or energy savings.
- Preserve the existing HTTP API and explainable diagnostic outputs from the current branch.

## Non-goals

- No RAG, MCP, LLM, front end, causal claim, equipment control, or production authentication.
- No 595 MB archive or full upstream dataset in Git.
- No learned forecasting model unless a later task defines a separate benchmark.

## Verification

The preparation script must reproduce the committed normalized subset from the pinned archive. Unit tests, API tests, evaluation scripts, interview demo, Compose configuration, and `git diff --check` must pass. Documentation must cite the DOI, license, selected source columns, transformation, and limitations.

## Publication

Push `agent/portfolio-closeout-20260812` to `chenyi-c/building-energy-ai-mvp` and open a draft pull request against `main` with attribution and verification evidence.
