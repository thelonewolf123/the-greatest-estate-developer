extends SimSystem

# Balances are gameplay values in silver. Contract deposits fund mandatory
# projects even if the player has spent every available coin on debt.
#
# A step is [action, text, where, count, hint]. `where` is metres along the
# site's axis (z for the Ondol, x elsewhere), an [x, z] pair, or a list of
# pairs, one per repetition. `count` repeats the step (one board, one trench
# each press); `hint` is the line under the prompt that says what to do.
const ONDOL_BOARDS := [[0,-2.2],[0,-1.32],[0,-.44],[0,.44],[0,1.32],[0,2.2]]
const PLANS := {
	"contract":[["stake","Sign the publican’s order",0,1,"Lloyd’s signature. The publican’s is already there, somehow."]],
	"ondol":[
		["stake","Chalk the flue lines",[0,1.5],1,"Mark where the hot air will run under the floor."],
		["attack","Dig the heating channels",[0,0],3,"Swing the shovel at the chalk lines. Three trenches."],
		["stake","Ask Javier to cut the floorboards",[0,-2],1,"Javier’s sword is sharper than any saw. Don’t tell him that."],
		["stake","Lay a floorboard",ONDOL_BOARDS,6,"Javier stacked the boards. Set each one over the channels."],
		["stake","Seal the edges and light the firebox",[1.52,1.4],1,"Clay the seams, then light the stove under the floor."]],
	"avenue":[["skill","Survey the road grade",-7],["burst","Call Ppodong to cut the roadbed",0],["stake","Assign the soldiers to lay stone",6],["stake","Inspect the drainage ditch",10]],
	"crew":[["stake","Sign twelve workers onto the payroll",0]],
	"shield":[["skill","Scan the rock ahead",-4],["burst","Send Bangul through the seam",0],["stake","Direct Javier to cut steel segments",3],["stake","Brace the tunnel and inspect the lining",6]]
}
static func plan(key: String) -> Array:
	if PLANS.has(key):
		# The novel renames the steps of the shared jobs to match the book
		# (quest "plan_labels": [[label, hint], ...]); positions stay.
		var qi := Data.quest_index(key)
		var labels: Array = Data.quests[qi].get("plan_labels", []) if qi >= 0 else []
		# ...and may add steps of its own after them ("plan_extra", same form as "plan").
		var extra: Array = Data.quests[qi].get("plan_extra", []) if qi >= 0 else []
		if labels.is_empty() and extra.is_empty(): return PLANS[key]
		var out := []
		for k in PLANS[key].size():
			var s: Array = (PLANS[key][k] as Array).duplicate()
			if k < labels.size():
				s[1] = str(labels[k][0])
				if s.size() > 4 and (labels[k] as Array).size() > 1: s[4] = str(labels[k][1])
			out.append(s)
		if key == "ondol" and Game.mode == "novel" and Sim.world != null:
			var layout: Dictionary = Sim.world.flags.get("estate",{}).get("works",{}).get(key,{}).get("design",{})
			var channels := 3+int(layout.get("spacing",1))
			var points := []
			for n in channels:
				points.append([lerpf(-.8,.8,n/float(channels-1)),1.2 if n%2 == 0 else -1.2])
			out[1][2] = points
			out[1][3] = channels
			out[4][2] = [[1.52,.9],[1.52,1.4]]
			out[4][3] = 2
			if int(Sim.world.flags.get("estate",{}).get("count",0)) == 0:
				out[4][1] = "Remove the nest from the chimney"
				out[4][4] = "Clear the smoke outlet before lighting a test fire."
		out.append_array(extra)
		return out
	var i := Data.quest_index(key)
	return Data.quests[i].get("plan",[]) if i >= 0 else []


const MATERIALS := {"ondol":"Clay, flagstones and timber","avenue":"Gravel and dressed stone","shield":"Steel lining and braces"}
const COST := {"ondol":18,"avenue":45,"shield":60}

func _init() -> void:
	id = "estate"
	cadence = 1

static func prepare(w: SimWorld, index: int) -> void:
	if w.flags.has("estate"):
		if Game.mode == "novel":
			EstateLife.prepare(w.flags.estate)
			Neighbourhood.prepare(w.flags.estate)
		w.flags.estate.merge({"floors":0,"coal":0,"count":0})
		return
	# Import narrative progress once. Keep the clock, RNG and weather.
	w.flags.erase("settlement")
	# Preserve retired records for old saves, outside active simulation stores.
	if not w.stores.is_empty():
		var archived := {}
		for k in w.stores.keys():
			if k in ["citizens","items","containers","sites","fields","jobs","workshops","trees","channels","forage"]:
				archived[k] = w.stores[k]
				w.stores.erase(k)
		if not archived.is_empty(): w.flags.retired_colony = archived
	var e := {"cash":30,"debt":1200,"sales":0,"expenses":0,"wages":0,"paid":0,
		"floors":0,"coal":0,"orders":0,"workers":0,"soldiers":0,"builders":0,"stage":0,"remaining":0,
		"last_day":w.clock.day(),"done":{},"active":"","delivery":"","shift":"","count":0}
	w.flags.estate = e
	if Game.mode == "novel":
		EstateLife.prepare(e)
		Neighbourhood.prepare(e)
	for i in mini(index,Data.quests.size()):
		var key := str(Data.quests[i].id)
		if COST.has(key): deliver(e,key)
		finish(e,key)

## How many times a step repeats.
static func step_count(step: Array) -> int:
	return int(step[3]) if step.size() > 3 else 1


## Hint line under a step's prompt.
static func step_hint(step: Array) -> String:
	return str(step[4]) if step.size() > 4 else ""


## A step's offset from the site centre for repetition `i`, as [x, z].
static func step_offset(key: String, step: Array, i: int) -> Vector2:
	var at = step[2]
	if at is Array and not at.is_empty() and at[0] is Array:
		var pick: Array = at[clampi(i, 0, at.size() - 1)]
		return Vector2(float(pick[0]), float(pick[1]))
	if at is Array:
		return Vector2(float(at[0]), float(at[1]))
	return Vector2(0, float(at)) if key == "ondol" else Vector2(float(at), 0)


static func transact(e: Dictionary, income: int, cost: int, wage := 0) -> void:
	e.cash += income-cost-wage
	e.sales += income
	e.expenses += cost
	e.wages += wage

static func deliver(e: Dictionary, key: String) -> void:
	if e.active == key: return
	e.active = key
	e.delivery = MATERIALS[key]
	transact(e,0,COST[key])

static func finish(e: Dictionary, key: String) -> void:
	if e.done.has(key): return
	e.done[key] = true
	if Game.mode == "novel":
		EstateLife.prepare(e)
		EstateLife.reward(e,key)
	e.stage = 0
	e.count = 0
	e.remaining = 0
	e.active = ""
	e.delivery = ""
	match key:
		"contract": transact(e,12,0)
		"ondol": transact(e,4,0)
		"orders":
			if Game.mode == "novel":
				if not e.has("sale"): e.sale = EstateLife.quote(e,1,1)
				e.orders = e.sale.signed
				e.advance = e.sale.get("advance",0)
				transact(e,e.sale.deposit,e.sale.cost)
			else:
				e.orders = 6
				transact(e,120,0)
		"safety":
			if Game.mode == "novel": e.soldiers = 80
		"duel":
			if Game.mode != "novel": e.soldiers = 30
		"avenue": transact(e,0,0,15)
		"debtor":
			e.cash += 240
			e.recovered = 240
		"crew":
			e.workers = 12
			e.builders = 6
			transact(e,0,0,24)
		"shield": transact(e,0,0,12)
		"friends":
			e.workers += 120
			if Game.mode == "novel" and e.orders > 0:
				e.builders = 6 if e.trust >= 15 else 3
		"terms":
			e.partial_payments = true
			e.debt = maxi(0, int(e.debt) - 240)
		"ceremony": e.farmland = true
		"river": e.polluted = true
		"flow": e.polluted = false
	if Game.mode == "novel": Neighbourhood.finish(e,key)

static func spendable(e: Dictionary) -> int:
	var reserve := 0
	if Game.mode == "novel":
		# Keep a contingency for a failed test and optional material upgrades.
		for work in EstateLife.WORKS:
			if not e.done.has(work) and not e.get("works",{}).get(work,{}).has("score"):
				reserve += 8
	for k in COST:
		if not e.done.has(k) and e.active != k: reserve += int(COST[k])
	if Game.mode != "novel" and not e.done.has("crew"): reserve += 24
	if not e.done.has("avenue"): reserve += 15
	if not e.done.has("shield"): reserve += 12
	return maxi(0,int(e.cash)-reserve)

static func repay(e: Dictionary) -> void:
	var amount := mini(100,mini(spendable(e),int(e.debt)))
	e.cash -= amount
	e.debt -= amount
	e.paid += amount

static func floor_receipts(e: Dictionary, jobs: int) -> int:
	var gross := jobs*int(e.get("sale",{}).get("unit",20))
	# Retain enough of each final instalment to meet payroll and materials.
	var offset := mini(int(e.get("advance",0)),maxi(0,gross-11*jobs))
	if offset: e.advance -= offset
	return gross-offset

func tick(w: SimWorld) -> void:
	var e: Dictionary = w.flags.estate
	if e.remaining > 0: e.remaining -= 1
	if w.clock.tick % 50 != 0: return
	if Game.mode == "novel" and WeatherSystem.raining(w): Neighbourhood.storm(e)
	var hour := w.clock.hour()
	e.shift = "On shift" if hour >= 7 and hour < 18 else "Off shift"
	var day := w.clock.day()
	if day <= e.last_day or hour < 7: return
	e.last_day = day
	if Game.mode == "novel" and e.done.has("safety") and not e.done.has("friends"):
		Neighbourhood.deliver(e,Neighbourhood.capacity(e,3 if e.trust >= 10 else 2),day)
	if e.workers == 0: return
	# The mine stays closed through the rescue. Idle miners lay floors.
	var miners := int(e.workers-e.builders) if e.done.has("friends" if Game.mode == "novel" else "return") else 0
	if Game.mode == "novel":
		Neighbourhood.deliver(e,Neighbourhood.capacity(e,int((e.workers-miners)/3)),day)
		e.coal += miners
		transact(e,5*miners,0,miners)
		if e.done.has("avenue"):
			e.orders += clampi(2+int(e.trust/15.0),0,5)
			Neighbourhood.register(e,int(e.orders+e.floors))
		return
	var jobs := mini(int(e.orders),int((e.workers-miners)/3))
	e.floors += jobs
	e.coal += miners
	e.orders -= jobs
	transact(e,floor_receipts(e,jobs)+5*miners,8*jobs,3*jobs+miners)
	if e.done.has("avenue"): e.orders += clampi(2+int(e.get("trust",0)/15.0),0,5)
