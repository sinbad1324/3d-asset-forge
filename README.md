# 3d-asset-forge

*Text, photo or sketch to a rigged, animated 3D model for games, on your own Windows PC. For AI agents: start with [`AGENTS.md`](AGENTS.md). To take over the project: [`PROJECT.md`](PROJECT.md). To install: [`INSTALL.md`](INSTALL.md).*

Skill Claude Code qui transforme une demande (texte, photo, croquis, maillage) en modèle 3D prêt pour le jeu, en local.

- **Claude** : chef. Rig, couleurs, et vérification de tout.
- **Gemini** (`agy`) : **plan de découpe et soudure des membres**, images de référence, **avis obligatoire à chaque étape** (`references/ask-agy.md`), secours sur le rig.
- **Codex** : vérifie avec Claude le plan et les soudures de Gemini, et critique les images.
- **Pixal3D** (premier choix : personnages, plantes, meubles, morceaux fins) et **Hunyuan3D 2.1** (armes simples, animaux compacts) : génération **partie par partie**, puis assemblage dans Blender (`references/pixal3d.md`).
- **UniRig** : squelette automatique des animaux, bras des humanoïdes (`references/unirig.md`).
- **Kimodo** : animation des humanoïdes.

## Installation
```bash
git clone https://github.com/sinbad1324/3d-asset-forge ~/.claude/skills/3d-asset-forge
```
Ensuite, demande à ton IA : « lis INSTALL.md et installe ce qui manque ». `python scripts/doctor.py` dit à tout moment ce qui est prêt et ce qui manque.
Prérequis : Windows, carte NVIDIA de 16 Go, Blender 5.2. Le reste a son installation : Pixal3D (`scripts/pixal3d/install.sh`), Hunyuan3D (`scripts/hunyuan3d/install.sh`), UniRig (`scripts/unirig/install.sh`), Kimodo et Gemini (`INSTALL.md`).

## Reprendre un travail
`python scripts/job.py list` montre les modèles en cours. Chaque modèle a son carnet `JOB.md` : 18 étapes dans l'ordre, chacune cochée avec sa preuve. Une autre IA peut reprendre là où la précédente s'est arrêtée.

## Où lire
`SKILL.md` (déroulé), `references/reconstruction.md` (la méthode complète, des images au modèle fini, en 16 étapes), `references/pixal3d.md` et `references/hunyuan3d.md` (réglages et limites mesurées), `references/part-by-part.md` (découpe et assemblage), `references/case-knight.md` (exemple complet, erreurs et limites).

## Versions
Voir `CHANGELOG.md`.

## Licence
[MIT](LICENSE) : tu peux utiliser, modifier et partager ce dépôt en gardant la mention de l'auteur. Les outils installés à côté gardent la leur ([`THIRD_PARTY.md`](THIRD_PARTY.md)). **Pixal3D : licence MIT, mais la page du modèle indique « interdit dans l'UE ». Hunyuan3D 2.1 (Tencent) : aucun droit dans l'UE, au Royaume-Uni et en Corée du Sud.**
