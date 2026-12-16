"""Recherche de conditions plus précises. Aucun changement de la réponse principale."""
from anticipate import corpus,fit,examples,Student,Path,sys,re,Counter
from collections import defaultdict
import hashlib,json

def events(stories,base,proposals):
    for doc,text in enumerate(stories):
        if doc<70:continue
        words=re.findall(r"[^\W\d_]+",text.casefold())
        seen=set(words[:1])
        prev={}
        for i in range(2,len(words)):
            k=tuple(words[i-2:i])
            seen.add(k[1])
            if k not in proposals:continue
            a,b=base.predict(k),proposals[k]
            # Contexte strictement antérieur, aucune consultation de la cible.
            tests=[('amont',words[i-3] if i>=3 else ''),
                   ('position',min(i//30,3)),('mémoire',a in seen,b in seen),
                   ('répétition',prev.get(k)==a,prev.get(k)==b,k in prev),
                   ('interaction',min(i//30,3),a in seen,b in seen)]
            yield doc,k,tests,int(words[i]==b)-int(words[i]==a)
            prev[k]=words[i]

def run(s):
    fit_controls=fit(examples(s[70:90]))
    counts=fit(examples(s[:70]))
    old=Student(counts)
    proposals=dict(old.propose(counts))
    danger={k for k in proposals if fit_controls[k][old.predict(k)]}
    assert len(danger)==13
    # Simulation d'une revue des pertes passées, sans entraînement sur la suite.
    stats=defaultdict(lambda:[set(),set()])
    unsafe=set()
    for doc,k,tests,outcome in events(s[:700],old,proposals):
        if outcome==-1:unsafe.add(k)
        for t in tests:
            if outcome:stats[k,t][int(outcome<0)].add(doc)
    assert danger<=unsafe
    rules={(k,t) for (k,t),(wins,losses) in stats.items() if k in unsafe and
           not losses and len(wins)>=3 and len({j//100 for j in wins})>=2}
    # Le mode consultatif n'écrase jamais le choix initial.
    def advise(k,tests):
        matches=sorted({t[0] for t in tests if (k,t) in rules})
        return old.predict(k),proposals[k] if matches else None,matches
    print('règles avec pertes',len(unsafe),'conditions candidates',len(rules),'dont initiales',sum(k in danger for k,t in rules))
    results=defaultdict(Counter)
    predictions=[]
    for doc,k,tests,outcome in events(s,old,proposals):
        if doc<700:continue
        main,extra,axes=advise(k,tests)
        assert main==old.predict(k)
        allow=extra is not None
        if k in danger and allow and outcome<0:print('alerte',doc,k,axes)
        predictions.append((k,allow,outcome))
        for name in ['13' if k in danger else 'autres',k]:
            r=results[name]
            r['cas']+=1
            r['gain possible']+=int(outcome>0)
            r['perte possible']+=int(outcome<0)
            if allow:
                r['avis']+=1
                r['gain']+=int(outcome>0)
                r['perte']+=int(outcome<0)
    print('colonnes cas, gains et pertes systématiques, avis conditionnels, gains et pertes conditionnels')
    for key in ['13','autres']+sorted(danger):
        r=results[key]
        print(key,*(r[col] for col in ('cas','gain possible','perte possible','avis','gain','perte')))
    # Un seul échec suffit à refuser une promotion globale. Les deux options
    # restent disponibles pour revue. Un silence ne compte jamais comme gain.
    print('avis sans écrasement vérifiés',len(predictions))
    print('promotion refusée' if any(a and y<0 for _,a,y in predictions) else 'revue requise')

if __name__=='__main__':
    folder=Path(sys.argv[1])
    s=corpus(folder)
    for line in Path('retry.sha256').read_text().splitlines():
        sha,name=line.split()
        raw=(folder/name).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==sha
        rows=json.loads(raw)['rows']
        assert [x['row_idx'] for x in rows]==list(range(len(s),len(s)+100))
        assert not any(x.get('truncated_cells') for x in rows)
        s.extend(r['row']['french-tinystories'] for r in rows)
    assert len(set(s))==len(s)==1000
    run(s)
