class_name Neighbourhood
extends RefCounted

# Only stable numbers and strings travel through the save. Building order is
# shared with the renderer, including old saves with already fitted floors.
# One address for each home on the Frontera map. Later commissions
# outside the town are accounted for in bulk, without growing the save.
const ADDRESSES := 36
const LOCAL_LIMIT := 100
const FAMILIES := ["Marta","Tomas","Elin","Bran","Nell","Adel","Ruth","Fenn","Perrin","Iris","Dara","Basil"]
const DISCOVERIES := {
	"clay":["pub",Vector2(-3,7.5),"Collect sealing clay","A sealed hearth resists rain. Javier says the mud is an improvement on your boots."],
	"plans":["cross",Vector2(-4,-3),"Recover a mason’s notebook","A staggered joint saves timber. Material upgrades now cost 2 silver less."],
	"cart":["lane",Vector2(6,4),"Unstick a delivery cart","The carter owes you a trip. One extra floor per working day."]
}

static func prepare(e: Dictionary) -> void:
	if e.has("district"): return
	e.district = {"homes":[],"found":{},"fault":"","repaired":{},"quips":{},"training":"","bonus":0}
	if e.done.has("orders"): register(e,int(e.floors+e.orders))

static func register(e: Dictionary, total: int) -> void:
	var homes: Array = e.district.homes
	while homes.size() < mini(total,LOCAL_LIMIT):
		var i := homes.size()
		var family: String = FAMILIES[i%FAMILIES.size()]
		if i >= FAMILIES.size(): family += " "+["Hill","Vale","Brook","Reed","Dale","West","Holt","Moss"][floori(i/float(FAMILIES.size()))-1]
		var kind := "A" if i < int(e.get("sale",{}).get("a",0)) else "B"
		homes.append({"family":family,"address":i%ADDRESSES+1,"room":1+floori(i/float(ADDRESSES)),"type":kind,"warm":i<int(e.floors),"day":-1})

static func milestone(e: Dictionary) -> int:
	var n := int(e.floors)
	if e.debt <= 0: return 3
	if n >= 6 or e.trust >= 15: return 2
	return 1 if e.done.has("ondol") else 0

static func finish(e: Dictionary, key: String) -> void:
	prepare(e)
	if key == "orders":
		register(e,int(e.orders))
		# The demonstration wins the first customer immediately. Never bill twice.
		deliver(e,1,int(e.last_day))
	if key == "warrant" and e.orders > 0: deliver(e,1,int(e.last_day))

static func deliver(e: Dictionary, amount: int, day: int) -> void:
	var jobs := mini(amount,int(e.orders))
	if jobs <= 0: return
	register(e,int(e.floors+e.orders))
	for i in range(int(e.floors),mini(int(e.floors)+jobs,LOCAL_LIMIT)):
		var home: Dictionary = e.district.homes[i]
		home.warm = true
		home.day = day
	e.orders -= jobs
	e.floors += jobs
	Game.Estate.transact(e,Game.Estate.floor_receipts(e,jobs),8*jobs,3*jobs)

static func storm(e: Dictionary) -> void:
	var d: Dictionary = e.district
	if d.fault != "" or d.get("training","") == "Weatherproof joints": return
	for key in ["ondol","avenue"]:
		if not e.done.has(key) or d.repaired.has(key): continue
		if key == "ondol" and d.found.has("clay"): continue
		var score := int(e.works.get(key,{}).get("score",90))
		if score >= 80: continue
		d.fault = key
		EstateLife.remember(e,"rain_"+key,-2,"Rain seeped into the hearth." if key == "ondol" else "The ditch overflowed. The carts are waiting.")
		return

static func repair(e: Dictionary) -> void:
	var key: String = e.district.fault
	if key == "": return
	e.district.repaired[key] = true
	e.district.fault = ""
	EstateLife.remember(e,"repair_"+key,4,"The hearth is dry again." if key == "ondol" else "The carts are moving again.")

static func capacity(e: Dictionary, base: int) -> int:
	if base <= 0 or e.district.fault == "avenue": return 0
	var n := base + int(e.district.found.has("cart")) + int(e.district.bonus)
	if e.district.get("training","") == "Batch cutting": n += 1
	if e.district.fault == "ondol": n -= 1
	if e.get("works",{}).get("ondol",{}).get("hours",0) > 22: n -= 1
	return maxi(1,n)

static func discover(e: Dictionary, key: String) -> void:
	if e.district.found.has(key) or not DISCOVERIES.has(key): return
	e.district.found[key] = true
	if key == "cart": EstateLife.remember(e,"cart_rescue",3,"He pushed a cart out of the mud himself.")
	if key == "clay" and e.district.fault == "ondol": repair(e)
