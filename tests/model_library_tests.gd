class_name ModelLibraryTests
## Offline checks for tools/model_library.gd (the library model fetcher):
## licence policy, OBJ import, fitting, glb output, lock / idempotency, hash
## pinning, dry run and the generated credits. Sources are file:// URLs to a
## zip built here, so no network is needed. Called from tests/run_tests.gd.

const DIR := "user://model_library_test/"

static func run(t) -> void:
	_rm(DIR)
	var pol := {"CC0": "ok", "CC0 1.0": "ok", "Public domain": "ok", "CC-BY 4.0": "attribution", "CC-BY-SA 3.0": "attribution",
		"OGA-BY 3.0": "attribution", "CC-BY-NC 4.0": "refuse", "CC-BY-ND 4.0": "refuse", "GPL 3.0": "refuse",
		"LGPL 2.1": "refuse", "": "refuse", "All rights reserved": "refuse"}
	var pol_ok := true
	for k in pol:
		pol_ok = pol_ok and ModelLibrary.licence_policy(k) == pol[k]
	t.ok(pol_ok, "licence policy: CC0/PD fetched, CC-BY/BY-SA/OGA-BY need credit, NC/ND/GPL/unknown refused")
	t.ok(ModelLibrary.entry_hash({"a": 1, "b": [1, 2]}) == ModelLibrary.entry_hash({"b": [1, 2], "a": 1}), "entry hash ignores key order")

	# Fixture: a 200 x 100 x 100 cm box with a material, zipped.
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(DIR + "src"))
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(DIR + "models"))
	_write(DIR + "src/box.obj", _box_obj())
	_write(DIR + "src/box.mtl", "newmtl red\nKd 0.8 0.2 0.1\n")
	var zip := DIR + "src/box.zip"
	_zip(zip, {"box.obj": DIR + "src/box.obj", "box.mtl": DIR + "src/box.mtl"})
	var url := "file://" + ProjectSettings.globalize_path(zip)

	# The OBJ reader keeps Godot's clockwise front faces.
	var obj := ModelLibrary.parse_obj(DIR + "src/box.obj")
	var mi: MeshInstance3D = obj.get_child(0)
	var arr := mi.mesh.surface_get_arrays(0)
	var v: PackedVector3Array = arr[Mesh.ARRAY_VERTEX]
	var n: PackedVector3Array = arr[Mesh.ARRAY_NORMAL]
	var wind_ok := v.size() == 36
	for k in range(0, v.size(), 3):
		wind_ok = wind_ok and (v[k + 1] - v[k]).cross(v[k + 2] - v[k]).dot(n[k]) < 0.0
	t.ok(wind_ok, "OBJ import: 12 triangles, wound clockwise toward their normals (Godot front faces)")
	t.ok((mi.mesh.surface_get_material(0) as StandardMaterial3D).albedo_color.is_equal_approx(Color(0.8, 0.2, 0.1)), "OBJ import reads the .mtl colour")
	obj.free()

	# A generated model to fit to: a 1 x 2 x 1 box standing on y = 0.
	var gen := BoxMesh.new()
	gen.size = Vector3(1, 2, 1)
	var st := SurfaceTool.new()
	st.create_from(gen, 0)
	st.set_material(null)
	var gm := ArrayMesh.new()
	var garr := gen.get_mesh_arrays()
	var gv: PackedVector3Array = garr[Mesh.ARRAY_VERTEX]
	for k in gv.size():
		gv[k].y += 1.0
	garr[Mesh.ARRAY_VERTEX] = gv
	gm.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, garr)
	ResourceSaver.save(gm, DIR + "models/box_gen.res")

	var man := {"models": [
		{"name": "box_fit", "source": url, "licence": "CC0", "fit": 0.5},
		{"name": "box_gen", "source": url, "licence": "CC0", "fit": "generated", "rotate": [0, 90, 0]},
		{"name": "box_by", "source": url, "licence": "CC-BY 4.0"},
		{"name": "box_by_ok", "source": url, "licence": "CC-BY 4.0", "allow_attribution": true, "author": "Test Author", "page": "https://example.org/box"},
		{"name": "box_nc", "source": url, "licence": "CC-BY-NC 4.0", "allow_attribution": true, "author": "X"},
		{"name": "box_pin", "source": url, "licence": "CC0", "sha256": "0000"},
		{"name": "box_off", "source": url, "licence": "CC0", "enabled": false},
	]}
	_write(DIR + "manifest.json", JSON.stringify(man))
	_write(DIR + "licences.md", "# Third-party licences\n\nFonts.\n")

	var dry := _lib()
	dry.dry_run = true
	var rd: Dictionary = dry.run()
	t.ok(rd["box_fit"].status == "would_fetch" and not FileAccess.file_exists(DIR + "models/box_fit.glb") and not FileAccess.file_exists(DIR + "lock.json"),
		"dry run reports what it would fetch and writes nothing")

	var r1: Dictionary = _lib().run()
	t.ok(r1["box_fit"].status == "fetched" and r1["box_gen"].status == "fetched" and r1["box_by_ok"].status == "fetched", "CC0 and accepted CC-BY entries are fetched from a zip")
	t.ok(r1["box_by"].status == "refused" and r1["box_nc"].status == "refused", "CC-BY without allow_attribution, and any NC licence, are refused")
	t.ok(r1["box_pin"].status == "error" and not FileAccess.file_exists(DIR + "models/box_pin.glb"), "a download that does not match its pinned sha256 is rejected")
	t.ok(r1["box_off"].status == "disabled", "enabled: false skips an entry")
	var fit := _glb_aabb(DIR + "models/box_fit.glb")
	t.ok(absf(fit.size.x - 0.5) < 0.005 and absf(fit.position.y) < 0.005 and absf(fit.get_center().x) < 0.005,
		"fit: a number scales the largest side to it and stands the model on the origin (%s)" % fit)
	var fg := _glb_aabb(DIR + "models/box_gen.glb")
	t.ok(absf(fg.size.z - 2.0) < 0.01 and absf(fg.size.x - 1.0) < 0.01 and absf(fg.position.y) < 0.01,
		"fit generated: rotated, matched to the generated model's size and base (%s)" % fg)
	var lic := FileAccess.get_file_as_string(DIR + "licences.md")
	t.ok(lic.contains("Test Author") and lic.contains("models/box_fit.glb") and lic.begins_with("# Third-party licences") and lic.count(ModelLibrary.BEGIN) == 1,
		"credits for fetched models are written to the licences file")

	# Idempotent: the second run needs neither the source nor the network.
	DirAccess.remove_absolute(ProjectSettings.globalize_path(zip))
	var r2: Dictionary = _lib().run()
	t.ok(r2["box_fit"].status == "up_to_date" and r2["box_by_ok"].status == "up_to_date", "a second run skips unchanged entries without downloading")
	t.ok(FileAccess.get_file_as_string(DIR + "licences.md").count(ModelLibrary.BEGIN) == 1, "re-running rewrites the credits section in place")

	# A changed source is noticed with --update.
	_write(DIR + "src/box.mtl", "newmtl red\nKd 0.2 0.8 0.1\n")
	_zip(zip, {"box.obj": DIR + "src/box.obj", "box.mtl": DIR + "src/box.mtl"})
	var up := _lib()
	up.update = true
	up.only = PackedStringArray(["box_fit"])
	var r3: Dictionary = up.run()
	t.ok(r3["box_fit"].status == "fetched" and str(r3["box_fit"].message).contains("source changed"), "--update re-downloads and reports a changed source")
	_rm(DIR)

static func _lib() -> ModelLibrary:
	var l := ModelLibrary.new()
	l.manifest_path = DIR + "manifest.json"
	l.lock_path = DIR + "lock.json"
	l.cache_dir = DIR + "cache/"
	l.models_dir = DIR + "models/"
	l.licences_path = DIR + "licences.md"
	return l

static func _glb_aabb(p: String) -> AABB:
	var doc := GLTFDocument.new()
	var st := GLTFState.new()
	if doc.append_from_file(ProjectSettings.globalize_path(p), st) != OK:
		return AABB()
	var root: Node3D = doc.generate_scene(st)
	var a := ModelLibrary.scene_aabb(root, Transform3D.IDENTITY)
	root.free()
	return a

static func _box_obj() -> String:
	var s := "mtllib box.mtl\n"
	for x in [-100, 100]:
		for y in [0, 100]:
			for z in [-50, 50]:
				s += "v %d %d %d\n" % [x, y, z]
	# vertices: index = 1 + 4*(x>0) + 2*(y>0) + (z>0); faces counter-clockwise from outside
	s += "usemtl red\n"
	s += "f 1 2 4 3\nf 5 7 8 6\nf 1 5 6 2\nf 3 4 8 7\nf 1 3 7 5\nf 2 6 8 4\n"
	return s

static func _write(p: String, txt: String) -> void:
	var f := FileAccess.open(p, FileAccess.WRITE)
	f.store_string(txt)
	f.close()

static func _zip(p: String, files: Dictionary) -> void:
	var z := ZIPPacker.new()
	z.open(p)
	for k in files:
		z.start_file(k)
		z.write_file(FileAccess.get_file_as_bytes(files[k]))
		z.close_file()
	z.close()

static func _rm(p: String) -> void:
	var g := ProjectSettings.globalize_path(p)
	if not DirAccess.dir_exists_absolute(g):
		return
	for f in DirAccess.get_files_at(g):
		DirAccess.remove_absolute(g.path_join(f))
	for d in DirAccess.get_directories_at(g):
		_rm(p.path_join(d) + "/")
	DirAccess.remove_absolute(g)
