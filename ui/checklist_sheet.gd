class_name ChecklistSheet extends Control
## The morning list as handwriting on a sheet of paper. It lives in a SubViewport; its
## texture is mapped onto the clipboard's paper (held in hand and hung on the wall), so
## the list is a physical thing in the world. Same wording as the HUD slip (DayDirector),
## ticks drawn in pen. The top of the sheet is left blank: the clipboard's clip and pen
## cover it (ClipboardAssets.PAPER_CLIP_V = 0.17 of the height).

const SIZE := Vector2(512, 724)
const PAPER := Color("ece2c9")
const INK := Color("2b2418")
const PEN := Color("27406b")
const FADED := Color(0.17, 0.14, 0.09, 0.55)
const TOP := 0.2                      # fraction of the height kept clear of the clip
const ROW_SIZE := 40
const HEAD_SIZE := 50
const WHERE_SIZE := 22

var _rows: Dictionary = {}            # id -> {tick, label, where, strike, done}
var _foot: Label
var _kick_left := 0.0

## A pen-drawn box that gets a tick (0 = empty .. 1 = fully ticked).
class _Tick extends Control:
	var amount := 0.0 : set = _set_amount
	func _init() -> void:
		custom_minimum_size = Vector2(46, 46)
		mouse_filter = Control.MOUSE_FILTER_IGNORE
	func _set_amount(v: float) -> void:
		amount = v
		queue_redraw()
	func _draw() -> void:
		var pen := Color("27406b")
		draw_rect(Rect2(Vector2(5, 5), Vector2(34, 34)), Color(0.17, 0.14, 0.09, 0.75), false, 2.6)
		if amount > 0.0:
			var a := Vector2(10, 23)
			var b := Vector2(19, 34)
			var c := Vector2(43, 4)
			var t := amount * 2.0
			draw_line(a, a.lerp(b, clampf(t, 0.0, 1.0)), pen, 4.6, true)
			if t > 1.0:
				draw_line(b, b.lerp(c, clampf(t - 1.0, 0.0, 1.0)), pen, 4.6, true)

func _ready() -> void:
	custom_minimum_size = SIZE
	size = SIZE
	var bg := ColorRect.new()
	bg.color = PAPER
	bg.size = SIZE
	add_child(bg)
	var box := VBoxContainer.new()
	box.position = Vector2(46, SIZE.y * TOP)
	box.size = Vector2(SIZE.x - 82, SIZE.y * (1.0 - TOP) - 30)
	box.add_theme_constant_override("separation", 10)
	add_child(box)
	box.add_child(UiTheme.label("The morning", HEAD_SIZE, INK, "paper"))
	for id in DayDirector.ORDER:
		var row := HBoxContainer.new()
		row.add_theme_constant_override("separation", 14)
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
		strike.size = Vector2(0, 3)
		label.add_child(strike)
		box.add_child(row)
		_rows[id] = {"tick": tick, "label": label, "where": where, "strike": strike, "done": false}
	_foot = UiTheme.label("", ROW_SIZE - 6, PEN, "paper")
	_foot.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_foot.custom_minimum_size = Vector2(SIZE.x - 90, 0)
	_foot.visible = false
	box.add_child(_foot)
	DayDirector.ritual_done.connect(func(_id): refresh(true))
	DayDirector.day_started.connect(func(_d): refresh(false))
	refresh(false)

func _process(delta: float) -> void:
	if _kick_left > 0.0:
		_kick_left -= delta
		if _kick_left <= 0.0 and get_viewport() is SubViewport:
			(get_viewport() as SubViewport).render_target_update_mode = SubViewport.UPDATE_ONCE

## Keep the viewport redrawing for a moment (a tick is being drawn).
func _kick(seconds: float) -> void:
	_kick_left = seconds
	if get_viewport() is SubViewport:
		(get_viewport() as SubViewport).render_target_update_mode = SubViewport.UPDATE_ALWAYS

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
		strike.position = Vector2(0, label.get_minimum_size().y * 0.56)
		if done and not was_done and animate and not UiTheme.reduced_motion():
			var tw := create_tween()
			tw.tween_property(tick, "amount", 1.0, 0.45)
			tw.parallel().tween_property(strike, "size:x", width, 0.45)
			_kick(0.9)
		else:
			tick.amount = 1.0 if done else 0.0
			strike.size = Vector2(width if done else 0.0, 3)
	_foot.visible = DayDirector.morning_complete()
	_foot.text = "All done. Step outside when you're ready."
	_kick(0.3)

static func _sentence(phrase: String) -> String:
	return phrase.substr(0, 1).to_upper() + phrase.substr(1)

## Plain text of the sheet, for tests.
func as_text() -> String:
	var out: Array = []
	for id in DayDirector.ORDER:
		out.append(("[x] " if DayDirector.rituals.has(id) else "[ ] ") + _sentence(String(DayDirector.PHRASE[id])))
	return "\n".join(out)
