import sys, os, time, subprocess
ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ROOT, 'hy3dpaint'))
sys.path.insert(0, os.path.join(ROOT, 'hy3dpaint', 'custom_rasterizer'))
os.chdir(ROOT)
import huggingface_hub.file_download as _fd
_fd.are_symlinks_supported = lambda *a, **k: False  # Windows without symlink privilege: copy files instead
from torchvision_fix import apply_fix
apply_fix()
from textureGenPipeline import Hunyuan3DPaintPipeline, Hunyuan3DPaintConfig

mesh_path, image_path, out_glb = sys.argv[1], sys.argv[2], sys.argv[3]
views = int(sys.argv[4]) if len(sys.argv) > 4 else 6
res = int(sys.argv[5]) if len(sys.argv) > 5 else 512
t = time.time()
cfg = Hunyuan3DPaintConfig(max_num_view=views, resolution=res)
cfg.multiview_cfg_path = os.path.join(ROOT, 'hy3dpaint/cfgs/hunyuan-paint-pbr.yaml')
cfg.realesrgan_ckpt_path = os.path.join(ROOT, 'hy3dpaint/ckpt/RealESRGAN_x4plus.pth')
pipe = Hunyuan3DPaintPipeline(cfg)
work = os.path.splitext(out_glb)[0] + '_work'
os.makedirs(work, exist_ok=True)
import shutil
src = os.path.join(work, 'white_mesh' + os.path.splitext(mesh_path)[1])
shutil.copy(mesh_path, src)
obj = pipe(mesh_path=src, image_path=image_path, output_mesh_path=os.path.join(work, 'textured_mesh.obj'), save_glb=False)
print('painted', obj, round(time.time() - t), 's', flush=True)
# OBJ (+PBR maps) -> GLB with installed Blender
blender = os.environ.get('BLENDER', r'C:\Program Files\Blender Foundation\Blender 5.2\blender.exe')
subprocess.run([blender, '-b', '--factory-startup', '--python', os.path.join(ROOT, 'obj2glb.py'), '--', obj, out_glb], check=True)
print('done', out_glb)
