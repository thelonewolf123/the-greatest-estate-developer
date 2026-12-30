extends Node3D
## Lloyd's shovel in both views. In third person it lies on his shoulder
## and the working clips swing it with both fists (people/holding.gd). In first person
## these are his own arms, cut out of his model: shoulders where they belong under the
## eyes, fists brought round the shaft, elbows hanging where elbows hang.

## Everything seen in first person is drawn at this size and as much closer, so it
## looks the same but does not poke through walls.
const VIEW_SCALE := 0.55
const EYES := Vector3(0, 1.665, .085)     ## between the eyes, in the model's own space

var wrist: Node3D                         ## the shovel in camera space (named for old callers)
var carried: Node3D                       ## the one in his hands as others see it
var holding: Holding
var skeleton: Skeleton3D
var what := "SteelShovel"                ## which shovel: "Shovel" or "SteelShovel"
var packed := false: set = pack           ## true: no shovel anywhere, he is empty-handed
var stride := 0.0
var cock := -.48                          ## the left wrist, cocked so that the fingers come over the shaft towards him
var guard_ := 0.0                         ## 1 while he blocks with the shaft
var rig: Skeleton3D                       ## the first-person arms
var _root: Node3D
var _arms: Node3D
var _blade: Node3D                        ## his sword, drawn in place of the shovel in a fight
var _prop: Node3D
var stowed := false                       ## true while he has something else to do with his hands (building with blocks)
var _up := 1.0                            ## 0 with the arms out of sight below, 1 held ready
var _look := 0.0
var _breath := 0.0
var _land := 0.0
var _was_air := false
var _size := 1.0

## Key poses, in metres from the eyes (x right, y up, -z ahead): the right fist, which way
## the shaft runs, how far up it the left fist sits, and which way each elbow hangs.
## The arms were fitted to them so that no wrist bends more than about twenty degrees.
var KEYS := {
	"rest": [Vector3(.200, -.195, -.475), Vector3(-.80, .04, -.60), .407, Vector3(-.05, -1, 0), Vector3(-.51, -.85, .09)],
	"run": [Vector3(.215, -.212, -.455), Vector3(-.82, .20, -.54), .412, Vector3(0, -1, 0), Vector3(-.51, -.85, .09)],
	"lift": [Vector3(.215, -.200, -.445), Vector3(-.44, .70, -.56), .390, Vector3(.80, .10, .40), Vector3(-.80, -.60, .30)],
	"strike": [Vector3(.128, -.050, -.630), Vector3(-.23, -.29, -.93), .396, Vector3(.20, -.97, .05), Vector3(-.51, -.85, .09)],
	"guard": [Vector3(.200, -.190, -.460), Vector3(-.74, .42, -.52), .480, Vector3(.10, -1, .10), Vector3(-.75, -.62, .23)],
}
const SWORD_POS := Vector3(.21, -.215, -.46)
const SWORD_DIR := Vector3(-.30, .62, -.72)
const MODEL_FOV := 61.0                   ## the lens the arms are drawn with
const LEAN := Vector3(0, -.03, -.17)


func setup(actor: Player) -> void:
	skeleton = actor.lloyd.figure.skeleton
	what = due()
	carried = Hands.thing(what)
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
	_prop = Hands.thing(what)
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


## The book: any shovel off the building site at first; from the duel on (chapter 14) the one
## he had forged to his own drawing, "made entirely of solid steel, even the handle".
static func due() -> String:
	var gate := {"novel": "stance", "season": "duel"}.get(Game.mode, "") as String
	var at := Data.quest_index(gate) if gate != "" else -1
	if at < 0 or int(Game.state.get("quest_index", 0)) >= at: return "SteelShovel"
	var job: Dictionary = (Game.state.get("ledger", {}) as Dictionary).get("shovel", {})     # fetched from the smithy already
	return "SteelShovel" if str(job.get("st", "")) == "done" else "Shovel"


## Take up the other shovel, in both views.
func carry(which: String) -> void:
	if which == what: return
	what = which
	var made := Hands.thing(which)
	for mi: MeshInstance3D in [carried, _prop]:
		if mi == null: continue
		mi.mesh = made.mesh
		mi.material_override = made.material_override
	made.free()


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
	# Key poses blended by the swing: at rest or running, wound up (blade raised and
	# drawn back), driven in (blade stabbed down ahead of the feet).
	var sword: bool = _blade != null and _blade.visible
	var key: Array = _blend(_blend(_blend(KEYS.rest, KEYS.run, smoothstep(3.5, 6.5, speed)), KEYS.lift, lift), KEYS.strike, arc)
	if guard_ > 0.0: key = _blend(key, KEYS.guard, guard_ * (1.0 - lift) * (1.0 - arc))
	if sword:
		key[0] = SWORD_POS.lerp(KEYS.lift[0], lift).lerp(KEYS.strike[0], arc)
		key[1] = SWORD_DIR.normalized().lerp((KEYS.lift[1] as Vector3).normalized(), lift).lerp((KEYS.strike[1] as Vector3).normalized(), arc)
	var grip: Vector3 = key[0] + bob + Vector3(0, -.05, 0) * _land
	var y: Vector3 = (key[1] as Vector3).normalized()
	if _up < 1.0:                             # taking it up and putting it away: the arms rise from below, the blade last
		var down := 1.0 - smoothstep(0, 1, _up)
		grip += Vector3(.05, -.42, .06) * down
		y = y.rotated(Vector3.RIGHT, -.55 * down)
	y = y.rotated(Vector3.BACK, sin(stride) * sway * .035).rotated(Vector3.RIGHT, sin(stride * 2.0 + .8) * sway * .025)
	var z := Vector3.UP - y * y.dot(Vector3.UP)
	z = z.normalized() if z.length() > .15 else (Vector3.BACK - y * y.dot(Vector3.BACK)).normalized()
	wrist.transform = Transform3D(Basis(y.cross(z), y, z).orthonormalized(), grip)
	if not visible and is_inside_tree(): return
	# Shoulders: the body under the camera, leaning into the blow.
	var lean := LEAN * arc + Vector3(sin(stride) * sway * .01, 0, 0) + bob * .5
	_arms.position = lean - _arms.basis * EYES
	rig.reset_bone_poses()
	var to := _arms.transform.affine_inverse()
	var fist := to * grip
	var along := (to.basis * y).normalized()
	_reach("R", fist, -along, to.basis * (key[3] as Vector3))
	Hands.clasp(rig, "R")
	if sword:
		Hands.reach(rig, "L", Vector3(.30, .95, .05), Basis(), Vector3(0, -1, -.3))
	else:
		_reach("L", fist + along * float(key[2]), along, to.basis * (key[4] as Vector3), cock)
	Hands.clasp(rig, "L")


static func _blend(a: Array, b: Array, w: float) -> Array:
	if w <= 0.0: return a.duplicate()
	var out := []
	for i in a.size(): out.append(lerpf(a[i], b[i], w) if a[i] is float else ((a[i] as Vector3).normalized().slerp((b[i] as Vector3).normalized(), w) if i != 0 else (a[i] as Vector3).lerp(b[i], w)))
	return out


## Nobody sees the shoulders, so one that is too far away simply comes along.
func _reach(side: String, grip: Vector3, x: Vector3, pole: Vector3, roll := 0.0) -> void:
	var i := rig.find_bone("upper_arm_" + side)
	var s := rig.get_bone_global_pose(i)
	var far := s.origin.distance_to(grip) - .50 * _size
	if far > 0.0:
		s.origin.y -= far * 1.7                   # from below, or the end of the sleeve would show
		far = s.origin.distance_to(grip) - .50 * _size
		s.origin += (grip - s.origin).normalized() * far
		rig.set_bone_global_pose(i, s)
	Hands.hold(rig, side, grip, x, pole, 1.0, _size, true, roll)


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
	_look -= delta
	if _look <= 0.0:
		_look = .5
		carry(due())
	guard_ = move_toward(guard_, 1.0 if actor.fight and actor.fight.guard and not actor.fight.armed() else 0.0, delta * 6.0)
	if actor.fight:
		_arm_with(actor.fight.armed())
		if actor.fight.busy(): phase = actor.fight.arm.at
	var first := actor.camera_rig.in_eyes()
	var out := not actor.input_locked and not packed and not stowed
	if not first or actor._dead: _up = 1.0 if out else 0.0
	_up = move_toward(_up, 1.0 if out else 0.0, delta * 3.6)
	visible = first and _up > 0.0
	holding.on = not packed and not stowed and not actor._dead and not (actor.fight and actor.fight.armed())
	if visible: _fit(actor.camera_rig.camera)
	var speed := Vector2(actor.velocity.x,actor.velocity.z).length()
	pose_raw(phase, speed, delta, not actor.is_on_floor())


## The arms are drawn as through a lens of their own, so they are the same size in every
## window, whatever the view behind them does. In a narrow window they come in towards the
## middle and the lens widens a little, so that both fists stay in the picture.
func _fit(camera: Camera3D) -> void:
	var aspect := Lens.aspect_of(get_viewport())
	var own := tan(deg_to_rad(MODEL_FOV) * .5)
	var wide := maxf(own, .74 / aspect)
	var k := tan(deg_to_rad(camera.fov) * .5) / wide
	_root.scale = Vector3(k, k, 1.0) * VIEW_SCALE
	_root.position = Vector3(minf(0.0, aspect * wide - .80) * .10, -(wide - own) * .36, 0) * VIEW_SCALE
