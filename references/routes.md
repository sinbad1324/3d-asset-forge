# Routes (pick in phase 0)

| Object | Route | Rig | Animation |
|---|---|---|---|
| Prop, weapon, vehicle, scenery | Rigid, no rig | none | none (or simple transform) |
| Mechanical (doors, turrets, hinged props) | Rigid pieces | one bone per moving part, hinge limits | procedural |
| Insect / arthropod | Rigid pieces (P3-SAM) | profile JSON (ant, mantis, dragonfly in `profiles/`) | procedural: analytic IK, tripod gait, springs, flight |
| Spider / 8-legged | Soft, per-limb weights | `scripts/rig/rig_spider.py` | walk, idle, jump (procedural) |
| Other organic creature (quadruped, snake, bird) | Soft, new profile | new profile + `blender-character-rigging`; UniRig only as an optional first guess, always verified | procedural; consult agy early |
| Humanoid / biped (generate body and head separately, `part-by-part.md`) | Rigid armour + soft cloth | `profiles/chevalier_humanoid.json` as a base | Kimodo, retargeted (`humanoid-kimodo.md`) |

A new body plan = a new profile JSON next to the existing ones, not a new script. Consult agy on the profile before rigging.
