extends Node
## Stills of what Lloyd builds, at any stage, without the story: the same world as
## shot_world.gd but with EstateWorks put up by hand. Leave the town out for speed.
##   GD=... gd.sh --resolution 1280x720 res://tools/realism/shot_works.tscn -- <outdir> <views.json> [only,only]
## A view: {"name","eye":[x,metres above ground,z],"at":[...],"fov":65,"hour":10,"rain":0,"on":"arches",
##   "sites":{"arches":20},"heating":[3,2],"road":4,"tunnel":4,"done":["drain"],"polluted":true,"town":true}
## Or as the story stands: {"job":"drain","stage":1,"count":2} puts up every site as the player finds it
## at that point ("job":"after:drain": just finished); "sites" then only picks which to draw.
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
	Data.select_campaign("novel")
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
		var cost := _seen()
		print("SHOT %s  %d ms  draws %d  prims %d  of these the works: %d draws  %d triangles  heaviest %s" % [file, Time.get_ticks_msec() - t0, info.call(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), info.call(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), cost[0], cost[1], cost[2]])
	get_tree().quit()


## Draws and triangles of the works from where the camera stands, repeats counted, each at the LOD Godot
## picks for it (an error under one pixel, by the distance to its box): [draws, triangles, the heaviest five].
func _seen() -> Array:
	var draws := 0
	var total := 0
	var each := {}
	var pixel := 2.0 * tan(deg_to_rad(cam.fov) / 2) / get_viewport().get_visible_rect().size.y
	var frustum := cam.get_frustum()
	for g: GeometryInstance3D in works.find_children("*", "GeometryInstance3D", true, false):
		var shape: Mesh = g.mesh if g is MeshInstance3D else g.multimesh.mesh if g is MultiMeshInstance3D and g.multimesh else null
		if shape == null: continue
		var box: AABB = g.global_transform * g.get_aabb()
		if not g.visibility_parent.is_empty() and _far_enough(g.get_node(g.visibility_parent)): continue
		if g.visibility_range_begin > 0 and not _far_enough(g): continue
		if g.visibility_range_end > 0 and box.get_center().distance_to(cam.position) > g.visibility_range_end: continue
		if frustum.any(func(p: Plane) -> bool: return p.is_point_over(box.get_support(-p.normal))): continue
		var away := cam.position.distance_to(cam.position.clamp(box.position, box.end))
		var tris := 0
		if shape is ArrayMesh:
			for s: Dictionary in shape.get("_surfaces"):
				var here := int(s.index_count) / 3
				var lods: Array = s.get("lods", [])
				for i in range(0, lods.size(), 2):
					if lods[i] * g.global_transform.basis.get_scale().x < away * pixel: here = lods[i + 1].size() / (6 if s.vertex_count <= 65536 else 12)
				tris += here
		else: tris = shape.get_faces().size() / 3
		if g is MultiMeshInstance3D: tris *= g.multimesh.instance_count
		draws += 1
		total += tris
		var id := shape.resource_path.get_file().get_basename()
		each[id] = each.get(id, 0) + tris
	var ids := each.keys()
	ids.sort_custom(func(a: String, b: String) -> bool: return each[a] > each[b])
	return [draws, total, " ".join(ids.slice(0, 5).map(func(id: String) -> String: return "%s %d" % [id, each[id]]))]


func _far_enough(g: GeometryInstance3D) -> bool:
	return (g.global_transform * g.get_aabb()).get_center().distance_to(cam.position) >= g.visibility_range_begin


func _spot(p: Array, o: Vector3, from_place: bool) -> Vector3:
	var x := o.x + float(p[0])
	var z := o.z + float(p[2])
	return Vector3(x, (o.y if from_place else Game.height_at(x, z)) + float(p[1]), z)


func _build(v: Dictionary) -> void:
	if v.has("job"):
		_story(v)
		return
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
	EstateSteps.open_ground([])
	_cost(key)


## What it costs, on its own.
func _cost(key: String) -> void:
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


## Every job before this one done, this one at the given step.
func _story(v: Dictionary) -> void:
	var job := str(v.job)
	var over := job.begins_with("after:")
	job = job.trim_prefix("after:")
	var key := str([job, over, v.get("stage", 0), v.get("count", 0), v.get("sites")])
	if key == built: return
	built = key
	for c in works.get_children(): c.free()
	var e := {"done": {}, "stage": 0, "count": 0, "polluted": false}
	for q: Dictionary in Data.quests:
		if q.id == job and not over: break
		e.done[q.id] = true
		if q.id == "river": e.polluted = true
		if q.id == "flow": e.polluted = false
		if q.id == job: break
	if not over:
		e.stage = int(v.get("stage", 0))
		e.count = int(v.get("count", 0))
	var active := "" if over else job
	var bare := []
	var holes := []
	for id: String in v.get("sites", EstateSteps.JOBS.keys()):
		if not EstateSteps.JOBS.has(id): continue
		var at := world.place_position(id)
		var state := EstateSteps.state_of(id, e, active)
		bare.append_array(EstateSteps.bare(id, state, e, at))
		holes.append_array(EstateSteps.holes(id, e, active, at))
		EstateSteps.site(id, state, _root(id), e, active)
	for k: String in Game.Estate.COST:
		if v.has("sites") and not v.sites.has(k): continue
		var stage: int = Game.Estate.plan(k).size() if e.done.has(k) else (int(e.stage) if active == k else 0)
		var reps := int(e.count) if active == k else 0
		var root := _root(str(Data.quests[Data.quest_index(k)].at))
		match k:
			"ondol": EstateWorks.heating(root, stage, reps)
			"avenue": EstateWorks.road(root, stage)
			"shield": EstateWorks.tunnel(root, stage)
	EstateSteps.open_ground(holes)
	var lying := Node3D.new()
	works.add_child(lying)
	for left: Array in EstateTraces.now(e, active): EstateTraces.lay(lying, left[0], left[1], left[2])
	grass.set_clear_rects(bare, "works")
	_cost(key)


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
