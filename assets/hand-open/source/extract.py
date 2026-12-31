"""Cuts the right hand and forearm of the MakeHuman body out: points (m), faces, uv, weights, joints. Writes hand-raw.npz + clay renders."""
import json,gzip,sys,pathlib,numpy as np
H=pathlib.Path(__file__).resolve().parents[1]; M=H/"mpfb"
V=[];VT=[];F=[];FT=[];G=[];g=None;groups={}
for l in open(M/"base.obj"):
    p=l.split()
    if not p: continue
    if p[0]=="v": V.append([float(x) for x in p[1:4]])
    elif p[0]=="vt": VT.append([float(x) for x in p[1:3]])
    elif p[0]=="g": g=p[1]
    elif p[0]=="f":
        a=[q.split("/") for q in p[1:]]; F.append([int(q[0])-1 for q in a]); FT.append([int(q[1])-1 for q in a]); G.append(g)
V=np.array(V);VT=np.array(VT)
def target(path,k):
    f=gzip.open(path,"rt") if str(path).endswith("gz") else open(path)
    for l in f:
        if l.startswith("#") or not l.strip(): continue
        i,x,y,z=l.split(); V[int(i)]+=k*np.array([float(x),float(y),float(z)])
for t,k in json.loads(sys.argv[1] if len(sys.argv)>1 else "{}").items(): target(H/t,k)
rig=json.load(open(M/"rigs/rig.default.json")); rig=rig.get("bones",rig)
W=json.load(open(M/"rigs/weights.default.json"))["weights"]
bones=["lowerarm01.R","lowerarm02.R","wrist.R"]+[f"metacarpal{i}.R" for i in (1,2,3,4)]+[f"finger{i}-{j}.R" for i in range(1,6) for j in (1,2,3)]
w=np.zeros((len(V),len(bones)))
for b,n in enumerate(bones):
    for i,x in W.get(n,[]): w[i,b]=x
jv={}
for f,gg in zip(F,G):
    if gg and gg.startswith("joint-"): jv.setdefault(gg,set()).update(f)
J=np.zeros((len(bones),2,3)); 
for b,n in enumerate(bones):
    for e,k in enumerate(("head","tail")):
        q=rig[n][k]
        J[b,e]=V[sorted(jv[q["cube_name"]])].mean(0) if q["strategy"]=="CUBE" else (V[q["vertex_index"]] if q["strategy"]=="VERTEX" else V[q["vertex_indices"]].mean(0))
fs=[(f,t) for f,t,gg in zip(F,FT,G) if gg=="body" and all(w[i].sum()>0.5 for i in f)]
use=sorted({i for f,_ in fs for i in f}); new={i:k for k,i in enumerate(use)}
# meters, blender axes: x right, z up, y back
def ax(p): p=np.asarray(p)*0.1; return np.stack([p[...,0],-p[...,2],p[...,1]],-1)
out=dict(v=ax(V[use]),w=w[use],f=np.array([[new[i] for i in f] for f,_ in fs]),uv=np.array([[VT[i] for i in t] for _,t in fs]),J=ax(J),bones=bones,ids=np.array(use))
np.savez(H/"work/hand-raw.npz",**out); print(len(use),"verts",len(fs),"faces"); 
for n,j in zip(bones,ax(J)): print(n,j.round(4).tolist(),round(float(np.linalg.norm(j[1]-j[0]))*100,2),"cm")
