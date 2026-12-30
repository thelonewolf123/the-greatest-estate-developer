extends Node
## A still of the moment the player gets control in each named chapter, with where the camera,
## Lloyd and the goal are. 3D drawing is off while the dialogue is clicked through, to save time.
##   godot --rendering-driver opengl3 res://tools/shot_free.tscn --resolution 960x540 -- <outdir> id id ...
var out := "/tmp"; var main
func f(n: int) -> void:
	for i in n: await get_tree().process_frame
func drive(guard := 600) -> void:
	for i in guard:
		if main.subtitles.is_busy():
			Input.action_press("next_banter"); await f(2); Input.action_release("next_banter")
		if not main.dialogue.is_open():
			await f(4)
			if not main.dialogue.is_open() and not main.subtitles.is_busy(): return
			continue
		var btns = main.dialogue.find_children("*", "Button", true, false).filter(func(b): return b.is_visible_in_tree())
		if btns.size() > 0: btns[0].emit_signal("pressed"); await f(8); continue
		Input.action_press("advance"); await f(2); Input.action_release("advance"); await f(4)
func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	out = args[0]
	get_tree().root.get_node("Game").use_test_save_root("shot_free")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(30)
	Game.mode = "novel"
	main.menus._start(true)
	await f(20)
	for id in args.slice(1):
		main.story.debug_jump(id)
		get_tree().root.disable_3d = true
		await f(10)
		await drive()
		var anchor = main.story.staged_anchor()
		if anchor: print("FREE %s scene waits beside %s" % [id, anchor.name])
		get_tree().root.disable_3d = false
		await f(200)
		var cam := get_viewport().get_camera_3d()
		var p: Vector3 = main.player.global_position
		var m: Vector3 = main.story.marker()
		var on := cam.unproject_position(p + Vector3.UP)
		var vis := not cam.is_position_behind(p) and Rect2(Vector2.ZERO, get_viewport().get_visible_rect().size).has_point(on)
		var q: Dictionary = main.story.current()
		print("FREE %-10s cam %s lloyd %s (on screen %s) goal %s %.1f m | %s / %s" % [id, cam.global_position.snapped(Vector3.ONE * .1), p.snapped(Vector3.ONE * .1), vis, m.snapped(Vector3.ONE * .1), p.distance_to(m), main.hud._quest_objective.text, main.hud._quest_progress.text])
		get_viewport().get_texture().get_image().save_png("%s/free-%s.png" % [out, id])
	get_tree().quit()
