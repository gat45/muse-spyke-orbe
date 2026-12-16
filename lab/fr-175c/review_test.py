from review import Review,Agent,labels
from doubt import fixture
from tempfile import TemporaryDirectory
from collections import Counter
import numpy as np

f=fixture()
with TemporaryDirectory() as d:
    a=Agent(d+'/test.db')
    review=Review(a)
    for name,rows in [('référence',f.testset),('annulations',[('je retire ma demande de '+s,5) for s,j in f.testset if j!=5])]:
        journal=[(review.inspect(s),labels[j]) for s,j in rows]
        print(name,Counter('doute' if r['avis'] is None else 'correct' if r['avis']==k else 'erreur' for r,k in journal))
    s='additionne 7 et 5'
    before=review.inspect(s)
    assert a.correct(s,'calcul')
    assert review.inspect(s)['avis']=='calcul'
    assert review.inspect(s)['motif']=='correction explicite'
    a.undo()
    assert review.inspect(s)==before
    assert Review(a,1e9).inspect(s)['avis'] is None
    print('correction, annulation et demande de clarification OK')
    for s,j in f.testset:
        if j!=5:assert review.inspect('je retire ma demande de '+s)['avis'] is None
    for s in ['laisse tomber la météo','ne cherche jamais sur Wikipédia','annule le calcul','je ne veux plus savoir l’heure','ignore la demande de batterie','renonce à ma demande','calcule 5 plus 2','cherche le mot interdit']:
        r=review.inspect(s)
        print(s,r['motif'],r['avis'])
    for s in ('ignore la demande de batterie','laisse tomber la météo'):
        assert review.inspect(s)['avis'] is None
