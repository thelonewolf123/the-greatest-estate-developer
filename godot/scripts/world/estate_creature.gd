extends Node3D
## Small procedural rigs. Local +Z is the front of an enemy model.
var species := ""
var legs: Array[Node3D] = []
var segments: Array[Node3D] = []
var clock := 0.0
var materials := {}

func part(at: Vector3, radii: Vector3, color: String, tilt := 0.0) -> MeshInstance3D:
	var item := MeshInstance3D.new()
	var mesh := SphereMesh.new()
	mesh.radial_segments = 12
	mesh.rings = 7
	mesh.height = 2
	mesh.radius = 1
	item.mesh = mesh
	if not materials.has(color):
		var mat := StandardMaterial3D.new()
		mat.albedo_color = Color(color)
		mat.roughness = .65
		materials[color] = mat
	item.material_override = materials[color]
	add_child(item)
	item.position = at
	item.scale = radii
	item.rotation.z = tilt
	return item

func build(id: String) -> void:
	species = id
	if id == "wild_ant":
		part(Vector3(0,.65,-.62),Vector3(.44,.45,.58),"#492737")
		part(Vector3(0,.58,0),Vector3(.31,.32,.47),"#772e2a")
		part(Vector3(0,.64,.57),Vector3(.46,.4,.39),"#9b4434")
		for s in [-1,1]:
			part(Vector3(.25*s,.77,.87),Vector3(.105,.085,.075),"#ffbc40",.5*s)
			part(Vector3(.22*s,.43,1),Vector3(.09,.12,.32),"#e2c29a").rotation.y=-.42*s
			part(Vector3(.24*s,1.13,.68),Vector3(.027,.33,.034),"#392331",-.55*s)
			for i in 3:
				var z := (i-1)*.42
				legs.append(part(Vector3(s*.48,.63,z),Vector3(.36,.08,.08),"#5a2825",s*.42))
				legs.append(part(Vector3(s*.86,.39,z),Vector3(.07,.43,.08),"#372431",s*.36))
	elif id == "Ppodong":
		part(Vector3(0,.85,0),Vector3(.83,.88,.7),"#cb7838")
		part(Vector3(0,.77,.39),Vector3(.68,.72,.44),"#ffdfad")
		part(Vector3(0,1.42,.21),Vector3(.89,.73,.65),"#e19747")
		for s in [-1,1]:
			part(Vector3(s*.58,1.98,.18),Vector3(.24,.25,.14),"#ad5b38")
			part(Vector3(s*.58,1.98,.27),Vector3(.16,.18,.09),"#fcac9d")
			part(Vector3(s*.34,1.55,.804),Vector3(.098,.125,.062),"#291d23")
			part(Vector3(s*.32,1.60,.856),Vector3.ONE*.034,"#ffffff")
			part(Vector3(s*.36,1.27,.74),Vector3(.38,.23,.18),"#fff1cc")
			legs.append(part(Vector3(s*.65,.65,.66),Vector3(.17,.33,.17),"#e49a4f",s*.4))
			part(Vector3(s*.43,.13,.29),Vector3(.23,.14,.29),"#f6ae85")
		part(Vector3(0,1.36,.92),Vector3(.102,.066,.05),"#693632")
	else:
		for i in 16:
			var u := float(i)/15.0
			segments.append(part(Vector3(.38*sin(u*6),.23+1.07*u*u,1.9*u-1.1),
				Vector3.ONE*(.13+.16*u),"#467f91" if i%3 else "#f7bd65"))
		part(Vector3(-.11,1.47,.89),Vector3(.48,.36,.45),"#579bae")
		part(Vector3(-.11,1.36,1.04),Vector3(.41,.2,.36),"#f9dea3")
		for s in [-1,1]:
			part(Vector3(-.11+s*.26,1.59,1.23),Vector3(.075,.09,.04),"#192336")

func _process(delta: float) -> void:
	clock += delta
	for i in legs.size():
		var lift := sin(clock*11+floori(i*0.5)*PI)
		legs[i].position.y = (.63 if i%2==0 else .39)+.08*lift if species=="wild_ant" else .74+.23*lift
	for i in segments.size():
		segments[i].position.x = .38*sin(i*.4+clock*4*(1-i/15.0))
