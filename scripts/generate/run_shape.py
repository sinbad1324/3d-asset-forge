import sys, time
sys.path.insert(0, './hy3dshape')
import torch
from PIL import Image
from hy3dshape.rembg import BackgroundRemover
from hy3dshape.pipelines import Hunyuan3DDiTFlowMatchingPipeline

img_path, out_path = sys.argv[1], sys.argv[2]
fast = '--fast' in sys.argv      # quick draft: fewer steps, coarser grid
maxq = '--max' in sys.argv      # 80 steps, octree 512: thin parts
t = time.time()
image = Image.open(img_path).convert("RGBA")
image = BackgroundRemover()(image.convert("RGB"))
image.save(out_path.rsplit('.', 1)[0] + '_nobg.png')
pipe = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained('tencent/Hunyuan3D-2.1')
print('loaded', round(time.time() - t), 's', flush=True)
mesh = pipe(image=image, num_inference_steps=25 if fast else (80 if maxq else 50), octree_resolution=256 if fast else (512 if maxq else 384),
            generator=torch.manual_seed(1234))[0]
mesh.export(out_path)
print('done', out_path, len(mesh.faces), 'faces', round(time.time() - t), 's')
