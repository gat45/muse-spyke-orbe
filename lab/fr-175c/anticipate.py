"""Prédire la perte d'une réponse juste avant de remplacer le mot prédit."""
import ctypes as ct
import hashlib, json, re, subprocess, sys, tempfile
from pathlib import Path
from collections import Counter
import numpy as np
from practice import Student, fit, examples

def corpus(folder):
    def read(path,sha,offset):
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha:raise ValueError(path)
        rows=json.loads(raw)['rows']
        assert [x['row_idx'] for x in rows]==list(range(offset,offset+100))
        assert not any(x.get('truncated_cells') for x in rows)
        return [r['row']['french-tinystories'] for r in rows]
    texts=read(Path('../frrows'),'3fc5d31a81ff8151d0b5c09f3eb3c08f4870f9033942dcdae13467ab82d250ce',0)
    for line in Path('auditfr.sha256').read_text().splitlines():
        sha,name=line.split()
        texts+=read(folder/name,sha,int(name))
    assert len(set(texts))==len(texts)==700
    return texts

def body(d):
    lib=d+'/sense.so'
    subprocess.run(['gcc','-O2','-shared','-fPIC','sense.c','-o',lib,'-lm'],check=True)
    b=ct.CDLL(lib)
    b.observe.argtypes=[ct.c_void_p,ct.c_void_p]
    b.observe.restype=b.reset_body.restype=None
    return b

def stream(texts,b):
    counts=fit(examples(texts[:70]))
    controls=fit(examples(texts[70:90]))
    student=Student(counts)
    proposals=dict(student.propose(counts))
    danger={k for k in proposals if controls[k][student.predict(k)]}
    assert (len(proposals),len(danger))==(297,13)
    for doc,text in enumerate(texts):
        if doc<90:continue
        b.reset_body()
        words=re.findall(r"[^\W\d_]+",text.casefold())
        hist=Counter()
        last={words[0]:0} if words else {}
        prev_loss=0
        out=np.zeros(15,'f')
        for i in range(2,len(words)):
            k=tuple(words[i-2:i])
            last[words[i-1]]=i-1
            old=student.predict(k)
            new=proposals.get(k,old)
            c=counts[k]
            den=max(1,sum(c.values()))
            u=np.array([prev_loss,c[old]/den,c[new]/den,float(k in hist)],'f')
            b.observe(u.ctypes.data,out.ctypes.data)
            if k in proposals:
                v=controls[k]
                direct=[c[old]/den,c[new]/den,np.log1p(den),len(c)/den,
                        counts[k[1],][old]/sum(counts[k[1],].values())]
                memory=[np.log1p(v[old]),np.log1p(v[new]),np.log1p(sum(v.values()))]
                more=[np.log1p(i),prev_loss,float(k in hist)]
                upstream=float(i>=3 and counts.get((words[i-3],k[0]),{}).get(k[1],0)>0)
                for w in (old,new):
                    more += [1/(i-last[w]) if w in last else 0,float(w in last),
                             float(hist[k,w]>0)]
                    if w==old:more.append(upstream)
                # fige toutes les caractéristiques avant de révéler le mot
                x=np.array(direct+memory+more+list(out[11:])+list(out[:11]))
                yield doc,k,k in danger,x,words[i]==old,words[i]==new
            prev_loss=float(words[i]!=old)
            hist[k]+=1
            hist[k,words[i]]+=1

def train(x,y,mask):
    mu=x[mask].mean(0)
    sd=np.maximum(.05,x[mask].std(0))
    z=np.c_[np.ones(len(x)),np.clip((x-mu)/sd,-5,5)]
    a=z[mask]
    t=y[mask].astype(float)
    w=np.zeros((a.shape[1],2))
    def sigmoid(u):return 1/(1+np.exp(-np.clip(u,-30,30)))
    for _ in range(350):
        grad=a.T@(sigmoid(a@w)-t)/len(a)
        grad[1:]+=.01*w[1:]
        w-=.25*grad
    return sigmoid(z@w)

def auc(y,p):
    values,idx,c=np.unique(p,return_inverse=True,return_counts=True)
    rank=(c.cumsum()-(c-1)/2)[idx]
    n=int(y.sum())
    return round(float((rank[y].sum()-n*(n+1)/2)/(n*(len(y)-n))),4)

def run(texts,b):
    rows=list(stream(texts,b))
    # Les informations suivantes ne changent pas si la suite est modifiée.
    replay=list(stream(texts[:90]+['un jour c était un lac','un jour c était une nuit'],b))
    a,c=[[r for r in replay if r[0]==j and r[1]==('c','était')][0] for j in (90,91)]
    assert np.array_equal(a[3],c[3]) and a[4:]!=c[4:]
    doc,k,danger,x,old,new=zip(*rows)
    doc=np.array(doc);danger=np.array(danger);x=np.stack(x)
    old=np.array(old);new=np.array(new)
    assert np.isfinite(x).all() and not np.any(old&new)
    learn=(doc>=100)&(doc<300)
    tune=(doc>=300)&(doc<400)
    test=doc>=400
    print('occurrences apprentissage, réglage, contrôle',*[int(m.sum()) for m in (learn,tune,test)])
    def report(name,p,m):
        print(name,'AUC perte',auc(old[m],p[m,0]),'Brier perte',round(float(np.mean((old[m]-p[m,0])**2)),5),
              'AUC gain',auc(new[m],p[m,1]))
    y=np.c_[old,new]
    print('Brier fréquence constante',round(float(np.mean((old[test]-old[learn].mean())**2)),5))
    results={}
    for name,n in [('direct',5),('historique',8),('contexte',18),('monde',22),('SNN+monde',33)]:
        assert x.shape[1]==33
        p=train(x[:,:n],y,learn)
        report(name,p,test)
        results[name]=p
    # Choix uniquement sur le réglage, sans consulter les scores du contrôle.
    best=min(results,key=lambda name:np.mean((results[name][tune]-y[tune])**2))
    p=results[best]
    print('choix',best)
    for count in (0,1,2):
        m=test & (np.minimum(2,np.rint(np.expm1(x[:,5])))==count)
        print('pertes passées 0,1,2+',count,'pertes si remplacement',int(old[m].sum()),int(m.sum()))
    # Distinguer une répétition d'erreur d'une simple exposition plus fréquente.
    exposure=train(x[:,[0,1,2,3,4,7]],y,learn)
    report('direct+volume',exposure,test)
    only=train(x[:,[0,1,2,3,4,7,5]],y,learn)
    report('direct+volume+pertes',only,test)
    results['volume']=exposure
    results['volume+pertes']=only
    for v in (1,2,3,4):
        m=test & (np.rint(np.expm1(x[:,7]))==v)
        for past in [False,True]:
            z=m & ((x[:,5]>0)==past)
            print('expositions',v,'perte antérieure',past,'pertes / cas',int(old[z].sum()),int(z.sum()))
    # Les taux des 11 faces peuvent être redondants avec les autres entrées.
    print('faces non constantes',int((x[test,22:].std(0)>0).sum()))
    # Comparaison appariée Brier sur des récits entiers.
    rng=np.random.default_rng(42)
    boot=rng.integers(0,300,(1000,300))
    size=np.bincount(doc[test]-400,minlength=300)
    for u,v in [('volume+pertes','volume'),('historique','direct'),('contexte','historique'),('SNN+monde','monde')]:
        diff=(old[test]-results[u][test,0])**2-(old[test]-results[v][test,0])**2
        total=np.bincount(doc[test]-400,weights=diff,minlength=300)
        delta=total[boot].sum(1)/size[boot].sum(1)
        print('écart Brier',u,v,'IC bootstrap 95%',np.round(np.quantile(delta,[.025,.975]),6))

    def score(m,act):
        return tuple(int(np.sum(m & z)) for z in [act,act&new,act&old,~act&old,~act&new])
    # La correction est seulement simulée. La base reste l'unique sortie principale.
    def choose(th):
        return (p[:,1]>p[:,0]) & (p[:,0]<th)
    cut=max([0]+[v for v in (.01,.02,.03,.05,.08,.10,.15,.20) if score(tune,choose(v))[2]==0 and score(tune,choose(v))[1]>0])
    print('seuil sans perte sur réglage',cut)
    for name,m in [('ensemble',test),('13',test&danger),('autres',test&~danger)]:
        print(name,'cas',int(m.sum()),'gains / pertes systématiques',int(new[m].sum()),int(old[m].sum()))
        for label,act in [('max',p[:,1]>p[:,0]),('prudent',choose(cut))]:
            print(label,'tentatives, gains, pertes, pertes évitées, gains manqués',score(m,act))
        print('top2 référence puis candidat',int((old[m]|new[m]).sum()),'contre',int(old[m].sum()))
    print('13 par numéro, occurrences, gains possibles, pertes possibles, pertes prédites au seuil 0.5')
    for j,key in enumerate(sorted(set(k[i] for i in np.flatnonzero(danger)))):
        m=test&np.array([a==key for a in k])
        print(j+1,int(m.sum()),int(new[m].sum()),int(old[m].sum()),int((p[m,0]>=.5).sum()))
    print('contrôle de causalité et remise à zéro OK')
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        run(corpus(Path(sys.argv[1])),body(d))
