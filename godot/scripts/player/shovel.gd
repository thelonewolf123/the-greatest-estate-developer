extends Node3D
## Lloyd's all-steel shovel in both views. In third person it lies on his shoulder
## and the working clips swing it with both fists (people/holding.gd). In first person
## these are his own arms, cut out of his model: shoulders where they belong under the
## eyes, fists brought round the shaft, elbows hanging where elbows hang.

## Everything seen in first person is drawn at this size and as much closer, so it
## looks the same but does not poke through walls.
const VIEW_SCALE := 0.55
const EYES := Vector3(0, 1.665, .085)     ## between the eyes, in the model's own space
const LEFT_AT := .43                      ## the left fist's place on the shaft, metres past the right one

var wrist: Node3D                         ## the shovel in camera space (named for old callers)
var carried: Node3D                       ## the one in his hands as others see it
var holding: Holding
var skeleton: Skeleton3D
var packed := false: set = pack           ## true: no shovel anywhere, he is empty-handed
var stride := 0.0
var rig: Skeleton3D                       ## the first-person arms
var _root: Node3D
var _arms: Node3D
var _blade: Node3D                        ## his sword, drawn in place of the shovel in a fight
var _prop: Node3D
var _breath := 0.0
var _land := 0.0
var _was_air := false
var _size := 1.0

## Key poses of the right fist and the shaft's direction, in metres from the eyes
## (x right, y up, -z ahead), and how far the shoulders lean into it.
var rest_pos := Vector3(.21, -.275, -.43)
var rest_dir := Vector3(-.60, .13, -.79)
var rest_roll := 0.0
const LIFT_POS := Vector3(.24, -.24, -.36)
const LIFT_DIR := Vector3(-.30, .82, -.49)
const STRIKE_POS := Vector3(.13, -.24, -.60)
const STRIKE_DIR := Vector3(-.24, -.30, -.93)
const SWORD_DIR := Vector3(-.30, .62, -.72)
const LEAN := Vector3(0, -.03, -.17)


func setup(actor: Player) -> void:
	skeleton = actor.lloyd.figure.skeleton
	carried = Hands.thing("Shovel")
	skeleton.add_child(carried)
	holding = Holding.new()
	holding.name = "Holding"
	holding.tool_ = carried
	holding.player = actor.lloyd.figure.player
	skeleton.add_child(holding)
	build()


## Builds the first-person arms and shovel (also used by tools/shot_hands).
func build() -> void:
	_root = Node3D.new()
	_root.name = "View"
	_root.scale = Vector3.ONE * VIEW_SCALE
	add_child(_root)
	wrist = Node3D.new()
	wrist.name = "Prop"
	_root.add_child(wrist)
	_prop = Hands.thing("Shovel")
	wrist.add_child(_prop)
	_arms = (load(People.DIR + "lloyd_arms.glb") as PackedScene).instantiate()
	_root.add_child(_arms)
	_arms.rotation.y = PI
	rig = _arms.find_children("*", "Skeleton3D", true, false)[0]
	_size = rig.get_bone_global_rest(rig.find_bone("hips")).origin.y / People.HIPS
	for mi: MeshInstance3D in _arms.find_children("*", "MeshInstance3D", true, false):
		for i in mi.mesh.get_surface_count():
			mi.set_surface_override_material(i, People.material("lloyd", mi.mesh.surface_get_material(i).resource_name))
		mi.extra_cull_margin = 2.0
	for node: MeshInstance3D in find_children("*", "MeshInstance3D", true, false):
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


func pack(v: bool) -> void:
	packed = v
	if holding: holding.on = not v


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
	var bob := Vector3(sin(stride) * sway * .022, -absf(cos(stride)) * sway * .018 + sin(_breath * 1.6) * .004, 0)
	# Three key poses blended by the swing: rest, wound up (blade raised and
	# drawn back), driven in (blade stabbed down ahead of the feet).
	var sword: bool = _blade != null and _blade.visible
	var dir := (SWORD_DIR if sword else rest_dir).normalized().lerp(LIFT_DIR.normalized(), lift).lerp(STRIKE_DIR.normalized(), arc)
	var grip := rest_pos.lerp(LIFT_POS, lift).lerp(STRIKE_POS, arc) + bob + Vector3(0, -.05, 0) * _land
	var y := dir.normalized()
	var z := (Vector3.UP - y * y.dot(Vector3.UP)).normalized().rotated(y, rest_roll)
	if absf(y.dot(Vector3.UP)) > .98:
		z = Vector3.BACK
	wrist.transform = Transform3D(Basis(y.cross(z), y, z).orthonormalized(), grip)
	if not visible and is_inside_tree(): return
	# Shoulders: the body under the camera, leaning into the blow.
	var lean := LEAN * arc + Vector3(sin(stride) * sway * .01, 0, 0) + bob * .5
	_arms.position = lean - _arms.basis * EYES
	rig.reset_bone_poses()
	var to := _arms.transform.affine_inverse()
	var fist := to * grip
	var along := (to.basis * y).normalized()
	_reach("R", fist, -along, Vector3(-.55, -1, -.45))
	Hands.curl(rig, "R", "grip")
	if sword:
		Hands.reach(rig, "L", Vector3(.30, .95, .05), Basis(), Vector3(0, -1, -.3))
	else:
		_reach("L", fist + along * LEFT_AT, along, Vector3(.6, -1, -.35))
	Hands.curl(rig, "L", "grip")


## Nobody sees the shoulders, so one that is too far away simply comes along.
func _reach(side: String, grip: Vector3, x: Vector3, pole: Vector3) -> void:
	var i := rig.find_bone("upper_arm_" + side)
	var s := rig.get_bone_global_pose(i)
	var far := s.origin.distance_to(grip) - .50 * _size
	if far > 0.0:
		s.origin += (grip - s.origin).normalized() * far
		rig.set_bone_global_pose(i, s)
	Hands.hold(rig, side, grip, x, pole, 1.0, _size)


## Swap the shovel for the sword in Lloyd's hands (open world, first person).
func _arm_with(sword: bool) -> void:
	if sword and _blade == null:
		_blade = SwordArm.make_sword()
		wrist.add_child(_blade)
		_blade.rotation = Vector3(-PI / 2, 0, 0)          # the blade runs up the shaft's line
		_blade.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	if _blade: _blade.visible = sword
	_prop.visible = not sword


func pose(actor: Player, phase: float, delta: float) -> void:
	if actor.fight:
		_arm_with(actor.fight.armed())
		if actor.fight.busy(): phase = actor.fight.arm.at
		elif actor.fight.guard: phase = .2
	var first := actor.camera_rig.in_eyes()
	visible = first and not actor.input_locked and not packed
	holding.on = not packed and not actor._dead and not (actor.fight and actor.fight.armed())
	var speed := Vector2(actor.velocity.x,actor.velocity.z).length()
	pose_raw(phase, speed, delta, not actor.is_on_floor())
