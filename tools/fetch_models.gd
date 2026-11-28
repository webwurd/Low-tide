extends SceneTree
## Pulls ready-made models listed in assets/library/manifest.json into
## assets/models/<name>.glb (see docs/model_library.md). Use the wrapper:
##   tools/fetch_models.sh [--dry-run] [--update] [name ...]
## or directly:
##   godot --headless -s tools/fetch_models.gd -- [--dry-run] [--update] [--manifest <path>] [name ...]
## Exit code: 0 when every entry fetched / up to date / disabled, 1 if any
## was refused or failed.

func _initialize() -> void:
	var scr: GDScript = load("res://tools/model_library.gd")
	if scr == null or not scr.can_instantiate():
		printerr("tools/model_library.gd failed to load")
		quit(2)
		return
	var lib: RefCounted = scr.new()
	var args := OS.get_cmdline_user_args()
	var k := 0
	while k < args.size():
		var a := args[k]
		match a:
			"--dry-run", "-n":
				lib.dry_run = true
			"--update", "-u":
				lib.update = true
			"--manifest":
				k += 1
				lib.manifest_path = args[k]
			_:
				lib.only.append(a)
		k += 1
	print("model library%s: %s" % [" (dry run)" if lib.dry_run else "", lib.manifest_path])
	var res: Dictionary = lib.run()
	var bad := 0
	for nm in res:
		if res[nm].status in ["refused", "error"]:
			bad += 1
	print("%d entries, %d refused or failed" % [res.size(), bad])
	quit(1 if bad > 0 else 0)
