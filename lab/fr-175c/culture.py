"""Recherche locale de fiches. Aucun appel réseau ni exécution d'outil."""
from pathlib import Path
import csv, re, unicodedata
import numpy as np
from collections import Counter
ROOT=Path(__file__).parent
def read(name):
    with (ROOT/name).open(encoding='utf8') as f:
        return list(csv.DictReader(f,delimiter='\t'))

def words(s):
    s=unicodedata.normalize('NFD',s.lower()).encode('ascii','ignore').decode()
    stop=set('aux des les une est que qui dans pour sur quoi comment quand elle ils ses cette ces quel quelle par expliquer explique moi avec peut tout sans son nous faire plus ont entre tres cela'.split())
    return [w for w in re.findall('[a-z]+',s) if len(w)>=3 and w not in stop]

def feats(s):
    c=Counter()
    for w in words(s):
        c[w]+=2
        for i in range(len(w)-2):c['#'+w[i:i+3]]+=1
    return c

class Culture:
    def __init__(self,rich=True):
        self.cards=read('culture.tsv')
        self.songs=read('chanson.tsv')
        self.repertoire=read('repertoire.tsv')
        self.ids={r['notion']:i for i,r in enumerate(self.cards)}
        docs=[]
        for r in self.cards:
            c=Counter()
            for field,wt in [('notion',4),('indices',2),('familier',1),('courant',1),('soutenu',1)]:
                if rich or field=='notion':
                    for term,num in feats(r[field]).items():c[term]+=wt*num
            docs.append(c)
        df=Counter(t for c in docs for t in c)
        self.vocab={t:i for i,t in enumerate(sorted(df))}
        self.idf=np.array([1+np.log((1+len(docs))/(1+df[t])) for t in self.vocab])
        self.matrix=np.array([self.encode(c) for c in docs])
        self.q=np.rint(self.matrix*127).astype('i1')
        self.links=Counter()
        for r in self.songs:
            for name in r['notions'].split(','):
                self.links[name]+=1
    def encode(self,c):
        v=np.zeros(len(self.vocab))
        for t,n in c.items():
            if t in self.vocab:v[self.vocab[t]]=np.log1p(n)
        v*=self.idf
        return v/max(1e-12,np.linalg.norm(v))
    def rank(self,text,q=True):
        v=self.encode(feats(text))
        score=(self.q@v)/127 if q else self.matrix@v
        return sorted(enumerate(score),key=lambda p:-p[1])
    def ask(self,text,register='courant'):
        if register not in ('familier','courant','soutenu'):raise ValueError(register)
        if not text.strip():return {'avis':'préciser'}
        norm=lambda x: ' '.join(unicodedata.normalize('NFD',x.casefold()).encode('ascii','ignore').decode().split())
        for item in self.repertoire:
            if norm(text) in [norm(item['titre']),norm(item['artiste'])]:
                return dict(avis='répertoire',**item)
        (i,s),(j,t)=self.rank(text)[:2]
        names=[self.cards[k]['notion'] for k in (i,j)]
        tokens=set(words(text))
        mentioned=[n for n in self.ids if set(words(n))<=tokens]
        if 'moyenne' in tokens and 'Moyenne arithmétique' not in mentioned:
            mentioned.append('Moyenne arithmétique')
        if len(mentioned)>1:return {'avis':'ambigu','choix':mentioned}
        if not mentioned and (re.match(r"^(mets|lance|joue|ouvre|affiche)\b",text.strip(),re.I)
                              or (len(tokens)<4 and tokens & set(self.vocab) in ({'batterie'},{'musique'}))):
            return {'avis':'préciser'}
        if s<.16:return {'avis':'préciser'}
        if s-t<.035:return {'avis':'ambigu','choix':names}
        r=self.cards[i]
        return dict(avis='fiche',notion=names[0],réponse=r[register],question=r['question'],
                    voisin=r['voisin'],extraits=[z['texte'] for z in self.songs if names[0] in z['notions'].split(',') or names[0]==z['section']][:1])
