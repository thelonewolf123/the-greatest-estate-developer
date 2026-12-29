class_name OpenRules
extends RefCounted
## The estate's books and days: money, debt, crew, wages, materials, opinion,
## weather and overnight progress. Static functions over the state dictionary in
## Game.state.open, driven one game hour at a time by OpenEstate, so sleeping
## through the night does exactly what living through it would.

const DUE_DAY := 7                ## the instalment falls due this evening
const DUE_HOUR := 20
const INSTALMENT := 300
const DEBT := 2400
const START_CASH := 40
const SHIFT := [7, 18]
const STORM_DAY := 6
const HAND_WORK := 1.6            ## worker-hours one of Lloyd's own actions is worth
## 0 clear, 1 rain, 2 storm. Later days roll by seed.
const WEATHER := {1: 0, 2: 1, 3: 0, 4: 0, 5: 1, 6: 2, 7: 0}


static func new_state() -> Dictionary:
	var folk := {}
	for k in OpenPeople.FOLK:
		var f: Dictionary = OpenPeople.FOLK[k]
		folk[k] = {"op": float(f.op), "met": false, "crew": false, "morale": 70.0, "days": 0, "skill": float(f.get("skill", 0.0)), "wage": int(f.get("ask", 0))}
	return {
		"v": 1, "cash": START_CASH, "debt": DEBT, "paid": false, "failed": false,
		"step": "wake", "facts": {}, "flags": {}, "side": {}, "notes": [],
		"folk": folk, "rep": 0.0, "hour": -1, "river": 0.0,
		"works": {"floor": _work(), "street": _work(), "bridge": _work()},
		"stock": {"stone": 0.0, "timber": 0.0, "lime": 0.0, "gravel": 0.0, "clay": 0.0},
		"price": {"stone": 2.0, "timber": 2.4, "lime": 3.0, "gravel": 0.8, "clay": 0.5},
		"orders": 0, "floors": 0, "storm": STORM_DAY, "ledger": [], "news": [], "houses": 0, "lamps": 0,
	}


static func _work() -> Dictionary:
	# st: none, open (can be studied), signed, building, done, broken
	return {"st": "none", "design": {}, "prog": 0.0, "need": 0.0, "price": 0, "grade": "", "short": false}


## Fill in anything a save from an earlier build of the slice is missing.
static func migrate(s: Dictionary) -> Dictionary:
	var fresh := new_state()
	for k in fresh:
		if not s.has(k):
			s[k] = fresh[k]
	for k in fresh.folk:
		if not s.folk.has(k):
			s.folk[k] = fresh.folk[k]
	for k in fresh.works:
		if not s.works.has(k):
			s.works[k] = fresh.works[k]
	for k in fresh.stock:
		s.stock[k] = float(s.stock.get(k, 0.0))
		s.price[k] = float(s.price.get(k, fresh.price[k]))
	# JSON turns whole numbers into floats.
	for k in ["v", "cash", "debt", "hour", "storm", "orders", "floors", "houses", "lamps"]:
		s[k] = int(s[k])
	return s


# --- money --------------------------------------------------------------------

static func money(s: Dictionary, day: int, what: String, amount: int) -> void:
	s.cash = int(s.cash) + amount
	s.ledger.append([day, what, amount])
	while s.ledger.size() > 60:
		s.ledger.pop_front()


static func afford(s: Dictionary, amount: int) -> bool:
	return int(s.cash) >= amount


## What is still missing from the stock for a design, and its price today.
static func shortfall(s: Dictionary, mats: Dictionary) -> Dictionary:
	var need := {}
	for k in mats:
		var gap: float = float(mats[k]) - float(s.stock.get(k, 0.0))
		if gap > 0.0:
			need[k] = ceili(gap)
	return need


static func buy(s: Dictionary, day: int, mats: Dictionary) -> bool:
	var cost := OpenWorks.material_cost(mats, s.price)
	if not afford(s, cost):
		return false
	for k in mats:
		s.stock[k] = float(s.stock[k]) + float(mats[k])
		# Buying a lot of one thing moves its price; it settles overnight.
		s.price[k] = minf(float(OpenWorks.MATERIALS[k][1]) * 1.8, float(s.price[k]) * (1.0 + float(mats[k]) / 400.0))
	if cost > 0:
		money(s, day, "Materials", -cost)
	return true


## Sign a drawing: the materials leave the stock and work can start.
static func start_work(s: Dictionary, work: String, design: Dictionary) -> void:
	var w: Dictionary = s.works[work]
	w.design = design.duplicate()
	w.need = OpenWorks.hours(work, design)
	w.prog = 0.0
	w.st = "building"
	w.grade = OpenWorks.grade(work, design, s.facts)
	var mats := OpenWorks.materials(work, design)
	for k in mats:
		s.stock[k] = maxf(0.0, float(s.stock[k]) - float(mats[k]))


# --- people -------------------------------------------------------------------

static func opinion(s: Dictionary, key: String) -> float:
	return float(s.folk.get(key, {}).get("op", 0.0))


## Change what one person thinks. Good news travels: everybody shifts a little.
static func like(s: Dictionary, key: String, amount: float, spread := 0.08) -> void:
	if s.folk.has(key):
		s.folk[key].op = clampf(float(s.folk[key].op) + amount, -100.0, 100.0)
	if spread > 0.0:
		for k in s.folk:
			if k != key and k != "pell":
				s.folk[k].op = clampf(float(s.folk[k].op) + amount * spread, -100.0, 100.0)
	s.rep = estate_rep(s)


static func like_all(s: Dictionary, amount: float) -> void:
	for k in s.folk:
		s.folk[k].op = clampf(float(s.folk[k].op) + amount, -100.0, 100.0)
	s.rep = estate_rep(s)


static func estate_rep(s: Dictionary) -> float:
	var t := 0.0
	for k in s.folk:
		t += float(s.folk[k].op)
	return t / maxf(1.0, s.folk.size())


static func crew(s: Dictionary) -> Array:
	return s.folk.keys().filter(func(k): return bool(s.folk[k].crew))


static func can_hire(s: Dictionary, key: String) -> String:
	var f: Dictionary = OpenPeople.FOLK[key]
	if not f.has("ask"):
		return "not looking for work"
	if bool(s.folk[key].crew):
		return "already hired"
	if opinion(s, key) < float(f.need):
		return "won't work for you yet"
	return ""


static func hire(s: Dictionary, key: String, wage: int) -> void:
	s.folk[key].crew = true
	s.folk[key].wage = wage
	s.folk[key].morale = clampf(70.0 + (wage - int(OpenPeople.FOLK[key].ask)) * 8.0, 30.0, 95.0)


static func dismiss(s: Dictionary, key: String) -> void:
	s.folk[key].crew = false
	like(s, key, -6.0, 0.0)


static func wage_bill(s: Dictionary) -> int:
	var t := 0
	for k in crew(s):
		t += int(s.folk[k].wage)
	return t


## Worker-hours the crew gets through in one hour of the shift.
static func crew_power(s: Dictionary, weather := 0) -> float:
	var t := 0.0
	var lead := 1.0
	for k in crew(s):
		var p: Dictionary = s.folk[k]
		t += float(p.skill) * lerpf(0.55, 1.15, float(p.morale) / 100.0)
		if k == "hew": lead = 1.12          # an old mason saves everybody an hour of guessing
	if s.flags.has("forge_fixed"): lead *= 1.1    # Harl keeps the tools sharp
	return t * lead * [1.0, 0.7, 0.0][weather]


## The site the crew turns up to: the first one under way.
static func active_site(s: Dictionary) -> String:
	for w in ["floor", "street", "bridge"]:
		if s.works[w].st == "building":
			return w
	return ""


## Progress on a site. Returns true when that finished it.
static func add_progress(s: Dictionary, work: String, amount: float) -> bool:
	var w: Dictionary = s.works[work]
	if w.st != "building":
		return false
	w.prog = minf(float(w.need), float(w.prog) + amount)
	return float(w.prog) >= float(w.need) - 0.001


static func fraction(s: Dictionary, work: String) -> float:
	var w: Dictionary = s.works[work]
	if w.st in ["done", "broken"]: return 1.0
	if w.st != "building": return 0.0
	return clampf(float(w.prog) / maxf(0.1, float(w.need)), 0.0, 1.0)


# --- time ---------------------------------------------------------------------

static func weather_on(day: int, seed_value := 1) -> int:
	if WEATHER.has(day):
		return WEATHER[day]
	var r := SimRng.roll(seed_value, SimRng.hash_string("open-weather"), 0, day)
	return 2 if r < 0.08 else 1 if r < 0.32 else 0


## The sky over the estate on a day. The big storm can move: if the bridge isn't
## up by day six it comes back for it.
static func sky(s: Dictionary, day: int) -> int:
	return 2 if day == int(s.get("storm", STORM_DAY)) else weather_on(day)


## The cheapest drawing that would pass, at today's prices and with what is in
## the yard already.
static func cheapest(s: Dictionary, work: String) -> int:
	var all := {"nest_cleared": true}
	for f in OpenWorks.FINDINGS[work]: all[f] = true
	var designs := [{}]
	for key in OpenWorks.OPTIONS[work]:
		var next := []
		for d in designs:
			for i in OpenWorks.OPTIONS[work][key][1].size():
				var e: Dictionary = d.duplicate()
				e[key] = i
				next.append(e)
		designs = next
	var best := 99999
	for d in designs:
		if int(OpenWorks.analyse(work, d, all).worst) < OpenWorks.PASS: continue
		best = mini(best, OpenWorks.material_cost(shortfall(s, OpenWorks.materials(work, d)), s.price))
	return best


## Take a failed job apart and keep what can be used again.
static func salvage(s: Dictionary, work: String, share: float) -> void:
	var mats := OpenWorks.materials(work, s.works[work].design)
	for k in mats: s.stock[k] = float(s.stock[k]) + floorf(float(mats[k]) * share)
	s.works[work].st = "open"
	s.works[work].prog = 0.0


## Income the estate earns every evening from what has been built.
static func daily_income(s: Dictionary) -> Array:
	var out := []
	var w: Dictionary = s.works
	if w.floor.st == "done":
		out.append(["The Copper Stag, share of the warm room", {"poor": 2, "fair": 5, "good": 7, "fine": 9}[w.floor.grade]])
	if w.street.st == "done":
		out.append(["Market tolls, carts that arrive", roundi([9, 14, 18][int(w.street.design.width)] * {"poor": .4, "fair": .85, "good": 1.0, "fine": 1.15}[w.street.grade])])
	if w.bridge.st == "done":
		out.append(["Farside trade over the bridge", [6, 20, 28][int(w.bridge.design.width)]])
	if s.flags.has("fiddle") and w.floor.st == "done": out.append(["The Stag, people staying for the fiddle", 3])
	if int(s.lamps) >= 10: out.append(["Evening stalls under the lamps", 5])
	if s.flags.has("well_fixed"): out.append(["Washing done in town, not at the river", 2])
	return out


## One game hour. `events` collects things the story reacts to.
static func hourly(s: Dictionary, day: int, hour: int, events: Array) -> void:
	var weather := sky(s, day)
	# The river follows the sky, slowly.
	var target: float = [0.0, 0.35, 1.0][weather] if hour >= 4 else float(s.river)
	s.river = move_toward(float(s.river), target, 0.09 if target > float(s.river) else 0.07)
	if hour >= SHIFT[0] and hour < SHIFT[1]:
		var site := active_site(s)
		if site != "" and not bool(s.works[site].get("hold", false)):
			if add_progress(s, site, crew_power(s, weather if site != "floor" else 0)):
				events.append(["finished", site])
	if hour == SHIFT[1]:
		_evening(s, day, events)
	if hour == 6:
		_morning(s, day, weather, events)
	if day == DUE_DAY and hour == DUE_HOUR and not bool(s.paid):
		events.append(["due", ""])
	if float(s.river) > 0.8 and s.works.bridge.st == "done" and not s.flags.has("flood_tested") and hour in [21, 22, 23, 0, 1, 2]:
		s.flags["flood_tested"] = true
		var holds := bridge_survives(s)
		if not holds: s.works.bridge.st = "broken"
		events.append(["flood", "holds" if holds else "falls"])


static func bridge_survives(s: Dictionary) -> bool:
	return OpenWorks.grade("bridge", s.works.bridge.design) != "poor"


static func _evening(s: Dictionary, day: int, events: Array) -> void:
	for row in daily_income(s):
		money(s, day, row[0], int(row[1]))
	var floors := mini(int(s.orders), int(crew(s).size() / 2)) if active_site(s) == "" else 0
	if floors > 0:
		s.orders -= floors
		s.floors += floors
		money(s, day, "Floors laid in town: %d" % floors, 16 * floors)
	var unpaid := []
	for k in crew(s):
		var p: Dictionary = s.folk[k]
		p.days = int(p.days) + 1
		p.skill = minf(float(OpenPeople.FOLK[k].skill) * 1.5, float(p.skill) + 0.03)
		if afford(s, int(p.wage)):
			money(s, day, "Wages: " + str(OpenPeople.FOLK[k].name), -int(p.wage))
			p.morale = clampf(float(p.morale) + 2.0, 0.0, 100.0)
			like(s, k, 1.5, 0.0)
		else:
			unpaid.append(k)
			p.morale = float(p.morale) - 30.0
			like(s, k, -12.0, 0.1)
	for k in unpaid:
		if float(s.folk[k].morale) < 25.0:
			s.folk[k].crew = false
			events.append(["quit", k])
	if not unpaid.is_empty():
		events.append(["unpaid", ", ".join(unpaid.map(func(k): return str(OpenPeople.FOLK[k].name)))])
	events.append(["evening", ""])


static func _morning(s: Dictionary, _day: int, weather: int, events: Array) -> void:
	for k in s.price:
		s.price[k] = lerpf(float(s.price[k]), float(OpenWorks.MATERIALS[k][1]) * (1.0 if s.works.street.st != "done" else 0.88) * (0.82 if str(s.flags.get("scales", "")) == "deal" else 1.0), 0.5)
	if s.flags.has("bread"):
		for k in crew(s): s.folk[k].morale = clampf(float(s.folk[k].morale) + 4.0, 0.0, 100.0)
	if s.works.floor.st == "done" and s.works.floor.grade != "poor" and int(s.orders) < 6:
		s.orders += 1
	events.append(["morning", str(weather)])
