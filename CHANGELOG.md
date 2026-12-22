# Changelog

## v1.2.0 (2026-12-22)
Premier personnage riggé et animé, et avis de Gemini obligatoires.
- **Règle n°1 : demander l'avis d'agy à chaque étape** (`references/ask-agy.md` : 8 points de contrôle, quoi envoyer, quoi demander, demande prête à copier).
- `references/case-knight.md` : histoire complète du chevalier, erreurs, limites mesurées, fichiers.
- `rig_humanoid.py` + `chevalier_humanoid.json` : rig, poids, mouvement Kimodo, boucle propre.
- `stretch_test.py` : détecte les étirements sur l'animation et sur 5 poses difficiles. Validé : échoue sur l'ancien visage étiré, passe sur le corrigé.
- `lighten.py`, `check_walk.py`, `anim_shots.py`, `phone_viewer.html`, `phone_shot.mjs`.
- Corrigé : visage étiré pendant la marche, tête trop grande, tête penchée en arrière.

### Limites connues
- Bras levés : manches très étirées. Accroupi ou en course : les cuisses traversent la jupe.
- Rig testé sur un seul personnage et une seule marche.
- Pas validé : normal map, export Roblox, scripts copiés des anciens skills, arrêt automatique de `generate.py`.

## v1.1.0 (2026-12-22)
Premier personnage complet assemblé en plusieurs pièces (chevalier, modèle statique).
- 5 pièces générées (tunique, plastron, épaulière, avant-bras + main, sacoche), plus la tête, les jambes gardées et les accessoires modélisés dans Blender.
- `scripts/assemble/build_knight.py` : exemple complet, avec fonctions réutilisables (sangle, ceinture, boucle, dague, miroir, teinte).
- `part-by-part.md` : vérifier silhouette et proportions des images, erreurs d'assemblage à éviter.
- `generate.py` validé sur 5 vraies générations (forme + texture).

### Défauts connus du chevalier
- Bas du cou irrégulier, traits sombres sur la mâchoire, matelassage des manches craquelé, épaulières et jupe un peu trop grandes, cuir modélisé uni.
- Environ 379 000 faces : version allégée à faire.

### Pas encore validé
- Rig et animation d'un modèle assemblé, profil humanoïde, retarget Kimodo, export Roblox.
- Arrêt automatique de `generate.py` en cas de blocage.
- Scripts de rig, couleur, viewer et export copiés des anciens skills.

## v1.0.0 (2026-12-21)
Première version. Réunit `creature-3d-pipeline` et `insect-rigging-pipeline`.
- Hunyuan3D 2.1 comme seul générateur, réglages max mesurés sur 16 Go.
- Inventaire des détails, plan de découpe, génération partie par partie.
- `generate.py` (une pièce, une commande), `swap_head.py` (assemblage de tête), `closeup.py` (gros plans).
- Règles de rig et de couleur, consultation et reprise en main par Gemini.
- Kimodo pour les humanoïdes, export Roblox optionnel.

### Pas encore validé
- Assemblage de plus de deux pièces ; rig et animation d'un modèle assemblé.
- `generate.py` : sécurités testées, première vraie génération à faire.
- Scripts de rig, couleur, viewer et export : copiés des anciens skills, pas relancés ici.
- Profil humanoïde, retarget Kimodo, export Roblox.
