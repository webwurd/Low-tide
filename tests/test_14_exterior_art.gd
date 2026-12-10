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

	print("== Exterior art: tender GLB")
	var tender: Node3D = main.get("tender")
	var th := tender.get_node_or_null("Hull") as MeshInstance3D if tender != null else null
	ok(th != null and tender.get_child_count() >= 2, "the tender has its generated hull and the GLB beside it")
	var tart: Node = null
	if tender != null:
		for c in tender.get_children():
			if str(c.name).ends_with("_art"):
				tart = c
	ok(tart != null and th != null and not th.visible, "the tender GLB replaces the generated hull")

	print("== Exterior art: lighthouse tower GLB")
	var lh: Node = main.find_child("Lighthouse", true, false)
	var lgen: MeshInstance3D = lh.get_node_or_null("Model") as MeshInstance3D if lh != null else null
	var lart: Node = lh.get_node_or_null("Model_art") if lh != null else null
	ok(lgen != null and lart != null and not lgen.visible, "the lighthouse tower GLB replaces the generated mesh")
	if lart != null:
		var lb := AABB(); var first := true
		for m in lart.find_children("*", "MeshInstance3D", true, false):
			var bb2: AABB = (m as MeshInstance3D).global_transform * (m as MeshInstance3D).get_aabb()
			lb = bb2 if first else lb.merge(bb2)
			first = false
		ok(absf(lb.size.y - 26.3) < 1.5 and lb.size.x > 8.0 and lb.size.x < 9.6, "the tower GLB keeps the factory height and footprint: %s" % str(lb.size))
	ok(lh != null and lh.get_node_or_null("BeamPivot") != null and lh.get_node_or_null("Door") != null, "beam pivot and door interactable are untouched")

	print("== Exterior art: cottage GLB")
	var cot: Node = main.find_child("Cottage", true, false)
	var cgen: MeshInstance3D = cot.get_node_or_null("Model") as MeshInstance3D if cot != null else null
	var cart: Node = cot.get_node_or_null("Model_art") if cot != null else null
	ok(cgen != null and cart != null and not cgen.visible, "the cottage GLB replaces the generated mesh")
	if cart != null:
		var cb := AABB(); var cfirst := true
		for m in cart.find_children("*", "MeshInstance3D", true, false):
			var bb3: AABB = (m as MeshInstance3D).get_aabb()
			cb = bb3 if cfirst else cb.merge(bb3)
			cfirst = false
		ok(cb.size.x > 6.9 and cb.size.x < 8.2 and cb.size.z > 5.3 and cb.size.z < 7.0 and cb.size.y > 6.0 and cb.size.y < 7.2, "the cottage GLB keeps the factory footprint and height: %s" % str(cb.size))
	ok(cot != null and cot.get_node_or_null("PorchLight") != null and cot.get_node_or_null("ChimneySmoke") != null, "porch light and chimney smoke are untouched")

	print("== Exterior art: wreck GLB")
	var wk: Node = main.find_child("Wreck", true, false)
	var wgen: MeshInstance3D = wk.get_node_or_null("Model") as MeshInstance3D if wk != null else null
	var wart: Node = wk.get_node_or_null("Model_art") if wk != null else null
	ok(wgen != null and wart != null and not wgen.visible, "the wreck GLB replaces the generated mesh")
	ok(wk != null and wk.get_node_or_null("Canister") != null and wk.get_node_or_null("UseCanister") != null, "the canister and its interaction are untouched")

	print("== Exterior art: sea cave GLB")
	var sc: Node = main.find_child("SeaCave", true, false)
	var sgen: MeshInstance3D = sc.get_node_or_null("Model") as MeshInstance3D if sc != null else null
	var sart: Node = sc.get_node_or_null("Model_art") if sc != null else null
	ok(sgen != null and sart != null and not sgen.visible, "the sea cave GLB replaces the generated mesh")
	ok(sc != null and sc.get_node_or_null("Buoy") != null and sc.get_node_or_null("UseBuoy") != null and sc.get_node_or_null("Body") != null, "the buoy, its interaction and the collision shapes are untouched")

	print("== Exterior art: shore clutter")
	var cl: Node = main.find_child("Clutter", true, false)
	ok(cl != null, "the shore clutter scene is in the island")
	if cl != null:
		var swapped := 0; var placeholders := 0
		for c in cl.get_children():
			if c is MeshInstance3D and c.has_meta("prop"):
				placeholders += 1
				if cl.get_node_or_null(str(c.name) + "_art") != null and not (c as MeshInstance3D).visible:
					swapped += 1
		ok(placeholders >= 25 and swapped == placeholders, "every clutter item has its GLB swapped in (%d of %d)" % [swapped, placeholders])
		var trap := cl.find_child("lobster_trap_*_art", true, false)
		ok(trap != null and trap.find_child("Laths", true, false) != null, "a lobster trap carries its laths and heads")
