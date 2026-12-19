import cv2 as c, numpy as np, subprocess as sp
from PIL import Image,ImageDraw,ImageFont
c.setNumThreads(3)
v=c.VideoCapture('upload/IMG_1691.mp4')
def extract():
 pts=np.float32([[55,146],[263,182]])
 for i in range(269):
  im=v.read()[1][325:645,40:420].copy()
  g=c.cvtColor(im,c.COLOR_BGR2GRAY)
  if i==0:ref=g
  p=[]
  for x,y in pts.astype(int):
   a=max(0,x-45);b=y-44
   match=c.matchTemplate(g[b:y+44,a:x+100],ref[y-11:y+11,x-11:x+11],c.TM_CCOEFF_NORMED)
   score,loc=c.minMaxLoc(match)[1::2]
   p.append([a+loc[0]+11,b+loc[1]+11])
  p=np.float32(p)
  dx,dy=p[1]-p[0];L=np.hypot(dx,dy)
  if not 196<L<226 or not 27<dy<50:p=prev+(p[0]-prev[0]);dx,dy=p[1]-p[0];L=np.hypot(dx,dy)
  prev=p.copy()
  center=p.mean(0)+[-2,5]
  A=c.getRotationMatrix2D(tuple(center),np.degrees(np.arctan2(dy,dx))-44,154/L)
  A[:,2]+=[80,80]-center
  orb=c.warpAffine(im,A,(160,160))
  yield orb
if __name__=='__main__':
 frames=np.stack(list(extract()));np.save('orb.npy',frames)
 c.imwrite('/tmp/track.jpg',np.hstack(frames[::50]))
W,H=1280,800
bg=Image.new('RGB',(W,H),'#080f1c');draw=ImageDraw.Draw(bg)
def label(x,y,t,z,col='#f0f8ff',bold=False):
 draw.text((x,y),t,font=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans'+('-Bold' if bold else '')+'.ttf',z),fill=col)
label(48,24,'SpykOrbe    /    Waveshare AMOLED 2,06″',33,bold=True)
label(50,76,'SIMULATION OPTIQUE     •     Film transparent 40 × 65 mm     /     Inclinaison 45°     /     Orbe Ø 26 mm',20,'#72e4db')
label(50,736,'Vidéo stabilisée et recadrée   •   Fond sombre   •   Écran masqué en vue directe   •   Luminosité indicative',19,'#9dacbf')
views=[]
def panel(x,y,w,h,ang,k):
 draw.rounded_rectangle((x,y,x+w,y+h),18,fill='#03070e',outline='#26354c',width=2)
 label(x+20,y+14,str(ang)+'°',26,'#7bead7',True)
 a=np.deg2rad(ang);C=np.cos(a);S=np.sin(a);D=300
 # Projection perspective orthogonale à l'axe de visée. x vers le spectateur, z vertical.
 def project(u,X,Z):
  t=D/(D-X*C-(Z-16)*S)
  return [x+w/2+k*t*u,y+h*.54-k*t*((Z-16)*C-X*S-4)]
 def rect(f):return np.float32([f(u,z) for u,z in [(-1,1),(1,1),(1,-1),(-1,-1)]])
 film=rect(lambda u,z:project(u*20,(z+1)*65/np.sqrt(8),(z+1)*65/np.sqrt(8)))
 def poly(p,color):draw.polygon(list(map(tuple,p)),fill=color)
 poly(film,'#0b1420')
 draw.line(list(map(tuple,np.vstack([film,film[0]]))),fill='#446479',width=2)
 b=project(0,0,0)[1]
 draw.rounded_rectangle((x+w/2-24*k,b,x+w/2+24*k,b+4*k),5,fill='#162435',outline='#35485f')
 draw.line((x+w/2-18*k,b+1,x+w/2+18*k,b+1),fill='#577184',width=2)
 src=rect(lambda u,z:[80+u*58,80-z*58])
 dst=rect(lambda u,z:project(u*13,0,16+z*13))
 l,t,ww,hh=c.boundingRect(dst);mask=np.zeros((hh,ww),np.uint8)
 c.fillConvexPoly(mask,np.int32(film-[l,t]),255)
 views.append((l,t,ww,hh,c.getPerspectiveTransform(src,dst-np.float32([l,t])),mask))
 top=(65/np.sqrt(2))*(1-(16+D*S)/(D*C))/(1-65/np.sqrt(2)/(D*C))
 print(ang,top, 'haut image',29)
panel(45,124,740,584,10,9.5)
panel(805,124,430,282,0,4.35)
panel(805,426,430,282,30,4.35)
label(68,671,'Vue principale   /   Œil à 30 cm',19,'#a2b9cd')
label(827,371,'De face',16,'#a2b9cd')
label(827,673,'Vue plongeante',16,'#a2b9cd')
base=c.cvtColor(np.array(bg),c.COLOR_RGB2BGR)
enc=sp.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt bgr24 -s 1280x800 -r 30 -i - -c:v libx264 -threads 4 -crf 16 -pix_fmt yuv420p -movflags +faststart Waveshare.mp4'.split(),stdin=sp.PIPE)
Y,X=np.mgrid[:160,:160];fade=np.clip((58-np.hypot(X-80,Y-80))/4,0,1)
for i,f in enumerate(frames):
 out=base.copy()
 im=np.uint8(np.clip((f.astype(float)-[82,48,54])*[1.16,1.04,1.07]*fade[:,:,None],0,255))
 for l,t,w,h,M,mask in views:
  r=c.warpPerspective(im,M,(w,h))
  r[mask==0]=0
  out[t:t+h,l:l+w]=c.add(out[t:t+h,l:l+w],r)
 if i==90:c.imwrite('Apercu.png',out);c.imwrite('/tmp/w.jpg',c.resize(out,(768,480)))
 enc.stdin.write(out.tobytes())
enc.stdin.close();assert enc.wait()==0
