class_name UiTheme
## The single source of truth for UI styling: tokens (colour, type, spacing,
## radius, motion), one builder per component (panel, paper, pill, button kinds,
## menu item, key-cap, rule, label), and one Theme for menus. HUD, title,
## prologue, pause and settings all draw from here (docs/ui_overhaul_brief.md).

# --- Colour: one family -------------------------------------------------------
const ACCENT := Color("e9ab4f")          ## amber: focus, the live radio, the lamp. ~5% of a frame
const CREAM := Color("f1e8d2")           ## body text on dark
const MUTED := Color("b9b2a2")           ## secondary text on dark (4.5:1 on GLASS)
const AMBER := ACCENT                    ## legacy name, same colour
const TEXT := CREAM                      ## legacy name, same colour
const POSTER_TEAL := Color("1f4b52")     ## day card band and radio banner only (brand poster style)
const POSTER_BRASS := Color("d9a441")    ## thin rules on those cards, nowhere else
const BG := Color(0.05, 0.08, 0.11, 0.96)
const BORDER := Color(0.85, 0.7, 0.42, 0.3)

# --- Type scale (px at the 1280x720 base; nothing below MIN_TEXT) ------------
const T_CAPTION := 14
const T_BODY := 17
const T_LEAD := 21
const T_HEAD := 30
const T_DISPLAY := 96

# --- Motion (seconds). Every helper is a no-op under Reduce motion -----------
const MOTION_FAST := 0.14
const MOTION_MED := 0.28
const MOTION_SLOW := 0.7

static func box(bg: Color, border := BORDER, radius := 3, margin := 10) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.border_color = border
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(radius)
	sb.set_content_margin_all(margin)
	return sb

static func build() -> Theme:
	var t := Theme.new()
	t.default_font_size = 17
	var f := UiFonts.get_font("ui")
	if f:
		t.default_font = f
	var bold := UiFonts.get_font("ui_bold")
	t.set_color("font_color", "Label", CREAM)
	# Panels: deep slate, soft shadow, roomy padding (the menu dims the game).
	var pnl := box(Color(0.045, 0.065, 0.085, 0.95), Color(1, 0.94, 0.82, 0.10), RADIUS, 0)
	pnl.content_margin_left = 32
	pnl.content_margin_right = 32
	pnl.content_margin_top = 26
	pnl.content_margin_bottom = 26
	_shadow(pnl, 26)
	t.set_stylebox("panel", "PanelContainer", pnl)
	# Buttons and dropdowns: the shared chip look, amber edge on hover/focus.
	for c in ["Button", "OptionButton"]:
		t.set_stylebox("normal", c, _chip(Color(1, 1, 1, 0.07)))
		t.set_stylebox("hover", c, _chip(Color(1, 0.8, 0.5, 0.15), true))
		t.set_stylebox("pressed", c, _chip(Color(1, 0.75, 0.4, 0.24), true))
		t.set_stylebox("focus", c, _chip(Color(1, 0.8, 0.5, 0.15), true, true))
		t.set_stylebox("disabled", c, _chip(Color(1, 1, 1, 0.03)))
		if bold:
			t.set_font("font", c, bold)
		t.set_font_size("font_size", c, 16)
	for c in ["Button", "CheckBox", "CheckButton", "OptionButton"]:
		t.set_color("font_color", c, CREAM)
		t.set_color("font_hover_color", c, Color.WHITE)
		t.set_color("font_focus_color", c, Color.WHITE)
		t.set_color("font_pressed_color", c, ACCENT)
	t.set_stylebox("panel", "PopupMenu", box(Color(0.05, 0.075, 0.095, 0.98), Color(1, 0.94, 0.82, 0.12), RADIUS_SMALL, 8))
	t.set_stylebox("hover", "PopupMenu", _chip(Color(1, 0.8, 0.5, 0.15)))
	t.set_color("font_color", "PopupMenu", CREAM)
	t.set_color("font_hover_color", "PopupMenu", Color.WHITE)
	t.set_font_size("font_size", "PopupMenu", 16)
	# Tabs: chips across the top; the current one tinted amber with an underline.
	t.set_stylebox("panel", "TabContainer", box(Color(0, 0, 0, 0.18), Color(1, 0.94, 0.82, 0.08), RADIUS_SMALL, 18))
	var tab_on := _chip(Color(1, 0.75, 0.4, 0.18))
	tab_on.border_color = ACCENT
	tab_on.border_width_bottom = 2
	t.set_stylebox("tab_selected", "TabContainer", tab_on)
	t.set_stylebox("tab_unselected", "TabContainer", _chip(Color(0, 0, 0, 0)))
	t.set_stylebox("tab_hovered", "TabContainer", _chip(Color(1, 1, 1, 0.07)))
	var tab_focus := _chip(Color(1, 0.75, 0.4, 0.18), true, true)
	t.set_stylebox("tab_focus", "TabContainer", tab_focus)
	if bold:
		t.set_font("font", "TabContainer", bold)
	t.set_font_size("font_size", "TabContainer", 16)
	t.set_color("font_selected_color", "TabContainer", ACCENT)
	t.set_color("font_unselected_color", "TabContainer", MUTED)
	t.set_color("font_hovered_color", "TabContainer", Color.WHITE)
	# Sliders: rounded track, amber fill.
	var track := StyleBoxFlat.new()
	track.bg_color = Color(0, 0, 0, 0.4)
	track.set_corner_radius_all(4)
	track.content_margin_top = 3
	track.content_margin_bottom = 3
	var fill := StyleBoxFlat.new()
	fill.bg_color = ACCENT
	fill.set_corner_radius_all(4)
	fill.content_margin_top = 3
	fill.content_margin_bottom = 3
	t.set_stylebox("slider", "HSlider", track)
	t.set_stylebox("grabber_area", "HSlider", fill)
	t.set_stylebox("grabber_area_highlight", "HSlider", fill)
	# Slim scroll bars.
	var sb_track := StyleBoxFlat.new()
	sb_track.bg_color = Color(1, 1, 1, 0.04)
	sb_track.set_corner_radius_all(4)
	sb_track.content_margin_left = 4
	sb_track.content_margin_right = 4
	var sb_grab := StyleBoxFlat.new()
	sb_grab.bg_color = Color(1, 1, 1, 0.22)
	sb_grab.set_corner_radius_all(4)
	t.set_stylebox("scroll", "VScrollBar", sb_track)
	t.set_stylebox("grabber", "VScrollBar", sb_grab)
	t.set_stylebox("grabber_highlight", "VScrollBar", sb_grab)
	t.set_stylebox("grabber_pressed", "VScrollBar", sb_grab)
	return t

## A chip state for the theme: fill, optional amber left edge, optional focus ring.
static func _chip(bg: Color, edge := false, ring := false) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.set_corner_radius_all(RADIUS_SMALL)
	sb.content_margin_left = PAD_SMALL.x
	sb.content_margin_right = PAD_SMALL.x
	sb.content_margin_top = 10
	sb.content_margin_bottom = 10
	sb.anti_aliasing_size = 1.0
	if ring:
		sb.border_color = ACCENT
		sb.set_border_width_all(2)
		sb.border_width_left = 3
	elif edge:
		sb.border_color = ACCENT
		sb.border_width_left = 3
	return sb

# --- M6.5 helpers (title screen, prologue): the same fonts via UiFonts ------

const INK := Color("e8dfc8")
const SLATE := Color(0.055, 0.08, 0.105, 0.9)

## UI face (Work Sans) at a given variable weight.
static func ui_font(weight := 420) -> Font:
	return UiFonts.weighted("ui", weight)

## Display face (Cormorant Garamond) at a weight, with optional letter spacing.
static func title_font(weight := 600, tracking := 0) -> Font:
	var f := UiFonts.weighted("display", weight)
	if f is FontVariation and tracking != 0:
		(f as FontVariation).spacing_glyph = tracking
	return f

## Panel style shared by the title and prologue overlays.
static func panel(bg := SLATE, border := BORDER, radius := 6) -> StyleBoxFlat:
	var sb := box(bg, border, radius, 16)
	sb.shadow_color = Color(0, 0, 0, 0.25)
	sb.shadow_size = 12
	return sb

# --- Box system (UI overhaul): one look for every panel, card and button ------
# Tokens: every box uses these radii, paddings, colours and the soft shadow, so
# surfaces read as one family. Sizes are for the 1280x720 canvas (the Steam
# Deck's 1280x800 expands it; nothing is scaled down).

const RADIUS := 12                       ## panels
const RADIUS_SMALL := 8                  ## buttons, chips
const PAD := Vector2(30, 22)             ## panel padding (x, y)
const PAD_SMALL := Vector2(18, 12)       ## chip / button padding
const PAPER := Color("ece2c9")
const PAPER_EDGE := Color("c9b88f")
const PAPER_INK := Color("2b2418")
const GLASS := Color(0.04, 0.06, 0.08, 0.64)
const MIN_TEXT := 14                     ## nothing smaller anywhere

## A soft drop shadow shared by every floating box.
static func _shadow(sb: StyleBoxFlat, size := 22) -> void:
	sb.shadow_color = Color(0, 0, 0, 0.32)
	sb.shadow_size = size
	sb.shadow_offset = Vector2(0, 6)

## Outline + shadow for a frosted glass panel. The panel's own background is
## transparent: add_frost() puts the blurred, tinted backdrop inside it.
static func glass_frame(radius := RADIUS) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0, 0, 0, 0)
	sb.border_color = Color(1, 0.94, 0.82, 0.10)
	sb.set_border_width_all(1)
	sb.set_corner_radius_all(radius)
	sb.set_content_margin_all(0)
	_shadow(sb)
	sb.anti_aliasing_size = 1.2
	return sb

## Builds a frosted glass panel: returns [panel, body]. Put content in `body`
## (a MarginContainer with the standard padding); `panel` is what you place.
static func glass_panel(pad := PAD, radius := RADIUS, tint := GLASS) -> Array:
	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", glass_frame(radius))
	add_frost(panel, radius, tint)
	var body := MarginContainer.new()
	body.mouse_filter = Control.MOUSE_FILTER_PASS
	body.add_theme_constant_override("margin_left", int(pad.x))
	body.add_theme_constant_override("margin_right", int(pad.x))
	body.add_theme_constant_override("margin_top", int(pad.y))
	body.add_theme_constant_override("margin_bottom", int(pad.y))
	panel.add_child(body)
	return [panel, body]

## Adds the frosted backdrop as the first child of a container panel.
static func add_frost(panel: Container, radius := RADIUS, tint := GLASS) -> ColorRect:
	var fr := ColorRect.new()
	fr.name = "Frost"
	fr.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var m := ShaderMaterial.new()
	m.shader = load("res://ui/frost.gdshader")
	m.set_shader_parameter("tint", tint)
	m.set_shader_parameter("radius", float(radius))
	fr.material = m
	fr.resized.connect(func(): m.set_shader_parameter("size", fr.size))
	panel.add_child(fr)
	panel.move_child(fr, 0)
	return fr

## Paper: the journal and the tide table are things Arthur holds.
static func paper(radius := 6) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = PAPER
	sb.border_color = PAPER_EDGE
	sb.set_border_width_all(2)
	sb.set_corner_radius_all(radius)
	sb.content_margin_left = 44
	sb.content_margin_right = 44
	sb.content_margin_top = 34
	sb.content_margin_bottom = 26
	_shadow(sb, 28)
	return sb

## A pill (toasts, tags). `bg` is the fill.
static func pill(bg: Color, pad := PAD_SMALL) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.set_corner_radius_all(999)
	sb.content_margin_left = pad.x + 6
	sb.content_margin_right = pad.x + 6
	sb.content_margin_top = pad.y - 2
	sb.content_margin_bottom = pad.y - 2
	_shadow(sb, 14)
	return sb

## Button states for the three kinds used across the game:
##   "primary"   filled amber, dark text (one per screen: the thing to do next)
##   "secondary" quiet glass chip, cream text, amber edge on focus
##   "choice"    a radio reply: glass chip with an amber left edge when active
static func style_button(b: Button, kind := "secondary", size := 18) -> void:
	UiFonts.style(b, "ui_bold" if kind != "choice" else "ui", size)
	var states := {}
	match kind:
		"primary":
			states = {"normal": Color(ACCENT, 0.96), "hover": ACCENT.lightened(0.12), "pressed": ACCENT.darkened(0.1), "focus": ACCENT.lightened(0.12)}
			for c in ["font_color", "font_hover_color", "font_focus_color", "font_pressed_color"]:
				b.add_theme_color_override(c, Color("1c140a"))
		_:
			states = {"normal": Color(1, 1, 1, 0.07), "hover": Color(1, 0.8, 0.5, 0.16), "pressed": Color(1, 0.75, 0.4, 0.26), "focus": Color(1, 0.8, 0.5, 0.16)}
			b.add_theme_color_override("font_color", CREAM)
			for c in ["font_hover_color", "font_focus_color"]:
				b.add_theme_color_override(c, Color.WHITE)
			b.add_theme_color_override("font_pressed_color", ACCENT)
	for st in states:
		var sb := StyleBoxFlat.new()
		sb.bg_color = states[st]
		sb.set_corner_radius_all(RADIUS_SMALL)
		sb.content_margin_left = PAD_SMALL.x
		sb.content_margin_right = PAD_SMALL.x
		sb.content_margin_top = PAD_SMALL.y
		sb.content_margin_bottom = PAD_SMALL.y
		sb.anti_aliasing_size = 1.0
		if kind != "primary" and st != "normal":
			sb.border_color = ACCENT
			sb.border_width_left = 3
		if st == "focus":
			sb.border_color = Color.WHITE if kind == "primary" else ACCENT
			sb.set_border_width_all(2)
			if kind != "primary":
				sb.border_width_left = 3
		b.add_theme_stylebox_override(st, sb)

# --- Components (UI overhaul) -------------------------------------------------

## True when the player asked for reduced motion.
static func reduced_motion() -> bool:
	# Looked up at run time: UiTheme is compiled before the autoloads exist
	# (the headless test runner loads it first), so it cannot name Settings.
	var loop := Engine.get_main_loop()
	var st: Node = (loop as SceneTree).root.get_node_or_null("Settings") if loop is SceneTree else null
	return st != null and bool(st.v("reduce_motion"))

## A size clamped to the floor, so nothing is ever set below MIN_TEXT.
static func text_size(size: int) -> int:
	return maxi(size, MIN_TEXT)

## The one way to make a Label: face by role, size (never below MIN_TEXT), colour.
## Roles: ui, ui_bold, display, paper, tape.
static func label(text: String, size := T_BODY, color := CREAM, role := "ui") -> Label:
	var l := Label.new()
	l.text = text
	UiFonts.style(l, role, text_size(size))
	l.add_theme_color_override("font_color", color)
	return l

## A key cap (E, 1, LB): returns [cap, label] so the caller can change the glyph.
static func keycap(glyph: String, size := 15) -> Array:
	var cap := PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(1, 0.96, 0.88, 0.92)
	sb.set_corner_radius_all(5)
	sb.content_margin_left = 8
	sb.content_margin_right = 8
	sb.content_margin_top = 1
	sb.content_margin_bottom = 1
	cap.add_theme_stylebox_override("panel", sb)
	cap.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	cap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var l := label(glyph, size, Color("1c140a"), "ui_bold")
	cap.add_child(l)
	return [cap, l]

## A one-pixel divider. `ink` for dark glass, or pass a paper-ink colour.
static func rule(color := Color(1, 0.94, 0.82, 0.14), width := 1) -> ColorRect:
	var r := ColorRect.new()
	r.color = color
	r.custom_minimum_size = Vector2(0, width)
	r.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return r

## A quiet menu entry (title, pause): no box. Cream text; the focused or hovered
## entry brightens and gains a thin amber rule on its left. Amber is spent only on focus.
static func style_menu_item(b: Button, size := 28, role := "display") -> void:
	b.alignment = HORIZONTAL_ALIGNMENT_LEFT
	UiFonts.style(b, role, text_size(size))
	b.add_theme_color_override("font_color", Color(CREAM, 0.86))
	for c in ["font_hover_color", "font_focus_color", "font_pressed_color"]:
		b.add_theme_color_override(c, Color.WHITE)
	var idle := StyleBoxFlat.new()
	idle.bg_color = Color(0, 0, 0, 0)
	idle.border_width_left = 3
	idle.border_color = Color(0, 0, 0, 0)
	idle.content_margin_left = 16
	idle.content_margin_right = 16
	idle.content_margin_top = 4
	idle.content_margin_bottom = 4
	var on := idle.duplicate() as StyleBoxFlat
	on.border_color = ACCENT
	on.bg_color = Color(1, 0.8, 0.5, 0.07)
	b.add_theme_stylebox_override("normal", idle)
	b.add_theme_stylebox_override("hover", on)
	b.add_theme_stylebox_override("focus", on)
	b.add_theme_stylebox_override("pressed", on)
	b.add_theme_stylebox_override("disabled", idle)

## Fades `node` to alpha `a` over `dur`. Under Reduce motion (or off-tree) it jumps
## there at once and returns null; otherwise returns the Tween.
static func fade_to(node: CanvasItem, a: float, dur := MOTION_MED) -> Tween:
	if dur <= 0.0 or reduced_motion() or not node.is_inside_tree():
		node.modulate.a = a
		return null
	# One fade per node: a new one replaces the old, so two tweens never fight over alpha.
	if node.has_meta("_ui_fade"):
		var old: Tween = node.get_meta("_ui_fade")
		if old != null and old.is_valid():
			old.kill()
	var tw := node.create_tween()
	node.set_meta("_ui_fade", tw)
	tw.tween_property(node, "modulate:a", a, dur).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)
	return tw

## Appear: fade up from transparent (and slide up `rise` px when motion is allowed).
static func appear(node: Control, dur := MOTION_MED, rise := 0.0) -> void:
	node.modulate.a = 0.0
	var tw := fade_to(node, 1.0, dur)
	if tw != null and rise > 0.0:
		var y := node.position.y
		node.position.y = y + rise
		tw.parallel().tween_property(node, "position:y", y, dur).set_trans(Tween.TRANS_SINE).set_ease(Tween.EASE_OUT)

# --- Legibility (intro pass) -------------------------------------------------

## WCAG relative luminance of a colour (0 black .. 1 white).
static func relative_luminance(c: Color) -> float:
	var l := func(v: float) -> float: return v / 12.92 if v <= 0.03928 else pow((v + 0.055) / 1.055, 2.4)
	return 0.2126 * l.call(c.r) + 0.7152 * l.call(c.g) + 0.0722 * l.call(c.b)

## WCAG contrast ratio between two colours, 1 (equal) to 21 (black on white).
static func contrast_ratio(a: Color, b: Color) -> float:
	var la := relative_luminance(a)
	var lb := relative_luminance(b)
	return (maxf(la, lb) + 0.05) / (minf(la, lb) + 0.05)
