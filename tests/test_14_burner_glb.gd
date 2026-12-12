extends "res://tests/test_case.gd"
## The authored lantern burner (lantern_burner.glb): the lamp still lights and goes dark by swapping the game's lamp
## material on the burner's mantle surface.

func run() -> void:
	print("== authored lamp burner")
	var main = t.shared.get("main")
	var lit_mat: Material = load("res://assets/materials/lamp_lit.tres")
	var off_mat: Material = load("res://assets/materials/lamp_off.tres")
	var lantern: Node = main.interiors.get_child(2)
	var art: Node = lantern.get_node_or_null("Burner_art")
	ok(art != null, "the lantern room shows the authored burner (Burner_art beside the hidden factory mesh)")
	if art == null:
		return
	var count_with := func(mat: Material) -> int:
		var n := 0
		for mi in art.find_children("*", "MeshInstance3D", true, false):
			var inst := mi as MeshInstance3D
			for i in inst.mesh.get_surface_count():
				if inst.get_surface_override_material(i) == mat:
					n += 1
		return n
	main.interiors.set_lamp(true)
	ok(count_with.call(lit_mat) >= 1 and count_with.call(off_mat) == 0, "lamp lit: the burner's mantle takes the lit material")
	main.interiors.set_lamp(false)
	ok(count_with.call(off_mat) >= 1 and count_with.call(lit_mat) == 0, "lamp dark: the mantle goes back to the off material")
	main.interiors.set_lamp(true)
	main.interiors.set_lamp(false)
	ok(count_with.call(off_mat) >= 1, "swapping repeatedly keeps one mantle surface that tracks the state")
