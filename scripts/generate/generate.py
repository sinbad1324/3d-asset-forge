"""One image -> one textured part, Hunyuan3D 2.1 at the max settings that fit 16 GB.

python generate.py <image> <out_dir> <name> [--seed N] [--shape-only]
Writes <name>_shape.glb (full detail, clay), <name>_shape_nobg.png, <name>.glb (textured, 40k faces).
Existing outputs are kept, so a re-run resumes. To retry a part with another seed, use another name.
"""
import argparse, os, subprocess, sys, time

HERE = os.path.dirname(os.path.abspath(__file__))
HY = os.path.abspath(os.environ.get('HUNYUAN_DIR', os.path.expanduser('~/Documents/hunyuan3d')))
PY = os.path.join(HY, '.venv', 'Scripts', 'python.exe')
MAX_USED_MIB = 4000      # more than this in use = another model is probably loaded
LIMIT_S = {'shape': 1500, 'texture': 1500}  # normal: 470-650 s and 200-440 s; beyond = VRAM spilling into RAM


def used_mib():
    r = subprocess.run(['nvidia-smi', '--query-gpu=memory.used', '--format=csv,noheader,nounits'],
                       capture_output=True, text=True, check=True)
    return int(r.stdout.split()[0])


def run(label, cmd, out):
    if os.path.exists(out):
        print(f'{label}: kept existing {out}', flush=True)
        return
    used = used_mib()
    if used > MAX_USED_MIB:
        sys.exit(f'{label}: GPU already uses {used} MiB. Wait for the other model (Kimodo, Hunyuan3D) to finish.')
    log, t, peak = out + '.log', time.time(), 0
    with open(log, 'w', encoding='utf-8') as f:
        p = subprocess.Popen(cmd, cwd=HY, stdout=f, stderr=subprocess.STDOUT, env=dict(os.environ, PYTHONIOENCODING='utf-8', HUNYUAN_DIR=HY))
        try:
            while p.poll() is None:
                peak = max(peak, used_mib())
                if time.time() - t > LIMIT_S[label]:
                    sys.exit(f'{label}: stopped after {LIMIT_S[label]} s, peak {peak} MiB. See {log}')
                time.sleep(2)
        finally:      # time limit, Ctrl+C, error here: nothing may stay on the card, and a half-written file would be "kept" next time
            if p.poll() is None:      # the venv python.exe is a launcher: kill its child too
                subprocess.run(['taskkill', '/PID', str(p.pid), '/T', '/F'], capture_output=True); p.wait()
            if p.returncode and os.path.exists(out):
                os.remove(out)
    if p.returncode or not os.path.exists(out):
        sys.exit(f'{label}: failed (code {p.returncode}). See {log}')
    print(f'{label}: {out} in {time.time() - t:.0f} s, peak {peak} MiB', flush=True)


a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument('image'); a.add_argument('out_dir'); a.add_argument('name')
a.add_argument('--seed', type=int, default=1234); a.add_argument('--shape-only', action='store_true'); a.add_argument('--round-base', action='store_true', help='the object itself is a pedestal, a plate, a coin: do not refuse a disc')
a = a.parse_args()
image, d = os.path.abspath(a.image), os.path.abspath(a.out_dir)
if not os.path.isfile(image):
    sys.exit(f'image not found: {image}')
os.makedirs(d, exist_ok=True)
shape, final = os.path.join(d, a.name + '_shape.glb'), os.path.join(d, a.name + '.glb')
run('shape', [PY, os.path.join(HERE, 'shape_max.py'), image, shape, str(a.seed), *(['round-base'] if a.round_base else [])], shape)
if not a.shape_only:
    run('texture', [PY, os.path.join(HERE, 'run_paint.py'), shape, shape[:-4] + '_nobg.png', final, '6', '512'], final)
