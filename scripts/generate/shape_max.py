import sys, time, json
sys.path.insert(0, './hy3dshape')
import torch
from PIL import Image
from hy3dshape.rembg import BackgroundRemover
from hy3dshape.pipelines import Hunyuan3DDiTFlowMatchingPipeline
img, out = sys.argv[1], sys.argv[2]
t = time.time()
image = BackgroundRemover()(Image.open(img).convert("RGB"))
image.save(out.rsplit('.', 1)[0] + '_nobg.png')
pipe = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained('tencent/Hunyuan3D-2.1')
torch.cuda.reset_peak_memory_stats()
mesh = pipe(image=image, num_inference_steps=100, octree_resolution=768, num_chunks=4000, generator=torch.manual_seed(int(sys.argv[3]) if len(sys.argv) > 3 else 1234))[0]
mesh.export(out)
print('SHAPE', json.dumps(dict(faces=len(mesh.faces), sec=round(time.time()-t), peak_torch_gb=round(torch.cuda.max_memory_allocated()/2**30,2))), flush=True)
