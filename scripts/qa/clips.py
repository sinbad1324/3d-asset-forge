"""Shared by the QA and export scripts: load an animated GLB at 30 fps and play ONE of its clips (the importer stacks them all)."""
import bpy, bmesh
def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.context.scene.render.fps = 30      # before the import, or the keys are resampled to 24
    bpy.ops.import_scene.gltf(filepath=path); rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); return rig, [o for o in bpy.data.objects if o.type == 'MESH' and o.parent == rig]
def sew(o):                    # glTF cuts the mesh at every UV seam: sew it back BEFORE any decimation or unwrap, or cracks open and islands explode
    bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bm.to_mesh(o.data); bm.free()
def play(rig, act=None):       # returns the last frame; act = name, action, or None for the only clip
    names = [x.name for x in bpy.data.actions]; act = act or (names[0] if len(names) == 1 else None); assert act, 'several clips, choose one: '+', '.join(names)
    act = bpy.data.actions[act] if isinstance(act, str) else act; rig.animation_data_create()
    for t in rig.animation_data.nla_tracks: t.mute = True
    for b in rig.pose.bones: b.matrix_basis.identity()
    rig.animation_data.action = act; rig.animation_data.action_slot = act.slots[0]; return round(act.frame_range[1])
