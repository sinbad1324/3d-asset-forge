"""Runs every rig, colour, QA, viewer and export script on COPIES of already made models, and prints PASS or FAIL.
python scripts/smoke_test.py <work_dir> [name ...]      about 1 min, no GPU. Inputs: ~/Documents/3d_models and ~/Documents/spider_3d."""
import concurrent.futures as cf, json, os, re, shutil, socket, struct, subprocess, sys, time
H = os.path.expanduser('~').replace('\\', '/'); K = os.path.dirname(os.path.abspath(__file__)).replace('\\', '/'); W = os.path.abspath(sys.argv[1]).replace('\\', '/'); os.makedirs(W, exist_ok=True)
BL = os.environ.get('BLENDER', 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'); HY = os.environ.get('HUNYUAN_DIR', H+'/Documents/hunyuan3d'); PY = HY+'/.venv/Scripts/python.exe'; BASH = 'C:/Program Files/Git/bin/bash.exe'
M, SP = f'{H}/Documents/3d_models', f'{H}/Documents/spider_3d'
INS = {'ant': ('fourmi_rousse', 'ant_profile_p3', 'fourmi_rousse_local', 'fourmi_rousse_spec', 34), 'mantis': ('mante_religieuse', 'mante_profile_rigid_p3', None, 'mante_religieuse_spec', 35), 'dragonfly': ('libellule_empereur', 'libel_profile_p3', None, 'libellule_empereur_spec', 35)}
def sh(*c, want=(), out=(), env=None, cwd=None, code=0):
    r = subprocess.run(c, capture_output=True, text=True, encoding='utf-8', errors='replace', env=dict(os.environ, **(env or {})), cwd=cwd, timeout=500); t = r.stdout+r.stderr
    miss = [w for w in want if w not in t]+[o for o in out if not os.path.exists(o)]
    if miss or (code is not None and r.returncode != code) or (code == 0 and 'Traceback' in t): raise RuntimeError(f'code {r.returncode}, missing {miss}: ...'+t[-900:])
    return t
def blend(f, script, *a, **k): return sh(BL, '-b', *([f] if f else ['--factory-startup']), '--python-exit-code', '1', '--python', f'{K}/{script}', '--', *a, **k)
def insect(n):
    sp, prof, glb, spec, pieces = INS[n]; d = f'{W}/{n}'; os.makedirs(d+'/rig', exist_ok=True); shutil.copy(f'{M}/{sp}/rig/{prof}.json', d+'/rig/p.json'); p = json.load(open(d+'/rig/p.json')); src = p['p3sam']['shape_path'].replace('_shape.glb', '.glb')
    t = sh(BASH, f'{K}/rig/run_p3_rig.sh', d, src, 'rig/p.json', 'rig/out', env={'PYVENV': PY, 'BLENDER': BL}, want=['RIGID pieces'], out=[d+'/rig/out.glb']); assert json.load(open(d+'/rig/p.json')) == p, 'the profile was changed'; got = int(t.split('RIGID pieces')[1].split()[0]); assert got == pieces, f'{got} pieces instead of {pieces}'
    q = blend(None, 'qa/qa_gate.py', d+'/rig/out.glb', f'{K}/../profiles/{spec}.json', d+'/qa', code=None, out=[d+'/qa/out_qa_report.json']); rep = json.load(open(d+'/qa/out_qa_report.json'))
    assert rep['pass'], rep['errors'][:3]
    if n == 'ant': blend(None, 'anim/walk_any.py', d+'/rig/out.glb', d+'/walk.glb', 'legs=6', 'lift=.2', want=['WALK 6 legs']); blend(None, 'qa/check_creature_walk.py', d+'/walk.glb', want=['CREATURE WALK PASS'])
    return f'{got} pieces, QA gate passes'+(', walks on 6 legs' if n == 'ant' else '')
def viewer():
    d = f'{W}/viewer'; b = d+'/_viewer_build'; os.makedirs(d, exist_ok=True)
    if not os.path.isdir(b+'/node_modules'): shutil.copytree(f'{M}/fourmi_rousse/_viewer_build', b, dirs_exist_ok=True)
    sh(sys.executable, f'{K}/viewer/build_viewer.py', f'{M}/fourmi_rousse/rig/fourmi_p3.glb', f'{K}/../profiles/fourmi_rousse_spec.json', d+'/ant.html', out=[d+'/ant.html']); return f"{os.path.getsize(d+'/ant.html')//1000} kB"
def limits(): sh('node', f'{K}/viewer/test_limits.mjs', want=['ALL LIMIT TESTS PASSED']); return '0 degree overshoot'
def spider():         # in a folder with an accent and a space, like C:/Users/José: pymeshlab refuses such paths
    d = f'{W}/spider été'; os.makedirs(d, exist_ok=True); g = d+'/s.glb'; b = d+'/s.blend'; blend(None, 'rig/rig_spider.py', f'{SP}/spider_final.glb', g, out=[g, b])
    t = blend(b, 'qa/check_feet.py', want=['FOOT']); blend(b, 'qa/dump_rig.py', d+'/d.npz', out=[d+'/d.npz']); sh(PY, f'{K}/qa/plot_rig.py', d+'/d.npz', d+'/plot.png', out=[d+'/plot.png'])
    blend(b, 'anim/render_anim.py', d+'/walk', 'walk', '1', '9', out=[d+'/walk_009.png']); blend(b, 'color/retouch_dump.py', d+'/tex', want=['IMG base', 'IMG mr']); sh(PY, f'{K}/color/retouch_recolor.py', d+'/tex', out=[d+'/tex/base_new.png'])
    c = d+'/c.glb'; blend(b, 'color/retouch_apply.py', d+'/tex', c, want=['EXPORTED'], out=[c]); sh(sys.executable, f'{K}/viewer/embed_glb.py', c, d+'/game.html', out=[d+'/game.html'])
    blend(d+'/c.blend', 'export/roblox_export.py', d+'/roblox', 'Spider', want=['EXPORTED', 'TRIS'], out=[d+'/roblox/Spider.fbx']+[f'{d}/roblox/Spider_{m}.png' for m in ('color', 'roughness', 'metalness')])
    box = "import bpy; g = bpy.data.objects; A = next(o for o in g if o.type == 'ARMATURE'); c = lambda m: (bpy.context.view_layer.update(), sum((m.matrix_world@v.co for v in m.data.vertices), A.location*0)/len(m.data.vertices))[1]; "      # skeleton moved, mesh already called Spider: same place, same name afterwards
    sh(BL, '-b', d+'/c.blend', '--python-exit-code', '1', '--python-expr', box+"m = next(o for o in g if o.type == 'MESH'); m.name = 'Spider'; A.location = (3, 1, 0); A.rotation_mode = 'XYZ'; A.rotation_euler[2] += .6; bpy.app.driver_namespace['c'] = c(m)", '--python', f'{K}/export/roblox_export.py', '--python-expr', box+"e = (c(g['Spider'])-bpy.app.driver_namespace['c']).length; assert e < .02, f'mesh moved by {e}'; print('SAME PLACE')", '--', d+'/moved', 'Spider', want=['SAME PLACE']); return f"{t.count('FOOT')} feet, recoloured, Roblox files written in a folder with an accent"
def bad_rig():   # the gate must REFUSE the old soft-skinned ant
    d = f'{W}/bad'; t = blend(None, 'qa/qa_gate.py', f'{M}/fourmi_rousse/rig/fourmi_rousse_rigged.glb', f'{K}/../profiles/fourmi_rousse_spec.json', d, code=1, want=['edge stretch']); return 'old stretched ant refused, as it should be'
C = f'{M}/compare'; H_ = C+'/humanoid'; CLIPS = [f'{n}={C}/knight_anim/{n.lower()}'+(':loop' if n in ('Walk', 'Run') else '') for n in ('Walk', 'Run', 'Sword', 'Crouch', 'Cheer')]
def rig_and_test(d, model, prof, chin=.70):
    os.makedirs(d, exist_ok=True); blend(None, 'rig/rig_humanoid.py', model, prof, d+'/a.glb', *CLIPS, want=['5 clips'], out=[d+'/a.glb']); return blend(None, 'qa/stretch_test.py', d+'/a.glb', d+'/t', *([f'chin={chin}'] if chin else []), want=['worst per part'])
def knight():
    t = rig_and_test(W+'/knight', H_+'/knight_v3_light.glb', f'{K}/../profiles/chevalier_humanoid.json'); assert 'face PASS' in t and 'skirt PASS' in t, t[-600:]; p = max(map(float, re.findall(r'Sleeve_[LR] ([\d.]+)% in', t))); assert p < 10, f'sleeves {p}%'
    w = blend(None, 'qa/check_walk.py', W+'/knight/a.glb', 'Walk', want=['vertex gap mean 0.0000']); blend(None, 'qa/anim_shots.py', W+'/knight/a.glb', W+'/knight/s', '-35', '2', 'clip=Run', want=['SHOTS 2'], out=[W+'/knight/s_-35_001.png']); return f'5 clips, face and skirt pass, sleeves {p} %'
def bad_skirt():      # without the thigh capsules the test must FAIL
    p = json.load(open(f'{K}/../profiles/chevalier_humanoid.json', encoding='utf8')); p['skirt'].update(thigh=[0, 0], shin=[0, 0]); os.makedirs(W+'/bad_skirt', exist_ok=True); json.dump(p, open(W+'/bad_skirt/p.json', 'w')); t = rig_and_test(W+'/bad_skirt', H_+'/knight_v3_light.glb', W+'/bad_skirt/p.json'); assert 'skirt FAIL' in t; return 'thighs through the skirt detected, as it should be'
def one_piece():
    d = W+'/one'; os.makedirs(d, exist_ok=True); blend(None, 'rig/find_joints.py', H_+'/hunyuan.glb', d+'/b.glb', d+'/p.json', d+'/c.png', want=['JOINTS crotch'], out=[d+'/c.png']); a, b = json.load(open(d+'/p.json'))['joints'], json.load(open(f'{K}/../profiles/chevalier_humanoid.json', encoding='utf8'))['joints']
    g = max(sum((x-y)**2 for x, y in zip(a[k], b[k]))**.5 for k in b); assert g < .08, f'joint {g:.3f} away from the hand-placed one'; rig_and_test(d, d+'/b.glb', d+'/p.json', False); return f'joints found within {g:.3f} of the hand-placed ones, 5 clips'
def new_head():      # one-piece body, its head replaced: the hole left at the neck used to break the automatic weights
    d = W+'/new_head'; os.makedirs(d, exist_ok=True); f = C+'/fighter_parts'; blend(None, 'rig/find_joints.py', f+'/body2.glb', d+'/b.glb', d+'/guess.json', d+'/c.png', out=[d+'/b.glb']); blend(None, 'assemble/attach_head.py', d+'/b.glb', f+'/head.glb', d+'/full.glb', 'chin=.655', 'headchin=.855', want=['HEAD scale'], out=[d+'/full.glb'])
    blend(None, 'assemble/split_coat.py', d+'/full.glb', d+'/split.glb', 'color=.45,.09,.09', 'top=-.10', 'arms=.2', want=['COAT parts', 'Arm_L'], out=[d+'/split.glb']); blend(None, 'export/lighten.py', d+'/split.glb', d+'/l.glb', '50000', '512', want=['LIGHT']); t = rig_and_test(d, d+'/l.glb', f'{K}/../profiles/combattant_humanoid.json', .66)
    assert all(x+' PASS' in t for x in ('face', 'skirt', 'hands')), t[-700:]; p = sum(k*float(re.search(n+r' ([\d.]+)% in', t).group(1)) for n, k in (('Coat', .37), ('Legs', .33), ('Arm_L', .15), ('Arm_R', .15))); assert p < 12, f'body {p}%'; return f'second character: head attached, coat and arms split, 5 clips, face, skirt and hands pass, body {p:.1f} %'      # weighted by the faces of each part
U = C+'/unirig'
def tree(cuff=0, hair=0, floor=0):      # made-up humanoid skeleton: right arm at x -.2, elbow -.42, wrist -.6
    T = {'root': (0, 0, -1, None), 'hips': (0, 0, 0, 'root')} if floor else {'hips': (0, 0, 0, None)}; T.update(sp=(0, 0, .3, 'hips'), neck=(0, 0, .6, 'sp'), head=(0, 0, .7, 'neck'), top=(0, 0, .95, 'head'))
    for m in (1, -1):
        for n, x, z, p in (('leg', .12, 0, 'hips'), ('shin', .13, -.45, 0), ('foot', .13, -.9, 0), ('clav', .05, .52, 'sp'), ('arm', .2, .5, 0), ('fore', .42, .3, 0), ('hand', .6, .1, 0)): T[f'{n}{m}'] = (x*m, 0, z, p or last); last = f'{n}{m}'
        for i in range(4): T[f'f{i}{m}'] = (.66*m, .02*i, 0, f'hand{m}')
        if cuff: T[f'cuff{m}'] = (.45*m, -.05, .3, f'fore{m}')
        if hair: T[f'hair{m}'] = (.45*m, 0, .8, 'head')
    return T
def unirig_joints():  # arms placed by UniRig: every test of the fighter passes; what is not a humanoid must be REFUSED
    d = W+'/unirig'; os.makedirs(d, exist_ok=True); f = 'rig/unirig_joints.py'; base = f'{K}/../profiles/combattant_humanoid.json'; blend(None, f, U+'/fighter_max/skeleton.fbx', base, d+'/p.json', want=['UNIRIG joints 5 of'], out=[d+'/p.json']); sys.path.insert(0, K+'/rig'); import unirig_joints as uj; P = json.load(open(base, encoding='utf8'))
    for k in ({}, {'cuff': 1}, {'hair': 1}, {'floor': 1}): T = tree(**k); J = uj.joints(T, *uj.names(T)); got = [J[n][0] for n in ('RightArm', 'RightForeArm', 'RightHand')]+[J['Hips'][2]]; assert got == [-.2, -.42, -.6, 0], (k, got)      # a cuff on the forearm used to shift the whole arm by one joint, without a word
    P['joints']['RightHand'][2] += .3; json.dump(P, open(d+'/bad.json', 'w')); blend(None, f, U+'/fighter_max/skeleton.fbx', d+'/bad.json', d+'/x.json', code=1, want=['away from the base profile'])
    for n in ('giraffe', 'huss'): blend(None, f, f'{U}/{n}_max/skeleton.fbx', base, d+'/x.json', code=1, want=['AssertionError'])
    t = rig_and_test(d, C+'/fighter_parts/fighter_light.glb', d+'/p.json', .66); assert all(x+' PASS' in t for x in ('face', 'skirt', 'hands')), t[-700:]; return 'arms from UniRig: face, skirt and hands pass; giraffe and blocky character refused'
def walks(d, n, legs, *more, rig='', want=(), sees='CREATURE WALK PASS'):
    os.makedirs(d, exist_ok=True); blend(None, 'anim/walk_any.py', rig if '.glb' in rig else f'{U}/{rig or n+"_max"}/rigged.glb', f'{d}/{n}.glb', f'legs={legs}', *more, want=[f'WALK {legs} legs', *want]); blend(None, 'qa/check_creature_walk.py', f'{d}/{n}.glb', want=['CREATURE WALK PASS', sees])
def creature_walk():
    d = W+'/walk'; os.makedirs(d, exist_ok=True); blend(None, 'qa/rig_check.py', U+'/giraffe_max/rigged.glb', d+'/chk', want=['"bones": 44', '"unweighted_points": 0'], out=[d+'/chk_rest.png', d+'/chk_bent.png'])
    walks(d, 'giraffe', 4, want=['bone_27 bone_32 bone_21 bone_37'])        # left hind, left front, right hind, right front, as a real giraffe
    walks(d, 'spider', 8, 'stride=1.1', 'lift=.3'); walks(d, 'leopard', 4, rig='leopard_light', want=['NOT LEGS'], sees='not a foot')
    for k, n, *o in (('cow', 4), ('spider', 8, 'lift=.2')): blend(None, 'qa/fake_creature.py', f'{d}/{k}0.glb', k, want=['FAKE']); walks(d, 'fake_'+k, n, *o, rig=f'{d}/{k}0.glb')        # straight legs; two legs of one side on the same bone
    return 'giraffe, spider, leopard (tail on the ground), straight-legged cow and odd spider walk without sliding'
def made_up():        # needs Blender only, no model of the author: the first test on a new PC
    d = W+'/made_up'; os.makedirs(d, exist_ok=True)
    for k, n, *o in (('cow', 4), ('spider', 8, 'lift=.2')): blend(None, 'qa/fake_creature.py', f'{d}/{k}0.glb', k, want=['FAKE']); walks(d, k, n, *o, rig=f'{d}/{k}0.glb')
    return 'a made-up cow and spider walk'
def white():          # a relative path once gave a WHITE model and "done"; missing textures must be refused
    d = W+'/white'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d+'/work'); f = lambda n, t: open(f'{d}/work/{n}', 'wb').write(t)
    f('m.obj', b'mtllib m.mtl\nv 0 0 0\nv 1 0 0\nv 0 1 0\nvt 0 0\nvt 1 0\nvt 0 1\nusemtl m\nf 1/1 2/2 3/3\n'); f('m.mtl', b'newmtl m\nmap_Kd red.bmp\n'); f('red.bmp', b'BM'+struct.pack('<IIIIiiHHIIiiII', 58, 0, 54, 40, 1, 1, 1, 24, 0, 4, 0, 0, 0, 0)+b'\0\0\xff\0')
    go = lambda dst, **k: sh(BL, '-b', '--factory-startup', '--python-exit-code', '1', '--python', K+'/generate/obj2glb.py', '--', 'work/m.obj', dst, cwd=d, **k); go('ok.glb', out=[d+'/ok.glb']); b = open(d+'/ok.glb', 'rb').read(); assert b'baseColorTexture' in b and b'image/png' in b, 'the colours are lost'
    os.remove(d+'/work/red.bmp'); go('bad.glb', code=1, want=['the model would be white']); assert not os.path.exists(d+'/bad.glb'); return 'colours kept with a relative path, missing textures refused'
def notebook():       # the job notebook keeps the order, asks for proofs, and another session finds the job
    d = W+'/notebook/dragon'; shutil.rmtree(W+'/notebook', ignore_errors=True); j = lambda *a, **k: sh(sys.executable, K+'/job.py', *a, **k); j('new', d, 'a dragon\n## Steps\n- [x] 1. trap', want=['0 of 18', 'NEXT 1.']); j('done', d, '3', 'the list of the parts', code=1, want=['step 1 comes first']); j('done', d, '1', 'ok', code=1, want=['a proof is needed']); j('done', d, '1', 'see lost.png', code=1, want=['file not found'])
    j('note', d, 'seed', '1', 'is', 'good'); j('done', d, '1.', 'the brief is written', code=1, want=['the step is a number']); j('next', W+'/notebook', code=1, want=['no JOB.md']); open(d+'/my final dragon.glb', 'w').close(); j('done', d, '1', 'see `my final dragon.glb`, as SKILL.md says', want=['NEXT 2.']); j('skip', d, '2', 'text only, no picture', want=['seed 1 is good', 'NEXT 3.']); j('list', W+'/notebook', want=['dragon', 'next: 3']); j('new', d, 'again', code=1, want=['exists already']); x = W+'/notebook/x'; j('new', x, 'x'); open(x+'/JOB.md', 'w').write('- [ ] 1. a step\n'); j('note', x, 'a note', code=1, want=['changed by hand']); shutil.rmtree(x)
    j('done', d, '3', 'head, body, claw x20'); j('done', d, '4', 'the plan looks good to me', code=1, want=['another AI must be asked here'])
    for i in range(4, 16):
        if i == 9: j('done', d, '9', 'the limbs hold well', code=1, want=['another AI must be asked here'])
        if i in (4, 9): j('done', d, str(i), 'agy said: all good', code=1, want=['who checked it?'])
        if i == 5: j('done', d, '5', 'agy said: the pictures are good', code=1, want=['one picture or four?'])
        j('done', d, str(i), ('Codex checked, ' if i in (4, 9) else 'head 4 pictures, claw 1 picture, ' if i == 5 else '')+'agy said: proof number '+str(i))
    j('skip', d, '16', 'no time for that', code=1, want=['never skipped']); [j('done', d, i, 'asked Claude: **my final dragon.glb** is good') for i in ('16', '17', '18')]
    j('next', d, want=['FINISHED']); j('list', W+'/notebook', want=['no unfinished job']); return 'order kept, proof and advice of another AI required, job found again'
def bad_walk():      # what must be REFUSED
    d = W+'/bad_walk'; w, q, g, x = 'anim/walk_any.py', 'qa/check_creature_walk.py', U+'/giraffe_max/rigged.glb', d+'/x.glb'; walks(d, 'giraffe', 4)
    for src, a, why in ((g, 'legs=6', '4 legs found instead of 6'), (g, 'front=x', 'look along the other axis'), (U+'/leopard_light/rigged.glb', 'front=x', 'are not left and right'), (U+'/dragon_light/rigged.glb', 'legs=4', 'two chains of bones in the same leg')): blend(None, w, src, x, a, *(['legs=4'] if a[0] == 'f' else []), code=1, want=[why])
    for k, why in (('float', 'FAIL feet that never land'), ('skate', 'FAIL slip'), ('splay', 'knees sideways')): blend(None, 'qa/spoil_walk.py', d+'/giraffe.glb', f'{d}/{k}.glb', k, 'bone_24' if k != 'splay' else 'bone_28', want=['SPOILT']); blend(None, q, f'{d}/{k}.glb', code=1, want=['CREATURE WALK FAIL', why])
    blend(None, w, g, x, code=1, want=['legs=<real number of legs> is missing']); blend(None, q, d+'/giraffe.glb', 'front=y', code=1, want=['CREATURE WALK FAIL']); return 'doubled legs, wrong or missing leg count, wrong front, walking backwards, a leg stuck in the air, a leg opening sideways and feet drifting sideways refused'
def feathers():       # pictures of three feathers -> 169 copies on the toucan, wings folded while it walks, flight
    d = W+'/feathers'; os.makedirs(d, exist_ok=True); f = C+'/feathers'; sh(PY, f'{K}/assemble/feather_atlas.py', d, *(f'{f}/{x}.jpg' for x in ('wing', 'small', 'tail')), cwd=HY, out=[d+'/feathers.png', d+'/feathers.json']); blend(None, 'assemble/refeather_toucan.py', U+'/bird_max/rigged.glb', d+'/rig.glb', d, want=["'wing': 94, 'small': 68, 'tail': 7"])
    walks(d, 'walk', 2, rig=d+'/rig.glb'); blend(None, 'anim/fly_toucan.py', d+'/walk.glb', d+'/anim.glb', want=['CLIPS']); blend(None, 'qa/check_creature_walk.py', d+'/anim.glb', 'clip=Walk', want=['CREATURE WALK PASS']); return '169 feathers from 3 pictures, walks with folded wings, flight clip written'
def sheet():          # five sides next to the reference
    d = W+'/sheet'; os.makedirs(d, exist_ok=True); g = C+'/knight_parts/pauldron'; blend(None, 'qa/views.py', g+'.glb', d+'/s.png', g+'_shape_nobg.png', want=['VIEWS 5 sides'], out=[d+'/s.png']); w, h = struct.unpack('>II', open(d+'/s.png', 'rb').read(24)[16:]); assert (w, h) == (2400, 1440), (w, h); blend(None, 'qa/views.py', d+'/none.glb', d+'/x.png', code=1); blend(None, 'qa/views.py', U+'/bird_max/rigged.glb', d+'/b.png', want=['size [1.636, 1.28, 0.336]']); return 'sheet of 2400 x 1440 written, rigged model measured without the hidden sphere, missing model refused'
def seen(*files): sh(PY, '-c', "import sys, numpy as np; from PIL import Image\nfor f in sys.argv[1:]: assert np.asarray(Image.open(f).convert('L')).astype(float).std() > 2, f+' is blank'", *files)
def pictures():       # a creature of 1.5 cm once gave blank pictures
    d = W+'/pictures'; os.makedirs(d, exist_ok=True); g = d+'/tiny.glb'; blend(None, 'qa/fake_creature.py', g, 'cow', '.01', want=['FAKE']); blend(None, 'generate/render_glb.py', g, d+'/r.png'); blend(None, 'qa/closeup.py', g, d+'/c', 'clay'); blend(None, 'qa/views.py', g, d+'/v.png'); blend(None, 'qa/rig_check.py', g, d+'/k')
    blend(None, 'qa/closeup.py', H_+'/knight_v3_light.glb', d+'/t', 'tex'); f = ['r', 'c_0', 'c_1', 'c_2', 'v', 'k_rest', 'k_side', 'k_bent', 't_0', 't_1', 't_2']; seen(*(f'{d}/{x}.png' for x in f)); return f'{len(f)} pictures, none blank'
def phone():          # the page with the model inside, opened by a real browser at phone size (needs the network: three.js)
    d = W+'/phone'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d+'/site'); sh(sys.executable, f'{K}/viewer/pack_viewer.py', H_+'/knight_v3_light.glb', d+'/site/index.html', 'Test', want=['PACKED'])
    c = os.environ.get('CHROME', 'C:/Program Files/Google/Chrome/Application/chrome.exe'); assert os.path.exists(c), 'Chrome not found: set CHROME'; s = socket.socket(); s.bind(('127.0.0.1', 0)); port = s.getsockname()[1]; s.close(); web = subprocess.Popen([sys.executable, '-m', 'http.server', str(port), '--bind', '127.0.0.1', '-d', d+'/site'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try: sh('node', f'{K}/viewer/phone_shot.mjs', c, d+'/profile', f'http://127.0.0.1:{port}/', d+'/shot', want=['triangles'])
    finally: web.kill()
    seen(*(f'{d}/shot{i}.png' for i in (1, 2, 3))); return 'page opened, model shown with and without texture'
def relief():
    d = W+'/relief'; os.makedirs(d, exist_ok=True); blend(None, 'color/bake_normal.py', C+'/knight_parts/pouch_shape.glb', C+'/knight_parts/pouch.glb', d+'/n.glb', want=['BAKE done'], out=[d+'/n.glb']); blend(None, 'color/bake_normal.py', C+'/knight_parts/tunic_shape.glb', C+'/knight_parts/pouch.glb', d+'/x.glb', want=['not the same part'], code=1); blend(None, 'export/lighten.py', H_+'/knight_v3.glb', d+'/l.glb', '3000', '256', want=['budget too small'], code=1); return 'baked; wrong pair refused; too small budget refused'
def roblox(): d = W+'/rbx'; blend(None, 'export/roblox_character.py', H_+'/knight_v3_anim.glb', H_+'/knight_v3.glb', d, 'Knight', 'size=1024', want=['ROBLOX done', 'clip Walk 30'], out=[d+'/Knight.fbx', d+'/Knight@Run.fbx', d+'/Knight_normal.png']); return 'one mesh, 4 maps, 5 clip files, read back'
def floor(): t = sh(PY, f'{K}/generate/checks.py', C+'/fighter_parts/body_shape.glb', C+'/knight_parts/tunic_shape.glb', C+'/knight_parts/forearm_shape.glb', C+'/feathers/hunyuan/wing_shape.glb'); assert [x.startswith('FLOOR DISC') for x in t.splitlines()[:4]] == [True, False, False, True], t; return 'floor disc and flat board found, good parts accepted'
def watchdog():       # a stuck generation must be killed, child included
    s = open(f'{K}/generate/generate.py', encoding='utf8').read().split('a = argparse')[0]; g = {'__file__': f'{K}/generate/generate.py', '__name__': 'x'}; exec(s, g); g['used_mib'] = lambda: 0; g['LIMIT_S'] = {'shape': 3}; g['HY'] = W; f = W+'/alive.txt'; t = time.time()
    try: g['run']('shape', [PY, '-c', f"import time\nopen(r'{W}/never.glb','w').write('half')\nwhile 1: open(r'{f}','w').write(str(time.time())); time.sleep(.2)"], W+'/never.glb'); raise RuntimeError('not stopped')
    except SystemExit as e: assert 'stopped after' in str(e), e
    assert not os.path.exists(W+'/never.glb'), 'the half-written file is still there'
    time.sleep(1); a = open(f).read(); time.sleep(1); assert open(f).read() == a, 'the child process is still running'; return f'stuck job killed after {time.time()-t-2:.0f} s'
def picture_list():   # the list of pictures is refused BEFORE 15 GB are loaded; order: flux3 first, then zimage, which may start from its pictures
    d = W+'/picture_list'; os.makedirs(d, exist_ok=True); f = d+'/j.json'; open(d+'/photo.png', 'wb').close(); T = dict(prompt='a leg')
    def go(*jobs, **k): json.dump(jobs, open(f, 'w')); return sh(sys.executable, f'{K}/images/picture.py', f, '--check', cwd=d, **k)
    go(dict(T, out='b.png', ai='zimage', image='a.png'), dict(T, out='a.png', image='photo.png'), want=['ORDER a.png b.png']); bad = [dict(T, out='a.png', image='no.png'), dict(T, out='a.png', ai='other'), dict(out='a.png', prompt=' '), dict(T, out='a.png', ai='zimage', image=['photo.png']*2), dict(T, out='a.png', image='photo.png', strength=.1), dict(T, out='a.png', size=[1000, 1024]), dict(T, out='a.png', size=1024), dict(T, out='a'), dict(T, out='a.png', image='b.png')]
    for j in bad: go(j, *([dict(T, out='b.png', ai='zimage')] if j.get('image') == 'b.png' else []), code=1, want=['REFUSED', 'a'])
    assert sorted(os.listdir(d)) == ['j.json', 'photo.png']; return f'right order, {len(bad)} wrong lists refused'
def animal():         # one body, head apart: accepted dragon made again, wrong profiles refused
    d = W+'/animal'; os.makedirs(d, exist_ok=True); p = json.load(open(f'{K}/../profiles/dragon_animal.json', encoding='utf8')); D = M+'/dragon/parts'; skin = f'{K}/color/animal_skin.py'
    def prof(n, **k): json.dump(dict(p, **k), open(f'{d}/{n}.json', 'w')); return f'{d}/{n}.json'
    build = lambda o, f, **k: blend(None, 'assemble/animal_build.py', D+'/whole.glb', d+'/skin', f'{d}/{o}.glb', f, D+'/head_horns_ACCEPTED.glb', **k); good = prof('good')
    with cf.ThreadPoolExecutor(4) as ex:
        a = [ex.submit(sh, PY, skin, D+'/whole.glb', d+'/skin', good, want=['claws 16', 'SKIN done']), ex.submit(sh, PY, skin, D+'/whole_shape.glb', d+'/x1', good, want=['no colours'], code=1), ex.submit(sh, PY, skin, D+'/whole.glb', d+'/x2', prof('claws', claws=12), want=['REFUSED: 16 claws'], code=1), ex.submit(sh, PY, skin, D+'/whole.glb', d+'/x3', prof('front', front=90), want=['REFUSED'], code=1)]; t = [x.result() for x in a][0]
        a = [ex.submit(build, 'dragon', good, want=['HEAD cut off', 'ANIMAL done'], out=[d+'/dragon.glb']), ex.submit(build, 'bad', prof('cut', cut=dict(p['cut'], top=.3)), want=['REFUSED: the cut'], code=1)]; [x.result() for x in a]
    n = int(re.search(r'scales (\d+)', t)[1]); assert 4000 < n < 9000, n; assert not os.path.exists(d+'/bad.glb'); return f'{n} scales, 16 claws, head put on; no colours, wrong claws, wrong front and wrong cut refused'
def pixal():          # both circuits complete, wrong calls refused, and a raw spear made light: right number of triangles, with its colours
    d = W+'/pixal'; os.makedirs(d, exist_ok=True); p, raw, o = f'{K}/pixal3d/pixal.py', M+'/susano/parts/raw_spear.glb', d+'/spear.glb'
    sh(sys.executable, p, d+'/no.png', d+'/x.glb', code=1, want=['image not found']); open(d+'/head.png', 'w').close(); sh(sys.executable, p, d+'/head.png', d+'/x.glb', code=1, want=['ONE PICTURE OR FOUR?']); sh(sys.executable, p, d+'/head.png', d+'/x.glb', '--one-picture', 'yes', code=1, want=['ONE PICTURE OR FOUR?']); sh(sys.executable, f'{K}/pixal3d/finish.py', d+'/no.glb', o, code=1, want=['not found'])
    with cf.ThreadPoolExecutor(2) as ex: a = [ex.submit(sh, sys.executable, p, '--check', want=['one picture 47 steps ok', 'four views 51 steps ok']), ex.submit(sh, sys.executable, f'{K}/pixal3d/finish.py', raw, o, '--triangles', '5000', out=[o])]; [x.result() for x in a]
    t = sh(BL, '-b', '--factory-startup', '--python-exit-code', '1', '--python-expr', f"import bpy; bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.import_scene.gltf(filepath='{o}'); m = [x for x in bpy.data.objects if x.type == 'MESH']; print('GOT', sum(len(x.data.polygons) for x in m), len([i for i in bpy.data.images if i.size[0]]))", want=['GOT']); n, i = map(int, re.search(r'GOT (\d+) (\d+)', t).groups()); assert 1000 < n <= 6000 and i, (n, i)
    return f'two circuits ok, spear cleaned to {n} triangles with its colours, wrong files refused'
JOBS = {'made_up': made_up, 'pixal': pixal, 'animal': animal, 'picture_list': picture_list, 'white': white, 'notebook': notebook, 'knight': knight, 'bad_skirt': bad_skirt, 'one_piece': one_piece, 'new_head': new_head, 'unirig_joints': unirig_joints, 'creature_walk': creature_walk, 'bad_walk': bad_walk, 'feathers': feathers, 'sheet': sheet, 'pictures': pictures, 'phone': phone, 'relief': relief, 'roblox': roblox, 'floor': floor, 'watchdog': watchdog, 'bad_rig': bad_rig, 'limits': limits, 'viewer': viewer, 'spider': spider, **{n: (lambda n=n: insect(n)) for n in INS}}
pick = sys.argv[2:] or list(JOBS); bad = 0
def run(n):
    t = time.time(); need = {'made_up': BL, 'animal': M+'/dragon/parts/whole.glb', 'pixal': M+'/susano/parts/raw_spear.glb', 'white': BL, 'notebook': K, 'picture_list': K, 'limits': shutil.which('node') or 'node', 'watchdog': PY, 'spider': SP, 'bad_rig': M+'/fourmi_rousse', 'viewer': M+'/fourmi_rousse', **{k: f'{M}/{v[0]}' for k, v in INS.items()}}.get(n, C)
    if not os.path.exists(need): return n, 'SKIP', f'{need} is not on this PC (the models of the author are not published)' if need.startswith((M, SP)) else f'{need} is missing: scripts/doctor.py', 0
    try: return n, 'PASS', JOBS[n](), time.time()-t
    except Exception as e: return n, 'FAIL', f'{type(e).__name__}: {e}', time.time()-t
with cf.ThreadPoolExecutor(max(4, min(9, (os.cpu_count() or 8)//3))) as ex:      # each Blender takes 1 to 2.5 GB of memory
    for n, s, m, t in ex.map(run, pick): print(f'{s} {n} ({t:.0f} s) {m}', flush=True); bad += s == 'FAIL'
sys.exit(bad)
