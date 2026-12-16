"""Banc hôte. Aucun outil exécuté. Le vecteur de sortie classe les intentions."""
import ctypes as ct
import hashlib, re, subprocess, tempfile, unicodedata
from pathlib import Path
import numpy as np

def norm(s):
    return ' '.join(re.findall('[a-z0-9]+',unicodedata.normalize('NFD',s.lower()).encode('ascii','ignore').decode()))

def features(s):
    s=' '+norm(s)+' '
    x=np.zeros(512)
    for k in (3,4):
        for i in range(len(s)-k+1):
            x[int.from_bytes(hashlib.blake2s(s[i:i+k].encode(),digest_size=2).digest(),'little')%512]+=1
    return x/max(1,np.linalg.norm(x))

def load_model():
    data=Path('weights/seed0.bin').read_bytes()
    if hashlib.sha256(data).hexdigest()!='b121b33968dbb249773b443c8bad5c6aaebb859650f21e08bb5adbf611151757':
        raise ValueError('Utiliser le modèle de référence, ou qualifier la nouvelle empreinte')
    arrays=[]
    for shape in [(256,12),(96,64),(64,256)]:
        k=int(np.prod(shape))
        arrays.append(np.frombuffer(data,'i1',k,4).reshape(shape)*np.frombuffer(data,'<f4',1)[0])
        data=data[k+4:]
    return arrays

E,W,V=load_model()
def language(s):
    # Représentation du contexte final du MLP français gelé.
    return np.tanh(E[list(s.encode()[-8:].rjust(8))].ravel()@W)/8

def soft(z):
    p=np.exp(z-z.max())
    return p/p.sum()

def train(x,y,classes,epochs=80):
    w=np.zeros((x.shape[1],classes))
    for _ in range(epochs):
        z=x@w
        p=np.exp(z-z.max(1,keepdims=True))
        w+=2*x.T@(np.eye(classes)[y]-p/p.sum(1,keepdims=True))/len(x)
    return w

labels=['batterie','météo','heure','calcul','recherche','abstention']
phrases=[
 ['batterie','niveau de charge','énergie restante','autonomie'],
 ['météo','prévisions','pluie','temps dehors'],
 ['heure','horloge','heure locale','heure actuelle'],
 ['calcul','addition','somme','multiplie'],
 ['recherche','cherche sur Wikipédia','trouve une définition','encyclopédie'],
 ['bonjour','merci','raconte une histoire','aucune action']]
trainset=[(p+' '+s,j) for j,row in enumerate(phrases) for s in row for p in ['','affiche','donne moi','je veux','dis moi']]
testset=[(s,j) for j,row in enumerate([
 ['combien de batterie reste-t-il','quelle autonomie me reste','es-tu chargé','énergie disponible'],
 ['va-t-il pleuvoir','quel temps fera-t-il','bulletin météo','prévisions pour demain'],
 ['quelle heure est-il','lis ton horloge','il est quelle heure','donne le temps local'],
 ['calcule 3 plus 8','additionne 7 et 5','combien font 2 fois 6','multiplie 4 par 9'],
 ['recherche les abeilles','consulte Wikipédia pour Lyon','cherche le jasmin','définition de volcan'],
 ['salut toi','bonne nuit','ouvre la porte','joue de la musique']]) for s in row]
assert not {norm(x) for x,_ in testset}&{norm(x) for x,_ in trainset}
# Indice du dernier mot, sans prédiction lexicale à ce stade.
def lexical(s):
    return features(norm(s).split()[-1])
heads=[features,language,lexical]
def getx(s):
    return np.concatenate([h(s) for h in heads])
def fit(rows):
    x=np.array([getx(s) for s,_ in rows])
    return train(x,[j for _,j in rows],6)
for variant in [[features],[language],[lexical],[features,language,lexical]]:
    heads=variant
    w=fit(trainset)
    print('outils', [h.__name__ for h in heads],sum((getx(s)@w).argmax()==j for s,j in testset),len(testset))
np.save('router.npy',w.astype('f'))
print('erreurs',[(s,labels[int((getx(s)@w).argmax())]) for s,j in testset if (getx(s)@w).argmax()!=j])
# Lecture de signaux synthétiques. Le label futur est la voie dominante au pas suivant.
with tempfile.TemporaryDirectory() as d:
    lib=d+'/sense.so'
    subprocess.run(['gcc','-O2','-shared','-fPIC','sense.c','-o',lib,'-lm'],check=True)
    m=ct.CDLL(lib)
    m.observe.argtypes=[ct.c_void_p,ct.c_void_p]
    m.observe.restype=m.reset_body.restype=None
    def series(seed):
        m.reset_body()
        rng=np.random.default_rng(seed)
        u=np.clip(.5+.32*np.sin(np.arange(1201)[:,None]*[.043,.093,.119,.074]+rng.uniform(0,6,4))+rng.normal(0,.06,(1201,4)),0,1).astype('f')
        out=np.zeros((1200,15),'f')
        for a,b in zip(u,out):
            m.observe(a.ctypes.data,b.ctypes.data)
        assert np.isfinite(out).all()
        return np.c_[u[:-1],out][128:],u[1:].argmax(1)[128:]
    x,y=series(1)
    t,v=series(2)
print('persistance',np.mean(t[:,:4].argmax(1)==v))
for name,sl in [('snn',slice(4,15)),('world',slice(15,None)),('ensemble',slice(None))]:
    a=x[:,sl].astype(float)
    scale=np.maximum(a.std(0),.05)
    b=(t[:,sl]-a.mean(0))/scale
    a=(a-a.mean(0))/scale
    k=train(a,y,4)
    base=np.mean((b@k).argmax(1)==v)
    hits=[]
    for row,target in zip(b,v):
        p=soft(row@k)
        hits.append(p.argmax()==target)
        k+=.1*np.outer(row,np.eye(4)[target]-p)/(1+row@row)
    print(name,len(v),base,np.mean(hits))
# Apprendre la distribution du mot suivant après "réponse", selon le dernier mot.
from collections import defaultdict
first=['charge','prévisions','il','résultat','source','désolé']
counts=defaultdict(lambda:np.ones(6))
for s,j in trainset:
    counts[norm(s).split()[-1]][j]+=1
def word(s):
    c=counts.get(norm(s).split()[-1],np.ones(6))
    return c/c.sum()
# Tâche conditionnelle synthétique. Chaque commande porte sur l'une des quatre
# alertes. Action autorisée seulement si le canal demandé dominera au pas suivant.
# Les exemples croisés et les textes seuls n'autorisent jamais une action réelle.
def build(rows,signals,targets,seed):
    rng=np.random.default_rng(seed)
    pool=[(s,j) for s,j in rows if j<4]
    samples=[pool[i] for i in rng.integers(len(pool),size=len(signals))]
    result=np.array([j==k for (_,j),k in zip(samples,targets)]).astype(int)
    return [np.array([h(s) for s,_ in samples]) for h in (features,language,word)]+[signals[:,4:15],signals[:,15:]],result
# Projeter la commande sur quatre intentions avant de construire les interactions.
def project(h):
    rows=[(s,j) for s,j in trainset if j<4]
    return train(np.array([h(s) for s,_ in rows]),[j for s,j in rows],4)
def design(rows,signals,target,seed):
    parts,z=build(rows,signals,target,seed)
    for i,h in enumerate((features,language)):
        parts[i]=np.array([soft(r) for r in parts[i]@project(h)])
    parts[2]=parts[2][:,:4]
    return parts,z
A,Y=design(trainset,x,y,40)
def cross(parts,subset):
    q=np.concatenate([parts[i] for i in subset if i<3],axis=1)
    state=np.concatenate([parts[i] for i in subset if i>=3],axis=1)
    return np.c_[np.ones(len(q)),q,state,(q[:,:,None]*state[:,None,:]).reshape(len(q),-1)]
def balanced(y,p):
    return round(50*sum(np.mean(p[y==i]==i) for i in [0,1]),2)
for run in range(5):
    t,v=series(2+run)
    B,Z=design(testset,t,v,41+run)
    print("run",run)
    for subset in [(0,4),(0,1,2,4),(0,1,3,4),(0,2,3,4),(0,1,2,3),(0,1,2,3,4)]:
        a=cross(A,subset)
        b=cross(B,subset)
        mean=a.mean(0);mean[0]=0
        scale=np.maximum(a.std(0),.02);scale[0]=1
        a=(a-mean)/scale;b=(b-mean)/scale
        # Ridge avec seuil fixé avant évaluation. Les corrections arrivent après la prédiction.
        k=np.linalg.solve(a.T@a+10*np.eye(a.shape[1]),a.T@Y)
        old=k.copy()
        static=b@k>.5
        pred=[]
        for row,target in zip(b,Z):
            score=row@k
            pred.append(score>.5)
            k+=.12*row*(target-score)/(1+row@row)
        print('fusion',subset,'équilibrée % fixe/adaptée',balanced(Z,static),balanced(Z,np.array(pred)))
        if run==0 and subset in [(0,1,3,4),(0,1,2,3,4)]:
            artifact='gate.npz' if len(subset)==5 else 'gate_no_word.npz'
            np.savez(artifact,initial=old,adapted=k,mean=mean,scale=scale,
                     text=project(features),lm=project(language),words=np.array(sorted(counts)),
                     frequencies=np.array([counts[key] for key in sorted(counts)]))
            assert np.array_equal(np.load(artifact)['adapted'],k)
# Grammaire fermée. Refus par défaut, pas d'appel réseau ou action physique.
def check_request(s):
    if not re.fullmatch(r"[a-zA-ZÀ-ÿ0-9 ’']+",s): return None
    s=norm(s)
    if re.fullmatch(r'(?:affiche|donne moi) (?:la batterie|la meteo|l heure)',s):
        return s.split()[-1]
    match=re.fullmatch(r'(?:calcule|additionne) (\d{1,3}) (plus|et|fois) (\d{1,3})',s)
    if match:
        a,op,b=match.groups()
        return int(a)*int(b) if op=='fois' else int(a)+int(b)
    return None
for case in ['calcule -3 plus 8','calcule 3,2 plus 8','bonne nuit','ouvre la porte','joue de la musique','ne donne pas la météo','affiche la batterie et la météo','calcule 3 plus','efface tout','cherche sur internet']:
    assert check_request(case) is None
for i in range(100):
    for j in range(10):
        assert check_request(f'additionne {i} et {j}')==i+j
        assert check_request(f'calcule {i} fois {j}')==i*j
print('2000 calculs, 10 refus OK')
