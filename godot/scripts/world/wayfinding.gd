extends Node3D
## A temporary guide through the actual walkable cells. The light runs ahead
## of the player and turns corners, even when the objective is behind a wall.
const LIFE := 14.0
var nav: Nav
var path := PackedVector3Array()
var remaining := 0.0
var _last := Vector3.INF
var _goal := Vector3.INF
var _cool := 0.0
var _elapsed := 0.0
var _trail := MultiMesh.new()
var _survey := false

func _ready() -> void:
	var shape := SphereMesh.new()
	shape.radial_segments = 8
	shape.rings = 3
	shape.radius = .053
	shape.height = .106
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.vertex_color_use_as_albedo = true
	shape.material = mat
	_trail.mesh = shape
	_trail.transform_format = MultiMesh.TRANSFORM_3D
	_trail.use_colors = true
	_trail.instance_count = 52
	_trail.visible_instance_count = 0
	var light := MultiMeshInstance3D.new()
	light.multimesh = _trail
	light.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	light.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(light)
	Events.surveyed.connect(func(_at): _survey = true)

func _process(delta: float) -> void:
	if not is_instance_valid(Game.player) or not Game.story: return
	if Game.player.input_locked or Game.player._dead:
		_stop()
		return
	var toggle := Input.is_action_just_pressed("lens")
	if toggle and remaining > 0:
		_stop()
		return
	if toggle or _survey:
		_survey = false
		remaining = LIFE
		_cool = 0
		_last = Vector3.INF
		_elapsed = 0
	if remaining <= 0: return
	remaining -= delta
	_elapsed += delta
	_cool -= delta
	var here: Vector3 = Game.player.global_position
	if _cool <= 0:
		var goal: Vector3 = Game.story.marker()
		if not goal.is_finite() or here.distance_to(goal) < 2.2:
			_stop()
			return
		if here.distance_to(_last)>5 or goal.distance_to(_goal)>1:
			# Round the town's dressing where Ways has a fine map, the open grid elsewhere.
			path = Ways.route(here, goal) if Ways.here else PackedVector3Array()
			if path.size() < 2: path = nav.find_path(here,goal,900)
			_last = here
			_goal = goal
			if path.is_empty():
				_stop()
				if toggle: Events.toast.emit("Move onto the road to trace a route")
				return
		_cool = .38
	if remaining <= 0:
		_stop()
		return
	_draw_trail(here)

func _stop() -> void:
	remaining = 0
	_survey = false
	path.clear()
	_trail.visible_instance_count = 0

func _draw_trail(here: Vector3) -> void:
	var n := 0
	var dist := 0.0
	var start := here
	var sample := 1.1
	for end in path:
		if end == path[0] and path.size()>1: continue
		var length := start.distance_to(end)
		while sample < dist+length and n < _trail.instance_count:
			var at := start.lerp(end,(sample-dist)/length)
			at.y = Game.height_at(at.x,at.z)+.23+.055*sin(_elapsed*3-sample)
			var wave := pow(.5+.5*cos(sample*.62-_elapsed*5.5),5)
			var scale_ := (.54+wave*.94)*smoothstep(0,1,remaining)*(1.0-smoothstep(32,40,sample))
			_trail.set_instance_transform(n,Transform3D(Basis.IDENTITY.scaled(Vector3.ONE*scale_),at))
			_trail.set_instance_color(n,Color("#ffae42").lerp(Color("#fffbc4"),wave))
			sample += .77
			n += 1
		if n == _trail.instance_count: break
		dist += length
		start = end
	_trail.visible_instance_count = n
