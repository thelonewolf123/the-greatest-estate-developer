extends Node3D
## Roadside families sleep outside the local grove. All positions are in world metres.
## Adapted from Peat and Parcel. Habitats follow the baked estate navigation grid.
enum { DEER, RABBIT, BIRD, BUTTERFLY }
const BODIES := ["deer", "rabbit", "robin", "butterfly"]
const CAUTION := [12.0, 8.0, 6.0, 2.1]
const SPEED := [6.8, 4.2, 7.3, 1.9]

class Animal extends Node3D:
	var kind: int
	var home: Vector3
	var phase: float
	var body: MeshInstance3D
	var parts: Array[MeshInstance3D] = []
	var alert := 0.0
	var escape := 0.0
	var rest := 0.0
	var direction := Vector3.ZERO
	var travel := 0.0
	var motion := 0.0
	var forage := 0.0
	var cooldown := 0.0
	var base_yaw := 0.0

var _world: World
var _rng := RandomNumberGenerator.new()
var animals: Array[Animal] = []
var _nav: Nav
var _meshes := {}
var _calls: Array[AudioStreamPlayer3D] = []
var _cool := 0.0
var _time := 0.0
var _song := 4.0

func build(world: World, nav: Nav) -> void:
	_world = world
	_nav = nav
	_rng.seed = 41476
	for i in 3:
		var source := AudioStreamPlayer3D.new()
		source.max_distance = 36
		source.bus = "SFX"
		add_child(source)
		_calls.append(source)
	for key in ["manor","east","works","orcs","flog","quarry","marez","farm","cistern","radona","arches","capua","mine","lacona","ice","ditch"]:
		if not world.places.has(key): continue
		var center := world.place_position(key)
		for i in 8:
			var dir := Vector2.RIGHT.rotated(i*TAU/8 + _rng.randf_range(-.24,.24))
			var spot := Vector2(center.x,center.z) + dir*_rng.randf_range(21,48)
			if i == 0:
				for j in 3: _spawn(DEER,spot+Vector2(j*2,j-1),j)
			else: _spawn(1+i%3,spot,0)

	_meadows()

func _process(delta: float) -> void:
	if not is_instance_valid(Game.player): return
	var walker := Game.player as CharacterBody3D
	tick(Game.player.global_position,true,walker.velocity.length() if walker else 0.0,minf(delta,.08))

func _model(id: String) -> Mesh:
	if not _meshes.has(id):
		var scene := load("res://assets/woodland/%s.glb" % id) as PackedScene
		var root := scene.instantiate()
		var mesh: Mesh = root.find_children("*","MeshInstance3D",true,false)[0].mesh
		var paint := ShaderMaterial.new()
		paint.shader = preload("res://assets/shaders/painted.gdshader")
		paint.set_shader_parameter("moves",1.0)
		for i in mesh.get_surface_count(): mesh.surface_set_material(i,paint)
		_meshes[id] = mesh
		root.free()
	return _meshes[id]

func _part(parent: Node3D, id: String, at: Vector3) -> MeshInstance3D:
	var part := MeshInstance3D.new()
	part.mesh = _model(id)
	part.position = at
	parent.add_child(part)
	return part

func _ground(p: Vector3) -> float:
	return _world.height_at(p.x,p.z)

func _clear(p: Vector3, kind: int) -> bool:
	return _nav.is_walkable(p) and p.y > _world.water_level + .4 and (kind >= BIRD or _world.plant_ground(p.x,p.z).is_empty())

func _spawn(kind: int, spot: Vector2, index: int) -> void:
	var p := Vector3(spot.x,0,spot.y)
	for attempt in 12:
		p.y = _ground(p)
		if _clear(p,kind): break
		if attempt == 11: return
		p = Vector3(spot.x+_rng.randf_range(-3,3),0,spot.y+_rng.randf_range(-3,3))
	var a := Animal.new()
	a.kind = kind
	a.position = p
	a.home = p
	a.phase = _rng.randf_range(0,TAU)
	a.base_yaw = _rng.randf_range(-PI,PI)
	a.rotation.y = a.base_yaw
	a.body = _part(a,BODIES[kind],Vector3.ZERO)
	a.visible = false
	add_child(a)
	animals.append(a)
	match kind:
		DEER:
			a.scale *= [1.12,0.97,0.76][index]
			a.parts.append(_part(a.body,"stag_head" if index == 0 else "deer_head",Vector3(0,1.02,0.45)))
			for side: float in [-1.0,1.0]:
				for z: float in [-0.4,0.4]:
					a.parts.append(_part(a.body,"deer_leg",Vector3(side*0.145,0.84,z)))
		RABBIT:
			a.parts.append(_part(a.body,"rabbit_ears",Vector3(0,0.392,0.135)))
		BIRD, BUTTERFLY:
			if kind == BIRD:
				var stump := _part(self,"perch",p)
				stump.visibility_range_end = 105
				a.body.position.y = 0.83
			for side: float in [-1.0,1.0]:
				var wing := _part(a.body,BODIES[kind]+"_wing",Vector3(side*0.052,0.13,0) if kind==BIRD else Vector3.ZERO)
				wing.scale.x = side
				a.parts.append(wing)

func _sound(id: String, p: Vector3, db: float) -> void:
	for source in _calls:
		if source.playing: continue
		source.stream = load("res://assets/woodland/%s.wav" % id)
		source.position = p
		source.pitch_scale = _rng.randf_range(0.88,1.14)
		source.volume_db = db
		source.play()
		return

func scare(p: Vector3, radius: float) -> void:
	for a in animals:
		if a.position.distance_to(p) < radius: _startle(a,p)

func _startle(a: Animal, p: Vector3) -> void:
	if a.escape > 0: return
	var away := a.position-p
	away.y = 0
	if away.length_squared() < 0.001: away = Vector3.BACK.rotated(Vector3.UP,a.base_yaw)
	a.direction = away.normalized().rotated(Vector3.UP,_rng.randf_range(-0.42,0.42))
	a.escape = _rng.randf_range(1.45,2.55) if a.kind != BUTTERFLY else 0.85
	a.rest = _rng.randf_range(3,7)
	a.cooldown = a.escape + 0.6
	if a.kind != BUTTERFLY and _cool <= 0:
		_sound("wings" if a.kind==BIRD else "bracken",a.position,-10 if a.kind==DEER else -16)
		_cool = 0.4

func tick(p: Vector3, walking: bool, speed: float, delta: float) -> void:
	_time += delta
	_cool -= delta
	var day: bool = Game.state.time > 6 and Game.state.time < 20
	_song -= delta
	for a in animals:
		var dist := a.position.distance_to(p)
		var near := dist < (135 if a.kind==DEER else 65)
		a.visible = near and (a.kind < BIRD or day)
		if not a.visible:
			if a.rest > 0 or a.escape > 0 or a.position != a.home:
				a.position = a.home
				a.escape = 0
				a.rest = 0
				a.cooldown = 0
				a.forage = 0
				a.motion = 0
				a.alert = 0
				if a.kind == BIRD: a.body.position.y = 0.83
			continue
		var range_ := float(CAUTION[a.kind]) + minf(speed,24) * (0.26 if walking else 0.59)
		if not walking: range_ += 2.5
		var danger := dist < range_ and (speed > 0.45 or dist < range_*0.55)
		a.alert = move_toward(a.alert,1 if dist < range_*1.48 else 0,delta*3)
		if danger and a.cooldown <= 0: _startle(a,p)
		if a.kind == BIRD and day and dist < 30 and _song <= 0 and a.escape <= 0:
			_sound("chirrup",a.position,-16)
			_song = _rng.randf_range(5,12)
		_move(a,delta)
		_pose(a,delta)

func _move(a: Animal, dt: float) -> void:
	a.escape = maxf(0,a.escape-dt)
	a.rest = maxf(0,a.rest-dt)
	a.cooldown = maxf(0,a.cooldown-dt)
	var offset := a.home-a.position
	offset.y = 0
	var fleeing := a.escape > 0
	# A few steps between mouthfuls, then stop and graze at the new spot.
	if a.kind == DEER and not fleeing and a.rest <= 0 and a.alert < 0.2 and offset.length() < 0.32:
		a.forage = _rng.randf_range(1.6,3.2)
		a.rest = _rng.randf_range(8,14)
		a.direction = Vector3.BACK.rotated(Vector3.UP,a.base_yaw + sin(_time*0.25+a.phase))
	if fleeing or a.alert > 0.35: a.forage = 0.0
	var returning := not fleeing and a.rest <= 0 and offset.length() > 0.3 and a.alert < 0.5
	var speed := float(SPEED[a.kind]) if fleeing else 0.0
	if a.forage > 0:
		a.forage -= dt
		speed = 0.56
	if returning:
		a.direction = offset.normalized()
		speed = float(SPEED[a.kind])*0.38
	if not fleeing and not returning and a.kind == RABBIT and a.alert < 0.3 and sin(_time*0.91+a.phase)>0.91:
		speed = 1.15
		a.direction = Vector3.BACK.rotated(Vector3.UP,a.base_yaw)
	if a.kind == BIRD and not fleeing and not returning and (a.rest > 0 or offset.length() > 0.3):
		# Bank over the verge until the walker has passed the perch.
		a.direction = a.direction.rotated(Vector3.UP,dt*1.6)
		speed = 4.8
	if returning: speed = minf(speed,offset.length()/maxf(dt,0.001))
	var moved := false
	if speed > 0:
		for angle: float in [0.0,0.65,-0.65,1.27,-1.27]:
			var dir := a.direction.rotated(Vector3.UP,angle)
			var q := a.position + dir*speed*dt
			q.y = _ground(q)
			if a.kind < BIRD and (absf(q.y-a.position.y)>speed*dt*0.85 or not _clear(q,a.kind)): continue
			if a.kind == BIRD: a.body.position.y += a.position.y - q.y
			a.position = q
			a.direction = dir
			a.rotation.y = lerp_angle(a.rotation.y,atan2(dir.x,dir.z),1-exp(-dt*12))
			moved = true
			a.travel += speed*dt
			break
	a.motion = move_toward(a.motion,clampf(speed*0.48,0.32,1.0) if moved else 0.0,dt*6)

func _pose(a: Animal, dt: float) -> void:
	var t := _time+a.phase
	var m := a.motion
	match a.kind:
		DEER:
			var step := a.travel*2.65
			var gaze := a.parts[0]
			gaze.rotation.x = lerpf(1.37*smoothstep(-0.5,0.48,sin(t*0.84)),0.02,maxf(m,a.alert))
			gaze.rotation.y = sin(t*1.3)*0.23*(1-m)
			a.body.position.y = absf(sin(step))*0.085*m + 0.009*sin(t*3)
			a.body.rotation.x = sin(step*2)*0.055*m
			for i in 4:
				var phase := step + (PI if i%2 else 0.0) + (0.85 if i>=2 else 0.0)
				a.parts[i+1].rotation.x = sin(phase)*0.68*m
		RABBIT:
			a.parts[0].rotation.x = lerpf(-0.42+sin(t*4)*0.1,0.15,a.alert)-m*0.95
			a.body.position.y = absf(sin(a.travel*2.9))*0.33*m
			a.body.rotation.x = -sin(a.travel*5.8)*0.24*m
		BIRD:
			var flying := a.escape > 0 or a.rest > 0 or m > 0.1
			a.body.position.y = move_toward(a.body.position.y,4.4+sin(t*3)*0.4 if flying else 0.83,dt*(6 if flying else 2))
			var fold := 1.0 - smoothstep(0.84,1.35,a.body.position.y)
			var flap := lerpf(sin(t*49)*1.03,-0.35,fold)
			for i in 2:
				a.parts[i].rotation.y = (-1 if i==0 else 1)*fold*1.28
				a.parts[i].scale.x = (-1 if i==0 else 1)*(1.0-0.38*fold)
			a.parts[0].rotation.z = -flap
			a.parts[1].rotation.z = flap
			a.body.rotation.x = 0.0 if flying else maxf(0,sin(t*4))*0.32
		BUTTERFLY:
			var landing := smoothstep(0.63,0.98,sin(t*0.78))*(1.0-maxf(m,a.alert))
			var drift := Vector3(cos(t*1.54)*0.52,0.91+sin(t*2.5)*0.29+m*0.85,sin(t*1.24)*0.59)
			a.body.position = drift.lerp(Vector3.UP*0.52,landing)
			a.body.rotation.y = t*1.2
			a.parts[0].rotation.z = lerpf(-0.64-sin(t*36)*0.76,-1.1+0.19*sin(t*4),landing)
			a.parts[1].rotation.z = -a.parts[0].rotation.z

# Batch flowers by clearing, so the renderer can cull whole banks at a time.
func _meadows() -> void:
	var seedling := RandomNumberGenerator.new()
	seedling.seed = 317
	for i in range(0, animals.size(), 3):
		var origin := animals[i].home
		var species: String = ["Flower_4_Group","Flower_3_Group","Clover_1"][seedling.randi_range(0,2)]
		var transforms: Array[Transform3D] = []
		for j in 22:
			var pos := origin + Vector3(seedling.randfn(0,4.2),0,seedling.randfn(0,1.9))
			pos.y = _ground(pos)
			if not _clear(pos,RABBIT): continue
			var basis := Basis(Vector3.UP,seedling.randf_range(0,TAU))
			transforms.append(Transform3D(basis.scaled(Vector3.ONE*seedling.randf_range(.7,1.05)),pos-origin))
		if transforms.is_empty(): continue
		var group := MultiMeshInstance3D.new()
		var flowers := MultiMesh.new()
		flowers.transform_format = MultiMesh.TRANSFORM_3D
		flowers.mesh = Plants.mesh(species)
		group.material_override = Plants.material()
		flowers.instance_count = transforms.size()
		for j in transforms.size(): flowers.set_instance_transform(j,transforms[j])
		group.multimesh = flowers
		group.position = origin
		group.visibility_range_end = 58
		group.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
		add_child(group)
