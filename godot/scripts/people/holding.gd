class_name Holding
extends SkeletonModifier3D
## A long tool in somebody's hands. Working clips swing it with both fists; the rest of
## the time it rests on the right shoulder, whatever the legs are doing.

const BOTH := ["Work", "ShovelStrike", "Sweep"]

var tool_: Node3D
var player: AnimationPlayer
var on := true                            ## false: empty hands, the arm swings freely
var size := 1.0
var _rest := 1.0                          ## 1 on the shoulder, 0 in both hands
var _w := 1.0


func _process_modification_with_delta(delta: float) -> void:
	var sk := get_skeleton()
	if sk == null or tool_ == null: return
	_w = move_toward(_w, 1.0 if on else 0.0, delta * 5.0)
	tool_.visible = on
	if _w <= 0.0: return
	_rest = move_toward(_rest, 0.0 if String(player.current_animation) in BOTH else 1.0, delta * 7.0)
	var u := smoothstep(0, 1, _rest) * _w
	# On the shoulder: fist before the ribs, shaft up over the collarbone.
	var chest := sk.get_bone_global_pose(sk.find_bone("chest"))
	var fix := chest * sk.get_bone_global_rest(sk.find_bone("chest")).affine_inverse()
	var top := sk.get_bone_global_rest(sk.find_bone("upper_arm_R")).origin
	var over := top + Vector3(.045, .098, -.02) * size
	var fist := top + Vector3(.015, -.285, .27) * size
	if u > 0.0:
		var a := fix * fist
		var d := (fix * over - a).normalized()
		Hands.hold(sk, "R", a, -d, fix.basis * Vector3(-.65, -1, -.35), u, size, true)
		Hands.clasp(sk, "R", u)
	var from := Hands.grip_of(sk, "R", size, true)
	var x := -Hands.shaft_of(sk, "R", true)
	var both := (1.0 - smoothstep(0, 1, _rest)) * _w
	if both > 0.0:
		# The clip brings both fists to one line; settle each one on the shaft itself.
		var r := Hands.grip_of(sk, "R", size)
		var l := Hands.grip_of(sk, "L", size)
		var along := (l - r).normalized()
		r = from.lerp(r, both)
		x = x.slerp(along, both) if x.dot(along) > -.99 else along
		Hands.settle(sk, "R", r, x * signf(Hands.shaft_of(sk, "R").dot(along) + .001), both, size)
		Hands.settle(sk, "L", l, x * signf(Hands.shaft_of(sk, "L").dot(along) + .001), both, size)
		from = r
	var z := Vector3.UP - x * x.dot(Vector3.UP)
	z = z.normalized() if z.length() > .05 else Vector3.BACK
	if _rest > .5: z = (Vector3(0, 0, 1) - x * x.z).normalized()
	tool_.transform = Transform3D(Basis(x.cross(z), x, z) * size, from)
