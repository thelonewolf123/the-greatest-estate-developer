extends Node
# Chapter 2's village feeds itself with no help from Ethan (2026-12-12
# playtest: food ran out on day 3.4, the first harvest wasn't until day 5-6,
# and by day 6 every villager had left, so the chapter could never finish).
# The refugees' rations bridge to the first harvest; foraging grows with hunger.
var G; var main; var fails := 0
func f(n: int) -> void:
	for i in n: await get_tree().process_frame
func check(ok: bool, what: String) -> void:
	print(("PASS " if ok else "FAIL ") + what)
	if not ok: fails += 1
func food(w: SimWorld) -> int:
	var n := 0
	var tot := Items.stockpile_totals(w)
	for k in tot:
		if float(Defs.item(str(k)).get("nutrition", 0.0)) > 0.0: n += int(tot[k]) * int(Defs.item(str(k)).get("nutrition", 0))
	return n

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	G = get_tree().root.get_node("Game")
	G.use_test_save_root("test_village_survives")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(40)
	main.menus._start(true)
	await f(10)
	main.story.debug_jump("c2_hearth")
	await f(60)
	for i in 300:
		if not main.dialogue.is_open(): break
		Input.action_press("advance"); await f(2); Input.action_release("advance"); await f(4)
	for e in get_tree().get_nodes_in_group("enemies"): e.queue_free()
	var w: SimWorld = Sim.world
	Sim.running = false
	var tpd: int = w.clock.ticks_per_day
	# Ethan's hearth quest: the camp gets its hearth (and cook) on day one.
	ConstructionSystem.place_complete(w, "hearth", CitizenSystem.settlement_pos(w) + Vector3(4, 0, -6), 0.0)
	var pop0 := CitizenSystem.present(w).size()
	var low := 1 << 30
	var meals_seen := 0
	var harvested := 0
	var conn := func(ev: Dictionary): if str(ev.get("type", "")) == "harvested": harvested += 1
	var counter := [0]
	var cooked := [0]
	var timeouts := [0]
	Sim.sim_event.connect(func(ev): if str(ev.get("type", "")) == "job_released" and str(ev.get("reason", "")) == "timeout": timeouts[0] += 1)
	Sim.sim_event.connect(func(ev): if str(ev.get("type", "")).begins_with("harvest"): counter[0] += 1)
	Sim.sim_event.connect(func(ev): if str(ev.get("type", "")) == "crafted" and str(ev.get("recipe", "")).begins_with("cook"): cooked[0] += 1)
	for d in 24:
		Sim.step(tpd)
		var fd := food(w)
		low = mini(low, fd)
		meals_seen = maxi(meals_seen, Items.stockpile_total(w, "cooked_meal"))
		var hungry := 0
		for cid in CitizenSystem.present(w):
			if float((w.store("citizens")[cid].get("needs", {}) as Dictionary).get("food", 100.0)) < 15.0: hungry += 1
		print("  day %d: pop %d, food %d, starving %d, harvests %d, grain %d meals %d cooked %d fields %d" % [d + 1, CitizenSystem.present(w).size(), fd, hungry, counter[0], Items.stockpile_total(w, "grain"), Items.stockpile_total(w, "cooked_meal"), cooked[0], w.store("fields").size()])
	var pop := CitizenSystem.present(w).size()
	check(pop == pop0, "nobody left or died in 24 days (%d of %d)" % [pop, pop0])
	check(food(w) > 0, "the stores still hold food on day 24 (%d)" % food(w))
	check(counter[0] > 0, "fields were harvested (%d events)" % counter[0])
	check(timeouts[0] < 24 * 10, "jobs rarely time out (%d in 24 days)" % timeouts[0])
	check(cooked[0] >= 20, "the hearth cooked the grain into meals (%d batches)" % cooked[0])
	print("TEST %s (%d fails)" % ["PASSED" if fails == 0 else "FAILED", fails])
	get_tree().quit(1 if fails > 0 else 0)
