# Example to copy for another bird (the bone names are those of the toucan: adapt R2L, EXTRA, ARM and the tail bones).
# every loose feather of a rigged bird -> a copy of one of the pictured feathers: same place, size, curve; one rigid set of weights each.  in.glb out.glb atlas_dir
import bpy,sys,json,bmesh,numpy as np
from mathutils import Vector
src,out,ad=sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath=src,disable_bone_shape=True)
rig=[o for o in bpy.data.objects if o.type=='ARMATURE'][0]; o=[o for o in bpy.data.objects if o.type=='MESH'][0]; M=o.matrix_world.copy(); Mi=M.inverted(); W=rig.matrix_world; B=rig.data.bones
A=json.load(open(ad+'/feathers.json')); S=A['size']; A=A['f']
R2L={f'bone_{i}':f'bone_{i+7}' for i in range(11,18)}|{f'bone_{i}':f'bone_{i+11}' for i in range(25,36)}|{'bone_54':'bone_52','bone_55':'bone_53'}; L2R={v:k for k,v in R2L.items()}; EXTRA={f'bone_{i}' for i in range(56,62)}; ARM=[f'bone_{i}' for i in range(12,18)]
gn=[g.name for g in o.vertex_groups]; bm=bmesh.new(); bm.from_mesh(o.data); dl=bm.verts.layers.deform.active; vs=list(bm.verts); bm.verts.index_update(); P=np.array([(M@v.co)[:] for v in vs])
w=[{gn[g]:x for g,x in v[dl].items() if x>1e-4} for v in vs]

near=lambda q: int(np.argmin(((P-q)**2).sum(1)))
# 1. the skeleton gave the left wing a second chain of bones: take the weights of the right side instead
def sym(i):
    if P[i,0]>-1e-4: d=dict(w[i])
    else: d={R2L.get(b,b):x for b,x in w[near(P[i]*(-1,1,1))].items()}
    d={b:x for b,x in d.items() if b not in EXTRA and not (P[i,0]>0 and b in L2R) and not (P[i,0]<0 and b in R2L)}; return d or dict(w[i])
new=[sym(i) for i in range(len(vs))]
# 2. loose pieces, seams welded
key={}; par=list(range(len(vs)))
def f(a):
    while par[a]!=a: par[a]=par[par[a]]; a=par[a]
    return a
for i,q in enumerate(P):
    k=tuple(np.round(q/2e-5).astype(int)); j=key.setdefault(k,i); par[f(i)]=f(j)
for e in bm.edges: par[f(e.verts[0].index)]=f(e.verts[1].index)
G={}
for i in range(len(vs)): G.setdefault(f(i),[]).append(i)
pieces=[]
for g in G.values():
    g=np.array(g)
    if len(set(np.sign(P[g,0].round(3))))>1 and len(g)<220 and P[g,1].min()>.1 and np.ptp(P[g,0])>.15: pieces+=[g[P[g,0]>=0],g[P[g,0]<0]]     # two tail feathers joined in the middle
    else: pieces.append(g)
bones={b.name:np.array((W@b.head_local)[:]) for b in B}; ends={b.name:np.array((W@b.tail_local)[:]) for b in B}
def seg(q,b): a,c=bones[b],ends[b]; t=np.clip((q-a)@(c-a)/((c-a)@(c-a)),0,1); return np.linalg.norm(q-a-t*(c-a))
kill=set(); V=[];UV=[];FA=[];WG=[]; n=dict(wing=0,small=0,tail=0); tris=0
for g in pieces:
    Q=P[g]; c=Q.mean(0); u,s,vt=np.linalg.svd(Q-c,full_matrices=False); L=np.ptp((Q-c)@vt.T,0)
    if not(.045<L[0]<.52 and L[1]/L[0]<.68 and L[2]<.03 and c[1]>-.17 and len(g)<220): continue
    tail=c[1]>.2 and abs(c[0])<.16 and L[0]>.25 and abs(vt[0][1])>.7; ax=vt[0]; ax=ax if ax[1]>0 or abs(ax[1])<.05 else -ax
    if abs(ax[1])<.05 and ax[0]*c[0]<0: ax=-ax
    if abs(ax[0])>.5 and ax[0]*c[0]<0: ax=-ax          # outer feathers point outwards
    N=np.cross(ax,vt[1]); N=N if N[2]>0 else -N; T=np.cross(ax,N); t=(Q-c)@ax; lo,hi=t.min(),t.max(); t=(t-lo)/(hi-lo); y=(Q-c)@T; z=(Q-c)@N
    cz=np.polyfit(t,z,2); mid=[(y[(t>=a)&(t<=a+.34)].min()+y[(t>=a)&(t<=a+.34)].max())/2 if ((t>=a)&(t<=a+.34)).any() else 0 for a in (0,.33,.66)]; cy=np.polyfit((.17,.5,.83),mid,1)
    half=max(np.ptp(y[(t>=a)&(t<=a+.3)]) if ((t>=a)&(t<=a+.3)).sum()>1 else 0 for a in (.2,.4,.6))/2; half=max(half,L[1]*.42)
    kind='tail' if tail else 'wing' if L[0]>.1 else 'small'; a=A[kind]; n[kind]+=1
    r0={'wing':.14,'tail':.14,'small':.44}[kind]; K={'wing':10,'tail':10,'small':6}[kind]; ref=max(b-a_ for a_,b in a['rows'][20:36])/2
    root=[i for i,tt in zip(g,t) if tt<.35] or list(g); ws={}
    for i in root:
        for b,x in new[i].items(): ws[b]=ws.get(b,0)+x/len(root)
    ok=[b for b in ws if (b in ('bone_47','bone_48','bone_49','bone_50','bone_51','bone_52','bone_53','bone_54','bone_55') if c[1]>.2 else (L2R.get(b,b) in ARM+['bone_11']))]
    ws={b:ws[b] for b in ok} or ws; top=sorted(ws.items(),key=lambda x:-x[1])[:2]; tot=sum(x for _,x in top); top={b:x/tot for b,x in top}
    fan=np.degrees(np.arctan2(abs(ax[0]),ax[1]))      # the fan of the hand can close: feathers that point further out follow a finger, not the palm
    if c[1]<.2 and L2R.get(max(top,key=top.get),max(top,key=top.get)) in ('bone_14','bone_15','bone_16','bone_17'):
        k='bone_14' if fan<20 else 'bone_17' if fan<38 else 'bone_16' if fan<55 else 'bone_15'; top={R2L[k] if c[0]<0 else k:1.}
    flip=(sum(n.values())%2==0); base=len(V); over=1.06 if kind!='small' else 1.12; cols=(-1,0,1)
    for k in range(K+1):
        tt=k/K; row=r0+(1-r0)*tt; e=a['rows'][int(round(row*40))]; lo_,hi_=min(e[0],a['rows'][min(40,int(round(row*40))+1)][0]),max(e[1],a['rows'][min(40,int(round(row*40))+1)][1])
        lo_,hi_=max(0,lo_-5),min(a['w'],hi_+5); shaft=(lo_+hi_)/2; mc=a['w']/2
        for j in cols:
            px=lo_ if j<0 else hi_ if j>0 else shaft; d=(px-mc)/ref*half*over*(-1 if flip else 1); d=float(np.clip(d,-half*1.5,half*1.5)); Tt=lo+(hi-lo)*tt*1.03
            q=c+ax*Tt+T*(np.polyval(cy,tt)+d)+N*(np.polyval(cz,tt)+(.10*half if j==0 else 0)); V.append(q); UV.append(((a['x']+px)/S,1-(S-8-row*a['h'])/S)); WG.append(top)
    for k in range(K):
        for j in range(2): A0=base+k*3+j; FA.append((A0,A0+1,A0+4,A0+3) if not flip else (A0,A0+3,A0+4,A0+1))
    kill|=set(g.tolist())
print('FEATHERS',n,'old triangles removed',sum(all(v.index in kill for v in fa.verts) for fa in bm.faces),'new',2*len(FA))
for i,v in enumerate(vs):
    v[dl].clear()
    for b,x in new[i].items(): v[dl][o.vertex_groups[b].index]=x
bmesh.ops.delete(bm,geom=[vs[i] for i in kill],context='VERTS'); bm.to_mesh(o.data); bm.free()
me=bpy.data.meshes.new('feathers'); me.from_pydata([Mi@Vector(q) for q in V],[],FA); uv=me.uv_layers.new(name='UVMap')
for l in me.loops: uv.data[l.index].uv=UV[l.vertex_index]
fo=bpy.data.objects.new('feathers',me); bpy.context.scene.collection.objects.link(fo); fo.parent=o.parent; fo.matrix_world=M
for i,d in enumerate(WG):
    for b,x in d.items(): (fo.vertex_groups.get(b) or fo.vertex_groups.new(name=b)).add([i],x,'REPLACE')
m=bpy.data.materials.new('feathers'); m.use_nodes=True; nt=m.node_tree; bs=nt.nodes['Principled BSDF']; tx=nt.nodes.new('ShaderNodeTexImage'); tx.image=bpy.data.images.load(ad+'/feathers.png'); nt.links.new(tx.outputs[0],bs.inputs['Base Color']); bs.inputs['Roughness'].default_value=.6
r=nt.nodes.new('ShaderNodeMath'); r.operation='ROUND'; nt.links.new(tx.outputs[1],r.inputs[0]); nt.links.new(r.outputs[0],bs.inputs['Alpha']); m.use_backface_culling=False; me.materials.append(m)
for p in me.polygons: p.use_smooth=True
mod=fo.modifiers.new('Armature','ARMATURE'); mod.object=rig
bpy.context.view_layer.objects.active=rig; bpy.ops.object.mode_set(mode='EDIT')
for b in EXTRA: rig.data.edit_bones.remove(rig.data.edit_bones[b])
bpy.ops.object.mode_set(mode='OBJECT')
for b in EXTRA:
    g=o.vertex_groups.get(b)
    if g: o.vertex_groups.remove(g)
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',export_yup=True); print('SAVED',len(rig.data.bones),'bones')
