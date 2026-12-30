extends Node
## The cast standing in the real village, under its light.
##   xvfb-run -a godot --path godot --fixed-fps 30 --rendering-driver opengl3 res://tools/people/street.tscn --resolution 1280x720 -- <outdir> <views.json> [only,only]
## A view: {"name","eye":[x,y,z],"at":[x,y,z],"fov":50,"hour":10,"rain":0,"people":[{"id","at":[x,z],"yaw":0,"clip":"Idle","t":1,"mood":"calm"}]}. y is metres above the ground.
var world: World
var cam := Camera3D.new()


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var views: Array = JSON.parse_string(FileAccess.get_file_as_string(args[1]))
	var only: PackedStringArray = args[2].split(",") if args.size() > 2 else PackedStringArray()
	Game.use_test_save_root("street")
	world = World.new()
	world.name = "World"
	add_child(world)
	var grass := Grass.new()
	world.add_child(grass)
	world.add_child(preload("res://scripts/world/frontera.gd").new())
	grass.setup(world, Grass.count_for(700.0))
	for v in views:
		if str(v.name).begins_with("bed"):
			world.add_child(load("res://scripts/story/novel_bedroom.gd").new())
			break
	Game.state.time = 10
	var dn := DayNight.new()
	dn.paused = true
	add_child(dn)
	add_child(cam)
	cam.current = true
	cam.far = 900
	for v: Dictionary in views:
		if only.size() and only[0] != "" and not only.has(str(v.name)): continue
		var folk: Array = []
		for q: Dictionary in v.get("beasts", []):
			var b := preload("res://scripts/people/beast.gd").new()
			world.add_child(b)
			b.setup(str(q.id))
			b.scale = Vector3.ONE * float(q.get("scale", 1))
			b.global_position = Vector3(q.at[0], _floor(q.at[0], q.at[1], float(v.get("floor", 0))), q.at[1])
			b.rotation_degrees.y = float(q.get("yaw", 0))
			b.play(str(q.get("clip", "Idle")), 0.0)
			b.player.seek(float(q.get("t", 1.0)), true)
			folk.append(b)
		for p: Dictionary in v.get("people", []):
			var m := CreatureModel.new()
			world.add_child(m)
			m.setup(str(p.id), float(p.get("height", 0)))
			m.global_position = Vector3(p.at[0], _floor(p.at[0], p.at[1], float(v.get("floor", 0))), p.at[1])
			m.rotation_degrees.y = float(p.get("yaw", 0))
			m.play(str(p.get("clip", "Idle")), 0.0)
			m._player.seek(float(p.get("t", 1.0)), true)
			if p.has("mood"): m.figure.face.rest = str(p.mood); m.figure.face.feel(str(p.mood))
			if p.get("look", "cam") is Array: m.figure.gaze.point = Vector3(p.look[0], m.global_position.y + float(p.look[1]), p.look[2])
			elif str(p.get("look", "cam")) == "cam": m.figure.gaze.target = cam
			folk.append(m)
		var e: Array = v.eye
		var a: Array = v.at
		var fl := float(v.get("floor", 0))
		cam.fov = float(v.get("fov", 50))
		cam.look_at_from_position(Vector3(e[0], _floor(e[0], e[2], fl) + e[1], e[2]), Vector3(a[0], _floor(a[0], a[2], fl) + a[1], a[2]))
		dn.debug_set(float(v.get("hour", 10)), float(v.get("rain", 0)))
		await get_tree().physics_frame
		await get_tree().process_frame
		dn._look = 0.0
		dn._look_up(3.0)
		dn._look_up(3.0)
		for i in int(v.get("wait", 9)): await get_tree().process_frame
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("%s/%s.png" % [args[0], v.name])
		print("SHOT ", v.name, " draws ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " prims ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME))
		for m in folk: m.queue_free()
	get_tree().quit()


## The ground, or the floor of a house standing on it.
func _floor(x: float, z: float, up: float) -> float:
	var g := Game.height_at(x, z)
	if up <= 0.0: return g
	var q := PhysicsRayQueryParameters3D.create(Vector3(x, g + up, z), Vector3(x, g - 1, z))
	var hit := world.get_world_3d().direct_space_state.intersect_ray(q)
	return hit.position.y if hit else g
