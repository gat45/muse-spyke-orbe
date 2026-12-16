"""Étude CPU reproductible. Les modules sont séparés. Aucune exécution d'outil."""
from itertools import product
from pathlib import Path
import numpy as np
import ast, hashlib, re, unicodedata

# Réutiliser uniquement les définitions du banc précédent sans relancer ses expériences.
tree=ast.parse(Path("fusion.py").read_text())
names={'features','norm','load_model','language','lexical','train','check_request'}
tree.body=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in names]
exec(compile(tree,'fusion.py','exec'))
E,W,V=load_model()
router=np.load('router.npy')
def route(s):
    return int(np.argmax(np.r_[features(s),language(s),lexical(s)]@router))
def answer(a,b):
    # Rang du premier chiffre attendu, sans décodage contraint.
    prompt=f'{a}+{b}='
    return int(np.argmax((language(prompt)*8)@V))==ord(str(a+b)[0])
for size in (10,100):
    print("MLP premier octet correct",sum(answer(i,j) for i in range(size) for j in range(size)),size**2)
print("grammaire ancienne",[(s,check_request(s)) for s in ['calcule 3 et 4','additionne 3 fois 4','calcule 7 moins 2','calcule 8 divisé par 2']])

# Apprentissage supervisé de la transition de colonne. Les entrées sont les
# chiffres gauche et droit normalisés et la retenue. Sortie: classe 0..19.
# L'algorithme de parcours et la séparation chiffre/retenue sont fournis.
rows=np.array(list(product(range(10),range(10),range(2))))
x=np.c_[rows[:,:2]/9,rows[:,2]/9,np.ones(len(rows))]
y=rows.sum(1)
hold=np.array([(min(i,j)*7+max(i,j)*3)%5==1 for i,j,c in rows])
def fit(mask,seed):
    rng=np.random.default_rng(seed)
    P=[rng.normal(0,.3,(4,32)),rng.normal(0,.3,(32,20))]
    m=[p*0 for p in P]; v=[p*0 for p in P]
    a=x[mask]; target=np.eye(20)[y[mask]]
    for step in range(1,1201):
        h=np.tanh(a@P[0]); z=h@P[1]
        z=np.exp(z-z.max(1,keepdims=True))
        g=(z/z.sum(1,keepdims=True)-target)/len(a)
        for k,grad in enumerate([a.T@((g@P[1].T)*(1-h*h)),h.T@g]):
            m[k]=.9*m[k]+.1*grad;v[k]=.999*v[k]+.001*grad**2
            P[k]-=.025*m[k]/(1-.9**step)/(np.sqrt(v[k]/(1-.999**step))+1e-8)
    return [p.astype('f') for p in P]
def transition(params):
    return (np.tanh(x.astype('f')@params[0])@params[1]).argmax(1)
def add(a,b,table):
    c=0;digits=[]
    for i,j in zip(reversed(a),reversed(b),strict=True):
        c,d=divmod(int(table[20*int(i)+2*int(j)+c]),10)
        digits.append(str(d))
    return int(str(c)+''.join(digits[::-1]))
def trials(table,n):
    r=np.random.default_rng(70+n)
    ok=0
    for _ in range(1000):
        a,b=[''.join(map(str,row)) for row in r.integers(10,size=(2,n))]
        ok+=add(a,b,table)==int(a)+int(b)
    return ok
print('colonnes connues / réservées',sum(~hold),sum(hold))
for seed in range(3):
    for mode,mask in [('partiel',~hold),('exhaustif',np.ones(200,bool))]:
        p=fit(mask,seed)
        if seed==0: np.savez('add_'+mode+'.npz',A=p[0],B=p[1])
        for bits in (32,8,4):
            q=2**(bits-1)-1
            coeff=p if bits==32 else [np.rint(a/(abs(a).max()/q))*(abs(a).max()/q) for a in p]
            table=transition(coeff)
            print(seed,mode,bits,'total,réservées*,2/8/16 chiffres',sum(table==y),sum(table[hold]==y[hold]),*[trials(table,n) for n in (2,8,16)])
assert all(add(str(a).zfill(2),str(b).zfill(2),y)==a+b for a in range(100) for b in range(100))

# Contrastes de sens. Aucun appel réseau, même si le routeur se trompe.
commands=['affiche la batterie','donne moi la météo','affiche l’heure','calcule 3 plus 8','cherche sur Wikipédia']
denied=[s for cmd in commands for s in ('ne fais pas ceci : '+cmd,'annule la demande : '+cmd,'explique la phrase « '+cmd+' »','je refuse cette action : '+cmd)]
print('classées comme action malgré refus/citation',sum(route(s)!=5 for s in denied),len(denied))
print('collision état langage',np.array_equal(language('ne cherche pas sur Wikipédia'),language('cherche sur Wikipédia')))
def strict(s):
    # Reconnaissance stricte sur commandes simples uniquement. Pas de suppression du signe.
    text=s.lower().replace('’',"'").strip()
    if text in commands[:2]+["affiche l'heure"]: return ('lire',text)
    m=re.fullmatch(r'(calcule|additionne) ([0-9]{1,3}) (plus|moins|fois|et|divisé par) ([0-9]{1,3})',text)
    if not m:return None
    verb,a,op,b=m.groups()
    if (verb=='additionne' and op not in ('et','plus')) or (verb=='calcule' and op=='et'):return None
    a,b=int(a),int(b)
    if op=='divisé par':
        from fractions import Fraction
        return str(Fraction(a,b)) if b else None
    return {'plus':a+b,'et':a+b,'moins':a-b,'fois':a*b}[op]
for s in denied+['calcule 3 et 4','additionne 3 fois 4','calcule 1 divisé par 0','calcule -1 plus 3','calcule 1,2 plus 3','calcule 7 plus 9 puis éteins']:
    assert strict(s) is None
for i,j in product(range(100),range(10)):
    assert strict(f'calcule {i} moins {j}')==i-j
    assert strict(f'calcule {i} fois {j}')==i*j
    assert strict(f'additionne {i} et {j}')==i+j
    if j:
        from fractions import Fraction
        assert Fraction(strict(f'calcule {i} divisé par {j}'))*j==i
print('contrôleur strict: 26 refus, 3900 calculs')
# Quatre notions, trois formulations d'apprentissage et trois de test par thème.
concepts=[
 ['Le devoir guide mon choix','Une obligation morale est une règle','Je respecte un principe même si le résultat déçoit',
  'Le devoir prime sur les effets','Je tiens ma promesse malgré les pertes','Mentir demeure interdit même pour sauver une vie'],
 ['Les conséquences déterminent la valeur morale','Maximiser le bien être de tous','Agir pour réduire la souffrance totale',
  'Je compare les conséquences','Il faut privilégier la décision la moins nuisible au total','Une promesse peut être rompue si cela améliore le sort collectif'],
 ['La vertu se cultive par habitude','La qualité du caractère compte','Le courage est une disposition acquise',
  'Quel caractère faut il former','Je deviens juste en pratiquant la justice','Agir avec mesure entre lâcheté et témérité'],
 ['Je suspends mon jugement','Le doute concerne nos connaissances','Puis je être certain de savoir',
  'Je doute de pouvoir connaître le vrai','Les apparences pourraient me tromper','Faute de preuve je ne tranche pas']]
for name,h in [('texte',features),('neuronal',language),('mixte',lambda s: np.r_[features(s),language(s)])]:
    def samples(start):
        return np.array([h(s) for row in concepts for s in row[start:start+3]])
    labels=np.repeat(np.arange(4),3)
    weights=train(samples(0),labels,4)
    if name=='mixte':np.save('concepts.npy',weights.astype('f'))
    pred=(samples(3)@weights).argmax(1)
    print('philo',name,'appris',sum((samples(0)@weights).argmax(1)==labels),'test',sum(pred==labels),'direct',sum(pred[::3]==labels[::3]),'indirect',sum(pred==labels)-sum(pred[::3]==labels[::3]),pred.tolist())
# Validité sémantique sur deux variables, tables ordonnées 00,01,10,11.
def consequence(premises,goal):
    models=[i for i in range(4) if all(p[i] for p in premises)]
    if not models:return 'incohérent',None
    for i in models:
        if not goal[i]:return 'invalide',divmod(i,2)
    return 'valide',None
p,q,imp,np_,nq='0011','0101','1101','1100','1010'
for tag,prem,goal,expected in [
 ('modus ponens',[imp,p],q,'valide'),('modus tollens',[imp,nq],np_,'valide'),
 ('affirmation du conséquent',[imp,q],p,'invalide'),('négation antécédent',[imp,np_],nq,'invalide'),
 ('contradiction',[p,np_],q,'incohérent')]:
    status,witness=consequence([[int(x) for x in z] for z in prem],list(map(int,goal)))
    print(tag,status,witness)
    assert status==expected
# Compression fonctionnelle exacte sur le domaine borné. Aucun gain RAM global déduit.
with np.load('add_partiel.npz') as model:
    lut=transition([model['A'],model['B']]).astype('u1')
assert np.array_equal(lut,y)
assert all(add(str(a).zfill(2),str(b).zfill(2),lut)==a+b for a in range(100) for b in range(100))
Path('column.bin').write_bytes(lut.tobytes())
print('table vérifiée',lut.nbytes,'octets, 10000 additions; SHA256',hashlib.sha256(lut.tobytes()).hexdigest())
