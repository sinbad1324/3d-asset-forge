# Roblox export (OPTIONAL: only when the user asks)

Load the Roblox skills first (`roblox-animation`, `roblox-performance`, `roblox-studio-mcp`).

## Limits (Roblox docs, read on 2026-12-22)
- 20,000 triangles per mesh, 4 bones per vertex, root bone at 0,0,0 without any vertex.
- Colour, normal (OpenGL tangent space), roughness and metalness maps. 4096 px maximum; the docs give lower values on some pages: 2048 is safe for a character, 1024 for a prop.
- **One animation per file**: hence one FBX per clip.
- "Make Double Sided" is off by default in the importer: turn it on for thin sheets (skirt, wings).

## Humanoid or any soft character
`scripts/export/roblox_character.py -- rigged.glb high.glb <out_dir> <Name> [tris=19000] [size=2048] [height=5.5]` (Blender, CPU, about 80 s): joins the parts, sews, decimates, makes ONE atlas (the head gets more room), bakes the 4 maps from the full model, adds the Root bone, writes `Name.fbx`, `Name@Clip.fbx` for each clip and a GLB, then reads the files back. Knight: 18,684 triangles, 36 bones, 5 clips, hard to tell from the 379k original.

## Creatures with rigid pieces
`scripts/export/roblox_export.py`: `blender -b rigged.blend --python roblox_export.py -- OUT NAME [max_tris]` (MeshLab texture-preserving decimation, 4 influences per vertex, FBX + GLB and `_color/_roughness/_metalness.png`). Decimate per piece, keep canonical bone names (`Leg_L1_Coxa/Femur/Tibia/Tarsus`, `Thorax`, `Head`, `Abdomen_N`, `Wing_L_1`, `Antenna_L_1`), under 20k triangles in total.

## NOT VERIFIED
The files are read back in Blender only. **Nothing was imported in Roblox Studio yet**: scale in studs, bones, clips in the Animation Editor and the look of the SurfaceAppearance remain to be checked there. The rig uses SOMA bone names, not R15: play it with an AnimationController + Animator, default Roblox animations will not work on it. Say so to the user every time until it has been tested.
