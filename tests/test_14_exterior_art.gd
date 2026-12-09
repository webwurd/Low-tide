extends "res://tests/test_case.gd"
## Blender exterior landmarks (pier, ...). Part of the headless suite; see CLAUDE.md, "Where to add tests".

func run() -> void:
	print("== Exterior art: pier GLB")
	var main: Node3D = t.shared.get("main")
	var model: Node = main.find_child("Pier", true, false)
	var gen: MeshInstance3D = null
	if model != null:
		gen = model.get_node_or_null("Model") as MeshInstance3D
	ok(gen != null, "the pier scene is in the island")
	if gen == null:
		return
	var art := model.get_node_or_null("Model_art")
	ok(art != null and not gen.visible, "the pier GLB replaces the generated mesh")
	if art == null:
		return
	var bb := AABB()
	for m in art.find_children("*", "MeshInstance3D", true, false):
		bb = bb.merge((m as MeshInstance3D).global_transform * (m as MeshInstance3D).get_aabb()) if bb.size != Vector3.ZERO else (m as MeshInstance3D).global_transform * (m as MeshInstance3D).get_aabb()
	ok(absf(bb.size.z - 24.6) < 1.0 and absf(bb.size.x - 3.8) < 0.8, "the pier GLB keeps the deck footprint (3.7 x 24.5 m): %s" % str(bb.size))
	ok(model.get_node_or_null("Body") != null, "the pier collision body is untouched")
