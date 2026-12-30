class_name EstateLife
extends RefCounted

const WORKS := {"ondol":"floor", "avenue":"street", "span":"bridge"}
const START := {"ondol":0, "avenue":2, "span":1}
const SAFE := {
	"floor":{"spacing":1,"slab":1,"firebox":0,"joists":1,"bed":1},
	"street":{"width":1,"base":1,"surface":1,"drain":2,"culvert":1},
	"bridge":{"piers":1,"build":2,"footing":2,"height":2,"width":1,"nose":1}
}

static func prepare(e: Dictionary) -> void:
	if e.has("trust"): return
	e.trust = 0
	e.works = {}
	e.history = {}
	if e.done.has("safety"): e.soldiers = 80
	for key in e.done: reward(e,key)

static func remember(e: Dictionary, id: String, points: int, line: String) -> void:
	if e.history.has(id): return
	e.trust = clampi(e.trust + points,-100,100)
	e.history[id] = {"line":line,"change":points}

static func reward(e: Dictionary, key: String) -> void:
	match key:
		"escape": remember(e,key,15,"The miners came home. He was the last one out.")
		"avenue": remember(e,key,3,"The road crew took home a fair wage.")
		"ondol": remember(e,key,5,"The publican’s room stayed warm all night.")
		"orders":
			if e.get("sale",{}).get("price",1) == 2:
				remember(e,key,-5,"My neighbour had to sell a hen for that floor.")
	if key in WORKS and e.works.get(key,{}).get("score",0) >= 85:
		remember(e,key+"_fine",5,"The %s passed with flying colours." % WORKS[key])

# Store each decision against its scene so a replay cannot change the outcome.
const CHOICES := {
	"mouse":{"praise":[-2,"He left the knight under a hamster. The children loved it."],
		"shrink":[3,"He shrank the beast before the guards panicked."]},
	"quarry":{"lecture":[3,"He kept his bargain with Javier even after the stone was cut."],
		"leverage":[-3,"Even a knight has to bargain for a decent night’s sleep."]}
}

static func decision(e: Dictionary, scene: String, answer: String) -> void:
	var result: Array = CHOICES.get(scene,{}).get(answer,[])
	if not result.is_empty(): remember(e,"choice_"+scene,result[0],result[1])

static func test(kind: String, design: Dictionary) -> Dictionary:
	var facts := {"nest_cleared":true}
	for f in OpenWorks.FINDINGS[kind]: facts[f] = true
	return OpenWorks.analyse(kind,design,facts)

static func quote(e: Dictionary, price: int, show: int) -> Dictionary:
	var quality := int(e.works.get("ondol",{}).get("score",75))
	var signed := clampi(89 + int((quality-80)*0.5) + int((e.trust-5)/2.0) + [6,0,-19][price] + [-12,0][show],30,100)
	var a := roundi(signed*32.0/89)
	# A small order book needs a larger deposit to fund the next works.
	# Collect it against the outstanding balance, never as additional revenue.
	var deposit: int = signed*[1,2,3][price]
	var advance := maxi(0,156-deposit)
	return {"price":price,"show":show,"signed":signed,"a":a,"b":signed-a,
		"deposit":deposit+advance,"advance":advance,"unit":[15,20,25][price],"cost":show*8}

static func summary(e: Dictionary) -> String:
	var s: Dictionary = e.get("sale",{})
	if s.is_empty(): return "The neighbours queue to sign."
	return "%d of 100 signed · %d Type A, %d Type B · %d silver after expenses" % [s.signed,s.a,s.b,s.deposit-s.cost]
