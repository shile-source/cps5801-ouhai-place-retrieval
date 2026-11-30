# Evidence Aware Semantic Place Retrieval in Ouhai

Shi LeTian

CPS5801 Advanced Artificial Intelligence

Reproduction branch https://github.com/shile-source/cps5801-ouhai-place-retrieval/tree/final-paper-20261201

## Abstract

Natural-language place retrieval must separate semantic similarity from evidence about facilities. This study implements a Chinese search application that combines pretrained embeddings with source-supported filters and an inspectable purpose layer. A public snapshot contains 114 OpenStreetMap records; a separate local catalogue contains 151 source records. A frozen engineering comparison evaluates keyword overlap, BM25 and BGE-M3 on 30 assistant-authored development queries with five timing repeats. All methods recover ten source-constructed names at rank one. Median warm backend times are 0.121, 0.237 and 12.298 milliseconds, while BGE cold loading takes 40.585 seconds. A subsequent source-tag diagnostic covers all ten activity paraphrases: first-position source support occurs for 4, 3 and 10 queries respectively. Among 50 returned positions per method, source support covers 20, 19 and 36. These post-hoc counts describe agreement with archived tags, not independent human relevance. A fixed top-five evidence gate removes conflicts but leaves five queries empty for each lexical method. Historical human evaluation and a completed assisted audit expose incomplete judgments and excessive abstention. Consequently the study supports bounded engineering findings, without a general recommendation-effectiveness claim. Public configurations, preserved observations and deterministic summaries connect each reported result to executable code.

## 1 Introduction

A user may search for a named library, describe an activity such as singing with friends, or combine a principal purpose with preferences such as greenery and picnicking. These requests require different evidence. An embedding can associate everyday activity language with a source profile, but its score does not establish whether a specific facility exists or is accessible. Equally, missing information about a secondary preference should not prevent the application from rejecting an obvious primary-purpose mismatch. A park can support a greenery request while its picnic permission remains unknown; it should not replace a requested reading room.

This project studies that boundary in a small catalogue from Ouhai, Wenzhou. The original research question asked whether multilingual semantic retrieval outperforms lexical methods for Chinese preference queries after applying identical evidence-supported hard constraints. The intended independent evaluation proved incomplete. Rather than manufacture final relevance metrics, this paper reports what the implementation and recorded experiments can establish: source-name recovery, runtime behavior, common filtering, source-tag consistency and the limits of available human judgments. It preserves the original question as unanswered at the level of general human recommendation quality.

The implementation contributes a shared-field retrieval pipeline, a versioned evidence model and a usable map application. A public engineering experiment makes the new comparison reproducible without distributing restricted mixed-source records. An additional diagnostic explains concrete activity-query failures using archived categories and explicit sport tags. Its counterfactual evidence gate exposes a trade-off between unsupported suggestions and empty results. Finally, annotation histories show how apparently complete grading work can still be insufficient for valid query-level effectiveness estimates.

These contributions concern integration and empirical diagnosis. The project reuses released pretrained models and introduces no new embedding architecture or local training. Its map shows source locations with uncertainty labels and external map handoff. It does not implement route optimization, a photograph collection, current-business verification or general language-model reasoning. The purpose component is a limited, inspectable set of rules informed by participant feedback, distinct from the frozen research rankings.

## 2 Related work

BM25 models lexical relevance through term statistics [1]. It remains a useful control because exact place names and recorded attributes can be informative even when users phrase other needs indirectly. Sentence-BERT [2] makes separately encoded sentence vectors practical for similarity search. Multilingual knowledge distillation [3] extends sentence representations across languages using translated examples. These studies motivate inference with an existing multilingual encoder, without implying that the present project trained or distilled one.

Dense Passage Retrieval [4] develops dual-encoder retrieval for question answering. SimCSE [5] examines contrastive learning for sentence representations, and Contriever [10] studies unsupervised contrastive retrieval and transfer. They provide context for representation learning, rather than systems reproduced in this experiment. BGE-M3 [6] supports dense, sparse and multi-vector retrieval over multilingual inputs. This implementation uses only its released dense CLS representation. Results here therefore concern one inference configuration, not the complete M3 training procedure or every supported retrieval branch.

Evaluation benchmarks caution against assuming that a larger embedding model wins every task. MTEB [7] compares embeddings across task families. MIRACL [8] emphasizes multilingual retrieval with human judgments. MMTEB [9] broadens multilingual evaluation, while BEIR [11] documents variation across retrieval domains and maintains BM25 as a meaningful baseline. Their results motivate controlled local evaluation but cannot supply missing judgments for this catalogue. A source-category diagnostic is narrower than the relevance evaluation used by such benchmarks.

Graded measures such as discounted cumulative gain distinguish early highly relevant results from partial matches [12]. They require a defensible judgment set and a consistent handling of missing labels. This project retains a frozen complete-judgment inclusion rule even after author review removes its only eligible historical query. Agreement between annotators is reported separately from ranking effectiveness. A high agreement value over a sampled numeric subset does not establish exhaustive coverage or independent test design.

Spatial applications add geographic and operational requirements. ItiNera [13] combines natural-language request decomposition with spatial optimization for urban itineraries. GeoLM [14] and SpaBERT [15] connect language or entity representations with geographic context. The present project has a narrower task: ranking source records and explaining the evidence available for them. It uses neither learned spatial embeddings nor itinerary optimization. This separation makes it possible to identify whether a failure concerns text retrieval, unsupported attributes, approximate coordinates or incomplete human evidence.

## 3 Data and source evidence

The project maintains three distinct snapshots. The historical evaluated corpus contains 49 mixed-source records. The current local product contains 151 records covering reading, museums, parks, retail, dining, KTV, entertainment and sports. A public OSM-only snapshot contains 114 records with archived responses, original requests, timestamps, identifiers, tags and SHA256 bindings. These are counts of source records, not independently verified unique destinations. Different OSM elements can describe the same physical place, and potential duplicates remain an explicit limitation.

Table 1. Dataset roles and boundaries

| Snapshot | Count | Role |
|---|---:|---|
| Historical mixed | 49 | Original judgments and rankings |
| Local product | 151 | Expanded application catalogue |
| Public OSM | 114 | Reconstructible engineering comparison |

The public catalogue combines two bounded OSM collections. Seventy-five activity additions include singing, cinema, fitness, swimming, pitches, playgrounds, sports centres, retail, pedestrian areas, restaurants and cafes. Sport descriptions use explicit tags when available: a general sports-centre category does not by itself prove basketball. A retail area or pedestrian way is not automatically described as a commercial street. These distinctions matter because a broad place type and a requested facility can disagree.

Each filterable field has a source value, evidence records and a status such as supported, unknown or conflicting. In the 114-record public evidence snapshot, every name is supported; 113 categories are supported and one category is conflicting. Addresses, seats and holdings are unknown for all 114 under the archived field rules. Unknown means that this evidence snapshot does not support the assertion. It does not prove absence of the real-world attribute. A conflict does not pass a source-only hard filter.

The local catalogue includes 37 government-source records whose redistribution compatibility with the mixed database remains unresolved. They remain local instead of being silently included in the public package. Published anonymous historical rankings and grade inputs reproduce metric arithmetic without distributing those source texts. Fresh original mixed-corpus inference remains conditional on lawful access to exact historical inputs. The public 114-record experiment is a separate reproducible study, not a replacement dataset inheriting old human labels.

OSM nodes and bounding-box centres also have different meanings. The local product displays 114 OSM source locations; the other 37 records remain in the list without invented coordinates. Hollow markers indicate approximate area centres, which can fall outside the relevant entrance or even the polygon. Geographic district identity, source-coordinate accuracy, current operations and entrance accessibility have not been independently established for every record. The interface retains these distinctions rather than converting a map marker into a verified destination.

## 4 Retrieval and recommendation method

All retrieval methods concatenate the same nonempty name, category, address and description fields in that order. Keyword overlap counts distinct shared Jieba tokens without IDF weights. BM25 uses Jieba segmentation with k1 = 1.5, b = 0.75 and epsilon = 0.25. Neither lexical method uses a stop-word list. Stable source identifiers resolve ties, and the frozen research rankings retain zero-overlap records to provide a complete ordering. These decisions are documented because generic words and tie ordering can strongly affect a small catalogue.

Dense retrieval encodes the same text profiles and query, normalizes vectors and ranks their dot products. For normalized query vector q and document vector d, the score is q dot d. Multilingual MPNet uses the published mean-pooling configuration with 768 dimensions and revision 4328cf26390c98c5e3c738b4460a05b95f4911f5. BGE-M3 uses dense CLS output with 1024 dimensions and revision 694b61558aea4ae2512ed8d0e189d5cf8adc2259. Sparse and multi-vector branches are outside this experiment. Scores from different methods are not comparable probabilities of satisfying a user.

Explicit hard conditions operate before ranking through one common source-fact pool. Every method receives the same eligible IDs. Unknown or conflicting evidence does not satisfy a hard condition. A limited language helper proposes supported categories and integer quantity conditions for user confirmation. Mandatory experiences that lack evidence, such as free access or proximity without a user location, cause clarification instead of silent relaxation. Preferences expressed as hopes or priorities remain soft unless the user explicitly confirms a condition.

The product layer separates a principal purpose, secondary preferences and excluded categories. On the small catalogue, it requests the full eligible backend ranking before removing primary-purpose nonmatches. It then orders candidates by purpose fit, documented preference support, relative recorded quantities where requested, and original retrieval rank. Vague expressions such as abundant seats do not inherit the historical 40-seat or 12,000-book thresholds. Shared-activity dates can include sports or reading, with the activity suggestion labeled as an ordinary-use inference and subject to participants' interests.

![Figure 1. Retrieval and evidence flow](../figures/final_pipeline_20261201.svg)

Figure 1. The product adds purpose handling and explanations around live retrieval. The frozen experimental ranking remains separate. Source-supported conditions, purpose inferences and unverified details have different roles.

Each card exposes source support, documented preferences, common-use inference and unverified information separately. A park can remain a greenery candidate without a statement that picnicking is allowed. A reading-room request does not fill empty slots with parks. The layer refuses to claim a supported category match where bound source facts are conflicting. These rules improve inspectability; their agreement with the feedback that motivated them is not an independent evaluation of recommendation quality.

The original research configuration used FP32. The interactive application and public engineering comparison use a declared streamed FP16 configuration with batch size four and maximum length 128. The longest public document contained 81 tokens, so none was truncated at this limit. A bounded loader validates tensor names and shapes and transfers checkpoint slices to the GPU. Earlier failures remain recorded. A process-level exclusion prevents overlapping project model workers, and a healthy model releases after 60 idle seconds. A subsequent explicit query may load it again; a failed configuration is not automatically retried.

## 5 Experimental protocol

The public engineering protocol was frozen before its recorded inference run. Thirty assistant-authored development queries form three equal groups: source-constructed unique names, activity paraphrases and multiple preferences. These are exposed development inputs, not independent human requests. Keyword, BM25 and BGE-M3 use the same corpus and four fields. Each query-method pair has five measured repeats after one warm-up per method, with query/method order shuffled using seed 5801. The schedule uses one BGE cold load, producing 450 measurements, three warm-ups, one cold call and 18 explicit-filter checks: 472 preserved observation rows in total.

Timing is descriptive. Backend search time excludes loading, transport and browser rendering. Server elapsed time includes retrieval-worker communication and enrichment but excludes earlier hard-pool setup and subsequent logging. First-call loading is reported separately. Repeats reuse the same requests and cannot be counted as independent user intents. Source-name recovery is an automatic lookup check using the frozen source ID, not an assessment of the place's real-world identity. Mean top-five Jaccard measures set overlap, not relevance.

Actual execution used Windows 11, Python 3.13.2, about 16 GB RAM and an NVIDIA GeForce RTX 4060 Laptop GPU. Recorded packages include PyTorch 2.10.0+cu126, Transformers 4.57.6, Sentence Transformers 5.2.0, Accelerate 1.12.0 and psutil 7.2.2. The course RTX A5000 and a Linux deployment have not been tested. All project weights, caches and generated results use D. Windows paging remains system-managed on C. Guards retain at least 5 GiB on C, 10 GiB on D and a maximum observed active-period C decline of 1 GiB.

A post-hoc source diagnostic adds a separate question: do the recorded activity results carry source tags consistent with the request's explicit activity? It includes all ten existing paraphrases F11-F20, rather than selecting requests by method performance. Assistant-authored target rules specify cinema, KTV, fitness, museum, park, mall, restaurant or cafe categories; basketball and tennis also require an explicit sport tag. These targets were defined after the original experiment. They are an interpretation of source-oriented requests, not human relevance grades or a preregistered test.

The diagnostic selects one preserved repeat per query-method pair after verifying all five rankings and scores are identical. It classifies each of 50 returned positions per method as source-supported, a known category/sport conflict, or unknown. The first-position count uses ten queries per method. A counterfactual gate retains only supported records inside the existing top five, preserving order and performing no backfill. It therefore examines removal and lost output yield, not the full product's corpus-wide ordering. No new model inference occurs in this analysis, and no significance test or population confidence interval is claimed.

## 6 Results and error analysis

All three methods recovered the frozen source ID at rank one for all ten unique-name requests. This easy construction includes the exact source name in the query. The shared success verifies identifier lookup under the recorded setup but cannot establish that recommendations satisfy everyday user needs. Repeated IDs, ordering and scores were identical across the recorded repeats for every method-query pair.

Table 2. Public engineering lookup and backend timing

| Method | Median ms | P95 ms | Name at 1 |
|---|---:|---:|---:|
| Keyword | 0.121 | 0.161 | 10/10 |
| BM25 | 0.237 | 0.332 | 10/10 |
| BGE-M3 FP16 | 12.298 | 13.992 | 10/10 |

BGE cold worker loading took 40.585 seconds and the first complete engine call took 45.703 seconds. Warm engine elapsed medians were 0.862, 0.974 and 13.703 milliseconds respectively. Thus a small warm-search cost does not describe first-use responsiveness. These measurements are specific to the recorded corpus, hardware and configuration. The five timing repeats do not justify a general latency confidence interval, and later application checks with different loading times are not pooled into this table.

Top-five mean Jaccard overlap was 0.7988 for keyword/BM25, 0.2786 for keyword/BGE and 0.3270 for BM25/BGE. The dense and lexical methods return different sets even though all recover the constructed names. This supports a claim about representation-dependent output, not which set a person would prefer. Differences are useful for inspection only when tied to a stated diagnostic criterion or valid human judgments.

The 18 explicit-filter checks preserved common supported pools across the three methods. KTV, pitch, park and mall conditions produced 2, 6, 20 and 5 eligible records. The conflicting category did not pass. Conditions requiring seats of at least 40 or holdings of at least 12,000 produced empty pools with all 114 records unknown for the relevant field. The latter checks demonstrate consistent evidence handling, not absence of real seating or books. An empty supported pool invokes no dense-model query.

The new diagnostic distinguishes source support from mere semantic proximity. First-position source support occurred for four keyword queries, three BM25 queries and all ten BGE queries. At five positions, keyword produced 20 supported records out of 50, BM25 produced 19 and BGE produced 36. Keyword's remaining 30 and BM25's remaining 31 positions were category conflicts. BGE's remaining positions comprised eight category conflicts, four explicit sport conflicts and two unknowns. Figure 2 and Table 3 report absolute counts to keep the denominator visible.

![Figure 2. Source support in recorded activity results](../figures/source_support_20261201.svg)

Figure 2. Archived-tag status across five returned positions for each of ten activity paraphrases. Repeated timings are deduplicated. Known conflict combines category and sport conflicts; unknown is preserved. These are post-hoc source-consistency counts, not human relevance accuracy.

Table 3. Post-hoc source diagnostic over ten queries

| Method | First | Support | Conflict | Unknown |
|---|---:|---:|---:|---:|
| Keyword | 4/10 | 20/50 | 30/50 | 0/50 |
| BM25 | 3/10 | 19/50 | 31/50 | 0/50 |
| BGE-M3 | 10/10 | 36/50 | 12/50 | 2/50 |

The examples reveal two different failure modes. For F11, requesting a place to watch a film, both lexical lists begin with dining records, while BGE places the cinema first. The catalogue's short category vocabulary and shared generic tokens can leave lexical methods with little discriminative overlap. Since frozen full rankings retain zero-overlap records, deterministic tie order can also fill later positions with unrelated types. This explains a mechanism to investigate without changing the preserved results or retuning tokenization after seeing them.

For F13, requesting basketball, BGE begins with two basketball-tagged pitches, followed by a skateboard pitch, a tennis court and a stadium whose sport is unspecified. Dense retrieval identifies the general activity neighbourhood but does not enforce the requested sport. The two explicit mismatches and unknown stadium illustrate why category similarity should not be promoted into a verified facility statement. In F20, requesting coffee, all five BGE results carry the target cafe category; the lexical lists contain one cafe among dining records. These examples remain source-tag observations, not assertions about current service or personal suitability.

The counterfactual fixed-top-five gate retains 20, 19 and 36 positions across the ten queries. It leaves five keyword queries and five BM25 queries with no returned candidate, while every BGE query retains at least one. Gated purity is guaranteed by its rule and therefore cannot serve as independent evidence of an improved recommender. The useful observation is the cost in result availability. A corpus-wide product gate can retrieve additional candidates from a complete ranking, whereas this saved-top-five analysis cannot reveal which backfilled records would be best. Its output should not be described as a measured ablation of the complete product.

## 7 Human evidence and product checks

The historical 49-record Pilot crossed eight exposed, AI-assisted convenience queries with the corpus. Its 392 handled decisions contain 349 numeric grades and 43 explicit unknowns; the latest entries comprise 369 UI-origin decisions and 23 disclosed AI-assisted corrections. Under the frozen complete-judgment rule, only one named query originally qualified. Keyword, BM25, multilingual MPNet and BGE obtained historical nDCG@5 values of 0.9515, 0.9241, 0.7262 and 0.7262 on that one query. Keyword and BGE were later supplements; they do not create an independent comparison across activity paraphrases.

A fixed 80-pair post-publication second-rater audit sampled ten candidates per original query without using model rank or the first rater's grade. It contains 78 numeric and two unknown second-rater decisions. The UI-origin paired numeric subset has 67 exact agreements among 71 pairs, or 94.4 percent, with linear weighted kappa 0.8754385965. A sensitivity subset including assisted corrections has 68 agreements among 74 pairs and linear kappa 0.8423855165. Six pairs with an unknown on either side are excluded from numeric agreement. These figures describe sampled consistency, not independent exhaustive relevance coverage.

The author then personally reviewed and locked 12 disputed or uncertain cases, saving nine numeric grades and three unknowns. That review uses prior opinions and occurs after publication, so it is not independent third-rater adjudication. Its versioned overlay yields 352 numeric judgments and 40 unknowns. Every original query now has at least one unknown, leaving zero eligible queries under the unchanged rule. No final reviewed nDCG, MRR, Recall, winner or confidence interval is manufactured. Original actions, rankings and pre-review arithmetic remain available as separate historical evidence.

The expanded product also received a separate 60-pair assisted spotcheck over 30 user-submitted requests and 151 source records. Two records per request were selected with fixed query-specific seeds without using model rank or suggestion grade. The participant completed and personally locked all 60: 43 grade 0, five grade 1, three grade 2 and nine unknown. Suggestions were visible, and several cases received conversational assistant guidance. The user reported writing the requests personally; independent held-out authorship has not been established. This sample therefore describes an assisted review rather than blind human ground truth.

The old conservative rules abstained on 39 of those 60 pairs. The participant gave numeric decisions to 30 of the 39 and retained nine unknowns. All 21 pairs with two numeric opinions agreed, but 20 of them were easy named-query nonmatches. Reporting this conditional subset as 100 percent audit accuracy would discard the main abstention problem. Participant feedback motivated the purpose layer's primary-mismatch and partial-support handling. Since that feedback informed implementation, the same sample supplies no independent accuracy estimate for the revised rules. The remaining 4,470 unreviewed pairs retain their assistant-rule provenance.

Fourteen public CPU functional cases check product behavior, including reading-versus-park mismatch, greenery plus unverified picnic permission, shopping versus reading, sport as a shared date activity, negation, explicit sport requirements and clarification. Four bounded live BGE requests separately exercised reading, greenery/picnic, basketball dates and singing on the local catalogue, with one cold load and a verified healthy idle release. These are finite integration checks. They create no human labels and do not extend the public latency benchmark or prove unrestricted reliability.

## 8 Discussion and limitations

The source diagnostic supports a bounded interpretation: on these ten exposed, assistant-authored activity paraphrases, the recorded BGE outputs align with the specified archived source tags more often than the lexical outputs. It does not establish better human relevance, general geographic transfer or a universal retrieval winner. The diagnostic targets were added after the experiment and narrow some activities to particular source categories. Incomplete tags can classify a plausible real-world match as unknown or conflicting. Relevance, tag consistency, access and personal preference remain distinct outcomes.

The main design implication is to separate retrieval from evidence enforcement. Embeddings can recall an activity family while ignoring an exact sport or a mandatory facility condition. A deterministic source filter can prevent unsupported assertions but can also remove every retrieved candidate. Conversely, treating all missing secondary details as a reason to abstain loses obvious main-purpose nonmatches and supported partial matches. The product addresses that problem by stating what is known, which use is inferred and what remains unverified, instead of presenting a single score as a complete factual answer.

The runtime repair illustrates another trade-off. Keeping a large model resident increased memory pressure and previously triggered a C-drive decline guard. A changed FP16 lifecycle passed two cold loads and two 60-second healthy releases while retaining stop thresholds. Subsequent bounded checks also completed and released model processes. Healthy release permits a later explicit load; it is not permission to restart a failed configuration. Cold starts remain substantial, and background applications or paging can change available headroom. These finite checks do not establish long-term reliability under arbitrary loads.

Threats to validity include the small local corpus, limited language and category coverage, potential entity duplicates, unverified coordinates and operations, incomplete source attributes, exposed convenience queries, post-hoc targets and non-independent timing repeats. The public and local catalogues differ, and old labels do not transfer to the expanded data. FP16 may change scores relative to historical FP32. Current published GPU dependencies reflect Windows execution; course A5000 and Linux portability remain unverified. No population relevance confidence interval is defensible from the final reviewed historical labels or the assisted 60-pair sample.

Future work would require a separately designed independent query set, source verification and genuinely independent judgments before claiming recommendation-effectiveness gains. It should compare purpose handling with and without corpus-wide filtering under a frozen protocol and examine output availability as well as relevance. The current fixed-top-five diagnostic provides a reproducible starting point, not a substitute for that experiment. Additional current facility evidence, identity reconciliation and verified entrances would be necessary for operational navigation or stronger destination guarantees.

## 9 Reproducibility and integrity

The public repository provides source modules, pinned requirements, exact pretrained model identifiers and hashes, archived OSM responses, evidence bindings, frozen queries, recorded observations and deterministic summaries. The 472-row engineering table and the new diagnostic can be recomputed without loading a model. Model inference has a separate explicit optional path with one-load limits and retained failures. No training or fine-tuning stage is claimed because this project reuses fixed pretrained weights. Private participant actions, personal software, credentials, caches and the mixed government-source database are excluded.

All published numbers correspond to actual preserved records or deterministic arithmetic over them. Source-only filtering, source-tag diagnostics and assisted human audit counts have separate names and denominators. Synthetic fixtures test software paths only. No unknown is silently changed to zero, no assistant suggestion is promoted to a human decision, and no old ranking or locked grade is rewritten to improve a result. The submitted code version remains preserved while later analysis and materials use a separate final-paper branch.

## 10 Conclusion

The project delivers a working AI place-retrieval prototype with shared-field lexical and dense search, explicit evidence handling and inspectable purpose explanations. Its public experiment shows reliable recovery of constructed source names and quantifies cold and warm runtime costs. A post-hoc diagnostic finds stronger BGE source-tag alignment on the ten recorded activity paraphrases, while revealing sport mismatches and a filtering-versus-availability trade-off. Human records expose incomplete evaluation coverage and excessive rule abstention; they do not support a final general relevance winner. The supported contribution is an executable, auditable system and bounded empirical findings, with independent effectiveness and operational verification left as explicit research limits.

## AI disclosure

OpenAI Codex and ChatGPT substantially assisted implementation, debugging, source inspection, development-query and diagnostic-target construction, analysis scripts, figures, manuscript and slide preparation. The public engineering queries and new source targets are assistant-authored. The user supplied UI judgments and locked author reviews; a second participant completed the sampled audit. Some historical corrections and conversational guidance were AI-assisted and are distinguished in the records. The assistant did not submit participant confirmations or invent missing opinions. The student remains responsible for personally checking cited sources, verifying conclusions, understanding the code and defending the work. Assistant verification does not assert that the student has read the references.

## References

[1] Robertson, S., and Zaragoza, H. (2009). The Probabilistic Relevance Framework: BM25 and Beyond. Foundations and Trends in Information Retrieval. https://doi.org/10.1561/1500000019

[2] Reimers, N., and Gurevych, I. (2019). Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks. EMNLP-IJCNLP. https://aclanthology.org/D19-1410/

[3] Reimers, N., and Gurevych, I. (2020). Making Monolingual Sentence Embeddings Multilingual using Knowledge Distillation. EMNLP. https://aclanthology.org/2020.emnlp-main.365/

[4] Karpukhin, V., et al. (2020). Dense Passage Retrieval for Open-Domain Question Answering. EMNLP. https://aclanthology.org/2020.emnlp-main.550/

[5] Gao, T., Yao, X., and Chen, D. (2021). SimCSE: Simple Contrastive Learning of Sentence Embeddings. EMNLP. https://aclanthology.org/2021.emnlp-main.552/

[6] Chen, J., Xiao, S., Zhang, P., Luo, K., Lian, D., and Liu, Z. (2024). M3-Embedding: Multi-Linguality, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation. Findings of ACL. https://aclanthology.org/2024.findings-acl.137/

[7] Muennighoff, N., Tazi, N., Magne, L., and Reimers, N. (2023). MTEB: Massive Text Embedding Benchmark. EACL. https://aclanthology.org/2023.eacl-main.148/

[8] Zhang, X., et al. (2023). MIRACL: A Multilingual Retrieval Dataset Covering 18 Diverse Languages. TACL. https://aclanthology.org/2023.tacl-1.63/

[9] Enevoldsen, K., et al. (2025). MMTEB: Massive Multilingual Text Embedding Benchmark. ICLR. https://proceedings.iclr.cc/paper_files/paper/2025/hash/fc0e3f908a2116ba529ad0a1530a3675-Abstract-Conference.html

[10] Izacard, G., et al. (2022). Unsupervised Dense Information Retrieval with Contrastive Learning. TMLR; author manuscript arXiv: 2112.09118. https://arxiv.org/abs/2112.09118

[11] Thakur, N., Reimers, N., Rücklé, A., Srivastava, A., and Gurevych, I. (2021). BEIR: A Heterogenous Benchmark for Zero-shot Evaluation of Information Retrieval Models. NeurIPS Datasets and Benchmarks; author manuscript. https://arxiv.org/abs/2104.08663

[12] Järvelin, K., and Kekäläinen, J. (2002). Cumulated Gain-based Evaluation of IR Techniques. ACM Transactions on Information Systems 20(4), 422–446. https://researchportal.tuni.fi/en/publications/cumulated-gain-based-evaluation-of-ir-techniques

[13] Tang, Y., et al. (2024). ItiNera: Integrating Spatial Optimization with Large Language Models for Open-domain Urban Itinerary Planning. EMNLP Industry Track. https://aclanthology.org/2024.emnlp-industry.104/

[14] Li, Z., Zhou, W., Chiang, Y.-Y., and Chen, M. (2023). GeoLM: Empowering Language Models for Geospatially Grounded Language Understanding. EMNLP. https://aclanthology.org/2023.emnlp-main.317/

[15] Li, Z., Kim, J., Chiang, Y.-Y., and Chen, M. (2022). SpaBERT: A Pretrained Language Model from Geographic Data for Geo-Entity Representation. Findings of EMNLP. https://aclanthology.org/2022.findings-emnlp.200/

## Data and software sources

OpenStreetMap contributors, ODbL attribution and terms: https://www.openstreetmap.org/copyright. Wenzhou reading-facility dataset 13759: https://data.wenzhou.gov.cn/jdop_front/detail/data.do?iid=13759. BAAI BGE-M3 model: https://huggingface.co/BAAI/bge-m3. Sentence Transformers multilingual MPNet: https://huggingface.co/sentence-transformers/paraphrase-multilingual-mpnet-base-v2. Leaflet 1.9.4 is distributed under BSD-2-Clause with archived provenance. Government/OSM mixed redistribution remains unresolved; only the separate OSM-only snapshot is included in the public data workflow.
