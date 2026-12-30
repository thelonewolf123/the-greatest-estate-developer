extends Node3D
## Optional, persistent discoveries. The same tree geometry is shared by the
## five clearings. Only canopy colour, orientation and terrain placement vary.
const SITES := [
	["South Gate", -64,120,"f38389","ffdfad"],
	["East Ridge",150,-100,"b18bdf","ffd4ef"],
	["Marez",6,292,"e1a052","fff2ab"],
	["Lake Capua",-228,408,"51bdb6","c9ffe9"],
	["Lacona",-286,62,"c267a3","ffd9bc"]
]
var trees: Array[Node3D] = []
var lights: Array[OmniLight3D] = []
var crown := ShaderMaterial.new()
var petals := ShaderMaterial.new()
var rng := RandomNumberGenerator.new()
var _branches := SurfaceTool.new()
var _tips: Array[Vector3] = []
var _leaf := QuadMesh.new()
var _fall := MultiMesh.new()

func _ready() -> void:
	name = "GroveWalk"
	rng.seed = 95913
	crown.shader = preload("res://assets/shaders/blossom.gdshader")
	petals.shader = preload("res://assets/shaders/petals.gdshader")
	crown.set_shader_parameter("spray",_spray())
	_leaf.material = crown
	_make_petals()
	var trunk := _tree()
	for i in SITES.size():
		var site: Array = SITES[i]
		var tree := Node3D.new()
		tree.position = Vector3(site[1],Game.height_at(site[1],site[2]),site[2])
		tree.rotation.y = i*2.42
		add_child(tree)
		trees.append(tree)
		get_parent().nav.block_cell(tree.position)
		var bark := MeshInstance3D.new()
		bark.mesh = trunk
		bark.visibility_range_end = 215
		tree.add_child(bark)
		_canopy(tree,Color(site[3]),Color(site[4]))
		var veil := MultiMeshInstance3D.new()
		veil.multimesh = _fall
		veil.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		veil.visibility_range_end = 62
		tree.add_child(veil)
		var lantern := OmniLight3D.new()
		lantern.position = Vector3(0,3,1.2)
		lantern.light_color = Color(site[4])
		lantern.omni_range = 10
		lantern.light_energy = 0
		tree.add_child(lantern)
		lights.append(lantern)
		var body := StaticBody3D.new()
		tree.add_child(body)
		var collision := CollisionShape3D.new()
		var cylinder := CylinderShape3D.new()
		cylinder.radius = .69
		cylinder.height = 3.8
		collision.shape = cylinder
		collision.position.y = 1.9
		body.add_child(collision)

func _tree() -> ArrayMesh:
	_branches.begin(Mesh.PRIMITIVE_TRIANGLES)
	_limb(Vector3(0,-.85,0),Vector3(-.48,2.1,.17),Vector3(.34,4.6,0),1.17,.44)
	for i in 10:
		var dir := Vector3.RIGHT.rotated(Vector3.UP,i*2.4)
		_limb(Vector3(0,.92,0),dir*1.12+Vector3.UP*.16,dir*rng.randf_range(2.2,3.6)-Vector3.UP*.4,.39,.05)
	for i in 12:
		var dir := Vector3.RIGHT.rotated(Vector3.UP,i*2.4)
		var start := Vector3(.06,3.5+i*.078,0)
		var high := float(i)/11
		var fork := start+dir*(2.76-1.53*high)+Vector3.UP*(.62+high*2.65)
		_limb(start, start+dir*1.3+Vector3.DOWN*.17,fork,.4,.16)
		for side in [-1,1]:
			var out := dir.rotated(Vector3.UP,side*.47)
			var tip := fork+out*rng.randf_range(1.1,2.65)+Vector3.UP*rng.randf_range(.67,1.96)
			_limb(fork,fork+out*1.24,tip,.175,.038)
			_tips.append(tip)
	var bark := StandardMaterial3D.new()
	bark.vertex_color_use_as_albedo = true
	bark.roughness = 1
	bark.cull_mode = BaseMaterial3D.CULL_DISABLED
	_branches.set_material(bark)
	return _branches.commit()

func _limb(start: Vector3, bend: Vector3, end: Vector3, root: float, tip: float) -> void:
	var axis := (end-start).normalized()
	var ref := Vector3.FORWARD if absf(axis.z)<.9 else Vector3.RIGHT
	var prev := PackedVector3Array()
	for k in 7:
		var t := k/6.0
		var a := start.lerp(bend,t)
		var b := bend.lerp(end,t)
		var center := a.lerp(b,t)
		var tangent := (b-a).normalized()
		var u := tangent.cross(ref).normalized()
		var v := tangent.cross(u)
		var ring := PackedVector3Array()
		for j in 10:
			var angle := j*TAU/10
			ring.append(center + (u*cos(angle)+v*sin(angle))*lerpf(root,tip,t)*(1+.085*sin(j*4.4+t)))
		if k > 0:
			for j in 10:
				var nxt := (j+1)%10
				var normal := (ring[j]-center).normalized()
				var paint := Color("#402336").lerp(Color("#855140"),.4+.24*sin(j*9.8)+.22*t)
				for point in [prev[j],ring[j],prev[nxt],prev[nxt],ring[j],ring[nxt]]:
					_branches.set_normal(normal)
					_branches.set_color(paint)
					_branches.add_vertex(point)
		prev = ring

func _canopy(tree: Node3D, base: Color, edge: Color) -> void:
	var clusters := MultiMesh.new()
	clusters.transform_format = MultiMesh.TRANSFORM_3D
	clusters.use_colors = true
	clusters.mesh = _leaf
	clusters.instance_count = _tips.size()*40
	var idx := 0
	for tip in _tips:
		for j in 40:
			var d := Vector3.RIGHT.rotated(Vector3.UP,j*2.4)
			var center := tip+d*rng.randf_range(.06,1.97)+Vector3.UP*rng.randf_range(-.79,1.1)
			var size := rng.randf_range(.64,1.24)
			var basis := Basis(Vector3.UP,j*2.4).scaled_local(Vector3(2.12,1.56,1.94)*size)
			clusters.set_instance_transform(idx,Transform3D(basis,center))
			clusters.set_instance_color(idx,base.lerp(edge,clampf(.46+(center.y-tip.y)*.46+rng.randf_range(-.17,.17),0,1)))
			idx += 1
	var canopy := MultiMeshInstance3D.new()
	canopy.multimesh = clusters
	canopy.visibility_range_end = 215
	tree.add_child(canopy)

func _make_petals() -> void:
	var quad := QuadMesh.new()
	quad.size = Vector2(.17,.17)
	quad.material = petals
	_fall.transform_format = MultiMesh.TRANSFORM_3D
	_fall.mesh = quad
	_fall.instance_count = 150
	_fall.custom_aabb = AABB(Vector3(-9,-1,-9),Vector3(18,11,18))
	for i in _fall.instance_count:
		var p := Vector3(rng.randf_range(-6,6),rng.randf_range(6.6,8.4),rng.randf_range(-6,6))
		_fall.set_instance_transform(i,Transform3D(Basis.IDENTITY,p))

func _process(_delta: float) -> void:
	if not is_instance_valid(Game.player): return
	var dusk := smoothstep(5.4,7.3,absf(float(Game.state.time)-12.5))
	crown.set_shader_parameter("dusk",dusk)
	petals.set_shader_parameter("dusk",dusk)
	for i in trees.size():
		var distance := trees[i].global_position.distance_to(Game.player.global_position)
		lights[i].visible = distance<55 and dusk>.02
		lights[i].light_energy = 3.1*dusk
		if distance<5.2 and not Game.flag("grove_"+str(i)) and not Game.player.input_locked and not Game.player._dead:
			_discover(i)

func _discover(i: int) -> void:
	Game.set_flag("grove_"+str(i))
	Game.heal(30)
	Game.state.mana = Game.state.mana_max
	var count := 0
	for j in trees.size():
		if Game.flag("grove_"+str(j)): count += 1
	Powers.earn(15 if count == trees.size() else 3,"%s • Blossom grove %d/%d • Mana restored" % [SITES[i][0], count,trees.size()])
	Events.sfx.emit("unlock",Game.player.global_position)
	Juice.burst(self,Game.player.global_position+Vector3.UP,Color("#ffdf94"),32,2.4,.054,.8,1.4)
	Game.save()

## Paint a single reusable spray of leaves. Cutout edges keep the silhouette
## fine without sorting alpha-blended layers or allocating one node per leaf.
func _spray() -> Texture2D:
	var image := Image.create(128,128,false,Image.FORMAT_RGBA8)
	for i in 125:
		var angle := rng.randf_range(0,TAU)
		var offset := Vector2.RIGHT.rotated(angle)*rng.randf_range(0,49)
		var center := Vector2i(Vector2(64,64)+offset)
		var axis := Vector2.RIGHT.rotated(angle+rng.randf_range(-1.2,1.2))
		var tint := rng.randf_range(.66,1.0)
		var radius := rng.randf_range(7,15)
		for y in range(-15,16):
			for x in range(-15,16):
				var d := Vector2(x,y)
				if absf(d.dot(axis))/radius + pow(d.cross(axis)/6.0,2) > 1: continue
				var pixel := center+Vector2i(x,y)
				if pixel.x>=0 and pixel.x<128 and pixel.y>=0 and pixel.y<128:
					image.set_pixelv(pixel,Color(tint,tint,tint,1))
	image.generate_mipmaps()
	return ImageTexture.create_from_image(image)
