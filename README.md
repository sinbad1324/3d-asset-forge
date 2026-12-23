# 3d-asset-forge

Skill Claude Code qui transforme une demande (texte, photo, croquis, maillage) en modèle 3D prêt pour le jeu, en local.

- **Claude** : chef. Plan de découpe, assemblage, rig, couleurs, vérification.
- **Gemini** (`agy`) : images de référence, **avis obligatoire à chaque étape** (`references/ask-agy.md`), secours sur le rig.
- **Hunyuan3D 2.1** : génération, **partie par partie**, puis assemblage dans Blender.
- **UniRig** : squelette automatique des animaux, bras des humanoïdes (`references/unirig.md`).
- **Kimodo** : animation des humanoïdes.

## Installation
```bash
git clone https://github.com/sinbad1324/3d-asset-forge ~/.claude/skills/3d-asset-forge
```
Prérequis : Windows, GPU NVIDIA 16 Go, Blender 5.2, Hunyuan3D 2.1 dans `~/Documents/hunyuan3d`, Kimodo dans `~/Documents/kimodo`, CLI `agy` connectée. UniRig (facultatif, environ 10 Go à télécharger) : `bash scripts/unirig/install.sh`.
`run_paint.py`, `obj2glb.py` et `render_glb.py` (dans `scripts/generate/`) doivent aussi être copiés dans le dossier Hunyuan3D.

## Où lire
`SKILL.md` (déroulé), `references/reconstruction.md` (la méthode complète, des images au modèle fini, en 16 étapes), `references/hunyuan3d.md` (réglages et limites mesurées), `references/part-by-part.md` (découpe et assemblage), `references/case-knight.md` (exemple complet, erreurs et limites).

## Versions
Voir `CHANGELOG.md`.

UniRig (VAST-AI) et la méthode de note de `dream-loop` (achimala) sont sous licence MIT. Hunyuan3D 2.1 a sa propre licence (Tencent) : aucun droit dans l'UE, au Royaume-Uni et en Corée du Sud.
