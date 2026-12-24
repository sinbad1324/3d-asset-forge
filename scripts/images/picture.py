"""Pictures made on this PC, without quota: FLUX 3 Image Klein and Z-Image Turbo. Which one, and how to ask: references/images.md.
<IMAGE_AI_DIR>/.venv/Scripts/python.exe picture.py jobs.json          python picture.py jobs.json --check = reads the list only: no card, no model, nothing written
jobs.json = [{"out": "leg.png", "image": "photo.png", "prompt": "...", "size": [1024, 1024], "seed": 1},
             {"out": "leg_relief.png", "ai": "zimage", "image": "leg.png", "strength": 0.3, "prompt": "..."}]
"ai": flux3 (default) or zimage. All the flux3 lines are made first, then the zimage ones: a zimage line can start from a picture made by flux3 in the same list.
"image": flux3 = 1 to 10 pictures to edit or to follow; zimage = one picture, redrawn at "strength" (0.3 = same shape, more relief). None = from the text alone.
"size": [width, height], multiples of 16; without it 1024 x 1024 from a text, the proportions of the (first) picture otherwise.
"seed": 1 by default, the same request with the same seed gives the same picture. Paths are relative to the current folder, not to the list. Never at the same time as Hunyuan3D, UniRig, Kimodo or P3-SAM."""
import gc, json, os, sys, time
D = os.environ.get('IMAGE_AI_DIR', os.path.expanduser('~/Documents/image_ai')); NEED = dict(flux3=9, zimage=11.5); FOLDER = dict(flux3='flux3', zimage='z-image')      # GB free on the card: measured 8.7 and 12.2, the last 0.7 may go to the memory of the PC
def images(j): i = j.get('image') or []; return [i] if isinstance(i, str) else i
def key(p): return os.path.normcase(os.path.abspath(p))      # Leg.png and leg.png are one file on Windows
def check(jobs, dry):      # everything that can be refused before loading 15 to 30 GB
    jobs = [dict(j, ai=j.get('ai', 'flux3')) for j in jobs]; bad = [f"{j.get('out')}: unknown ai {j['ai']}" for j in jobs if j['ai'] not in NEED]; made = set()
    for j in sorted(jobs, key=lambda j: j['ai'] != 'flux3'):
        n = str(j.get('out')); i = images(j); w = j.get('size') or (1024, 1024)
        if not n.lower().endswith(('.png', '.jpg', '.webp')) or not str(j.get('prompt') or '').strip(): bad.append(f'{n}: "out" (.png, .jpg or .webp) and "prompt" are needed')
        bad += [f'{n}: {p} does not exist' for p in i if not os.path.isfile(p) and key(p) not in made]
        if len(i) > (10 if j['ai'] == 'flux3' else 1): bad.append(f"{n}: {len(i)} pictures are too many for {j['ai']}")
        if not .15 <= j.get('strength', .3) <= 1: bad.append(f'{n}: strength is between 0.15 (one step of nine) and 1')
        if not isinstance(w, (list, tuple)) or len(w) != 2 or any(x % 16 or not 256 <= x <= 2048 for x in w): bad.append(f'{n}: size = [width, height], multiples of 16, from 256 to 2048')
        made.add(key(n))
    if not dry: bad += [f'{a} is not installed in {D}: scripts/images/install.sh' for a, f in FOLDER.items() if any(j['ai'] == a for j in jobs) and not os.path.exists(f'{D}/{f}/models.ok')]
    if bad: sys.exit('REFUSED\n'+'\n'.join(bad))
    if not dry: [os.makedirs(os.path.dirname(os.path.abspath(j['out'])), exist_ok=True) for j in jobs]
    return [[j for j in jobs if j['ai'] == a] for a in NEED]
def main():
    dry = '--check' in sys.argv; flux, zimg = check(json.load(open([x for x in sys.argv[1:] if x != '--check'][0], encoding='utf8')), dry)
    if dry: print('ORDER', *(j['out'] for j in flux+zimg)); return
    import torch; from PIL import Image, ImageOps; B = torch.bfloat16
    def picture(p):
        im = ImageOps.exif_transpose(Image.open(p))      # a phone writes "turn me" next to the picture
        if im.mode in ('RGBA', 'LA', 'P'): im = im.convert('RGBA'); im = Image.alpha_composite(Image.new('RGBA', im.size, 'white'), im)      # transparent = white, not black
        return im.convert('RGB')
    def fit(im, most=1024*1024):      # same proportions, about one million points, multiples of 16: a phone photo of 12 million would fill the card
        s = min(1, (most/(im.width*im.height))**.5); return tuple(min(2048, max(256, round(v*s/16)*16)) for v in im.size)
    def small(im): s = fit(im); return im.resize(s, Image.LANCZOS) if im.width*im.height > 1.05*s[0]*s[1] else im
    def room(ai):
        gc.collect(); torch.cuda.empty_cache(); torch.cuda.reset_peak_memory_stats(); g = torch.cuda.mem_get_info()[0]/2**30
        if g < NEED[ai]: sys.exit(f'REFUSED: {ai} needs {NEED[ai]} GB of the card, {g:.1f} are free. Another tool or a game is using it.')
    def done(j, t): print(f"{j['out']} {time.time()-t:.0f} s, card {torch.cuda.max_memory_allocated()/2**30:.1f} GB", flush=True)
    seed = lambda j: torch.Generator().manual_seed(j.get('seed', 1))
    if flux:
        from diffusers import AutoencoderKLFlux2, Flux3Transformer2DModel, GGUFQuantizationConfig
        from diffusers.modular_pipelines.flux3 import Flux3DistilledAutoBlocks
        from transformers import AutoProcessor, Qwen3VLForConditionalGeneration
        Flux3Transformer2DModel.dtype = property(lambda self: B)      # diffusers 0.43 answers uint8 for a compressed file, and the pipeline then casts the picture to whole numbers
        room('flux3'); t = time.time(); M = D+'/flux3'; blocks = Flux3DistilledAutoBlocks(); blocks.sub_blocks.pop('prompt_upsampler'); text = blocks.sub_blocks.pop('text_encoder').init_pipeline()
        text.update_components(text_encoder=Qwen3VLForConditionalGeneration.from_pretrained(M+'/text_encoder', dtype=B).to('cuda'), tokenizer=AutoProcessor.from_pretrained(M+'/text_encoder'))
        said = [text(prompt=j['prompt'], output='prompt_embeds').cpu() for j in flux]; del text; gc.collect(); torch.cuda.empty_cache()      # the text model leaves the card before the picture model comes
        pipe = blocks.init_pipeline(); pipe.update_components(vae=AutoencoderKLFlux2.from_pretrained(M+'/vae_repo/vae', torch_dtype=B),
            transformer=Flux3Transformer2DModel.from_single_file(M+'/transformer/flux-3-image-klein-Q8_0.gguf', config=M+'/transformer', quantization_config=GGUFQuantizationConfig(compute_dtype=B), torch_dtype=B))
        pipe.to('cuda'); print(f'flux3 loaded {time.time()-t:.0f} s', flush=True)
        for j, e in zip(flux, said):
            t = time.time(); im = [small(picture(p)) for p in images(j)]; w, h = j.get('size') or (fit(im[0]) if im else (1024, 1024)); k = dict(width=w, height=h, **(dict(image=im) if im else {}))
            pipe(prompt_embeds=e.to('cuda'), generator=seed(j), output='images', **k)[0].save(j['out']); done(j, t)
        del pipe, blocks
    if zimg:
        from diffusers import ZImageImg2ImgPipeline, ZImagePipeline
        room('zimage'); t = time.time(); pipe = ZImagePipeline.from_pretrained(D+'/z-image', torch_dtype=B); redraw = ZImageImg2ImgPipeline(**pipe.components); pipe.enable_model_cpu_offload(); print(f'zimage loaded {time.time()-t:.0f} s', flush=True)
        for j in zimg:
            t = time.time(); im = [picture(p) for p in images(j)]; w, h = j.get('size') or (fit(im[0]) if im else (1024, 1024)); k = dict(prompt=j['prompt'], num_inference_steps=9, guidance_scale=0.0, generator=seed(j))
            (redraw(image=im[0].resize((w, h), Image.LANCZOS), strength=j.get('strength', .3), **k) if im else pipe(width=w, height=h, **k)).images[0].save(j['out']); done(j, t)
if __name__ == '__main__': main()
