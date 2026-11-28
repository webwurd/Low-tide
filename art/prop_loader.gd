class_name PropLoader
## Hybrid art hook. Every generated model in a scene is a MeshInstance3D
## tagged with meta "prop" = its asset name. If an artist drops
## res://assets/models/<name>.glb into the project, that model replaces the
## generated one at load time (same transform), with no code or scene edits.
## Models pulled by tools/fetch_models.sh can ask to be repainted with one of
## the painterly materials ("restyle" in assets/library/manifest.json, kept in
## lock.json) so a library model matches the art direction.

const MODELS := "res://assets/models/"
const LIBRARY_LOCK := "res://assets/library/lock.json"
static var _restyle := {}
static var _lock_read := false

## Painterly material key a library model asked for, or "".
static func restyle_for(prop: String) -> String:
	if not _lock_read:
		_lock_read = true
		if FileAccess.file_exists(LIBRARY_LOCK):
			var v: Variant = JSON.parse_string(FileAccess.get_file_as_string(LIBRARY_LOCK))
			if v is Dictionary:
				for k in v:
					if v[k] is Dictionary and str(v[k].get("restyle", "")) != "":
						_restyle[k] = str(v[k]["restyle"])
	return _restyle.get(prop, "")

static func _repaint(n: Node, mat: Material) -> void:
	if n is MeshInstance3D:
		(n as MeshInstance3D).material_override = mat
	for c in n.get_children():
		_repaint(c, mat)

static func apply_overrides(root: Node) -> void:
	var stack: Array[Node] = [root]
	while not stack.is_empty():
		var n: Node = stack.pop_back()
		for c in n.get_children():
			stack.append(c)
		if n is MeshInstance3D and n.has_meta("prop"):
			var glb: String = MODELS + str(n.get_meta("prop")) + ".glb"
			if ResourceLoader.exists(glb):
				var scene: PackedScene = load(glb)
				var inst := scene.instantiate() as Node3D
				inst.name = n.name + "_art"
				inst.transform = (n as Node3D).transform
				var key := restyle_for(str(n.get_meta("prop")))
				if key != "" and ResourceLoader.exists("res://assets/materials/%s.tres" % key):
					_repaint(inst, load("res://assets/materials/%s.tres" % key))
				n.get_parent().add_child(inst)
				(n as MeshInstance3D).visible = false
