import numpy as np,json,hashlib
raw=open('frrows','rb').read()
assert hashlib.sha256(raw).hexdigest()=='3fc5d31a81ff8151d0b5c09f3eb3c08f4870f9033942dcdae13467ab82d250ce'
s=list(dict.fromkeys(r['row']['french-tinystories'] for r in json.loads(raw)['rows'] if not r.get('truncated_cells')))
def pairs(rows):
 return np.concatenate([np.lib.stride_tricks.sliding_window_view(np.frombuffer(t.encode(),np.uint8),9) for t in rows]).astype(int)
a,b=pairs(s[:90]),pairs(s[90:])
print(a.shape,b.shape)
cnt=np.full((256,256),.01);np.add.at(cnt,(a[:,-2],a[:,-1]),1)
print('bigram',-np.log2((cnt/cnt.sum(1,keepdims=True))[b[:,-2],b[:,-1]]).mean())
for seed in range(3):
 rng=np.random.default_rng(seed)
 E,W,V=[rng.normal(0,.1,shape).astype('f') for shape in [(256,12),(96,64),(64,256)]]
 P=[E,W,V];M=[np.zeros_like(p) for p in P];S=[m.copy() for m in M];step=0
 def f(d):
  x=E[d[:,:8]].reshape(-1,96);h=np.tanh(x@W);z=h@V;z=np.exp(z-z.max(1,keepdims=True));return x,h,z/z.sum(1,keepdims=True)
 for epoch in range(5):
  rng.shuffle(a)
  for j in range(0,len(a),256):
   d=a[j:j+256];x,h,g=f(d);g[np.arange(len(d)),d[:,-1]]-=1;g/=len(d)
   dh=(g@V.T)*(1-h*h);de=np.zeros_like(E);np.add.at(de,d[:,:8],(dh@W.T).reshape(-1,8,12))
   step+=1
   for p,m,v,t in zip(P,M,S,[de,x.T@dh,h.T@g]):
    m*=.9;m+=.1*t;v*=.999;v+=.001*t*t;p-=.004*m/(1-.9**step)/(np.sqrt(v/(1-.999**step))+1e-8)
 def score(label):
  z=f(b)[2]
  assert np.isfinite(z).all()
  print(seed,label,float(-np.log2(z[np.arange(len(b)),b[:,-1]]).mean()),float((z.argmax(1)==b[:,-1]).mean()))
 score('fp32')
 original=[p.copy() for p in P]
 for bits in (8,4,2):
  levels=2**(bits-1)-1
  for p,src in zip(P,original):
   scale=abs(src).max()/levels
   p[:]=np.round(src/scale)*scale
  score('q'+str(bits)+'-sim')
  if bits==8:
   import pathlib,hashlib
   pathlib.Path('weights').mkdir(exist_ok=True)
   data=b''
   for src in original:
    scale=abs(src).max()/levels
    data+=np.array(scale,dtype='<f4').tobytes()+np.rint(src/scale).astype('i1').tobytes()
   file=pathlib.Path('weights')/f'seed{seed}.bin'
   file.write_bytes(data)
   data=file.read_bytes()
   pos=0
   for p in P:
    scale=np.frombuffer(data,'<f4',1,pos)[0]
    assert np.array_equal(p.ravel(),np.frombuffer(data,'i1',p.size,pos+4)*scale)
    pos+=4+p.size
   assert pos==len(data)
   print('replay-ok',file,hashlib.sha256(data).hexdigest())
