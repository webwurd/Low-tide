class_name MorningList extends PanelContainer
## A slip of paper in the corner listing the morning's jobs, ticked off in pen as
## Arthur does them. Shown only in the morning phase, after the game has started.
## Day 1 also says where each job is. The wording lives in DayDirector.
##
## Built with the UI paper style: handwriting face, ink colours, sentence case,
## nothing under UiTheme.MIN_TEXT, no amber.

const INK := Color("2b2418")          # UiTheme.PAPER_INK
const PEN := Color("27406b")          # blue-black pen for ticks and strike-throughs
const FADED := Color(0.17, 0.14, 0.09, 0.55)
const ROW_SIZE := 21
const HEAD_SIZE := 24
const WHERE_SIZE := 15
const WIDTH := 330.0

var active := false : set = set_active
var _rows: Dictionary = {}            # id -> {tick: _Tick, label: Label, where: Label, strike: ColorRect}
var _head: Label
var _foot: Label

## A pen-drawn box that gets a tick (0 = empty, 1 = fully ticked).
class _Tick extends Control:
	var amount := 0.0 : set = _set_amount
	func _init() -> void:
		custom_minimum_size = Vector2(26, 26)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
	func _set_amount(v: float) -> void:
		amount = v
		queue_redraw()
	func _draw() -> void:
		var pen := Color("27406b")
		var r := Rect2(Vector2(3, 3), Vector2(19, 19))
		draw_rect(r, Color(0.17, 0.14, 0.09, 0.7), false, 1.6)
		if amount > 0.0:
			var a := Vector2(6, 13)
			var b := Vector2(11, 19)
			var c := Vector2(24, 3)
			var t := amount * 2.0
			var p1 := a.lerp(b, clampf(t, 0.0, 1.0))
			draw_line(a, p1, pen, 2.6, true)
			if t > 1.0:
				draw_line(b, b.lerp(c, clampf(t - 1.0, 0.0, 1.0)), pen, 2.6, true)

func _ready() -> void:
	var sb := UiTheme.paper(5)
	sb.content_margin_left = 20
	sb.content_margin_right = 20
	sb.content_margin_top = 14
	sb.content_margin_bottom = 12
	add_theme_stylebox_override("panel", sb)
	anchor_left = 1.0
	anchor_right = 1.0
	anchor_top = 0.0
	anchor_bottom = 0.0
	grow_horizontal = Control.GROW_DIRECTION_BEGIN
	offset_right = -24.0
	offset_left = -24.0
	offset_top = 24.0
	offset_bottom = 24.0
	custom_minimum_size = Vector2(WIDTH, 0)
	mouse_filter = Control.MOUSE_FILTER_IGNORE
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 4)
	add_child(v)
	_head = UiTheme.label("The morning", HEAD_SIZE, INK, "paper")
	v.add_child(_head)
	for id in DayDirector.ORDER:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 10)
		var tick := _Tick.new()
		row.add_child(tick)
		var col := VBoxContainer.new()
		col.add_theme_constant_override("separation", 0)
		col.size_flags_horizontal = Control.SIZE_EXPAND_FILL
		var label := UiTheme.label("", ROW_SIZE, INK, "paper")
		var where := UiTheme.label("", WHERE_SIZE, FADED, "ui")
		where.visible = false
		col.add_child(label)
		col.add_child(where)
		row.add_child(col)
		var strike := ColorRect.new()
		strike.color = PEN
		strike.mouse_filter = Control.MOUSE_FILTER_IGNORE
		strike.size = Vector2(0, 2)
		label.add_child(strike)
		v.add_child(row)
		_rows[id] = {"tick": tick, "label": label, "where": where, "strike": strike, "done": false}
	_foot = UiTheme.label("", ROW_SIZE - 2, PEN, "paper")
	_foot.visible = false
	v.add_child(_foot)
	DayDirector.ritual_done.connect(func(_id): refresh(true))
	DayDirector.day_started.connect(func(_d): refresh(false))
	DayDirector.phase_changed.connect(func(_p): _sync_visibility())
	Settings.changed.connect(func(key): if key == "morning_list_style": _sync_visibility())
	modulate.a = 0.0
	visible = false
	refresh(false)

func set_active(on: bool) -> void:
	active = on
	if is_inside_tree():
		refresh(false)

## The slip is on screen only in the morning, once the game has started, and only when the
## player chose "On-screen slip" (the default is the clipboard, see ChecklistView).
func should_show() -> bool:
	return active and DayDirector.phase == DayDirector.Phase.MORNING and int(Settings.v("morning_list_style")) == 1

func _sync_visibility() -> void:
	if should_show():
		visible = true
		UiTheme.fade_to(self, 1.0)
	else:
		var tw := UiTheme.fade_to(self, 0.0)
		if tw == null:
			visible = false
		else:
			tw.tween_callback(func(): visible = should_show())

## Updates the rows from DayDirector. `animate` draws the new tick and strike-through.
func refresh(animate: bool) -> void:
	if _rows.is_empty():
		return
	var first_day := GameClock.day == 1
	for id in DayDirector.ORDER:
		var r: Dictionary = _rows[id]
		var label: Label = r["label"]
		label.text = _sentence(String(DayDirector.PHRASE[id]))
		var where: Label = r["where"]
		where.text = _sentence(String(DayDirector.WHERE[id]))
		var done: bool = DayDirector.rituals.has(id)
		where.visible = first_day and not done
		label.add_theme_color_override("font_color", FADED if done else INK)
		var was_done: bool = r["done"]
		r["done"] = done
		var tick: _Tick = r["tick"]
		var strike: ColorRect = r["strike"]
		var width := label.get_minimum_size().x
		strike.position = Vector2(0, label.get_minimum_size().y * 0.55)
		if done and not was_done and animate and not UiTheme.reduced_motion():
			var tw := create_tween()
			tw.tween_property(tick, "amount", 1.0, UiTheme.MOTION_MED)
			tw.parallel().tween_property(strike, "size:x", width, UiTheme.MOTION_MED)
		else:
			tick.amount = 1.0 if done else 0.0
			strike.size = Vector2(width if done else 0.0, 2)
	var all_done := DayDirector.morning_complete()
	_foot.visible = all_done
	_foot.text = "All done. Step outside when you're ready."
	_sync_visibility()

static func _sentence(phrase: String) -> String:
	return phrase.substr(0, 1).to_upper() + phrase.substr(1)

## Plain text of the list, for tests and for the journal.
func as_text() -> String:
	var out: Array = []
	for id in DayDirector.ORDER:
		out.append(("[x] " if DayDirector.rituals.has(id) else "[ ] ") + _sentence(String(DayDirector.PHRASE[id])))
	return "\n".join(out)
