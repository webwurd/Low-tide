extends SceneTree
## Review render for a Blender-built character (tools/blender/characters/<name>.py):
## turnaround in the rest pose, a few poses that exercise every joint chain, and the
## first-person view (camera at the eyes looking down at the body, Head and Arms drawn
## only into the shadow, as the game would).
##   VK_ICD_FILENAMES=/opt/lavapipe/lvp_icd.json xvfb-run -a godot --rendering-driver vulkan \
##     -s tools/blender/render_character.gd -- <outdir> <model.glb>
## Writes <outdir>/review_<view>.png and prints the skeleton (bone count, names) and triangles.
## Bone axes come from Blender: local +Y runs along the bone, +Z is the bone's roll vector
## (forward for limbs and spine, the palm side for fingers), so +X rotation is flexion.

const FP_BACK := 0.16
var skel: Skeleton3D
var model: Node3D
var cam: Camera3D

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	var a := OS.get_cmdline_user_args()
	var out: String = a[0]
	root.size = Vector2i(900, 900)
	var env := Environment.new()
	env.background_mode = Environment.BG_COLOR
	env.background_color = Color(0.20, 0.23, 0.27)
	env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	env.ambient_light_color = Color(0.45, 0.48, 0.62)
	env.ambient_light_energy = 0.8
	env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	var we := WorldEnvironment.new(); we.environment = env; root.add_child(we)
	var sun := DirectionalLight3D.new()
	sun.light_color = Color(1.0, 0.82, 0.62); sun.light_energy = 2.2
	sun.rotation_degrees = Vector3(-38, 35, 0); sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 12.0
	root.add_child(sun)
	var fill := OmniLight3D.new(); fill.light_color = Color(0.5, 0.6, 1.0); fill.light_energy = 0.7
	fill.position = Vector3(-1.5, 1.4, 2.0); fill.omni_range = 7.0; root.add_child(fill)
	var floor := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(8, 8); floor.mesh = pm
	var fm := StandardMaterial3D.new(); fm.albedo_color = Color(0.30, 0.26, 0.22); fm.roughness = 0.95
	floor.material_override = fm; root.add_child(floor)

	var doc := GLTFDocument.new(); var st := GLTFState.new()
	print("glb load err=", doc.append_from_file(a[1], st))
	model = doc.generate_scene(st)
	root.add_child(model)
	skel = model.find_children("*", "Skeleton3D", true, false)[0]
	var names := PackedStringArray()
	for i in skel.get_bone_count():
		names.append(skel.get_bone_name(i))
	print("bones %d: %s" % [skel.get_bone_count(), ", ".join(names)])
	var prof := SkeletonProfileHumanoid.new()
	var missing := PackedStringArray()
	for i in prof.bone_size:
		if skel.find_bone(prof.get_bone_name(i)) < 0:
			missing.append(prof.get_bone_name(i))
	print("humanoid profile bones missing: ", missing)
	var tris := 0
	var parts := PackedStringArray()
	for mi in skel.find_children("*", "MeshInstance3D", true, false):
		var m: Mesh = (mi as MeshInstance3D).mesh
		var t := 0
		for s in m.get_surface_count():
			t += int((m.surface_get_arrays(s)[Mesh.ARRAY_INDEX] as PackedInt32Array).size() / 3)
		tris += t
		parts.append("%s %d" % [mi.name, t])
	print("triangles %d: %s" % [tris, ", ".join(parts)])

	cam = Camera3D.new(); root.add_child(cam); cam.current = true; cam.fov = 32
	var shots := [
		["rest_front", "rest", Vector3(0, 0.95, 4.6), Vector3(0, 0.92, 0)],
		["rest_side", "rest", Vector3(4.6, 0.95, 0), Vector3(0, 0.92, 0)],
		["rest_back_three_quarter", "rest", Vector3(-3.0, 1.3, -3.4), Vector3(0, 0.92, 0)],
		["walk", "walk", Vector3(3.6, 1.1, 2.6), Vector3(0, 0.9, 0)],
		["crouch", "crouch", Vector3(2.8, 1.0, 2.6), Vector3(0, 0.6, 0)],
		["reach", "reach", Vector3(-2.6, 1.5, 3.0), Vector3(0, 1.2, 0.2)],
		["hands_close", "reach", Vector3(-0.15, 1.45, 1.15), Vector3(0.0, 1.38, 0.45)],
		["face_close", "rest", Vector3(0.25, 1.72, 0.95), Vector3(0, 1.7, 0)],
	]
	for s in shots:
		_pose(s[1])
		cam.fov = 32 if not s[0].ends_with("close") else 30
		cam.position = s[2]; cam.look_at(s[3])
		await _shot("%s/review_%s.png" % [out, s[0]])
	# First person: the player's camera is at the eyes (1.72 m), looking down. Head and
	# arms are inside / in front of it; they only cast the shadow (the viewmodel draws the hands).
	_pose("walk")
	for mi in skel.find_children("*", "MeshInstance3D", true, false):
		if mi.name in ["BodyHead", "BodyArms", "Cap", "Eyes", "Collar"]:
			(mi as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_SHADOWS_ONLY
	cam.fov = 65.0
	cam.near = 0.05
	# The body sits FP_BACK behind the camera (the usual first-person trick), so looking
	# down shows the coat front, legs and boots from just in front of the chest rather
	# than the inside of the collar.
	var eye := Vector3(0, 1.72, 0.07 + FP_BACK)
	for pitch in [-50, -72, -88]:
		cam.position = eye
		cam.rotation = Vector3(deg_to_rad(pitch), PI, 0)      # the body faces +Z: look along +Z
		await _shot("%s/review_first_person_%d.png" % [out, absi(pitch)])
	quit(0)

func _shot(path: String) -> void:
	for i in 4:
		await process_frame
	await RenderingServer.frame_post_draw
	root.get_texture().get_image().save_png(path)
	print("saved ", path.get_file())

func _rot(bone: String, x_deg: float, y_deg := 0.0, z_deg := 0.0) -> void:
	var i := skel.find_bone(bone)
	if i < 0:
		push_warning("no bone " + bone)
		return
	var q := Quaternion.from_euler(Vector3(deg_to_rad(x_deg), deg_to_rad(y_deg), deg_to_rad(z_deg)))
	skel.set_bone_pose_rotation(i, skel.get_bone_rest(i).basis.get_rotation_quaternion() * q)

## Moves a bone by a skeleton-space offset (for the hips).
func _move(bone: String, offset: Vector3) -> void:
	var i := skel.find_bone(bone)
	var par := skel.get_bone_parent(i)
	var pb := skel.get_bone_global_rest(par).basis if par >= 0 else Basis()
	skel.set_bone_pose_position(i, skel.get_bone_rest(i).origin + pb.inverse() * offset)

func _fingers(side: String, curl: float, thumb: float) -> void:
	for f in ["Index", "Middle", "Ring", "Little"]:
		_rot(side + f + "Proximal", 80 * curl)
		_rot(side + f + "Intermediate", 100 * curl)
		_rot(side + f + "Distal", 60 * curl)
	_rot(side + "ThumbMetacarpal", 25 * thumb)
	_rot(side + "ThumbProximal", 35 * thumb)
	_rot(side + "ThumbDistal", 30 * thumb)

func _pose(p: String) -> void:
	skel.reset_bone_poses()
	match p:
		"walk":
			_rot("LeftUpperLeg", 28); _rot("LeftLowerLeg", -12); _rot("LeftFoot", -8)
			_rot("RightUpperLeg", -18); _rot("RightLowerLeg", -35); _rot("RightFoot", 15)
			_rot("LeftUpperArm", -22); _rot("RightUpperArm", 26); _rot("RightLowerArm", 18); _rot("LeftLowerArm", 10)
			_rot("Spine", 0, 6); _rot("Chest", 0, 4); _rot("Head", 4)
			_fingers("Left", 0.25, 0.2); _fingers("Right", 0.25, 0.2)
		"crouch":
			_move("Hips", Vector3(0, -0.40, -0.06)); _rot("Spine", 22); _rot("Chest", 12); _rot("Neck", 10); _rot("Head", 15)
			_rot("LeftUpperLeg", 95, 0, -8); _rot("LeftLowerLeg", -125); _rot("LeftFoot", 32)
			_rot("RightUpperLeg", 70, 0, 10); _rot("RightLowerLeg", -110); _rot("RightFoot", 40)
			_rot("LeftUpperArm", 40); _rot("LeftLowerArm", 50); _rot("RightUpperArm", 55); _rot("RightLowerArm", 30)
			_fingers("Left", 0.4, 0.3); _fingers("Right", 0.1, 0.0)
		"reach":
			_rot("RightUpperArm", 75, 0, 15); _rot("RightLowerArm", 25); _fingers("Right", 0.0, 0.0)
			_rot("RightIndexProximal", -5)
			_rot("LeftUpperArm", 55, 0, -10); _rot("LeftLowerArm", 70); _fingers("Left", 1.0, 1.0)
			_rot("Head", 0, -15); _rot("Jaw", 8)
	skel.force_update_all_bone_transforms()
