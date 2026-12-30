extends Node
## Stills of the world alone (no player, no HUD), from a walking person's eye.
##   xvfb-run -a godot --path godot --rendering-driver opengl3 res://tools/realism/shot_world.tscn --resolution 1280x720 -- <outdir> <views.json|preset> [only,only]
## A view is {"name","eye":[x,y,z],"at":[x,y,z],"fov":70,"hour":10,"rain":0,"hide":["Mine"]}. y is metres above the ground.
const PRESET := {
	"street": {"eye": [-48, 1.65, 80], "at": [-48.6, 2.4, 40]},
	"street_side": {"eye": [-50.5, 1.65, 52], "at": [-40, 2.6, 36]},
	"shopfront": {"eye": [-45.5, 1.65, 41], "at": [-38, 2.0, 35]},
	"square": {"eye": [-37, 1.65, 29], "at": [-50, 2.8, 8]},
	"manor": {"eye": [14, 1.65, -62], "at": [22, 4.5, -90]},
	"pub_in": {"eye": [-44, 1.65, 8.6], "at": [-51, 1.6, -4]},
	"manor_in": {"eye": [25.5, 1.65, -87], "at": [20, 1.8, -104]},
	"home_in": {"eye": [-60, 1.6, 36], "at": [-66, 1.2, 34]},
	"river": {"eye": [-150, 1.65, 62], "at": [-200, -1, 56]},
	"wood": {"eye": [40, 1.65, 160], "at": [60, 3, 190]},
	"road": {"eye": [-50, 1.65, 118], "at": [-48, 5, 88]},
	"roofs": {"eye": [-20, 26, 70], "at": [-50, 2, 20]},
}
var world: World
var cam := Camera3D.new()

func f(n: int) -> void:
	for i in n: await get_tree().process_frame

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var out: String = args[0]
	var views := {}
	if args.size() > 1 and args[1].ends_with(".json"):
		for v in JSON.parse_string(FileAccess.get_file_as_string(args[1])): views[v.name] = v
	else:
		for k in PRESET: views[k] = PRESET[k]
	var only: PackedStringArray = args[2].split(",") if args.size() > 2 else PackedStringArray()
	var hour := float(args[3]) if args.size() > 3 else 10.0
	var rain := float(args[4]) if args.size() > 4 else 0.0
	Game.use_test_save_root("shot_world")
	var t0 := Time.get_ticks_msec()
	world = World.new()
	world.name = "World"
	add_child(world)
	var grass := Grass.new()
	grass.name = "Grass"
	world.add_child(grass)
	world.add_child(preload("res://scripts/world/frontera.gd").new())
	grass.setup(world, Grass.count_for(700.0))
	for k in views:
		if str(k).begins_with("bed"):
			world.add_child(load("res://scripts/story/novel_bedroom.gd").new())
			break
	var nav := Nav.new()
	add_child(nav)
	Game.state.time = hour
	var dn := DayNight.new()
	dn.paused = true
	add_child(dn)
	add_child(cam)
	cam.current = true
	cam.far = 900
	var weather: Node = load("res://scripts/view/weather_view.gd").new() if ResourceLoader.exists("res://scripts/view/weather_view.gd") else null
	if weather != null and weather.has_method("show_rain"):
		weather.set_process(false)
		add_child(weather)
	else: weather = null
	print("BUILT ms ", Time.get_ticks_msec() - t0)
	for k in views:
		if only.size() and only[0] != "" and not only.has(k): continue
		var v: Dictionary = views[k]
		for node in world.find_children("*", "SiteDressing", true, false): node.visible = not v.get("hide", []).has(str(node.name))
		var e: Array = v.eye
		var a: Array = v.at
		var eye := Vector3(e[0], Game.height_at(e[0], e[2]) + e[1], e[2])
		var at := Vector3(a[0], Game.height_at(a[0], a[2]) + a[1], a[2])
		cam.fov = float(v.get("fov", 65))
		cam.look_at_from_position(eye, at)
		var h := float(v.get("hour", hour))
		var r := float(v.get("rain", rain))
		Game.state.time = h
		if dn.has_method("debug_set"): dn.debug_set(h, r)
		if dn.has_method("_look_up"):
			await get_tree().physics_frame
			await get_tree().process_frame
			dn._look = 0.0
			dn._look_up(3.0)
			dn._look_up(3.0)
		else: dn._ready()
		t0 = Time.get_ticks_msec()
		for i in 5:
			if weather != null: weather.show_rain(r > 0, 5.0 if i == 0 else .07)
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		if "pace" in args:                    # what a frame costs here: for comparing one shader with another
			var many := 14
			var t1 := Time.get_ticks_usec()
			for i in many: await RenderingServer.frame_post_draw
			print("PACE %s %.0f ms a frame" % [k, (Time.get_ticks_usec() - t1) / 1000.0 / many])
		var name_ := "%s/%s_%s%s.png" % [out, k, str(h).replace(".", "_"), "_rain" if r > 0 else ""]
		get_viewport().get_texture().get_image().save_png(name_)
		print("SHOT %s  %d ms  draws %d  prims %d" % [name_, Time.get_ticks_msec() - t0, RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME)])
	get_tree().quit()
