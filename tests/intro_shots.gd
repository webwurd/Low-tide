extends SceneTree
## Dev tool: renders the opening (crossing shots with their captions, typed cards with
## choices, Clara's first call, the skip hint) and MEASURES legibility on the real frame.
##   xvfb-run -a godot --rendering-driver vulkan -s tests/intro_shots.gd -- <outdir> [WxH]
## For each text element it renders the frame with the text hidden (scrim/shade kept),
## takes the 90th-percentile luminance of the pixels behind the text, and reports the WCAG
## contrast ratio of the text colour against it. 4.5:1 is the target for normal text.
## Output lines start with RESULT.

var out := "/tmp"
var main
var pro
var tag := ""

func _initialize() -> void:
	_run.call_deferred()

func _wait(n: int) -> void:
	for i in n:
		await process_frame

func _lin(c: float) -> float:
	return c / 12.92 if c <= 0.03928 else pow((c + 0.055) / 1.055, 2.4)

func _lum(c: Color) -> float:
	return 0.2126 * _lin(c.r) + 0.7152 * _lin(c.g) + 0.0722 * _lin(c.b)

func _frame() -> Image:
	await RenderingServer.frame_post_draw
	return root.get_texture().get_image()

func _snap(name: String) -> Image:
	var img := await _frame()
	img.save_png("%s/%s_%s.png" % [out, tag, name])
	return img

## p90 luminance of the frame behind `r`, and the contrast of `text` against it.
func _measure(img: Image, r: Rect2, text: Color, label: String) -> void:
	var ri := Rect2i(int(r.position.x), int(r.position.y), int(r.size.x), int(r.size.y)).intersection(Rect2i(Vector2i.ZERO, img.get_size()))
	var ls: Array = []
	var y := ri.position.y
	while y < ri.end.y:
		var x := ri.position.x
		while x < ri.end.x:
			var px := img.get_pixel(x, y)
			ls.append(_lum(px))
			x += 3
		y += 3
	if ls.is_empty():
		print("RESULT %s %s no pixels" % [tag, label])
		return
	ls.sort()
	var p90: float = ls[int(ls.size() * 0.9)]
	var mean := 0.0
	for v in ls:
		mean += v
	mean /= ls.size()
	var ratio := (_lum(text) + 0.05) / (p90 + 0.05)
	print("RESULT %s %-28s contrast %.2f  (bg p90 lum %.3f, mean %.3f)" % [tag, label, ratio, p90, mean])

func _run() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0:
		out = args[0]
	var sz := Vector2i(1280, 720)
	if args.size() > 1 and args[1].contains("x"):
		sz = Vector2i(int(args[1].split("x")[0]), int(args[1].split("x")[1]))
	tag = "%dx%d" % [sz.x, sz.y]
	DisplayServer.window_set_size(sz)
	root.size = sz
	main = load("res://main.tscn").instantiate()
	root.add_child(main)
	await _wait(20)
	var hud = main.hud
	pro = hud.prologue
	hud._start_prologue()            # the title fades out (0.35 s), then the prologue plays
	await create_timer(0.6).timeout
	var beats: Array = pro._beats
	var guard := 0
	while not pro._done and guard < 40:
		guard += 1
		var i: int = pro._i
		var b: Dictionary = beats[i]
		if b.has("shot"):
			await create_timer(0.5).timeout
			var cap_a: float = pro._caption.modulate.a
			var early := await _snap("%02d_shot%d_t0.5" % [i, int(b["shot"])])
			print("RESULT %s shot %d at 0.5 s: caption alpha %.2f, shade alpha %.2f" % [tag, int(b["shot"]), cap_a, pro._shade.color.a])
			await create_timer(2.2).timeout
			var shot := await _snap("%02d_shot%d" % [i, int(b["shot"])])
			if pro._caption.text != "":
				var rect: Rect2 = pro._caption.get_global_rect().grow(8.0)
				var keep: Color = pro._caption.get_theme_color("font_color")
				pro._caption.visible = false
				var bg := await _frame()
				pro._caption.visible = true
				_measure(bg, rect, keep, "caption shot %d" % int(b["shot"]))
			var skip_rect: Rect2 = pro._skip.get_global_rect().grow(6.0)
			var skip_col: Color = pro._skip.get_theme_color("font_color")
			pro._skip.modulate.a = 0.0         # transparent, not hidden: hiding would collapse the pill
			var bg2 := await _frame()
			pro._skip.modulate.a = 1.0
			_measure(bg2, skip_rect, skip_col, "skip hint (shot %d)" % int(b["shot"]))
			pro._shot_left = 0.01
			await create_timer(0.4).timeout
		elif b.has("radio"):
			await create_timer(0.8).timeout
			await _snap("%02d_radio" % i)
			pro._shot_left = 0.01
			await create_timer(0.4).timeout
		else:
			await create_timer(0.3).timeout
			print("RESULT %s card %d at 0.3 s: shade alpha %.2f, card alpha %.2f, chars typed %d" % [tag, i, pro._shade.color.a, pro._card.modulate.a, pro._lines.visible_characters])
			if pro._typing:
				pro._typing.kill()
			pro._show_choices(b)
			await create_timer(1.6).timeout
			await _snap("%02d_card" % i)
			var crect: Rect2 = pro._lines.get_global_rect().merge(pro._choices.get_global_rect()).grow(8.0)
			var tcol: Color = pro._lines.get_theme_color("font_color")
			pro._card.modulate.a = 0.0
			var cbg := await _frame()
			pro._card.modulate.a = 1.0
			_measure(cbg, crect, tcol, "card %d text" % i)
			print("RESULT %s card %d size: text %s choices %s (screen %s)" % [tag, i, pro._lines.get_global_rect().size, pro._choices.get_global_rect().size, root.size])
			var bottom := maxf(pro._lines.get_global_rect().end.y, pro._choices.get_global_rect().end.y)
			print("RESULT %s card %d bottom edge y=%.0f of %d" % [tag, i, bottom, root.size.y])
			var cs: Array = b.get("choices", [])
			if cs.size() > 0:
				pro._choose(cs[0])
			await create_timer(1.4).timeout
	pro._finish()
	await create_timer(1.2).timeout
	await _wait(10)
	hud._open_tutorial()
	await create_timer(0.8).timeout
	await _snap("90_tutorial_device")
	hud._tut_pick("kb")
	await create_timer(0.6).timeout
	await _snap("91_tutorial_page")
	quit(0)
