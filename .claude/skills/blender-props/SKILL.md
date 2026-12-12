---
name: blender-props
description: Build a game prop (furniture, instrument, tool, clutter) as a real 3D model with Blender's Python module, export it as GLB, and review it in Godot beside the factory model before it goes in. Use for any "make this prop look better / replace this model" task in Low Tide, interiors first. Free, offline, no AI-generation service.
---

# Blender props for Low Tide

Props that need to look hand-made (the barometer, radio, stove, lamps, books, bed) are built
by a small Python script per prop, using Blender as a library (`bpy`), and exported as
`<name>.glb`. The game already swaps a GLB in for the generated model of the same name
(`art/prop_loader.gd`). The reference prop is `tools/blender/props/barometer.py`.

**Why this and not an AI generator:** it needs no key, no credits and no network, the result is
ours (no licence or Steam AI-disclosure question), and every prop can be changed after review
by editing a script. AI-generated meshes (CellCog, Meshy, ...) are not used unless the user
asks for them in this session; if they do, treat the mesh as a rough reference and re-skin it.
Never install third-party Blender add-ons or MCP servers: they run unguarded generated Python.

## Setup (once per container, about a minute)

```bash
tools/blender/setup.sh        # venv at /tmp/bpy-venv with bpy 5.x, Pillow, numpy
```

## The loop (one prop at a time, never batch)

1. **Look first.** Read the factory version in `tools/prop_assets.gd` (and where it is placed in
   `tools/interior_assets.gd`) for size, origin, orientation and which parts move or glow.
   Keep its origin and facing so the GLB drops in without moving. Look at real references for
   the object (shape, wear, materials) before modelling.
2. **Write `tools/blender/props/<name>.py`**, copying the structure of `barometer.py`:
   `K.begin(out, font)`, textures, materials, parts via the helpers in
   `tools/blender/prop_kit.py` (`lathe`, `torus`, `box`, `cyl`, `uv_box`, `uv_round`,
   `uv_planar`, `finish`, `mat_image`, `mat_plain`, `export_glb`).
3. **Build and review-render it:**
   ```bash
   tools/blender/build_prop.sh <name> [floor|wall]    # -> build/blender/<name>/
   ```
   This builds the GLB, runs a Godot import, and renders `review_front.png`,
   `review_three_quarter.png`, `review_close_glb.png` (+ `review_close_factory.png`) with the
   factory model beside it. It prints triangles and the GLB's node names.
4. **Look at the images yourself first** (Read tool) and fix what is wrong: floating parts,
   flipped faces, mirrored or stretched textures, wrong scale, unreadable detail. Rebuild until
   you would accept it.
5. **Show the user** (SendUserFile the front, three-quarter and close-up) and say honestly what
   you are not happy with. **Wait for approval before the next prop.**
6. **Adopt only what is approved:** copy the GLB to `assets/models/<name>.glb`, let Godot import
   it (`godot --headless --import`, commit the new `.glb.import`), keep the script in
   `tools/blender/props/`, and run `SKIP_DOTNET=1 tools/run_all_tests.sh`. Check the prop's
   interaction highlight still works (see "In-game integration" below).

## Model conventions

- **Axes and units:** author in glTF/Godot space: +Y up, front faces +Z, 1 unit = 1 m. The kit
  rotates into Blender space when it writes each mesh. Origin matches the factory model (floor
  props: centre of the base; wall props: the mounting point on the wall plane at z = 0).
- **Size:** match the factory model's footprint (a prop must still fit its place and collider).
- **Budget:** props 300-1,500 triangles, hero props (anything the player interacts with up
  close) up to about 3,000. The barometer is 2,036. `build_prop.sh` prints the count.
- **Look:** medium detail, soft bevels (a 0.003-0.006 m bevel catches the light), chunky readable
  shapes, hand-painted surface variation, slightly worn. Not low-poly facets, not photoreal.
  Palette follows `docs/art_direction.md`: muted, warm light and cool shadow, no saturated
  orange wood (the barometer's wood is already at the upper limit).
- **Moving parts** (needles, lids, handles, dials, hanging cords) are separate objects pivoting
  at their own origin, so the game can rotate them. Name parts plainly (`Needle`, `Lid`).
- **Textures:** painted procedurally with numpy/Pillow in the prop script (no downloads), 512 px
  for wood and plain surfaces, up to 1024 px for a dial or label. Embedded in the GLB.
  Only real printed text, set in the project fonts under `assets/fonts` (SIL OFL, fine to embed).
  No baked lighting; a light touch of vertex colour for edge wear is fine.
- **Materials:** few per prop (the barometer has 5). Plain metals are `mat_plain` (metallic 1,
  roughness 0.3-0.5); everything with a pattern is `mat_image`.
- **Glow:** emissive parts (a lit dial, a lamp) need an emissive material in the GLB; the
  factory models have them and the player notices when they vanish.

## In-game integration (read before adopting)

`PropLoader.apply_overrides` hides the generated `MeshInstance3D` and adds the GLB as a sibling
named `<mesh>_art`. Two things follow:

- **Interaction highlight:** `Interactable.highlight_paths` point at the *generated* meshes and
  drive the painterly shader's `highlight` instance uniform. A GLB with plain Blender materials
  does not react, so an adopted interactable prop loses its glow. Until the loader re-skins GLB
  materials with the painterly shader (albedo texture + metal/rough carried over) and points the
  highlight at the `_art` meshes, check the prop in `tests/ui_shots.gd`-style captures and do
  not adopt an interactable prop that has lost its highlight.
- **Restyle lock:** `assets/library/lock.json` can force one painterly material over a GLB
  (`restyle`). That flattens multi-material props, so it is not used for Blender props.

### Material depth (what the lighting and shader now do for your prop)

Nothing extra is required on a prop for these, but know what they read:

- **Surface response** (`art/painterly_surface.gdshaderinc`, used by `painterly_prop.gdshader`): roughness
  varies with the albedo texture's luminance plus world-space gloss/dull patches; convex edges show wear;
  creases and low vertex-AO collect dirt. Edges are found from the interpolated normal, so **bevel your
  edges (`bevel=` in `finish`) and use smooth shading on rounded parts**: a hard 90 degree flat-shaded
  corner shows no wear and no edge highlight.
- **Vertex-colour AO** is multiplied in when the GLB material uses vertex colour; baking an AO term into
  the vertex colour darkens crevices and also feeds the dirt term. Optional.
- **Roughness / metallic come from the Blender material**: set `rough` and `metal` per material in
  `prop_kit.mat_*`. Metallic is capped at `PropLoader.prop_look["metal_cap"]` (0.8 now that every
  interior has a reflection probe). Real brass or iron can go to 0.7-0.8 with roughness 0.3-0.5.
- **Reflection probe:** each interior scene (`tools/interior_assets.gd`) has one box-projected
  `ReflectionProbe` that renders once at load and ignores the outdoor sky. Props pick it up
  automatically: do not add probes to props. A *new interior* scene needs `_probe(...)` in
  `interior_assets.gd`.
- **Bounce light (VoxelGI):** each interior has a `VoxelGI` baked by `tools/bake_interior_gi.sh` into
  `scenes/interiors/<room>_gi.res` (voxels of the room including `_art` props, so no UV2 / lightmap
  UV is needed, and a prop does not need to be flagged static). After **adding or moving big props or
  changing the room shell, re-run `tools/build_assets.sh assets` then `tools/bake_interior_gi.sh`** and
  commit the `*_gi.res` (under 1 MB each). Small clutter does not need a re-bake.
- **Screen-space reflections** run on Medium and High (Settings > Reflections); nothing for props to do.

## Pitfalls we have hit

- In bpy scripts, `import bpy` **before** `import bmesh` (bmesh is not importable alone).
- `lathe` revolves about the **z** axis; turn it upright (rotate -90 degrees about X) for a
  vertical turning, and check it is not floating in front of the object.
- Faces coplanar where two parts overlap z-fight; make one part a millimetre proud.
- Run the Blender script with `python -I` (isolated) from the venv, never the system Python.
- Run one Godot process per project folder at a time; a stale class cache makes autoloads
  fail to parse ("ScoreSynth not declared"): `godot --headless --import` fixes it.
- Do not commit unrelated `*.import` files that Godot creates for other sessions' files.
- Rendering without a GPU uses lavapipe (`VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json`);
  `build_prop.sh` sets it up. Lighting in the review rig is a test rig, not the game's look.

## Status

Reference prop: `barometer` (script + review pass done; approved by the user as the quality
bar). Not yet adopted into `assets/models/`; adoption waits on the highlight integration above.
Radio: a CellCog-generated GLB was trialled and rejected as too saturated and off-style; it
is not in the repo.
