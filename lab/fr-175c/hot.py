"""Simulation de lectures de lignes Q8. Pas de mesure de latence."""
from collections import Counter, OrderedDict
from doubt import fixture, pack
import numpy as np

def replay(trace,hot,prefetch=False):
    bank=OrderedDict()
    fixed=set(hot)
    used=set()
    misses=0
    if prefetch:bank.update(dict.fromkeys(hot))
    for row in trace:
        for i in row:
            used.add(i)
            if i not in bank:
                misses+=1
                if len(bank)==128:
                    victim=next(k for k in bank if k not in fixed)
                    del bank[victim]
                bank[i]=None
            bank.move_to_end(i)
            assert len(bank)<=128
    return misses,misses+(len(hot) if prefetch else 0),len(set(hot)-used)

def run(f):
    def trace(data):
        return [list(np.flatnonzero(f.getx(s))) for s,_ in data]
    q,scale=pack(np.load('router.npy'))
    assert q.shape==(1088,6)
    train=trace(f.trainset)
    freq=Counter(i for row in train for i in row)
    # Taille choisie uniquement sur les commandes d'apprentissage.
    order=[i for i,n in freq.most_common()]
    sizes=(0,32,64,80,96,112,120)
    scores=[(replay(train,order[:n])[1],n) for n in sizes]
    hot=order[:min(scores)[1]]
    print('entraînement lectures/taille',scores)
    print('plage',min(hot),max(hot),'charge utile du cache',128*q.shape[1])
    assert set(hot)==set(range(512,576))
    print('les 64 lignes sont celles du langage, indices implicites')
    rng=np.random.default_rng(42)
    test=trace(f.testset)
    for name,rows in [('référence',test),('inversé',test[::-1]),('mélangé',[test[i] for i in rng.permutation(len(test))]),
                      ('une demande',test[:1]),('changement de domaine',trace([(t,0) for t in
                       ['une fraise','la pluie tombe','réponds à la question','où est le lac','dessine un triangle']]))]:
        lru=replay(rows,[])
        lazy=replay(rows,hot)
        early=replay(rows,hot,True)
        print(name,'octets LRU / épinglage à la demande / anticipé',*(6*r[1] for r in (lru,lazy,early)),
              'anticipés inutiles',early[2],'défauts à la demande après anticipation',early[0])
        assert early[1]>=lazy[1]
    assert replay(test,[])[1]*6==6444

if __name__=='__main__':run(fixture())
