# Shape at the max settings that fit 16 GB. shape_max.py image out.glb [seed]. A quick preview is checked first: an invented floor means another seed, not 8 lost minutes.
import sys, os, time, json
sys.path.insert(0, './hy3dshape'); sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
import torch, numpy as np
from PIL import Image
from hy3dshape.rembg import BackgroundRemover
from hy3dshape.pipelines import Hunyuan3DDiTFlowMatchingPipeline
from checks import floor_disc
import hy3dshape.models.autoencoders.volume_decoders as vd
def grid(bbox_min, bbox_max, octree_resolution, indexing='ij'):      # the same points as the original, which took 11 GB of memory at 768 (three grids, their stack, 32 bits); here 2.7
    n = int(octree_resolution)+1; xyz = np.empty((n, n, n, 3), np.float16)
    for i, shape in enumerate(((n, 1, 1), (1, n, 1), (1, 1, n))): xyz[..., i] = np.linspace(bbox_min[i], bbox_max[i], n, dtype=np.float32).reshape(shape)
    return xyz, [n]*3, bbox_max-bbox_min
vd.generate_dense_grid_points = grid; load = torch.load; torch.load = lambda *a, **k: load(*a, **dict(k, mmap=True))      # the 7 GB of weights are read from the disk, not copied in memory first
img, out = sys.argv[1], sys.argv[2]; seed = int(sys.argv[3]) if len(sys.argv) > 3 else 1234
t = time.time()
image = BackgroundRemover()(Image.open(img).convert("RGB"))
image.save(out.rsplit('.', 1)[0] + '_nobg.png')
pipe = Hunyuan3DDiTFlowMatchingPipeline.from_pretrained('tencent/Hunyuan3D-2.1')
torch.cuda.reset_peak_memory_stats()
decode = lambda latents, res: pipe._export(latents, octree_resolution=res, num_chunks=4000)[0]
for s in (seed, seed+1, seed+2):
    with torch.inference_mode():
        latents = pipe(image=image, num_inference_steps=100, output_type='latent', generator=torch.manual_seed(s)); bad, why = floor_disc(np.asarray(decode(latents, 192).vertices), np.array(image)[..., 3])
    print('PREVIEW seed', s, 'FLOOR DISC' if bad else 'ok', why, '%.0f s' % (time.time()-t), flush=True)
    if not bad or 'round-base' in sys.argv[4:]: break      # a pedestal IS a disc: asked on purpose, the result must be looked at
else: sys.exit('three seeds in a row gave a floor: change the image (no ground shadow, whole object, plain background)')
import gc; pipe.model = pipe.conditioner = None; gc.collect(); torch.cuda.empty_cache()      # only the vae is needed from here; kept on a full card, they made Windows push the graphics of the other programs into the memory of the PC (peaks of 7 GB)
with torch.inference_mode(): mesh = decode(latents, 768)
mesh.export(out)
print('SHAPE', json.dumps(dict(faces=len(mesh.faces), seed=s, sec=round(time.time()-t), peak_torch_gb=round(torch.cuda.max_memory_allocated()/2**30,2))), flush=True)
