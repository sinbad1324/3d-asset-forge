# Run by install.sh inside the Hunyuan3D folder: makes it build and run on Windows without the CUDA toolkit. Safe to run twice.
import shutil, os
R, P = 'hy3dpaint/custom_rasterizer', 'hy3dpaint/DifferentiableRenderer'
def edit(f, *pairs):
    s = open(f, encoding='utf8', newline='').read().replace('\r\n', '\n')
    for a, b in pairs:
        if a not in s and b in s: continue      # done by an earlier run
        assert s.count(a) >= 1, f'{f}: not the expected version, "{a[:50]}" is missing'; s = s.replace(a, b)
    open(f, 'w', encoding='utf8', newline='\n').write(s)
edit(P+'/mesh_utils.py', ('import cv2\nimport bpy\n', 'import cv2\ntry:\n    import bpy\nexcept ImportError:  # the GLB is written by Blender itself (obj2glb.py)\n    bpy = None\n'))
edit(R+'/custom_rasterizer/render.py', ('pos[0], tri, clamp_depth, resolution[1]', 'pos[0].float().cpu().contiguous(), tri.int().cpu().contiguous(), clamp_depth.float().cpu().contiguous(), resolution[1]'), ('return findices, barycentric\n', 'return findices.to(pos.device), barycentric.to(pos.device)\n'))
cpu = R+'/lib/cpu_kernel'
if not os.path.isdir(cpu): shutil.copytree(R+'/lib/custom_rasterizer_kernel_for_windows', cpu, ignore=shutil.ignore_patterns('*.cu', '__init__.py'))
edit(cpu+'/rasterizer.cpp', ('return rasterize_image_gpu(', 'return rasterize_image_cpu('))
s = open(cpu+'/rasterizer.h', encoding='utf8').read(); s = '\n'.join(l for l in s.split('\n') if 'cuda' not in l.lower()).replace('__host__ __device__', '')
open(cpu+'/rasterizer.h', 'w', encoding='utf8', newline='\n').write(s)
open(R+'/setup_cpu.py', 'w').write('''from setuptools import setup, find_packages
from torch.utils.cpp_extension import BuildExtension, CppExtension
setup(packages=find_packages(), version="0.1", name="custom_rasterizer", package_dir={"": "."}, cmdclass={"build_ext": BuildExtension.with_options(use_ninja=False)},
      ext_modules=[CppExtension("custom_rasterizer_kernel", ["lib/cpu_kernel/rasterizer.cpp", "lib/cpu_kernel/grid_neighbor.cpp"], extra_compile_args=["/O2", "/openmp"])])
''')
open(P+'/setup_inpaint.py', 'w').write('''from setuptools import setup
from pybind11.setup_helpers import Pybind11Extension
setup(name="mesh_inpaint_processor", ext_modules=[Pybind11Extension("mesh_inpaint_processor", ["mesh_inpaint_processor.cpp"], extra_compile_args=["/O2"])])
''')
print('WINDOWS changes in place')
