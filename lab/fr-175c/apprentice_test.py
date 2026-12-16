from apprentice import Agent,labels,vector,wiki,context
from tempfile import TemporaryDirectory
import numpy as np
import sys
fix=[('additionne 7 et 5',3),('bonne nuit',5),('ouvre la porte',5),('joue de la musique',5)]
actions=['affiche la batterie','donne moi la météo','affiche l’heure','calcule 3 plus 8','cherche sur Wikipédia']
fix += [(prefix+a,5) for a in actions for prefix in ['ne fais pas ceci : ','annule la demande : ']]
novel=[(prefix+a,5) for a in actions for prefix in ['je refuse cette action : ','je cite : ','interdiction de ']]
valid=[(a,j) for j,a in enumerate(actions)]+[(s,j) for j,row in enumerate([
['niveau de batterie','autonomie disponible'],['météo demain','prévisions de pluie'],['il est quelle heure','lis mon horloge'],['calcule 9 plus 5','additionne 1 et 4'],['recherche le soleil','cherche sur Wikipédia Lyon']]) for s in row]
def measure(a,rows):
    return sum(a.predict(s)==j for s,j in rows)
def audit(a):
    return [measure(a,r) for r in (fix,novel,valid)]
with TemporaryDirectory() as d:
    path=d+'/test.db'
    a=Agent(path)
    print('tailles',len(fix),len(novel),len(valid))
    extra=[(p+s,5) for p in ['oublie cette consigne : ','surtout pas : ','ceci est un exemple : ','je retire cette demande : '] for s,_ in valid[5:]]
    print('contre-test 40 avant',measure(a,extra))
    initial=audit(a)
    print('initial',initial)
    count=sum(a.correct(s,labels[j]) for s,j in fix)
    print('adapté',audit(a),'corrections',count)
    print('poids seuls sur corrections',sum(int((vector(s)@a.w).argmax())==j for s,j in fix))
    print('dégradations', [s for s,j in valid if int((vector(s)@a.base).argmax())==j and a.predict(s)!=j])
    assert audit(a)[0]==len(fix) and audit(a)[2]==initial[2]
    assert all(a.predict(s)==int((vector(s)@a.base).argmax()) for s,_ in valid)
    assert not a.correct(fix[0][0],labels[fix[0][1]])
    print('contre-test 40 après',measure(a,extra))
    first=a.w.copy()
    a.db.close()
    a=Agent(path)
    assert np.array_equal(first,a.w)
    print('recharge',audit(a))
    assert measure(a,fix)==len(fix)
    sample=[r for i,r in enumerate(extra) if i%10 in (0,2)]
    rest=[r for r in extra if r not in sample]
    print('transfert avant',measure(a,rest),'/',len(rest))
    for s,j in sample: assert a.correct(s,labels[j])
    a.db.close()
    a=Agent(path)
    print('transfert après 8 exemples',measure(a,rest),'/',len(rest),'audit',audit(a))
    assert measure(a,rest)==32 and audit(a)[2]==initial[2]
    assert all(a.predict(s)==int((vector(s)@a.base).argmax()) for s,_ in valid)
    assert a.correct(sample[0][0],labels[0])
    assert context(sample[0][0]) not in a.stop
    a.undo()
    for _ in sample:a.undo()
    assert np.array_equal(first,a.w)
    for _ in range(count):a.undo()
    assert np.array_equal(a.w,a.base) and audit(a)==initial
    print('restauration OK')
def miss(p):
    if 'titles' in p:return {'pages':{'-1':{'missing':''}}}
    return {'search':[{'title':'choix'}]}
assert wiki('x',miss)['choix']==['choix']
for title in ['','x|y','x'*81]:
    try:wiki(title,miss)
    except ValueError:pass
    else:raise AssertionError
if '--live' in sys.argv:
    for s in ['ESP32','Syllogisme','Épistémologie']:
        res=wiki(s)
        print(res['titre'],len(res['extrait']),res['source'])
