extends Node
# A villager who leaves (or dies) can't take the camp's only pick with them
# (2026-12-12 playtest: a hearth with every stone delivered sat unbuilt for
# days; masonry needs a pick, bare hands are only allowed when no pick exists,
# and the only pick had walked off in a departed villager's hands).
var G; var main; var fails := 0
func f(n: int) -> void:
	for i in n: await get_tree().process_frame
func check(ok: bool, what: String) -> void:
	print(("PASS " if ok else "FAIL ") + what)
	if not ok: fails += 1

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	G = get_tree().root.get_node("Game")
	G.use_test_save_root("test_tool_reclaim")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(40)
	main.menus._start(true)
	await f(10)
	main.story.debug_jump("c2_hall")
	await f(60)
	for i in 300:
		if not main.dialogue.is_open(): break
		Input.action_press("advance"); await f(2); Input.action_release("advance"); await f(4)
	for e in get_tree().get_nodes_in_group("enemies"): e.queue_free()
	var w: SimWorld = Sim.world
	Sim.running = false
	G.grant_items({"cooked_meal": 300})
	var tpd: int = w.clock.ticks_per_day

	# Every pick goes into one villager's hands; then they leave.
	var leaver := CitizenSystem.present(w)[0]
	var r: Dictionary = w.store("citizens")[leaver]
	CitizenSystem.ensure_containers(w, r, leaver)
	var picks: Array = []
	for k in w.store("items"):
		if str((Defs.item(str(w.store("items")[k].get("def", ""))).get("tool", {}) as Dictionary).get("kind", "")) == "pick":
			picks.append(int(k))
	check(not picks.is_empty(), "the camp has a pick")
	for pid in picks:
		w.store("items")[pid]["reserved"] = 0
		Items.move_to_container(w, pid, int(r.tool_slot))
	r["unhappy"] = 2 * tpd + 10
	r["mood"] = 0.0
	Sim.step(200)
	check(str(r.get("status", "")) == "departed", "%s left the settlement" % r.get("name", "?"))
	check(Items.stacks_in(w, int(r.tool_slot)).is_empty(), "they didn't take the pick with them")

	# A hearth needing masonry gets built anyway.
	var camp := CitizenSystem.settlement_pos(w)
	var site := 0
	for rr in [8.0, 11.0, 14.0, 18.0, 22.0]:
		for i in 16:
			var at := camp + Vector3(cos(i * 0.39) * rr, 0, sin(i * 0.39) * rr)
			at.y = G.height_at(at.x, at.z)
			if Sim.execute(SimCommand.new("stake_site", {"design": "hearth", "pos": Items.arr(at), "rot": 0.0}, -1)) == "":
				var ids := ConstructionSystem.sites_of(w, "hearth"); site = ids[ids.size() - 1]; break
		if site != 0: break
	var stockpile := int((w.flags.get("settlement", {}) as Dictionary).get("stockpile", 0))
	Sim.execute(SimCommand.new("spawn_in_container", {"container": stockpile, "def": "stone", "count": 12}, 0))
	Sim.execute(SimCommand.new("spawn_in_container", {"container": stockpile, "def": "firewood", "count": 8}, 0))
	var days := 0.0
	while days < 3.0 and str(w.store("sites")[site].get("state", "")) != "complete":
		Sim.step(tpd / 8); days += 0.125
	check(str(w.store("sites")[site].get("state", "")) == "complete", "the new hearth was built (%.2f days)" % days)
	var where: Array = []
	var usable := false
	for k in w.store("items"):
		var it: Dictionary = w.store("items")[k]
		if str((Defs.item(str(it.get("def", ""))).get("tool", {}) as Dictionary).get("kind", "")) != "pick": continue
		var c := int(it.get("container", 0))
		var ok := Items.stockpiles(w).has(c)
		for cid in CitizenSystem.present(w):
			if int(w.store("citizens")[cid].get("tool_slot", 0)) == c and c != 0: ok = true
		usable = usable or ok
		where.append("%s@%s c%d" % [it.def, it.loc, c])
	check(usable, "the pick is back in the camp's use (%s)" % ", ".join(where))
	# A villager who reserved the pick to fetch it, then dropped the job, must
	# not keep it locked in the stockpile.
	var pick := 0
	for k in w.store("items"):
		var it: Dictionary = w.store("items")[k]
		if str((Defs.item(str(it.def)).get("tool", {}) as Dictionary).get("kind", "")) == "pick" and str(it.get("loc", "")) == "container" \
				and str((w.store("containers").get(int(it.get("container", 0)), {}) as Dictionary).get("kind", "")) == "stockpile":
			pick = int(k)
	if pick != 0:
		var idle := 0
		for cid in CitizenSystem.present(w):
			if int(w.store("citizens")[cid].get("job", 0)) == 0: idle = cid; break
		w.store("items")[pick]["reserved"] = idle
		w.store("citizens")[idle]["tool_fetch"] = pick
		Sim.step(200)
		var res := int(w.store("items")[pick].get("reserved", 0))
		check(res == 0 or w.store("jobs").has(res) or int(w.store("citizens").get(res, {}).get("job", 0)) != 0,
			"a fetch reservation left by a villager with no job is released (reserved=%d)" % res)
	else:
		check(false, "found the pick in the stockpile for the stale-fetch check")
	print("TEST %s (%d fails)" % ["PASSED" if fails == 0 else "FAILED", fails])
	get_tree().quit(1 if fails > 0 else 0)
