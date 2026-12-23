"""python p3_prepare.py <profile.json>  (venv python, -I): turn the Blender dump into per-face P3-SAM labels (labels_npy)."""
import os, sys, json, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from p3sam_transfer import transfer_and_clean_labels
p = json.load(open(sys.argv[1], encoding='utf8'))['p3sam']
d = np.load(p['dump'])
ids = transfer_and_clean_labels(d['V'], d['F'], p['ids_path'], p['shape_path'], dict(p.get('cfg') or {}, pre_rot_z=0))
assert len(ids) == len(d['F'])
np.save(p['labels_npy'], ids); print('labels', len(ids), 'parts', len(np.unique(ids)))
