# Art review and integration

Branch `claude/art-review-integration` = `main` + the eight Art branches, merged in this order with merge
commits: cottage-interior, material-depth, lighthouse-interior, exterior-landmarks, island-nature,
library-models, atmosphere-fx, textures. Stills are in `docs/art_review/` (15 frames, 1280x720, lavapipe
software render, spread over title, crossing, interiors, pier, golden hour, dusk, night, storm, wreck, cave).

## 1. Integration report

**Tests:** `SKIP_DOTNET=1 tools/run_all_tests.sh` ends `ALL TESTS PASSED`: **825 checks, 0 failures**, fixtures up to date.
Not run: C# parity step (Unity parked), any real-GPU run.

**Conflicts and how they were settled**
| Where | Cause | Resolution |
|---|---|---|
| `scenes/interiors/LanternRoom.tscn`, `WatchRoom.tscn`, `Cottage.tscn` | generated scenes; material-depth added `VoxelGI`, lighthouse added dressing, library added barrel/bottle | took either side, then **regenerated all three from the merged `tools/interior_assets.gd`** (`tools/build_assets.sh assets`) |
| `assets/models/rope_coil.*`, `tools/blender/props/rope_coil.py` | cottage and exterior both authored a prop called `rope_coil` (add/add) | **kept the cottage version**; exterior's 0.62 m "tarred hemp" version is dropped (see double-adoption) |
| `tests/prop_loader_tests.gd` | triangle budget line edited twice | kept both exceptions (cottage_room 12000, acoustic_buoy 4500) |
| `tools/blender/prop_kit.py` | both sides appended helpers at the same spot | kept both (all helper names distinct) |
| `docs/licences.md` | two "Models from libraries" sections | kept both; **should be merged into one generated section** |
| `autoload/settings.gd` | both added a settings key | kept both (`reflections`, `light_shafts`, `dust_motes`) |

Nothing non-trivial needed a stop. Source branches were not touched.

**Generated churn committed:** `assets/materials/*.tres` gained `detail_gain` (a factory change on some branch that
nobody had regenerated). Scree `.res` files re-export with churn each build; not committed.

**Double adoption / duplicates**
- `rope_coil`: three users (cottage, WatchRoom dressing, island Clutter), two authors. Now one model. The island clutter
  instances were placed for the 0.62 m version; check scale.
- `wall_lamp`, `spyglass`, `stool`, `bucket`, `kettle`: factory stand-ins registered in `tools/prop_assets.gd:404` by the lighthouse session; no second author found.
- Byte-identical textures: `rock_0..5_granite_albedo.png` (6x), `spruce_1..3_Tree_Bark.jpg` and `_Pine_Leaves.png` (3x each),
  `barrel_0.png`/`bottle_0.png`, `log_shelf_tex_books.png`/`shelf_books_tex_books.png`. About 10 files; dedupe by sharing one
  texture resource (S).
- **Stale GI bake:** `scenes/interiors/*_gi.res` were baked before the dressing/library props were added. Re-run
  `tools/bake_interior_gi.sh` (about 1 minute per room). Not done here.

**Size:** diff vs main is 724 files, +21k lines. Largest files in the repo are marketing PNGs, not art-branch assets;
the art branches added no file over about 1 MB. Pack size not remeasured (not repacked).

## 2. What I could and could not judge

Software rendering, single frames. I **cannot** judge: motion and animation feel, particle look (dust, rain, shafts) in motion,
volumetric fog and beam quality (lavapipe renders them but timing/temporal noise is untestable), SDFGI/SSIL/SSR (High tier only,
the review ran default settings), reflection-probe behaviour while walking, performance, MSAA/FSR quality. The "cave" vantage
(`r32`) is a hillside with a sea stack, not the cave interior; **the sea cave interior was not reviewed**. The held clipboard
was up in every first-person frame and hides about a third of the view in r11-r13 and r20-r24.

## 3. The bar

"Triple-A stylised" here means Firewatch/Sable-level art direction: strong silhouettes, a controlled colour script, readable
value structure, consistent painterly surfaces, and a handful of memorable frames. Not scanned detail. By that bar the project
is **already close in its sky/sea/light frames** (r00 title, r02 arrival, r23 dusk, r21 golden grass) and **furthest from it in the
ground plane**: terrain, rocks, and the style seams between sources.

## 4. Ranked improvements

Effort S/M/L. Owner is the session that should take it. Payoff 1-5.

| # | Problem and evidence | Fix | Eff | Owner | Payoff |
|---|---|---|---|---|---|
| 1 | **Rocks look like polished dark pebbles/metal blobs** stacked in clusters: `r20`, `r21`, `r22`, `r24` (shiny specular, no wet/dry zoning, no moss/lichen, round "mushroom" stacks, not seated in the ground). Rocks are the most common foreground object. | Raise roughness 0.8+, add lichen/snow-salt streaks on upward faces via the painterly surface include, sink 15-25% into terrain, break the round stacks (flatter, angular granite slabs per art_direction "chiselled" intent). | M | material depth (shader) + island-nature (shape) | 5 |
| 2 | **Terrain ground is smooth featureless sand-colour** at pier and dune slopes (`r20` foreground, `r22` right, `r31`); where it has detail it is a large visible crack-tile pattern (`r31`). No path, no trampled grass, no rock outcrop breakup, no cool/warm variation. | Terrain shader: 3 layers (grass, gravel/path, bare granite) with slope + noise blend, kill the tiling crack texture with macro variation, painted path from pier to cottage to tower. | M | **propose a new Terrain owner** (art/terrain.gdshader + world/terrain.gd) | 5 |
| 3 | **Style seam: Quaternius spruce** is a textured, high-res realistic pine (`r20` trees, `r22` left, `r21` close-up) next to painterly shingles and generated rock. Near-camera branches are huge flat quads clipping the lens (`r21`). | Run spruce through the painterly shader (flatten albedo contrast, shared warm/cool tint, same wear/rim), fade-out or LOD cards near camera (`distance_fade`), keep two or three variants only. | S/M | island-nature + material depth | 4 |
| 4 | **Night is flat**: `r24` sky is uniform saturated navy, oversized hard stars, island fully and evenly lit with no moon key, no rim, beam only a stub. The "amber means people" principle is met but cool side is dead. | Moon key with cool rim on lighthouse/spruce, darker and gradient sky toward horizon, smaller dimmer stars with twinkle, horizon band of glow, longer beam with volumetric falloff, sea moon glitter. | M | material depth (lighting) + atmosphere (sky stars/beam) | 5 |
| 5 | **Aliasing**: default `msaa: 0` in `autoload/settings.gd:19` (High preset only sets 4x). Title/arrival silhouettes (spruce, pier rails, tower gallery) are stair-stepped (`r00`). There is no TAA or FXAA fallback. | Default to MSAA 2x or TAA on Medium, FXAA on Low, 4x on High; check FSR on. Revisit with a real GPU. | S | material depth / tools | 4 |
| 6 | **Held clipboard dominates the frame** in every first-person still (~35% of the view, bright white, highest contrast object). Hides lens, stove, horizon. | Art: dim the paper to the room's light (it is the brightest thing even indoors), lower it / shrink, make it auto-lower when the player is not reading it. (Design call: game-interaction owns behaviour.) | S | UI / hand session | 4 |
| 7 | **Interior walls look dirty/blotchy, not painted**: cottage (`r10`) has brown cloud blotches over plaster, green wainscot with black mould-like noise; lantern room (`r13`) roof is flat saturated red with dark blotch noise. Reads as a texture-noise artefact, not wear. | Lower macro contrast; add real wear logic: grime pooling at floor line, corners, near stove; clean upper walls; replace roof with painted red with brass ribs and a subtle gradient. Textures session's new `texture_paint.py` should replace the committed PNGs first. | M | textures + material depth | 4 |
| 8 | **Cottage interior colour is one orange**: `r10`, `r11`. No cool fill from the windows, warm key from everywhere, shadows go brown-black instead of slate-violet (principle 3). Value structure collapses: everything mid-dark. | Cool window spill and sky ambient (blue-violet) as contrast to the stove/lamp amber; lift shadow tint; raise floor and ceiling bounce slightly; one clear bright focal pool (desk radio is nearly there). Rebake GI (stale). | S/M | material depth (lighting) | 5 |
| 9 | **Square dust motes** are visible as hard grey/white squares, some large and grey near the lens (`r10` at ~560,380 and ~920,497; also spread across the frame). They read as dead pixels. | Round soft sprite (alpha-gradient texture), size cap near camera, fade by distance and only inside light shafts. Verify in motion. | S | atmosphere | 4 |
| 10 | **Stray thin dark line** crossing dusk frame (`r23`, from lower left through the hand). Probably a mooring line or rope tube at the pier. **Orange vertical streak** in storm (`r30` right edge): rain streak or lamp-lit quad. | Find and fix both (tube mesh normals/thickness; rain card with emissive). | S | exterior + atmosphere | 3 |
| 11 | **Storm sea is nearly black** with a single glitter band, hard dark horizon edge, no whitecaps or spray (`r30`). | Lift sea albedo, add foam on crests tied to `wave_height`, horizon haze, spray particles at the pier. | M | **propose Water owner** (world/ocean.gdshader) | 4 |
| 12 | **Wreck and cave scenery**: wreck hull is good but the ground under it is bare dune with rocks floating on it (`r31`); `r32` shows scree as flat-lit, faceted wedges (art_direction forbids faceted low-poly), a blocky stair-stepped sea edge at left and a huge sea stack not yet textured. | Bevel/smooth shade scree, share the granite material, partially bury; resample the far shoreline; dress wreck with sand ripples, kelp, planks. Review the actual cave interior (not covered). | M | exterior-landmarks + island-nature | 3 |
| 13 | **Lens room hero not framed**: lantern lens, burner glow and brass appear behind the clipboard (`r13`); lantern room windows look flat dark purple. | Block the lantern-room window views into a real dusk gradient, hero light on the lens (rim bloom), set a spawn view with the lens centred; lens with Fresnel-like banding. | M | lighthouse-interior + atmosphere | 4 |
| 14 | **Boat in crossing is a dark, flat, near-black mass** (`r01`, `r02`); rails fine, but the deck has no wood, rope, lifebuoy, lantern, no wet sheen. It is the first thing the player sees after the title. | Dress the bow: deck planks, coiled line, a lamp, lifebuoy, spray on the water at the bow, a figure at the helm silhouette. | M | exterior-landmarks (new prop) | 3 |
| 15 | **Pier tide marks are readable digits** drawn small and floating (`r00` right edge "4 3 1 1"). Acceptable but looks like debug text. | Paint the digits into the post (stencil/decal) with paint-on-wood wear. | S | exterior | 2 |

### Quick wins (do first, each S)
5 (AA default), 9 (dust mote sprite), 10 (stray line/streak), 6 (clipboard brightness/size), 3 (spruce painterly + near fade),
15 (tide digits), texture dedupe, merge the two `licences.md` sections, re-bake the three interior GI files.

### Biggest payoff, needs a decision
1, 2, 4, 8 together change the average frame more than any prop work. 2 and 11 have **no owner today** (terrain and water);
propose one "environment" session for terrain + water + sky, since `art_direction.md` says the sky sets the palette and those
three share it.

## 5. What is already good (keep it)
- Dusk/golden-hour sky and sea (`r23`, `r02`, `r00`): colour script matches the art direction, strong silhouette, soft grain/vignette.
- Golden grass with rim light (`r21`, `r22`) and the exterior cottage facade (`r22`: shutters, trim, lantern).
- Watch room (`r12`): stone, spiral stair with cast shadows, locker, a clear warm pool.
- Title screen composition and type, UI amber use (about 5%), diegetic HUD.
- Storm sky and rain streaks (`r30`) mood.

## 6. Risks and unknowns
- Everything above is one still per vantage at default quality on software rendering. SDFGI/SSIL/SSR (High) and the baked VoxelGI were not exercised visually; stale GI bake may darken or mis-light new dressing.
- No sea-cave interior frame; no close inspection of highlight on adopted GLBs (interactable glow). Tests pass but do not look at them.
- Performance is unknown: triangle budgets pass, but volumetric fog + SSR + VoxelGI + MSAA 4x on top of dust and shafts has not been run on a GPU or Steam Deck profile.
- Merge quality: the generated scenes were regenerated, not hand-merged; the rope_coil choice and the licences layout were arbitrary (the cottage version won).
- Painterly-shader changes (item 1, 3, 7) will ripple through every material; they need a before/after shot set to avoid regressions.
- Parallel sessions will keep regenerating the same scene files; the next merge will conflict again unless interiors are regenerated once, after all art lands.

## 7. Status after the fix pass (this branch)

Tests: 825 checks, 0 failures after the fixes. Re-rendered only r10, r21 (cottage, golden lighthouse); everything else is code-verified, not visually re-checked.

| # | Item | Status |
|---|---|---|
| 1 | Shiny rocks | **Not fixed.** A matte roughness floor (0.6 for non-metals) went into `art/painterly_surface.gdshaderinc` but the rocks in r21 look the same: the sheen is not coming from roughness. Needs a look at rim light and `spec_strength` in `art/painterly_prop.gdshader` for rock materials, plus the shape work. |
| 2 | Terrain | Left to `claude/art-terrain-water` (terrain layers, path, frost). |
| 3 | Spruce | Partly: cut-out foliage now matte, muted and dither-fades near the lens (`art/prop_loader.gd`). The near-camera leaf cards in r21 are still large; verify the fade actually fires on the spruce. Not made fully painterly. |
| 4 | Night | Left to `claude/art-terrain-water` (moon key, rim, stars, beam). |
| 5 | AA | **Reverted.** MSAA 2x as the default blurred the whole frame in the software renderer and FXAA was not the cause. Defaults are unchanged; needs a real-GPU check before changing them. |
| 6 | Clipboard | Done: paper emission 0.55 to 0.3, held lower and slightly further. Still large; a design call for the interaction owner. |
| 7 | Dirty walls | Done for plaster, cool plaster and wainscot (less damp patch and cavity dirt); r10 reads cleaner. Lantern roof and the texture repaint remain with the textures branch. |
| 8 | Cottage orange | Done: indoor ambient cool slate (`INDOOR_AMBIENT` 56607c, energy 0.4), window spill 2.0 to 2.8. r10 now has a cool/warm split. |
| 9 | Dust motes | Done: soft round sprite, fades near the lens. Not seen in motion. |
| 10 | Stray artefacts | Orange rain streak fixed (rain is now unlit). The thin dark line in r23 is **not found** (not the cable, hydrophone or bell buoy code). |
| 11 | Storm sea | Left to `claude/art-terrain-water`. |
| 12-15 | Wreck/scree, lens room hero, boat dressing, pier tide digits | Not done (Blender prop and scene work). |
| - | Housekeeping | GI re-baked for all three interiors; licences sections unified. Texture dedupe not done (kept, they are tiny and shared by import paths). |
