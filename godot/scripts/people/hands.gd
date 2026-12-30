class_name Hands
extends RefCounted
## Arms that reach and hands that close round things, in the space of the person's skeleton.
## A held shaft runs along the hand's X axis through GRIP; the thumb's side is -X on the
## right hand and +X on the left (asset-src/people/motion.md).

const GRIP := Vector3(0, .095, -.047)
const FINGERS := ["index", "middle", "ring", "pinky"]
## Bend of each finger joint in degrees from the open rest hand: index, middle, ring, little finger, thumb.
const CURLS := {
	"fist": [[72, 88, 50], [74, 90, 52], [74, 88, 50], [72, 82, 48], [18, 30, 38]],
	"grip": [[56, 74, 46], [58, 76, 46], [60, 74, 44], [58, 68, 42], [16, 27, 30]],
	"relaxed": [[14, 20, 12], [20, 26, 14], [25, 30, 16], [28, 30, 18], [15, 11, 14]],
}


## Close one hand by w (0 leaves the clip's own fingers).
static func curl(sk: Skeleton3D, side: String, how: String, w := 1.0) -> void:
	var bends: Array = CURLS[how]
	for f in 5:
		var finger: String = "thumb" if f == 4 else FINGERS[f]
		for j in 3:
			var i := sk.find_bone("%s%d_%s" % [finger, j + 1, side])
			if i < 0: continue
			var q := sk.get_bone_rest(i).basis.get_rotation_quaternion() * Quaternion(Vector3.RIGHT, -deg_to_rad(bends[f][j]))
			sk.set_bone_pose_rotation(i, q if w >= 1.0 else sk.get_bone_pose_rotation(i).slerp(q, w))


## The hand's frame when its X lies along `x` and its fingers point as near `y` as that allows.
static func frame(x: Vector3, y: Vector3) -> Basis:
	y = (y - x * x.dot(y)).normalized()
	return Basis(x, y, x.cross(y))


## Bring a fist round a shaft at `grip` running along `x` (the hand's X axis). Elbow leans towards `pole`.
static func hold(sk: Skeleton3D, side: String, grip: Vector3, x: Vector3, pole: Vector3, w := 1.0, k := 1.0) -> void:
	var u := sk.find_bone("upper_arm_" + side)
	var s := sk.get_bone_global_pose(u).origin
	var f := (grip - s + Vector3(0, -.15, 0)).normalized()
	var wrist := grip
	var h := Basis()
	x = x.normalized()
	for i in 4:
		h = frame(x, f)
		wrist = grip - h * (GRIP * k)
		f = (f + (wrist - elbow(sk, side, wrist, pole)).normalized()).normalized()
	reach(sk, side, wrist, h, pole, w)


static func elbow(sk: Skeleton3D, side: String, wrist: Vector3, pole: Vector3) -> Vector3:
	var u := sk.find_bone("upper_arm_" + side)
	var s := sk.get_bone_global_pose(u).origin
	var a := sk.get_bone_rest(sk.find_bone("forearm_" + side)).origin.length()
	var b := sk.get_bone_rest(sk.find_bone("hand_" + side)).origin.length()
	var to := wrist - s
	var d := clampf(to.length(), absf(a - b) + .01, (a + b) * .998)
	var along := to.normalized()
	var across := (pole - along * along.dot(pole)).normalized()
	var c := (a * a + d * d - b * b) / (2.0 * d)
	return s + along * c + across * sqrt(maxf(0.0, a * a - c * c))


## Two-bone reach: wrist at `wrist`, hand turned to `h`. The forearm takes half of the twist.
static func reach(sk: Skeleton3D, side: String, wrist: Vector3, h: Basis, pole: Vector3, w := 1.0) -> void:
	var ui := sk.find_bone("upper_arm_" + side)
	var fi := sk.find_bone("forearm_" + side)
	var hi := sk.find_bone("hand_" + side)
	var e := elbow(sk, side, wrist, pole)
	var u := sk.get_bone_global_pose(ui)
	var ub := u.basis.orthonormalized()
	var aim := Basis(Quaternion(ub.y, (e - u.origin).normalized())) * ub
	sk.set_bone_global_pose(ui, Transform3D(ub.slerp(aim, w), u.origin))
	var f := sk.get_bone_global_pose(fi)
	var fb := f.basis.orthonormalized()
	var fy := (wrist - f.origin).normalized()
	aim = Basis(Quaternion(fb.y, fy)) * fb
	var z := (h.z - fy * fy.dot(h.z)).normalized()
	var turn := aim.z.signed_angle_to(z, fy)
	aim = Basis(fy, turn * .55) * aim
	sk.set_bone_global_pose(fi, Transform3D(fb.slerp(aim.orthonormalized(), w), f.origin))
	var hp := sk.get_bone_global_pose(hi)
	sk.set_bone_global_pose(hi, Transform3D(hp.basis.orthonormalized().slerp(h, w), hp.origin))


## Middle of a shaft held in this hand.
static func grip_of(sk: Skeleton3D, side: String, k := 1.0) -> Vector3:
	return sk.get_bone_global_pose(sk.find_bone("hand_" + side)) * (GRIP * k)


# ---- the things themselves (assets/people/tools.glb)

static var _tool: ShaderMaterial

static func tool_material() -> ShaderMaterial:
	if _tool == null:
		_tool = ShaderMaterial.new()
		_tool.shader = load(People.DIR + "cloth.gdshader")
		var flat_ := Image.create(4, 4, false, Image.FORMAT_RGBA8)
		flat_.fill(Color(.502, .502, 1, 1))
		_tool.set_shader_parameter("baked", ImageTexture.create_from_image(flat_))
		_tool.set_shader_parameter("fabric", load(People.DIR + "fabrics.webp"))
		#         steel, dark steel, leather, brass, wood, straw, water
		_tool.set_shader_parameter("region_colour", PackedColorArray([Color("8d8a85"), Color("504d4a"), Color("4b3222"), Color("a98446"), Color("73573a"), Color("a08650"), Color("4d5f63"), Color.GRAY]))
		_tool.set_shader_parameter("region_second", PackedColorArray([Color("8d8a85"), Color("504d4a"), Color("4b3222"), Color("a98446"), Color("73573a"), Color("a08650"), Color("4d5f63"), Color.GRAY]))
		_tool.set_shader_parameter("region_cloth", PackedVector4Array([Vector4(6, 6.2, .5, 0), Vector4(6, 6.2, .8, 0), Vector4(2, 14, .9, 0), Vector4(6, 6.2, .5, 0), Vector4(1, 5, .5, 0), Vector4(1, 9, .8, 0), Vector4(6, 3, .4, 0), Vector4()]))
		_tool.set_shader_parameter("region_surf", PackedVector4Array([Vector4(.40, .62, 0, .8), Vector4(.5, .6, 0, .8), Vector4(.6, 0, .05, .9), Vector4(.38, .8, 0, .5), Vector4(.7, 0, .05, .8), Vector4(.85, 0, .2, .8), Vector4(.12, 0, 0, 0), Vector4(.6, 0, 0, 0)]))
	return _tool


## Put a short tool in the right fist for good (a hammer, a bucket). Long ones go through Holding.
static func give(sk: Skeleton3D, what: String) -> Node3D:
	var hook := BoneAttachment3D.new()
	hook.bone_name = "hand_R"
	sk.add_child(hook)
	var mi := thing(what)
	hook.add_child(mi)
	# The handle's +Y runs out past the thumb; a bucket simply hangs.
	mi.transform = Transform3D(Basis(Vector3(0, 1, 0), Vector3(-1, 0, 0), Vector3(0, 0, 1)), GRIP)
	if what == "Bucket": mi.transform = Transform3D(Basis(Vector3(1, 0, 0), Vector3(0, -1, 0), Vector3(0, 0, -1)), GRIP)
	return hook


static func thing(what: String) -> MeshInstance3D:
	var all: Node = (load(People.DIR + "tools.glb") as PackedScene).instantiate()
	var mi := MeshInstance3D.new()
	mi.name = what
	mi.mesh = (all.find_child(what, true, false) as MeshInstance3D).mesh
	mi.material_override = tool_material()
	all.free()
	return mi
