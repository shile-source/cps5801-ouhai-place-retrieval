import math
import pytest
from src.evaluation.external_poi import score_judged_pool,paired_cluster_interval


def test_native_gain_differs_from_old_exponential_local_gain():
    out=score_judged_pool(['b','a','c'],{'a':3,'b':1,'c':0})
    expected=(1+3/math.log2(3))/(3+1/math.log2(3))
    assert out['ndcg_at_5']==pytest.approx(expected)
    assert out['precision_at_3']==pytest.approx(1/3)
    assert out['mrr_judged_pool']==.5
    assert out['recall_at_5_judged_pool']==1


def test_no_unknown_imputation_or_partial_ranking():
    with pytest.raises(ValueError):score_judged_pool(['a'],{'a':None})
    with pytest.raises(ValueError):score_judged_pool(['a'],{'a':3,'b':0})
    with pytest.raises(ValueError):score_judged_pool(['a','a'],{'a':3})


def test_no_relevant_documents_does_not_invent_recall():
    out=score_judged_pool(['a'],{'a':0})
    assert out=={'ndcg_at_5':None,'precision_at_3':0,'mrr_judged_pool':0,'recall_at_5_judged_pool':None}


def test_cluster_resampling_identical_rankings_has_zero_difference():
    rows=[{'intent_group':g,'scores':{'a':{'m':v},'b':{'m':v}}} for g,v in [('one',1),('one',0),('two',.5)]]
    assert paired_cluster_interval(rows,'a','b','m',100)['ci95']==[0,0]
