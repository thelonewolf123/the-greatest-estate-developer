extends Node
# Renders the Ondol job stage by stage from the player's eyes and from behind.
#   xvfb-run godot --path . --rendering-driver opengl3 res://tools/shot_ondol.tscn -- <outdir>
var out := "/tmp/ondol"; var main; var G
func f(n: int) -> void:
	for i in n: await get_tree().process_frame
func shot(name: String) -> void:
	await f(3)
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out, name])
	print("SHOT ", name, " hud=", str(main.hud._quest_objective.text).replace("\n"," | "))
func skip() -> void:
	var guard := 0
	while (main.dialogue.is_open() or main.subtitles.is_busy()) and guard < 60:
		var btns = main.dialogue.find_children("*", "Button", true, false).filter(func(b): return b.is_visible_in_tree())
		if btns.size() > 0: btns[0].emit_signal("pressed"); await f(6); continue
		Input.action_press("advance"); Input.action_press("next_banter"); await f(2)
		Input.action_release("advance"); Input.action_release("next_banter"); await f(4); guard += 1
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var args := OS.get_cmdline_user_args()
	if args.size() > 0: out = args[0]
	DirAccess.make_dir_recursive_absolute(out)
	G = get_tree().root.get_node("Game")
	G.use_test_save_root("shot_ondol")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(6)
	if "--fast" in OS.get_cmdline_user_args():
		main.menus._on_shadows(false)
		Engine.max_fps = 0
	main.menus._start(true)
	await f(6)
	await skip()
	main.story.debug_jump("ondol")
	await f(6); await skip(); await f(4); await skip()
	var e: Dictionary = Sim.world.flags.estate
	var want := {"0/0": true, "1/1": true, "2/0": true, "3/2": true, "4/0": true}
	var guard := 0
	while main.story.current().get("id") == "ondol" and guard < 40:
		guard += 1
		var key := "%d/%d" % [int(e.stage), int(e.count)]
		var wp: Vector3 = main.story.work_point()
		if want.has(key):
			main.player.teleport(wp + Vector3(0, .3, 2.0))
			main.rig.first_person = true
			main.rig.yaw = 0.0; main.rig.pitch = -0.55
			await f(8)
			await shot("stage%s_eyes" % key.replace("/", "_"))
			if "--third" in OS.get_cmdline_user_args():
				main.rig.first_person = false
				main.rig.pitch = -0.5
				await f(8)
				await shot("stage%s_third" % key.replace("/", "_"))
				main.rig.first_person = true
		main.player.teleport(wp + Vector3(0, .3, .5))
		await f(4)
		var step: Array = main.story.project_step()
		if step.is_empty(): break
		if step[0] == "attack":
			main.rig.pitch = -0.6
		Input.action_press(step[0])
		for i in 3: await get_tree().physics_frame
		Input.action_release(step[0])
		var g := 0
		while main.player.swing_length > 0 and g < 60: await f(1); g += 1
		await f(3)
		await skip()
		g = 0
		while e.remaining > 0 and g < 200: await get_tree().physics_frame; g += 1
		print("stage now ", e.stage, " count ", e.count)
	await f(6)
	await shot("done_eyes")
	await skip()
	# A little cottage beside the pub, built with the estate builder.
	G.set_flag("ondol")
	var b: Builder = Builder.get_instance()
	for k in b.stock(): b.stock()[k] = 999
	var pub: Vector3 = main.world.place_position("pub")
	var o := Vector3i(int(pub.x) - 14, int(floor(main.world.height_at(pub.x - 12, pub.z + 14))), int(pub.z) + 12)
	for y in 4:
		for x in 7:
			for z in 6:
				var edge := x == 0 or x == 6 or z == 0 or z == 5
				if not edge: continue
				var corner := (x == 0 or x == 6) and (z == 0 or z == 5)
				var t := 1 if corner else (4 if y > 0 else 2)
				if z == 5 and x == 3 and y < 2: continue      # door
				if y == 1 and (x == 1 or x == 5) and (z == 0 or z == 5): t = 6
				if y == 1 and x == 3 and z == 0: t = 6
				b.place_at(o + Vector3i(x, y, z), t)
	for y in 4:
		for x in range(-1, 8):
			for z in range(y - 1, 7 - y):
				if z < 0 - 1 or z > 6: continue
				b.place_at(o + Vector3i(x, 4 + y, z), 5)
	b.place_at(o + Vector3i(3, 2, 6), 7)
	b.place_at(o + Vector3i(2, 0, 7), 0); b.place_at(o + Vector3i(3, 0, 7), 0); b.place_at(o + Vector3i(4, 0, 7), 0)
	main.player.teleport(Vector3(o) + Vector3(3.5, 1.5, 14))
	main.rig.first_person = true
	main.rig.yaw = 0.0; main.rig.pitch = -0.08
	await f(6)
	b.toggle()
	await f(6)
	await shot("cottage_build_mode")
	b.toggle()
	main.rig.first_person = false
	main.rig.yaw = 0.5; main.rig.pitch = -0.3
	await f(8)
	await shot("cottage_third")
	get_tree().quit()
