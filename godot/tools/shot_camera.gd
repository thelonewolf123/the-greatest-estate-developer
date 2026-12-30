extends Node
## The camera in conversations, in both views: a small room (Lloyd's bedroom), the tavern, the
## mansion steps, and a client in the crowded market. For each, a still and whether the speaker's
## face is in frame with nothing between it and the lens.
##   godot --rendering-driver opengl3 res://tools/shot_camera.tscn --resolution 1280x720 -- <outdir>
var main; var out := "/tmp"
func f(n: int) -> void:
	for i in n: await get_tree().process_frame
func line_text() -> String:
	return str(main.dialogue._body.get_parsed_text()) if main.dialogue.is_open() else ""
func adv() -> void:
	Input.action_press("advance"); await f(2); Input.action_release("advance"); await f(4)
func npc(id: String) -> Node3D:
	for n in get_tree().get_nodes_in_group("npcs"):
		if n.npc_id == id: return n
	return null
func clear_prologue() -> void:
	for c in main.get_children():
		if c is PrologueSet: c._show(false)
## Advance until someone standing in the world is speaking, then judge the frame.
func judge(name: String, guard := 60) -> void:
	for i in guard:
		if not main.dialogue.is_open(): await f(10); continue
		var who: Node3D = null
		var sp := str(main.dialogue.current_speaker() if main.dialogue.has_method("current_speaker") else "")
		for n in get_tree().get_nodes_in_group("npcs"):
			if n.visible and n.display_name != "" and line_text().begins_with(n.display_name): who = n
		if who == null:
			for n in get_tree().get_nodes_in_group("npcs"):
				if n.visible and n.display_name == sp: who = n
		if who != null: break
		await adv()
	get_tree().root.disable_3d = false
	await f(70)
	var cam := get_viewport().get_camera_3d()
	var report := []
	for n in get_tree().get_nodes_in_group("npcs"):
		if not n.visible or n.global_position.distance_to(main.player.global_position) > 6.0: continue
		var head: Vector3 = n.global_position + Vector3.UP * (n.model_height * 0.93)
		var on := not cam.is_position_behind(head) and Rect2(Vector2(40, 40), get_viewport().get_visible_rect().size - Vector2(80, 80)).has_point(cam.unproject_position(head))
		var q := PhysicsRayQueryParameters3D.create(cam.global_position, head)
		q.exclude = [n.get_rid()]
		q.collision_mask = 1 | 16
		var hit := get_viewport().world_3d.direct_space_state.intersect_ray(q)
		var block := ""
		if not hit.is_empty() and hit.position.distance_to(head) > 0.35: block = str(hit.collider.name)
		report.append("%s %s%s" % [n.display_name, "in frame" if on else "OUT OF FRAME", (", blocked by " + block) if block != "" else ""])
	print("CAM %-22s %s | %s" % [name, "first" if main.rig.first_person else "third", "; ".join(report)])
	get_viewport().get_texture().get_image().save_png("%s/cam-%s-%s.png" % [out, name, "first" if main.rig.first_person else "third"])
	while main.dialogue.is_open(): await adv()
func _ready() -> void:
	out = OS.get_cmdline_user_args()[0]
	get_tree().root.get_node("Game").use_test_save_root("shot_camera")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(30)
	Game.mode = "novel"
	main.menus._start(true)
	await f(20)
	for view in [true, false]:
		main.rig.first_person = view
		# Lloyd's bedroom, Javier at the bedside.
		get_tree().root.disable_3d = true
		main.story.debug_jump("road")
		await judge("bedroom")
		# Outside the mansion: the baroness.
		get_tree().root.disable_3d = true
		main.story.debug_jump("hall")
		await f(10)
		var mother := npc("baroness")
		main.player.teleport(mother.global_position + Vector3(0, .6, 2.2))
		await judge("mansion-steps")
		# The tavern: Javier and the publican.
		get_tree().root.disable_3d = true
		main.story.debug_jump("contract")
		await f(10)
		clear_prologue()
		main.player.teleport(main.story.staged_point() + Vector3(0, .6, 1.5))
		await judge("tavern")
		# The market, crowded: Goodwife Marta asks for her firewood.
		get_tree().root.disable_3d = true
		main.story.debug_jump("warrant")
		await f(10)
		clear_prologue()
		while main.dialogue.is_open(): await adv()
		Game.state.erase("ledger")
		var marta := npc("marta")
		main.player.teleport(marta.global_position + Vector3(1.2, .6, 1.2))
		await f(10)
		marta.talked.emit(marta)
		await f(6)
		await judge("market-client")
	get_tree().quit()
