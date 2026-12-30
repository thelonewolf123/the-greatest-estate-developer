extends Node3D
## The estate's animals and the beast ant. Callers ask for them by the names the
## story uses; the bodies come from assets/people. Local +Z is the front.
##
## Left alone they look after themselves: an ant follows its enemy's state, a
## summon digs where it is put and runs when it is moved, and on a story panel it
## sits and looks at you. `act("Sleep")` holds one clip until `act("")`.

const Animal := preload("res://scripts/people/beast.gd")
const MODELS := {"Ppodong": "hamster", "Bangul": "ore_serpent", "Hamang": "pool_hippo", "wild_ant": "beast_ant"}
## Metres a second at which each gait's feet stay planted.
const STRIDE := {"hamster": {"Walk": .75, "Run": 3.0}, "ore_serpent": {"Walk": .85}, "pool_hippo": {"Walk": .36, "Run": 1.35}, "beast_ant": {"Walk": .83, "Run": 2.55}}
## Joints that `legs` and `segments` follow.
const LIMBS := {"hamster": ["hand_L", "hand_R", "foot_L", "foot_R"], "pool_hippo": ["hand_L", "hand_R", "foot_L", "foot_R"],
	"beast_ant": ["tibia0_L", "tibia0_R", "tibia1_L", "tibia1_R", "tibia2_L", "tibia2_R"]}

var species := ""
var legs: Array[Node3D] = []         ## markers on the limbs
var segments: Array[Node3D] = []     ## markers down the serpent's back
var clock := 0.0
var animal: Node3D
var pose := ""                       ## a clip somebody asked for by name
var _joints: PackedInt32Array = []
var _was := Vector3.INF
var _pace := 0.0
var _host: Node
var _dead := false


func build(id: String) -> void:
	species = id
	var kind: String = MODELS.get(id, "ore_serpent")
	if People.file(kind + ".glb") == "":            # still on its way (scripts/core/extra_packs.gd): it walks on as soon as it lands
		if ExtraPacks.instance() != null: ExtraPacks.instance().pack_loaded.connect(func(_pack: String): if animal == null: build(id), CONNECT_ONE_SHOT)
		return
	animal = Animal.new()
	add_child(animal)
	animal.setup(kind)
	# Stepped from _process, so that stopping that stops the animal too.
	animal.player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_MANUAL
	var names: Array = LIMBS.get(kind, [])
	if kind == "ore_serpent":
		for i in range(25, 1, -3): names.append("s%d" % i)
	for n: String in names:
		var mark := Node3D.new()
		mark.name = "At_" + n
		add_child(mark)
		(segments if kind == "ore_serpent" else legs).append(mark)
		_joints.append(animal.skeleton.find_bone(n))
	animal.play("Idle", 0.0)
	animal.player.seek(fmod(float(get_instance_id() % 97) * .13, 4.0), true)
	_mark()


## Hold a clip by name (Idle, Walk, Run, Dig, Eat, Sleep, Happy); "" lets go of it.
func act(clip: String) -> void: pose = clip


func _mark() -> void:
	var list := segments if legs.is_empty() else legs
	for i in list.size(): list[i].position = animal.skeleton.get_bone_global_pose(_joints[i]).origin


func _process(delta: float) -> void:
	if animal == null: return
	clock += delta
	if _host == null: _find_host()
	_choose(delta)
	animal.player.advance(delta)
	_mark()


## An enemy stops its model's _process when it dies; the last clip still has to play.
func _physics_process(_delta: float) -> void:
	if _dead or animal == null or not _is_enemy(_host) or _host.state != "DEAD": return
	_dead = true
	animal.play("Death", .1)
	animal.player.callback_mode_process = AnimationMixer.ANIMATION_CALLBACK_MODE_PROCESS_IDLE


## Told by its methods: enemy.gd loads this script, so naming its class here would be a circle.
static func _is_enemy(n: Node) -> bool: return n != null and n.has_method("take_hit") and "state" in n and "velocity" in n


func _find_host() -> void:
	if not is_inside_tree(): return
	var n := get_parent()
	while n != null and not _is_enemy(n): n = n.get_parent()
	_host = n if n != null else get_viewport()


func _choose(delta: float) -> void:
	if pose != "":
		animal.play(pose)
	elif _is_enemy(_host):
		_fight(_host)
	elif _host is SubViewport or not is_inside_tree():
		animal.play("Idle")
	else:
		_work(delta)


func _gait(pace: float) -> void:
	var stride: Dictionary = STRIDE[animal.species]
	var go := "Run" if stride.has("Run") and pace > float(stride.Walk) * 2.4 else "Walk"
	animal.play(go, .15, clampf(pace / maxf(.1, float(stride[go]) * maxf(.2, global_basis.get_scale().y)), .6, 2.4))


## A summon in the field: face the way it is carried, then set to with both paws.
func _work(delta: float) -> void:
	var at := global_position
	if _was == Vector3.INF or delta <= 0.0: _was = at
	var step := at - _was
	step.y = 0.0
	_was = at
	_pace = lerpf(_pace, step.length() / maxf(delta, .001), 1.0 - exp(-14.0 * delta))
	if step.length() > .002:
		var want := atan2(step.x, step.z) - global_rotation.y
		animal.rotation.y = lerp_angle(animal.rotation.y, want, 1.0 - exp(-12.0 * delta))
	if _pace > .4: _gait(_pace)
	else: animal.play("Dig" if animal.has_clip("Dig") else "Eat" if animal.has_clip("Eat") else "Idle", .15)


func _fight(e: Node) -> void:
	var pace := Vector2(e.velocity.x, e.velocity.z).length()
	match e.state:
		"WINDUP":
			animal.play("Attack", .08)
			if animal.player.current_animation_position > .19: animal.player.speed_scale = 0.0     # reared up, jaws wide
		"ATTACK":
			animal.play("Attack", .05)
			animal.player.speed_scale = 1.0
		"HURT", "STUNNED":
			animal.play("HitReact", .05)
		_:
			if pace > .15: _gait(pace)
			else: animal.play("Idle", .25)
