extends Node
# Plays the opening quests like a new player: walks with real input along nav
# paths, reads dialogue, uses only the key the HUD names, and logs what the HUD
# says at each step. Screenshots go to the folder given as the first user arg.
#   xvfb-run godot --path . --rendering-driver opengl3 res://tools/play_first.tscn -- /tmp/pf
var out := "/tmp/pf"
var G; var main; var p
var shots := 0
var last_hud := ""
var quests_to_play := 4

func pf(n := 1) -> void:
	for i in n: await get_tree().physics_frame
func secs(s: float) -> void:
	await pf(maxi(1, int(s * 60.0)))
func shot(tag: String) -> void:
	if DisplayServer.get_name() == "headless": return
	await get_tree().process_frame
	shots += 1
	var path := "%s/%02d_%s.png" % [out, shots, tag]
	get_viewport().get_texture().get_image().save_png(path)
	print("SHOT ", path)
func hud_text() -> String:
	return str(main.hud._quest_objective.text).replace("\n", " | ")
func log_hud() -> void:
	var t := hud_text()
	if t != last_hud:
		last_hud = t
		print("HUD ", t)
func _axis(a: String, b: String, v: float) -> void:
	if v > 0.05: Input.action_press(a, clampf(v, 0, 1)); Input.action_release(b)
	elif v < -0.05: Input.action_press(b, clampf(-v, 0, 1)); Input.action_release(a)
	else: Input.action_release(a); Input.action_release(b)
func steer(dir: Vector3) -> void:
	dir.y = 0
	if dir.length() < .01: release(); return
	dir = dir.normalized()
	var f: Vector3 = main.rig.forward_flat(); var r: Vector3 = main.rig.right_flat()
	var fw := dir.dot(f); var rt := dir.dot(r); var m := maxf(absf(fw), absf(rt))
	_axis("move_forward", "move_back", fw / m); _axis("move_right", "move_left", rt / m)
func release() -> void:
	for a in ["move_forward", "move_back", "move_left", "move_right"]: Input.action_release(a)
func flat(a: Vector3, b: Vector3) -> float:
	return Vector2(a.x - b.x, a.z - b.z).length()
func tap(action: String) -> void:
	Input.action_press(action); await pf(4); Input.action_release(action); await pf(4)
func dialogue() -> void:
	var guard := 0
	while (main.dialogue.is_open() or main.subtitles.is_busy()) and guard < 300:
		guard += 1; release()
		if main.dialogue.is_open():
			var btns = main.dialogue.find_children("*", "Button", true, false).filter(func(b): return b.is_visible_in_tree())
			if btns.size() > 0: btns[0].emit_signal("pressed"); await pf(10); continue
			await secs(0.6); await tap("advance")
		else:
			await secs(0.6); await tap("next_banter")

func walk_to(goal_fn: Callable, arrive: float, cap := 90.0) -> bool:
	var t := 0.0; var path := PackedVector3Array(); var idx := 0; var repath := 0.0
	var check: Vector3 = p.global_position; var ct := 0.0; var still := 0
	while t < cap:
		if main.dialogue.is_open(): await dialogue(); continue
		var goal: Vector3 = goal_fn.call()
		if goal == Vector3.INF: release(); return false
		var pos: Vector3 = p.global_position
		if flat(pos, goal) <= arrive: release(); return true
		repath -= 1.0 / 60
		if repath <= 0:
			repath = 2.0; path = main.nav.find_path(pos, goal); idx = 0
		while idx < path.size() and flat(pos, path[idx]) < 1.2: idx += 1
		steer((path[idx] if idx < path.size() else goal) - pos)
		ct += 1.0 / 60
		if ct >= 1.0:
			ct = 0
			if flat(pos, check) < .4:
				still += 1
				if still == 4: print("STUCK at ", Vector3i(pos), " goal ", Vector3i(goal), " dist ", flat(pos, goal)); await shot("stuck")
			else: still = 0
			check = pos
		log_hud()
		await pf(); t += 1.0 / 60
	release(); print("WALK TIMEOUT dist ", flat(p.global_position, goal_fn.call()))
	return false

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var args := OS.get_cmdline_user_args()
	if args.size() > 0: out = args[0]
	if args.size() > 1: quests_to_play = int(args[1])
	DirAccess.make_dir_recursive_absolute(out)
	G = get_tree().root.get_node("Game")
	G.use_test_save_root("play_first")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await pf(40)
	main.menus._start(true)
	await pf(60)
	p = main.player
	await shot("start")
	var played := 0
	var t0 := Time.get_ticks_msec()
	while played < quests_to_play and Time.get_ticks_msec() - t0 < 600000:
		await dialogue()
		var q: Dictionary = main.story.current()
		if q.is_empty(): break
		print("QUEST ", q.index, " ", q.id, " ", q.type, " : ", q.get("objective", ""))
		log_hud()
		var id := str(q.id)
		var tries := 0
		while main.story.current().get("id") == id and tries < 40:
			tries += 1
			await dialogue()
			if main.story.current().get("id") != id: break
			log_hud()
			if q.type == "project":
				var step: Array = main.story.project_step()
				if step.is_empty(): await pf(30); continue
				var ok := await walk_to(func(): return main.story.work_point(), 1.6)
				log_hud()
				await secs(0.5)
				if Sim.world.flags.estate.remaining > 0:
					await shot(id + "_wait"); await secs(4.0); log_hud(); continue
				var before := int(Sim.world.flags.estate.stage)
				await shot("%s_stage%d" % [id, before])
				print("ACT ", step[0], " for '", step[1], "' arrived=", ok, " dist=", p.global_position.distance_to(main.story.work_point()), " can_work=", main.story.can_work(step[0]))
				if step[0] == "attack":
					main.rig.pitch = -0.6
					await tap("attack"); await secs(1.2)
				else:
					await tap(step[0])
				await secs(1.0)
				log_hud()
				print("  stage ", before, " -> ", Sim.world.flags.estate.stage, " remaining ", Sim.world.flags.estate.remaining)
				await shot("%s_after%d" % [id, before])
			else:
				var mk: Vector3 = main.story.marker()
				if mk == Vector3.INF: await pf(30); continue
				await walk_to(func(): return main.story.marker(), 2.0 if q.type != "reach" else 1.5)
				if q.type == "talk": await tap("interact")
				await secs(1.0)
		played += 1
	await shot("end")
	print("DONE quest=", main.story.current().get("id"))
	get_tree().quit()
