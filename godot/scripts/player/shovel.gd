extends Node3D
## Lloyd's shovel in both views. In first person two hands hold it the way a
## labourer does: the right hand round the D-grip, the left hand down the shaft.
## Each finger is three jointed segments wrapped round the wood, so the grip
## reads as a hand at any angle; forearms run from the wrists to elbows fixed
## just below the screen, in Lloyd's linen shirt and coat sleeves.
const PROP = preload("res://assets/models/props/shovel.glb")

const SKIN := Color("e6ad89")
const KNUCKLE := Color("d39675")
const NAIL := Color("f2cfbd")
const LINEN := Color("f2ece2")
const COAT := Color("986337")
const FACING := Color("6f452c")

## Shaft points along the prop's +Y. The D-grip sits at y -0.41..-0.22 and the
## shaft (radius 1.5 cm) runs from -0.25 to the blade at 0.6.
const RIGHT_GRIP_Y := -0.385     ## centre of the D-grip's crossbar
const LEFT_GRIP_Y := 0.02
## The first-person shovel has a shorter shaft, so the blade sits in view
## instead of a metre away (the usual viewmodel cheat; third person is true size).
const SHORTEN := 0.3
const SHAFT_R := 0.0165
## Viewmodel scale: the whole rig is drawn at this size and proportionally
## closer, so it fills the frame like a held tool without clipping the near plane.
const VIEW_SCALE := 0.62

var wrist: Node3D            ## the prop in camera space (named for old callers)
var carried: Node3D
var skeleton: Skeleton3D
var forearm: int
var stride := 0.0
var _breath := 0.0
var _mats := {}
var _right: Node3D
var _left: Node3D
var _arms: Array = []
var _land := 0.0
var _blade: Node3D            ## shown instead of the shovel while Lloyd has his sword out
var _prop: Node3D
var _was_air := false

## Rest pose, tunable from tools/shot_hands.
## Where the right hand's grip sits and which way the shaft runs, in camera space.
var rest_pos := Vector3(.24, -.23, -.3)
var rest_dir := Vector3(-.22, .52, -.82)
var rest_roll := 0.0
const LIFT_POS := Vector3(.25, -.17, -.25)
const LIFT_DIR := Vector3(-.15, .85, -.45)
const STRIKE_POS := Vector3(.17, -.17, -.41)
const STRIKE_DIR := Vector3(-.2, -.2, -.95)


func setup(actor: Player) -> void:
	carried = PROP.instantiate()
	actor.body.add_child(carried)
	skeleton = actor.lloyd.find_children("*","Skeleton3D",true,false)[0]
	forearm = skeleton.find_bone("forearm_R")
	build()


## Builds the first-person prop and hands (also used by tools/shot_hands).
func build() -> void:
	wrist = Node3D.new()
	wrist.name = "Prop"
	add_child(wrist)
	var prop := PROP.instantiate()
	wrist.add_child(prop)
	_prop = prop
	_shorten(prop)
	_right = _hand(true, Vector3(0, RIGHT_GRIP_Y, 0), true)
	# The crossbar runs across the shaft: turn the right hand's wrap axis onto it.
	_right.rotate_object_local(Vector3.BACK, PI * .5)
	_left = _hand(false, Vector3(0, LEFT_GRIP_Y, 0), false)
	_arms = [
		_arm(_right, Vector3(.3, -.38, .02)),
		_arm(_left, Vector3(.08, -.42, -.06)),
	]
	for node in find_children("*","MeshInstance3D",true,false):
		(node as MeshInstance3D).cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func _shorten(prop: Node3D) -> void:
	for mi in prop.find_children("*", "MeshInstance3D", true, false):
		var n := str(mi.name)
		if n == "Shovel":
			# The shaft runs y -0.245..0.647: keep its bottom, cut its length.
			var k := (0.892 - SHORTEN) / 0.892
			mi.scale.y *= k
			mi.position.y += -0.245 * (1.0 - k)
		elif n.begins_with("Concave") or n == "Shovel_001":
			mi.position.y -= SHORTEN


func _mat(c: Color, rough := .7) -> StandardMaterial3D:
	var key := c.to_html()
	if _mats.has(key):
		return _mats[key]
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	m.rim_enabled = true
	m.rim = .25
	m.rim_tint = .6
	_mats[key] = m
	return m


func _capsule(parent: Node3D, a: Vector3, b: Vector3, r: float, c: Color) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var m := CapsuleMesh.new()
	m.radius = r
	m.height = a.distance_to(b) + 2.0 * r
	m.radial_segments = 12
	m.rings = 4
	mi.mesh = m
	mi.material_override = _mat(c)
	parent.add_child(mi)
	_orient(mi, a, b)
	return mi


func _orient(mi: Node3D, a: Vector3, b: Vector3) -> void:
	var d := b - a
	if d.length_squared() < 1e-10:
		d = Vector3.UP * 1e-4
	var up := d.normalized()
	var side := up.cross(Vector3.FORWARD if absf(up.dot(Vector3.FORWARD)) < .9 else Vector3.RIGHT).normalized()
	mi.transform = Transform3D(Basis(side, up, side.cross(up)), (a + b) * .5)


func _blob(parent: Node3D, at: Vector3, size: Vector3, c: Color, rot := Vector3.ZERO) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	var m := SphereMesh.new()
	m.radius = 1
	m.height = 2
	m.radial_segments = 16
	m.rings = 8
	mi.mesh = m
	mi.material_override = _mat(c)
	mi.position = at
	mi.rotation = rot
	mi.scale = size
	parent.add_child(mi)
	return mi


## One hand closed round the shaft. Local frame: +Y along the shaft, the palm
## on the -Z side, fingers wrapping round the far side. `right` mirrors the
## wrap so the thumb lands on the near side for both hands.
func _hand(right: bool, at: Vector3, d_grip: bool) -> Node3D:
	var h := Node3D.new()
	h.name = "RightHand" if right else "LeftHand"
	h.position = at
	wrist.add_child(h)
	var s := 1.0 if right else -1.0
	var wrap := SHAFT_R + (-.002 if d_grip else .0)
	# Palm: a thick rounded slab behind the shaft, its heel towards the wrist.
	_blob(h, Vector3(-.014 * s, -.004, -.03 - wrap * .55), Vector3(.04, .047, .02), SKIN)
	_blob(h, Vector3(-.004 * s, -.043, -.027 - wrap * .45), Vector3(.033, .025, .018), SKIN)
	# Four fingers stacked along the shaft, index at the top (towards the blade).
	var widths := [.0098, .0102, .0096, .0084]
	var lengths := [[.044, .026, .022], [.047, .029, .024], [.044, .027, .022], [.037, .021, .019]]
	for i in 4:
		var y := .031 - i * .0205
		var r: float = widths[i]
		var ring := wrap + r + .002
		var ang := -1.95
		var p := Vector3(cos(ang) * ring * s, y, sin(ang) * ring)
		var k := Vector3(-.03 * s, y - .004, -.028 - wrap * .55)
		_capsule(h, k, p, r * 1.05, SKIN)
		_blob(h, k, Vector3(r * 1.2, r * 1.1, r * 1.1), KNUCKLE)
		var segs: Array = lengths[i]
		for j in 3:
			var seg: float = segs[j]
			ang += seg / ring * (1.08 if j < 2 else .9)
			var q := Vector3(cos(ang) * ring * s, y - .0015 * j, sin(ang) * ring)
			var rr: float = r * (1.0 - .09 * j)
			_capsule(h, p, q, rr, SKIN)
			if j == 2:
				_blob(h, q + (q - p).normalized() * rr * .35, Vector3(rr * .8, rr * .45, rr * .75), NAIL)
			p = q
	# Thumb: from the heel of the palm across the front of the fingers.
	var t0 := Vector3(-.032 * s, -.03, -.03 - wrap * .45)
	var ta := -2.6
	var tring := wrap + .012
	var t1 := Vector3(cos(ta) * tring * s, -.004, sin(ta) * tring)
	_capsule(h, t0, t1, .0115, SKIN)
	var t2 := Vector3(cos(ta + .9) * tring * s, .012, sin(ta + .9) * (tring + .004))
	_capsule(h, t1, t2, .0105, SKIN)
	var t3 := Vector3(cos(ta + 1.55) * (tring + .006) * s, .026, sin(ta + 1.55) * (tring + .006))
	_capsule(h, t2, t3, .0095, SKIN)
	_blob(h, t3, Vector3(.0075, .006, .0065), NAIL)
	var wp := Node3D.new()
	wp.name = "Wrist"
	wp.position = Vector3(-.016 * s, -.07, -.045 - wrap * .45)
	h.add_child(wp)
	return h


func _arm(hand: Node3D, elbow: Vector3) -> Dictionary:
	return {"hand": hand, "elbow": elbow,
		"arm": _capsule(self, Vector3.ZERO, Vector3.UP * .2, .026, SKIN),
		"cuff": _capsule(self, Vector3.ZERO, Vector3.UP * .05, .034, LINEN),
		"band": _capsule(self, Vector3.ZERO, Vector3.UP * .02, .049, FACING),
		"sleeve": _capsule(self, Vector3.ZERO, Vector3.UP * .2, .046, COAT)}


func _place_arms() -> void:
	for a in _arms:
		var w: Vector3 = to_local((a.hand.get_node("Wrist") as Node3D).global_position)
		var e: Vector3 = a.elbow
		var dir: Vector3 = (e - w).normalized()
		var len := w.distance_to(e)
		var k := VIEW_SCALE
		_stretch(a.arm, w - dir * .012 * k, w + dir * minf(len, .12 * k), .025 * k)
		_stretch(a.cuff, w + dir * .07 * k, w + dir * .11 * k, .033 * k)
		_stretch(a.band, w + dir * .11 * k, w + dir * .13 * k, .048 * k)
		_stretch(a.sleeve, w + dir * .12 * k, e + dir * .12, .045 * k)


func _stretch(mi: MeshInstance3D, a: Vector3, b: Vector3, r: float) -> void:
	var m := mi.mesh as CapsuleMesh
	m.radius = r
	m.height = a.distance_to(b) + 2.0 * r
	_orient(mi, a, b)


## phase 0..1 through a dig; speed = ground speed; air = off the ground.
func pose_raw(phase: float, speed: float, delta: float, air := false) -> void:
	stride += speed * delta * 1.55
	_breath += delta
	if _was_air and not air:
		_land = 1.0
	_was_air = air
	_land = maxf(0.0, _land - delta * 4.0)
	var sway := minf(1.0, speed / 6.0)
	var wind := smoothstep(0, .28, phase)
	var hit := smoothstep(.28, .46, phase)
	var recovery := smoothstep(.58, 1, phase)
	var lift := wind - hit
	var arc := hit - recovery
	var bob := Vector3(sin(stride) * sway * .014, -absf(cos(stride)) * sway * .012 + sin(_breath * 1.6) * .0025, 0)
	# Three key poses blended by the swing: rest, wound up (blade raised and
	# drawn back), driven in (blade stabbed down ahead of the feet).
	var dir := rest_dir.normalized().lerp(LIFT_DIR.normalized(), lift).lerp(STRIKE_DIR.normalized(), arc)
	var grip := rest_pos.lerp(LIFT_POS, lift).lerp(STRIKE_POS, arc) + bob + Vector3(0, -.03, 0) * _land
	var y := dir.normalized()
	var z := (Vector3.UP - y * y.dot(Vector3.UP)).normalized().rotated(y, rest_roll)
	if absf(y.dot(Vector3.UP)) > .98:
		z = Vector3.BACK
	var b := Basis(y.cross(z), y, z).orthonormalized()
	b = b.scaled(Vector3.ONE * VIEW_SCALE)
	wrist.transform = Transform3D(b, grip - b * Vector3(0, RIGHT_GRIP_Y, 0))
	_place_arms()


## Swap the shovel for the sword in Lloyd's hands (open world, first person).
func _arm_with(sword: bool) -> void:
	if sword and _blade == null:
		_blade = SwordArm.make_sword()
		wrist.add_child(_blade)
		_blade.rotation = Vector3(-PI / 2, 0, 0)          # the blade runs up the shaft's line
		_blade.position = Vector3(0, RIGHT_GRIP_Y, 0)
	if _blade: _blade.visible = sword
	_prop.visible = not sword
	_left.visible = not sword
	for part in ["arm", "cuff", "band", "sleeve"]: _arms[1][part].visible = not sword


func pose(actor: Player, phase: float, delta: float) -> void:
	if actor.fight:
		_arm_with(actor.fight.armed())
		if actor.fight.busy(): phase = actor.fight.arm.at
		elif actor.fight.guard: phase = .2
	var first := actor.camera_rig.in_eyes()
	visible = first and not actor.input_locked
	carried.visible = not first and not actor._dead
	var speed := Vector2(actor.velocity.x,actor.velocity.z).length()
	pose_raw(phase, speed, delta, not actor.is_on_floor())
	var lift := smoothstep(0,.28,phase) - smoothstep(.28,.46,phase)
	var arc := smoothstep(.28,.46,phase) - smoothstep(.58,1,phase)
	if phase > 0 and forearm >= 0 and not (actor.fight and actor.fight.armed()):
		var bone := skeleton.global_transform * skeleton.get_bone_global_pose(forearm)
		carried.global_position = bone * Vector3(0,.25,0)
		carried.rotation = Vector3(-.86+.99*lift-1.18*arc,-.18+.54*arc,.15)
	else:
		carried.position = Vector3(-.14,1.09,.17)
		carried.rotation = Vector3(0,0,-.71)
