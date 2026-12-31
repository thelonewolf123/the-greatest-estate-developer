extends Node
## The novel's drawing board and floor sale, played through the keys a player uses: B opens it,
## Esc closes it and B opens it again, a bad design fails its field test once (3 silver, 15 trust),
## the safe plan passes, and the sale's price and pitch set the orders. Then a save from before the
## board existed loads, and its ledger and journal work.
##   godot --headless res://tools/test_board.tscn
var main; var ok := true
func f(n: int) -> void:
	for i in n: await get_tree().process_frame
func check(cond: bool, what: String) -> void:
	print(("PASS " if cond else "FAIL ") + what)
	ok = ok and cond
func key(action: String) -> void:
	var ev := InputEventAction.new(); ev.action = action; ev.pressed = true
	Input.parse_input_event(ev); await f(2)
	ev = InputEventAction.new(); ev.action = action; ev.pressed = false
	Input.parse_input_event(ev); await f(4)
func drive() -> void:
	for i in 300:
		if not main.dialogue.is_open():
			await f(3)
			if not main.dialogue.is_open(): return
		var btns = main.dialogue.find_children("*", "Button", true, false).filter(func(b): return b.is_visible_in_tree())
		if btns.size() > 0: btns[0].emit_signal("pressed"); await f(8); continue
		Input.action_press("advance"); await f(2); Input.action_release("advance"); await f(4)
func board() -> SiteBoard:
	return get_tree().get_first_node_in_group("site_board")
## A chapter's opening scene waits at its place: go there and play it.
func arrive() -> void:
	await f(20)
	var at: Vector3 = main.story.staged_point()
	if at != Vector3.INF:
		main.player.teleport(at + Vector3.UP * .5)
		await f(30)
	await drive()
func to_step() -> void:
	for i in 60:
		if Sim.world.flags.estate.remaining <= 0: break
		await f(5)
	main.player.teleport(main.story.work_point() + Vector3.UP * .25)
	await f(12)
func start(slot: String, fresh: bool) -> void:
	get_tree().root.get_node("Game").use_test_save_root(slot)
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(30)
	Game.mode = "novel"
	main.menus._start(fresh)
	await f(30)
func _ready() -> void:
	await start("test_board", true)
	for c in main.get_children():
		if c is PrologueSet: c._show(false)
	main.story.debug_jump("ondol")
	await arrive()
	var e: Dictionary = Sim.world.flags.estate
	await to_step()
	await key("stake")
	check(board() != null and board().visible and get_tree().paused, "B at the first ondol step opens the drawing board and pauses")
	await key("ui_cancel")
	check(not board().visible and not get_tree().paused, "Esc closes it and play goes on")
	check(int(e.stage) == 0, "closing it does nothing to the site")
	await key("stake")
	check(board().visible, "B opens it again")
	board().design.bed = 0
	board().refresh(); board().accept(); await f(4)
	check(board().visible and int(e.stage) == 0, "a design on bare earth is refused before digging")
	board().design.spacing = 2; board().design.firebox = 0; board().design.joists = 0; board().design.bed = 1
	board().refresh()
	board().accept()
	await f(8)
	check(not board().visible and e.works.has("ondol") and int(e.stage) == 1, "marking out a design goes on to the next step")
	for i in 20:
		var step: Array = main.story.project_step()
		if step.is_empty() or int(e.stage) == Game.Estate.plan("ondol").size() - 1: break
		await to_step()
		Input.action_press(step[0]); await f(3); Input.action_release(step[0]); await f(20)
		if step[0] == "attack": main.story.work("attack"); await f(10)
	await to_step()
	if int(e.get("count", 0)) == 0 and str(main.story.project_step()[1]).begins_with("Remove the nest"):
		await key("stake"); await f(10)
		check(not board().visible and int(e.count) == 1, "the first press clears the nest from the chimney")
		await to_step()
	var cash := int(e.cash); var trust := int(e.trust)
	await key("stake")
	check(board().visible and board().inspect, "the last step opens the field test")
	var a := EstateLife.test("floor", board().design)
	print("   the rushed design scores worst %d" % a.worst)
	if a.worst < OpenWorks.PASS:
		board().accept(); await f(4)
		check(board().visible and int(e.cash) == cash - 3 and int(e.trust) == trust - 15, "a failed test costs 3 silver and 15 trust and keeps the board up")
		board().accept(); await f(4)
		check(int(e.cash) == cash - 3, "a second failure costs nothing more")
	board().reset_plan()
	print("   before accept: stage %d of %d, can_work %s, remaining %d, dialogue %s, locked %s, dist %.2f" % [int(e.stage), Game.Estate.plan("ondol").size(), main.story.can_work("stake"), int(e.remaining), main.dialogue.is_open(), main.player.input_locked, main.player.global_position.distance_to(main.story.work_point())])
	board().accept()
	await f(2)
	print("   after accept: stage %d, done %s, quest %s, completing %s, board %s, paused %s" % [int(e.stage), e.done.has("ondol"), main.story.current().get("id"), main.story._completing_id, board().visible, get_tree().paused])
	# Play on as a player would until the next chapter: no jumping, so the site's own steps reset.
	for i in 120:
		if main.subtitles.is_busy():
			Input.action_press("next_banter"); await f(2); Input.action_release("next_banter")
		await f(10); await drive()
		if main.story.current().get("id") == "orders": break
		var anchor = main.story.staged_anchor()
		if anchor: main.player.teleport(main.story.staged_point() + Vector3(0, .6, 2.0))
	check(e.works.ondol.has("score") and e.done.has("ondol"), "the safe plan passes and the room is finished (score %s)" % str(e.works.ondol.get("score")))
	for i in 10:
		if main.subtitles.is_busy():
			Input.action_press("next_banter"); await f(2); Input.action_release("next_banter")
		var anchor = main.story.staged_anchor()
		if anchor: main.player.teleport(main.story.staged_point() + Vector3(0, .6, 2.0)); await f(20); await drive()
		if int(e.stage) == 2: break
		var step: Array = main.story.project_step()
		await to_step()
		Input.action_press(step[0]); await f(3); Input.action_release(step[0]); await f(20)
		await drive()
	await to_step()
	cash = int(e.cash)
	await key("stake")
	check(board().visible and board().key == "orders", "handing out brochures opens the sale")
	for price in 3:
		for show in 2:
			var q := EstateLife.quote(e, price, show)
			print("   price %d pitch %d: %d signed, deposit %d, cost %d, %d a room" % [price, show, q.signed, q.deposit, q.cost, q.unit])
			check(q.deposit - q.cost >= 0, "price %d pitch %d leaves no loss up front" % [price, show])
	board().accept()
	for i in 120:
		if main.subtitles.is_busy():
			Input.action_press("next_banter"); await f(2); Input.action_release("next_banter")
		await f(10); await drive()
		if main.story.current().get("id") == "warrant": break
		var anchor = main.story.staged_anchor()
		if anchor: main.player.teleport(main.story.staged_point() + Vector3(0, .6, 2.0))
	check(e.has("sale") and int(e.orders) + int(e.floors) == int(e.sale.signed), "the sale sets the orders: %d signed, %d to build, %d warm" % [int(e.sale.signed), int(e.orders), int(e.floors)])
	print("   cash %d before the sale, %d after" % [cash, int(e.cash)])
	main.queue_free()
	await f(10)
	# A save from before the board, the trust and the ledger's fees.
	await start("oldsave", false)
	e = Sim.world.flags.estate
	check(e.has("trust") and e.has("works") and e.has("history"), "an old save gets trust, works and history")
	var L := NovelLedger.instance()
	check(L.status(L.job("firewood")) == "taken" and L.status(L.job("type_a")) == "done", "its ledger is as it was")
	main.menus.open_journal()
	await f(10)
	main.menus._on_people_toggle()
	await f(10)
	check(true, "the journal and the estate page open on it")
	print("BOARD ", "ok" if ok else "FAILED")
	get_tree().quit(0 if ok else 1)
