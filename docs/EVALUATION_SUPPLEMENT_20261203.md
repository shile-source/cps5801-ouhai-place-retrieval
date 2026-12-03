# External judged-POI evaluation supplement — 3 December 2026

This supplement adds a controlled external POI-ranking experiment to the working Ouhai Chinese search/map prototype. It changes the evaluation design transparently: it reuses published POINTREC human judgments instead of claiming new independent local participants. It does not establish independent Chinese Ouhai recommendation effectiveness or fulfill every original proposal item.

The already submitted code stays on `main` at `389bc5c0cef411534007b3ae88adbf87fa9113d8`. The prior final-paper branch and historical results are preserved. This experiment was conducted after the code assignment submission and is released separately on `evaluation-supplement-20261203`. No LMS resubmission has been performed.

## Source and controlled design

POINTREC (Afzali, Drzewiecki and Balog, SIGIR 2021) publishes 112 natural-language information needs, POI profiles, 5,143 judged pairs, raw crowd votes and consolidated 0–3 qrels. Its source is [the authors' repository](https://github.com/iai-group/sigir2021-pointrec), pinned revision `67b9ea53d74172d3312a8ab83de321852009ebb8`; [paper DOI](https://doi.org/10.1145/3404835.3463243).

Before generating new model rankings, select the first 40 SHA256(`5801|query_id`)-ordered requests with every published judged POI profile present in the pinned source. The first attempted preparation detected missing upstream profiles and stopped without model inference. Whole requests with missing profiles are excluded by this availability rule, never individual graded pairs and never based on model performance. The complete exclusion audit is recorded. The retained set has 33 original source-request groups, 1,667 distinct POIs and 1,840 judged pairs. All selected requests remain in the experiment, including one with no grade-3 positive.

For each request all methods rank the identical, fully judged candidate pool. This is **judged-pool reranking**, not full-city retrieval and not the source paper's full-corpus benchmark. IDF is computed from the shared union of retained profiles. Keyword overlap and BM25 use the existing project implementations; BGE-M3 uses its fixed dense/CLS model, revision `694b61558aea4ae2512ed8d0e189d5cf8adc2259`, FP16, batch 4, max length 128. No tuning, weight training, external map results or product purpose-rule reranking is applied.

Every method receives identical text prepared from name, categories, address, city/country and available snippet title/text. Labels, raw votes, query annotations, stars, review count, price and positive/negative examples are excluded from document profiles. Pre-truncation gives every method the same text within the BGE 128-token limit; 1,329 profiles and 17 requests are shortened. This can remove relevant late preferences and is a material limitation.

Native grades 0–3 remain unchanged. nDCG uses native **linear** gain, following the source TREC convention; binary relevance accepts only grade 3. This is separate from the older local 0–2/exponential-gain protocol. P@3 always divides by three. MRR requires the full judged-pool permutation. Recall@5 is restricted to known grade-3 positives in that pool. The one no-positive request has undefined recall, so all methods use the same 39-request recall denominator and the same 40 requests for the other metrics. Unknowns are not imputed as zero.

## Actual measured results

| Method | nDCG@5 (40) | P@3 (40) | MRR in judged pool (40) | Recall@5 in judged pool (39) |
|---|---:|---:|---:|---:|
| Keyword | 0.547997 | 0.258333 | 0.421017 | 0.103774 |
| BM25 | 0.559010 | 0.241667 | 0.457551 | 0.150201 |
| BGE-M3 | 0.670251 | 0.291667 | 0.468394 | 0.182457 |

BGE minus BM25 mean nDCG difference is 0.111242; an exploratory paired source-request-cluster bootstrap (33 groups, 10,000 resamples, seed 5801) gives [0.057503, 0.171060]. The corresponding P@3, MRR and recall intervals all include zero. These intervals are exploratory and do not support broad superiority across languages, cities or metrics. No independent simple-versus-complex interaction test was performed.

Raw votes have at least three judgments per pair. Independently implementing the supplied consolidation code exactly matches all non-tie cases. There are 95 full-source majority ties where the published qrels choose the other tied mode; primary analysis retains official published qrels. A separate metric-only sensitivity uses the supplied code's first-occurrence tie handling: mean nDCG becomes 0.543278 / 0.554053 / 0.665860 for keyword / BM25 / BGE. No model inference is repeated and the nDCG mean ordering remains the same.

All 120 rankings were checked against full candidate pools; nDCG was independently recomputed with scikit-learn, and P@3, MRR and recall were recomputed separately. The model was loaded once (about 64.198 seconds), then released. The runner's immediate child-exit assertion returned false after results were saved; that original error/status is retained. A later audit confirmed the recorded model PID and all project model workers had exited. No model retry occurred. Of 77 resource samples, C minimum was 9,618,481,152 bytes and maximum decline was 135,168 bytes. Protected source files and original local human-action logs were unchanged. A future-run shutdown wait fixes the race without rerunning this experiment.

## Reproduce without new model inference

From the repository root, after the standard CPU environment setup:

```powershell
.\Start-Project.ps1 -PythonArgs @('experiments/download_pointrec_20261203.py','--metadata-only')
.\Start-Project.ps1 -PythonArgs @('experiments/reproduce_pointrec_20261203.py')
.\Start-Project.ps1 -PythonArgs @('-m','pytest','tests/test_external_poi_metrics.py','-q','-p','no:cacheprovider')
```

This downloads the pinned upstream qrels and recomputes saved ranking metrics and paired intervals. It does not produce new human judgments or new model rankings.

Optional new inference, on a separate fresh Windows checkout with the existing project GPU dependencies and pinned local BGE deployment installed as documented in the original README:

```powershell
.\Start-Project.ps1 -PythonArgs @('experiments/download_pointrec_20261203.py')
.\Start-Project.ps1 -PythonArgs @('experiments/prepare_pointrec_20261203.py')
.\Start-Project.ps1 -PythonArgs @('experiments/run_pointrec_20261203.py','--fresh-workstation')
.\Start-Project.ps1 -PythonArgs @('experiments/audit_pointrec_20261203.py')
```

The raw archive is about 282 MiB compressed. Downloads remain on the project drive; C>=5 GiB, D>=10 GiB and C decline<=1 GiB protections remain in place. One-run claims and stop records prevent automatic retries. Do not delete them to rerun. The author workstation was checked; this optional path has not been executed on another machine, Linux or the course A5000. A fresh reproduction may produce different FP16 rankings or timing and must retain its own results.

## Interpretation, data rights and AI disclosure

The external sample contains English requests about other regions, not Ouhai Chinese judgments. Candidate pooling, availability exclusions, short text budget and unknown pretrained-data overlap limit validity. Published qrels are reused; this project did not recruit the source annotators or claim their annotation work. The prior local assisted spotcheck is not retroactively promoted to independent labels. POINTREC source data have no explicit blanket repository license; raw text, archive, votes and local participant records are not republished here, and a download link is not a new redistribution grant. Users must check upstream terms for their intended reuse.

AI assistance covered source discovery, experiment implementation, result analysis, PPT editing and practice materials. The numerical results come from actual recorded local computation and subsequent arithmetic verification. The student remains responsible for checking sources, understanding the work and explaining these scope changes. The final paper has intentionally not been rewritten in this task.
