extends RefCounted
## Small pieces are authored in the common citizens' rig space, in metres.
static func fit(model: Node3D, role: String) -> void:
	if role not in ["baron","baroness","lender","publican","foreman"]: return
	var bones := model.find_children("*","Skeleton3D",true,false)
	if bones.is_empty(): return
	var skull := BoneAttachment3D.new()
	bones[0].add_child(skull)
	skull.bone_name = "head"
	var chest := BoneAttachment3D.new()
	bones[0].add_child(chest)
	chest.bone_name = "chest"
	var dye: String = {"baron":"543968","baroness":"846589","lender":"344344","foreman":"986332","publican":"ead8b3"}[role]
	for side in ["L","R"]:
		var upper := _joint(bones[0],"upper_arm_"+side)
		_piece(upper,Vector3(0,.094,0),Vector3(.082,.164,.085),dye)
		_band(upper,.189,.071,.07,.064,"bd9459")
		_band(_joint(bones[0],"forearm_"+side),.093,.221,.046,.061,dye)
		var shin := _joint(bones[0],"shin_"+side)
		_band(shin,.291,.283,.05,.073,"402b25")
		_band(shin,.17,.054,.077,.076,"68432b")
		var foot := _joint(bones[0],"foot_"+side)
		var last := Node3D.new()
		foot.add_child(last)
		last.basis = bones[0].get_bone_global_rest(bones[0].find_bone("foot_"+side)).basis.inverse()
		_piece(last,Vector3(0,-.054,.05),Vector3(.059,.068,.15),"372721")
		_piece(last,Vector3(0,-.098,.05),Vector3(.06,.024,.15),"261c19")
	var hips := _joint(bones[0],"hips")
	if role == "baroness":
		_band(hips,-.29,.828,.166,.317,dye)
		_band(hips,-.68,.04,.321,.325,"dcb166")
	elif role == "lender" or role == "baron":
		_band(hips,-.044,.32,.167,.24,dye)
		_band(hips,-.19,.021,.244,.246,"c69d59")
	elif role == "publican":
		_band(hips,-.072,.38,.16,.213,"e0c5a4")
		_band(hips,.097,.048,.17,.171,"633927")
	match role:
		"baron":
			for side in [-1,1]:
				_piece(chest,Vector3(.115*side,.213,0),Vector3(.116,.054,.145),"443039",-.27*side)
				_piece(skull,Vector3(.024*side,.157,.096),Vector3(.032,.012,.012),"948477",-.24*side)
			_piece(chest,Vector3(0,.17,.147),Vector3(.033,.044,.012),"daa453")
		"baroness":
			_piece(skull,Vector3(0,.27,-.088),Vector3(.081,.076,.07),"633627")
			for side in [-1,1]:
				_piece(skull,Vector3(side*.091,.181,-.034),Vector3(.037,.118,.074),"532a20")
				_piece(skull,Vector3(side*.094,.122,.028),Vector3(.009,.022,.011),"e5b164")
			for i in range(-3,4):
				var a := i*.34
				_piece(skull,Vector3(sin(a)*.104,.276+.009*cos(i*PI),cos(a)*.107),Vector3(.019,.016,.015),"d9ac62")
			_piece(chest,Vector3(0,.185,.142),Vector3(.021,.035,.016),"429882")
		"foreman","lender":
			var felt := "894930" if role=="foreman" else "243444"
			_piece(skull,Vector3(0,.284,0),Vector3(.155,.018,.153),felt)
			_piece(skull,Vector3(0,.305,0),Vector3(.116,.074,.122),felt)
			_piece(skull,Vector3(0,.297,0),Vector3(.117,.013,.124),"d2a960")
			if role=="lender":
				_piece(skull,Vector3(.08,.34,-.015),Vector3(.022,.104,.012),"ece2c1",-.45)
		"publican":
			_piece(skull,Vector3(0,.118,.062),Vector3(.074,.068,.055),"67381e")
			for side in [-1,1]:
				_piece(chest,Vector3(.084*side,.19,.083),Vector3(.105,.034,.076),"ac422a",.34*side)

static func _piece(parent: Node3D, at: Vector3, radii: Vector3, dye: String, tilt := 0.0) -> void:
	var node := MeshInstance3D.new()
	var mesh := SphereMesh.new()
	mesh.radial_segments = 16
	mesh.rings = 8
	var cloth := StandardMaterial3D.new()
	cloth.albedo_color = Color(dye)
	cloth.roughness = .79
	mesh.material = cloth
	node.mesh = mesh
	node.position = at
	node.rotation.z = tilt
	node.scale = radii*2
	node.visibility_range_end = 30
	parent.add_child(node)

static func _joint(skeleton: Skeleton3D, id: String) -> BoneAttachment3D:
	var joint := BoneAttachment3D.new()
	skeleton.add_child(joint)
	joint.bone_name = id
	return joint

static func _band(parent: Node3D, y: float, height: float, top: float, bottom: float, dye: String) -> void:
	var mesh := CylinderMesh.new()
	mesh.top_radius = top
	mesh.bottom_radius = bottom
	mesh.height = height
	mesh.radial_segments = 16
	mesh.rings = 1
	var cloth := StandardMaterial3D.new()
	cloth.albedo_color = Color(dye)
	mesh.material = cloth
	var node := MeshInstance3D.new()
	node.mesh = mesh
	node.position.y = y
	node.visibility_range_end = 48
	parent.add_child(node)
