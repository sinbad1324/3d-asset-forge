"""Embed a GLB (clips: idle, walk, jump) into game_template.html -> a single playable HTML file.
usage: python embed_glb.py model.glb out.html"""
import base64, os, sys
here = os.path.dirname(os.path.abspath(__file__))
tpl = open(os.path.join(here, 'game_template.html'), encoding='utf-8').read()
b64 = base64.b64encode(open(sys.argv[1], 'rb').read()).decode()
assert tpl.count('__GLB_B64__') == 1
open(sys.argv[2], 'w', encoding='utf-8').write(tpl.replace('__GLB_B64__', b64))
print('wrote', sys.argv[2])
