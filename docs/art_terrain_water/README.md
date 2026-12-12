# Terrain, water and night: before/after stills

Software rendering (lavapipe), single frames. `*_before.jpg` = `claude/art-review-integration`, `*_after.jpg` = this branch
(after frames are 960x540; before frames were 1280x720 downscaled). Vantages: `tests/terrain_water_shots.gd`.

- tw2 stack slope, tw3 storm sea, tw4 night beam: before and after. tw1 (path) and tw5 (frost day) have no before frame.
- Not visible in stills: foam, wash rings, glitter and star twinkle animation, rim light behaviour while turning.
- Stars are about 1 px; at 960 wide many drop below a pixel. Judge them at 1280+ or on a real GPU.
- Weak spots: the terrain at these vantages is still mostly tan; frost on the cold day is faint; the stack slope foreground
  (wet sand) is still dark. Layers (peat, scree, puddles, snow) need a real-GPU look on the summit slopes.
