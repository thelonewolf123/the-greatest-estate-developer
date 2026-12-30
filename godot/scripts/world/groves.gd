extends Node3D
## Optional, persistent discoveries: five old fruit trees in flower. One grown mesh
## (asset-src/realism/plants.py, blossom_tree) is shared; the petals' dye, the turn and
## the place vary.
const SITES := [
	["South Gate", -64,120,"f3b6bd","ffdfad"],
	["East Ridge",150,-100,"cdb2e2","ffd4ef"],
	["Marez",6,292,"f2cf7a","fff2ab"],
	["Lake Capua",-228,408,"f4f3ea","e6f2ee"],
	["Lacona",-286,62,"d98aa6","ffd9bc"]
]
var trees: Array[Node3D] = []
var lights: Array[OmniLight3D] = []
var _crowns: Array[ShaderMaterial] = []
var _petals: Array[ShaderMaterial] = []
var rng := RandomNumberGenerator.new()
var _fall := MultiMesh.new()

func _ready() -> void:
	name = "GroveWalk"
	rng.seed = 95913
	_make_petals()
	for i in SITES.size():
		var site: Array = SITES[i]
		var tree := Node3D.new()
		tree.position = Vector3(site[1],Game.height_at(site[1],site[2]),site[2])
		tree.rotation.y = i*2.42
		add_child(tree)
		trees.append(tree)
		get_parent().nav.block_cell(tree.position)
		var crown := Plants.material(Vector4(-2,-1,1e5,1e5+1),Color(site[3]))
		_crowns.append(crown)
		var holder := Plants.tree(tree,"blossom_tree",Transform3D.IDENTITY,340)
		for view: GeometryInstance3D in holder.get_children(): view.material_override = crown
		var fallen := []
		for j in 5: fallen.append(Transform3D(Basis(Vector3.UP,j*1.9),Vector3(cos(j*2.4),0,sin(j*2.4))*(1.4+j*.5)))
		Plants.scatter(tree,"wall_flowers",fallen,46)
		var veil := MultiMeshInstance3D.new()
		var petals := ShaderMaterial.new()
		petals.shader = preload("res://assets/shaders/petals.gdshader")
		petals.set_shader_parameter("dye",Color(site[3]))
		_petals.append(petals)
		veil.multimesh = _fall
		veil.material_override = petals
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

func _make_petals() -> void:
	var quad := QuadMesh.new()
	quad.size = Vector2(.045,.045)
	_fall.transform_format = MultiMesh.TRANSFORM_3D
	_fall.mesh = quad
	_fall.instance_count = 220
	_fall.custom_aabb = AABB(Vector3(-9,-1,-9),Vector3(18,11,18))
	for i in _fall.instance_count:
		var p := Vector3(rng.randf_range(-5,5),rng.randf_range(4.6,7.6),rng.randf_range(-5,5))
		_fall.set_instance_transform(i,Transform3D(Basis.IDENTITY,p))

func _process(_delta: float) -> void:
	if not is_instance_valid(Game.player): return
	var dusk := smoothstep(5.4,7.3,absf(float(Game.state.time)-12.5))
	for i in trees.size():
		_crowns[i].set_shader_parameter("bloom",dusk*.8)
		_petals[i].set_shader_parameter("dusk",dusk)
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
