extends Node
# Plays the whole story through real game systems: start a new game from the
# title menu, then satisfy each quest (walk/teleport, collect, kill, talk, build),
# answering dialogue with the advance action and the first choice offered.
var G; var E; var main; var log_q := []
var choice_pick := "spare"
func f(n: int) -> void:
	for i in n: await get_tree().physics_frame
func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0: choice_pick = args[0]
	var novel := args.has("novel")
	G = get_tree().root.get_node("Game"); E = get_tree().root.get_node("Events")
	get_tree().root.get_node("Game").use_test_save_root(("test_novel_" + DisplayServer.get_name()) if novel else "test_story")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(30)
	var first := [true]
	E.dialogue_requested.connect(func(lines, _src): if first[0] and lines.size() > 0: first[0] = false; print("Q first line: ", lines[0].speaker, ": ", lines[0].text.left(50), " (", lines.size(), " lines)"))
	if novel:
		Game.mode = "novel"
		main.menus._start(true)
	else: main.menus._start(true)
	E.quest_started.connect(func(q): if q: log_q.append(q.id))
	await f(30)
	if novel and FileAccess.file_exists(main.menus._chapter_file(1)):
		for number in range(1,57):
			main.menus._read_chapter(("speech-" if number%2 else "") + str(number))
			if not ("Chapter %d:" % number) in main.menus._story_text.get_parsed_text().replace(" :",":"):
				push_error("Missing chapter %d" % number)
				get_tree().quit(1)
				return
		main.menus._read_chapter("0")
		print("Verified all 56 reader entries")
	var previous: Vector3 = main.world.place_position("road")
	var cue := 0
	for quest in Data.quests:
		var destination: Vector3 = main.world.place_position(quest.at)
		if quest.id == "reservoir":
			var lake: Vector3 = main.world.place_position("capua")
			if main.nav.find_path(destination,lake).is_empty() or main.nav.find_path(lake,destination).is_empty():
				push_error("Lake Capua is unreachable")
				get_tree().quit(1)
				return
		if int(quest.cue) < cue or not main.nav.is_walkable(destination) or main.nav.find_path(previous, destination).is_empty():
			push_error("Unreachable or out-of-sequence quest " + str(quest.id))
			get_tree().quit(1)
			return
		cue = int(quest.cue)
		previous = destination
	print("Campaign route verified for ", Data.quests.size(), " quests")
	var last := -1; var stuck := 0
	for step in 4000:
		var board := get_tree().get_first_node_in_group("site_board") as SiteBoard
		if board and board.visible:
			if board.key == "ondol" and not board.inspect: board.cycle("bed",2,4)
			board.accept()
		if main.subtitles.is_busy():
			Input.action_press("next_banter")
			await f(2)
			Input.action_release("next_banter")
		await _drive_dialogue()
		var q: Dictionary = main.story.current()
		if q.is_empty(): break
		if q.index != last: last = q.index; stuck = 0; print("Q %02d %-14s %s" % [q.index, q.id, q.type])
		stuck += 1
		if stuck > 900: print("Q STUCK at ", q.id, " progress ", G.state.quest_progress); break
		await _do(q)
		await _walk_to_waiting_scene()
	print("Q finished: complete=%s flags=%s powers=%s built=%s" % [G.flag("game_complete"), G.state.flags.keys(), G.state.powers, G.state.built])
	print("Q skills=", G.state.skills, " hp_max=", G.state.hp_max)
	var e: Dictionary = Sim.world.flags.estate
	await f(2)
	var ok: bool = e.workers==(120 if novel else 12) and e.soldiers==(80 if novel else 30) and e.cash>=0 and not Sim.world.flags.has("settlement")
	if novel:
		ok = ok and last == Data.quests.size()-1 and e.done.size() == Data.quests.size() and e.get("farmland",false) and e.get("polluted",true) == false
		ok = ok and e.works.size() == 3 and e.sale.signed == 89 and e.history.has("escape")
		ok = ok and Crowd.here.chapter() == 56 and Crowd.here._grown() == 1.0
		print("Projects ",e.works.keys()," orders ",e.sale.signed," town trust ",e.trust)
		main.menus._read_chapter("replay-1")
		ok = ok and main.subtitles.is_busy() and int(G.state.quest_index) == Data.quests.size()
		print("Novel ledger ", e.cash, " silver, ", e.workers, " workers, ", e.done.size(), " quests")
	for key in G.Estate.COST:
		var site = main.get_node("EstateProjects").ground.get_node_or_null(NodePath(key))
		print("Site ",key," stage ",site.get_meta("stage") if site else 0)
		ok = ok and e.done.has(key) and site != null and site.get_meta("stage")==G.Estate.PLANS[key].size()
	print("Completed estate sites and payroll: ",ok)
	get_tree().quit(0 if ok and G.flag("game_complete") and G.flag("novel_56" if novel else "season_one") else 1)
func _dlg_open() -> bool:
	return main.dialogue and main.dialogue.is_open()
func _drive_dialogue() -> void:
	var guard := 0
	while _dlg_open() and guard < 400:
		guard += 1
		var btns = main.dialogue.find_children("*", "Button", true, false).filter(func(b): return b.is_visible_in_tree())
		if btns.size() > 0:
			var pick = btns[0]
			for b in btns:
				if choice_pick == "absorb" and b.text.begins_with("Absorb"): pick = b
				if choice_pick == "spare" and b.text.begins_with("Spare"): pick = b
			pick.emit_signal("pressed"); await f(10); continue
		Input.action_press("advance"); await f(2); Input.action_release("advance"); await f(6)
func _do(q: Dictionary) -> void:
	var p = main.player
	G.state.hp = G.state.hp_max
	match q.type:
		"reach":
			if q.has("at"): p.teleport(main.world.place_position(q.at) + Vector3(0, 1, 0))
			await f(20)
		"talk":
			var npc = get_tree().get_nodes_in_group("npcs").filter(func(n): return n.npc_id == q.target)
			if npc.is_empty() or not npc[0].visible: await f(10); return
			var n = npc[0]
			n.set_physics_process(false)
			p.teleport(n.global_position + n.global_transform.basis.z * 0.0 + Vector3(0, 0.6, 1.8))
			p.get_node("Body").rotation.y = 0.0
			p.get_node("Body").look_at(Vector3(n.global_position.x, p.get_node("Body").global_position.y, n.global_position.z))
			p.get_node("Body").rotate_y(0)  # Body faces -Z = look_at default
			await f(15)
			Input.action_press("interact"); await f(3); Input.action_release("interact"); await f(10)
			n.set_physics_process(true)
		"collect":
			var ds = get_tree().get_nodes_in_group("field_pickups").filter(func(d): return d.kind == q.target and d.is_visible_in_tree())
			if ds.is_empty(): await f(10); return
			var d = ds[0]
			p.teleport(d.global_position + Vector3(0, 0.6, 1.0)); await f(15)
			var it = d.find_children("*", "Interactable", true, false)
			if it.size() > 0: it[0].interact(p)
			await f(40)
		"kill":
			if q.id == "duel":
				var knight = main.story._nearest_enemy("newman")
				if knight == null: await f(3); return
				p.teleport(knight.global_position + Vector3(0,.2,2))
				main.rig.yaw = 0
				await f(3)
				Input.action_press("attack")
				await f(22)
				Input.action_release("attack")
				return
			if q.has("at"): p.teleport(main.world.place_position(q.at) + Vector3(-7, 1, 0))
			await f(30)
			var es = get_tree().get_nodes_in_group("enemies").filter(func(e): return e.kind == q.target and e.hp > 0)
			for e in es: e.take_hit(99999.0, "physical", e.global_position)
			await f(60)
		"blocks":
			var b: Builder = Builder.get_instance()
			var at: Vector3 = main.world.place_position(q.at)
			p.teleport(at + Vector3(0, 1, 6))
			await f(10)
			var n := 0
			for x in 6:
				for z in 5:
					if b.place_at(Vector3i(int(at.x) + x - 3, int(floor(main.world.height_at(at.x, at.z))) + 3, int(at.z) + z + 8), 2): n += 1
			print("Q   placed ", n, " blocks, near: ", b.count_near(at, float(q.get("radius", 14))))
			await f(30)
		"project":
			var step: Array = main.story.project_step()
			p.teleport(main.story.work_point()+Vector3.UP*.25)
			var wait := 0
			while Sim.world.flags.estate.remaining > 0 and wait < 40:
				await f(5); wait += 1
			await f(12)
			if main.story.current().get("id") != q.id: return
			Input.action_press(step[0])
			await f(4)
			Input.action_release(step[0])
			await f(27)

## A scene with someone in it waits until the player is near them: walk over.
var _walked := {}
func _walk_to_waiting_scene() -> void:
	var anchor = main.story.staged_anchor()
	if anchor == null and main.story.staged_point() == Vector3.INF:
		return
	var key := "%s@%d" % [anchor.name if anchor != null else &"the place", main.story.current().get("index", -1)]
	if not _walked.has(key):
		_walked[key] = true
		print("Q   scene waits beside ", anchor.name if anchor != null else &"the place", "; walking over")
	var at: Vector3 = main.story.staged_point() if main.story.has_method("staged_point") else anchor.global_position
	main.player.teleport(at + Vector3(0, 0.6, 2.5))
	await f(5)
	# Scenes wait out fights: deal with anything hostile close by, as a player would.
	for e in get_tree().get_nodes_in_group("enemies"):
		if e != anchor and e.hp > 0 and not e.is_boss and e.global_position.distance_to(main.player.global_position) < 25.0:
			e.take_hit(99999.0, "physical", e.global_position)
	await f(20)
