"""Test de sensibilité. Les découpages se recouvrent, sans indépendance."""
from practice import Student, fit, examples, compare, promote
from pathlib import Path
import json
s=list(dict.fromkeys(r['row']['french-tinystories'] for r in json.loads(Path('../frrows').read_bytes())['rows'] if not r.get('truncated_cells')))
assert len(s)==100
for start in range(0,100,10):
    rows=s[start:]+s[:start]
    counts=fit(examples(rows[:70]))
    controls=fit(examples(rows[70:90]))
    base=Student(counts)
    candidate=Student(counts)
    for k,new in list(candidate.propose(counts)):
        candidate.validate(k,new,controls)
    result=compare(list(examples(rows[90:])),base,candidate)
    accepted=promote(base,candidate,result)
    print(start,*result,'admissible' if accepted else 'rejet')
    if not accepted:assert candidate.freeze()==base.freeze()
