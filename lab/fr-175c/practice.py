"""Apprentissage supervisé local de la prochaine unité lexicale française."""
import hashlib, json, re, tempfile
from collections import Counter, defaultdict
from pathlib import Path

def examples(stories):
    for text in stories:
        words=re.findall(r"[^\W\d_]+",text.casefold())
        yield from zip(words,words[1:],words[2:])

def fit(rows):
    counts=defaultdict(Counter)
    for left,last,target in rows:
        counts[()][target]+=1
        counts[last,][target]+=1
        counts[left,last][target]+=1
    return counts

def top(c):
    return c.most_common(1)[0][0]

class Student:
    def __init__(self,counts):
        self.base={k:top(v) for k,v in counts.items() if len(k)<2}
        self.rules={}
    def predict(self,k):
        return self.rules.get(k,self.base.get(k[-1:],self.base[()]))
    def propose(self,counts):
        for k,c in counts.items():
            if len(k)!=2:continue
            old=self.predict(k)
            new=top(c)
            if c[new]>=2 and c[new]>c[old]:
                yield k,new
    def validate(self,k,new,controls):
        old=self.predict(k)
        targets=controls.get(k,Counter())
        if targets[old]:return 'régression'
        if targets[new]<2:return 'preuve insuffisante'
        self.rules[k]=new
        return 'retenue'
    def freeze(self):
        return json.dumps(sorted([*k,v] for k,v in self.rules.items()),ensure_ascii=False,separators=(',',':')).encode()
    def restore(self,data):
        self.rules={(a,b):c for a,b,c in json.loads(data)}

def compare(rows,base,model):
    before=after=plus=minus=0
    for a,b,t in rows:
        p=base.predict((a,b))==t
        q=model.predict((a,b))==t
        before+=p
        after+=q
        plus+=q and not p
        minus+=p and not q
    return len(rows),before,after,plus,minus

def promote(base,candidate,audit):
    if audit[4] or not audit[3]:
        candidate.restore(base.freeze())
        return False
    return True

def run(raw):
    assert hashlib.sha256(raw).hexdigest()=='3fc5d31a81ff8151d0b5c09f3eb3c08f4870f9033942dcdae13467ab82d250ce'
    s=list(dict.fromkeys(r['row']['french-tinystories'] for r in json.loads(raw)['rows'] if not r.get('truncated_cells')))
    assert len(s)==100
    train,valid,test=[list(examples(part)) for part in (s[:70],s[70:90],s[90:])]
    counts=fit(train)
    controls=fit(valid)
    base=Student(counts)
    naive=Student(counts)
    model=Student(counts)
    status=Counter()
    for k,new in list(model.propose(counts)):
        naive.rules[k]=new
        status[model.validate(k,new,controls)]+=1
    print('candidatures',status)
    print('volume, réussites initiales/finales, gains, pertes')
    print('validation libre',compare(valid,base,naive))
    result=compare(valid,base,model)
    print('validation protégée',result)
    assert result[4]==0 and result[3]>0
    data=model.freeze()
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'rules.json'
        path.write_bytes(data)
        reloaded=Student(counts)
        reloaded.restore(path.read_bytes())
        assert reloaded.freeze()==data
        print('octets JSON des seules règles',len(data),'sha256',hashlib.sha256(data).hexdigest())
        print('audit libre',compare(test,base,naive))
        audit=compare(test,base,reloaded)
        print('audit protégé',audit)
        # Aucune promotion si le dernier audit montre une perte individuelle.
        if not promote(base,reloaded,audit):
            assert compare(test,base,reloaded)[3:]==(0,0)
            print('retour à la référence')
        else: print('candidat admissible sur ce banc')
        approved=reloaded.freeze()
        # Injecter une régression synthétique pour exercer le retour arrière.
        assert not promote(base,reloaded,(20,10,12,3,1))
        assert reloaded.freeze()==base.freeze()
        reloaded.restore(approved)
        assert reloaded.freeze()==approved
        print('retour arrière forcé et restauration vérifiés')
    return reloaded

if __name__=='__main__':
    import sys
    student=run(Path('../frrows').read_bytes())
    if len(sys.argv)>1:
        words=re.findall(r"[^\W\d_]+"," ".join(sys.argv[1:]).casefold())
        if len(words)<2:raise SystemExit('Deux mots au minimum')
        k=tuple(words[-2:])
        print('suggestion',student.predict(k),'règle validée' if k in student.rules else 'référence')
