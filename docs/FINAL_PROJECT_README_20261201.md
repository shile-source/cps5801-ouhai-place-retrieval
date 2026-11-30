# Final project materials and reproduction

The final analysis branch is `final-paper-20261201`. The previously submitted code version is preserved at commit `389bc5c0cef411534007b3ae88adbf87fa9113d8` on `main`. The user reported that code assignment submitted on 1 December; this is a user report, not an independently inspected course-platform receipt.

The later branch adds a post-hoc source-consistency diagnostic, a single-command launcher, final paper and defense notes. It preserves original model weights, source snapshots, all recorded rankings, the locked human decisions and the submitted code version. It adds no new human grades or model inference.

## Reproduce the new analysis

```powershell
.\Start-Project.ps1 -m experiments.reproduce_public_engineering_20261128
.\Start-Project.ps1 -m experiments.reproduce_source_consistency_20261201
.\Start-Project.ps1 -m experiments.reproduce_spotcheck_20261128
```

The first command recomputes the public 472-row engineering summary. The second uses every existing activity paraphrase F11-F20, checks all five repeats are identical and counts one ranking per query-method pair. It reports source support at rank one as 4/10, 3/10 and 10/10 for keyword, BM25 and BGE; supported slots are 20/50, 19/50 and 36/50. Targets are assistant-authored post-hoc source categories and sport tags. These counts are neither human relevance grades nor independent recommendation accuracy. The fixed-top-five counterfactual gate performs no backfill and is not a measured ablation of the complete product. The third command reproduces actual completed assisted-audit counts with nine unknowns retained.

Inputs and analysis target definitions are in `configs/source_consistency_diagnostic_20261201.json`; full per-case derived results are in `results/source_consistency_20261201.json`. The frozen original observations, protocol and source bindings remain unchanged. The final manuscript links every result to these records. The two vector figures are included under `figures/`.

## Launch the application

After the installation in the root README, use one command:

```powershell
.\Start-App.ps1 -Data Public -OpenBrowser
```

This starts or reuses verified public CPU services and opens port 8781. It checks the exact source hash, uses only loopback listeners and leaves caches and logs in the project. It does not download weights or load a model. On the author's complete local workspace, `-Data Local` opens the 151-record application on 8780 using the previously validated on-demand AI runtime. The local data and validation receipt are not part of a fresh public checkout. Optional GPU setup and an explicit public GPU backend remain documented in the root README; a healthy prestarted GPU backend is reused rather than replaced. A stopped model configuration is not restarted or retried.

The launcher uses bounded nonblocking port checks, project-specific startup exclusion and exact-corpus HTTP readback. Startup evidence is written to a new `outputs/app_startup_*` directory. Existing services with a different corpus or unexpected error state cause a stop. It does not change system paging, global environment settings or historical hash-bound runtime files.

## Final materials

`docs/FINAL_CONFERENCE_PAPER_20261201.md` is the final English manuscript source. `docs/FINAL_DEFENSE_NOTES_EN_20261201.txt` contains the English practice script; `docs/FINAL_DEFENSE_NOTES_ZH_20261201.md` explains the slides in Chinese. `docs/DEFENSE_QUESTIONS_20261201.txt` provides bilingual practice answers. Practice text does not certify student mastery or personal reading. The separate editable Word and PowerPoint delivery is visually reviewed before handoff.

The document uses six body pages and one reference page in the inspected Word rendering, a 191-word abstract, 15 scholarly references, two figures and three tables. The defense has 15 slides and editable result tables/charts. The spoken outline targets about ten minutes; use the instructor's actual timing when assigned. A failed cloud slide session was not represented as a saved presentation; the local editable PPTX is the delivery path.

## Completion boundary

The current implementation, reproducible engineering evidence and final material preparation are completed within the stated prototype scope. Independent held-out human effectiveness, real-world entity/access verification and school A5000 portability remain explicit research limitations. Student reference verification, understanding, oral defense and final course submissions require the student. No such personal act is generated or authenticated by these files. The 60-pair human task is complete and no new thousands-of-pairs task is imposed.
