extends Node
## Every activity of the played chapters, really played: a bot presses the keys and runs after people.
##   godot --headless --fixed-fps 60 --path godot res://tools/test_play.tscn [-- quest ...]
## With a window and shot=<dir> it also takes a picture of each, a second and a half in.
const LIMIT := 110.0          ## seconds of play an activity may take the bot
var main
var pictures := ""
var good := 0
func _ready() -> void:
	for a in OS.get_cmdline_user_args(): if a.begins_with("shot="): pictures = a.trim_prefix("shot=")
	Game.use_test_save_root("test_play_%d" % OS.get_process_id())
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	for i in 30: await get_tree().process_frame
	Game.mode = "novel"
	main.menus._start(true)
	for i in 40:                                     # let the prologue go by
		await get_tree().process_frame
		if main.dialogue.is_open(): main.dialogue._close()
	main.story._staged = {}
	main.story.set_process(false)
	if pictures != "":
		for node: Node in get_tree().root.find_children("*", "", true, false):       # the prologue's black, cut short
			if node.get_script() != null and str(node.get_script().resource_path).ends_with("prologue_set.gd"): node.queue_free()
	StoryPlay.skip = false
	var only := Array(OS.get_cmdline_user_args()).filter(func(a: String) -> bool: return not a.begins_with("shot="))
	var novel: Dictionary = JSON.parse_string(FileAccess.get_file_as_string("res://data/story/novel.json"))
	var n := 0
	for c: Dictionary in novel.chapters:
		for q: Dictionary in c.quests:
			if not only.is_empty() and q.id not in only: continue
			var at: Vector3 = main.world.place_position(q.at)
			for part in ["intro", "outro"]:
				for line: Dictionary in q.get(part, []):
					if line.has("do"): n += 1; await play("%s %s" % [q.id, part], line.do, at)
			for list: Array in q.get("react", {}).values():
				for line: Dictionary in list:
					if line.has("do"): n += 1; await play("%s react" % q.id, line.do, at)
			for key: String in q.get("play", {}):
				var step: Array = q.plan[int(key)] if q.has("plan") and int(key) < q.plan.size() else []
				var off: Variant = step[2] if step.size() > 2 else 0
				if off is Array and not off.is_empty() and off[0] is Array: off = off[0]
				var spot := at + (Vector3(float(off[0]), 0, float(off[1])) if off is Array else Vector3(0, 0, float(off)))
				n += 1
				await play("%s step %s" % [q.id, key], q.play[key], spot)
	print("test_play: ", n, " activities, failures: ", n - good)
	get_tree().quit(0 if n > 0 and good == n else 1)
func play(name: String, spec: Dictionary, at: Vector3) -> void:
	var you: Player = main.player
	if main.dialogue.is_open(): main.dialogue._close()
	you.teleport(at + Vector3(0, .4, 0))
	for i in 10: await get_tree().physics_frame
	at.y = you.global_position.y
	var won := [false]
	StoryPlay.run(spec, at, func() -> void: won[0] = true)
	var me := StoryPlay.me
	var t := 0.0
	var tick := 0
	var turn := 0.0
	var turn_for := 0
	var side := 1.0
	while not won[0] and t < LIMIT:
		tick += 1
		t += 1.0 / 60.0
		var press := false
		match str(spec.kind):
			"mash": press = tick % 12 < 5                      # five a second
			"hold": press = me.needle < (float(spec.get("low", .5)) + float(spec.get("high", .8))) * .5
			"timing": press = absf(me.needle - .5) < .09
			_:
				var goal := you.global_position
				if spec.kind == "catch":
					for p in me._people:
						if p.free: goal = p.m.global_position; break
				elif spec.kind == "laps" and me._flag != null: goal = me._flag.global_position
				elif spec.kind == "tail" and not me._people.is_empty():
					var m: Vector3 = me._people[0].m.global_position
					goal = m + (you.global_position - m).normalized() * 5.0
				var way := goal - you.global_position
				way.y = 0
				# A steady jog, straight there, through the same walls the player would meet.
				var step := way.limit_length(5.6 / 60.0)
				turn_for -= 1
				if turn_for <= 0: turn = 0.0
				var chest := you.global_position + Vector3.UP
				for k in 9:                                  # along a wall, and on along it for a while
					var w := way.normalized().rotated(Vector3.UP, turn)
					if you.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(chest, chest + w * .8, 1, [you.get_rid()])).is_empty(): break
					if turn == 0.0: side = -side
					turn += side * .5
					turn_for = 45
				you.global_position += step.rotated(Vector3.UP, turn)
		if pictures != "" and str(spec.kind) in ["catch", "tail", "laps"] and not me._people.is_empty():
			you.face_towards(me._flag.global_position if me._flag != null else me._people.filter(func(p): return p.free).front().m.global_position if me._people.any(func(p): return p.free) else at)
		if pictures != "" and tick == 90:
			RenderingServer.force_draw(false)
			get_viewport().get_texture().get_image().save_png("%s/%s.png" % [pictures, name.replace(" ", "-").replace("/", "_")])
		if press: Input.action_press("advance")
		else: Input.action_release("advance")
		await get_tree().process_frame
	Input.action_release("advance")
	var ok: bool = won[0] and not me.active and not you.input_locked
	if ok: good += 1
	else:
		print("  you ", you.global_position, " middle ", at, " flag ", me._flag.global_position if me._flag != null else null, " leg ", me._leg, " people ", me._people.map(func(p): return [p.free, p.m.global_position]))
		me._clear()
	print("PLAY ", "ok  " if ok else "FAIL", " ", name, " ", spec.kind, " %.1fs" % t)
	await get_tree().process_frame
