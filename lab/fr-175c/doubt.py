"""Banc hors ligne. Exécuter depuis lab/fr-175c après fusion.py."""
import contextlib, io, os, tempfile
from pathlib import Path
from collections import OrderedDict, Counter
import numpy as np

def fixture():
    # Le script de référence régénère ses propres fichiers. Isoler ces écritures.
    root=Path.cwd()
    with tempfile.TemporaryDirectory() as d:
        wd=Path(d)/'lab/fr-175c'
        wd.mkdir(parents=True)
        for name in ['sense.c','weights','../../firmware']:
            (wd/name).symlink_to((root/name).resolve())
        try:
            os.chdir(wd)
            with contextlib.redirect_stdout(io.StringIO()):
                import fusion as f
            assert np.array_equal(np.load('router.npy'),np.load(root/'router.npy'))
            return f
        finally:
            os.chdir(root)

def pack(w):
    scale=np.float32(np.max(np.abs(w))/127 or 1)
    return np.rint(w/scale).clip(-127,127).astype('i1'),scale

class Rows:
    """Cache applicatif de lignes, hors cache du système."""
    def __init__(self,file,capacity):
        self.file=file
        self.limit=capacity
        self.cache=OrderedDict()
        self.reads=self.hits=0
    def get(self,i):
        if i in self.cache:
            self.hits+=1
            self.cache.move_to_end(i)
            return self.cache[i]
        self.file.seek(int(i)*6)
        row=np.frombuffer(self.file.read(6),'i1')
        assert len(row)==6
        self.reads+=1
        if self.limit:
            if len(self.cache)==self.limit:self.cache.popitem(last=False)
            self.cache[i]=row
        return row

def traffic(f):
    w=np.load('router.npy')
    q,s=pack(w)
    xs=np.array([f.getx(t) for t,_ in f.testset])
    y=np.array([k for _,k in f.testset])
    p=(xs@w).argmax(1)
    z=xs@q*s
    print('routeur octets FP32 / Q8 avec échelle',w.nbytes,q.nbytes+4,
          'corrects /24',sum(p==y),sum(z.argmax(1)==y),'changements',sum(p!=z.argmax(1)))
    with tempfile.TemporaryFile(buffering=0) as file:
        file.write(q.tobytes())
        for size in (0,128,len(q)):
            bank=Rows(file,size)
            for cycle in range(2):
                start=bank.reads
                for x,ref in zip(xs,z):
                    pred=np.zeros(6)
                    for i in np.flatnonzero(x):
                        pred+=x[i]*bank.get(i)
                    np.testing.assert_allclose(pred*s,ref,atol=1e-6)
                print('lignes max',size,'tour',cycle+1,'octets lus hors échelle',6*(bank.reads-start),
                      'hits cumulés',bank.hits,'lignes résidentes',len(bank.cache))

# Texte et prédiction physique toujours présents. L, S et M ajoutent
# respectivement le langage, le réseau impulsionnel et le dernier mot.
masks=[(0,4),(0,1,4),(0,3,4),(0,1,3,4),(0,1,2,3,4)]
def fit(f,mask):
    a=f.cross(f.A,mask)
    mean=a.mean(0);mean[0]=0
    scale=np.maximum(a.std(0),.02);scale[0]=1
    x=(a-mean)/scale
    w=np.linalg.solve(x.T@x+10*np.eye(x.shape[1]),x.T@f.Y)
    # Replier la normalisation sur la constante avant quantification.
    w=w/scale
    w[0]-=mean@w
    return w

def trace(f,seed,models):
    t,v=f.series(seed)
    b,y=f.design(f.testset,t,v,100+seed)
    return np.array([f.cross(b,k)@w for k,w in zip(masks,models)]).T,y

def bucket(row):
    # Seul le score de base est consulté pour choisir le complément.
    return int(np.searchsorted([.1,.25,.4,.5,.6,.75,.9],row[0]))

def evaluate(f):
    raw=[fit(f,k) for k in masks]
    packed=[pack(w) for w in raw]
    models=[q.astype(float)*s for q,s in packed]
    sizes=np.array([q.nbytes+4 for q,s in packed])
    print('octets têtes Q8',sizes,'FP32',sum(w.size*4 for w in raw))
    train=[trace(f,j,models) for j in range(11,15)]
    # Statistiques distinctes par classe pour compenser le déséquilibre.
    totals=np.zeros((8,2),dtype=int)
    faults=np.zeros((8,2,len(models)),dtype=int)
    for scores,y in train:
        for row,k in zip(scores,y):
            b=bucket(row)
            totals[b,k]+=1
            faults[b,k]+=(row>.5)!=k
    assert np.all(totals.sum(0)>0)
    # Erreurs pondérées par la fréquence globale, puis par la taille à égalité.
    loss=(faults/totals.sum(0)[None,:,None]).sum(1)
    choice=np.argmin(loss,axis=1).astype('u1')
    print('sélection apprise par intervalle',choice,'table octets',choice.nbytes)
    out=[];truth=[];held=[];calls=Counter()
    for j in range(21,26):
        scores,y=trace(f,j,models)
        full,_=trace(f,j,raw)
        held.extend(full>.5)
        for row,k in zip(scores,y):
            i=int(choice[bucket(row)])
            calls[i]+=1
            agreement=(row[0]>.5)==(row[i]>.5)
            reason='désaccord' if not agreement else 'marge' if abs(row[i]-.5)<.10 else 'accepté'
            out.append((row>.5,i,reason))
            truth.append(k)
    y=np.array(truth)
    allp=np.array([r[0] for r in out])
    pred=np.array([r[0][r[1]] for r in out])
    accept=np.array([r[2]=='accepté' for r in out])
    for i,mask in enumerate(masks):
        print(mask,'équilibrée % flottant / Q8',f.balanced(y,np.array(held)[:,i]),f.balanced(y,allp[:,i]))
    print('appels',sorted(calls.items()),'équilibrée % sélection',f.balanced(y,pred))
    print('bilan',Counter(r[2] for r in out),'erreurs avant',sum(pred!=y),'sur',len(y),
          'après',sum(pred[accept]!=y[accept]),'sur',sum(accept))
    for k in [0,1]:
        a=accept & (y==k)
        print('classe',k,'acceptés',sum(a),'sur',sum(y==k),'erreurs acceptées',sum(pred[a]!=k))
    print('octets résidents têtes + table',8+sum(sizes[i] for i in set(calls)|{0}),
          'coefficients consultés par cas',round(sizes[0]-4+sum((sizes[i]-4)*n for i,n in calls.items() if i)/len(y),2))
    print('désaccords utiles / nuisibles face à la base',sum((pred==y)&(allp[:,0]!=y)),sum((pred!=y)&(allp[:,0]==y)))
    assert len(out)==5360 and not np.any(accept & (pred!=allp[:,0]))

if __name__=='__main__':
    f=fixture()
    traffic(f)
    evaluate(f)

def calibrate(f):
    # Deuxième expérience, calibration et contrôle sur des séquences disjointes.
    models=[q.astype(float)*s for q,s in (pack(fit(f,k)) for k in masks)]
    def batches(start,n):
        return list(zip(*[trace(f,j,models) for j in range(start,start+n)]))
    rows,targets=batches(31,4)
    x,y=np.vstack(rows),np.concatenate(targets)
    thresholds=np.arange(.05,.56,.01)
    def cost(p):
        return .5*(p[y==0].mean()+(~p[y==1]).mean())
    def tune(r):
        return min((cost(r>t),t) for t in thresholds)
    losses,th=map(np.array,zip(*(tune(r) for r in x.T)))
    # Chercher un complément du petit modèle dans ses zones de faiblesse.
    bins=np.array([.1,.2,.3,.4,.5,.6,.7])
    idx=np.searchsorted(bins,x[:,0])
    weights=.5/np.bincount(y)[y]
    err=((x>th)!=y[:,None])*weights[:,None]
    pick=np.array([np.argmin(err[idx==i].sum(0)) if sum(idx==i)>=80 else 0 for i in range(8)],'u1')
    print('seuils',th,'choix',pick)
    def decide(first,read):
        i=int(pick[np.searchsorted(bins,first)])
        second=read(i) if i else first
        a,b=first>th[0],second>th[i]
        reason='désaccord' if a!=b else 'marge' if abs(second-th[i])<.05 else 'accepté'
        return int(b),reason
    # Vérification en calcul conditionnel des têtes. Entrées préparées en amont.
    log=[];refs=[];calls=Counter()
    for j in range(41,46):
        t,v=f.series(j)
        parts,labels=f.design(f.testset,t,v,100+j)
        for h in range(len(labels)):
            single=[u[h:h+1] for u in parts]
            def read(i):
                calls[i]+=1
                return float((f.cross(single,masks[i])@models[i])[0])
            log.append(decide(read(0),read))
        refs.append(np.column_stack([f.cross(parts,m)@w for m,w in zip(masks,models)]))
        if j==41:truth=list(labels)
        else:truth.extend(labels)
    r=np.vstack(refs)
    y=np.array(truth)
    pred=np.array([p for p,_ in log])
    keep=np.array([why=='accepté' for _,why in log])
    route=pick[np.searchsorted(bins,r[:,0])]
    assert np.array_equal(pred,(r>th)[np.arange(len(y)),route])
    assert calls[0]==len(y) and sum(calls.values())==len(y)+np.count_nonzero(route)
    print('contrôle inédit, équilibrée % seuil initial',f.balanced(y,r[:,0]>.5),
          'seuils ajustés par tête',[f.balanced(y,col>t) for col,t in zip(r.T,th)])
    print('cascade',f.balanced(y,pred),'retenus',f.balanced(y[keep],pred[keep]),Counter(w for _,w in log))
    for k in range(2):
        a=y==k
        print('classe',k,'avant doute erreurs/total',sum(pred[a]!=k),sum(a),
              'après',sum(pred[a&keep]!=k),sum(a&keep))
    print('appels',sorted(calls.items()),'coefficients moyens',sum(models[i].size*n for i,n in calls.items())/len(y),
          'budget Q8 actif avec seuils et bornes FP32',sum(models[i].size+4 for i in calls)+pick.nbytes+4*(len(bins)+len(th)))
    print('corrections/régressions vs base ajustée',sum((pred==y)&((r[:,0]>th[0])!=y)),sum((pred!=y)&((r[:,0]>th[0])==y)))

if __name__=='__main__':
    calibrate(f)
