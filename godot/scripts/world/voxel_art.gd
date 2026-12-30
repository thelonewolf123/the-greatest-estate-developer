extends RefCounted
## All colored parts of a prop share one surface. The input frame is metres.
var surface := SurfaceTool.new()
var cube := BoxMesh.new().get_mesh_arrays()
static var palette: StandardMaterial3D

func _init() -> void:
	surface.begin(Mesh.PRIMITIVE_TRIANGLES)
	if not palette:
		palette = StandardMaterial3D.new()
		palette.vertex_color_use_as_albedo = true
		palette.vertex_color_is_srgb = true
		palette.roughness = .94
	surface.set_material(palette)

func block(at: Vector3, size: Vector3, color: Color) -> void:
	for i in cube[Mesh.ARRAY_INDEX]:
		var n: Vector3 = cube[Mesh.ARRAY_NORMAL][i]
		surface.set_normal(n)
		surface.set_color(color.darkened(.13 if n.y < 0 else (.06 if n.x != 0 else 0.0)))
		surface.add_vertex(at + cube[Mesh.ARRAY_VERTEX][i]*size)

func finish() -> ArrayMesh:
	surface.index()
	return surface.commit()

func nature(id: String, bounds: AABB) -> ArrayMesh:
	var dim := bounds.size
	var c := bounds.get_center()
	var seed_value := absi(id.hash())
	var leaf: Color = [Color("#6b933e"),Color("#88ab48"),Color("#528340"),Color("#719448")][seed_value%4]
	if id.contains("Tree") or id.contains("Pine"):
		var pine := id.contains("Pine")
		var dead := id.contains("Dead")
		if pine: leaf = Color("#397159")
		block(c-Vector3.UP*dim.y*.09,dim*Vector3(.145,.82,.145),Color("#71432b"))
		if dead:
			for s in [-1,1]:
				block(c+dim*Vector3(.18*s,.12*s,0),dim*Vector3(.42,.08,.15),Color("#674230"))
				block(c+dim*Vector3(.35*s,.12*s+.1,0),dim*Vector3(.1,.26,.13),Color("#735337"))
		else:
			var levels := 4 if pine else 3
			for i in levels:
				var w := 1.0-i*(.22 if pine else .19)
				var y := .3+.7*(i+.5)/levels
				block(c+dim*Vector3(0,y-.5,0),dim*Vector3(w,.7/levels,w*.74),leaf.lightened(i*.055))
				if not pine:
					block(c+dim*Vector3(.08,y-.49,0),dim*Vector3(w*.57,.67/levels,w),leaf.lightened(i*.055+.035))
	elif id.contains("Rock") or id.contains("Pebble"):
		block(c-Vector3.UP*dim.y*.12,dim*Vector3(.99,.76,.84),Color("#888382"))
		block(c+dim*Vector3(.1,.37,-.07),dim*Vector3(.62,.26,.65),Color("#aba096"))
	elif id.contains("Bush"):
		block(c,dim*Vector3(.68,1,.8),leaf)
		block(c-Vector3.UP*.12*dim.y,dim*Vector3(1,.65,.6),leaf.darkened(.15))
	else:
		block(c,dim*Vector3(.36,1,.34),leaf)
		block(c+Vector3.UP*.25*dim.y,dim*Vector3(.82,.38,.74),Color("#ffd67e") if id.contains("Flower") else leaf.lightened(.18))
	return finish()

func shovel() -> ArrayMesh:
	block(Vector3(0,.22,0),Vector3(.052,1.16,.052),Color("#7c4427"))
	block(Vector3(.018,.22,.026),Vector3(.016,1.15,.006),Color("#da9350"))
	for i in 4:
		block(Vector3(0,-.17+i*.063,0),Vector3(.063,.04,.063),Color("#4b2d22"))
	block(Vector3(0,.73,0),Vector3(.088,.18,.074),Color("#d29344"))
	var steel := Color("#6984a0")
	for i in 4:
		var w: float = [.26,.36,.31,.18][i]
		block(Vector3(0,.86+i*.078,0),Vector3(w,.078,.06),steel)
		block(Vector3(0,.86+i*.078,.033),Vector3(w-.065,.078,.014),Color("#b2ccda"))
		block(Vector3(w*.5-.019,.86+i*.078,.036),Vector3(.038,.078,.012),Color("#e5f4fa"))
	block(Vector3(0,.90,.044),Vector3(.048,.20,.024),Color("#809aad"))
	block(Vector3(0,1.144,0),Vector3(.16,.022,.068),Color("#eefaff"))
	return finish()
