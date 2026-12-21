"""Image -> textured 3D model (GLB) with local Hunyuan3D 2.1, plus Blender render and HTML viewer.

Usage: .venv/Scripts/python.exe gen3d.py <image> <out_dir> [name] [--no-texture] [--fast]
Shape and texture run in separate processes so each gets the whole 16 GB GPU.
"""
import base64, os, subprocess, sys, time

ROOT = os.path.dirname(os.path.abspath(__file__))
PY = os.path.join(ROOT, '.venv', 'Scripts', 'python.exe')
BLENDER = os.environ.get('BLENDER', r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe')

args = [a for a in sys.argv[1:] if not a.startswith('--')]
flags = {a for a in sys.argv[1:] if a.startswith('--')}
if len(args) < 2:
    sys.exit(__doc__)
image, out_dir = os.path.abspath(args[0]), os.path.abspath(args[1])
name = args[2] if len(args) > 2 else os.path.splitext(os.path.basename(image))[0]
os.makedirs(out_dir, exist_ok=True)
env = dict(os.environ, PYTHONIOENCODING='utf-8')


def run(cmd):
    print('>>', ' '.join(os.path.basename(c) for c in cmd[:3]), flush=True)
    subprocess.run(cmd, check=True, cwd=ROOT, env=env)


t = time.time()
shape = os.path.join(out_dir, f'{name}_shape.glb')
run([PY, 'run_shape.py', image, shape] + (['--fast'] if '--fast' in flags else []))
final = shape
if '--no-texture' not in flags:
    final = os.path.join(out_dir, f'{name}.glb')
    run([PY, 'run_paint.py', shape, shape.rsplit('.', 1)[0] + '_nobg.png', final, '6', '512'])

render = final.rsplit('.', 1)[0] + '_render.png'
run([BLENDER, '-b', '--factory-startup', '--python', os.path.join(ROOT, 'render_glb.py'), '--', final, render])

viewer = final.rsplit('.', 1)[0] + '_viewer.html'
b64 = base64.b64encode(open(final, 'rb').read()).decode()
open(viewer, 'w', encoding='utf-8').write(f'''<!DOCTYPE html><html lang="fr"><head><meta charset="utf-8"><title>{name} 3D</title>
<script type="module" src="https://ajax.googleapis.com/ajax/libs/model-viewer/4.0.0/model-viewer.min.js"></script>
<style>html,body{{margin:0;height:100%;background:#eef0f3;font-family:sans-serif}}model-viewer{{width:100%;height:100%}}p{{position:fixed;bottom:8px;width:100%;text-align:center;color:#555;margin:0}}</style></head><body>
<model-viewer src="data:model/gltf-binary;base64,{b64}" camera-controls auto-rotate shadow-intensity="1" exposure="1.2" environment-image="neutral" alt="{name}"></model-viewer>
<p>Clic gauche : tourner · Molette : zoom · Clic droit : déplacer</p></body></html>''')
print(f'RESULT glb={final}\nRESULT render={render}\nRESULT viewer={viewer}\nRESULT seconds={round(time.time() - t)}')
