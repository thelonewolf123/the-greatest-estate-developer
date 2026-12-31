extends Node
## Every line of some of the novel's scenes, as the player sees it.
##   godot --rendering-driver opengl3 --path godot res://tools/shot_manhwa.tscn --resolution 1280x720 -- <outdir> <quest> [quest ...]
## Pictures are named <quest>-<number>.png. Activities are passed over (tools/test_play.gd plays them).
var main
func f(n: int) -> void:
	for i in n: await get_tree().process_frame
func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	Game.use_test_save_root("shot_manhwa_" + "_".join(args.slice(1)))
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(30)
	Game.mode = "novel"
	main.menus._start(true)
	if args[1] != "seoul":                       # the prologue starts by itself: let it go by first
		for i in 60:
			await f(4)
			if main.dialogue.is_open(): main.dialogue._close()
			if str(main.story.current().get("id", "")) == "road" and main.dialogue.is_open(): break
		main.dialogue._close()
		await f(4)
	for id in args.slice(1):
		if str(main.story.current().get("id", "")) != id:
			main.story._staged = {}
			main.story.debug_jump(id)
		await f(5)
		var n := 0
		var idle := 0
		while str(main.story.current().get("id", "")) == id and idle < 110:
			idle += 1
			if idle % 25 == 0: print("WAIT ", id, " ", main.story._ready_id, " ", main.story.current().get("type", ""), " left ", Sim.world.flags.estate.remaining, " at ", main.player.global_position, " anchor ", main.story.staged_anchor(), " paused ", get_tree().paused, " step ", main.story.project_step())
			var board := get_tree().get_first_node_in_group("site_board") as SiteBoard
			if board and board.visible:
				if board.key == "ondol" and not board.inspect: board.cycle("bed", 2, 4)
				board.accept()
			if main.dialogue.is_open():
				idle = 0
				await f(34)
				if not main.dialogue.is_open(): continue
				n += 1
				print("LINE ", id, " ", n, " @", main.dialogue._index, " ", str(main.dialogue._line_at(main.dialogue._index).get("text", "")), " paused=", get_tree().paused)
				RenderingServer.force_draw(false)     # a covered window is not drawn otherwise
				get_viewport().get_texture().get_image().save_png("%s/%s-%02d.png" % [args[0], id, n])
				var picks: Array = main.dialogue.find_children("*", "Button", true, false).filter(func(b): return b.is_visible_in_tree())
				if not picks.is_empty(): picks[0].pressed.emit()
				else:
					var w = get_tree().get_first_node_in_group("system_window")
					for i in 12:
						if not w.blocks_advance(): break
						w.advance()
						await f(12)
					var was: int = main.dialogue._index
					if main.dialogue._typing: main.dialogue._finish_reveal()
					if main.dialogue.is_open() and main.dialogue._index == was and not main.dialogue._choices_open: main.dialogue._next_line()
				await f(2)
				continue
			var q: Dictionary = main.story.current()
			var who = main.story.staged_anchor()
			if who != null or main.story.staged_point() != Vector3.INF:
				main.player.teleport(main.story.staged_point() + Vector3(0, .3, 2.0))
				await f(12)
				continue
			if q.get("type", "") == "project" and main.story._ready_id == id and int(Sim.world.flags.estate.remaining) <= 0:
				main.player.teleport(main.story.work_point() + Vector3.UP * .25)
				await f(6)
				var step: Array = main.story.project_step()
				if not step.is_empty(): main.story.work(step[0])
			elif q.get("type", "") == "reach" and q.has("at"): main.player.teleport(main.world.place_position(q.at) + Vector3(0, .5, 0))
			await f(4)
		print("SHOT ", id, " ", n)
	get_tree().quit()
