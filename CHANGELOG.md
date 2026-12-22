# Changelog

## v1.3.0 (2026-12-22)
Les limites de la v1.2.0 sont corrigées, et tout le skill se teste en une commande.
- **Manches** : bras levés, 13,2 % d'arêtes étirées avant, 2,9 % maintenant ; haut de manche fermé.
- **Épaulières** : elles suivent le bras sans sa torsion, il ne les traverse plus.
- **Jupe** : 8 os à elle, gravité, chaque pan se lève juste assez pour laisser passer la cuisse (0,8 % de points dans les jambes au pire).
- **Rig** : plusieurs animations dans un fichier (marche, course, épée, accroupi, victoire), corps en une pièce, `find_joints.py` propose les articulations.
- **Relief** : `bake_normal.py` récupère le relief perdu par la coupe à 40 000 faces.
- **Roblox** : `roblox_character.py` (une pièce, une texture, un FBX par animation, moins de 20 000 triangles).
- **Génération** : le faux disque au sol est détecté, nouvel essai automatique.
- **Page téléphone** : modèle intégré dans la page (`pack_viewer.py`), un bouton par animation.
- **Deuxième personnage** : un combattant (corps en une pièce, tête à part) passe toute la chaîne avec les mêmes 5 animations. `attach_head.py` pose une tête sur un corps.
- **Vêtements soudés à la peau** : `split_coat.py` sépare la tunique, le pantalon et les bras nus d'un corps en une pièce. Épaules rondes sous une vraie emmanchure, clavicules, ceinture rigide.
- **Corps large** : `arms_clear` écarte les bras image par image pour que les mains n'entrent pas dans les hanches (10,1 % de points dedans avant, 1,7 % maintenant). `stretch_test.py` le mesure.
- `smoke_test.py` : 15 tests en une minute, dont 3 qui doivent refuser un mauvais modèle. Les scripts repris des anciens skills y passent.
- Corrigé : fissures des bottes, chemins cassés de `roblox_export.py` et `test_limits.mjs`, seuils de `qa_gate.py`. Supprimé : `gen3d.py`, inutilisable.

### Limites connues
- Combattant : au pire 15,6 % d'arêtes étirées sur la tunique (elle se plie au-dessus de la ceinture), 11,5 % sur tout le corps, 0 % sur le visage. Pans de ceinture collés à la tunique, petites marques de couleur près des emmanchures. Accroupi très bas, le pan avant de la tunique reste raide sur les cuisses (Gemini : NO-GO pour ce seul point, le reste est bon).
- Export Roblox relu dans Blender, **jamais importé dans Roblox Studio**.
- Accroupi très bas : jupe un peu raide, elle touche la sacoche gauche. Bras croisé devant le torse : un jour derrière l'épaulière.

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
