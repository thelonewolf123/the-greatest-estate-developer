class_name Townsfolk
extends RefCounted
## Frontera's market extras share one body, so each gets its own look: skin
## tone, hair, tunic, trousers and belt from small period palettes, plus a hat,
## headscarf, apron or shawl. Everything is chosen from the resident's number,
## so the same person looks the same on every visit.

const SKIN := ["f1c7a6", "e6b08c", "d39b74", "b9805a", "9c6644", "7d4f35"]
const HAIR := ["2b1d16", "4a2e1f", "6b4429", "8a5a32", "b98a4e", "3a3633", "8c8a86", "a04a26"]
const TUNIC := ["8e3b2f", "5d6f3e", "476845", "3f5a77", "9a7b4f", "6b4c6e", "b4884c", "7a2f2f", "c9b48a", "4f4a42"]
const TROUSERS := ["5a4636", "3d3a35", "6e5a43", "4a4f3b", "2f3440", "7b6650"]
const BELT := ["3b2a1e", "5c3c22", "2a2622"]
const HEADWEAR := ["", "straw_hat", "", "cap", "scarf", "", "straw_hat", ""]
const OVER := ["", "apron", "", "shawl", "", "apron"]


static func _pick(list: Array, n: int, salt: int) -> String:
	return list[posmod(n * 7 + salt * 13 + (n / list.size()) * 3, list.size())]


## Tints for CreatureModel.setup (material name -> "=#rrggbb").
static func tint(n: int) -> Dictionary:
	return {
		"Skin": "=#" + _pick(SKIN, n, 1),
		"Hair": "=#" + _pick(HAIR, n, 2),
		"Tunic": "=#" + _pick(TUNIC, n, 3),
		"Trousers": "=#" + _pick(TROUSERS, n, 4),
		"Belt": "=#" + _pick(BELT, n, 5),
	}


static func _mat(hex: String, rough := .85) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = Color(hex)
	m.roughness = rough
	return m


static func _attach(skeleton: Skeleton3D, bone: String) -> BoneAttachment3D:
	var a := BoneAttachment3D.new()
	a.bone_name = bone
	skeleton.add_child(a)
	return a


static func _part(parent: Node3D, mesh: Mesh, at: Vector3, mat: Material, rot := Vector3.ZERO, scale := Vector3.ONE) -> MeshInstance3D:
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.material_override = mat
	mi.position = at
	mi.rotation = rot
	mi.scale = scale
	parent.add_child(mi)
	return mi


## Hats and overgarments, bound to the head and chest bones.
static func accessorize(actor: CreatureModel, n: int) -> void:
	var skeletons := actor.find_children("*", "Skeleton3D", true, false)
	if skeletons.is_empty():
		return
	var sk := skeletons[0] as Skeleton3D
	var head: String = HEADWEAR[posmod(n, HEADWEAR.size())]
	var over: String = OVER[posmod(n * 5 + 1, OVER.size())]
	var cloth := "#" + _pick(TUNIC, n + 3, 6)
	if head != "" and sk.find_bone("head") >= 0:
		var h := _attach(sk, "head")
		# Bone space: +Y runs up the head from the neck (0) to the crown (~0.3).
		match head:
			"straw_hat":
				var brim := CylinderMesh.new()
				brim.top_radius = .2; brim.bottom_radius = .21; brim.height = .015; brim.radial_segments = 24
				_part(h, brim, Vector3(0, .25, -.005), _mat("#d8b35f"))
				var crown := CylinderMesh.new()
				crown.top_radius = .085; crown.bottom_radius = .105; crown.height = .09; crown.radial_segments = 20
				_part(h, crown, Vector3(0, .3, -.005), _mat("#cfa652"))
				var band := CylinderMesh.new()
				band.top_radius = .106; band.bottom_radius = .107; band.height = .02; band.radial_segments = 20
				_part(h, band, Vector3(0, .27, -.005), _mat("#6b3b25"))
			"cap":
				var dome := SphereMesh.new()
				dome.radius = .112; dome.height = .13; dome.is_hemisphere = true
				_part(h, dome, Vector3(0, .235, .0), _mat(cloth))
				var peak := CylinderMesh.new()
				peak.top_radius = .07; peak.bottom_radius = .07; peak.height = .012
				_part(h, peak, Vector3(0, .24, .09), _mat(cloth), Vector3(.25, 0, 0), Vector3(1, 1, .7))
			"scarf":
				var wrap := SphereMesh.new()
				wrap.radius = .118; wrap.height = .2
				_part(h, wrap, Vector3(0, .22, -.012), _mat(cloth), Vector3.ZERO, Vector3(1, .9, 1.05))
				var knot := SphereMesh.new()
				knot.radius = .03; knot.height = .05
				_part(h, knot, Vector3(0, .17, -.11), _mat(cloth))
			"hood":
				var hood := SphereMesh.new()
				hood.radius = .13; hood.height = .26
				_part(h, hood, Vector3(0, .2, -.03), _mat("#5b4a3a"), Vector3.ZERO, Vector3(1, 1.05, 1.08))
	if over != "" and sk.find_bone("chest") >= 0 and sk.find_bone("hips") >= 0:
		match over:
			"apron":
				var hips := _attach(sk, "hips")
				var apron := BoxMesh.new()
				apron.size = Vector3(.3, .48, .012)
				# Hang it in front of the tunic, from the waist to the knees.
				_part(hips, apron, Vector3(0, -.12, .17), _mat("#e6dcc6"), Vector3(-.14, 0, 0))
				var tie := BoxMesh.new()
				tie.size = Vector3(.34, .03, .02)
				_part(hips, tie, Vector3(0, .1, .14), _mat("#cfc3a8"))
			"shawl":
				var chest := _attach(sk, "chest")
				var shawl := SphereMesh.new()
				shawl.radius = .2; shawl.height = .2; shawl.is_hemisphere = true
				_part(chest, shawl, Vector3(0, .12, 0), _mat(cloth), Vector3.ZERO, Vector3(1.05, 1.0, .78))
