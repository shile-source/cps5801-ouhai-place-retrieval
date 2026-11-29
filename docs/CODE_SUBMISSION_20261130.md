# Code and Reproducibility Package: Submission Guide

Project: **Evidence Aware AI Place Retrieval in Ouhai**. Author: Shi LeTian. Prepared for the public-code/reproducibility assignment, separately from the later paper and defense.

Public repository: https://github.com/shile-source/cps5801-ouhai-place-retrieval

## Where to inspect each requirement

| Assignment requirement | Repository evidence |
|---|---|
| Public, organized implementation | `src/data`, `src/retrieval`, `src/evaluation`, `src/demo`; runnable launchers and `experiments/`; repository requires no access request |
| README and execution instructions | Root `README.md`: project, directory structure, prerequisites, installation, data rebuilding, no-training explanation, CPU demonstration, optional GPU inference, evaluation commands and expected outputs |
| Environment and configuration | Pinned `requirements*.txt`; `configs/retain_runtime_20261125.txt`, `configs/model_artifacts.json`, `configs/runtime_recorded_20261126.json`, `configs/public_functional_study_20261128.json` |
| Reproducible reported results | Frozen public OSM responses, evidence bindings, 114-record public snapshot, 30 assistant-authored engineering queries, 472 recorded observations and summary reproduction scripts; historical anonymized arithmetic is a separate workflow |
| Quality, attribution and integrity | Modular source, tests, `LICENSE`, `THIRD_PARTY_NOTICES.md`, `AI_DISCLOSURE.md`, source/model identifiers and explicit limitations |

## Public reproduction chain

**Public repository → environment → archived OSM data → fixed configuration → retrieval/inference → evaluation → recorded results.** Follow the installation commands in the root README first. Windows/Python 3.13.2 was the tested environment. These CPU commands require no model download, private participant actions or government-source database:

```powershell
.\Start-Project.ps1 -m experiments.prepare_open_activity_20261127
.\Start-Project.ps1 -m experiments.prepare_public_study_20261128
.\Start-Project.ps1 -m experiments.reproduce_public_engineering_20261128
.\Start-Project.ps1 -m experiments.check_product_function_20261129
.\Start-Project.ps1 -m experiments.reproduce_review_sensitivity
.\Start-Project.ps1 -m experiments.reproduce_agreement_summary
.\Start-Project.ps1 -m experiments.reproduce_spotcheck_20261128
.\Start-Project.ps1 -m pytest -q
```

Expected evidence: 114 reconstructed public source records; public engineering summaries recomputed from 472 observation rows (450 measured searches, 18 filter checks, one cold call and three warm-ups); 14 product functional cases pass. The reviewed historical judgment version has zero fully judged queries under its unchanged completeness rule and therefore no final ranking-effectiveness winner. Completed assisted-audit counts reproduce 60 handled decisions, including nine explicit unknowns. The source-copy verification on 29 November recorded 381 passing tests and one explicit historical-private-data skip. Tests are software checks, not a recommendation-accuracy estimate.

The public CPU map runs with `Start-Open-Activity-Demo.ps1` on 8779. In a second project terminal, `Start-Smart-Demo.ps1 -PublicData` exposes the purpose-aware product on 8781. These localhost addresses are demonstration endpoints on the reviewer's computer, **not the URL to submit to the course platform**.

Optional pretrained GPU inference and a new bounded engineering run are documented in the README. Model weights are intentionally excluded; exact Hugging Face identifiers, revisions, hashes and explicit download instructions are provided. No model was trained or fine-tuned locally, so inference/index construction replaces a project training stage. Actual GPU measurements used an RTX 4060 Laptop GPU; the course RTX A5000 environment has not been tested. Current Windows GPU dependencies do not assert Linux/A5000 portability.

## Result and data boundaries

The principal new public engineering comparison uses keyword matching, BM25 and BGE-M3 on the same 114 records, text fields and source-based filter pools. Lookup checks, measured timings and top-five overlap are reproducible; they are not independent human relevance results. The main result files are `results/public_engineering_20261128.json`, `results/public_engineering_observations_20261128.jsonl`, `results/public_engineering_resources_20261128.json`, `results/product_function_20261129.json` and `results/spotcheck_completed_20261128.json`.

The author's 151-record local catalogue includes 37 mixed government-source records whose redistribution compatibility remains unresolved. It is excluded from public distribution. Original mixed-corpus retrieval is a conditional historical path; saved anonymous rankings and labels reproduce its published arithmetic, not fresh end-to-end source acquisition or original model inference. Participant action logs, private query payloads, applications, credentials, caches and model weights are excluded. Common-use product inference is labeled separately from source evidence. AI assistance is disclosed; no unaided authorship, fabricated human action, independent blinded study or general effectiveness advantage is claimed.

## What to submit

Submit the **direct public repository URL** above in the assignment's URL/text field. If the course platform accepts a file instead, the separately prepared one-page repository-link PDF provides that URL and a reproduction summary; a source ZIP is available as a backup attachment when requested. The ZIP alone does not replace the assignment's public-repository requirement. Keep the repository public and accessible through the end of the course. The student must understand the submitted code and results. This preparation does not constitute a course-platform submission or guarantee a particular grade.
