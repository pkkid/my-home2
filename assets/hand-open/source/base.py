"""hand-can.npz -> assets/hand-open/hand-base.npz : renamed bones, forearm cut, nail frames."""
import numpy as np
d=np.load(".tools/makehuman/work/hand-can.npz"); v,w,f,uv,J=d["v"],d["w"],d["f"],d["uv"],d["J"]; b=list(d["bones"])
names=["forearm","hand","palm2","palm3","palm4","palm5"]+[f"f{i}{x}" for i in range(1,6) for x in "abc"]
src={"forearm":["lowerarm01.R","lowerarm02.R"],"hand":["wrist.R"],**{f"palm{i+1}":[f"metacarpal{i}.R"] for i in (1,2,3,4)},**{f"f{i}{x}":[f"finger{i}-{k}.R"] for i in range(1,6) for k,x in ((1,"a"),(2,"b"),(3,"c"))}}
W=np.stack([sum(w[:,b.index(s)] for s in src[n]) for n in names],1); W/=W.sum(1,keepdims=True)
JJ=np.stack([J[b.index(src[n][-1])] for n in names])
# keep faces above y=-0.135
keep=(v[f][:,:,1].max(1)>-.150); f2=f[keep]; uv2=uv[keep]; use=np.unique(f2); new=-np.ones(len(v),int); new[use]=range(len(use)); v2=v[use]; W2=W[use]; f2=new[f2]
fn=np.cross(v2[f2[:,2]]-v2[f2[:,0]],v2[f2[:,3]]-v2[f2[:,1]]); fn/=np.linalg.norm(fn,axis=1,keepdims=True)
up=[]
for i in range(1,6):
    h,t=JJ[names.index(f"f{i}c")]; k=JJ[names.index(f"f{i}b")][0]; dd=(t-h)/np.linalg.norm(t-h); c=v2[f2].mean(1); s=(c-h)@dd; L=np.linalg.norm(t-h)
    m=(W2[f2].mean(1)[:,names.index(f"f{i}c")]>.9)&(s>L*.45)&(s<L*.95); n=fn[m]-np.outer(fn[m]@dd,dd); n/=np.linalg.norm(n,axis=1,keepdims=True); g=np.array([0,0,1.]) if i>1 else np.cross(k-JJ[names.index("f1a")][0],(0,0,1.))
    if i==1: g=np.array([-.8,0,.6])
    g=g-dd*(g@dd); g=g/np.linalg.norm(g)
    for T in np.r_[np.linspace(.6,.93,12),[.93]*6]:      # the widest flat region facing out is the nail plate
        q=(n@g)>T; g=n[q].mean(0); g/=np.linalg.norm(g)
    up.append(g); print(i,"nail up",g.round(2),q.sum(),"plane",np.round(np.cross(h-k,t-h)/np.linalg.norm(np.cross(h-k,t-h)),2),"curl",np.cross(dd,-g).round(2))
np.savez_compressed("assets/hand-open/hand-base.npz",points=v2.astype(np.float32),weights=W2.astype(np.float32),faces=f2.astype(np.int32),uv=uv2.astype(np.float32),joints=JJ,bones=np.array(names),nail_up=np.array(up)); print(len(v2),len(f2))
