import re,json,collections,hashlib
raw=open('frrows','rb').read()
s=list(dict.fromkeys(r['row']['french-tinystories'] for r in json.loads(raw)['rows'] if not r.get('truncated_cells')))
print(hashlib.sha256(raw).hexdigest(),len(s))
def words(rows):return collections.Counter(tuple(w.encode()) for t in rows for w in re.findall(r' ?\w+| ?[^\w\s]+|\s',t))
a,b=words(s[:-10]),words(s[-10:])
def cost(d):return sum(len(k)*v for k,v in d.items())
def merge(k,p,n):
 r=[];i=0
 while i<len(k):
  if k[i:i+2]==p:r.append(n);i+=2
  else:r.append(k[i]);i+=1
 return tuple(r)
for n in range(256,2049):
 if n in [256,512,1024,2048]:print(n,cost(b),sum(v for k,v in b.items() if k not in a),len(a))
 c=collections.Counter()
 for k,v in a.items():
  for p in zip(k,k[1:]):c[p]+=v
 if not c:break
 p=c.most_common(1)[0][0]
 a,b=({merge(k,p,n):v for k,v in d.items()} for d in (a,b))
