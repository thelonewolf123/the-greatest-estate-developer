extends "res://tools/test_story.gd"
## The novel's neighbourhood, played through the whole campaign: the three street discoveries are
## there once Lloyd leaves the mansion and each does what it says, a storm fault after a weak
## hearth shows a repair spot that clears it, floors are delivered day by day, and the estate's
## cash never goes below zero. It changes the street on purpose, so the campaign's own summary line
## at the end can read false here: the verdict is the DISTRICT line.
##   godot --headless res://tools/test_district.tscn -- spare novel
var low := 1 << 30; var low_at := ""
var days := {}; var found_done := false; var storm_done := false; var shifts_done := false; var fails := 0
func ck(cond: bool, what: String) -> void:
	print(("PASS " if cond else "FAIL ") + what)
	if not cond: fails += 1
func street() -> Node:
	return get_tree().get_first_node_in_group("first_street")
func _do(q: Dictionary) -> void:
	var e: Dictionary = Sim.world.flags.estate
	if int(e.cash) < low: low = int(e.cash); low_at = str(q.id)
	var day := Sim.world.clock.day()
	if e.has("floors"): days[day] = int(e.floors)
	if not found_done and G.state.quest_index > Data.quest_index("hall") and street() and street().points.size() == 3:
		found_done = true
		var cap0 := Neighbourhood.capacity(e, 2)
		for key in ["clay", "plans", "cart"]:
			var pt: Node3D = street().points[key]
			main.player.teleport(pt.global_position + Vector3(0, .5, 1.2)); await f(6)
			var use: Interactable = pt.find_children("*", "Interactable", true, false)[0]
			use.interacted.emit(main.player); await f(6)
			ck(e.district.found.has(key), "discovery '%s' is found by using it" % key)
		ck(Neighbourhood.capacity(e, 2) == cap0 + 1, "the cart adds one floor a working day")
		ck(street().points.is_empty(), "the street markers go once found")
	if not storm_done and e.done.has("ondol") and e.has("district"):
		storm_done = true
		# A wet day on a weak hearth: clay already found means no fault, so take it back for a moment.
		var had_clay: bool = e.district.found.erase("clay")
		var keep_score = e.works.get("ondol", {}).get("score", 90)
		e.works["ondol"] = e.works.get("ondol", {}).duplicate(); e.works.ondol.score = 70
		Neighbourhood.storm(e)
		ck(e.district.fault == "ondol", "rain on a weak hearth makes a fault")
		await f(30)
		var site = street().repair_site
		ck(site != null and is_instance_valid(site), "the fault shows a repair spot")
		if site:
			main.player.teleport(site.global_position + Vector3(0, .5, 1.2)); await f(6)
			site.find_children("*", "Interactable", true, false)[0].interacted.emit(main.player); await f(6)
		ck(e.district.fault == "" and e.district.repaired.has("ondol"), "using it repairs the fault")
		e.works.ondol.score = keep_score
		if had_clay: e.district.found["clay"] = true
	if not shifts_done and e.done.has("safety") and not e.done.has("friends") and int(e.get("orders", 0)) > 0:
		shifts_done = true
		# Three working days with nobody touching anything: each morning a crew lays what it can.
		var w: SimWorld = Sim.world
		for d in 3:
			var before := int(e.floors); var waiting := int(e.orders)
			var cap := Neighbourhood.capacity(e, 3 if e.trust >= 10 else 2)
			var to := (w.clock.day() + 1) * w.clock.ticks_per_day + int((8.0 - w.clock.start_hour) * w.clock.ticks_per_day / 24.0)
			Sim.step(maxi(to - w.clock.tick, 1)); await f(2)
			var laid := int(e.floors) - before
			print("DISTRICT day %d: %d floors laid (crew can do %d, %d waiting), %d silver" % [w.clock.day(), laid, cap, waiting, int(e.cash)])
			ck(laid >= 0 and laid <= waiting and int(e.orders) + int(e.floors) == int(e.sale.signed), "day %d's floors come off the order book" % w.clock.day())
			if int(e.cash) < low: low = int(e.cash); low_at = "day %d" % w.clock.day()
		ck(int(e.floors) > 0, "floors are laid over the working days")
	await super._do(q)
func _ready() -> void:
	await super._ready()
func _exit_tree() -> void:
	var gains := []
	var keys := days.keys(); keys.sort()
	for i in range(1, keys.size()): gains.append(days[keys[i]] - days[keys[i - 1]])
	print("DISTRICT lowest cash %d (at %s); floors by day: %s" % [low, low_at, str(gains)])
	ck(low >= 0, "cash never goes below zero")
	ck(found_done and storm_done and shifts_done, "discoveries, the storm and the working days were reached")
	print("DISTRICT ", "ok" if fails == 0 else "FAILED")
