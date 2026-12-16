"""Contrôle du choix entre deux mots. Bilan séparé des doubles erreurs."""
from anticipate import corpus,body,stream,train,auc,Counter,np,re,json,hashlib,Path,sys,tempfile
from collections import defaultdict

def read(folder,book):
    s=corpus(folder)
    for line in Path('retry.sha256').read_text().splitlines():
        sha,name=line.split()
        raw=(folder/name).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==sha
        s.extend(r['row']['french-tinystories'] for r in json.loads(raw)['rows'])
    assert len(set(s))==1000
    data=book.read_bytes()
    assert hashlib.sha256(data).hexdigest()=='9af720d0cee3df47311b7dfcec9986c758fa08a2758bb0f9bd58e97de72d5c92'
    chapters=re.split(r'(?m)^[IVX]+--','\n'.join(data.decode().splitlines()[97:4809]))[1:]
    assert len(chapters)==22
    return s+chapters

def recall(keys,doc,take,old,new):
    # Mémoire figée. Mesurer aussi les contextes voisins partageant un mot.
    bank=defaultdict(Counter)
    features=[]
    for i,(a,b) in enumerate(keys):
        ids=[(0,a,b),(1,a),(2,b),(3,a,b,bool(take[i]))]
        if 300<=doc[i]<500:
            for k in ids:
                bank[k]['n']+=1
                bank[k]['a']+=int(old[i])
                bank[k]['b']+=int(new[i])
        row=[]
        for k in ids:
            c=bank.get(k,Counter())
            row.extend([np.log1p(c['n']), (c['a']+1)/(c['n']+4),(c['b']+1)/(c['n']+4)])
        features.append(row)
    return np.array(features)

def lif(doc,signals):
    # Petite population additionnelle. Fuite par occasion, réinitialisée par texte.
    v=np.zeros(4)
    trace=np.zeros(4)
    out=[]
    for i,u in enumerate(signals):
        if not i or doc[i]!=doc[i-1]:
            v.fill(0);trace.fill(0)
        v=.80*v+u
        spike=v>=1.35
        v[spike]=0
        trace=.65*trace+spike
        out.append(np.r_[spike,trace])
    return np.array(out)

def evaluate(texts,b):
    rows=list(stream(texts,b))
    d,k,_,x,old,new=zip(*rows)
    d=np.array(d);x=np.stack(x);old=np.array(old);new=np.array(new)
    p=train(x[:,:22],np.c_[old,new],(d>=100)&(d<300))
    take=p[:,1]>p[:,0]
    # Perte du choix de premier niveau quand l'autre réponse était juste.
    miss=np.where(take,old,new)
    hit=np.where(take,new,old)
    assert not (miss&hit).any()
    memory=recall(k,d,take,old,new)
    basic=np.c_[p,take,np.abs(p[:,1]-p[:,0])]
    local=np.c_[basic,x[:,:18]]
    assoc=np.c_[local,memory]
    inputs=np.c_[p,x[:,9:11]]
    spikes=lif(d,inputs)
    continuous=np.zeros_like(inputs)
    for i,z in enumerate(inputs):
        continuous[i]=z+(.8*continuous[i-1] if i and d[i]==d[i-1] else 0)
    assert np.array_equal(lif(np.array([0,1]),np.ones((2,4))),np.zeros((2,8)))
    variants={'scores':basic,'contexte':local,'paire':np.c_[local,memory[:,:3]],
              'associations':assoc,'faces':np.c_[assoc,x[:,22:]],
              'fuite':np.c_[assoc,continuous],'impulsions':np.c_[assoc,spikes]}
    scores={}
    for name,z in variants.items():
        scores[name]=train(z,np.c_[miss,hit],(d>=500)&(d<700))
    for label,m in [('réglage',(d>=700)&(d<1000)),('Ségur',d>=1000)]:
        print(label,'cas / bon choix / autre juste / deux faux',int(m.sum()),int(hit[m].sum()),int(miss[m].sum()),int((~(hit|miss))[m].sum()))
        print('référence seule / candidat seul',int(old[m].sum()),int(new[m].sum()))
        print('méthode AUC-erreur Brier gains pertes succès')
        for name,val in scores.items():
            swap=val[:,0]>val[:,1]
            wins=int((m&miss&swap).sum());lost=int((m&hit&swap).sum())
            print(name,auc(miss[m],val[m,0]),round(float(np.mean((val[m,0]-miss[m])**2)),6),
                  wins,lost,int(hit[m].sum())+wins-lost)
        if label=='réglage':
            best=min(scores,key=lambda a:np.mean((scores[a][m,0]-miss[m])**2))
            print('choix Brier',best)
        else:
            risk=scores[best][:,0]
            idx=np.flatnonzero(m)
            high=idx[np.argsort(-risk[idx],kind='stable')[:len(idx)//5]]
            print('quintile à risque',best,len(high),int(miss[high].sum()),'sur',int(miss[m].sum()))
            print('impulsions',int(spikes[m,:4].sum()),'sur',4*len(idx))
            # Rééchantillonnage apparié par chapitre.
            boot=np.random.default_rng(42).integers(0,22,(2000,22))
            denom=np.bincount(d[m]-1000,minlength=22)[boot].sum(1)
            for a,c in [('associations','contexte'),('faces','associations'),('impulsions','fuite'),(best,'scores')]:
                delta=(scores[a][m,0]-miss[m])**2-(scores[c][m,0]-miss[m])**2
                diff=np.bincount(d[m]-1000,weights=delta,minlength=22)[boot].sum(1)/denom
                print('delta Brier',a,c,np.round(np.quantile(diff,[.025,.975]),6))
    # Audit complémentaire après examen du transfert. Modèles appariés à 8 entrées.
    analog=np.zeros_like(spikes)
    for i,u in enumerate(inputs):
        prior=analog[i-1] if i and d[i]==d[i-1] else np.zeros(8)
        analog[i,:4]=.8*prior[:4]+u
        analog[i,4:]=.65*prior[4:]+analog[i,:4]
    matched=train(np.c_[assoc,analog],np.c_[miss,hit],(d>=500)&(d<700))
    delta=(scores['impulsions'][m,0]-miss[m])**2-(matched[m,0]-miss[m])**2
    diff=np.bincount(d[m]-1000,weights=delta,minlength=22)[boot].sum(1)/denom
    print('analogique 8',auc(miss[m],matched[m,0]),np.mean((matched[m,0]-miss[m])**2),
          'delta impulsions vs analogique 8',np.round(np.quantile(diff,[.025,.975]),6))
    # Recalcul de la contribution de huit poids par sortie, par évènements.
    # Entraîner deux sorties sur les huit signaux non normalisés pour
    # préserver la linéarité de la trace, sans écrêtage après intégration.
    learn=(d>=500)&(d<700)
    a=np.c_[np.ones(int(learn.sum())),spikes[learn]]
    target=np.c_[miss,hit][learn].astype(float)
    head=np.zeros((9,2))
    for _ in range(350):
        grad=a.T@(1/(1+np.exp(-a@head))-target)/len(a)
        grad[1:]+=.01*head[1:]
        head-=.25*grad
    weights=head[1:]
    state=np.zeros(2)
    for i,row in enumerate(spikes):
        if not i or d[i]!=d[i-1]:state.fill(0)
        fired=np.flatnonzero(row[:4])
        state=.65*state+weights[4+fired].sum(0)
        active=state+weights[fired].sum(0)
        assert np.allclose(active,row@weights,atol=1e-10,rtol=0)
    print('tête entraînée séparément, coefficients consultés dense / événements',len(idx)*16,int(spikes[m,:4].sum())*4)
    # Contrôle de la décision prudente de la génération antérieure.
    safe=(p[:,0]<.02)&take
    for name,q in [('mémoire',(d>=300)&(d<500)),('apprentissage',(d>=500)&(d<700)),('réglage',(d>=700)&(d<1000)),('Ségur',m)]:
        print('seuil 0.02',name,'avis, pertes, gains',int((safe&q).sum()),int((safe&q&old).sum()),int((safe&q&new).sum()))
    return scores

if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        evaluate(read(Path(sys.argv[1]),Path(sys.argv[2])),body(tmp))
