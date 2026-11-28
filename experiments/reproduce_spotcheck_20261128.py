"""Check anonymous completed-audit arithmetic; no model or participant writes."""
import json
from pathlib import Path
from src.evaluation.spotcheck_summary import recompute_public_counts


def main():
    root=Path(__file__).resolve().parents[1]
    result=json.loads((root/'results/spotcheck_completed_20261128.json').read_text(encoding='utf-8'))
    actual=recompute_public_counts(result)
    if any(result[k]!=v for k,v in actual.items()):raise ValueError('Completed-audit arithmetic mismatch')
    if result['unreviewed_suggestions_promoted_to_human_labels']!=0 or result['full_corpus_relevance_metrics'] is not None:
        raise ValueError('Assisted audit cannot create full-corpus truth')
    print(json.dumps({'status':'anonymous_completed_audit_counts_reproduced',
        'actual_human_decisions':actual['human_decision_count'],'human_unknown':actual['human_unknown_count'],
        'old_abstentions_resolved_by_participant':actual['old_ai_unknown_now_human_numeric'],
        'participant_identity_or_independence_authenticated':False,'new_human_actions':0}))


if __name__=='__main__':main()
