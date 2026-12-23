# The skeleton UniRig found on a humanoid -> the joints of our profile. Reads the SHAPE of the tree (hips, spine, arms, legs), never the bone names, and refuses anything else.
# Blender: -- skeleton.fbx base_profile.json out_profile.json [all]     base = written by find_joints.py, or any humanoid profile of the same model: only its joints change
# Only the ARMS are taken (measured best on two characters); "all" also takes trunk and legs: that made the skirt test fail on the knight, use it only when the base profile is visibly wrong there.
# The model given to UniRig must already be in our frame (height 2, ground z=-1, facing -Y), as find_joints.py writes it.
import sys, json
def names(B):      # B: {bone: (x, y, z, parent)} -> {our name: bone}, [last bones of the fingers]
    kids = {b: [c for c in B if B[c][3] == b] for b in B}; under = lambda b: [b]+[x for c in kids[b] for x in under(c)]; z = [v[2] for v in B.values()]; H = max(z)-min(z); big = lambda b: len(under(b)); top = lambda b: max(B[x][2] for x in under(b))
    root = [b for b in B if B[b][3] is None]; assert len(root) == 1, 'not one single skeleton'; hips = root[0]
    while len(kids[hips]) == 1: hips = kids[hips][0]
    far = lambda b: max((B[x][0] for x in under(b)), key=abs)
    legs = [b for b in kids[hips] if min(B[x][2] for x in under(b)) < B[hips][2]-.35*H]; assert len(legs) == 2 and far(legs[0])*far(legs[1]) < 0, f'{len(legs)} legs under the hips: not a humanoid'
    up = [b for b in kids[hips] if b not in legs]; assert up, 'no spine'; spine = [max(up, key=top)]
    arms = lambda b: [c for c in sorted(kids[b], key=top)[:-1] if abs(far(c)) > .15*H]        # without the highest branch: that is the neck, however wide the hair or the horns
    while len(arms(spine[-1])) < 2: assert kids[spine[-1]], 'no arms, or no head above them'; spine.append(max(kids[spine[-1]], key=big))
    a = arms(spine[-1]); assert len(a) == 2 and far(a[0])*far(a[1]) < 0, f'{len(a)} arms: not a humanoid'
    def chain(b):      # the main line of a limb: past small side branches (cuff, strap), down to the fork of the fingers
        r = [b]
        while kids[r[-1]]:
            k = sorted(kids[r[-1]], key=big)[::-1]
            if len(k) > 1 and big(k[0]) < 2*big(k[1]): break
            r.append(k[0])
        return r
    n = chain(max(kids[spine[-1]], key=top)); N = {'Hips': hips, 'Spine1': spine[0], **({'Spine2': spine[1]} if len(spine) > 2 else {}), 'Chest': spine[-1], **({'Neck1': n[0]} if len(n) > 1 else {}), 'Head': n[min(1, len(n)-1)]}
    if len(spine) == 1: del N['Spine1']
    for l, want in ((a, ('Shoulder', 'Arm', 'ForeArm', 'Hand')), (legs, ('Leg', 'Shin', 'Foot', 'ToeBase'))):
        for b in l:
            s = 'Right' if far(b) < 0 else 'Left'; c = chain(b); assert len(c) >= 3, f'{s} limb with {len(c)} joints only'; N.update({s+x: y for x, y in zip(want[1:] if l is a and len(c) == 3 else want, c)})
    return N, [x for h in (N['LeftHand'], N['RightHand']) for x in under(h)[1:] if not kids[x]]
def joints(B, N, tips):  # RIGHT side = mean of both sides, trunk on x = 0
    J = {}
    for n, b in N.items():
        x, y, z, _ = B[b]
        if n.startswith('Right') and 'Left'+n[5:] in N: u, v, w, _ = B[N['Left'+n[5:]]]; J[n] = [(x-u)/2, (y+v)/2, (z+w)/2]        # on one side only (collarbone): the base profile keeps its own
        elif not n.startswith(('Left', 'Right')): J[n] = [0, y, z]
    h = J['RightHand']; f = J['RightForeArm']; tips = sorted(([-abs(B[b][0]), B[b][1], B[b][2]] for b in tips), key=lambda t: -sum((p-q)**2 for p, q in zip(t, h)))[:6]
    J['RightHandEnd'] = [sum(c)/len(tips) for c in zip(*tips)] if tips else [p+.45*(p-q) for p, q in zip(h, f)]      # no fingers: straight on from the forearm
    return {k: [round(c, 3) for c in v] for k, v in J.items()}
def read(path):
    import bpy
    bpy.ops.wm.read_factory_settings(use_empty=True); (bpy.ops.import_scene.fbx(filepath=path, ignore_leaf_bones=False) if path.lower().endswith('.fbx') else bpy.ops.import_scene.gltf(filepath=path))
    rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); return {b.name: (*(rig.matrix_world @ b.head_local), b.parent and b.parent.name) for b in rig.data.bones}
if __name__ == '__main__':
    src, base, out, *more = sys.argv[sys.argv.index('--')+1:]; assert more in ([], ['all']), f'unknown option {more}'; B = read(src); J = joints(B, *names(B)); P = json.load(open(base, encoding='utf8')); old = P['joints']
    z = [v[2] for v in B.values()]; assert -1.15 < min(z) < -.5 and .2 < max(z) < 1.15, f'skeleton from {min(z):.2f} to {max(z):.2f}: the model given to UniRig is not in our frame'
    J = J if more else {k: v for k, v in J.items() if any(x in k for x in ('Shoulder', 'Arm', 'Hand'))}
    gap = {k: sum((p-q)**2 for p, q in zip(J[k], old[k]))**.5 for k in J if k in old}; wrong = {k: round(v, 2) for k, v in gap.items() if v > .2}; assert more or not wrong, f'{wrong} away from the base profile (height 2; two good characters: .08 at most): wrong skeleton or wrong base, look at both'
    P['joints'] = {**old, **{k: v for k, v in J.items() if k in old}}; P['note'] = 'Joints from UniRig (unirig_joints.py). RIGHT side (x<0), mirrored to the left.'; json.dump(P, open(out, 'w', encoding='utf8'), indent=1)
    print('UNIRIG joints', len(gap), 'of', len(old), '; distance to the base profile:', ', '.join(f'{k} {v:.3f}' for k, v in sorted(gap.items(), key=lambda x: -x[1])))
