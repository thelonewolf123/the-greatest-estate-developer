extends Node
# The open-world slice's rules without a world: engineering, money, crew,
# opinion, the river, saves. Prints "T FAIL" for every broken expectation.
var fails := 0
var checks := 0

func ok(cond: bool, what: String) -> void:
	checks += 1
	if not cond:
		fails += 1
		print("T FAIL ", what)

func _ready() -> void:
	_engineering()
	_people()
	_books()
	_days()
	_side()
	_saves()
	print("T done, checks: %d, failures: %d" % [checks, fails])
	get_tree().quit(1 if fails else 0)

func _designs(w: String) -> Array:
	var out := [{}]
	for key in OpenWorks.OPTIONS[w]:
		var next := []
		for d in out:
			for i in OpenWorks.OPTIONS[w][key][1].size():
				var e: Dictionary = d.duplicate()
				e[key] = i
				next.append(e)
		out = next
	return out

func _engineering() -> void:
	for w in ["floor", "street", "bridge"]:
		var good := 0
		var all := _designs(w)
		for d in all:
			var t := OpenWorks.truth(w, d)
			for m in t.measures: ok(int(m[2]) >= 0 and int(m[2]) <= 100, "%s measure %s out of range" % [w, m[0]])
			ok(int(t.cost) > 0 and float(t.hours) > 0, w + " costs nothing")
			if OpenWorks.grade(w, d, {"nest_cleared": true}) != "poor": good += 1
		ok(good >= 8, "%s has too few sound designs (%d)" % [w, good])
		ok(good < all.size() * .6, "%s is too easy (%d of %d)" % [w, good, all.size()])
		ok(OpenWorks.grade(w, OpenWorks.DEFAULTS[w], {}) == "poor", w + ": signing the first sheet unread should fail")
		var blind := OpenWorks.analyse(w, OpenWorks.DEFAULTS[w], {})
		ok(not bool(blind.complete), w + ": nothing found out, yet everything is known")
	ok(OpenWorks.grade("floor", {"spacing": 1, "slab": 1, "firebox": 0, "joists": 1, "bed": 1}, {}) == "poor", "a nest in the chimney should spoil the floor")
	ok(OpenWorks.grade("floor", {"spacing": 1, "slab": 1, "firebox": 0, "joists": 1, "bed": 1}, {"nest_cleared": true}) != "poor", "the obvious good floor fails")
	ok(OpenWorks.grade("bridge", {"piers": 1, "build": 1, "footing": 1, "height": 1, "width": 1, "nose": 1}) != "poor", "the obvious good bridge fails")
	ok(OpenWorks.grade("bridge", {"piers": 1, "build": 1, "footing": 0, "height": 1, "width": 1, "nose": 1}) == "poor", "a bridge standing on silt should fail")

func _people() -> void:
	ok(OpenPeople.FOLK.size() >= 25 and OpenPeople.FOLK.size() <= 40, "cast size")
	var hands := 0
	for k in OpenPeople.FOLK:
		var f: Dictionary = OpenPeople.FOLK[k]
		ok(f.say.size() == 4 and f.look.size() == 5, k + " is incomplete")
		ok(OpenPeople.day_of(k).size() >= 1, k + " has no day")
		if f.has("ask"): hands += 1
		for line in f.say: ok(not "—" in line and not "–" in line, k + " speaks in dashes")
	ok(hands >= 6, "too few people to hire")
	ok(OpenPeople.tier_name(-60) == "Despised" and OpenPeople.tier_name(80) == "Beloved", "tiers")

func _books() -> void:
	var s := OpenRules.new_state()
	OpenRules.money(s, 1, "test", 200)
	ok(int(s.cash) == 240, "money adds up")
	var d := {"spacing": 1, "slab": 1, "firebox": 0, "joists": 1, "bed": 1}
	var mats := OpenWorks.materials("floor", d)
	var before := int(s.cash)
	ok(OpenRules.buy(s, 1, OpenRules.shortfall(s, mats)), "cannot buy")
	ok(int(s.cash) == before - OpenWorks.material_cost(mats), "materials cost what the sheet said")
	OpenRules.start_work(s, "floor", d)
	for k in s.stock: ok(float(s.stock[k]) < 1.5, "materials left over: " + k)
	ok(OpenRules.active_site(s) == "floor" and OpenRules.fraction(s, "floor") == 0.0, "work started")
	ok(not OpenRules.buy(s, 1, {"stone": 5000}), "bought a quarry on credit")
	s.folk.dob.op = -10.0
	ok(OpenRules.can_hire(s, "dob") == "", "Dob won't come")
	ok(OpenRules.can_hire(s, "sabeth") != "" , "Sabeth should want convincing first")
	OpenRules.hire(s, "dob", 5)
	OpenRules.hire(s, "tilda", 3)
	ok(OpenRules.wage_bill(s) == 8 and OpenRules.crew_power(s) > 1.0, "crew of two")
	var op: float = s.folk.bettany.op
	var other: float = s.folk.maud.op
	OpenRules.like(s, "bettany", 20)
	ok(is_equal_approx(s.folk.bettany.op, op + 20) and s.folk.maud.op > other and s.folk.maud.op < other + 5, "opinion spreads a little")

func _days() -> void:
	# A crew left alone finishes the floor, gets paid, and leaves if it isn't.
	var s := OpenRules.new_state()
	s.cash = 100
	OpenRules.hire(s, "dob", 5)
	OpenRules.hire(s, "tilda", 3)
	OpenRules.start_work(s, "floor", {"spacing": 1, "slab": 1, "firebox": 0, "joists": 1, "bed": 1})
	var log := []
	for h in range(7, 24 * 3): OpenRules.hourly(s, h / 24 + 1, h % 24, log)
	ok(log.any(func(e): return e[0] == "finished"), "crew never finished")
	ok(int(s.cash) == 100 - 8 * 3, "three evenings of wages, got %d" % int(s.cash))
	s.cash = 0
	for h in range(24 * 3, 24 * 6): OpenRules.hourly(s, h / 24 + 1, h % 24, log)
	ok(log.any(func(e): return e[0] == "unpaid") and OpenRules.crew(s).is_empty(), "unpaid people stay")
	# The river and the bridge.
	for good in [true, false]:
		var b := OpenRules.new_state()
		b.works.bridge.design = {"piers": 1, "build": 1, "footing": 1 if good else 0, "height": 1, "width": 1, "nose": 1}
		b.works.bridge.st = "done"
		b.works.bridge.grade = OpenWorks.grade("bridge", b.works.bridge.design)
		var ev := []
		for h in range(24 * 4, 24 * 7 + 4): OpenRules.hourly(b, h / 24 + 1, h % 24, ev)
		ok(ev.any(func(e): return e[0] == "flood" and e[1] == ("holds" if good else "falls")), "flood result for %s bridge" % ("good" if good else "bad"))
		ok(b.works.bridge.st == ("done" if good else "broken"), "bridge state after the flood")
		ok(ev.any(func(e): return e[0] == "due"), "the instalment falls due")
	ok(OpenRules.weather_on(6) == 2 and OpenRules.weather_on(2) == 1, "the first week's weather")

func _side() -> void:
	# What the small jobs leave behind shows up in the books.
	var s := OpenRules.new_state()
	s.works.floor.st = "done"
	s.works.floor.grade = "good"
	var total := func(x: Dictionary) -> int: return OpenRules.daily_income(x).reduce(func(a, r): return a + int(r[1]), 0)
	var plain: int = total.call(s)
	s.flags["fiddle"] = "mended"
	s.flags["well_fixed"] = true
	s.lamps = 9
	ok(total.call(s) == plain + 5, "the fiddle and the well pay a little")
	s.lamps = 10
	ok(total.call(s) == plain + 10, "ten lamps make an evening market")
	OpenRules.hire(s, "dob", 5)
	var before := OpenRules.crew_power(s)
	s.flags["forge_fixed"] = true
	ok(OpenRules.crew_power(s) > before * 1.05, "sharp tools dig faster")
	s.folk.dob.morale = 50.0
	s.flags["bread"] = true
	OpenRules._morning(s, 2, 0, [])
	ok(float(s.folk.dob.morale) > 52.0, "breakfast cheers people up")
	var honest := OpenRules.new_state()
	var deal := OpenRules.new_state()
	deal.flags["scales"] = "deal"
	for d in 6:
		OpenRules._morning(honest, d, 0, [])
		OpenRules._morning(deal, d, 0, [])
	ok(float(deal.price.stone) < float(honest.price.stone) * .9, "Cosmo at cost is cheaper")
	# Every side job can be started by somebody who exists, after a step that exists.
	for id in OpenSide.JOBS:
		var j: Array = OpenSide.JOBS[id]
		for k in j[1]: ok(OpenPeople.FOLK.has(k), "%s starts with nobody called %s" % [id, k])
		ok(OpenStory.STEPS.any(func(r): return r[0] == j[2]), "%s waits for a step that isn't there" % id)
		ok(OpenSide.ENDINGS.has(id), id + " has no ending in the book")
	ok(OpenSide.JOBS.size() == 10, "ten side jobs")

func _saves() -> void:
	# A state that went through JSON, with pieces missing, comes back whole.
	var s := OpenRules.new_state()
	s.step = "floor_build"
	s.folk.erase("baron")
	s.erase("lamps")
	s.works.erase("bridge")
	var back: Dictionary = JSON.parse_string(JSON.stringify(s))
	OpenRules.migrate(back)
	ok(str(back.step) == "floor_build", "the step survives")
	ok(back.folk.has("baron") and back.has("lamps") and back.works.has("bridge"), "missing parts are filled in")
	ok(typeof(back.cash) == TYPE_INT and typeof(back.debt) == TYPE_INT, "money stays whole")
	# Season One keeps its own slot.
	ok(Game.SLOT != Game.OPEN_SLOT, "two slots")
	Game.mode = "season"
	ok(Game.slot() == Game.SLOT and not Game.open_mode(), "season mode")
	Game.mode = "open"
	ok(Game.slot() == Game.OPEN_SLOT, "open mode")
	Game.mode = "season"
