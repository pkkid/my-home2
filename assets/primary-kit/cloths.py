import cv2, numpy as np, json, pathlib, math, shutil
R=pathlib.Path('../../../materials'); lin=lambda a:(a/255.)**2.2; enc=lambda a:np.clip(a,0,1)**(1/2.2)*255
bgr=lambda h:tuple(int(h[i:i+2],16) for i in (5,3,1))
def save(i,a,size,about,**k):
    d=R/i; d.mkdir(exist_ok=True); cv2.imwrite(str(d/'color.jpg'),np.clip(a,0,255).astype(np.uint8),[1,92]); spec=dict(id=i,about=about,color='#ffffff',size_m=list(size),texels_per_m=round(a.shape[1]/size[0]),files=dict(color='color.jpg'),source='made for this project (code)',license='Original work',**k); json.dump(spec,open(d/'material.json','w'),indent=1)
class Tile:
    """Draws shapes that wrap around, four times too large."""
    def __init__(s,w,h,base): s.w,s.h=w*2,h*2; s.a=np.empty((s.h,s.w,3),np.uint8); s.a[:]=bgr(base)
    def each(s):
        for dx in(-s.w,0,s.w):
            for dy in(-s.h,0,s.h): yield np.array([dx,dy])
    def poly(s,p,c):
        for o in s.each(): cv2.fillPoly(s.a,[np.int32(np.round((np.array(p)*2+o)*16))],bgr(c),cv2.LINE_AA,4)
    def line(s,p,c,t=2):
        for o in s.each(): cv2.polylines(s.a,[np.int32(np.round((np.array(p)*2+o)*16))],False,bgr(c),max(1,round(t*2)),cv2.LINE_AA,4)
    def dot(s,p,r,c,t=-1):
        for o in s.each(): q=np.array(p)*2+o; cv2.circle(s.a,(int(q[0]*16),int(q[1]*16)),int(r*32),bgr(c),-1 if t<0 else max(1,round(t*2)),cv2.LINE_AA,4)
    def out(s,weave=.02,seed=1):
        a=cv2.resize(s.a,(s.w//2,s.h//2),interpolation=cv2.INTER_AREA).astype(np.float32); r=np.random.default_rng(seed); h,w=a.shape[:2]; n=cv2.blur(r.normal(0,1,(h,w)).astype(np.float32),(9,1))*3+cv2.blur(r.normal(0,1,(h,w)).astype(np.float32),(1,9))*3; return a*(1+weave*n[...,None]/2)
def turn(p,a,at): c,s=math.cos(a),math.sin(a); return [(at[0]+x*c-y*s,at[1]+x*s+y*c) for x,y in p]
def leaf(l,w,n=12): return [(l*t/n,-w*math.sin(math.pi*(t/n)**.8)) for t in range(n+1)]+[(l*t/n,w*math.sin(math.pi*(t/n)**.8)) for t in range(n,-1,-1)]
# --- coral cotton with pale twigs and seed heads
r=np.random.default_rng(4); T=Tile(1024,1024,'#ee6f62'); P='#f7c9bf'
cells=[(i,j) for i in range(4) for j in range(4)]
for k,(i,j) in enumerate(cells):
    x,y=(i+.5+.5*(j%2)+r.uniform(-.14,.14))*256,(j+.5+r.uniform(-.14,.14))*256; a=-math.pi/2+r.uniform(-.8,.8); L=r.uniform(105,150); base=np.array([x,y])-L*.5*np.array([math.cos(a),math.sin(a)]); b=r.uniform(-.35,.35); st=[base+L*t*np.array([math.cos(a+b*t),math.sin(a+b*t)]) for t in np.linspace(0,1,12)]; T.line(st,P,2.0); kind=(i+2*j)%4
    if kind in (0,1):                                   # umbel: fine rays with dots
        for q in np.linspace(-1.15,1.15,11): e=st[-1]+(44-9*q*q)*np.array([math.cos(a+b+q),math.sin(a+b+q)]); T.line([st[-1],e],P,1.3); T.dot(e,4.2,P); [T.dot(e+7*np.array([math.cos(z),math.sin(z)]),1.8,P) for z in np.arange(5)*1.257]
    if kind==2:                                         # sprig of small leaves
        for m in range(3,12):
            for s in(-1,1): T.poly(turn(leaf(27-m,5),a+b*m/12+s*.8,st[m]),P)
    if kind==3:                                         # open flower
        for q in range(8): T.line(turn(leaf(27,8.5),q*math.pi/4,st[-1]),P,1.6)
        T.dot(st[-1],5,P)
    for m,s in((3,1),(6,-1)):
        if kind!=2: T.poly(turn(leaf(30,5),a+s*.75,st[m]),P)
save('fabric-coral-twigs',T.out(.018),(.56,.56),'Coral cotton printed with pale twigs, seed heads, and open flowers',roughness=.86,sheen=.08,sheen_color='#f6b0a4',sheen_roughness=.5)
# --- white cotton with small gray blossoms (sheet)
T=Tile(512,512,'#e6e5e6'); r=np.random.default_rng(9)
for i in range(4):
    for j in range(4):
        c=((i+.5+.5*(j%2))*128,(j+.5)*128); g=('#a9adb3','#c1c2c8')[(i+j)%2]; R_=(34,24)[(i*3+j)%2]
        for q in range(10): e=np.array(c)+R_*np.array([math.cos(q*.628),math.sin(q*.628)]); T.line([c,e],g,1.8); T.dot(e,4.5,g)
        T.dot(c,6,g)
save('fabric-white-blossom-gray',T.out(.012),(.30,.30),'White cotton sheet with small gray blossoms',roughness=.88)
# --- coral medallions on white (chair)
T=Tile(1024,1024,'#e9dfd6'); C='#e0776f'
def med(x,y,s):
    T.dot((x,y),s*10,C); T.dot((x,y),s*17,C,s*4)
    for q in range(12): a=q*math.pi/6; T.poly(turn(leaf(s*26,s*6),a,(x+s*23*math.cos(a),y+s*23*math.sin(a))),C)
    T.dot((x,y),s*56,C,s*4)
    for q in range(24): a=q*math.pi/12; T.dot((x+s*66*math.cos(a),y+s*66*math.sin(a)),s*4.6,C)
    T.dot((x,y),s*76,C,s*4)
    for q in range(20): a=q*math.pi/10; T.poly(turn(leaf(s*25,s*8),a+.35,(x+s*82*math.cos(a),y+s*82*math.sin(a))),C)
    T.dot((x,y),s*113,C,s*5)
for x,y in((256,256),(768,768)): med(x,y,2.05)
for x,y in((768,256),(256,768)): med(x,y,1.15)
for i in range(4):
    for j in range(4):
        x,y=i*256,j*256
        if (i+j)%2==0: continue
for x,y in((512,0),(0,512),(0,0),(512,512)):
    for q in range(8): T.poly(turn(leaf(34,8),q*math.pi/4+.39,(x+8*math.cos(q*math.pi/4+.39),y+8*math.sin(q*math.pi/4+.39))),C)
save('fabric-coral-medallion',T.out(.03),(.44,.44),'Cream cotton duck printed with coral medallions',roughness=.9)
# --- white curtain cloth with large loose flowers
r=np.random.default_rng(12); W,H=1024,1536; T=Tile(W,H,'#ece9e8')
def blob(x,y,R_,c,n=9,j=.22):
    ph=r.uniform(0,6.28,4); T.poly([(x+R_*(1+j*math.sin(3*a+ph[0])+.5*j*math.sin(5*a+ph[1]))*math.cos(a),y+R_*(1+j*math.sin(2*a+ph[2])+.4*j*math.sin(7*a+ph[3]))*math.sin(a)) for a in np.linspace(0,6.28,60)],c)
def rose(x,y,R_,cs):
    for q in range(6): a=q*1.047+r.uniform(-.2,.2); blob(x+R_*.55*math.cos(a),y+R_*.55*math.sin(a),R_*.52,cs[q%len(cs)])
    blob(x,y,R_*.42,cs[-1]); blob(x+R_*.05,y,R_*.16,'#e9b93f')
def ink(x,y,R_):
    for q in range(16): a=q*.3927+r.uniform(-.08,.08); L=R_*r.uniform(.75,1.05); T.line([(x+t*L*math.cos(a+.25*math.sin(t*3)),y+t*L*math.sin(a+.25*math.sin(t*3))) for t in np.linspace(.18,1,7)],'#22222a',2.6)
    for q in range(8): a=q*.785; T.line(turn(leaf(R_,R_*.2),a,(x,y)),'#22222a',1.7)
    T.dot((x,y),R_*.13,'#22222a')
def lf(x,y,l,a,c,vein=True): T.poly(turn(leaf(l,l*.24),a,(x,y)),c); vein and T.line(turn([(l*.08,0),(l*.9,0)],a,(x,y)),'#e4ebe4',2)
def bee(x,y,s,a):                                       # small inked butterfly
    for q in(-1,1): T.line(turn(leaf(s,s*.36),a+q*.9,(x,y)),'#22222a',4); T.poly(turn(leaf(s*.6,s*.2),a+q*.9,(x,y)),'#2a2930')
spots=[(150,170),(560,120),(880,300),(330,430),(700,560),(120,690),(470,800),(880,860),(230,1010),(620,1080),(930,1200),(130,1330),(440,1370),(760,1420)]
kinds=['r','i','y','p','r','l','y','i','r','o','p','y','i','r']
for (x,y),k in zip(spots,kinds):
    if k=='r': rose(x,y,82,['#e2514c','#ea6f63','#d8383f']); lf(x+62,y+48,105,.6,'#2c9a74')
    if k=='p': rose(x,y,78,['#e6b9cf','#edcddb','#d99abb']); lf(x-60,y+50,95,2.5,'#7fae5c')
    if k=='y': rose(x,y,74,['#e8c33f','#efd56c','#dfa63a']); lf(x+58,y-46,90,-.8,'#c8c06a')
    if k=='o': rose(x,y,80,['#f08c62','#f3a884','#e8694c']); lf(x-55,y-55,100,-2.4,'#2c9a74')
    if k=='i': ink(x,y,82)
    if k=='l': [lf(x,y,120,a,c) for a,c in((-.5,'#1f8f6c'),(.6,'#c9cf8b'),(2.4,'#d6d2a0'))]
for x,y,s,a in((350,230,46,.3),(720,350,40,2),(560,640,44,1.2),(300,860,40,-.6),(780,1010,46,.8),(420,1200,40,2.6),(960,1440,40,.2),(40,480,42,1.7)): bee(x,y,s,a)
save('fabric-floral-bright',T.out(.008),(.66,.99),'White cotton with large loose flowers in red, pink, and yellow, green leaves, and ink blossoms',roughness=.88,translucency=.35)
# --- lampshade cloth: cream with embroidered twigs
r=np.random.default_rng(21); T=Tile(1024,1024,'#dcc9a6')
for i in range(4):
    for j in range(4):
        x,y=(i+.5+.5*(j%2)+r.uniform(-.2,.2))*256,(j+.5+r.uniform(-.2,.2))*256; a=r.uniform(0,6.28); st=[(x+t*130*math.cos(a+t*.8),y+t*130*math.sin(a+t*.8)) for t in np.linspace(-.5,.5,10)]; T.line(st,'#a88a5c',3.2)
        for m in(0,4,9):
            for q in range(5): b=q*1.257+m; T.poly(turn(leaf(17,6),b,st[m]),('#7c3b33','#8f5640','#6b3a34')[m%3])
        T.poly(turn(leaf(24,6),a+1.2,st[6]),'#8d8048')
save('fabric-shade-embroidered',T.out(.05),(.26,.26),'Cream shade cloth with small embroidered red brown blossoms on twigs',roughness=.92,translucency=.45)
# --- teal terry towel
s=json.load(open(R/'towel-terry-slate/material.json')); print(s)
def dye(src,new,col,about,**kw):
    d=R/new; d.mkdir(exist_ok=True); s=json.load(open(R/src/'material.json'))
    for f in s['files'].values(): shutil.copy(R/src/f,d/f)
    a=lin(cv2.imread(str(R/src/s['files']['color'])).astype(np.float32)); m=a.reshape(-1,3).mean(0); t=lin(np.array(bgr(col),float)); con=kw.pop('contrast',1.); b=a.mean(2,keepdims=True)/a.mean(); mix=kw.pop('mix',.5); q=(b*mix+(a/m)*(1-mix)); q=np.maximum(1+(q-1)*con,.02); cv2.imwrite(str(d/s['files']['color']),enc(q*t).astype(np.uint8),[1,92])
    for k in('note','dyed','about'): s.pop(k,None)
    s.update(id=new,about=about,dyed=col,**kw); json.dump(s,open(d/'material.json','w'),indent=1)
dye('towel-terry-slate','towel-terry-teal','#1f5560','Deep teal terry')
dye('wood-oak-brown','wood-oak-honey','#a9682f','Oak in a warm honey varnish, open grain along u',contrast=1.15,mix=.8)
dye('wood-oak-brown','wood-oak-tan-top','#8c6046','Brown oak laminate of dresser tops',mix=.6,contrast=.8)
dye('wood-chair-orange','wood-maple-cinnamon','#87502f','Maple in a cinnamon brown stain',mix=.7,contrast=.7)
dye('wood-oak-brown','wood-ash-gray-washed','#a39a90','Pale gray washed wood of fan blades',mix=1,contrast=.55)
json.dump(dict(id='glass-shower-rain',about='Shower glass with a fine rain texture. Only light and vague shapes come through',source='made for this project',license='Original work',roughness=.5,size_m=[.25,.25],files={},kind='glass',color='#e6e8e4',milky=.62),open((R/'glass-shower-rain').mkdir(exist_ok=True) or R/'glass-shower-rain/material.json','w'),indent=1)
