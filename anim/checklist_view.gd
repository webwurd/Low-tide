class_name ChecklistView extends Node3D
## The morning list as a physical clipboard in Arthur's left hand (first-person viewmodel),
## raised and lowered like a pocket watch. It comes up by itself when the morning starts
## and when a job is finished (so the tick is seen being drawn), and any time you hold
## the "checklist" key. The page is a ChecklistSheet rendered by a SubViewport; the same
## texture is on the clipboard hung on the cottage wall (Interiors.hang_checklist).
##
## It only shows in the morning, once the game is running (the HUD slip's `active` flag
## says so), and only when the player chose "Clipboard" in Settings > Morning list.

const HIDDEN_POS := Vector3(-0.28, -0.85, -0.42)
const HIDDEN_ROT := Vector3(0.9, 0.2, 0.1)
const SHOWN_POS := Vector3(-0.10, -0.24, -0.50)
const SHOWN_ROT := Vector3(0.95, 0.05, 0.0)

var raise := 0.0                       # 0 lowered .. 1 raised
var viewport: SubViewport
var sheet: ChecklistSheet
var hand: HandRig
var clip: Node3D
var _list: MorningList
var _hold := 0.0                       # seconds left to stay raised (counts only while shown is allowed)
var _delay := 0.0                      # seconds to wait before raising
var _toggled := false

func _ready() -> void:
	viewport = SubViewport.new()
	viewport.size = Vector2i(ChecklistSheet.SIZE)
	viewport.transparent_bg = false
	viewport.disable_3d = true
	viewport.gui_disable_input = true
	viewport.render_target_update_mode = SubViewport.UPDATE_ONCE
	add_child(viewport)
	sheet = ChecklistSheet.new()
	viewport.add_child(sheet)
	hand = HandRig.new(-1.0)
	hand.set_pose(&"hold_clipboard")
	add_child(hand)
	clip = ClipboardProp.make()
	ClipboardProp.hold_in(hand, clip)
	apply_texture(clip)
	position = HIDDEN_POS
	rotation = HIDDEN_ROT
	visible = false
	DayDirector.day_started.connect(func(_d): pop(6.0, 1.2))
	DayDirector.ritual_done.connect(func(_id): pop(3.2, 0.25))

func setup(list: MorningList) -> void:
	_list = list

func texture() -> Texture2D:
	return viewport.get_texture()

## Puts the sheet's texture on a clipboard's paper (held or hung).
func apply_texture(prop: Node) -> void:
	var paper := ClipboardProp.paper(prop)
	if paper == null:
		return
	var base := paper.get_active_material(0)
	var m: StandardMaterial3D = base.duplicate() if base is StandardMaterial3D else StandardMaterial3D.new()
	m.albedo_texture = viewport.get_texture()
	m.albedo_color = Color.WHITE
	# Paper reads as paper in any room light: a little of the page is emitted.
	m.emission_enabled = true
	m.emission_texture = viewport.get_texture()
	m.emission_energy_multiplier = 0.55
	paper.set_surface_override_material(0, m)

## Raise for `seconds` (after `delay`). Counts down only while the clipboard is allowed.
func pop(seconds: float, delay := 0.0) -> void:
	_hold = maxf(_hold, seconds)
	_delay = delay

## Allowed: morning, game running, the Clipboard style is chosen.
func allowed() -> bool:
	if _list == null or not _list.active:
		return false
	if DayDirector.phase != DayDirector.Phase.MORNING:
		return false
	return int(Settings.v("morning_list_style")) == 0

func wanted() -> bool:
	if Input.is_action_just_pressed("checklist") and Settings.v("toggle_watch"):
		_toggled = not _toggled
	var held: bool = _toggled if Settings.v("toggle_watch") else Input.is_action_pressed("checklist")
	return held or (_hold > 0.0 and _delay <= 0.0)

func _process(delta: float) -> void:
	var ok := allowed()
	if ok:
		if _delay > 0.0:
			_delay -= delta
		elif _hold > 0.0:
			_hold -= delta
	else:
		_toggled = false
	var up := ok and wanted()
	var dur := 0.12 if UiTheme.reduced_motion() else 0.5
	raise = move_toward(raise, 1.0 if up else 0.0, delta / dur)
	visible = raise > 0.001
	if not visible:
		return
	var e := smoothstep(0.0, 1.0, raise)
	var sway := Vector3.ZERO if UiTheme.reduced_motion() else Vector3(sin(Time.get_ticks_msec() * 0.0011) * 0.004, sin(Time.get_ticks_msec() * 0.0014) * 0.004, 0.0)
	position = HIDDEN_POS.lerp(SHOWN_POS, e) + sway
	rotation = HIDDEN_ROT.lerp(SHOWN_ROT, e)
