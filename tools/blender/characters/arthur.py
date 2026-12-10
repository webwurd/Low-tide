"""Arthur, the player character: a fully articulated, skinned body for a first-person game.

Built headless with Blender's Python module (bpy) and exported as GLB, like the props
(tools/blender/prop_kit.py, .claude/skills/blender-props). Run it with
tools/blender/build_character.sh arthur.

Conventions (glTF / Godot space, as the props): +Y up, 1 unit = 1 m, the character
faces +Z, his left side is +X, the origin is between the feet on the ground. A-pose rest
(arms 40 degrees below horizontal, palms toward the thighs, thumbs forward).
Height 1.83 m with the eyes at 1.72 m, the player camera's eye height (player/player.gd).

Skeleton: Godot's SkeletonProfileHumanoid bone names (Root, Hips, Spine, Chest,
UpperChest, Neck, Head, LeftEye, RightEye, Jaw, shoulders, arms, hands, three bones per
finger and thumb, legs, feet, toes), 56 bones, so any humanoid animation retargets onto
it. Finger bones are rolled so their local +Z is the palm side: a positive rotation
about local X curls a finger toward the palm (the same flexion as anim/hand_pose.gd).

Meshes, split so a first-person camera can hide what it is inside of and keep its
shadow: Head (neck up), Arms (shoulder to fingertips), Torso, Legs, plus CoatSkirt,
Collar, Cap, Buttons and Eyes. Clothes: the station's yellow oilskin coat (matching the
viewmodel sleeves), a navy roll-neck sweater, charcoal wool trousers, tall rubber boots
for wading, a knit watch cap.
"""
import math, os, sys
import bpy
import bmesh
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import prop_kit as K

OUT, _ = K.args()
K.begin(OUT, seed=11)

def BL(p):
    """Godot/glTF (x, y, z) -> Blender (x, -z, y)."""
    return Vector((p[0], -p[2], p[1]))

def V(x, y, z):
    return Vector((x, y, z))

def nrm(v):
    return v.normalized()

# ------------------------------------------------------------------ joints (left side, +X)
A_ANGLE = math.radians(40.0)
BODY_DECIMATE = 0.78
ARM = V(math.cos(A_ANGLE), -math.sin(A_ANGLE), 0.0)          # shoulder -> wrist (left)
PALM = V(-math.sin(A_ANGLE), -math.cos(A_ANGLE), 0.0)        # palm normal, down and in
THUMB_SIDE = V(0, 0, 1)                                      # thumbs forward

J = {}
J["Root"] = V(0, 0, 0)
J["Hips"] = V(0, 1.00, 0.0)
J["Spine"] = V(0, 1.10, 0.005)
J["Chest"] = V(0, 1.24, 0.0)
J["UpperChest"] = V(0, 1.37, -0.01)
J["Neck"] = V(0, 1.55, -0.025)
J["Head"] = V(0, 1.635, -0.005)
J["HeadTop"] = V(0, 1.83, 0.0)
J["Jaw"] = V(0, 1.665, 0.03)
J["JawTip"] = V(0, 1.605, 0.092)
J["LeftEye"] = V(0.033, 1.72, 0.072)
J["LeftShoulder"] = V(0.03, 1.50, -0.012)
J["LeftUpperArm"] = V(0.185, 1.475, -0.025)
J["LeftLowerArm"] = J["LeftUpperArm"] + ARM * 0.30 + V(0, 0, -0.012)
J["LeftHand"] = J["LeftLowerArm"] + ARM * 0.265 + V(0, 0, 0.018)
J["LeftUpperLeg"] = V(0.095, 0.955, 0.005)
J["LeftLowerLeg"] = V(0.105, 0.52, 0.02)
J["LeftFoot"] = V(0.11, 0.095, -0.015)
J["LeftToes"] = V(0.115, 0.028, 0.115)
J["LeftToeTip"] = V(0.115, 0.024, 0.20)

# Hand: same proportions as the factory viewmodel hand (tools/hand_assets.gd), life size.
FINGERS = {  # name: (offset toward the thumb, splay deg toward the thumb, lengths, MCP shortfall)
    "Index": (0.028, 4.0, (0.040, 0.024, 0.0195), 0.0),
    "Middle": (0.009, 0.0, (0.044, 0.027, 0.0205), -0.003),
    "Ring": (-0.010, -4.0, (0.041, 0.026, 0.020), 0.0),
    "Little": (-0.027, -9.0, (0.032, 0.0195, 0.018), 0.008),
}
THUMB_LEN = (0.044, 0.031, 0.0265)
SEG = ("Proximal", "Intermediate", "Distal")
TSEG = ("Metacarpal", "Proximal", "Distal")

def mirror(v):
    return V(-v.x, v.y, v.z)

def hand_chains(side):
    """Finger and thumb chains for one hand: {bone: (head, tail, palm_dir)} in Godot space."""
    s = 1.0 if side == "Left" else -1.0
    wrist = J["LeftHand"] if s > 0 else mirror(J["LeftHand"])
    a = ARM if s > 0 else mirror(ARM)
    n = PALM if s > 0 else mirror(PALM)
    w = THUMB_SIDE
    out = {}
    for f, (off, splay, lens, short) in FINGERS.items():
        d = nrm(a * math.cos(math.radians(splay)) + w * math.sin(math.radians(splay)))
        p = wrist + a * (0.095 - short) + w * off - n * 0.002
        for k in range(3):
            q = p + d * lens[k]
            out["%s%s%s" % (side, f, SEG[k])] = (p, q, n)
            p = q
    t = nrm(a * math.cos(math.radians(40)) + w * math.sin(math.radians(40)))
    t = nrm(t * math.cos(math.radians(15)) + n * math.sin(math.radians(15)))
    pad = nrm(-w + n * 0.6)
    pad = nrm(pad - t * pad.dot(t))
    p = wrist + a * 0.025 + w * 0.020 + n * 0.008
    for k in range(3):
        q = p + t * THUMB_LEN[k]
        out["%sThumb%s" % (side, TSEG[k])] = (p, q, pad)
        p = q
    return out

def finger_parent(side, name):
    """Hand -> metacarpal/proximal -> ... : the previous segment of the same digit."""
    for digit, segs in (("Thumb", TSEG), ) + tuple((f, SEG) for f in FINGERS):
        if name.startswith(side + digit):
            k = segs.index(name[len(side + digit):])
            return side + "Hand" if k == 0 else side + digit + segs[k - 1]
    return side + "Hand"

# ------------------------------------------------------------------ armature
def build_armature():
    arm = bpy.data.armatures.new("ArthurSkeleton")
    ob = bpy.data.objects.new("Arthur", arm)
    bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    eb = arm.edit_bones
    fwd = BL(V(0, 0, 1))

    def bone(name, head, tail, parent=None, roll_to=None, deform=True):
        b = eb.new(name)
        b.head = BL(head); b.tail = BL(tail)
        b.align_roll(roll_to if roll_to is not None else fwd)
        b.use_deform = deform
        if parent:
            b.parent = eb[parent]
            b.use_connect = False
        return b

    bone("Root", J["Root"], V(0, 0, 0.15), roll_to=BL(V(0, 1, 0)), deform=False)
    bone("Hips", J["Hips"], J["Spine"], "Root")
    bone("Spine", J["Spine"], J["Chest"], "Hips")
    bone("Chest", J["Chest"], J["UpperChest"], "Spine")
    bone("UpperChest", J["UpperChest"], J["Neck"], "Chest")
    bone("Neck", J["Neck"], J["Head"], "UpperChest")
    bone("Head", J["Head"], J["HeadTop"], "Neck")
    bone("Jaw", J["Jaw"], J["JawTip"], "Head", roll_to=BL(V(0, 1, 0)))
    for side, s in (("Left", 1.0), ("Right", -1.0)):
        m = (lambda v: v) if s > 0 else mirror
        bone(side + "Eye", m(J["LeftEye"]), m(J["LeftEye"]) + V(0, 0, 0.025), "Head", roll_to=BL(V(0, 1, 0)))
        bone(side + "Shoulder", m(J["LeftShoulder"]), m(J["LeftUpperArm"]), "UpperChest")
        bone(side + "UpperArm", m(J["LeftUpperArm"]), m(J["LeftLowerArm"]), side + "Shoulder")
        bone(side + "LowerArm", m(J["LeftLowerArm"]), m(J["LeftHand"]), side + "UpperArm")
        wrist = m(J["LeftHand"])
        a = ARM if s > 0 else mirror(ARM)
        n = PALM if s > 0 else mirror(PALM)
        bone(side + "Hand", wrist, wrist + a * 0.095, side + "LowerArm", roll_to=BL(n))
        for name, (h, t, pal) in hand_chains(side).items():
            bone(name, h, t, finger_parent(side, name), roll_to=BL(pal))
        bone(side + "UpperLeg", m(J["LeftUpperLeg"]), m(J["LeftLowerLeg"]), "Hips")
        bone(side + "LowerLeg", m(J["LeftLowerLeg"]), m(J["LeftFoot"]), side + "UpperLeg")
        bone(side + "Foot", m(J["LeftFoot"]), m(J["LeftToes"]), side + "LowerLeg", roll_to=BL(V(0, 1, 0)))
        bone(side + "Toes", m(J["LeftToes"]), m(J["LeftToeTip"]), side + "Foot", roll_to=BL(V(0, 1, 0)))
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob

# ------------------------------------------------------------------ body (skin modifier)
class Graph:
    def __init__(self):
        self.v = []; self.r = []; self.e = []
    def add(self, p, rx, rz=None):
        self.v.append(p); self.r.append((rx, rz if rz is not None else rx)); return len(self.v) - 1
    def chain(self, start, pts):
        prev = start
        for p in pts:
            i = self.add(*p)
            self.e.append((prev, i)); prev = i
        return prev

def build_body():
    g = Graph()
    # Torso, bulky with the coat over a sweater. (point, half-width, half-depth)
    pelvis = g.add(V(0, 0.90, 0.0), 0.155, 0.12)
    top = g.chain(pelvis, [
        (V(0, 1.00, 0.0), 0.172, 0.13), (V(0, 1.12, 0.008), 0.165, 0.128),
        (V(0, 1.27, 0.006), 0.184, 0.138), (V(0, 1.40, -0.008), 0.19, 0.132)])
    yoke = g.chain(top, [(V(0, 1.49, -0.016), 0.15, 0.11)])
    head = g.chain(yoke, [
        (V(0, 1.555, -0.022), 0.066, 0.066), (V(0, 1.605, -0.012), 0.056, 0.058),
        (V(0, 1.645, 0.022), 0.066, 0.082), (V(0, 1.712, 0.008), 0.083, 0.098),
        (V(0, 1.785, -0.002), 0.078, 0.09), (V(0, 1.822, -0.004), 0.04, 0.045)])
    mid_head = head - 2
    g.chain(mid_head, [(V(0, 1.690, 0.094), 0.017, 0.015), (V(0, 1.680, 0.110), 0.011, 0.011)])  # nose
    for s in (1.0, -1.0):
        m = (lambda v: v) if s > 0 else mirror
        g.chain(mid_head, [(m(V(0.078, 1.708, -0.004)), 0.014, 0.02), (m(V(0.088, 1.708, -0.006)), 0.01, 0.018)])  # ears
        # Arm: shoulder cap, sleeve, cuff, wrist, hand, fingers.
        sh = m(J["LeftUpperArm"]); el = m(J["LeftLowerArm"]); wr = m(J["LeftHand"])
        a = ARM if s > 0 else mirror(ARM)
        cuff = g.chain(top, [(m(V(0.12, 1.45, -0.02)), 0.09, 0.08), (sh, 0.08, 0.075),
            (sh.lerp(el, 0.5), 0.07, 0.068), (el, 0.064, 0.062), (el.lerp(wr, 0.5), 0.06, 0.058),
            (wr - a * 0.035, 0.058, 0.056), (wr - a * 0.028, 0.044, 0.042), (wr - a * 0.004, 0.038, 0.036)])
        wrist = g.chain(cuff, [(wr + a * 0.012, 0.03, 0.021)])
        palm = g.chain(wrist, [(wr + a * 0.055, 0.04, 0.016)])
        hc = hand_chains("Left" if s > 0 else "Right")
        for f in FINGERS:
            chain = [hc["%s%s%s" % ("Left" if s > 0 else "Right", f, k)] for k in SEG]
            rr = {"Index": 0.0092, "Middle": 0.0095, "Ring": 0.0088, "Little": 0.0078}[f]
            g.chain(palm, [(chain[0][0], rr, rr * 0.9), (chain[0][1], rr * 0.95, rr * 0.85), (chain[1][1], rr * 0.88, rr * 0.8),
                           (chain[2][1] - (chain[2][1] - chain[2][0]) * 0.15, rr * 0.8, rr * 0.72)])
        tc = [hc["%sThumb%s" % ("Left" if s > 0 else "Right", k)] for k in TSEG]
        g.chain(wrist, [(tc[0][0].lerp(tc[0][1], 0.45), 0.017, 0.014), (tc[1][0], 0.0125, 0.011), (tc[2][0], 0.011, 0.0095),
                        (tc[2][1] - (tc[2][1] - tc[2][0]) * 0.15, 0.0095, 0.008)])
        # Leg: trouser thigh, knee, boot shaft, ankle, foot.
        hip = m(V(0.095, 0.875, 0.005)); kn = m(J["LeftLowerLeg"]); an = m(J["LeftFoot"])
        ankle = g.chain(pelvis, [(hip, 0.095, 0.098), (hip.lerp(kn, 0.5), 0.083, 0.088), (kn, 0.068, 0.072),
            (m(V(0.106, 0.44, 0.012)), 0.07, 0.074), (m(V(0.108, 0.30, 0.0)), 0.068, 0.072),
            (m(V(0.11, 0.17, -0.01)), 0.06, 0.064), (an, 0.056, 0.062)])
        g.chain(ankle, [(m(V(0.112, 0.06, 0.05)), 0.052, 0.04), (m(V(0.114, 0.045, 0.15)), 0.05, 0.034),
                        (m(V(0.115, 0.042, 0.205)), 0.03, 0.026)])
        g.chain(ankle, [(m(V(0.11, 0.05, -0.055)), 0.046, 0.04)])                                    # heel
    me = bpy.data.meshes.new("BodySkin")
    me.from_pydata([BL(p) for p in g.v], g.e, [])
    ob = bpy.data.objects.new("Body", me)
    bpy.context.scene.collection.objects.link(ob)
    sk = ob.modifiers.new("skin", "SKIN")
    sk.branch_smoothing = 0.6
    sk.use_smooth_shade = True
    for i, (rx, rz) in enumerate(g.r):
        d = me.skin_vertices[0].data[i]
        d.radius = (rx, rz)
        d.use_root = (i == pelvis)
    sub = ob.modifiers.new("sub", "SUBSURF")
    sub.levels = 2; sub.render_levels = 2
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.modifier_apply(modifier="skin")
    bpy.ops.object.modifier_apply(modifier="sub")
    # Twice-subdivided skin is smooth but the fingers make it dense: collapse only the hands
    # (a vertex group limits the decimation), so the torso, legs and head keep their curves.
    vg = ob.vertex_groups.new(name="dense")
    for v in ob.data.vertices:
        g = V(v.co.x, v.co.z, -v.co.y)
        side = 1.0 if g.x > 0 else -1.0
        t, wt = along_arm(g, side)
        if abs(g.x) > 0.3 and t > wt - 0.01:
            vg.add([v.index], 1.0, "REPLACE")
    hand_frac = len([v for v in ob.data.vertices if any(gr.group == vg.index for gr in v.groups)]) / len(ob.data.vertices)
    dec = ob.modifiers.new("dec", "DECIMATE")
    dec.ratio = 1.0 - BODY_DECIMATE * hand_frac        # remove about that share of the hands only
    dec.vertex_group = "dense"
    dec.vertex_group_factor = 1.0
    bpy.ops.object.modifier_apply(modifier="dec")
    ob.vertex_groups.remove(ob.vertex_groups["dense"])
    for p in ob.data.polygons:
        p.use_smooth = True
    return ob

# ------------------------------------------------------------------ textures + materials
def tex(name, base, dark, size=512, grain=(8, 16, 32, 64), ribs=0, rib_axis=0, speck=0.0, mottle=0.25):
    n = K.fbm(size, grain)
    big = K.fbm(size, (2, 3, 5))
    col = np.array(dark)[None, None] + (np.array(base) - np.array(dark))[None, None] * (n * (1 - mottle) + big * mottle)[..., None]
    if ribs:
        xs = np.linspace(0, ribs * 2 * math.pi, size, dtype=np.float32)
        r = (np.sin(xs) * 0.5 + 0.5) ** 1.5
        r = r[None, :] if rib_axis == 0 else r[:, None]
        col = col * (0.82 + 0.18 * r[..., None])
    if speck:
        s = (K.rng.random((size, size)) > 1 - speck).astype(np.float32)
        col = col * (1 - 0.15 * s[..., None])
    img = (np.clip(col, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
    p = os.path.join(OUT, name + ".png")
    Image.fromarray(img).filter(ImageFilter.GaussianBlur(0.6)).save(p)
    return p

def lin(hexs):
    c = [int(hexs[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [x ** 2.2 for x in c]

def make_materials():
    M = {}
    M["oilskin"] = K.mat_image("Oilskin", tex("oilskin", lin("c99434"), lin("8a5f1c"), 1024, (6, 12, 24, 48), mottle=0.35), 0.55)
    M["sweater"] = K.mat_image("Sweater", tex("sweater", lin("414a5c"), lin("262b36"), 512, (16, 32, 64), ribs=48), 0.95)
    M["knit"] = K.mat_image("Knit", tex("knit", lin("3f4656"), lin("252a34"), 512, (16, 32, 64), ribs=36), 0.95)
    M["trousers"] = K.mat_image("Trousers", tex("trousers", lin("4a443c"), lin("2c2924"), 512, (16, 32, 64, 128), speck=0.05), 0.92)
    M["boots"] = K.mat_image("Boots", tex("boots", lin("2c322d"), lin("161a17"), 512, (4, 8, 16), mottle=0.4), 0.42)
    M["skin"] = K.mat_image("Skin", tex("skin", lin("d39878"), lin("bd8063"), 512, (2, 4, 8), mottle=0.5), 0.62)
    M["beard"] = K.mat_image("Beard", tex("beard", lin("6a584a"), lin("4a3c32"), 512, (32, 64, 128), mottle=0.2, speck=0.08), 0.9)
    M["cap"] = K.mat_image("Cap", tex("cap", lin("6a3a32"), lin("3c201c"), 512, (16, 32, 64), ribs=40), 0.95)
    M["corduroy"] = K.mat_image("Corduroy", tex("corduroy", lin("5a4632"), lin("33271c"), 512, (16, 32), ribs=60, rib_axis=1), 0.9)
    M["horn"] = K.mat_plain("Horn", lin("3a2a1e"), 0.45, 0.0)
    # Every material is single-sided except the coat skirt, whose inside shows at the opening.
    for m in M.values():
        m.use_backface_culling = True
    M["oilskin_2s"] = M["oilskin"].copy(); M["oilskin_2s"].name = "OilskinLining"
    M["oilskin_2s"].use_backface_culling = False
    M["eye"] = K.mat_plain("Eye", lin("1e1a18"), 0.25, 0.0)
    M["eye"].use_backface_culling = True
    return M

# ------------------------------------------------------------------ regions, weights, parts
LEG_BONES = ("UpperLeg", "LowerLeg", "Foot", "Toes")
ARM_BONES = ("UpperArm", "LowerArm", "Hand", "Thumb", "Index", "Middle", "Ring", "Little")

def along_arm(p, s):
    """Distance along the arm line from the shoulder joint (Godot space), and the line's end."""
    m = (lambda v: v) if s > 0 else mirror
    sh = m(J["LeftUpperArm"]); wr = m(J["LeftHand"])
    a = ARM if s > 0 else mirror(ARM)
    return (p - sh).dot(a), (wr - sh).dot(a)

def assign_body_materials(ob, M):
    order = ["oilskin", "sweater", "knit", "trousers", "boots", "skin", "beard"]
    for k in order:
        ob.data.materials.append(M[k])
    idx = {k: i for i, k in enumerate(order)}
    me = ob.data
    for p in me.polygons:
        c = Vector(p.center); g = V(c.x, c.z, -c.y)
        mat = "oilskin"
        arm_side = 1.0 if g.x > 0 else -1.0
        t, wrist_t = along_arm(g, arm_side)
        on_arm = abs(g.x) > 0.17 and g.y > 0.95
        if on_arm:
            if t > wrist_t + 0.004:
                mat = "skin"
            elif t > wrist_t - 0.031:
                mat = "knit"
        elif g.y > 1.60:
            mat = "skin"
            # A short winter beard on the jaw and chin, and hair below the cap at the back.
            if g.y < 1.668 + 0.04 * max(0.0, -g.z) and g.z > -0.045:
                mat = "beard"
            if g.y > 1.70 and g.z < -0.02:
                mat = "beard"
        elif g.y > 1.505:
            mat = "sweater"
        elif g.y < 0.93:
            mat = "boots" if g.y < 0.45 else "trousers"
        p.material_index = idx[mat]

def skin_to_armature(body, rig):
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True); rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    missing = sum(1 for v in body.data.vertices if not v.groups)
    print("auto weights: %d vertices without a bone" % missing)

def rigid(ob, rig, bone_weights):
    """Parent a part to the armature with fixed weights: [(bone, w), ...] or a callable(p) -> list."""
    for b in rig.data.bones:
        ob.vertex_groups.new(name=b.name)
    for v in ob.data.vertices:
        g = V(v.co.x, v.co.z, -v.co.y)
        bw = bone_weights(g) if callable(bone_weights) else bone_weights
        tot = sum(w for _, w in bw) or 1.0
        for b, w in bw:
            if w > 0:
                ob.vertex_groups[b].add([v.index], w / tot, "REPLACE")
    ob.parent = rig
    mod = ob.modifiers.new("Armature", "ARMATURE"); mod.object = rig

def _labels(body):
    """Each face's part (Head / Arms / Legs / Torso) by the dominant bone of its vertices."""
    names = {g.index: g.name for g in body.vertex_groups}
    me = body.data
    dom = []
    for v in me.vertices:
        best = max(v.groups, key=lambda e: e.weight, default=None)
        dom.append(names[best.group] if best else "Hips")
    out = []
    for poly in me.polygons:
        votes = {}
        for vi in poly.vertices:
            n = dom[vi]
            k = ("Legs" if any(b in n for b in LEG_BONES) else
                 "Arms" if any(b in n for b in ARM_BONES) else
                 "Head" if n in ("Head", "Jaw", "LeftEye", "RightEye") else "Torso")
            votes[k] = votes.get(k, 0) + 1
        lab = max(votes, key=votes.get)
        if lab == "Torso" and Vector(poly.center).z > 1.585:      # Blender z = height
            lab = "Head"
        out.append(lab)
    return out

def split_parts(body):
    """Separate Body into Head / Arms / Legs / Torso so a first-person camera can hide some."""
    out = {}
    for name in ("Head", "Arms", "Legs"):
        labels = _labels(body)
        bpy.ops.object.select_all(action="DESELECT")
        body.select_set(True); bpy.context.view_layer.objects.active = body
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="DESELECT")
        bpy.ops.object.mode_set(mode="OBJECT")
        for p, l in zip(body.data.polygons, labels):
            p.select = (l == name)
        bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.separate(type="SELECTED"); bpy.ops.object.mode_set(mode="OBJECT")
        new = [o for o in bpy.context.selected_objects if o != body][0]
        new.name = "Body" + name; new.data.name = "Body" + name
        out[name] = new
    body.name = "BodyTorso"; body.data.name = "BodyTorso"
    out["Torso"] = body
    return out

# ------------------------------------------------------------------ clothing pieces
def loft(name, rings, mat, open_from=None):
    """Rings of equal size joined into a tube. Rings at index >= open_from leave the
    first quad (the front, at angle 0) open: a coat's front opening."""
    bm = bmesh.new()
    vs = [[bm.verts.new(BL(p)) for p in r] for r in rings]
    n = len(rings[0])
    for i, (a, b) in enumerate(zip(vs, vs[1:])):
        for k in range(n):
            if open_from is not None and i >= open_from and k == n - 1:
                continue
            bm.faces.new((a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    return ob

def ellipse(cy, rx, rz, cz=0.0, n=28, fold=None, overlap=0.0):
    """A ring around the body; angle 0 is the front. With `overlap`, the two front edges
    (first and last points) cross by that much, so an open front still reads as closed."""
    pts = []
    for k in range(n):
        a = 2 * math.pi * (k + 0.5) / n
        r = 1.0 + (fold(a) if fold else 0.0)
        x = math.sin(a) * rx * r; z = math.cos(a) * rz * r + cz
        if overlap and k == 0:
            x -= overlap; z += 0.004
        if overlap and k == n - 1:
            x += overlap
        pts.append(V(x, cy, z))
    return pts

def coat_skirt(M):
    rings = []
    hgts = [1.04, 0.96, 0.88, 0.80, 0.72, 0.655, 0.635]
    for i, y in enumerate(hgts):
        t = min(i / (len(hgts) - 2), 1.0)
        rx = 0.181 + 0.045 * t ** 1.2; rz = 0.139 + 0.04 * t ** 1.2
        fold = (lambda a, t=t: 0.035 * t * math.sin(5 * a + 0.7) + 0.02 * t * math.sin(9 * a))
        if i == len(hgts) - 1:
            rx -= 0.008; rz -= 0.008          # hem turns in
        rings.append(ellipse(y, rx, rz, 0.004, 32, fold, overlap=0.012 * t))
    # Open below the last button (y ~ 0.96): the striding leg comes through the front opening.
    return loft("CoatSkirt", rings, M["oilskin_2s"], open_from=1)

def collar(M):
    rings = [ellipse(1.49, 0.115, 0.095, -0.018, 24), ellipse(1.53, 0.12, 0.105, -0.012, 24),
             ellipse(1.575, 0.10, 0.092, -0.01, 24), ellipse(1.585, 0.085, 0.08, -0.012, 24)]
    return loft("Collar", rings, M["corduroy"])

def cap(M):
    # Knit watch cap with a turned-up brim, sitting on the head's top.
    rings = []
    for y, rx, rz in [(1.735, 0.092, 0.106), (1.74, 0.096, 0.11), (1.765, 0.096, 0.11), (1.772, 0.09, 0.104),
                      (1.80, 0.083, 0.096), (1.828, 0.066, 0.076), (1.848, 0.038, 0.044), (1.855, 0.012, 0.014)]:
        rings.append(ellipse(y, rx, rz, -0.004, 24, lambda a: 0.012 * math.sin(12 * a)))
    return loft("Cap", rings, M["cap"])

def buttons(M, torso):
    """Horn toggles down the coat front, each placed on the torso's surface by a ray cast."""
    from mathutils.bvhtree import BVHTree
    dg = bpy.context.evaluated_depsgraph_get()
    tree = BVHTree.FromObject(torso, dg)
    bm = bmesh.new()
    for y in (1.405, 1.29, 1.175, 1.06):
        hit, _, _, _ = tree.ray_cast(BL(V(0.0, y, 0.5)), BL(V(0, 0, -1)))
        z = (-hit.y if hit else 0.13) + 0.004
        p = V(0.0, y, z)
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=10, radius1=0.0075, radius2=0.0075, depth=0.034,
                              matrix=Matrix.Translation(BL(p)) @ Matrix.Rotation(math.radians(90), 4, "Y"))
    me = bpy.data.meshes.new("Buttons"); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("Buttons", me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(M["horn"])
    return ob

def eyes(M, head):
    """Two dark eyes set into the face: ray-cast onto the head, sunk to half their radius."""
    from mathutils.bvhtree import BVHTree
    tree = BVHTree.FromObject(head, bpy.context.evaluated_depsgraph_get())
    bm = bmesh.new()
    for s in (1.0, -1.0):
        hit, _, _, _ = tree.ray_cast(BL(V(0.033 * s, 1.72, 0.5)), BL(V(0, 0, -1)))
        z = (-hit.y if hit else 0.09) - 0.004
        bmesh.ops.create_uvsphere(bm, u_segments=10, v_segments=6, radius=0.0085,
                                  matrix=Matrix.Translation(BL(V(0.033 * s, 1.72, z))))
    me = bpy.data.meshes.new("Eyes"); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("Eyes", me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(M["eye"])
    for p in me.polygons:
        p.use_smooth = True
    return ob

def smart_uv(ob, scale=1.0):
    bpy.ops.object.select_all(action="DESELECT")
    ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT")
    bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.01, scale_to_bounds=False)
    bpy.ops.object.mode_set(mode="OBJECT")

# ------------------------------------------------------------------ build
rig = build_armature()
M = make_materials()
body = build_body()
assign_body_materials(body, M)
skin_to_armature(body, rig)
parts = split_parts(body)
sk = coat_skirt(M)
def skirt_w(p):
    # The hem follows the thighs, the waist the hips. Each front panel follows its own leg
    # (the coat is open there); the back is shared by both legs.
    t = min(1.0, max(0.0, (1.0 - p.y) / 0.36)) ** 1.3
    front = min(1.0, max(0.0, p.z / 0.12))
    share = 0.5 + 0.5 * front                      # 0.5 at the back, 1 at the front
    lat = min(1.0, max(0.0, 0.5 + p.x / 0.2))
    wl = 0.65 * t * (lat if front < 0.5 else (1.0 if p.x > 0 else 0.0) * share + lat * (1 - share))
    wr = 0.65 * t * ((1 - lat) if front < 0.5 else (1.0 if p.x <= 0 else 0.0) * share + (1 - lat) * (1 - share))
    return [("Hips", max(0.0, 1.0 - wl - wr)), ("LeftUpperLeg", wl), ("RightUpperLeg", wr)]
rigid(sk, rig, skirt_w)
co = collar(M); rigid(co, rig, lambda p: [("UpperChest", 1.0 - min(1, max(0, (p.y - 1.5) / 0.08)) * 0.5), ("Neck", min(1, max(0, (p.y - 1.5) / 0.08)) * 0.5)])
ca = cap(M); rigid(ca, rig, [("Head", 1.0)])
bu = buttons(M, parts["Torso"]); rigid(bu, rig, lambda p: [("UpperChest" if p.y > 1.33 else "Chest" if p.y > 1.2 else "Spine" if p.y > 1.1 else "Hips", 1.0)])
ey = eyes(M, parts["Head"]); rigid(ey, rig, lambda p: [("LeftEye" if p.x > 0 else "RightEye", 1.0)])
for ob in list(parts.values()) + [sk, co, ca]:
    smart_uv(ob)
for ob in (bu, ey):
    smart_uv(ob)

# Report.
bpy.context.view_layer.update()
for ob in bpy.data.objects:
    if ob.type == "MESH":
        ob.data.calc_loop_triangles()
        print("part %-10s %6d tris  materials %s" % (ob.name, len(ob.data.loop_triangles), [m.name for m in ob.data.materials]))
print("bones", len(rig.data.bones))
bpy.ops.object.select_all(action="SELECT")
path = os.path.join(OUT, "arthur.glb")
bpy.ops.export_scene.gltf(filepath=path, export_format="GLB", export_yup=True, export_apply=True,
                          export_skins=True, export_animations=False, export_materials="EXPORT")
print("EXPORTED", path, os.path.getsize(path), "bytes")
