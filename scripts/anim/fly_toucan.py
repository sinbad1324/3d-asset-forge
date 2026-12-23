# Example to copy for another bird (bone names of the toucan). walk_any.py output -> wings folded while it walks, plus a flight clip "Fly".   Blender: -- walk.glb out.glb
# A folded wing is not only turned: the segments slide over each other, and the fan of the hand closes finger by finger.
import bpy,sys,os,math
from mathutils import Quaternion,Vector
src,out=sys.argv[sys.argv.index('--')+1:]; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','qa')); import clips
rig,_=clips.load(src); PB=rig.pose.bones; B=rig.data.bones; W=rig.matrix_world.to_3x3(); sc=bpy.context.scene
RW=['bone_12','bone_13','bone_14']; LW=['bone_19','bone_20','bone_21']; X,Y,Z=Vector((1,0,0)),Vector((0,1,0)),Vector((0,0,1))
def q(bn,ax,deg): a=(W.inverted()@ax).normalized(); L=B[bn].matrix_local.to_quaternion(); return L.inverted()@Quaternion(a,math.radians(deg))@L
walk=rig.animation_data.action if rig.animation_data and rig.animation_data.action else bpy.data.actions[0]; walk.name='Walk'; rig.animation_data_create(); rig.animation_data.action=walk; f0,f1=map(int,walk.frame_range)
if walk.slots: rig.animation_data.action_slot=walk.slots[0]
V=(68,12,2,8,.7,.65,30,48,66); F=dict(bone_12=(V[0],V[1]),bone_13=(0,V[2]),bone_14=(0,V[3])); PULL=dict(bone_13=V[4],bone_14=V[5],bone_20=V[4],bone_21=V[5])          # degrees: down against the body, back; share of the segment that slides under the one before, as a folded wing does
for f in range(f0,f1+1):
    sc.frame_set(f); K={}
    for i in range(3):
        for bn,s in ((RW[i],1),(LW[i],-1)): d,k=F[RW[i]]; K[bn]=q(bn,Y,s*d)@q(bn,Z,s*k)
    for bn,k in (('bone_17',V[6]),('bone_16',V[7]),('bone_15',V[8])): K[bn]=q(bn,Z,k); m=f'bone_{int(bn[5:])+7}'; K[m]=q(m,Z,-k)
    for bn,v in K.items(): PB[bn].rotation_mode='QUATERNION'; PB[bn].rotation_quaternion=v; PB[bn].keyframe_insert('rotation_quaternion',frame=f)
    for bn,k in PULL.items(): L=B[bn].matrix_local; PB[bn].location=L.to_3x3().inverted()@((B[bn].parent.head_local-B[bn].head_local)*k); PB[bn].keyframe_insert('location',frame=f)
rig.animation_data.action=None
for p in PB: p.rotation_mode='QUATERNION'; p.rotation_quaternion=(1,0,0,0); p.location=(0,0,0)
fly=bpy.data.actions.new('Fly'); rig.animation_data.action=fly; n=24; s_=lambda t: math.sin(2*math.pi*t)
root=[p for p in PB if not p.parent][0]; up=(rig.matrix_world.inverted().to_3x3()@Z); Lr=B[root.name].matrix_local.to_3x3().inverted()
for f in range(n+1):
    t=f/n; K={}
    for i,(amp,lag,mean) in enumerate(((34,0,-6),(16,.10,-2),(20,.20,2))):
        a=-(amp*s_(t-lag))+mean
        for bn,s in ((RW[i],1),(LW[i],-1)): K[bn]=q(bn,Y,s*a)@q(bn,Z,s*(10*max(0,s_(t+.25-lag)) if i==2 else 0))
    for bn,a in (('bone_25',38),('bone_36',38),('bone_26',42),('bone_37',42)): K[bn]=q(bn,X,a+3*s_(t))
    K['bone_47']=q('bone_47',X,4*s_(t-.15)); K['bone_5']=q('bone_5',X,-10-2*s_(t))
    for bn,v in K.items(): PB[bn].rotation_quaternion=v; PB[bn].keyframe_insert('rotation_quaternion',frame=f+1)
    root.location=Lr@(up*(.25-.022*s_(t-.05))); root.keyframe_insert('location',frame=f+1)
for a in (walk,fly):
    tr=rig.animation_data.nla_tracks.new(); tr.name=a.name; st=tr.strips.new(a.name,int(a.frame_range[0]),a); 
rig.animation_data.action=None
bpy.ops.export_scene.gltf(filepath=out,export_format='GLB',export_animation_mode='NLA_TRACKS',export_yup=True); print('CLIPS',[a.name for a in bpy.data.actions])
