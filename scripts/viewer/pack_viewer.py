"""python pack_viewer.py model.glb out.html ["Title"] : phone_viewer.html with the model inside, one file, works for visitors of a public artifact (limit 16 MB)."""
import base64, html, os, re, sys
page = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'phone_viewer.html'), encoding='utf8').read(); mark = '<script type="importmap">'
assert page.count(mark) == 1 and open(sys.argv[1], 'rb').read(4) == b'glTF', 'viewer changed, or not a GLB'
title = sys.argv[3] if len(sys.argv) > 3 else 'Chevalier 3D'; page = page.replace('Chevalier 3D', title)
if title != 'Chevalier 3D': page = re.sub(r'(<meta name="claude:search" content=")[^"]*', lambda m: m[1]+html.escape(f'Visionneuse 3D : {title}. On tourne autour du modèle avec le doigt, on zoome en pinçant, on lance ou arrête son animation. Fond sombre, modèle en plein écran. Autres noms : 3D viewer, model viewer.'), page)      # that text describes the knight
out = page.replace(mark, '<script id="glb" type="text/plain">'+base64.b64encode(open(sys.argv[1], 'rb').read()).decode()+'</script>\n'+mark)
assert len(out.encode()) < 16*2**20, 'over 16 MB: use lighten.py first'
open(sys.argv[2], 'w', encoding='utf8', newline='\n').write(out); print('PACKED', round(len(out)/1e6, 1), 'MB')
