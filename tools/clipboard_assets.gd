class_name ClipboardAssets
## The morning checklist clipboard, built in code. No usable CC0 clipboard
## was found on OpenGameArt or GitHub raw, the libraries reachable from the
## build containers (docs/model_library.md).
##
##   scenes/props/clipboard.tscn       held form, root "Clipboard":
##       Board          MeshInstance3D  hardboard, nickel spring clip, sheets underneath
##       Paper          MeshInstance3D  the top sheet: ONE surface, material slot 0
##                                      ("paper_clipboard"), UV 0..1 with u left->right
##                                      and v top->bottom, A4 (21 x 29.7 cm)
##       Pen            MeshInstance3D  ballpoint tucked under the clip's lip
##       HangLoop       MeshInstance3D  twine loop through the clip (hidden when held)
##       GripPoint      Marker3D        where HandRig's "palm" bone goes, left hand
##       GripPointRight Marker3D        the same for a right hand
##       HangPoint      Marker3D        top of the loop, what rests on a hook
##   scenes/props/clipboard_hung.tscn  hung form: "Hook" on the wall plane z = 0
##       (room side +Z, origin = the hook's wall plate) and a "Clipboard" hanging
##       from it by its loop, leaning back against the wall.
##
## Clipboard space: metres at life size, board in the XY plane, paper facing
## +Z, clip at the top (+Y), origin at the centre of the board's front face.
## Held in the viewmodel, the hand's 1.5x scale applies (31 x 45 cm on screen).

const SCENES := "res://scenes/props/"

const BOARD := Vector3(0.230, 0.320, 0.0055)
const PAPER := Vector2(0.210, 0.297)
const PAPER_TOP := 0.149                 # the paper's top edge (under the clip)
const PAPER_Z := 0.0009                  # above the board's front face (sheets underneath)
const CLIP_Y := 0.142                    # centre of the clip's base plate
const ROLL := Vector3(0.0, 0.153, 0.0085)        # hinge roll centre
const LOOP_APEX := Vector3(0.0, 0.205, 0.0070)   # top of the twine hanging loop
## Fraction of the paper, from the top in v, that the clip and pen cover.
const PAPER_CLIP_V := 0.17

## The board rests on the left palm, its left edge in the thumb web, the thumb
## over the front face; centred forward of the palm. In the palm bone's frame
## (origin at the wrist joint; fingers -Z, palm +Y): clipboard +X -> +X,
## +Y (up) -> -Z (away from the body), +Z (paper) -> +Y.
const HOLD_BASIS := Basis(Vector3(1, 0, 0), Vector3(0, 0, -1), Vector3(0, 1, 0))
const HOLD_LEFT := Vector3(0.0990, 0.0325, -0.165)
const HOLD_RIGHT := Vector3(-0.0990, 0.0325, -0.165)

static func build_all() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(SCENES))
	var su: GDScript = load("res://tools/scene_util.gd")
	var bm: Mesh = su.kit_mesh(_board(), "clipboard")
	var pm: Mesh = su.kit_mesh(_paper(), "clipboard_paper", false)
	var nm: Mesh = su.kit_mesh(_pen(), "clipboard_pen")
	var lm: Mesh = su.kit_mesh(_loop(), "clipboard_loop", false)
	var hm: Mesh = su.kit_mesh(_hook(), "clipboard_hook")
	su.save_scene(make_clipboard(bm, pm, nm, lm, false), SCENES + "clipboard.tscn")
	var hung := Node3D.new()
	hung.name = "ClipboardHung"
	var h := MeshInstance3D.new()
	h.name = "Hook"
	h.mesh = hm
	hung.add_child(h)
	var c := make_clipboard(bm, pm, nm, lm, true)
	c.transform = hang_transform()
	hung.add_child(c)
	su.save_scene(hung, SCENES + "clipboard_hung.tscn")

static func make_clipboard(board_mesh: Mesh, paper_mesh: Mesh, pen_mesh: Mesh, loop_mesh: Mesh, loop_visible: bool) -> Node3D:
	var root := Node3D.new()
	root.name = "Clipboard"
	for pair in [["Board", board_mesh, true], ["Paper", paper_mesh, true], ["Pen", pen_mesh, true], ["HangLoop", loop_mesh, loop_visible]]:
		var mi := MeshInstance3D.new()
		mi.name = pair[0]
		mi.mesh = pair[1]
		mi.visible = pair[2]
		root.add_child(mi)
	for g in [["GripPoint", HOLD_LEFT], ["GripPointRight", HOLD_RIGHT]]:
		# The palm bone's frame expressed in clipboard space.
		var m := Marker3D.new()
		m.name = g[0]
		m.transform = Transform3D(HOLD_BASIS, g[1]).affine_inverse()
		root.add_child(m)
	var hp := Marker3D.new()
	hp.name = "HangPoint"
	hp.position = LOOP_APEX
	root.add_child(hp)
	return root

## Centre line of the hook's arm (wall plate at z = 0, room side +Z).
static func hook_path() -> PackedVector3Array:
	var path := PackedVector3Array()
	for i in 9:
		var t := float(i) / 8.0
		var a := t * PI * 0.62
		path.append(Vector3(0, -0.006 - 0.012 * sin(a) + 0.020 * t * t, 0.004 + 0.032 * sin(a * 0.85)))
	return path

## The crook of the hook, the lowest point of the arm, where a loop settles.
static func hook_seat() -> Vector3:
	var best := Vector3(0, INF, 0)
	for p in hook_path():
		if p.y < best.y:
			best = p
	return best

## Where the clipboard sits in the hung scene: the loop's apex on top of the
## hook's crook, and the bottom edge of the board's back against the wall.
static func hang_transform() -> Transform3D:
	var seat := hook_seat() + Vector3(0, 0.0034 + 0.0015, 0)
	var d := LOOP_APEX - Vector3(0.0, -BOARD.y * 0.5, -BOARD.z)
	var ang := 0.0
	for i in 30:
		var f := d.y * sin(ang) + d.z * cos(ang) - seat.z
		var df := d.y * cos(ang) - d.z * sin(ang)
		ang -= f / df
	var b := Basis(Vector3.RIGHT, ang)
	return Transform3D(b, seat - b * LOOP_APEX)

# --- meshes ------------------------------------------------------------------

static func _rounded_rect(w: float, h: float, r: float, seg := 5) -> PackedVector2Array:
	var p := PackedVector2Array()
	var cs := [Vector2(w * 0.5 - r, h * 0.5 - r), Vector2(-w * 0.5 + r, h * 0.5 - r),
		Vector2(-w * 0.5 + r, -h * 0.5 + r), Vector2(w * 0.5 - r, -h * 0.5 + r)]
	for k in 4:
		for s in seg + 1:
			var a := PI * 0.5 * k + PI * 0.5 * s / seg
			p.append(cs[k] + Vector2(cos(a), sin(a)) * r)
	return p

static func _board() -> MeshKit:
	var k := MeshKit.new()
	# Hardboard with rounded corners; front face at z = 0.
	k.push(Transform3D(Basis(), Vector3(0, 0, -BOARD.z * 0.5)))
	k.extrude("hardboard", _rounded_rect(BOARD.x, BOARD.y, 0.013), BOARD.z)
	k.pop()
	# A few sheets under the top one, slightly askew, their edges catching light.
	k.tint = Color(0.92, 0.9, 0.85)
	k.push(Transform3D(Basis(Vector3.BACK, 0.012), Vector3(0.002, -0.0015, 0.00045)))
	k.box("linen", Vector3(PAPER.x, PAPER.y, 0.0007), Vector3(0, PAPER_TOP - PAPER.y * 0.5, 0), 0.0003)
	k.pop()
	k.tint = Color(0.86, 0.84, 0.78)
	k.push(Transform3D(Basis(Vector3.BACK, -0.008), Vector3(-0.0025, -0.003, 0.0002)))
	k.box("linen", Vector3(PAPER.x, PAPER.y, 0.0004), Vector3(0, PAPER_TOP - PAPER.y * 0.5, 0), 0.0002)
	k.pop()
	# Nickel spring clip: riveted base plate, hinge roll, arched lever with a lip.
	k.tint = Color(1, 1, 1)
	k.box("nickel", Vector3(0.104, 0.028, 0.0022), Vector3(0, CLIP_Y + 0.003, 0.0016), 0.0009, 1)
	for x in [-0.036, 0.036]:
		k.push(Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(x, CLIP_Y - 0.002, 0.0027)))
		k.cylinder("nickel", 0.0028, 0.0024, 0.0012, 8)
		k.pop()
	# Roll along X (the cylinder's +Y turned onto +X), centred.
	k.push(Transform3D(Basis(Vector3.BACK, -PI * 0.5), Vector3(-0.046, ROLL.y, ROLL.z)))
	k.cylinder("nickel", 0.0036, 0.0036, 0.092, 10)
	k.pop()
	# Lever: side profile in (clipboard y, clipboard z), extruded along X.
	var lever := PackedVector2Array([
		Vector2(0.155, 0.0118), Vector2(0.150, 0.0128), Vector2(0.138, 0.0112), Vector2(0.126, 0.0062),
		Vector2(0.117, 0.0022), Vector2(0.112, 0.0016), Vector2(0.1115, 0.0004), Vector2(0.1135, 0.0004),
		Vector2(0.118, 0.0008), Vector2(0.126, 0.0044), Vector2(0.137, 0.0094), Vector2(0.149, 0.0108), Vector2(0.154, 0.0100)])
	if Geometry2D.is_polygon_clockwise(lever):
		lever.reverse()
	# Polygon X -> clipboard Y, polygon Y -> clipboard Z, extrusion Z -> clipboard X.
	k.push(Transform3D(Basis(Vector3(0, 1, 0), Vector3(0, 0, 1), Vector3(1, 0, 0)), Vector3.ZERO))
	k.extrude("nickel", lever, 0.086)
	k.pop()
	return k

static func _paper() -> MeshKit:
	var k := MeshKit.new()
	var nx := 4
	var ny := 6
	var verts := PackedVector3Array(); var norms := PackedVector3Array(); var uvs := PackedVector2Array(); var idx := PackedInt32Array()
	for j in ny + 1:
		for i in nx + 1:
			var u := float(i) / nx
			var v := float(j) / ny
			# A faint lift toward the free bottom corners (paper is never dead flat).
			var lift := 0.0012 * pow(v, 3.0) * (0.6 + 0.4 * absf(u * 2.0 - 1.0))
			verts.append(Vector3(-PAPER.x * 0.5 + u * PAPER.x, PAPER_TOP - v * PAPER.y, PAPER_Z + lift))
			norms.append(Vector3(0, 0, 1))
			uvs.append(Vector2(u, v))
	for j in ny:
		for i in nx:
			var a := j * (nx + 1) + i
			var b := a + 1
			var c := a + nx + 2
			var d := a + nx + 1
			# Clockwise seen from +Z: (b-a)x(c-a) points away from the normal.
			idx.append_array([a, b, c, a, c, d])
	k.emit("paper_clipboard", verts, norms, idx, PackedColorArray(), uvs)
	return k

static func _pen() -> MeshKit:
	var k := MeshKit.new()
	# A plain blue ballpoint lying across the sheet just under the clip's lip.
	k.push(Transform3D(Basis(Vector3.BACK, -PI * 0.5), Vector3(-0.067, 0.1055, PAPER_Z + 0.0046)))
	k.cylinder("enamel_blue", 0.0045, 0.0042, 0.118, 10)
	k.lathe("brass", PackedVector2Array([Vector2(0.0042, 0.118), Vector2(0.0030, 0.128), Vector2(0.0008, 0.1335), Vector2(0.0, 0.134)]), 10, true)
	k.lathe("enamel_blue", PackedVector2Array([Vector2(0.0, -0.002), Vector2(0.0047, -0.0015), Vector2(0.0047, 0.0)]), 10)
	k.pop()
	k.tint = Color(0.8, 0.8, 0.85)
	k.box("nickel", Vector3(0.034, 0.004, 0.0016), Vector3(-0.050, 0.1055, PAPER_Z + 0.0096), 0.0006)   # pocket clip
	return k

## Twine loop tied through the clip's roll: what hangs on the hook.
static func _loop() -> MeshKit:
	var k := MeshKit.new()
	var path := PackedVector3Array()
	for i in 15:
		var a := lerpf(-1.0, 1.0, float(i) / 14.0)
		var up := 1.0 - a * a
		path.append(Vector3(0.030 * a, ROLL.y + (LOOP_APEX.y - ROLL.y) * up, lerpf(ROLL.z, LOOP_APEX.z, up)))
	k.tube("rope", path, 0.0015, 6)
	for x in [-0.030, 0.030]:
		k.push(Transform3D(Basis(Vector3.BACK, -PI * 0.5), Vector3(x - 0.004, ROLL.y, ROLL.z)))
		k.cylinder("rope", 0.0048, 0.0048, 0.008, 8)      # the knot round the roll
		k.pop()
	return k

static func _hook() -> MeshKit:
	var k := MeshKit.new()
	# Cast-iron coat hook: a wall plate with two screws, an arm out and up.
	k.box("iron", Vector3(0.026, 0.060, 0.006), Vector3(0, 0.008, 0.003), 0.0022, 1)
	for y in [0.028, -0.012]:
		k.push(Transform3D(Basis(Vector3.RIGHT, PI * 0.5), Vector3(0, y, 0.006)))
		k.cylinder("brass", 0.0028, 0.0024, 0.0012, 8)
		k.pop()
	var path := hook_path()
	k.tube("iron", path, 0.0034, 8)
	k.push(Transform3D(Basis(), path[path.size() - 1]))
	k.lathe("iron", PackedVector2Array([Vector2(0.0, -0.0042), Vector2(0.0042, -0.002), Vector2(0.0042, 0.002), Vector2(0.0, 0.0042)]), 8, true)
	k.pop()
	return k
