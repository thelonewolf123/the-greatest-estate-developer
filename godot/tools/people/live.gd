extends Node3D
## The real game, running, seen from a camera of its own.
##   xvfb-run -a godot --path godot --fixed-fps 30 --rendering-driver opengl3 res://tools/people/live.tscn --resolution 1280x720 -- <outdir> <views.json> [names]
## A view: {"name","mode":"novel"|"open","quest":"","hour":10,"lloyd":[x,y,z],"eye":[..],"at":[..],"fov":50,"wait":120,"track":"cart","settle":30,"shots":1,"every":60,"rain":0}. Heights are metres above the ground.
var cam := Camera3D.new()

func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var views: Array = JSON.parse_string(FileAccess.get_file_as_string(args[1]))
	var only := args[2].split(",") if args.size() > 2 else PackedStringArray()
	Game.use_test_save_root("live_%d" % OS.get_process_id())
	var main: Node = null
	var mode := ""
	for v: Dictionary in views:
		if only.size() and not str(v.name) in only: continue
		RenderingServer.render_loop_enabled = false
		if str(v.get("mode", "novel")) != mode:
			if main: main.queue_free()
			for i in 5: await get_tree().process_frame
			mode = str(v.get("mode", "novel"))
			main = load("res://scenes/main.tscn").instantiate()
			get_parent().add_child.call_deferred(main)
			for i in 20: await get_tree().physics_frame
			Game.mode = mode
			main.menus._start(true)
			for i in 40: await get_tree().physics_frame
		if v.has("quest") and mode == "novel": Game.story.debug_jump(str(v.quest))
		if v.has("quest") and mode == "open": Game.story.go(str(v.quest))
		Sim.world.clock.set_hour(float(v.get("hour", 10)))
		Game.state.time = float(v.get("hour", 10))
		var folk := get_tree().get_first_node_in_group("open_folk")
		if folk: folk.refresh()
		var l: Array = v.get("lloyd", v.at)
		main.player.teleport(Vector3(l[0], Game.height_at(l[0], l[2]) + l[1] + .1, l[2]))
		for i in int(v.get("wait", 120)): await get_tree().physics_frame
		if not cam.get_parent(): add_child(cam)
		cam.current = true
		cam.far = 900
		cam.fov = float(v.get("fov", 50))
		var e: Array = v.eye
		var a: Array = v.at
		cam.look_at_from_position(Vector3(e[0], Game.height_at(e[0], e[2]) + e[1], e[2]), Vector3(a[0], Game.height_at(a[0], a[2]) + a[1], a[2]))
		if v.has("track"):                         # "cart", "dog", "hen": eye and at are measured from it
			var c := Crowd.here
			var it: Node3D = {"cart": c.cart.donkey, "dog": c.strays.dog, "hen": c.strays.hens[0][0] if c.strays.hens.size() else null, "up": Crowd.here.members.filter(func(m): return m.tie and m.kind == "child")[0].root if v.track == "up" else null, "seat": c.seats[int(v.get("n", 0))] if c.seats.size() else null}[v.track]
			var t := Transform3D(Basis(Vector3.UP, it.global_rotation.y), it.global_position)
			cam.look_at_from_position(t * Vector3(e[0], e[1], e[2]), t * Vector3(a[0], a[1], a[2]))
			print("TRACK ", v.track, " ", it.global_position, " out ", c.cart.out, " seats ", c.seats.size())
		if v.has("play"):                          # through the game's own camera: [yaw, pitch] in degrees
			main.rig.first_person = bool(v.get("eyes", true))
			main.rig.camera.current = true
			main.player.camera_rig.yaw = deg_to_rad(v.play[0])
			main.player.camera_rig.pitch = deg_to_rad(v.play[1])
		cam.reset_physics_interpolation()
		if v.get("hud", false): await _as_player(main, v.has("talk"))
		else:
			for layer in main.find_children("*", "CanvasLayer", true, false): layer.visible = false
		main.player.visible = v.has("lloyd")
		if v.get("open", "") == "journal": main.menus.open_journal()
		if v.get("open", "") == "pause": main.menus.open_pause()
		if v.get("open", "") == "settings":
			main.menus.open_pause()
			main.menus._on_settings_from_pause()
		if v.get("open", "") == "board":
			var site: Dictionary = Sim.world.flags.estate
			site.stage = EstateLife.START.get(str(v.board), 2)
			print("BOARD ", (get_tree().get_first_node_in_group("site_board") as SiteBoard).offer(str(v.board), site))
		for act: String in v.get("press", []):     # keys the player would press, by action name
			for down in [true, false]:
				var ev := InputEventAction.new()
				ev.action = act
				ev.pressed = down
				Input.parse_input_event(ev)
				for i in 6: await get_tree().process_frame
		if v.has("say") and Crowd.here:                 # somebody behind the nearest name says a line
			var near := Crowd.here.members.filter(func(m: Crowd.Member) -> bool: return m.out and absf((main.rig.camera.global_transform.affine_inverse() * m.root.global_position).x) < -.25 * (main.rig.camera.global_transform.affine_inverse() * m.root.global_position).z)
			near.sort_custom(func(a: Crowd.Member, b: Crowd.Member) -> bool: return a.root.global_position.distance_to(main.player.global_position) < b.root.global_position.distance_to(main.player.global_position))
			Crowd.here._say(near[int(v.get("sayer", 0))], str(v.say))
			Crowd.here._bubble_left = 60.0
		for size: Array in v.get("windows", []):   # the same moment in windows of other shapes
			get_window().size = Vector2i(size[0], size[1])
			for i in 30: await get_tree().physics_frame
			get_tree().root.disable_3d = false
			RenderingServer.render_loop_enabled = true
			for i in 4: await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/%s_%dx%d.png" % [args[0], v.name, size[0], size[1]])
			print("SHOT ", v.name, " ", size, " fov ", main.rig.camera.fov, "")
			RenderingServer.render_loop_enabled = false
		if v.has("windows"): continue
		for n in int(v.get("shots", 1)):
			for i in (int(v.get("every", 60)) if n else int(v.get("settle", 30))): await get_tree().physics_frame
			get_tree().root.disable_3d = false
			RenderingServer.render_loop_enabled = true
			for i in 4: await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/%s%s.png" % [args[0], v.name, "_%d" % n if int(v.get("shots", 1)) > 1 else ""])
			print("SHOT ", v.name, " ", n, " draws ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), " prims ", RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME), " process ", Performance.get_monitor(Performance.TIME_PROCESS) * 1000)
			RenderingServer.render_loop_enabled = false
		cam.current = false
		if Crowd.here:
			var by := {}
			for m in Crowd.here.members:
				if m.out and m.quarter in ["market", ""]: by[m.role] = by.get(m.role, []) + [m.clip]
			print("CROWD ", v.name, " level ", Crowd.here.level, " ", by)
	get_tree().quit()


## As the player has the screen: talk through what is being said, then leave everything as it is.
func _as_player(main: Node, talking: bool) -> void:
	for i in 500:
		if talking: break
		if not main.dialogue.is_open():
			for k in 6: await get_tree().process_frame
			if not main.dialogue.is_open(): break
		Input.action_press("advance")
		for k in 2: await get_tree().process_frame
		Input.action_release("advance")
		for k in 3: await get_tree().process_frame
	for c in main.get_children():
		if c is PrologueSet: c._show(false)
	get_tree().paused = false
	print("PLAYER locked ", main.player.input_locked, " quest ", Game.story.current().get("id", ""))
