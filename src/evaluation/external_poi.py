"""POINTREC judged-pool metrics; separate from the frozen local 0/1/2 protocol."""
import math
import random
from statistics import mean


def score_judged_pool(ranking, grades):
    """Use native 0..3 grades, linear TREC gain, and binary relevance >=3.

    The entire supplied candidate pool must have an explicit published judgment.
    Recall and MRR refer only to this pool, never to all POIs in a city.
    """
    if not grades or any(type(v) is not int or v not in range(4) for v in grades.values()):
        raise ValueError('Complete explicit native 0..3 judgments required')
    if len(ranking)!=len(set(ranking)) or set(ranking)!=set(grades):
        raise ValueError('Full permutation of the identical judged pool required')
    dcg=lambda values:sum(g/math.log2(i+2) for i,g in enumerate(values[:5]))
    ideal=dcg(sorted(grades.values(),reverse=True))
    relevant={p for p,g in grades.items() if g>=3}
    return {'ndcg_at_5':dcg([grades[p] for p in ranking])/ideal if ideal else None,
            'precision_at_3':sum(p in relevant for p in ranking[:3])/3,
            'mrr_judged_pool':next((1/i for i,p in enumerate(ranking,1) if p in relevant),0.0),
            'recall_at_5_judged_pool':sum(p in relevant for p in ranking[:5])/len(relevant) if relevant else None}


def paired_cluster_interval(rows, first, second, metric, repeats=10000, seed=5801):
    groups={}
    for row in rows:
        a,b=row['scores'][first][metric],row['scores'][second][metric]
        if a is not None and b is not None:groups.setdefault(row['intent_group'],[]).append(a-b)
    if len(groups)<2:return {'mean_difference':None,'ci95':None,'groups':len(groups)}
    values=list(groups.values());rng=random.Random(seed);samples=[]
    for _ in range(repeats):
        selected=[value for _ in values for value in rng.choice(values)]
        samples.append(mean(selected))
    samples.sort()
    return {'mean_difference':mean(v for group in values for v in group),
            'ci95':[samples[int(.025*(repeats-1))],samples[int(.975*(repeats-1))]],
            'groups':len(groups),'repeats':repeats,'seed':seed,
            'scope':'exploratory paired source-request-cluster bootstrap; not proof of local Chinese effectiveness'}
