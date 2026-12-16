from culture import Culture,ROOT,Counter,words
import numpy as np
a=Culture()
b=Culture(False)
assert len(a.ids)==len(a.cards)==32
assert all(r['voisin'] in a.ids and all(r.values()) for r in a.cards)
assert set(a.links)<=set(a.ids)
assert all(r['section'] in a.ids for r in a.songs)
print('fiches',Counter(r['domaine'] for r in a.cards),'poids Q8 seuls',a.q.nbytes)
cases=[s.split('\t') for s in (ROOT/'epreuves.tsv').read_text().splitlines()]
assert set(r[0] for r in cases)==set(a.ids)
for col in [1,2]:
    hist=Counter()
    for name,*qs in cases:
        query=qs[col-1]
        assert all(words(query)!=words(r[f]) for r in a.cards for f in ('courant','soutenu','familier'))
        y=a.ids[name]
        first=a.rank(query)[0][0]
        hist['titre seul']+=int(b.rank(query)[0][0]==y)
        hist['fiche Q8']+=int(first==y)
        hist['changement Q8']+=int(first!=a.rank(query,False)[0][0])
        v=a.ask(query)
        hist['suspendu' if v['avis']!='fiche' else 'juste' if v['notion']==name else 'erreur']+=1
        if v['avis']=='fiche' and v['notion']!=name:print('confusion',query,'=>',v['notion'])
    print('série',col,hist)
for name in a.ids:
    for style in ('familier','courant','soutenu'):
        v=a.ask(name,style)
        assert v.get('notion')==name and v['réponse']==a.cards[a.ids[name]][style],(name,v)
print('96 restitutions exactes')
for text in ['','quelle heure est-il','mets de la musique','répare ma voiture','quel est le prix de ce disque','batterie faible','la moyenne et la médiane','corrélation ou causalité']:
    print('sonde',text,a.ask(text)['avis'])
for s in ('corrélation ou causalité','la moyenne et la médiane'):
    assert a.ask(s)['avis']=='ambigu'
fresh=[
('Abduction','Quel scénario rendrait le mieux compte de nos indices ?'),
('Induction','Puis-je généraliser cette observation à tous les oiseaux ?'),
('Conséquentialisme','Doit-on juger une décision à ses effets sur autrui ?'),
('Scepticisme','Pourquoi réserver mon jugement en attendant des preuves ?'),
('Déontologie','Une règle morale peut-elle créer une obligation ?'),
('Énergie','Quelle grandeur physique se conserve dans un système isolé ?'),
('Puissance','À durée égale qui transfère le plus de joules par seconde ?'),
('Facteur de confusion','Une cause commune pourrait-elle expliquer le lien ?'),
('Biais systématique','La balance sous-estime chaque pesée de cent grammes.'),
('Médiane','Comment trouver la donnée centrale après classement ?'),
('Anaphore','Les trois phrases débutent toutes par demain.'),
('Comparaison','Le ciel est noir comme de l’encre.'),
('Antithèse','Pourquoi mettre en contraste ces idées opposées ?'),
('Rime','Deux vers se terminent par le même son.'),
('Refrain','Quelle partie revient plusieurs fois dans la chanson ?'),
('Couplet','Dans quelle strophe le chanteur poursuit-il son histoire ?')]
out=Counter()
for n,t in fresh:
    r=a.ask(t)
    out['suspendu' if r['avis']!='fiche' else 'juste' if r['notion']==n else 'erreur']+=1
    if n!=r.get('notion'):print('complément',n,r.get('notion',r['avis']))
print('complément 16',out)
for s in ('batterie faible','mets de la musique','répare ma voiture','quelle heure est-il','quel est le prix de ce disque'):
    assert a.ask(s)['avis']=='préciser'
for r in a.repertoire:
    assert r['angle'] in a.ids
    for field in ('titre','artiste'):
        assert a.ask(r[field])['source']==r['source']
print('6 accès au répertoire vérifiés')
