"""New texture layout for the hand, from the seams of the body's own layout. Rewrites hand-base.npz with uv in 0..1 and prints the size one repeat covers."""
import bpy,bmesh,sys,numpy as np,math
A="assets/hand-open/hand-base.npz"; d=dict(np.load(A)); v,f=d["points"],d["faces"]; uv=d["uv0"] if "uv0" in d else d["uv"]
bpy.ops.wm.read_factory_settings(use_empty=True)
me=bpy.data.meshes.new("h"); me.from_pydata(v.tolist(),[],f.tolist()); o=bpy.data.objects.new("h",me); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.objects.active=o; o.select_set(True)
l=me.uv_layers.new(name="UVMap"); l.data.foreach_set("uv",uv.reshape(-1).astype(np.float32))
bm=bmesh.new(); bm.from_mesh(me); L=bm.loops.layers.uv.active; n=0
for e in bm.edges:
    if len(e.link_loops)==2:
        a,b=e.link_loops; same=(a[L].uv-b.link_loop_next[L].uv).length<1e-5 and (a.link_loop_next[L].uv-b[L].uv).length<1e-5; e.seam=not same; n+=not same
bm.to_mesh(me); print("seams",n,"island faces")
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
bpy.ops.uv.unwrap(method="MINIMUM_STRETCH",margin=0.0,iterations=60,no_flip=True,correct_aspect=False)
bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale()
bpy.ops.uv.pack_islands(udim_source="CLOSEST_UDIM",rotate=True,rotate_method="ANY",scale=True,margin_method="FRACTION",margin=0.008,shape_method="CONCAVE")
bpy.ops.object.mode_set(mode="OBJECT"); l=me.uv_layers[0]; q=np.empty(len(me.loops)*2,np.float32); l.data.foreach_get("uv",q); q=q.reshape(-1,4,2)
p=v[f]; a3=np.linalg.norm(np.cross(p[:,2]-p[:,0],p[:,3]-p[:,1]),axis=1)/2; e1,e2=q[:,2]-q[:,0],q[:,3]-q[:,1]; a2=np.abs(e1[:,0]*e2[:,1]-e1[:,1]*e2[:,0])/2; r=np.sqrt(a2/a3); 
print("fill",a2.sum(),"range",q.min(),q.max(),"size_m",1/np.median(r),"stretch p2 p98",np.percentile(r/np.median(r),[2,25,75,98]))
d["uv0"]=uv; d["uv"]=q; d["size_m"]=np.array(1/np.median(r)); np.savez_compressed(A,**d); np.savez(".tools/makehuman/work/uvview.npz",q=q,r=r/np.median(r),y=p.mean(1))
