# Third-Party Notices

The Energy Diagnosis Report is independently implemented. It vendors no third-party code or models. The repository includes a small normalized subset derived from the attributed public dataset below; the 595 MB source archive is ignored and not redistributed here.

| Source | Reviewed revision | License / use | What informed this project | Copied files |
| --- | --- | --- | --- | --- |
| [Building Data Genome Project 2](https://doi.org/10.5281/zenodo.3887306) | v1.0, archive MD5 `44393dc4cf61e84dec105e955368c890` | CC BY 4.0; data attribution required | Selected `Panther_education_Misty` cleaned electricity and `Panther` weather for 2016 Q1. | Normalized four-column subset, also embedded with its derived statistics in the [offline explorer](docs/demo/Building-Energy.html). |
| [FastAPI](https://github.com/fastapi/fastapi) | `0.115.8` dependency line | MIT; direct dependency | Existing HTTP API framework. | None |
| [Pydantic](https://github.com/pydantic/pydantic) | `2.10.6` dependency line | MIT; direct dependency | Existing request/response schema validation. | None |
| [unit8co/darts](https://github.com/unit8co/darts) | reviewed 2026-08-09 | Apache-2.0; idea-only | Candidate reviewed for time-series analysis packaging. This MVP keeps its existing transparent mean/std-dev diagnostic rather than importing Darts. | None |
| [Qwen-Agent](https://github.com/QwenLM/Qwen-Agent) | reviewed 2026-08-09 | Apache-2.0; idea-only | Candidate reviewed for explicit tool-call records. This MVP uses its own deterministic dispatcher and does not import agent-framework code. | None |
| [scikit-learn](https://github.com/scikit-learn/scikit-learn) | reviewed 2026-08-09 | BSD-3-Clause; idea-only | Candidate reviewed for correlation workflows. The Pearson calculation remains a short, repository-local implementation. | None |

This project does not claim compatibility with a real building-management deployment or a real savings model.
