extends SceneTree
## Bakes the VoxelGI data of the interior scenes (res://scenes/interiors/<room>_gi.res) and re-saves the scenes.
## Needs a (software) Vulkan renderer: use tools/bake_interior_gi.sh. Authored GLB props are swapped in first,
## exactly as the game does, so the voxels match what the player sees.
##   tools/bake_interior_gi.sh [Cottage WatchRoom LanternRoom]

func _initialize() -> void:
	_run.call_deferred()

func _run() -> void:
	var rooms: Array = OS.get_cmdline_user_args()
	if rooms.is_empty():
		rooms = ["Cottage", "WatchRoom", "LanternRoom"]
	for room in rooms:
		var path := "res://scenes/interiors/%s.tscn" % room
		var inst: Node3D = (load(path) as PackedScene).instantiate()
		root.add_child(inst)
		PropLoader.apply_overrides(inst)
		for i in 3:
			await process_frame
		var gi := inst.get_node_or_null("VoxelGI") as VoxelGI
		if gi == null:
			push_error("%s has no VoxelGI node: run tools/build_assets.sh assets first" % room)
			quit(1)
			return
		gi.data = null
		gi.bake(inst)
		var data := gi.data
		if data == null:
			push_error("%s: bake produced no data" % room)
			continue
		var out := "res://scenes/interiors/%s_gi.res" % String(room).to_snake_case()
		# Inside its volume a VoxelGI replaces the flat indoor ambient fill, so the data has to carry that fill itself.
		data.energy = 3.0
		data.propagation = 0.8
		data.bias = 1.5
		data.normal_bias = 0.8
		data.interior = true
		data.take_over_path(out)
		var err := ResourceSaver.save(data, out, ResourceSaver.FLAG_COMPRESS)
		var bytes := FileAccess.get_file_as_bytes(out).size()
		print("baked %s: save=%d, %d bytes (%.2f MB)" % [out, err, bytes, bytes / 1048576.0])
	quit(0)
