"""Banc PC. L'accès réseau est réservé aux titres explicitement confirmés."""
import argparse, ast, hashlib, json, re, sqlite3, unicodedata
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import build_opener, HTTPRedirectHandler, Request
import numpy as np

def now():
    return datetime.now(timezone.utc).isoformat()

class Direct(HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None

def fetch(params):
    url='https://fr.wikipedia.org/w/api.php?'+urlencode(params)
    req=Request(url,headers={'User-Agent':'SpykeOrbe/0.1 (https://github.com/gat45/muse-spyke-orbe)'})
    with build_opener(Direct).open(req,timeout=10) as r:
        raw=r.read(16385)
    if len(raw)>16384: raise ValueError('réponse trop longue')
    data=json.loads(raw)
    if 'error' in data: raise ValueError(data['error'].get('code','API'))
    return data['query']

def wiki(title,get=fetch):
    title=title.strip()
    if not re.fullmatch(r"[\w ’'()-]{1,80}",title): raise ValueError('titre invalide')
    base={'action':'query','format':'json'}
    pages=get(dict(base,prop='extracts|pageprops',ppprop='disambiguation',exintro=1,
                   explaintext=1,exchars=420,redirects=1,titles=title))['pages']
    page,=pages.values()
    if 'missing' in page or 'disambiguation' in page.get('pageprops',{}):
        hits=get(dict(base,list='search',srsearch=title,srlimit=3,srprop=''))['search']
        return {'choix':[h['title'] for h in hits[:3]],'date':now()}
    pid=page['pageid']
    if type(pid)!=int or pid<=0 or page['ns']!=0 or not page.get('extract','').strip():
        raise ValueError('source inutilisable')
    return {'titre':page['title'],'extrait':page['extract'][:500],
            'source':'https://fr.wikipedia.org/?curid='+str(pid),'date':now()}

labels=['batterie','météo','heure','calcul','recherche','abstention']
def init():
    global E,W,V,features,language,lexical
    tree=ast.parse(Path('fusion.py').read_text())
    tree.body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in
               {'features','norm','load_model','language','lexical'}]
    exec(compile(tree,'fusion.py','exec'),globals())
    E,W,V=load_model()
    return np.load('router.npy',allow_pickle=False).astype(float)

def vector(s):
    if not s.strip() or len(s)>256 or not norm(s): raise ValueError('texte invalide')
    return np.r_[features(s),language(s),lexical(s)]

def key(s):
    return hashlib.sha256(unicodedata.normalize('NFC',s.strip()).encode()).hexdigest()

def context(s):
    head,sep,tail=s.partition(':')
    if sep and tail.strip() and 2<=len(head.split())<=8:
        return key(head.casefold())

class Agent:
    def __init__(self,path):
        self.base=init()
        self.version=hashlib.sha256(self.base.tobytes()+Path('fusion.py').read_bytes()).hexdigest()
        self.db=sqlite3.connect(path)
        self.db.execute('CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY,stamp,version,digest,x,previous,target,active)')
        self.db.execute('CREATE TABLE IF NOT EXISTS contexts(id INTEGER PRIMARY KEY,prefix)')
        self.restore()
    def restore(self):
        self.w=self.base.copy()
        self.rules={}
        evidence={}
        for digest,raw,target,prefix in self.db.execute('SELECT digest,x,target,prefix FROM feedback LEFT JOIN contexts USING(id) WHERE active=1 AND version=? ORDER BY id',(self.version,)):
            x=np.frombuffer(raw,'<f8')
            z=x@self.w
            j=int(z.argmax())
            if j!=target:
                delta=.5*(z[j]-z[target]+.2)*x/(x@x+1e-8)
                self.w[:,target]+=delta
                self.w[:,j]-=delta
            self.rules[digest]=target
            if prefix:evidence.setdefault(prefix,{})[digest]=target
        self.stop={p for p,v in evidence.items() if len(v)>=2 and set(v.values())=={5}}
    def predict(self,s):
        x=vector(s)
        if key(s) in self.rules:return self.rules[key(s)]
        if context(s) in self.stop:return 5
        # Les corrections apprises peuvent seulement proposer un refus sur
        # une formulation négative ou citée. Toute autre suggestion reste stable.
        if re.search(r"\b(ne|pas|annule|refuse|cite|interdiction|jamais|sans)\b",norm(s)) or '«' in s:
            if int((x@self.w).argmax())==5:return 5
        return int((x@self.base).argmax())
    def correct(self,s,label):
        target=labels.index(label)
        before=self.predict(s)
        if self.rules.get(key(s))==target:return False
        with self.db:
            row=self.db.execute('INSERT INTO feedback(stamp,version,digest,x,previous,target,active) VALUES(?,?,?,?,?,?,1)',
                            (now(),self.version,key(s),vector(s).astype('<f8').tobytes(),before,target))
            self.db.execute('INSERT INTO contexts VALUES(?,?)',(row.lastrowid,context(s)))
        self.restore()
        return True
    def undo(self):
        with self.db:
            self.db.execute('UPDATE feedback SET active=0 WHERE id=(SELECT max(id) FROM feedback WHERE active=1 AND version=?)',(self.version,))
        self.restore()

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('action',choices=['wiki','avis','corriger','annuler'])
    p.add_argument('texte',nargs='?')
    p.add_argument('cible',choices=labels,nargs='?')
    p.add_argument('--titre-confirme',help='titre public à transmettre si le routeur propose recherche')
    a=p.parse_args()
    if a.action!='annuler' and not a.texte:p.error('texte requis')
    if a.action=='wiki':
        try: print(json.dumps(wiki(a.texte),ensure_ascii=False))
        except (OSError,ValueError,KeyError,TypeError) as e: p.exit(2,'Recherche indisponible : '+str(e)+'\n')
    else:
        agent=Agent(Path.home()/'.spyke-fr.sqlite')
        if a.action=='annuler': agent.undo()
        elif a.action=='corriger':
            if not a.cible:p.error('cible requise')
            print('modifié',agent.correct(a.texte,a.cible))
        else:
            intent=agent.predict(a.texte)
            print('suggestion',labels[intent])
            if intent==4 and a.titre_confirme:
                try: print(json.dumps(wiki(a.titre_confirme),ensure_ascii=False))
                except (OSError,ValueError,KeyError,TypeError) as e:
                    p.exit(2,'Recherche indisponible : '+str(e)+'\n')
