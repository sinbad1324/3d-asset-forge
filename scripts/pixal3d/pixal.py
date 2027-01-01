"""One picture, or four views, -> textured GLB with Pixal3D, without any window. Read references/pixal3d.md first.
pixal.py front.png out.glb --views left.png back.png right.png | --one-picture "WHY one is enough" [--seed N] [--shape-only] [--fine] [--voxels N] [--faces N] [--texture N]
pixal.py --check      builds both circuits without the card and says what is missing.
Runs the official circuits of ComfyUI on a private server (127.0.0.1:8199), started and stopped here. Raw result: then finish.py."""
import argparse, json, os, shutil, subprocess, sys, time, urllib.request as U
D = os.path.abspath(os.environ.get('PIXAL3D_DIR', os.path.expanduser('~/Documents/pixal3d'))); C = os.path.join(D, 'ComfyUI'); URL = 'http://127.0.0.1:8199'
p = argparse.ArgumentParser(); p.add_argument('image', nargs='?'); p.add_argument('out', nargs='?'); p.add_argument('--check', action='store_true'); p.add_argument('--views', nargs=3, metavar=('LEFT', 'BACK', 'RIGHT'), help='three more pictures: camera on the left of the object (it looks to the left of the picture), behind, on its right; same object, same height as the front'); p.add_argument('--one-picture', metavar='WHY', help='why one picture is enough for THIS part: a claw, a weapon... never a head, a body or a statue'); p.add_argument('--seed', type=int); p.add_argument('--faces', type=int); p.add_argument('--texture', type=int); p.add_argument('--shape-only', action='store_true'); p.add_argument('--fine', action='store_true', help='50 steps, 8K texture: 2 to 4 times longer, for a part rich in small relief'); p.add_argument('--voxels', type=int); a = p.parse_args()
for f in [a.image]*(not a.check)+(a.views or []):
    if not os.path.isfile(f or ''): sys.exit(f'image not found: {f}')
# The choice is never silent: the author had to ask for it twice (dragon head, 2027-01-01: one picture by habit, back of the head invented, black hole at the neck)
if a.views and a.one_picture: sys.exit('--views or --one-picture, not both')
if not a.check and not a.views and len((a.one_picture or '').split()) < 3: sys.exit('ONE PICTURE OR FOUR? Head, body, statue, anything seen from the side or behind, anything whose join with another part stays visible (neck, torso, tail): four, --views left.png back.png right.png. Claw, hand, weapon, small part: --one-picture "why one is enough", in three words or more. Table: references/pixal3d.md')
if not os.path.exists(os.path.join(D, 'models.ok')): sys.exit(f'Pixal3D is not installed in {D}: bash install.sh, next to this file (ask the user first)')
if not a.check:
    if not a.out: p.error('a picture and a .glb to write are needed')
    used = int(subprocess.run(['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits'], capture_output=True, text=True, check=True).stdout.split()[0])
    if used > 4000: sys.exit(f'the card already uses {used} MiB: wait for the other model to finish')
def get(path, data=None): return json.loads(U.urlopen(U.Request(URL+path, json.dumps(data).encode() if data is not None else None, {'Content-Type': 'application/json'}), timeout=30).read())
def fields(spec, val):      # (name, value) of every box of a node, nested options included; val = iterator on the saved values
    for name, s in spec:
        t, o = s[0], (s[1] if len(s) > 1 else {})
        if isinstance(t, list) or t in ('INT', 'FLOAT', 'STRING', 'BOOLEAN', 'COMBO', 'COLOR'):
            yield name, next(val)
            if o.get('control_after_generate'): next(val)
        elif t.startswith('COMFY_DYNAMICCOMBO'):
            v = next(val); yield name, v; sub = next(x for x in o['options'] if x['key'] == v)['inputs']
            yield from ((f'{name}.{n}', w) for n, w in fields([*sub.get('required', {}).items(), *sub.get('optional', {}).items()], val))
def graph(info):
    w = json.load(open(os.path.join(D, 'wf_mv.json' if a.views else 'wf.json'), encoding='utf8')); N = {n['id']: n for n in w['nodes']}; L = {l[0]: (l[1], l[2]) for l in w['links']}; g = {}
    N[319]['widgets_values'][0] = 'pixal3d_multiview_bf16.safetensors' if a.views else 'pixal3d_bf16.safetensors'
    if a.views:      # the official circuit cuts one wide sheet in four: here four files; each one is then cropped to the object, so all have the same height
        for k, n in ((338, 0), (341, 1), (342, 2), (345, 3)): N[k] = {'id': k, 'type': 'LoadImage', 'inputs': [], 'widgets_values': [f'in{n}.png', 'image']}
    else: N[122]['widgets_values'][0] = 'in.png'
    if a.fine:
        for k in (3, 18, 23, 12): N[k]['widgets_values'][2] = 50      # steps
        N[241]['widgets_values'][0] = 1536; N[186]['widgets_values'][0] = 1500000; N[288]['widgets_values'][0] = 8192; N[224]['widgets_values'][0] = 4096; N[233]['widgets_values'][0] = 2048
    if a.voxels: N[94]['widgets_values'][0] = a.voxels
    if a.seed is not None:
        for k in (3, 18, 23, 12): N[k]['widgets_values'][0] = a.seed
    if a.faces: N[186]['widgets_values'][0] = a.faces
    if a.texture: N[288]['widgets_values'][0] = a.texture
    def src(link):
        n, s = L[link]
        if N[n]['type'] == 'SaveImageAdvanced': return src(next(x['link'] for x in N[n]['inputs'] if x['name'] == 'images'))      # only keeps a copy of the picture
        if N[n]['type'] != 'ComfySwitchNode': return add(n) or [str(n), s]
        i = {x['name']: x.get('link') for x in N[n]['inputs']}; on = N[n]['widgets_values'][0] if n == 248 else False      # 248 = remove the background; the others choose TRELLIS.2, never wanted here
        return src(i['on_true' if on else 'on_false'])
    def add(n):
        if str(n) in g: return
        t = N[n]['type']; g[str(n)] = q = {'class_type': t, 'inputs': {}}; i = info[t]['input']; v = N[n].get('widgets_values') or []
        q['inputs'].update(fields([*i.get('required', {}).items(), *i.get('optional', {}).items()], iter(v)) if v else {})
        for x in N[n].get('inputs', []):
            if x.get('link') is not None: q['inputs'][x['name']] = src(x['link'])
    m = 238 if a.shape_only else 260; add(m); g['save'] = {'class_type': 'SaveGLB', 'inputs': {'mesh': [str(m), 0], 'filename_prefix': 'px/out'}}; return g
try: U.urlopen(URL, timeout=2); sys.exit('another Pixal3D is already running (port 8199): wait for it')
except OSError: pass
os.makedirs(os.path.join(C, 'input'), exist_ok=True); a.check or [shutil.copyfile(f, os.path.join(C, 'input', n)) for f, n in ([(a.image, 'in.png')] if not a.views else zip([a.image]+a.views, ('in0.png', 'in1.png', 'in2.png', 'in3.png')))]; od = os.path.join(C, 'output', 'px'); shutil.rmtree(od, ignore_errors=True); t0 = time.time()
def alive():      # <out>.log is there while it works, and only then: the sign that "Mes agents" and other sessions read
    if not a.check: open(a.out+'.log', 'w').write(f'PIXAL3D working, {time.time()-t0:.0f} s')
alive(); log = open(os.path.join(D, 'server.log'), 'w', encoding='utf8'); s = subprocess.Popen([os.path.join(D, '.venv', 'Scripts', 'python.exe'), 'main.py', '--listen', '127.0.0.1', '--port', '8199', '--disable-auto-launch', '--disable-all-custom-nodes', '--offline', *(['--cpu'] if a.check else [])], cwd=C, stdout=log, stderr=log)
try:
    while True:
        if s.poll() is not None or time.time()-t0 > 180: sys.exit('the server did not start, see server.log')
        try: info = get('/object_info'); break
        except OSError: time.sleep(1)
    alive()
    if a.check:
        for a.views in (None, ['l', 'b', 'r']):
            g = graph(info); miss = [f'{n["class_type"]}.{k}' for n in g.values() for k in info[n['class_type']]['input'].get('required', {}) if k not in n['inputs']]; assert not miss, f'inputs without a value: {miss}'
            miss = [v for n in g.values() for v in n['inputs'].values() if isinstance(v, str) and v.endswith('.safetensors') and not any(v in f for _, _, f in os.walk(os.path.join(C, 'models')))]; print('CHECK', 'four views' if a.views else 'one picture', len(g), 'steps', 'ok' if not miss else f'MISSING {miss}')
        sys.exit()
    try: i = get('/prompt', {'prompt': graph(info)})['prompt_id']
    except U.HTTPError as e: sys.exit('refused: '+e.read().decode()[:1500])
    while True:
        h = get('/history/'+i).get(i)
        if h: break
        if s.poll() is not None or time.time()-t0 > 3600: sys.exit('stopped before the end, see server.log')
        alive(); time.sleep(2)
    if h['status']['status_str'] != 'success': sys.exit('failed: '+json.dumps([m for m in h['status']['messages'] if m[0] == 'execution_error'])[:1500])
    f = [os.path.join(od, x) for x in os.listdir(od) if x.endswith('.glb')]; assert len(f) == 1, f; shutil.move(f[0], a.out); print('PIXAL3D %s %.0f s, %.1f MB' % (a.out, time.time()-t0, os.path.getsize(a.out)/1e6))
finally:      # the python.exe of a venv is a launcher: its child must go too, or the card stays full
    subprocess.run(['taskkill', '/PID', str(s.pid), '/T', '/F'], capture_output=True); s.wait(30)
    if not a.check: os.remove(a.out+'.log')
