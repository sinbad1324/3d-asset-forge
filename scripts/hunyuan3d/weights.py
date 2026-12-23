# Run by install.sh with the Python of Hunyuan3D: downloads the models once, about 18 GB. Interrupted? Run it again, it goes on where it stopped.
# Without this, the first generation would download them, hit the time limit of generate.py, and take a half-downloaded folder for a complete one.
import os
import huggingface_hub.file_download as fd; from huggingface_hub import snapshot_download
fd.are_symlinks_supported = lambda *a, **k: False      # Windows without the right to make links: copies
R = 'tencent/Hunyuan3D-2.1'
print('MODELS 1/4 shape, 6.9 GB', flush=True); snapshot_download(R, allow_patterns=['hunyuan3d-dit-v2-1/*'], local_dir=os.path.expanduser(os.path.join(os.environ.get('HY3DGEN_MODELS', '~/.cache/hy3dgen'), R)))
print('MODELS 2/4 colours, 6.5 GB', flush=True); snapshot_download(R, allow_patterns=['hunyuan3d-paintpbr-v2-1/*'])
print('MODELS 3/4 DINOv2, 4.3 GB', flush=True); snapshot_download('facebook/dinov2-giant', allow_patterns=['config.json', 'model.safetensors', 'preprocessor_config.json'])
print('MODELS 4/4 background removal, 0.2 GB', flush=True); import rembg; rembg.new_session()
print('MODELS complete')
