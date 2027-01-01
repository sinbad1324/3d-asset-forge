# Changelog

## Non publié
- **« Une image ou quatre ? » devient la règle 0**, tout en haut de `SKILL.md`, avec le tableau pour choisir. En cas de doute : quatre.

## v1.11.0 (2027-01-01)
Une image ou quatre : la règle est maintenant imposée.
- **`pixal.py` refuse de démarrer** sans `--views` (quatre images) ou `--one-picture "pourquoi une suffit"`. L'étape 5 de `job.py` demande ce choix pour chaque partie. La règle était écrite, mais rien n'obligeait à la suivre : la tête d'un dragon a été faite avec une image, et l'auteur a vu le défaut au cou.
- **Quatre images aussi pour toute partie dont la jonction reste visible**, dessinée avec un morceau de ce qui la touche (une tête avec son cou).
- **Dragon long au corps fait par le code** : sept défauts de liaison et leur correction dans `references/animal.md`, dont la peau du corps peinte aussi sur le cou pour que les écailles traversent la jonction.
- `SKILL.md` renvoie vers `forge3d-colab`, facultatif, pour les calculs sur Google Colab.

## v1.10.0 (2026-12-26)
Gemini découpe et soude, Claude et Codex vérifient.
- **Gemini écrit le plan de découpe et soude les membres ; Claude vérifie avec Codex** (choix de l'auteur, qui le trouve meilleur sur ces deux points ; pas de test mesuré). Méthode et demandes prêtes à copier : `references/part-by-part.md` et `references/ask-agy.md`.
- `job.py` refuse de cocher l'assemblage si aucune autre IA n'est nommée.

## v1.9.1 (2026-12-26)
Une image ou quatre : la règle est plus claire.
- **Fruits et coffre : Hunyuan3D**, « mieux détaillé » selon l'auteur (choix fait en connaissant les noms, fruits retouchés à la main).
- **Quatre images pour un visage qu'on voit aussi de côté ou de dos** (lune, masque, buste). Sur la lune de l'auteur, une image donnait un dos creux et des trous dans la bouche ; quatre images donnent un dos plein et un vrai profil. Un seul objet, une seule graine.
- **Les trois autres vues sont dessinées par Gemini** (choix de l'auteur), FLUX 3 si son quota est vide et que l'utilisateur est d'accord.
- **Vérifier chaque vue de côté** : une corne qui part sur le côté de face doit partir vers l'arrière ou vers nous de profil, sinon elle risque de sortir en double. La réparation est décrite dans `references/pixal3d.md`.

## v1.9.0 (2026-12-25)
Une nouvelle règle pour choisir le générateur 3D, votée à l'aveugle.
- **Pixal3D en premier** (personnages, plantes, meubles, morceaux fins), **Hunyuan3D pour les armes simples et les animaux ronds et compacts.** Test : 12 images, deux tirages, 24 choix de l'auteur sans savoir quelle IA avait fait quoi. Pixal3D 13, Hunyuan3D 7, pareil 4, et jamais de contradiction entre les deux tirages. Cela remplace « Hunyuan3D pour les bords droits », qui ne reposait que sur un coffre. C'est une tendance, pas une preuve : un seul juge, trois objets par catégorie.
- **Objet important ou doute : faire les deux et choisir à l'aveugle.** La méthode est dans `references/pixal3d.md`.
- **Une autre IA ne vote pas à la place de l'utilisateur** : Gemini n'était d'accord que sur 4 des 14 choix clairs hors plantes.
- **Mémoire de Hunyuan3D** : le modèle de dessin est libéré avant le décodage, il ne servait plus. Mesuré sur le même objet : 20 Go réservés au lieu de 34, carte graphique à 6 Go au lieu de 14, même vitesse. Avant, un pic de mémoire arrêtait le calcul quand Roblox Studio était ouvert.

## v1.8.0 (2026-12-24)
Un deuxième générateur 3D, et une règle pour choisir entre les deux.
- **Pixal3D pour les personnages et les formes organiques, Hunyuan3D pour les objets à bords droits.** Même coffre fait avec les deux : bandes plus droites et rivets plus nets avec Hunyuan3D. Même statue faite avec les deux : 9/10 contre 8/10 selon l'auteur. Puis un guerrier complet, assemblé, repeint et animé : 9/10. Guide : `references/pixal3d.md` (une ou quatre images, ce qu'il rate, erreurs déjà faites).
- `scripts/pixal3d/` : `install.sh` (versions figées), `pixal.py` (une image ou quatre vues, sans fenêtre), `finish.py` (nettoie, redresse, allège et recuit les couleurs). `doctor.py` le connaît, nouveau test `pixal`.
- Formes rondes ou géométriques (tambour, roue, anneau) : par script dans Blender, plus nettes que l'IA.
- Rig : jupe et cuisses soudées, pieds et arme sous le sol, trou au poignet, pièces qui se traversent (`references/rigging.md`).
- Limite connue : `install.sh` de Pixal3D n'a jamais été essayé sur un PC vide.
- `generate.py --round-base` : pour un socle, une assiette, une pièce de monnaie. Le contrôle des « disques de sol » refusait le socle rond d'une statue, trois essais de suite.
- `lighten.py` accepte les pièces copiées qui partagent le même maillage (24 bras, plumes) : il s'arrêtait avec « multi-user data ».

## v1.7.0 (2026-12-24)
Les animaux se font en un seul corps, avec leurs détails ajoutés partout à la fois.
- **Un animal se fait en un seul corps, la tête à part.** Guide complet : `references/animal.md` (méthode, réglages, erreurs, ce qui reste à améliorer). Un dragon en sept pièces, belles une par une, donnait un puzzle ; le même en un corps a été validé 7/10 par l'auteur.
- `scripts/color/animal_skin.py` : écailles en relief, une seule palette et place des griffes sur tout l'animal à la fois, environ 15 s. `scripts/assemble/animal_build.py` : cou, tête à part, griffes. Exemple de réglages : `profiles/dragon_animal.json`.
- Images : comment enlever une lumière colorée et proposer plusieurs versions d'un seul détail.
- Nouveau test `animal` : refuse un modèle sans couleurs, un mauvais nombre de griffes, un animal tourné du mauvais côté et une coupe du cou au mauvais endroit.
- **Mémoire** : la forme réserve environ 40 Go au lieu de 51. `shape_max.py` construit la même grille de points en 2,7 Go au lieu de 11 (points comparés, identiques). Avant, un calcul avec Roblox Studio ouvert descendait à 0,1 Go de réserve. Trois pièces faites depuis, jamais moins de 8 Go de réserve.
- **« Comment l'IA connaît-elle l'arrière ? »** : elle le devine à partir d'une seule image. `references/hunyuan3d.md` l'explique et dit comment limiter les erreurs. Une image de profil pur a donné une rangée de sept pointes au lieu d'une.
- **Premières pièces 3D faites avec les images locales** (tête, corne, queue et pointe d'un dragon) : œil, langue et dents séparés.
- Mesurer l'épaisseur du cou sur la photo et sur l'image : trois IA sur quatre n'avaient pas vu un cou deux fois trop fin.
- Blender travaille sans fenêtre, sauf demande de l'utilisateur.

## v1.6.0 (2026-12-24)
Les images des pièces se font maintenant sur le PC, sans quota.
- **FLUX 3 Image Klein** isole une pièce de la photo, complète ce qui était caché, enlève ce qu'on lui dit, dessine une vue qui manque. **Z-Image Turbo** ajoute ensuite le relief à 30 %. Guide avec la recette, les demandes qui marchent et les erreurs : `references/images.md`.
- **Corps et cou : FLUX 3 seul.** L'auteur l'avait remarqué ; Z-Image y a inventé un petit œil.
- `scripts/images/picture.py` : une liste d'images pour les deux IA, refusée avant de charger quoi que ce soit si elle est fausse, si une IA manque ou si la carte est prise. Les photos de téléphone (couchées, très grandes) sont redressées et réduites. `scripts/images/install.sh` : versions figées.
- Gemini et Codex critiquent les images, et l'utilisateur les juge toujours avant la 3D. Leurs erreurs déjà vues sont notées : Codex compte mal les doigts.
- **Licence à connaître** : FLUX 3 est gratuit pour un jeu sous 5 millions de dollars de revenu par an.
- `smoke_test.py` : 26 tests, dont un pour les listes d'images.
- Relu par Gemini Neon : une douzaine de défauts confirmés et corrigés avant la sortie.

### Limites connues
- Aucun modèle 3D n'a encore été généré à partir de ces images.
- Installation essayée sur le PC de l'auteur, avec les modèles et les paquets déjà téléchargés, pas sur un PC vide.

## v1.5.0 (2026-12-23)
Une autre IA peut installer le skill, le comprendre et reprendre un travail en cours sans avoir vu les conversations.
- **`job.py`, le carnet de chaque modèle** : 18 étapes dans l'ordre, chacune cochée avec sa preuve, plus les décisions, graines, fichiers et liens. Il refuse de sauter une étape, une preuve vide ou un fichier absent, et **une étape de contrôle sans l'avis d'une autre IA**.
- **`PROJECT.md`** : but, état, décisions et leurs raisons, suite à faire, erreurs à ne pas répéter. `AGENTS.md` et `CLAUDE.md` y mènent n'importe quelle IA.
- **Insectes** : les profils complets (`profiles/*_rig.json`), l'installation de P3-SAM et sa commande (`scripts/p3sam/`) sont maintenant dans le dépôt. Découpage de la fourmi : 49 secondes au lieu d'un quart d'heure, résultat identique (le programme d'origine oubliait un réglage et débordait de la carte graphique).
- **`INSTALL.md` et `doctor.py`** : quoi installer, dans quel ordre, avec les tailles ; le diagnostic dit ce qui manque.
- **`scripts/hunyuan3d/install.sh`** : Hunyuan3D 2.1 sous Windows sans les outils CUDA (versions figées, deux programmes compilés, quatre fichiers modifiés, modèles téléchargés avec reprise après une coupure). Avant, ces changements n'existaient que sur le PC de l'auteur.
- **Licence MIT**, et `THIRD_PARTY.md` pour le travail des autres et les licences des outils.
- Avis des autres IA (règle 1) : pourquoi, comment les vérifier, et qui demander quand le quota de Gemini est vide.
- **Modèle blanc** : `run_paint.py` appelé avec un chemin relatif perdait les couleurs et annonçait « done ». Corrigé, et un modèle sans couleur fait maintenant échouer la génération.
- **Nom d'utilisateur Windows avec un accent** (« José ») : la compilation, la mise en couleur et l'export Roblox échouaient. Corrigé ; essayé avec des dossiers et un dossier temporaire accentués, pas avec un vrai compte Windows accentué.
- **Mémoire** : Hunyuan3D réserve environ 51 Go de mémoire vive pendant la forme. `doctor.py` et `INSTALL.md` le disent maintenant.
- Export Roblox : une texture de relief ne remplace plus la rugosité et le métal ; un squelette déplacé ne déplace plus le modèle deux fois.
- **Licence à connaître** : P3-SAM repose sur les poids de Sonata (Meta), interdits d'usage commercial (CC-BY-NC 4.0).
- `smoke_test.py` : 25 tests ; sur un autre PC, 5 tournent et les 20 qui utilisent les modèles de l'auteur affichent SKIP.

### Limites connues
- Marches des animaux : les pattes vont bien tout droit (0,0 % de dérive sur le côté), mais le corps, la tête et la queue bougent trop peu. Gemini Neon leur donne 2 à 4 sur 10. À améliorer dans une prochaine version.
- Installation testée dans deux dossiers neufs, dont un avec un accent et un espace dans son nom, mais sur le même PC, avec les paquets et les modèles déjà présents. Kimodo : à la main, en suivant `INSTALL.md`.
- Relu par Codex, qui ne connaissait pas le projet (contradictions entre documents, défauts du carnet : corrigés) et deux fois par Gemini Carbon, qui a refusé les deux versions lues : ses points vérifiés sont corrigés, mais il n'a pas relu les dernières corrections (quota). Codex les a relues : scripts d'installation acceptés, une phrase de `INSTALL.md` corrigée, un défaut annoncé dans `job.py` essayé et écarté.

## v1.4.0 (2026-12-23)
UniRig installé, testé sur 12 modèles et intégré là où il apporte vraiment quelque chose. La méthode de reconstruction de l'utilisateur devient la référence du skill.
- **Méthode en 16 étapes** (`references/reconstruction.md`) : analyse des vues, découpage, image de chaque partie restaurée par Gemini, génération, contrôle de chaque pièce, assemblage, rig, animation. Adaptée sur deux points aux limites réelles des outils : Kimodo ne connaît que les mouvements humains, UniRig ne rigge pas seul un humanoïde.
- **Images restaurées** : demande testée sur la main du combattant (200 px dans l'image), contours fidèles à 0,5 % près.
- **Pièces répétées** (plumes, pattes, pointes, roues) : une seule génération, puis des copies ; nouvelle génération seulement si les détails changent. Règle de l'utilisateur.
- `views.py` : une planche avec face, trois quarts, profil, dos et dessus, en couleur et en argile, sous les images de référence.
- **Animaux** : squelette et poids automatiques (`scripts/unirig/rig.sh`), puis `walk_any.py` fait marcher une créature de 2 à 8 pattes sans profil, dès que chaque patte a ses os. Validé sur girafe, léopard, dragon, mante, araignée, toucan, et sur nos fourmi et mante en pièces rigides ; pieds plantés, boucle propre. À quatre pattes, l'ordre des pas est celui des vrais animaux ; une queue au sol est reconnue et ne s'enfonce pas.
- **Humanoïdes** : UniRig place les articulations des bras (`unirig_joints.py`), nos règles gardent le reste. Plus besoin de corriger les bras à la main : mains dans le corps 3,5 % avec notre estimation seule, 0 % avec UniRig.
- **Refusé après test** : poids d'UniRig sur les humanoïdes (visage étiré à 45 %, armure qui fond), insectes (pattes sans os), personnages en blocs, plaques d'un robot (articulations bonnes, plaques froissées). Réglage « max » : aucun gain régulier ni visible.
- `install.sh` : version, paquets et poids figés, sommes de contrôle, reprise après coupure. Testé dans un dossier neuf : exactement le même squelette.
- `rig_check.py` (images de n'importe quel squelette) et `check_creature_walk.py` (réussi ou raté : sol, glissement, patte restée en l'air, boucle, étirement).
- **Refusés au lieu de donner un mauvais résultat** : patte en double dans le squelette, nombre de pattes faux ou absent, créature orientée de travers, bras trouvés loin de la base. Trouvé grâce à une revue sévère de Gemini Carbon et à trois sujets nouveaux.
- **Images de Gemini : montrées à l'utilisateur, qui juge avant toute génération 3D.**
- **Juge noté**, d'après `dream-loop` : une note sur 10 avant et après une retouche, et une règle d'arrêt. Fiabilité mesurée sur un seul personnage (6 notes) : bon ordre à chaque fois, moins d'un point d'écart = du bruit.
- **Pattes d'animaux** (défaut vu par l'utilisateur) : genoux et coudes se plient seulement d'avant en arrière. Écart sur le côté : léopard 13,3 % de la hauteur avant, 0,9 % maintenant ; dragon 13,7 puis 0,4 % ; toucan 13,2 puis 0,3 %. Le contrôle refuse maintenant ce défaut. Les pattes d'une même paire se croisent toujours.
- **Plumes** : `feather_atlas.py` découpe une pièce plate dans son image (10 s, sans carte graphique). Hunyuan3D donnait une planche de 2,2 millions de faces : ce résultat est maintenant détecté dès l'aperçu. Exemple complet sur un toucan : 169 plumes à partir de 3 images, ailes repliées à la marche, et un vol.
- Page téléphone : n'importe quelle taille de modèle, cadrage selon la largeur, modèle sans texture en argile, bouton « Vol ».
- **Règle 2 de `SKILL.md`** : les 10 leçons de l'utilisateur, à cocher avec une preuve avant de lui montrer quoi que ce soit (image originale à côté du modèle, tête à part pour tout ce qui a un visage, jamais de modèle blanc, lumière neutre dans l'image, marche vue de face...).
- `smoke_test.py` : 22 tests, en 1 minute environ au lieu de 2.

### Limites connues
- `walk_any.py` : marche neutre seulement ; ni course, ni attaque. Le vol et les ailes repliées sont un exemple écrit pour le toucan : les noms d'os sont à adapter pour un autre oiseau. Le contrôle ne voit pas un à-coup au moment où le pied quitte le sol.
- Restauration d'image essayée sur une seule image : le quota d'images de Gemini s'est épuisé (90 h).
- UniRig testé sur trois quadrupèdes, un oiseau et un robot, qui viennent des exemples de UniRig et de Hunyuan3D. Jamais essayé : ailes de dragon, serpent, poisson. Aucun os dans la mâchoire du dragon.
- Léopard : léger pli de peau en haut de l'épaule quand la patte avant est levée.
- Une créature orientée exactement à l'envers n'est pas détectée : regarder les images.
- Accroupi très bas, le pan avant de la tunique reste raide (inchangé depuis la v1.3.0).
- Dernière revue de Gemini pas encore obtenue (quota épuisé) : ses points iront dans une version suivante.
- Rien de tout cela n'a été importé dans Roblox Studio.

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
