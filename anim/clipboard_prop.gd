class_name ClipboardProp
## The morning checklist clipboard (tools/clipboard_assets.gd). Two forms:
##   ClipboardProp.make()        held: scenes/props/clipboard.tscn
##   ClipboardProp.make_hung()   on a wall hook: scenes/props/clipboard_hung.tscn
## Holding it: put the hand in the "hold_clipboard" pose, then
##   var clip := ClipboardProp.make()
##   ClipboardProp.hold_in(left_hand, clip)      # parents it to the palm bone at GripPoint
## Drawing on it: ClipboardProp.paper(clip) is a MeshInstance3D with one surface
## (material slot 0, UV 0..1, u left->right, v top->bottom, 21 x 29.7 cm). Keep
## writing below v = ClipboardAssets.PAPER_CLIP_V; the clip and pen cover the top.

const SCENE := "res://scenes/props/clipboard.tscn"
const SCENE_HUNG := "res://scenes/props/clipboard_hung.tscn"

static func make() -> Node3D:
	return (load(SCENE) as PackedScene).instantiate()

static func make_hung() -> Node3D:
	return (load(SCENE_HUNG) as PackedScene).instantiate()

## Attaches `clip` to the hand's palm bone so GripPoint (GripPointRight for a
## right hand) sits on the bone. The rig's 1.5x scale carries over.
static func hold_in(hand: HandRig, clip: Node3D) -> BoneAttachment3D:
	if clip.get_parent():
		clip.get_parent().remove_child(clip)
	var ba := hand.attach(clip, &"palm")
	var g: Node3D = clip.get_node("GripPoint" if hand.side < 0.0 else "GripPointRight")
	clip.transform = g.transform.affine_inverse()
	# Place it now, not at the skeleton's next update (it is read straight away
	# by tests and by code that attaches mid-frame).
	hand.update_now()
	ba.on_skeleton_update()
	var loop := clip.get_node_or_null("HangLoop") as Node3D
	if loop:
		loop.visible = false
	return ba

static func paper(clip: Node) -> MeshInstance3D:
	return clip.find_child("Paper", true, false) as MeshInstance3D
