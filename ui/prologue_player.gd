class_name ProloguePlayer extends Control
## Plays Prologue.beats(): typed text cards with choices over a darkened
## frame, and crossing shots (Main moves the camera on `shot_requested`).
## Advance with E / Enter / A; choose with the buttons (mouse or gamepad);
## hold Esc / B to skip the whole prologue. Emits `finished` at the end.

signal shot_requested(index: int, seconds: float)
signal finished

const TYPE_RATE := 52.0        # characters per second
const SKIP_HOLD := 1.0
# Legibility (UI overhaul, intro pass): Cormorant is a high-contrast serif whose hairlines
# thin out at small sizes, so the text is larger and heavier than the first draft.
const CAPTION_SIZE := 40
const CARD_SIZE := 32
const CARD_WIDTH := 780.0
const SHADE_TEXT := 0.92       # the dim behind a typed card; fully up before typing starts
const SCRIM_HEIGHT := 360.0

var _beats: Array = []
var _i := -1
var _shade: ColorRect
var _card: VBoxContainer
var _lines: Label
var _choices: VBoxContainer
var _caption: Label
var _scrim: Control
var _radio: PanelContainer
var _radio_who: Label
var _radio_line: Label
var _skip: Label                # "Hold Esc or B to skip" text
var _skip_pill: PanelContainer
var _skip_bar: ProgressBar
var _skip_idle := 0.0           # seconds since any input (the hint dims when idle)
var _scrim_gradient: Gradient
var _typing: Tween
var _look_tween: Tween          # shade / caption / scrim fades (one at a time)
var _waiting_choice := false
var _shot_left := 0.0
var _skip_t := 0.0
var _done := false
## Choices made, applied to GameState by Main after new_game() resets it.
var chosen_flags: Array[String] = []
var trust_delta := 0

func _ready() -> void:
	# Already in the tree here, so offsets must be set too (plain
	# set_anchors_preset would keep the current zero-size rect).
	set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	mouse_filter = Control.MOUSE_FILTER_STOP
	_shade = ColorRect.new()
	_shade.color = Color(0.02, 0.03, 0.04, 0.0)
	_shade.set_anchors_preset(Control.PRESET_FULL_RECT)
	_shade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_shade)
	var center := CenterContainer.new()
	center.set_anchors_preset(Control.PRESET_FULL_RECT)
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(center)
	_card = VBoxContainer.new()
	_card.custom_minimum_size = Vector2(CARD_WIDTH, 0)
	_card.add_theme_constant_override("separation", 26)
	_card.modulate.a = 0.0
	center.add_child(_card)
	_lines = Label.new()
	_lines.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_lines.custom_minimum_size = Vector2(CARD_WIDTH, 0)
	_lines.add_theme_font_override("font", UiTheme.title_font(600))
	_lines.add_theme_font_size_override("font_size", CARD_SIZE)
	_lines.add_theme_color_override("font_color", Color("f6eedb"))
	_lines.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.55))
	_lines.add_theme_constant_override("shadow_offset_y", 2)
	_lines.add_theme_constant_override("line_spacing", 8)
	_card.add_child(_lines)
	_choices = VBoxContainer.new()
	_choices.add_theme_constant_override("separation", 10)
	_card.add_child(_choices)
	# Crossing caption: large, semi-bold, outlined and on a dark scrim, so it reads over
	# bright water and dark sky alike.
	var scrim := TextureRect.new()
	var sg := Gradient.new()
	sg.offsets = PackedFloat32Array([0.0, 0.3, 0.7, 1.0])
	sg.colors = PackedColorArray([Color(0.02, 0.03, 0.05, 0.0), Color(0.02, 0.03, 0.05, 0.5), Color(0.02, 0.03, 0.05, 0.76), Color(0.02, 0.03, 0.05, 0.88)])
	_scrim_gradient = sg
	var sgt := GradientTexture2D.new()
	sgt.gradient = sg
	sgt.fill_from = Vector2(0, 0)
	sgt.fill_to = Vector2(0, 1)
	scrim.texture = sgt
	scrim.stretch_mode = TextureRect.STRETCH_SCALE
	scrim.anchor_left = 0.0
	scrim.anchor_right = 1.0
	scrim.anchor_top = 1.0
	scrim.anchor_bottom = 1.0
	scrim.offset_top = -SCRIM_HEIGHT
	scrim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(scrim)
	_scrim = scrim
	_caption = Label.new()
	_caption.set_anchors_preset(Control.PRESET_BOTTOM_LEFT)
	_caption.position = Vector2(72, -128)
	_caption.add_theme_font_override("font", UiTheme.title_font(700))
	_caption.add_theme_font_size_override("font_size", CAPTION_SIZE)
	_caption.add_theme_color_override("font_color", Color(0.98, 0.95, 0.88, 1.0))
	_caption.add_theme_color_override("font_outline_color", Color(0.02, 0.03, 0.05, 0.9))
	_caption.add_theme_constant_override("outline_size", 8)
	_caption.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.7))
	_caption.add_theme_constant_override("shadow_offset_y", 2)
	_caption.modulate.a = 0.0
	_scrim.modulate.a = 0.0
	add_child(_caption)
	# Clara's first call: the same frosted radio panel as in the game.
	var rkit := UiTheme.glass_panel(Vector2(32, 24))
	_radio = rkit[0]
	_radio.anchor_left = 0.5
	_radio.anchor_right = 0.5
	_radio.anchor_top = 1.0
	_radio.anchor_bottom = 1.0
	_radio.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_radio.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_radio.offset_top = -200.0
	_radio.offset_bottom = -200.0
	_radio.visible = false
	add_child(_radio)
	var rv := VBoxContainer.new()
	rv.add_theme_constant_override("separation", 10)
	(rkit[1] as Control).add_child(rv)
	var rhead := HBoxContainer.new()
	rhead.add_theme_constant_override("separation", 10)
	var dot := ColorRect.new()
	dot.color = UiTheme.ACCENT
	dot.custom_minimum_size = Vector2(8, 8)
	dot.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	rhead.add_child(dot)
	_radio_who = UiTheme.label("", HUD.RADIO_SPEAKER_SIZE, UiTheme.ACCENT, "ui_bold")
	rhead.add_child(_radio_who)
	_radio_line = UiTheme.label("", HUD.RADIO_TEXT_SIZE, UiTheme.CREAM)
	_radio_line.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_radio_line.add_theme_color_override("font_shadow_color", Color(0, 0, 0, 0.45))
	_radio_line.add_theme_constant_override("shadow_offset_y", 1)
	_radio_line.add_theme_constant_override("line_spacing", 5)
	rv.add_child(rhead)
	rv.add_child(_radio_line)
	# Skip hint: a small glass pill naming the real keys, with a bar that fills while held.
	var skit := UiTheme.glass_panel(Vector2(16, 8), 999)
	_skip_pill = skit[0]
	_skip_pill.set_anchors_preset(Control.PRESET_BOTTOM_RIGHT)
	_skip_pill.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_skip_pill.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_skip_pill.offset_right = -40.0
	_skip_pill.offset_bottom = -32.0
	_skip_pill.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_skip_pill)
	var sh := HBoxContainer.new()
	sh.add_theme_constant_override("separation", 12)
	(skit[1] as Control).add_child(sh)
	_skip = UiTheme.label(_skip_text(), 16, UiTheme.CREAM)
	sh.add_child(_skip)
	_skip_bar = ProgressBar.new()
	_skip_bar.custom_minimum_size = Vector2(64, 6)
	_skip_bar.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	_skip_bar.show_percentage = false
	_skip_bar.max_value = 1.0
	var bar_bg := StyleBoxFlat.new()
	bar_bg.bg_color = Color(1, 1, 1, 0.16)
	bar_bg.set_corner_radius_all(3)
	var bar_fill := StyleBoxFlat.new()
	bar_fill.bg_color = UiTheme.ACCENT
	bar_fill.set_corner_radius_all(3)
	_skip_bar.add_theme_stylebox_override("background", bar_bg)
	_skip_bar.add_theme_stylebox_override("fill", bar_fill)
	sh.add_child(_skip_bar)
	Settings.changed.connect(func(k: String):
		if k == "subtitle_scale":
			_layout_radio())
	Settings.bindings_changed.connect(func(): _skip.text = _skip_text())
	_layout_radio()
	visible = false

func play() -> void:
	_beats = Prologue.beats()
	_i = -1
	chosen_flags.clear()
	trust_delta = 0
	_done = false
	_skip_t = 0.0
	_skip_idle = 0.0
	# Start on black, so the title's cut to the crossing is a fade up from the dark.
	_shade.color.a = 1.0
	_card.modulate.a = 0.0
	_caption.modulate.a = 0.0
	_scrim.modulate.a = 0.0
	_skip_pill.modulate.a = 1.0
	_skip.text = _skip_text()
	_skip_bar.value = 0.0
	visible = true
	_next()

## The skip hint names the keys actually bound (they are rebindable).
func _skip_text() -> String:
	var kb: String = Settings.binding_text("pause", Settings.KB).split(" / ")[0]
	var pad: String = Settings.binding_text("radio_dismiss", Settings.PAD).split(" / ")[0]
	return "Hold %s or %s to skip" % [kb, pad]

## Same width rule as the HUD radio: wider as the subtitle size grows.
func _layout_radio() -> void:
	var k: float = float(Settings.v("subtitle_scale"))
	var w: float = clampf(HUD.RADIO_WIDTH + (k - 1.0) * 480.0, HUD.RADIO_WIDTH, 1220.0)
	_radio.offset_left = -w * 0.5
	_radio.offset_right = w * 0.5
	_radio.custom_minimum_size = Vector2(w, 0)
	_radio_line.custom_minimum_size = Vector2(w - HUD.RADIO_PAD.x * 2.0, 0)
	_radio_who.add_theme_font_size_override("font_size", UiTheme.text_size(int(HUD.RADIO_SPEAKER_SIZE * k)))
	_radio_line.add_theme_font_size_override("font_size", UiTheme.text_size(int(HUD.RADIO_TEXT_SIZE * k)))

## Scrim opacity `px` pixels above the bottom edge (what the caption sits on).
func scrim_alpha_at(px: float) -> float:
	return _scrim_gradient.sample(clampf(1.0 - px / SCRIM_HEIGHT, 0.0, 1.0)).a

func _next() -> void:
	if _done:
		return   # a pending timer/tween from before a skip
	_i += 1
	if _i >= _beats.size():
		_finish()
		return
	var b: Dictionary = _beats[_i]
	if b.has("shot"):
		_hide_card()
		_radio.visible = false
		_caption.text = b.get("caption", "")
		# The dim lifts over 1.2 s; the caption and its scrim come up after 0.3 s, not 1.8 s.
		var cap := 1.0 if _caption.text != "" else 0.0
		_look(0.0, 1.2, cap, 0.3, 0.6)
		_shot_left = b.get("seconds", 6.0)
		shot_requested.emit(int(b["shot"]), _shot_left)
	elif b.has("radio"):
		_radio_who.text = b["radio"]
		_radio_line.text = '"' + b["line"] + '"'
		_radio.visible = true
		_radio.modulate.a = 0.0
		UiTheme.fade_to(_radio, 1.0, 0.4)
		_shot_left = 3.0 + String(b["line"]).length() * 0.05
	else:
		_show_text(b)

## Shade, caption and scrim in one place, under one tween (killing the previous one:
## overlapping tweens on the same property let a stale "fade out" finish last and win).
## Reduce motion: everything jumps to its end value.
func _look(shade_a: float, shade_t: float, cap_a: float, cap_delay: float, cap_t: float) -> void:
	if _look_tween and _look_tween.is_valid():
		_look_tween.kill()
	if UiTheme.reduced_motion():
		_shade.color.a = shade_a
		_caption.modulate.a = cap_a
		_scrim.modulate.a = cap_a
		return
	_look_tween = create_tween()
	_look_tween.set_parallel(true)
	_look_tween.tween_property(_shade, "color:a", shade_a, shade_t)
	_look_tween.tween_property(_caption, "modulate:a", cap_a, cap_t).set_delay(cap_delay)
	_look_tween.tween_property(_scrim, "modulate:a", cap_a, cap_t).set_delay(cap_delay)

func _show_text(b: Dictionary) -> void:
	_shot_left = 0.0
	# The dim comes up first (0.5 s); the first character types only once it is fully up.
	_look(SHADE_TEXT, 0.5, 0.0, 0.0, 0.4)
	_lines.text = "\n\n".join(PackedStringArray(b["text"]))
	_lines.visible_characters = 0
	for c in _choices.get_children():
		c.queue_free()
	_choices.visible = false
	_waiting_choice = false
	UiTheme.fade_to(_card, 1.0, 0.6)
	if _typing and _typing.is_valid():
		_typing.kill()
	if UiTheme.reduced_motion():
		_typing = null
		_lines.visible_characters = -1
		get_tree().create_timer(0.3).timeout.connect(_show_choices.bind(b))
		return
	var n := _lines.get_total_character_count()
	_typing = create_tween()
	_typing.tween_interval(0.9)
	_typing.tween_property(_lines, "visible_characters", n, n / TYPE_RATE)
	_typing.tween_callback(_show_choices.bind(b))

func _show_choices(b: Dictionary) -> void:
	if _done or _i >= _beats.size() or _beats[_i] != b:
		return          # a stale timer from a beat that has already moved on
	_lines.visible_characters = -1
	if _choices.visible:
		return
	var first: Button = null
	for ch in b.get("choices", []):
		var btn := Button.new()
		btn.text = ch["text"]
		btn.alignment = HORIZONTAL_ALIGNMENT_LEFT
		btn.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		btn.custom_minimum_size = Vector2(CARD_WIDTH, 0)
		UiTheme.style_button(btn, "choice", 26)
		btn.add_theme_font_override("font", UiTheme.title_font(700))
		btn.add_theme_color_override("font_color", Color(1, 0.9, 0.72))
		btn.pressed.connect(_choose.bind(ch))
		_choices.add_child(btn)
		if first == null:
			first = btn
	_choices.visible = true
	_choices.modulate.a = 0.0
	UiTheme.fade_to(_choices, 1.0, 0.4)
	_waiting_choice = first != null
	if first:
		first.grab_focus.call_deferred()

func _choose(ch: Dictionary) -> void:
	if not _waiting_choice or _done:
		return
	_waiting_choice = false
	if ch.get("flag", "") != "":
		chosen_flags.append(ch["flag"])
	trust_delta += int(ch.get("trust", 0))
	_hide_card()
	get_tree().create_timer(0.3).timeout.connect(_next)

func _hide_card() -> void:
	UiTheme.fade_to(_card, 0.0, 0.4)

func _finish() -> void:
	if _done:
		return
	_done = true
	_waiting_choice = false
	_shot_left = 0.0
	if _typing and _typing.is_valid():
		_typing.kill()
	var complete := func():
		visible = false
		modulate.a = 1.0
		finished.emit()
	var tw := UiTheme.fade_to(self, 0.0, 0.8)
	if tw == null:
		complete.call()
	else:
		tw.finished.connect(complete)

func _input(event: InputEvent) -> void:
	if visible and (event is InputEventKey or event is InputEventMouseButton or event is InputEventJoypadButton):
		_skip_idle = 0.0

func _process(delta: float) -> void:
	if not visible or _done:
		return
	# The skip hint is full strength while input is recent, quieter when idle.
	_skip_idle += delta
	_skip_pill.modulate.a = 1.0 if (_skip_idle < 4.0 or _skip_t > 0.0) else 0.55
	# Hold to skip.
	if Input.is_action_pressed("pause") or Input.is_action_pressed("radio_dismiss"):
		_skip_t += delta
		_skip_idle = 0.0
		_skip_bar.value = clampf(_skip_t / SKIP_HOLD, 0.0, 1.0)
		if _skip_t >= SKIP_HOLD:
			_finish()
			return
	else:
		_skip_t = 0.0
		_skip_bar.value = 0.0
	if _shot_left > 0.0:
		_shot_left -= delta
		if _shot_left <= 0.0:
			_next()
		return
	# Tap to finish typing early.
	if (Input.is_action_just_pressed("interact") or Input.is_action_just_pressed("ui_accept")) and _typing and _typing.is_running():
		_typing.kill()
		_show_choices(_beats[_i])

func apply_to_state() -> void:
	for f in chosen_flags:
		GameState.set_flag(f)
	GameState.trust += trust_delta
	GameState.set_flag("prologue_seen")
