# Third-Party Notices

The Energy Diagnosis Report is independently implemented over this repository's small artificial CSV. It vendors no third-party code, datasets, models, or reports.

| Source | Reviewed revision | License / use | What informed this project | Copied files |
| --- | --- | --- | --- | --- |
| [FastAPI](https://github.com/fastapi/fastapi) | `0.115.8` dependency line | MIT; direct dependency | Existing HTTP API framework. | None |
| [Pydantic](https://github.com/pydantic/pydantic) | `2.10.6` dependency line | MIT; direct dependency | Existing request/response schema validation. | None |
| [unit8co/darts](https://github.com/unit8co/darts) | reviewed 2026-08-09 | Apache-2.0; idea-only | Candidate reviewed for time-series analysis packaging. This MVP keeps its existing transparent mean/std-dev diagnostic rather than importing Darts. | None |
| [Qwen-Agent](https://github.com/QwenLM/Qwen-Agent) | reviewed 2026-08-09 | Apache-2.0; idea-only | Candidate reviewed for explicit tool-call records. This MVP uses its own deterministic dispatcher and does not import agent-framework code. | None |
| [scikit-learn](https://github.com/scikit-learn/scikit-learn) | reviewed 2026-08-09 | BSD-3-Clause; idea-only | Candidate reviewed for correlation workflows. The Pearson calculation remains a short, repository-local implementation. | None |

This project does not claim compatibility with a real building-management deployment or a real savings model.
