class_name ClipboardTests
## Checks for the morning checklist clipboard (tools/clipboard_assets.gd,
## anim/clipboard_prop.gd, anim/poses/hold_clipboard.tres). Called from
## tests/run_tests.gd with the runner `t` (ok / near).

const NODES := ["Board", "Paper", "Pen", "HangLoop", "GripPoint", "GripPointRight", "HangPoint"]

static func run(t) -> void:
	var clip := ClipboardProp.make()
	var hung := ClipboardProp.make_hung()
	t.root.add_child(clip)
	t.root.add_child(hung)
	var have := true
	for n in NODES:
		have = have and clip.get_node_or_null(n) != null and hung.get_node_or_null("Clipboard/" + n) != null
	t.ok(have and hung.get_node_or_null("Hook") is MeshInstance3D, "clipboard scenes load with Board, Paper, Pen, HangLoop, GripPoint(Right), HangPoint (and the Hook)")

	# The paper: its own single surface, UVs covering 0..1, A4, facing +Z.
	var paper := ClipboardProp.paper(clip)
	var pm := paper.mesh
	var arr := pm.surface_get_arrays(0)
	var uv: PackedVector2Array = arr[Mesh.ARRAY_TEX_UV]
	var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var umin := Vector2(INF, INF)
	var umax := Vector2(-INF, -INF)
	for u in uv:
		umin = umin.min(u)
		umax = umax.max(u)
	t.ok(pm.get_surface_count() == 1 and pm.surface_get_material(0) != null and (pm.surface_get_material(0) as Material).resource_path.ends_with("paper_clipboard.tres"),
		"Paper is one surface with its own material slot (paper_clipboard)")
	t.ok(umin.is_equal_approx(Vector2.ZERO) and umax.is_equal_approx(Vector2.ONE), "Paper UVs cover 0..1 (%s .. %s)" % [umin, umax])
	var box := pm.get_aabb()
	t.ok(absf(box.size.x - 0.21) < 0.002 and absf(box.size.y - 0.297) < 0.002, "Paper is A4, 21 x 29.7 cm before the viewmodel's 1.5x (%.3f x %.3f)" % [box.size.x, box.size.y])
	# u runs left to right and v top to bottom (text renders upright).
	var top_left := -1
	for k in v.size():
		if uv[k].is_equal_approx(Vector2.ZERO):
			top_left = k
	var idx: PackedInt32Array = arr[Mesh.ARRAY_INDEX]
	var faces_front := true
	for k in range(0, idx.size(), 3):
		faces_front = faces_front and (v[idx[k + 1]] - v[idx[k]]).cross(v[idx[k + 2]] - v[idx[k]]).z < 0.0
	t.ok(top_left >= 0 and v[top_left].x < box.get_center().x and v[top_left].y > box.get_center().y and faces_front,
		"Paper UV (0,0) is its top-left corner and the sheet faces +Z")
	var tris := 0
	for m in [clip.get_node("Board").mesh, pm, clip.get_node("Pen").mesh]:
		for s in m.get_surface_count():
			tris += (m.surface_get_arrays(s)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3
	t.ok(tris < 1500, "held clipboard is %d triangles (board, paper and pen)" % tris)

	# Hung: the board's back meets the wall at the bottom and never goes through it.
	var c2: Node3D = hung.get_node("Clipboard")
	var hb: Mesh = (c2.get_node("Board") as MeshInstance3D).mesh
	var min_z := INF
	var hv: PackedVector3Array = hb.surface_get_arrays(0)[Mesh.ARRAY_VERTEX]
	for p in hv:
		min_z = minf(min_z, (c2.transform * p).z)
	var hp: Vector3 = c2.transform * (c2.get_node("HangPoint") as Node3D).position
	t.ok(absf(min_z) < 0.0015 and hp.distance_to(ClipboardAssets.hook_seat()) < 0.008, "hung clipboard leans against the wall (min z %.4f) with its loop on the hook" % min_z)

	# Held: the left hand in hold_clipboard, the board on GripPoint.
	var pose := HandPose.named(&"hold_clipboard")
	t.ok(pose != null and pose.joints.has("thumb_1"), "pose hold_clipboard loads from anim/poses/hold_clipboard.tres")
	var hand := HandRig.new(-1.0)
	t.root.add_child(hand)
	hand.set_pose(&"hold_clipboard")
	clip.get_parent().remove_child(clip)
	ClipboardProp.hold_in(hand, clip)
	hand.update_now()
	var ba := clip.get_parent() as BoneAttachment3D
	t.ok(ba != null and ba.bone_name == &"palm" and not (clip.get_node("HangLoop") as Node3D).visible, "hold_in attaches the clipboard to the palm bone (loop hidden)")
	var fit := contact(hand, clip)
	t.ok(fit.inside == 0, "no part of the hand passes through the board (%d vertices inside; deepest contact %.1f mm, the thumb web on the edge)" % [fit.inside, fit.depth * 1000.0])
	t.ok(fit.thumb_front < 0.004 and fit.thumb_in > 0.012, "the thumb rests on the front face, %.1f mm off it, %.0f mm in from the edge" % [fit.thumb_front * 1000.0, fit.thumb_in * 1000.0])
	t.ok(fit.fingers_back < 0.006, "the fingers support the board from below (furthest fingertip %.1f mm under it)" % (fit.fingers_back * 1000.0))
	var g := (clip.get_node("GripPoint") as Node3D).global_transform
	var bone := hand.skeleton.global_transform * hand.skeleton.get_bone_global_pose(hand.skeleton.find_bone("palm"))
	t.ok(g.origin.distance_to(bone.origin) < 0.001, "GripPoint sits on the palm bone once held (%.4f m off; %s vs %s)" % [g.origin.distance_to(bone.origin), g.origin, bone.origin])
	hand.free()
	hung.free()

## How the posed hand meets the board, in clipboard space.
## inside: hand vertices more than 1 mm inside the board (2.5 mm for the thumb
## web, which the edge presses into);
## thumb_front: thumb pad's distance above the paper; thumb_in: how far in from
## the board's thumb-side edge it presses; fingers_back: the furthest of the
## index..ring tips below the board's back.
static func contact(hand: HandRig, clip: Node3D) -> Dictionary:
	var mesh: ArrayMesh = (hand.skeleton.get_node("Hand") as MeshInstance3D).mesh
	var arr := HandTests._skin_arrays(mesh)
	var v := HandTests.skinned(hand, arr)
	var to_clip := clip.global_transform.affine_inverse() * hand.skeleton.global_transform
	var half := Vector2(ClipboardAssets.BOARD.x, ClipboardAssets.BOARD.y) * 0.5
	var back := -ClipboardAssets.BOARD.z
	var front := ClipboardAssets.PAPER_Z
	var inside := 0
	var depth := 0.0
	var bones: PackedInt32Array = arr[Mesh.ARRAY_BONES]
	var web := hand.skeleton.find_bone("thumb_1")
	for i in v.size():
		var q := to_clip * v[i]
		var dx := half.x - absf(q.x)
		var dy := half.y - absf(q.y)
		var dz := minf(q.z - back, front - q.z)
		var d := minf(dx, minf(dy, dz))
		# The board's edge sits in the thumb web, which gives a little (soft tissue).
		var allow := 0.0025 if bones[i * 4] == web else 0.001
		if d > allow:
			inside += 1
			depth = maxf(depth, d)
	var s := 1.0 if hand.side > 0.0 else -1.0
	var tp := to_clip * HandTests._pad(hand, "thumb")
	var res := {"inside": inside, "depth": depth}
	# The pad points sit ~1.5 mm under the skin (fingers) and ~3.5 mm (the thicker thumb pad).
	res.thumb_front = absf(tp.z - front - 0.0035)
	res.thumb_in = half.x - absf(tp.x) if signf(tp.x) == s else -1.0
	var worst := 0.0
	for f in ["index", "middle", "ring"]:
		var q := to_clip * HandTests._pad(hand, f)
		worst = maxf(worst, back - q.z - 0.0015)
	res.fingers_back = worst
	return res
