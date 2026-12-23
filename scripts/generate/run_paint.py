import sys, os, time, subprocess, shutil, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.environ.get('HUNYUAN_DIR', os.path.expanduser('~/Documents/hunyuan3d')))
mesh_path, image_path, out_glb = map(os.path.abspath, sys.argv[1:4])      # before chdir: a relative path is relative to the caller
for p in (mesh_path, image_path): assert os.path.isfile(p), 'not found: ' + p      # say it now, not after loading the models
sys.path.insert(0, os.path.join(ROOT, 'hy3dpaint'))
sys.path.insert(0, os.path.join(ROOT, 'hy3dpaint', 'custom_rasterizer'))
sys.path.insert(0, ROOT)
os.chdir(ROOT)
import huggingface_hub.file_download as _fd
_fd.are_symlinks_supported = lambda *a, **k: False  # Windows without symlink privilege: copy files instead
from torchvision_fix import apply_fix
apply_fix()
from textureGenPipeline import Hunyuan3DPaintPipeline, Hunyuan3DPaintConfig

views = int(sys.argv[4]) if len(sys.argv) > 4 else 6
res = int(sys.argv[5]) if len(sys.argv) > 5 else 512
t = time.time()
cfg = Hunyuan3DPaintConfig(max_num_view=views, resolution=res)
cfg.multiview_cfg_path = os.path.join(ROOT, 'hy3dpaint/cfgs/hunyuan-paint-pbr.yaml')
cfg.realesrgan_ckpt_path = os.path.join(ROOT, 'hy3dpaint/ckpt/RealESRGAN_x4plus.pth')
pipe = Hunyuan3DPaintPipeline(cfg)
plain = next(d for d in (tempfile.gettempdir(), os.environ.get('PUBLIC', 'C:/Users/Public'), os.environ.get('PROGRAMDATA', 'C:/ProgramData')) if d.isascii())      # pymeshlab and OpenCV refuse every path with an accent, even a relative one
work = os.path.splitext(out_glb)[0] + '_work'
with tempfile.TemporaryDirectory(prefix='paint_', dir=plain, ignore_cleanup_errors=True) as tmp:
    mesh, image = (os.path.join(tmp, n + os.path.splitext(p)[1]) for n, p in (('white_mesh', mesh_path), ('picture', image_path)))
    shutil.copy(mesh_path, mesh); shutil.copy(image_path, image)
    pipe(mesh_path=mesh, image_path=image, output_mesh_path=os.path.join(tmp, 'textured_mesh.obj'), save_glb=False)
    shutil.copytree(tmp, work, dirs_exist_ok=True)
obj = os.path.join(work, 'textured_mesh.obj')
print('painted', obj, round(time.time() - t), 's', flush=True)
# OBJ (+PBR maps) -> GLB with installed Blender
blender = os.environ.get('BLENDER', r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe')
subprocess.run([blender, '-b', '--factory-startup', '--python-exit-code', '1', '--python', os.path.join(HERE, 'obj2glb.py'), '--', obj, out_glb], check=True)
print('done', out_glb)
