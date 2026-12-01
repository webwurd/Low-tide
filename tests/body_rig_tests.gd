extends SceneTree
## Checks for Arthur's body rig (tools/blender/characters/arthur.py). Standalone:
##   godot --headless -s tests/body_rig_tests.gd [-- path/to/arthur.glb]
## Looks for assets/models/arthur.glb (once adopted), then build/blender/arthur/arthur.glb
## (tools/blender/build_character.sh arthur). Skips, and passes, when neither exists, so
## the suite stays green on a checkout that has not built the character.

const PARTS := ["BodyHead", "BodyArms", "BodyTorso", "BodyLegs", "CoatSkirt", "Collar", "Cap", "Buttons", "Eyes"]
const MAX_TRIS := 14000
const HEIGHT := 1.83
const EYE := 1.72

var checks := 0
var fails := 0

func ok(c: bool, msg: String) -> void:
	checks += 1
	if not c:
		fails += 1
		print("FAIL: ", msg)

func _init() -> void:
	var args := Array(OS.get_cmdline_user_args())
	var path := ""
	for p in (args + ["res://assets/models/arthur.glb", "res://build/blender/arthur/arthur.glb"]):
		if FileAccess.file_exists(p):
			path = p
			break
	if path == "":
		print("body rig: no arthur.glb found (build it with tools/blender/build_character.sh arthur); skipped")
		print("body rig: 0 checks, 0 failures")
		quit(0)
		return
	var doc := GLTFDocument.new()
	var st := GLTFState.new()
	var err := doc.append_from_file(ProjectSettings.globalize_path(path) if path.begins_with("res://") else path, st)
	ok(err == OK, "arthur.glb loads")
	if err == OK:
		var scene := doc.generate_scene(st)
		_check(scene)
		scene.free()
	print("body rig: %d checks, %d failures" % [checks, fails])
	quit(1 if fails > 0 else 0)

func _find(n: Node, cls: String) -> Array:
	var out := []
	if n.is_class(cls):
		out.append(n)
	for c in n.get_children():
		out.append_array(_find(c, cls))
	return out

func _check(root: Node) -> void:
	var skels := _find(root, "Skeleton3D")
	ok(skels.size() == 1, "exactly one skeleton")
	if skels.is_empty():
		return
	var sk: Skeleton3D = skels[0]
	var prof := SkeletonProfileHumanoid.new()
	var missing := []
	for i in prof.bone_size:
		if sk.find_bone(prof.get_bone_name(i)) < 0:
			missing.append(prof.get_bone_name(i))
	ok(missing.is_empty(), "all %d humanoid profile bones present (missing: %s)" % [prof.bone_size, missing])
	ok(sk.get_bone_count() == prof.bone_size, "skeleton has exactly the profile bones (%d)" % sk.get_bone_count())
	var meshes := {}
	for m in _find(root, "MeshInstance3D"):
		meshes[m.name] = m
	var absent := []
	for p in PARTS:
		if not meshes.has(p):
			absent.append(p)
	ok(absent.is_empty(), "part meshes present (absent: %s)" % [absent])
	var tris := 0
	var skinned := true
	var top := -INF
	var low := INF
	for m: MeshInstance3D in meshes.values():
		skinned = skinned and m.skin != null
		for s in m.mesh.get_surface_count():
			var arr := m.mesh.surface_get_arrays(s)
			tris += (arr[Mesh.ARRAY_INDEX].size() if arr[Mesh.ARRAY_INDEX] != null else arr[Mesh.ARRAY_VERTEX].size()) / 3
		var bb := m.mesh.get_aabb()
		top = maxf(top, bb.end.y)
		low = minf(low, bb.position.y)
	ok(skinned, "every part is skinned to the skeleton")
	ok(tris > 5000 and tris <= MAX_TRIS, "triangle budget holds (%d, max %d)" % [tris, MAX_TRIS])
	ok(absf((top - low) - HEIGHT) < 0.12, "height about %.2f m (%.2f)" % [HEIGHT, top - low])
	ok(absf(low) < 0.06, "feet at the origin (lowest %.3f)" % low)
	var head := sk.find_bone("Head")
	var eye_y := sk.get_bone_global_rest(sk.find_bone("LeftEye")).origin.y
	ok(head >= 0 and absf(eye_y - EYE) < 0.06, "eyes at %.2f m, the player's EYE (%.3f)" % [EYE, eye_y])
	var hips := sk.get_bone_global_rest(sk.find_bone("Hips")).origin
	ok(hips.y > 0.8 and hips.y < 1.1, "hips at a human height (%.2f)" % hips.y)
	var lx := sk.get_bone_global_rest(sk.find_bone("LeftUpperLeg")).origin.x
	ok(lx > 0.0, "his left is +X (%.3f), model faces +Z" % lx)
