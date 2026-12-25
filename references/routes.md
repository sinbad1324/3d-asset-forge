# Routes (pick in phase 0)

| Object | Route | Rig | Animation |
|---|---|---|---|
| Prop, weapon, vehicle, scenery | Rigid, no rig | none | none (or simple transform) |
| Mechanical (doors, turrets, hinged props) | Rigid pieces | one bone per moving part, hinge limits | procedural |
| Insect / arthropod | Rigid pieces (P3-SAM) | profile JSON (examples: `profiles/*_rig.json`) | procedural: analytic IK, tripod gait, springs, flight |
| Spider / 8-legged | Soft, per-limb weights | `scripts/rig/rig_spider.py` | walk, idle, jump (procedural) |
| Other organic creature with legs (quadruped, bird, dragon): one body + head apart, `animal.md` | Soft, automatic rig | UniRig (`unirig.md`), checked with `rig_check.py`; when it misses limbs: new profile + `blender-character-rigging` | `walk_any.py` (2 to 8 legs), the rest by hand; consult agy early |
| Humanoid / biped (generated in parts, `reconstruction.md` section B) | Rigid armour + soft cloth | `profiles/chevalier_humanoid.json` as a base, arm joints from UniRig (`unirig.md`) | Kimodo, retargeted (`humanoid-kimodo.md`) |

Generator: Pixal3D first; Hunyuan3D for simple weapons and round compact animals (table in `pixal3d.md`); a doubt: both, blind choice by the user. Turned or geometric shapes: script in Blender.
Floating parts around a character (drums, orbs): one bone each, moved by formula; push them away from the body while they turn.

Snake, fish, anything without legs: UniRig never tried, `walk_any.py` refuses it; spine of a few bones and a wave by hand.
Blocky Roblox-style character: no automatic rig, one rigid piece per part.

A new body plan = a new profile JSON next to the existing ones, not a new script. Consult agy on the profile before rigging.
