"""Runs every rig, colour, QA, viewer and export script on COPIES of already made models, and prints PASS or FAIL.
python scripts/smoke_test.py <work_dir> [name ...]      about 1 min, no GPU. Inputs: ~/Documents/3d_models and ~/Documents/spider_3d."""
import concurrent.futures as cf, json, os, re, shutil, subprocess, sys, time
H = os.path.expanduser('~').replace('\\', '/'); K = os.path.dirname(os.path.abspath(__file__)).replace('\\', '/'); W = os.path.abspath(sys.argv[1]).replace('\\', '/'); os.makedirs(W, exist_ok=True)
BL = os.environ.get('BLENDER', 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'); PY = f'{H}/Documents/hunyuan3d/.venv/Scripts/python.exe'; BASH = 'C:/Program Files/Git/bin/bash.exe'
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
    t = sh(BASH, f'{K}/rig/run_p3_rig.sh', d, src, 'rig/p.json', 'rig/out', env={'PYVENV': PY, 'BLENDER': BL}, want=['RIGID pieces'], out=[d+'/rig/out.glb']); got = int(t.split('RIGID pieces')[1].split()[0]); assert got == pieces, f'{got} pieces instead of {pieces}'
    q = blend(None, 'qa/qa_gate.py', d+'/rig/out.glb', f'{K}/../profiles/{spec}.json', d+'/qa', code=None, out=[d+'/qa/out_qa_report.json']); rep = json.load(open(d+'/qa/out_qa_report.json'))
    assert rep['pass'], rep['errors'][:3]; return f'{got} pieces, QA gate passes'
def viewer():
    d = f'{W}/viewer'; b = d+'/_viewer_build'; os.makedirs(d, exist_ok=True)
    if not os.path.isdir(b+'/node_modules'): shutil.copytree(f'{M}/fourmi_rousse/_viewer_build', b, dirs_exist_ok=True)
    sh(sys.executable, f'{K}/viewer/build_viewer.py', f'{M}/fourmi_rousse/rig/fourmi_p3.glb', f'{K}/../profiles/fourmi_rousse_spec.json', d+'/ant.html', out=[d+'/ant.html']); return f"{os.path.getsize(d+'/ant.html')//1000} kB"
def limits(): sh('node', f'{K}/viewer/test_limits.mjs', want=['ALL LIMIT TESTS PASSED']); return '0 degree overshoot'
def spider():
    d = f'{W}/spider'; os.makedirs(d, exist_ok=True); g = d+'/s.glb'; b = d+'/s.blend'; blend(None, 'rig/rig_spider.py', f'{SP}/spider_final.glb', g, out=[g, b])
    t = blend(b, 'qa/check_feet.py', want=['FOOT']); blend(b, 'qa/dump_rig.py', d+'/d.npz', out=[d+'/d.npz']); sh(PY, f'{K}/qa/plot_rig.py', d+'/d.npz', d+'/plot.png', out=[d+'/plot.png'])
    blend(b, 'anim/render_anim.py', d+'/walk', 'walk', '1', '9', out=[d+'/walk_009.png']); blend(b, 'color/retouch_dump.py', d+'/tex', want=['IMG base', 'IMG mr']); sh(PY, f'{K}/color/retouch_recolor.py', d+'/tex', out=[d+'/tex/base_new.png'])
    c = d+'/c.glb'; blend(b, 'color/retouch_apply.py', d+'/tex', c, want=['EXPORTED'], out=[c]); sh(sys.executable, f'{K}/viewer/embed_glb.py', c, d+'/game.html', out=[d+'/game.html'])
    blend(d+'/c.blend', 'export/roblox_export.py', d+'/roblox', 'Spider', want=['EXPORTED', 'TRIS'], out=[d+'/roblox/Spider.fbx', d+'/roblox/Spider_color.png']); return f"{t.count('FOOT')} feet, recoloured, Roblox files written"
def bad_rig():   # the gate must REFUSE the old soft-skinned ant
    d = f'{W}/bad'; t = blend(None, 'qa/qa_gate.py', f'{M}/fourmi_rousse/rig/fourmi_rousse_rigged.glb', f'{K}/../profiles/fourmi_rousse_spec.json', d, code=1, want=['edge stretch']); return 'old stretched ant refused, as it should be'
C = f'{M}/compare'; H_ = C+'/humanoid'; CLIPS = [f'{n}={C}/knight_anim/{n.lower()}'+(':loop' if n in ('Walk', 'Run') else '') for n in ('Walk', 'Run', 'Sword', 'Crouch', 'Cheer')]
def rig_and_test(d, model, prof, chin=True):
    os.makedirs(d, exist_ok=True); blend(None, 'rig/rig_humanoid.py', model, prof, d+'/a.glb', *CLIPS, want=['5 clips'], out=[d+'/a.glb']); return blend(None, 'qa/stretch_test.py', d+'/a.glb', d+'/t', *(['chin=0.70'] if chin else []), want=['worst per part'])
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
    blend(None, 'assemble/split_coat.py', d+'/full.glb', d+'/split.glb', 'color=.45,.09,.09', 'top=-.10', 'arms=.2', want=['COAT parts', 'Arm_L'], out=[d+'/split.glb']); blend(None, 'export/lighten.py', d+'/split.glb', d+'/l.glb', '50000', '512', want=['LIGHT']); t = rig_and_test(d, d+'/l.glb', f'{K}/../profiles/combattant_humanoid.json')
    assert all(x+' PASS' in t for x in ('face', 'skirt', 'hands')), t[-700:]; p = sum(k*float(re.search(n+r' ([\d.]+)% in', t).group(1)) for n, k in (('Coat', .37), ('Legs', .33), ('Arm_L', .15), ('Arm_R', .15))); assert p < 12, f'body {p}%'; return f'second character: head attached, coat and arms split, 5 clips, face, skirt and hands pass, body {p:.1f} %'      # weighted by the faces of each part
def relief():
    d = W+'/relief'; os.makedirs(d, exist_ok=True); blend(None, 'color/bake_normal.py', C+'/knight_parts/pouch_shape.glb', C+'/knight_parts/pouch.glb', d+'/n.glb', want=['BAKE done'], out=[d+'/n.glb']); blend(None, 'color/bake_normal.py', C+'/knight_parts/tunic_shape.glb', C+'/knight_parts/pouch.glb', d+'/x.glb', want=['not the same part'], code=1); blend(None, 'export/lighten.py', H_+'/knight_v3.glb', d+'/l.glb', '3000', '256', want=['budget too small'], code=1); return 'baked; wrong pair refused; too small budget refused'
def roblox(): d = W+'/rbx'; blend(None, 'export/roblox_character.py', H_+'/knight_v3_anim.glb', H_+'/knight_v3.glb', d, 'Knight', 'size=1024', want=['ROBLOX done', 'clip Walk 30'], out=[d+'/Knight.fbx', d+'/Knight@Run.fbx', d+'/Knight_normal.png']); return 'one mesh, 4 maps, 5 clip files, read back'
def floor(): t = sh(PY, f'{K}/generate/checks.py', C+'/fighter_parts/body_shape.glb', C+'/knight_parts/tunic_shape.glb', C+'/knight_parts/forearm_shape.glb'); assert t.count('FLOOR DISC') == 1 and t.startswith('FLOOR DISC'), t; return 'floor disc found, good parts accepted'
def watchdog():       # a stuck generation must be killed, child included
    s = open(f'{K}/generate/generate.py', encoding='utf8').read().split('a = argparse')[0]; g = {'__file__': f'{K}/generate/generate.py', '__name__': 'x'}; exec(s, g); g['used_mib'] = lambda: 0; g['LIMIT_S'] = {'shape': 3}; g['HY'] = W; f = W+'/alive.txt'; t = time.time()
    try: g['run']('shape', [PY, '-c', f"import time\nwhile 1: open(r'{f}','w').write(str(time.time())); time.sleep(.2)"], W+'/never.glb'); raise RuntimeError('not stopped')
    except SystemExit as e: assert 'stopped after' in str(e), e
    time.sleep(1); a = open(f).read(); time.sleep(1); assert open(f).read() == a, 'the child process is still running'; return f'stuck job killed after {time.time()-t-2:.0f} s'
JOBS = {'knight': knight, 'bad_skirt': bad_skirt, 'one_piece': one_piece, 'new_head': new_head, 'relief': relief, 'roblox': roblox, 'floor': floor, 'watchdog': watchdog, 'bad_rig': bad_rig, 'limits': limits, 'viewer': viewer, 'spider': spider, **{n: (lambda n=n: insect(n)) for n in INS}}
pick = sys.argv[2:] or list(JOBS); bad = 0
def run(n):
    t = time.time()
    try: return n, 'PASS', JOBS[n](), time.time()-t
    except Exception as e: return n, 'FAIL', f'{type(e).__name__}: {e}', time.time()-t
with cf.ThreadPoolExecutor(4) as ex:
    for n, s, m, t in ex.map(run, pick): print(f'{s} {n} ({t:.0f} s) {m}', flush=True); bad += s == 'FAIL'
sys.exit(bad)
