extends Node
## Lloyd's ledger in the novel: offers appear after their chapter, talking takes the job,
## each step counts only at its spot with its key, and the client pays at the end.
##   godot --headless res://tools/test_ledger.tscn
var main; var ok := true
func f(n: int) -> void:
	for i in n: await get_tree().physics_frame
func check(cond: bool, what: String) -> void:
	print(("PASS " if cond else "FAIL ") + what)
	ok = ok and cond
func drive() -> void:
	for i in 200:
		if not main.dialogue.is_open(): return
		Input.action_press("advance"); await f(2); Input.action_release("advance"); await f(4)
func npc(id: String) -> Node3D:
	for n in get_tree().get_nodes_in_group("npcs"):
		if n.npc_id == id: return n
	return null
func talk(id: String) -> void:
	var n := npc(id)
	main.player.teleport(n.global_position + Vector3(0, .6, 1.6))
	await f(10)
	n.talked.emit(n)
	await f(6)
	await drive()
	await f(10)
func press(action: String) -> void:
	if action == "skill": Events.surveyed.emit(main.player.global_position); await f(4); return
	if action == "attack": NovelLedger.instance().work("attack"); await f(4); return
	Input.action_press(action); await f(2); Input.action_release(action); await f(6)
func do_job(id: String) -> void:
	var L := NovelLedger.instance()
	var j := L.job(id)
	await talk(str(j.client))
	check(L.status(j) == "taken", id + " taken by talking")
	check(L.hud_line().begins_with("Ledger"), id + " HUD line: " + L.hud_line())
	for step in j.steps:
		# Too far away: the key does nothing.
		main.player.teleport(L.step_point(j) + Vector3(6, .3, 0)); await f(6)
		await press(str(step[0]))
		check(L.current_step(j) == step, id + " step needs its spot: " + str(step[1]))
		main.player.teleport(L.step_point(j) + Vector3(0, .3, 0)); await f(8)
		for k in int(step[3]): await press(str(step[0]))
		await f(4)
	check(L.status(j) == "ready", id + " ready to report")
	var cash := int(Sim.world.flags.estate.cash)
	await talk(str(j.client))
	check(L.status(j) == "done", id + " done")
	check(int(Sim.world.flags.estate.cash) == cash + int(j.reward.silver), id + " paid %d silver" % int(j.reward.silver))
func _ready() -> void:
	get_tree().root.get_node("Game").use_test_save_root("test_ledger")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(30)
	Game.mode = "novel"
	main.menus._start(true)
	await f(20)
	var L := NovelLedger.instance()
	check(L != null, "ledger is in the novel")
	main.story.debug_jump("ondol")
	await f(30); await drive()
	check(L.status(L.job("firewood")) == "", "no offer before its chapter is done")
	main.story.debug_jump("warrant")
	await f(40); await drive()
	check(L.status(L.job("firewood")) == "offer", "Marta's offer is open after the orders chapter")
	await f(20)
	check(npc("marta") != null and npc("marta").visible and npc("marta").job_cue() == "offer", "Marta shows the teal mark")
	check(L.hud_line().contains("want"), "HUD says who wants Lloyd: " + L.hud_line())
	check(L.compass_points().size() >= 2, "compass marks for the offers")
	check(L.rows().size() >= 2 and str(L.rows()[0].pays) != "", "journal rows have who, need and pay")
	await do_job("firewood")
	await do_job("type_a")
	check(L.status(L.job("shovel")) == "", "shovel job not offered yet")
	main.story.debug_jump("stance")
	await f(30); await drive()
	check(L.status(L.job("shovel")) == "", "shovel job withdrawn once the duel day comes")
	for j in L.jobs():
		var at: Vector3 = main.world.place_position(str(j.home[0])) + Vector3(j.home[1][0], 0, j.home[1][1])
		if j.has("name"):   # someone already in the story stands where the story puts them
			check(main.nav.is_walkable(at), "%s stands on walkable ground" % j.client)
		for st in j.steps:
			var sp: Vector3 = main.world.place_position(str(st[2][0])) + Vector3(st[2][1][0], 0, st[2][1][1])
			check(main.nav.is_walkable(sp), "%s step spot walkable: %s" % [j.id, st[1]])
	print("LEDGER ", "ok" if ok else "FAILED")
	get_tree().quit(0 if ok else 1)
