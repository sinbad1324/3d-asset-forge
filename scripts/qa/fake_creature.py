# Made-up creatures for the smoke test, with shapes the real models do not have.  Blender: -- out.glb cow|spider [size=1]
# cow = four perfectly straight legs; spider = eight legs, two of the SAME side on one bone
import bpy, sys, math
from mathutils import Matrix, Vector as V
out, kind, *size = sys.argv[sys.argv.index('--')+1:]; bpy.ops.wm.read_factory_settings(use_empty=True)
rig = bpy.data.objects.new('rig', bpy.data.armatures.new('rig')); bpy.context.scene.collection.objects.link(rig); bpy.context.view_layer.objects.active = rig; bpy.ops.object.mode_set(mode='EDIT'); pts, faces, owner = [], [], []
def bone(name, a, b, parent=None, r=.03):          # a bone and its tube of skin
    e = rig.data.edit_bones.new(name); e.head, e.tail = a, b; e.parent = parent and rig.data.edit_bones[parent]; a, b = V(a), V(b); x = (b-a).orthogonal().normalized(); y = (b-a).normalized().cross(x); k = len(pts)
    for i in range(5):
        for j in range(8): w = math.pi*j/4; pts.append(a.lerp(b, i/4)+(x*math.cos(w)+y*math.sin(w))*r); owner.append(name)
    faces.extend([k+i*8+j, k+i*8+(j+1) % 8, k+i*8+8+(j+1) % 8, k+i*8+8+j] for i in range(4) for j in range(8))
if kind == 'spider':
    bone('body', (0, 0, .5), (0, -.3, .5), r=.2); bone('head', (0, -.3, .5), (0, -.6, .6), 'body', .12)
    for s in (1, -1):
        for g, y in (('front', -.15), ('back', .15)):
            bone(f'{g}{s}', (0, 0, .5), (.15*s, y, .5), 'body')
            for k in (1, 2.2): n = f'{g}{s}_{k}'; bone(n+'a', (.15*s, y, .5), (.45*s, y*k*1.3, .75), f'{g}{s}'); bone(n+'b', (.45*s, y*k*1.3, .75), (.75*s, y*k*1.6, .4), n+'a'); bone(n+'c', (.75*s, y*k*1.6, .4), (.9*s, y*k*1.8, 0), n+'b')
else:
    bone('pelvis', (0, .6, 1), (0, .2, 1), r=.2); bone('spine', (0, .2, 1), (0, -.5, 1), 'pelvis', .2); bone('chest', (0, -.5, 1), (0, -.7, 1.1), 'spine', .18); bone('head', (0, -.7, 1.1), (0, -1.1, 1.4), 'chest', .12)
    for p, y in (('pelvis', .6), ('chest', -.55)):
        for s in (.17, -.17): n = f'{p}{s}'; bone(n+'a', (s, y, .95), (s, y, .5), p); bone(n+'b', (s, y, .5), (s, y, .12), n+'a'); bone(n+'c', (s, y, .12), (s, y-.1, .02), n+'b')
bpy.ops.object.mode_set(mode='OBJECT'); me = bpy.data.meshes.new('skin'); me.from_pydata(pts, [], faces); o = bpy.data.objects.new('skin', me); bpy.context.scene.collection.objects.link(o); o.parent = rig; o.modifiers.new('rig', 'ARMATURE').object = rig
for i, n in enumerate(owner): (o.vertex_groups.get(n) or o.vertex_groups.new(name=n)).add([i], 1, 'REPLACE')
for d in (me, rig.data): d.transform(Matrix.Scale(float(size[0]) if size else 1, 4))
bpy.ops.export_scene.gltf(filepath=out); print('FAKE', kind, len(rig.data.bones), 'bones')
