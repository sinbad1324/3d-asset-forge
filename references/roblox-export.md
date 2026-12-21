# Roblox export (OPTIONAL: only when the user asks)

Load the Roblox skills first (`roblox-animation`, `roblox-performance`, `roblox-studio-mcp`).
`scripts/export/roblox_export.py`: `blender -b rigged.blend --python roblox_export.py -- OUT NAME [max_tris]` gives about 19k triangles (MeshLab texture-preserving decimation, never Blender's Decimate), skin weights transferred from the full mesh, 4 influences per vertex, FBX + GLB and `_color/_roughness/_metalness.png` for SurfaceAppearance. For rigid insects: decimate per piece, keep canonical bone names (`Leg_L1_Coxa/Femur/Tibia/Tarsus`, `Thorax`, `Head`, `Abdomen_N`, `Wing_L_1`, `Antenna_L_1`), under 20k triangles total.
NOT VERIFIED: whether one FBX carries idle/walk/jump, the scale (about 2 studs), AnimationController + Animator for a non-humanoid rig, mapping of our bones to Motor6D/AnimationConstraint. Test in Studio before claiming it works.
