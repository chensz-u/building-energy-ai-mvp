# Building Energy Public-Data Closeout Implementation Plan

> **Execution note:** Keep the project a small explainable anomaly-analysis MVP; real public data and honest uncertainty are the acceptance criteria.

**Goal:** Replace the production synthetic sample with a reproducible Building Data Genome Project 2 subset, publish provenance and missingness evidence, and retain synthetic rows only as test fixtures.

**Architecture:** A standard-library preparation module validates the pinned archive, selects one meter, joins site weather by timestamp, and emits the four columns the application actually analyzes. Runtime loading, evaluation, and reports consume the normalized public subset; tests build tiny synthetic archives in memory.

**Tech Stack:** Python, FastAPI, PostgreSQL, pytest, Docker Compose, GitHub Actions, CSV/ZIP standard library.

---

### Task 1: Add a pinned provenance contract

**Files:**
- Create: `app/data_provenance.py`
- Create: `data/bdg2_subset_manifest.json`
- Create: `tests/test_data_provenance.py`
- Modify: `.gitignore`

**Step 1: Write failing provenance tests**

Assert the manifest contains:

```python
assert manifest["doi"] == "10.5281/zenodo.3887306"
assert manifest["license"] == "CC-BY-4.0"
assert manifest["archive_md5"] == "44393dc4cf61e84dec105e955368c890"
assert manifest["archive_size_bytes"] == 595_266_464
```

Run: `pytest -q tests/test_data_provenance.py`

Expected: FAIL because the manifest and loader do not exist.

**Step 2: Implement strict manifest loading**

Validate required fields, the exact source URL, selected meter/site, time window, output file, and attribution. Add the large downloaded archive/cache path to `.gitignore`.

**Step 3: Pass focused tests**

Run: `pytest -q tests/test_data_provenance.py`

Expected: PASS.

### Task 2: Build a tested BDG2 subset preparer

**Files:**
- Create: `app/bdg2.py`
- Create: `scripts/prepare_bdg2_subset.py`
- Create: `tests/test_bdg2.py`

**Step 1: Write failing tiny-archive tests**

Create an in-memory ZIP fixture containing minimal metadata, wide electricity, and weather CSV entries. Assert:

- the selected building/site is validated,
- timestamps are joined correctly,
- missing meter and temperature values are counted,
- output columns are exactly `observed_at,building_id,energy_kwh,temperature_c`,
- output ordering is deterministic.

Run: `pytest -q tests/test_bdg2.py`

Expected: FAIL because the preparer does not exist.

**Step 2: Implement streaming preparation**

Use `zipfile`, `csv`, `hashlib`, and `datetime`. Do not load the 53M-row archive into memory. Return a structured preparation report with raw rows, selected rows, joined rows, missing counts, and numeric ranges.

**Step 3: Pass the focused tests**

Run: `pytest -q tests/test_bdg2.py`

Expected: PASS.

### Task 3: Generate and verify the real public subset

**Files:**
- Create: ignored cache archive under `data/cache/`
- Create: `data/bdg2_panther_education_misty_2016_q1.csv`
- Create: `data/bdg2_panther_education_misty_2016_q1_report.json`
- Update: `data/bdg2_subset_manifest.json`

**Step 1: Download the pinned archive**

Use the manifest’s Zenodo content URL and save only to the ignored cache directory.

**Step 2: Verify bytes before extraction**

Run a checksum/size validation through the preparer.

Expected: size `595266464` and MD5 `44393dc4cf61e84dec105e955368c890`; abort on mismatch.

**Step 3: Prepare the selected Q1 subset**

Run: `python scripts/prepare_bdg2_subset.py --manifest data/bdg2_subset_manifest.json`

Expected: a small committed CSV and JSON report with non-zero joined rows and explicit missingness counts. If the named meter lacks sufficient Q1 coverage, select a documented alternative from the same site and update the manifest before committing.

**Step 4: Re-run the preparation deterministically**

Run the same command again and compare output hashes.

Expected: identical CSV and report bytes.

### Task 4: Replace the production synthetic data path

**Files:**
- Modify: `app/sample_data.py`
- Modify: runtime loader/repository files located by `rg "energy_readings_sample|hvac_status|supply_temperature|return_temperature" app scripts sql`
- Modify: `sql/init.sql`
- Modify: relevant repository/loader tests
- Remove: `data/energy_readings_sample.csv`

**Step 1: Change tests to the honest four-column contract**

Write/adjust tests so runtime sample loading expects only the public subset columns. Keep small generated rows inside tests where edge cases require them.

Run: `pytest -q`

Expected: FAIL until schema/loaders are updated.

**Step 2: Simplify production schema and loaders**

Remove unused artificial HVAC/supply/return fields from the production seed path and read the manifest-selected public CSV. Preserve API compatibility where those unused columns were never part of the public analysis response.

**Step 3: Re-run all tests**

Run: `pytest -q`

Expected: PASS.

### Task 5: Add missingness and error-analysis evidence

**Files:**
- Modify: evaluation/reporting modules and tests located by `rg "evaluation|report|missing" app scripts tests`
- Modify: `README.md`
- Modify or create: `THIRD_PARTY_NOTICES.md`
- Create or refresh: portfolio evaluation evidence under `docs/evidence/`

**Step 1: Write failing report assertions**

Require the evaluation artifact to include data source/DOI, joined coverage, missing-energy count, missing-temperature count, threshold metrics, false-positive/false-negative examples when labels exist, and a limitation statement when they do not.

**Step 2: Implement evidence from the preparation report and stored runs**

Do not invent ground-truth accuracy. Distinguish anomaly counts from classification accuracy and document that the MVP uses statistical/rule detection rather than LLM, RAG, or MCP.

**Step 3: Generate the interview evidence**

Run the existing evaluation and interview demo commands against the real subset.

Expected: Markdown/JSON artifacts are reproducible and cite the manifest.

### Task 6: Full verification and publication readiness

**Files:**
- Verify: all changed files

**Step 1: Run quality gates**

```powershell
pytest -q
python scripts/prepare_bdg2_subset.py --manifest data/bdg2_subset_manifest.json
python scripts/run_evaluation.py
python scripts/run_interview_demo.py
docker compose config --quiet
git diff --check
```

Use the exact script names present in the repository if discovery shows different entry points.

Expected: all available commands exit 0 and generated evidence is deterministic.

**Step 2: Confirm repository size and scope**

Run: `git status --short` and inspect staged file sizes.

Expected: the 595 MB archive is ignored and unstaged; only the small normalized subset, report, code, tests, and documentation are committed.

**Step 3: Commit, push, and draft PR**

Push `agent/portfolio-closeout-20260812` to the personal remote and open a draft PR against the personal repository default branch, with attribution and exact verification evidence.
