"""Raw GLB of pixal.py -> part ready to assemble: scraps and facets off, upright, hidden faces off, light, fine relief baked back.
finish.py raw.glb out.glb [--triangles 40000] [--lean DEG] [--pedestal]      about 1 min 30, no graphic card
--lean: degrees the object leans towards the viewer. One picture seen from above: usually 5 to 20; four views: 0. Look at it from the side, or let the line SOLE help.
--pedestal: only for a pedestal, a plate: its widest ring is its sole, what hangs under it is cut. Never for a body, its sleeves are wider than its feet."""
import argparse, os, shutil, subprocess, sys, tempfile
H = os.path.dirname(os.path.abspath(__file__)); BL = os.environ.get('BLENDER', 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe'); PY = os.path.join(os.environ.get('PIXAL3D_DIR', os.path.expanduser('~/Documents/pixal3d')), '.venv/Scripts/python.exe')
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument('raw'); p.add_argument('out'); p.add_argument('--triangles', type=int, default=40000); p.add_argument('--lean', type=float, default=0); p.add_argument('--pedestal', action='store_true'); a = p.parse_args()
if not os.path.isfile(a.raw): sys.exit(f'not found: {a.raw}')
W = tempfile.mkdtemp()
def run(want, *c):
    r = subprocess.run([str(x) for x in c], capture_output=True, text=True, encoding='utf8', errors='replace'); t = r.stdout+r.stderr; print('\n'.join(l for l in t.splitlines() if l.startswith(want)), flush=True)
    if r.returncode: sys.exit('FAILED\n'+t[-1500:])
bl = lambda f: (BL, '-b', '--factory-startup', '--python-exit-code', '1', '--python', f, '--')
try:
    run(('UNFACET', 'SCRAPS'), PY, H+'/clean.py', a.raw, W+'/clean.glb')
    run(('SOLE', 'HIDDEN', 'LOW'), *bl(H+'/light.py'), W+'/clean.glb', W+'/low.glb', W+'/high.glb', a.triangles, a.lean, int(a.pedestal))
    run(('BAKE',), *bl(H+'/../color/bake_normal.py'), W+'/high.glb', W+'/low.glb', W+'/n.glb', 'size=4096'); shutil.move(W+'/n.glb', a.out); print(f'FINISHED {a.out}, {os.path.getsize(a.out)/1e6:.1f} MB')
finally: shutil.rmtree(W, ignore_errors=True)
