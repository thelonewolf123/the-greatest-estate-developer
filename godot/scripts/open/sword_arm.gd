class_name SwordArm
extends SkeletonModifier3D
## Holds a sword over whatever the legs are doing. The poses are written as
## directions (upper arm, forearm, blade) in the model's own space, front +Z,
## and blended on top of the walking, running or standing animation, so a cut
## can be thrown on the move without a separate animation for every gait.

## [upper arm R, forearm R, blade, upper arm L, forearm L, twist, lean]
const READY := [Vector3(-.4, -.82, .3), Vector3(.12, .12, .98), Vector3(.18, .72, .62), Vector3(.42, -.85, -.05), Vector3(.05, -.35, .9), .12, .06]
const POSES := {
	"cut_a0": [Vector3(-.8, .3, -.3), Vector3(-.15, .88, -.25), Vector3(-.2, .5, -.8), Vector3(.4, -.6, .6), Vector3(-.1, -.1, 1), -.55, -.05],
	"cut_a1": [Vector3(-.2, -.05, .97), Vector3(.25, -.1, .95), Vector3(.15, -.05, 1), Vector3(.6, -.7, -.1), Vector3(.3, -.6, .6), .15, .1],
	"cut_a2": [Vector3(.3, -.62, .7), Vector3(.75, -.5, .4), Vector3(.85, -.5, -.1), Vector3(.7, -.6, -.4), Vector3(.5, -.7, .3), .6, .14],
	"cut_b0": [Vector3(.45, -.1, .8), Vector3(.9, .25, -.05), Vector3(.6, .4, -.7), Vector3(.6, -.7, -.3), Vector3(.4, -.6, .5), .65, .02],
	"cut_b1": [Vector3(-.15, -.05, .98), Vector3(-.1, 0, 1), Vector3(0, .05, 1), Vector3(.5, -.8, 0), Vector3(.2, -.6, .7), 0.0, .1],
	"cut_b2": [Vector3(-.88, -.15, .3), Vector3(-.8, .05, .45), Vector3(-1, .05, -.2), Vector3(.35, -.6, .65), Vector3(-.1, -.2, .95), -.6, .1],
	"cut_c0": [Vector3(-.25, .88, .15), Vector3(.2, .75, -.45), Vector3(.1, .25, -1), Vector3(.35, .5, .7), Vector3(-.3, .8, .2), -.1, -.2],
	"cut_c1": [Vector3(-.12, .2, .97), Vector3(.05, .05, 1), Vector3(0, .3, 1), Vector3(.4, -.3, .8), Vector3(-.2, -.1, 1), .05, .15],
	"cut_c2": [Vector3(-.1, -.7, .68), Vector3(.05, -.62, .75), Vector3(0, -.72, .72), Vector3(.45, -.8, .2), Vector3(.1, -.6, .75), .1, .42],
	"guard": [Vector3(-.3, -.5, .8), Vector3(.55, .5, .55), Vector3(.86, .52, .1), Vector3(.35, -.5, .78), Vector3(-.35, .55, .7), 0.0, .1],
	"parry": [Vector3(-.15, -.05, .98), Vector3(.45, .6, .6), Vector3(.75, .66, .25), Vector3(.45, -.4, .8), Vector3(-.2, .3, .9), -.2, -.06],
	"raise": [Vector3(-.6, .6, .1), Vector3(.05, .95, -.1), Vector3(.05, .8, -.6), Vector3(.45, -.8, .2), Vector3(.1, -.5, .8), -.3, -.08],
}

var on := false                  ## sword in hand
var weight := 0.0
var move := ""                   ## "" ready, "guard", "raise", or a cut: "a" "b" "c"
var at := 0.0                    ## progress 0..1 through a cut
var flinch := 0.0                ## 1 just after a parry
var sword: Node3D
var trail: MeshInstance3D
var _pose := []
var _bones := {}


func _ready() -> void:
	name = "SwordArm"
	var sk := get_skeleton()
	for b in ["spine", "chest", "upper_arm_R", "forearm_R", "upper_arm_L", "forearm_L"]: _bones[b] = sk.find_bone(b)
	sword = make_sword()
	sk.add_child(sword)
	sword.visible = false
	_pose = READY.duplicate()


static func attach(model: CreatureModel) -> SwordArm:
	var arm := SwordArm.new()
	model.find_children("*", "Skeleton3D", true, false)[0].add_child(arm)
	return arm


## Grip at the origin, blade along +Z, edge up and down.
static func make_sword() -> Node3D:
	var root := Node3D.new()
	root.name = "Sword"
	for p in [[Vector3(.018, .058, .78), Vector3(0, 0, .5), "cfd9df"], [Vector3(.026, .018, .7), Vector3(0, 0, .46), "aebac2"], [Vector3(.036, .24, .04), Vector3(0, 0, .1), "9c7a3c"],
		[Vector3(.032, .036, .19), Vector3.ZERO, "4a3020"], [Vector3(.05, .05, .05), Vector3(0, 0, -.11), "9c7a3c"]]:
		var mi := MeshInstance3D.new()
		mi.mesh = FolkBody.mesh("box", p[0].x, p[0].y, p[0].z)
		mi.material_override = FolkBody.mat(p[2], .35)
		mi.position = p[1]
		root.add_child(mi)
	var tip := MeshInstance3D.new()
	var cone := PrismMesh.new()
	cone.size = Vector3(.058, .12, .018)
	tip.mesh = cone
	tip.material_override = FolkBody.mat("cfd9df", .35)
	tip.position = Vector3(0, 0, .95)
	tip.rotation = Vector3(PI / 2, 0, PI / 2)
	root.add_child(tip)
	return root


func _target() -> Array:
	var list := []
	match move:
		"a", "b", "c": list = [[0.0, READY], [.3, POSES["cut_%s0" % move]], [.46, POSES["cut_%s1" % move]], [.58, POSES["cut_%s2" % move]], [.74, POSES["cut_%s2" % move]], [1.0, READY]]
		"guard": return _mix(POSES.guard, POSES.parry, flinch)
		"raise": return POSES.raise
		_: return READY
	for i in range(1, list.size()):
		if at <= float(list[i][0]):
			var u := inverse_lerp(float(list[i - 1][0]), float(list[i][0]), at)
			return _mix(list[i - 1][1], list[i][1], smoothstep(0, 1, u))
	return READY


static func _mix(a: Array, c: Array, u: float) -> Array:
	var out := []
	for i in 5: out.append((a[i] as Vector3).normalized().slerp((c[i] as Vector3).normalized(), u))
	out.append(lerpf(a[5], c[5], u))
	out.append(lerpf(a[6], c[6], u))
	return out


func _process_modification_with_delta(delta: float) -> void:
	weight = move_toward(weight, 1.0 if on else 0.0, delta * 5.0)
	flinch = move_toward(flinch, 0.0, delta * 4.0)
	sword.visible = weight > .05
	if weight <= 0.0: return
	_pose = _mix(_pose, _target(), 1.0 - exp(-(45.0 if move in ["a", "b", "c"] else 16.0) * delta))
	var sk := get_skeleton()
	_turn(sk, "spine", Basis(Vector3.RIGHT, _pose[6] * .5) * Basis(Vector3.UP, _pose[5] * .4))
	_turn(sk, "chest", Basis(Vector3.RIGHT, _pose[6] * .5) * Basis(Vector3.UP, _pose[5] * .6))
	_aim(sk, "upper_arm_R", _pose[0])
	_aim(sk, "forearm_R", _pose[1])
	_aim(sk, "upper_arm_L", _pose[3])
	_aim(sk, "forearm_L", _pose[4])
	var hand := sk.get_bone_global_pose(_bones.forearm_R)
	var z: Vector3 = (_pose[2] as Vector3).normalized()
	var up := (_pose[1] as Vector3).cross(z)
	up = Vector3.UP if up.length() < .05 else z.cross(up.normalized()).normalized()
	if absf(up.dot(z)) > .95: up = Vector3.RIGHT
	var x := up.cross(z).normalized()
	sword.transform = Transform3D(Basis(x, z.cross(x), z), hand * Vector3(0, .272, 0))


func _turn(sk: Skeleton3D, bone: String, by: Basis) -> void:
	var i: int = _bones[bone]
	var p := sk.get_bone_global_pose(i)
	p.basis = p.basis.slerp(by * p.basis, weight)
	sk.set_bone_global_pose(i, p)


func _aim(sk: Skeleton3D, bone: String, dir: Vector3) -> void:
	var i: int = _bones[bone]
	var p := sk.get_bone_global_pose(i)
	var b := p.basis.orthonormalized()
	var want := Basis(Quaternion(b.y, dir.normalized())) * b
	p.basis = b.slerp(want.orthonormalized(), weight)
	sk.set_bone_global_pose(i, p)
