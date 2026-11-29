# Pulling ready-made models from libraries

The game already swaps in a hand-made model when `assets/models/<name>.glb` sits next to the generated `<name>.res` (`art/prop_loader.gd`). `tools/fetch_models.sh` fills that slot automatically from free model libraries, so you list models once instead of dropping files in one by one.

```bash
tools/fetch_models.sh --dry-run     # what would be fetched or refused; writes nothing
tools/fetch_models.sh               # fetch new or changed entries, convert, import
tools/fetch_models.sh --update      # re-download everything, to notice changed sources
tools/fetch_models.sh crate stove   # only these entries
GODOT=/path/to/godot tools/fetch_models.sh   # if godot is not on PATH
```

It needs `curl`, which ships with macOS, Linux and Windows 10+. It works with any URL your machine can reach. From the cloud containers, only OpenGameArt (`opengameart.org`) and GitHub raw (`raw.githubusercontent.com`) are reachable; Poly Haven, Kenney, Quaternius, Sketchfab, poly.pizza, itch.io, CGTrader and Free3D are blocked there.

## What it does, per manifest entry
1. **Licence gate:**
   - **CC0 and public domain** are fetched.
   - **CC-BY, CC-BY-SA and OGA-BY** are fetched only with `"allow_attribution": true` and an `"author"`, and are credited.
   - **Non-commercial (NC), no-derivatives (ND), the GPL family and unknown licences** are refused.
2. **Download** with curl into `assets/library/.cache/<name>/`. That folder is gitignored, and a `.gdignore` keeps the editor from importing raw files.
3. **Unpack** `.zip` archives and **pick the model**: `"file"` if given, otherwise the first `.glb`, `.gltf`, `.fbx`, `.obj` or `.blend`.
   - `.glb`, `.gltf` and `.fbx` load with Godot's own importers.
   - `.obj` is read with its `.mtl` colours and png/jpg textures.
   - `.blend` is converted if `blender` is on PATH.
   - Other formats (`.dae`, `.3ds`, `.stl`, ...) are reported with a hint to convert them in Blender.
4. **Fix and fit:** `rotate`, then `scale`, then `fit`, then `offset` (see below).
5. **Write** `assets/models/<name>.glb` and run a Godot import, so `PropLoader` uses it the next time the scene loads.
6. **Record** the download's and the output's SHA-256 in `assets/library/lock.json` (commit it), and rewrite the generated "Models from libraries" section of `docs/licences.md`.

Re-runs are idempotent: if an entry's settings, its source hash and its output file are unchanged, it is skipped without any network access. A pinned `sha256` that no longer matches the download is an error, and nothing is written. With `--update`, a changed source is fetched again and reported ("source changed since last fetch").

The tool exits non-zero if any entry was refused or failed.

## Manifest format (`assets/library/manifest.json`)
```json
{ "models": [ { "name": "crate", "source": "https://...", "licence": "CC0", ... } ] }
```
| Key | Required | Meaning |
|---|---|---|
| `name` | yes | Output `assets/models/<name>.glb`. Use the generated prop's name (the `.res` file and the `prop` meta in the scenes) to replace it. |
| `source` | yes | Direct download URL (`https://` or `file://`): a model file or a `.zip`. |
| `licence` | yes | As stated on the source page, e.g. `CC0`, `CC-BY 4.0`. |
| `author`, `page` | for credit | Who to credit, and the human-readable page. Required for attribution licences. |
| `allow_attribution` | no | `true` to accept a CC-BY / BY-SA / OGA-BY model. It is then credited in `docs/licences.md`; also credit it wherever the game lists third-party art. |
| `file` | no | Which file inside the archive to use. |
| `sha256` | no | Pin the download. A mismatch is an error. |
| `rotate` | no | `[x, y, z]` degrees (fixes Z-up or back-to-front exports). |
| `scale` | no | Number or `[x, y, z]` (e.g. `0.01` for centimetres). |
| `fit` | no | `"generated"`: same longest side as the generated `<name>.res`, standing on its base centre. A number: that longest side in metres, standing on the origin. |
| `offset` | no | `[x, y, z]` metres, applied last. |
| `restyle` | no | A painterly material key (`assets/materials/<key>.tres`, e.g. `wood_dark`). `PropLoader` paints the whole model with it, so library models match `docs/art_direction.md` instead of bringing their own PBR look. |
| `enabled` | no | `false` keeps the entry without fetching it. |
| `notes` | no | Free text. |

**Tips:**
- Prefer CC0 sources.
- Check the polygon count against the budgets in `docs/art_direction.md`; the tool prints the triangle count it wrote.
- If a library model's proportions differ from the generated one (a cube for a flat crate), `fit` only matches the longest side; use `scale` for exact control.

## Worked example: the crate
This entry ships in the manifest, disabled so the factory crate stays as it is. It is a CC0 crate by JamesWhite on OpenGameArt, a 12-triangle box modelled in centimetres, with a `.tif` texture that Godot can't load:

```json
{
  "name": "crate",
  "enabled": false,
  "source": "https://opengameart.org/sites/default/files/crate_model_0.zip",
  "file": "crate_model.obj",
  "page": "https://opengameart.org/content/crate",
  "licence": "CC0",
  "author": "JamesWhite",
  "sha256": "183efb68574bc8b0339b07ebc8b8c0b5506cf987101d0415ffc90d1d7a386f04",
  "fit": "generated",
  "restyle": "wood_dark"
}
```

Set `"enabled": true`, then:
```
$ tools/fetch_models.sh --dry-run
  crate            would_fetch https://opengameart.org/sites/default/files/crate_model_0.zip -> res://assets/models/crate.glb (CC0)
$ tools/fetch_models.sh
  crate            fetched     res://assets/models/crate.glb, 12 tris, CC0
$ tools/fetch_models.sh
  crate            up_to_date  res://assets/models/crate.glb
```

- `fit: "generated"` turns the centimetre box into a 0.6 m crate standing where the factory crate stood.
- `restyle` paints it with the game's `wood_dark` material, replacing the missing `.tif`.
- The lock file and `docs/licences.md` record it.

To undo, delete `assets/models/crate.glb` (and its `.import` file) and its `lock.json` entry, or set `enabled` back to `false` and delete the `.glb`.

Tests: `tests/model_library_tests.gd`, in the main suite. They cover the licence policy, OBJ import and winding, fit, glb output, hash pinning, the dry run, idempotency, `--update` and the credits, all offline through `file://` zips.
