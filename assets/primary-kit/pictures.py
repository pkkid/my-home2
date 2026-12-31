import cv2, numpy as np, json, pathlib
R=pathlib.Path('../../../materials'); rng=np.random.default_rng(3)
lin=lambda a:(a/255.)**2.2
enc=lambda a:(np.clip(a,0,1)**(1/2.2)*255)
def nz(h,w,cell,seed=0):
    r=np.random.default_rng(seed); g=r.normal(0,1,(max(3,int(h/cell)+3),max(3,int(w/cell)+3))).astype(np.float32); return cv2.resize(g,(w,h),interpolation=cv2.INTER_CUBIC)
def save(i,a,size,src,rough=.55,**k):
    d=R/i; d.mkdir(exist_ok=True); ppm=round(a.shape[1]/size[0]); cv2.imwrite(str(d/'color.jpg'),np.clip(a,0,255).astype(np.uint8),[1,92]); json.dump(dict(id=i,color='#ffffff',roughness=rough,metallic=0,size_m=list(size),texels_per_m=ppm,files=dict(color='color.jpg'),source=src,license="owner's artwork, only for this walkthrough" if 'owner' in src else 'Original work',**k),open(d/'material.json','w'),indent=1)
OWN="the owner's wall art, from video frames, cropped to the picture"
def crop(f,x0,y0,x1,y1,w,h):
    a=cv2.imread(f); H,W=a.shape[:2]; p=84; iw,ih=W-2*p,H-2*p; q=a[int(p+y0*ih):int(p+y1*ih),int(p+x0*iw):int(p+x1*iw)]; return cv2.resize(q,(w,h),interpolation=cv2.INTER_CUBIC).astype(np.float32)
def white(a,paper,to=(224,230,232),amt=1.):
    g=lin(np.array(to,float))/lin(np.array(paper,float)); return enc(lin(a)*(1+(g-1)*amt))
def sharp(a,s=1.6,k=.6): return np.clip(a+(a-cv2.GaussianBlur(a,(0,0),s))*k,0,255)
a=crop('a-rain-base.png',.007,.012,.993,.985,2000,1000); top=np.median(a[15:60,300:1500].reshape(-1,3),0); print('rain paper',top)
# the canvas's paler left and darker right in the room light
a=sharp(white(a,top,(226,229,231),.95)); save('art-primary-rainbow-trees',a,(1.22,.61),OWN,.6)
a=crop('a-flower-base.png',.02,.015,.945,.945,900,900); a=white(a,(196,186,214),(205,192,228)); a=enc(lin(a)*1.12); save('art-primary-flower',sharp(a,2,.8),(.405,.405),OWN,.6)
def lined(a,out):   # a fine gold line on the mat around the print
    n=a.shape[0]; b=np.full((n+2*out,n+2*out,3),(224,230,232),np.float32); b[out:-out,out:-out]=a; k=int(out*.30); cv2.rectangle(b,(k,k),(n+2*out-k,n+2*out-k),(95,140,170),4); return b
for n in ('cafe','river'):
    a=crop(f'a-{n}-min.png',.012,.012,.988,.945,800,800); g=cv2.cvtColor(a.astype(np.uint8),cv2.COLOR_BGR2GRAY).astype(np.float32)
    lo,hi=np.percentile(g,(1,99)); L=cv2.GaussianBlur(g,(0,0),70); g=np.clip((g-lo)/(hi-lo),0,1)
    if n=='cafe': g=np.clip(g-(cv2.GaussianBlur(np.maximum(L-np.median(L),0),(0,0),30)/255)*1.0,0,1)
    g=g**1.15; b=np.dstack([g*222,g*229,g*232])+np.array([14,15,17]); save(f'art-primary-{n}',lined(sharp(b),44),(.178,.178),OWN,.5)
a=crop('a-hyd-med.png',.03,.03,.975,.97,945,700); c=cv2.GaussianBlur(lin(a).mean(2),(0,0),14); prof=c.mean(0); x=np.arange(945); base=np.interp(x,[0,620,690,850,944],[prof[0],prof[620],prof[600],prof[900],prof[-1]]); gain=np.clip(base/np.maximum(prof,1e-4),.3,1); gain[:600]=1; gain=cv2.GaussianBlur(gain[None].astype(np.float32),(0,0),6)[0]
a=enc((lin(a)*gain[None,:,None]-.012)*1.15); a=cv2.resize(a[30:556,:690].astype(np.float32),(1080,800),interpolation=cv2.INTER_CUBIC)
save('art-primary-hydrangea',a,(.208,.154),OWN,.5)
a=crop('a-purple-min.png',-.05,-.05,1.03,1.05,1000,800); a=white(a,np.median(crop('a-purple-base.png',.1,-.09,.9,-.04,100,20).reshape(-1,3),0)); save('art-primary-bath-lilies',sharp(a),(.20,.16),OWN,.5)
im=cv2.imread('../../frames/upstairs/0371.jpg'); q=np.float32([((x-3)*1.5,(y-729)*1.5) for x,y in ((1116,1152),(1226,1156),(1227,1223),(1117,1216))]); M=cv2.getPerspectiveTransform(q,np.float32([(0,0),(1000,0),(1000,800),(0,800)])); a=cv2.warpPerspective(im,M,(1000,800),flags=cv2.INTER_CUBIC).astype(np.float32); a=white(a,np.median(a[5:25,100:900].reshape(-1,3),0)); save('art-primary-bath-blossoms',sharp(a,3,.6),(.20,.16),OWN,.5)
# a quiet field at dusk, in place of the print whose glass mirrors the room
w,h=900,740; t=np.linspace(0,1,h)[:,None]; ks=[0,.3,.5,.62,.68,.74,.88,1]; cs=np.array([(128,150,112),(176,190,168),(206,214,204),(196,214,214),(150,178,184),(92,128,142),(44,70,84),(22,38,46)],float); a=np.dstack([np.interp(t,ks,cs[:,i]) for i in range(3)]).repeat(w,1)
for x0,y0,r,s in ((.73,.665,46,1),(.30,.675,20,2),(.36,.676,13,3),(.92,.672,17,4)):
    yy,xx=np.mgrid[:h,:w]; d=np.hypot((xx-x0*w)/1.35,yy-y0*h)/r+nz(h,w,14,s)*.10; m=1/(1+np.exp((d-1)*7)); m*= yy<y0*h+r*.55; m=cv2.GaussianBlur(m.astype(np.float32),(0,0),2)[...,None]; a=a*(1-m*.72)+np.array([48,72,78])*m*.72
a+=nz(h,w,3,8)[...,None]*1.5+nz(h,w,120,9)[...,None]*3; save('art-primary-bath-field',a,(.29,.238),'made for this project, a stand-in with the subject and colors of the owner\'s print'.replace('owner','real'),.5)
# landscapes in place of family photos
def scene(s,w,h):
    r=np.random.default_rng(s); pal=[((214,190,160),(236,220,206),(150,140,104),(92,118,84),(60,92,70)),((160,176,226),(206,220,244),(150,132,128),(110,110,96),(70,86,72)),((206,178,140),(234,226,214),(176,150,96),(196,176,130),(170,206,222)),((190,196,196),(228,230,228),(160,160,148),(110,132,112),(60,96,74))][s%4]; sky=np.linspace(0,1,h)[:,None,None]; a=np.array(pal[0])*(1-sky)+np.array(pal[1])*sky; a=np.repeat(a,w,1).astype(np.float32); x=np.arange(w)
    for i in range(3):
        y=h*(.45+.16*i+.03*r.normal())+h*(.09-.02*i)*np.interp(x,np.linspace(0,w,7),r.normal(0,.8,7))+h*.006*r.normal(0,1,w).cumsum()/3; y=cv2.GaussianBlur(y[None].astype(np.float32),(0,0),max(2,w*.02))[0]; m=np.clip(np.arange(h)[:,None]-y[None],0,1)[...,None]; a=a*(1-m)+(np.array(pal[2+i])*(1+.05*nz(h,w,5+i*3,s*7+i)[...,None]+.05*nz(h,w,60,s*5+i)[...,None]))*m
    return np.clip(a,0,255)
W,Hh=1000,1150; a=np.full((Hh,W,3),(32,30,31),np.float32); cw=[190,250,190,170]; k=0
for r_ in range(4):
    x=40+(r_%2)*14; hs=[225,215,235,220][r_]; y=52+r_*268
    for c_ in range(4): w_=[200,250,205,190][(c_+r_)%4]; hh=int(hs-(k*37%40)); a[y+(k*13%26):y+(k*13%26)+hh,x:x+w_]=scene(k+1,w_,hh); x+=w_+22; k+=1
save('art-primary-collage',a,(.42,.483),'made for this project, neutral landscapes in place of family photos',.5)
for i in (1,2): save(f'art-primary-pair-{i}',scene(i+1 if i==1 else 5,520,680),(.155,.203),'made for this project, a neutral landscape in place of a family photo',.5)
