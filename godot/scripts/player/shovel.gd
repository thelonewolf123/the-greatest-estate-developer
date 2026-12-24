extends Node3D
## Both views use the same steel blade, with the origin inside Lloyd's grip.
const PROP = preload("res://assets/models/props/shovel.glb")
var wrist: Node3D
var carried: Node3D
var skeleton: Skeleton3D
var forearm: int
var stride := 0.0
var sleeve: MeshInstance3D
var cuff: MeshInstance3D

func setup(actor: Player) -> void:
	carried = PROP.instantiate()
	actor.body.add_child(carried)
	skeleton = actor.lloyd.find_children("*","Skeleton3D",true,false)[0]
	forearm = skeleton.find_bone("forearm_R")
	wrist = Node3D.new()
	add_child(wrist)
	wrist.add_child(PROP.instantiate())
	for node in wrist.find_children("*","MeshInstance3D",true,false):
		node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# Leather glove, brass wrist button, shirt cuff and coat sleeve.
	_pad(Vector3(.034,0,.018),Vector3(.053,.083,.061),"#492b21")
	for i in 4:
		_pad(Vector3(-.009,.046-.031*i,-.012),Vector3(.044,.018,.035),"#69412a")
	_pad(Vector3(-.012,.038,.036),Vector3(.026,.053,.022),"#865438").rotation.z = -.85
	cuff = _pad(Vector3.ZERO,Vector3(.063,.065,.069),"#d6c3a7")
	sleeve = _pad(Vector3.ZERO,Vector3(.085,.089,.18),"#87502e")
	cuff.reparent(self,false)
	sleeve.reparent(self,false)

func _pad(at: Vector3, size: Vector3, color: String) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	var mesh := SphereMesh.new()
	mesh.radius = 1
	mesh.height = 2
	mesh.radial_segments = 16
	mesh.rings = 10
	part.mesh = mesh
	part.position = at
	part.scale = size
	var mat := StandardMaterial3D.new()
	mat.albedo_color = Color(color)
	mat.roughness = .72
	part.material_override = mat
	part.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	wrist.add_child(part)
	return part

func pose(actor: Player, phase: float, delta: float) -> void:
	var first := actor.camera_rig.in_eyes()
	visible = first and not actor.input_locked
	carried.visible = not first and not actor._dead
	var speed := Vector2(actor.velocity.x,actor.velocity.z).length()
	stride += speed * delta * 1.55
	var sway := minf(1,speed/6.0)
	var wind := smoothstep(0,.25,phase)
	var hit := smoothstep(.25,7.0/16,phase)
	var recovery := smoothstep(.55,1,phase)
	var lift := wind-hit
	var arc := hit-recovery
	wrist.position = Vector3(.23+sin(stride)*sway*.012,-.185+cos(2*stride)*sway*.009,-.41)
	wrist.position += Vector3(.08,.23,.04)*lift+Vector3(-.29,-.035,-.18)*arc
	wrist.rotation = Vector3(-1.16+1.04*lift-.72*arc,-.17+.82*arc,-.16+.33*lift+.54*arc)
	var elbow := Vector3(.39,-.39,-.05)
	var grip := wrist.position+Vector3(.035,0,.015)
	var arm := elbow-grip
	cuff.position = grip+arm.normalized()*.062
	sleeve.position = grip+arm*.61
	sleeve.basis = Basis.looking_at(-arm.normalized()).scaled_local(Vector3(.078,.08,arm.length()*.48))
	if phase > 0 and forearm >= 0:
		var bone := skeleton.global_transform * skeleton.get_bone_global_pose(forearm)
		carried.global_position = bone * Vector3(0,.25,0)
		carried.rotation = Vector3(-.86+.99*lift-1.18*arc,-.18+.54*arc,.15)
	else:
		carried.position = Vector3(-.14,1.09,.17)
		carried.rotation = Vector3(0,0,-.71)
