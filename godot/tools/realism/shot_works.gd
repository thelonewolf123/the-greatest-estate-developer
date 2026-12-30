extends Node
## Stills of what Lloyd builds, at any stage, without the story: the same world as
## shot_world.gd but with EstateWorks put up by hand. Leave the town out for speed.
##   GD=... gd.sh --resolution 1280x720 res://tools/realism/shot_works.tscn -- <outdir> <views.json> [only,only]
## A view: {"name","eye":[x,metres above ground,z],"at":[...],"fov":65,"hour":10,"rain":0,"on":"arches",
##   "sites":{"arches":20},"heating":[3,2],"road":4,"tunnel":4,"done":["drain"],"polluted":true,"town":true}
## With "on", eye and at are measured from that place (y still from the ground below them; "lift":true: from the place).
var world: World
var cam := Camera3D.new()
var works := Node3D.new()
var grass := Grass.new()
var built := ""


func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var out: String = args[0]
	var views: Array = JSON.parse_string(FileAccess.get_file_as_string(args[1]))
	var only: PackedStringArray = args[2].split(",") if args.size() > 2 and args[2] != "" else PackedStringArray()
	if only.size(): views = views.filter(func(v: Dictionary) -> bool: return only.has(v.name))
	Game.use_test_save_root("shot_works")
	Game.mode = "novel"
	world = World.new()
	world.name = "World"
	add_child(world)
	grass.name = "Grass"
	world.add_child(grass)
	if views.any(func(v: Dictionary) -> bool: return v.get("town", false)): world.add_child(preload("res://scripts/world/frontera.gd").new())
	grass.setup(world, Grass.count_for(700.0))
	add_child(works)
	var nav := Nav.new()
	add_child(nav)
	var dn := DayNight.new()
	dn.paused = true
	add_child(dn)
	add_child(cam)
	cam.current = true
	cam.far = 900
	var weather: Node = load("res://scripts/view/weather_view.gd").new()
	weather.set_process(false)
	add_child(weather)
	for v in views:
		_build(v)
		var o := Vector3.ZERO
		if v.has("on"): o = world.place_position(v.on)
		var eye := _spot(v.eye, o, v.get("lift", false))
		cam.fov = float(v.get("fov", 65))
		cam.look_at_from_position(eye, _spot(v.at, o, v.get("lift", false)))
		var h := float(v.get("hour", 10))
		var r := float(v.get("rain", 0))
		Game.state.time = h
		dn.debug_set(h, r)
		await get_tree().physics_frame
		await get_tree().process_frame
		dn._look = 0.0
		dn._look_up(3.0)
		dn._look_up(3.0)
		var t0 := Time.get_ticks_msec()
		for i in 5:
			weather.show_rain(r > 0, 5.0 if i == 0 else .07)
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var file := "%s/%s.png" % [out, v.name]
		get_viewport().get_texture().get_image().save_png(file)
		var info := func(what: int) -> int: return RenderingServer.get_rendering_info(what)
		print("SHOT %s  %d ms  draws %d  prims %d" % [file, Time.get_ticks_msec() - t0, info.call(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), info.call(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
	get_tree().quit()


func _spot(p: Array, o: Vector3, from_place: bool) -> Vector3:
	var x := o.x + float(p[0])
	var z := o.z + float(p[2])
	return Vector3(x, (o.y if from_place else Game.height_at(x, z)) + float(p[1]), z)


func _build(v: Dictionary) -> void:
	var key := str([v.get("sites"), v.get("heating"), v.get("road"), v.get("tunnel"), v.get("done"), v.get("polluted")])
	if key == built: return
	built = key
	for c in works.get_children(): c.free()
	var e := {"done": {}, "polluted": v.get("polluted", false)}
	for d in v.get("done", []): e.done[d] = true
	for id in v.get("sites", {}): EstateWorks.site(id, int(v.sites[id]), _root(id), e)
	if v.has("heating"): EstateWorks.heating(_root("pub"), int(v.heating[0]), int(v.heating[1]))
	if v.has("road"): EstateWorks.road(_root("works"), int(v.road))
	if v.has("tunnel"): EstateWorks.tunnel(_root("seam"), int(v.tunnel))
	var bare: Array = []
	for id in v.get("sites", {}): bare.append_array(EstateWorks.bare(id, int(v.sites[id]), e, world.place_position(id)))
	grass.set_clear_rects(bare, "works")
	# what it costs, on its own
	var parts := 0
	var tris := 0
	for g in works.find_children("*", "GeometryInstance3D", true, false):
		if g is MeshInstance3D and g.mesh is ArrayMesh:
			parts += 1
			tris += _tris(g.mesh)
		elif g is MultiMeshInstance3D and g.multimesh:
			parts += 1
			tris += _tris(g.multimesh.mesh) * g.multimesh.instance_count
	print("WORKS %s  %d drawn things  %d triangles at full detail" % [key, parts, tris])


func _tris(m: Mesh) -> int:
	var n := 0
	for i in m.get_surface_count():
		if m is ArrayMesh: n += int(maxi((m as ArrayMesh).surface_get_array_index_len(i), 0) / 3.0)
	return n


func _root(id: String) -> Node3D:
	var root := Node3D.new()
	works.add_child(root)
	root.position = world.place_position(id)
	return root
