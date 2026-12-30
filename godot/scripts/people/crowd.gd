class_name Crowd
extends Node3D
## The people of Frontera with no name in the story: they keep the stalls and shop at them, carry, sweep,
## stand about talking, chase each other and go home. How many are about follows the hour, the weather and
## how far the barony has come (chapter 1: people hurry out of Lloyd's way; chapter 4: a hundred gather to
## look; chapter 51: the centre bustles every morning).
##
## Near Lloyd they are whole people; further off FarCrowd draws them. The story can put somebody among them:
##   var a := Crowd.here.asker("widow", {"kind": "oldwoman"}, at, "IdleFolded", "Talk to the widow")
##   a.use.interacted.connect(...); a.beckon(true); a.say("Young master, a word?"); a.leave()
## and gather onlookers: Crowd.here.gather("ondol", at, 40) ... Crowd.here.disperse("ondol")

static var here: Crowd

const NEAR := 17.0                        ## whole people this close
const WHOLE := 14                         ## and no more than so many of them at once
const WAKE := 85.0                        ## a quarter lives while Lloyd is this near
const PACE := 1.34
const SPEECH := 11.0

## Quarters of the town: middle, and how many people belong there.
const QUARTERS := {
	"market": [Vector3(-48, 6, 45), {"seller": 13, "shopper": 22, "idler": 30, "porter": 6, "sweeper": 2, "child": 7, "elder": 4, "stroller": 22, "guard": 2}],
	"high": [Vector3(22, 6, -34), {"stroller": 6, "idler": 5, "porter": 2, "sweeper": 1, "guard": 2}],
	"row": [Vector3(-22, 6, -34), {"stroller": 4, "idler": 3, "porter": 1}],
	"west": [Vector3(-282, 9, -130), {"stroller": 4, "idler": 4, "sweeper": 1, "child": 2}],
}
## Everyone who sells something, from data/world/market.json: {"at", "seller": [[x, z, yaw]], "buyers": [[x, z, yaw]], ...}
static var STALLS: Array = TownDressing.market().filter(func(q: Dictionary) -> bool: return q.has("sells"))
## Places where people stop to talk: [quarter, x, z, how many fit]
const RINGS := [["market", -51.8, 13.4, 4], ["market", -44.4, 13.2, 3], ["market", -46.2, 25.4, 4], ["market", -52.8, 22.0, 3], ["market", -54.0, 34.2, 3], ["market", -43.5, 36.4, 3], ["market", -51.2, 42.6, 3], ["market", -45.2, 49.0, 3], ["market", -51.4, 54.4, 4], ["market", -44.8, 59.8, 3], ["market", -51.8, 62.0, 3], ["market", -45.2, 69.0, 4], ["market", -51.0, 72.8, 3], ["market", -45.4, 78.6, 3], ["market", -34.0, 22.6, 3],
	["high", 19.6, -61.0, 4], ["high", 25.0, -40.0, 3], ["high", 19.0, -14.0, 3], ["high", 30.4, -70.8, 3], ["row", -23.6, -50.0, 3], ["row", -20.4, -24.0, 3], ["west", -288.0, -127.6, 4], ["west", -272.0, -132.4, 3]]
## Where a walk leads: [quarter, x, z]
const SIGHTS := [["market", -48.6, 84.0], ["market", -47.0, 60.0], ["market", -50.0, 40.0], ["market", -56.0, 27.0], ["market", -40.0, 21.0], ["market", -26.0, 24.6], ["market", -48.4, 12.6], ["market", -4.0, 23.4], ["market", -46.0, 72.0],
	["high", 22.0, -74.0], ["high", 24.4, -52.0], ["high", 20.0, -30.0], ["high", 23.6, -8.0], ["high", 22.0, 14.0], ["high", 40.0, -66.0], ["high", 4.0, -65.0], ["row", -24.0, -62.0], ["row", -20.6, -36.0], ["row", -23.8, -8.0], ["row", -22.0, 14.0], ["row", -40.0, -22.0],
	["west", -262.0, -130.0], ["west", -276.0, -128.0], ["west", -300.0, -131.0], ["west", -318.0, -129.0]]
## What porters move: [quarter, from, to, what]
const LOADS := [["market", [-38.4, 27.4], [-54.0, 18.6], "crate_carrots"], ["market", [-58.6, 81.4], [-46.4, 11.6], "crate"], ["market", [-60.0, 22.6], [-41.8, 48.8], "crate_cabbages"], ["market", [-46.8, 11.8], [-54.2, 66.8], "crate"], ["market", [-42.8, 83.4], [-54.0, 49.0], "crate"],
	["high", [7.6, -63.6], [22.0, -80.0], "crate"], ["high", [24.0, 12.0], [20.0, -62.0], "crate_cabbages"], ["row", [-34.0, -65.0], [-22.6, -20.0], "crate"]]
## Doorsteps to sweep: [quarter, x, z]
const STEPS := [["market", -45.4, 11.6], ["market", -54.8, 57.6], ["market", -41.0, 36.0], ["market", -41.2, 69.4], ["high", 18.4, -44.0], ["west", -284.0, -126.8]]
const BENCHES := [[-52.4, 29.6, PI], [-43.6, 29.6, PI]]
## How full the streets are, hour by hour.
const HOURS := [.03, .02, .02, .02, .05, .16, .42, .72, .94, 1.0, 1.0, .98, .92, .88, .92, .95, .95, .90, .74, .50, .34, .22, .12, .06]

## Things people say as Lloyd goes by, by how far the novel has come: [from chapter, lines].
const HEARD_AFTER := {3:"contract",4:"ondol",8:"safety",14:"duel",20:"avenue",26:"escape",33:"friends",44:"hamang",50:"ceremony"}
const TALK := [
	[1, ["Eyes down. He's sober. That's worse.", "Get the children in.", "Is he walking straight? He's walking straight!", "Not my stall, not my stall, not my stall...", "Three tables, five chairs. I counted what was left."]],
	[3, ["He's digging. Behind the tavern. With a shovel!", "They say he's burying the drink.", "It's a tunnel. He's leaving. Let him dig, I say.", "He was laying flat stones and talking to them.", "The master's son has mud on him. By choice."]],
	[4, ["A floor that's warm! I put my cheek on it.", "My mother slept through. First time since autumn.", "He'll do ours by the week's end. Wood's on us.", "I went in to laugh and came out with my shoes off.", "Is it still him? He said please."]],
	[8, ["They gave him soldiers. And they're digging.", "Straw hats with chin straps. He calls it safety.", "I'd not be late for that young man's roll call.", "There's a hamster. It's bigger than the barn. Don't ask me."]],
	[14, ["He put Sir Neumann on the ground with a shovel!", "I bet against him. Everybody bet against him.", "A knight's a knight, but a shovel's a shovel.", "Six years I've been scared of the wrong one."]],
	[20, ["It's a canal.", "It's an ice rink, for the winter.", "My cousin says it's a road. For what? We don't go anywhere.", "Ten days' rain, and I walked it in my house shoes."]],
	[26, ["Black stone that burns all night. I don't miss the axe.", "Ants! Big as calves! And he went back in.", "He came out last. He sent the men out first."]],
	[33, ["Orcs in the market, and very polite ones.", "One of them asked me how much I can lift.", "They pay in iron and ask for more vegetables."]],
	[44, ["He's going to dry the swamp. With a hippo.", "I put my name down for a field. A field!", "Read the small print, my wife said. It was very small."]],
	[50, ["Good morning, young master!", "My boy wants to be an engineer. He's bought a rope.", "I've an uncle in the next barony. He wrote to ask if there's room.", "You'd not know the place. I'd not know him."]],
]


## Where the novel says a crowd gathers: quest -> [middle or place, how many, how far out they start, where the
## middle of the crowd stands as seen from the middle, how much of the circle].
const GATHERINGS := {
	"ondol": [Vector3(-48, 6, 10.6), 18, 2.6, 0.0, PI * .95],                  # chapter 3: they come to see him dig
	"orders": ["lane", 100, 5.2, PI, TAU * .84],                               # chapter 4: at least a hundred
	"challenge": ["court", 14, 4.4, 0.0, PI * 1.2],                            # chapter 9: before witnesses
	"duel": ["yard", 70, 9.5, 0.0, TAU * .9],                                  # chapter 15: nearly everyone
	"migration": ["farm", 26, 5.0, 0.0, PI * 1.3],                             # chapter 48: the register
	"ceremony": ["marez", 40, 6.0, 0.0, PI * 1.3],                             # chapter 49
	"flow": ["filter", 24, 5.5, 0.0, PI * 1.2],                                # chapter 55: the first clear cup
}


class Member:
	extends RefCounted
	var root: Node3D
	var who := ""
	var body := ""
	var kind := "man"
	var role := ""
	var quarter := ""
	var shade := -1                       ## colours in the far crowd
	var model: CreatureModel
	var feet: Ways.Walker
	var out := false                      ## in the street
	var steps: Array = []                 ## what they have still to do
	var clip := "Idle"
	var left := 0.0                       ## seconds of this step left
	var t := 0.0                          ## metres walked, or seconds spent on the clip
	var pace := PACE
	var speed := 0.0
	var mark := Vector3.INF               ## where they were when they last got anywhere
	var trail: Array[Vector3] = []
	var sample_in := 0.0
	var held_up := 0.0                    ## seconds since then
	var goal := Vector3.INF
	var face := INF
	var seat := Vector3.INF
	var load_ := ""                       ## what they carry
	var held: Node3D
	var ring := -1
	var stall := -1
	var home := Vector3.INF
	var whole := false                    ## drawn as a whole person just now
	var leader: Member
	var asks: Asker
	var event := ""
	var tie: Node3D                       ## goes where this goes: the carter at his donkey, a child on shoulders
	var place := Transform3D.IDENTITY     ## and where on it
	var friend: Member                    ## who they stand next to, among onlookers


## Somebody the story has put in the street.
class Asker:
	extends Node3D
	var use: Interactable
	var tag: Label3D
	var id := ""
	var member: Member
	var _mark: Label3D
	var _calls := 0.0
	var beckoning := false

	## A mark over the head, a look at Lloyd and now and then a wave.
	func beckon(on: bool) -> void:
		beckoning = on
		_mark.visible = on

	func say(text: String) -> void:
		Crowd.here._say(member, text)

	func leave() -> void:
		if Crowd.here: Crowd.here._dismiss(self)


var far: FarCrowd
var level := 0.0                          ## how busy it is just now, 0 to 1
var members: Array[Member] = []
var _askers := {}
var _events := {}                         ## gatherings: id -> [middle, members]
var _rings: Array = []                    ## who stands in each: [members, whose turn, seconds left]
var _beat := 0.0
var _turn := 0
var _hush := 6.0
var _bubble: Label3D
var _bubble_left := 0.0
var _bubble_of: Member
var _awake := {}
var _hour := -1.0
var _rng := RandomNumberGenerator.new()
var _town: Node
var spent := 0                            ## microseconds, for tests
var fresh := false                        ## the market has just been filled: nobody saw it empty
var cart: DonkeyCart
var strays: Strays
var seats: Array[WindowSeat] = []
var _placed := false


func _enter_tree() -> void:
	here = self
	if Game.mode == "novel": Events.project_worked.connect(_on_work)


func _exit_tree() -> void:
	if here == self: here = null


func _ready() -> void:
	name = "Crowd"
	physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	_rng.seed = 20117
	far = FarCrowd.new()
	add_child(far)
	for r in RINGS: _rings.append([[], 0, 0.0])
	_bubble = Label3D.new()
	_bubble.font_size = 46
	_bubble.pixel_size = .0023
	_bubble.outline_size = 12
	_bubble.modulate = Color("fff3d6")
	_bubble.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	_bubble.width = 620
	_bubble.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_bubble.vertical_alignment = VERTICAL_ALIGNMENT_BOTTOM
	_bubble.visible = false
	add_child(_bubble)
	cart = DonkeyCart.new()
	add_child(cart)
	strays = Strays.new()
	add_child(strays)
	var n := 0
	for q: String in QUARTERS:
		for role: String in QUARTERS[q][1]:
			for i in int(QUARTERS[q][1][role]):
				members.append(_make(q, role, n))
				n += 1


# --- who they are ---------------------------------------------------------------------

func _make(quarter: String, role: String, n: int) -> Member:
	var m := Member.new()
	m.quarter = quarter
	m.role = role
	var kinds: Array = {"seller": ["man", "woman", "stout", "woman", "oldman", "man", "stout"], "shopper": ["woman", "woman", "man", "woman", "oldwoman", "woman", "stout"], "porter": ["man"], "sweeper": ["woman", "oldman"], "child": ["child"],
		"elder": ["oldman", "oldwoman"], "guard": ["guard"], "idler": ["man", "woman", "man", "stout", "woman"], "stroller": ["woman", "man", "man", "woman", "oldman"]}[role]
	m.kind = kinds[n % kinds.size()]
	var fix := {}
	if role == "seller" and m.kind == "man": fix.body = "man_tradesman"
	if role == "seller" and m.kind == "stout": fix.body = "stout_tradesman" if n % 2 else "stout_merchant"
	if role == "child": fix.height = [1.02, 1.12, 1.24, 1.16, 1.31][n % 5]
	_dress(m, People.passerby(500 + n * 7, m.kind, fix))
	_join(m)
	return m


func _dress(m: Member, who: String) -> void:
	m.who = who
	var made: Array = People.cast()[who].get("parts", [])
	if made.size(): m.body = str(People.stand_in(made)[0]).trim_prefix("body_")


func _join(m: Member) -> void:
	if m.root == null: m.root = Node3D.new()
	m.root.name = "Townsperson%d" % members.size() if m.root.name == "" else m.root.name
	m.root.visible = false
	add_child(m.root)
	if Ways.here: m.feet = Ways.join(m.root, .28 if m.kind != "child" else .2, true)


## The whole person, made when they are first needed.
func _body(m: Member) -> void:
	m.model = CreatureModel.new()
	m.root.add_child(m.model)
	m.model.setup(m.who, 0.0)
	if m.model.figure: m.model.figure.face.names = []
	_hold(m)


# --- the running of the street ---------------------------------------------------------------

func _busy() -> float:
	var h := Sim.world.clock.hour_f()
	var a: float = HOURS[int(h) % 24]
	var v := lerpf(a, HOURS[(int(h) + 1) % 24], h - floorf(h))
	if WeatherSystem.raining(Sim.world): v *= .34
	return v * _grown()


## The barony fills up as Lloyd's work goes on.
func _grown() -> float:
	if Game.open_mode() and Game.state.has("open"):
		var w: Dictionary = Game.state.open.works
		return .34 + (.14 if w.floor.st == "done" else 0.0) + (.26 if w.street.st == "done" else 0.0) + (.2 if w.bridge.st == "done" else 0.0)
	if Game.mode == "novel": return .7 + .3 * clampf(chapter() / 48.0, 0.0, 1.0)
	return .75


## The chapter of the book Lloyd is in.
func chapter() -> int:
	if Game.mode != "novel" or Game.story == null or not Game.story.has_method("current"): return 6
	if Game.story.current().is_empty() and Sim.world.flags.estate.done.has("devil"): return 56
	return int(Game.story.current().get("source_chapter", 1))


var following_until := 0.0

func _on_work(id: String, stage: int, count: int, at: Vector3) -> void:
	var steps: Array = Game.Estate.plan(id)
	if stage >= steps.size(): return
	if steps[stage][0] == "attack" and count == 0: react("dig",at)
	elif id == "ondol" and stage == 2: react("sword",at)
	elif stage == steps.size()-1 and count == Game.Estate.step_count(steps[stage])-1:
		if id in ["orders","avenue","ondol","span","escape","flow"]:
			react("complain" if Sim.world.flags.estate.get("sale",{}).get("price",1) == 2 and id == "orders" else "cheer",at)

func react(event: String, at: Vector3) -> void:
	if Game.mode != "novel" or not Ways.here: return
	if event == "summon": following_until = 9.0
	var spoken := false
	var n := 0
	for m in members:
		if not m.out or m.asks or m.tie or not m.feet or m.load_ != "": continue
		var d := m.root.global_position-at
		if d.length() > (6.0 if event == "dig" else 16.0): continue
		var pose := "Clap"
		var line := "He pulled it off!"
		var steps := []
		match event:
			"summon":
				if m.role == "seller":
					line = "Keep that enormous tail out of the cart lane!"
					pose = "ShakeHead"
				else:
					if m.event == "" and d.length() > 5.0: steps.append(["go",at+d.normalized()*4.5,2.1])
					line = "Look at those cheeks!"
					pose = "Point"
			"dig":
				if m.event == "": steps.append(["go",at+d.normalized()*6.5,3.5])
				pose = "ShakeHead"
				line = "Mind the edge!"
			"sword":
				pose = "Laugh"
				line = "The most expensive saw in the kingdom!"
			"complain":
				pose = "ShakeHead"
				line = "At that price I’ll sleep in the oven." if Game.story.current().get("id","") == "orders" else "Is that meant to wobble?"
		if not spoken and m.whole:
			_say(m,line)
			spoken = true
		if m.role != "seller": _free_of(m)
		steps.append(["do",pose,2.8,at])
		m.steps = steps
		_next(m)
		n += 1
		if n >= 24: break

func _follow(me: Vector3) -> void:
	for m in members:
		if not m.out or m.role != "child" or m.tie or not m.feet: continue
		var d := m.root.global_position-me
		if d.length() < 3.5 or d.length() > 14: continue
		_free_of(m)
		m.steps = [["go",me+d.normalized()*2.8,2.7],["do","Point",1.2,me]]
		_next(m)

static func gossip(done: Dictionary) -> Array:
	var lines: Array = TALK[0][1]
	for row in TALK:
		if done.has(HEARD_AFTER.get(row[0],"")): lines = row[1]
	return lines

func _process(delta: float) -> void:
	if Sim.world == null or Game.player == null or not is_instance_valid(Game.player) or Ways.here == null: return
	var began := Time.get_ticks_usec()
	for m in members:                          # the town is built before anybody can walk
		if m.feet == null: m.feet = Ways.join(m.root, .28 if m.kind != "child" else .2, true)
	var me: Vector3 = Game.player.global_position
	var h := Sim.world.clock.hour_f()
	var jumped := _hour >= 0.0 and absf(angle_difference(h / 24.0 * TAU, _hour / 24.0 * TAU)) > TAU / 24.0
	_hour = h
	level = _busy()
	fresh = false
	for q: String in QUARTERS:
		var near: bool = QUARTERS[q][0].distance_to(me) < (WAKE if not _awake.get(q, false) else WAKE + 12.0) and me.y < Game.height_at(me.x, me.z) + 30.0
		if near and (not _awake.get(q, false) or (jumped and QUARTERS[q][0].distance_to(me) > 0.0)):
			_awake[q] = true
			_fill(q)
			fresh = fresh or q == "market"
		elif not near and _awake.get(q, false):
			_awake[q] = false
			for m in members:
				if m.quarter == q and m.event == "" and m.asks == null: _gone(m)
	following_until -= delta
	_beat -= delta
	if _beat <= 0.0:
		_beat = .7
		_adjust()
		_choose_whole(me)
		_story()
		if following_until > 0: _follow(me)
		Ways.here.dread = clampf(.85 - float(Sim.world.flags.estate.get("trust",0))*.055,0.0,1.0) if Game.mode == "novel" else 0.0
	_talk(delta)
	_speech(delta, me)
	if not _placed:
		_placed = true
		seats = WindowSeat.all(self)
	cart.tick(delta, me)
	strays.tick(delta, me)
	for s in seats: s.tick(delta, me)
	far.begin()
	for m in members:
		if m.out: _tick(m, delta, me)
	far.finish()
	spent += Time.get_ticks_usec() - began


## Everyone who should be about, already busy: nobody sees them arrive.
func _fill(q: String) -> void:
	for m in members:
		if m.quarter == q and m.event == "" and m.asks == null: _gone(m)
	for m in members:
		if m.quarter != q or m.event != "" or m.asks != null or not _wanted(m): continue
		_appear(m)


func _appear(m: Member) -> void:
	m.out = true
	m.steps = _plan(m)
	m.left = 0.0
	# Skip to the first thing they do, somewhere on it.
	for i in 6:
		if m.steps.is_empty(): break
		var s: Array = m.steps[0]
		if s[0] == "go":
			m.feet.claim = Vector3.INF
			var at := Ways.room(s[1], 3.0, m.root)
			m.feet.put(_ground(at))
			m.steps.pop_front()
			if m.steps.size() and m.steps[0][0] == "go" and _rng.randf() < .8: break
		elif s[0] in ["do", "sit"]:
			_next(m)
			m.left *= _rng.randf_range(.2, 1.0)
			if m.seat != Vector3.INF: m.root.global_position = _ground(m.seat)
			break
		else: _next(m)
	if m.face != INF: m.root.rotation.y = m.face
	m.t = _rng.randf() * 6.0
	m.root.visible = true


func _gone(m: Member) -> void:
	_free_of(m)
	m.out = false
	m.steps = []
	m.root.visible = false
	m.feet.halt()
	Ways.here._unsettle(m.feet)
	m.feet.claim = Vector3.INF
	if m.feet.body: m.feet.body.collision_layer = 0
	_load(m, "")


func _free_of(m: Member) -> void:
	if m.ring >= 0: _rings[m.ring][0].erase(m)
	m.ring = -1
	m.stall = -1
	m.seat = Vector3.INF
	m.leader = null


## Is this one of the people who are out at this hour?
func _wanted(m: Member) -> bool:
	var h := Sim.world.clock.hour_f()
	var wet := WeatherSystem.raining(Sim.world)
	match m.role:
		"seller": return h >= 6.4 and h < 18.6 and _nth(m) < ceili(13.0 * minf(1.0, _grown() + .3))
		"child": return h >= 7.5 and h < 19.0 and not wet and _nth(m) < ceili(5.0 * _grown())
		"guard": return true
		"elder": return h >= 8.0 and h < 18.0 and not wet
		"sweeper": return h >= 6.0 and h < 17.0 and not wet
	var all := 0
	for r in ["shopper", "idler", "porter", "stroller"]: all += int(QUARTERS[m.quarter][1].get(r, 0))
	# Mix the roles, so that a thin street still has some of each.
	var turn := (_nth(m) + .5) / maxf(1.0, float(QUARTERS[m.quarter][1][m.role]))
	return turn < level + (.04 if m.role == "stroller" else 0.0)


func _nth(m: Member) -> int:
	var n := 0
	for o in members:
		if o == m: return n
		if o.quarter == m.quarter and o.role == m.role: n += 1
	return n


## One person at a time comes out of a door or goes home.
func _adjust() -> void:
	for i in 12:
		_turn = (_turn + 1) % members.size()
		var m := members[_turn]
		if m.event != "" or m.asks != null or not _awake.get(m.quarter, false): continue
		var want := _wanted(m)
		if want and not m.out:
			m.out = true
			var door := _door(m)
			m.feet.put(_ground(door[0]))
			m.root.visible = true
			m.steps = [["go", door[1]]] + _plan(m)
			m.left = 0.0
			return
		if not want and m.out and not (m.steps.size() and m.steps[-1][0] == "in"):
			var door := _door(m)
			if m.role != "seller" and m.clip != "Walk" and m.left > 4.0: m.left = _rng.randf_range(.5, 4.0)
			m.steps = [["go", door[1]], ["go", door[0]], ["in"]]
			return


## A front door near the place: [a step inside, a step outside].
func _door(m: Member) -> Array:
	var mid: Vector3 = QUARTERS[m.quarter][0]
	var list: Array = Game.world.meta.buildings
	var got: Array = []
	for i in list.size():
		var b: Array = list[i]
		if b[0] in ["manor", "hut", "lodge", "tower"]: continue
		if Vector2(b[1] - mid.x, b[2] - mid.z).length() < 46.0: got.append(b)
	if got.is_empty(): return [mid, mid]
	var b: Array = got[(members.find(m) * 7 + int(_hour)) % got.size()]
	var t := Transform3D(Basis(Vector3.UP, float(b[5] if b.size() > 5 else 0) * PI / 2), Vector3(b[1], Game.height_at(b[1], b[2]), b[2]))
	return [t * Vector3(0, 0, b[4] * .5 - 1.3), t * Vector3(0, 0, b[4] * .5 + 1.9)]


# --- what they do ------------------------------------------------------------------------------

## Steps: ["go", where, pace], ["do", clip, seconds, yaw or point], ["take", what], ["leave"], ["in"]
func _plan(m: Member) -> Array:
	_free_of(m)
	var wet := WeatherSystem.raining(Sim.world)
	match m.role:
		"seller":
			var i := _nth(m) % STALLS.size()
			var s: Dictionary = STALLS[i]
			m.stall = i
			var at: Array = s.seller[_rng.randi() % s.seller.size()]
			var does: Array = s.get("doing", ["Idle", "IdleFolded", "Talk", "Idle", "Wave", "IdleCrossed"])
			return [["go", Vector3(at[0], 6, at[1])], ["do", does[_rng.randi() % does.size()], _rng.randf_range(6, 16), float(at[2])]]
		"shopper":
			if wet and _rng.randf() < .6: return _walk_somewhere(m)
			var out := []
			for k in 2 + _rng.randi() % 2:
				var s: Dictionary = _pick(STALLS, func(x: Dictionary) -> Vector3: return Vector3(x.at[0], 6, x.at[1]))
				var at: Array = s.buyers[_rng.randi() % s.buyers.size()]
				out.append(["go", Vector3(at[0], 6, at[1])])
				out.append(["do", "Idle", _rng.randf_range(3, 8), float(at[2])])
				out.append(["do", ["Talk", "Think", "Point", "Nod"][_rng.randi() % 4], _rng.randf_range(3, 6), float(at[2])])
				out.append(["do", ["Give", "PickUp"][_rng.randi() % 2], 2.0, float(at[2])])
			if _rng.randf() < .5: out.append_array(_chat(m))
			else: out.append_array(_walk_somewhere(m))
			return out
		"idler":
			if _rng.randf() < .22: return _walk_somewhere(m) + _chat(m)
			return _chat(m)
		"elder":
			var n := _nth(m)
			var b: Array = BENCHES[(n / 2) % BENCHES.size()]
			if m.quarter == "market" and n < 4:
				var at := Transform3D(Basis(Vector3.UP, b[2]), Vector3(b[0], 6, b[1]))
				var seat := at * Vector3(-.38 if n % 2 else .38, 0, .06)
				return [["go", at * Vector3(-.42 if n % 2 else .42, 0, .72)], ["sit", seat, _rng.randf_range(60, 140), b[2]], ["rise", at * Vector3(-.42 if n % 2 else .42, 0, .72)]] + _walk_somewhere(m)
			return _chat(m)
		"porter":
			var runs := LOADS.filter(func(l): return l[0] == m.quarter)
			var l: Array = runs[(_nth(m) + _rng.randi() % 2 * 2) % runs.size()]
			return [["go", Vector3(l[1][0], 6, l[1][1])], ["do", "PickUp", 1.5, INF], ["take", l[3]], ["go", Vector3(l[2][0], 6, l[2][1]), 1.12], ["do", "PickUp", 1.4, INF], ["leave"], ["do", ["Idle", "TouchFace", "Talk"][_rng.randi() % 3], _rng.randf_range(2, 7), INF]]
		"sweeper":
			var spots := STEPS.filter(func(s): return s[0] == m.quarter)
			var s: Array = spots[(_nth(m) + _rng.randi() % 2) % spots.size()]
			var out := [["take", "Broom"]]
			for k in 4: out += [["go", Vector3(s[1] + _rng.randf_range(-1.6, 1.6), 6, s[2] + _rng.randf_range(-.7, .7))], ["do", "Sweep", _rng.randf_range(8, 15), _rng.randf() * TAU]]
			return out + [["do", "Idle", 5.0, INF]]
		"child": return _play(m)
		"guard":
			var night := _hour > 21.0 or _hour < 5.5
			var beat := SIGHTS.filter(func(s): return s[0] == m.quarter)
			var s: Array = beat[(_nth(m) * 3 + _rng.randi() % 3) % beat.size()]
			return [["go", Vector3(s[1], 6, s[2]), 1.15], ["do", "IdleHilt" if not night else "Idle", _rng.randf_range(10, 30), _rng.randf() * TAU]]
		_:
			# In the morning they go to the fields with their tools, in the evening they come back.
			if m.kind == "man" and (_hour < 8.5 or _hour > 17.0) and m.quarter == "market" and _nth(m) % 2 == 1:
				var out := [["take", "Shovel"], ["go", Vector3(-47 + _nth(m) * .4, 6, 84)], ["go", Vector3(-48, 6, 97)], ["in"]]
				if _hour > 17.0: out = [["take", "Shovel"], ["go", Vector3(-46, 6, 72)], ["go", Vector3(-48.0, 6, 12.4)], ["do", "Talk", 8.0, INF], ["in"]]
				return out
			return _walk_somewhere(m) + ([] if _rng.randf() < .5 else _chat(m))


func _walk_somewhere(m: Member) -> Array:
	var spots := SIGHTS.filter(func(s): return s[0] == m.quarter)
	if _rng.randf() < .12: spots = SIGHTS.filter(func(s): return s[0] != "west" and m.quarter != "west" or s[0] == m.quarter)
	var s: Array = _pick(spots, func(x: Array) -> Vector3: return Vector3(x[1], 6, x[2])) if _rng.randf() < .6 else spots[_rng.randi() % spots.size()]
	var pace := PACE * _rng.randf_range(.86, 1.1) * (1.5 if WeatherSystem.raining(Sim.world) and not m.kind in ["oldman", "oldwoman"] else 1.0)
	if m.kind in ["oldman", "oldwoman"]: pace *= .62
	return [["go", Vector3(s[1] + _rng.randf_range(-1.6, 1.6), 6, s[2] + _rng.randf_range(-1.4, 1.4)), pace], ["do", "Idle", _rng.randf_range(1.5, 7), INF]]


func _close(p: Vector3) -> float:
	return .7 * clampf(1.0 - p.distance_to(Game.player.global_position) / 34.0, 0.0, 1.0)


## One of a few, nearer ones more often.
func _pick(list: Array, at: Callable) -> Variant:
	var best: Variant = list[0]
	var score := -1.0
	for one in list:
		var s := _rng.randf() + _close(at.call(one))
		if s > score:
			score = s
			best = one
	return best


func _chat(m: Member) -> Array:
	var best := -1
	var score := -1.0
	for i in RINGS.size():
		var r: Array = RINGS[i]
		var n: int = _rings[i][0].size()
		if r[0] != m.quarter or n >= int(r[3]): continue
		# Rather join somebody than stand alone; and rather where Lloyd can see it.
		var s: float = _rng.randf() + (.9 if n in [1, 2] else 0.0) + _close(Vector3(r[1], 6, r[2]))
		if s > score:
			score = s
			best = i
	if best < 0: return _walk_somewhere(m)
	_rings[best][0].append(m)
	m.ring = best
	var r: Array = RINGS[best]
	var a: float = (_rings[best][0].find(m) + best * .37) * TAU / int(r[3])
	var mid := Vector3(r[1], 6, r[2])
	return [["go", mid + Vector3(sin(a), 0, cos(a)) * (.58 + .12 * int(r[3]))], ["do", "chat", _rng.randf_range(25, 70), mid]]


## Tag, round the square: one runs, the others are after them.
func _play(m: Member) -> Array:
	var n := _nth(m)
	var mid := Vector3(-48, 6, 33) if m.quarter == "market" else Vector3(-280, 9, -130)
	if n == 0 or m.quarter != "market":
		var out := []
		for k in 5: out.append(["go", mid + Vector3(_rng.randf_range(-3.6, 3.6), 0, _rng.randf_range(-13, 13)), 2.9])
		return out + [["do", ["Laugh", "Cheer", "Idle"][_rng.randi() % 3], _rng.randf_range(3, 7), INF]]
	for o in members:
		if o.role == "child" and o.quarter == m.quarter and _nth(o) == n - 1 and o.out: m.leader = o
	return [["after", _rng.randf_range(12, 22), 2.6 + .12 * n], ["do", ["Laugh", "Idle", "Cheer"][_rng.randi() % 3], _rng.randf_range(2, 6), INF]]


func _next(m: Member) -> void:
	if m.steps.is_empty():
		if m.event != "": m.steps = _watch(m)
		elif m.asks: m.steps = [["do", m.asks.get_meta("doing"), 30.0, m.asks.get_meta("yaw")]]
		else: m.steps = _plan(m)
	if m.steps.is_empty(): return
	var s: Array = m.steps.pop_front()
	m.goal = Vector3.INF
	m.seat = Vector3.INF
	m.left = 0.0
	m.feet.claim = Vector3.INF
	match s[0]:
		"go":
			m.goal = _ground(Ways.room(_ground(s[1]), 3.0, m.root) if m.root.global_position.distance_to(s[1]) < 45.0 else s[1])
			if m.goal.distance_to(m.root.global_position) < .5:       # near enough
				_next(m)
				return
			m.feet.claim = m.goal
			# Keep the movement sample when a blocked walker changes goals.
			if m.mark == Vector3.INF: m.mark = m.root.global_position
			m.pace = float(s[2]) if s.size() > 2 else PACE * (.62 if m.kind in ["oldman", "oldwoman"] else 1.0)
			m.left = 90.0
		"after":
			m.left = float(s[1])
			m.pace = float(s[2])
			m.goal = m.root.global_position
		"do", "sit":
			m.left = float(s[2])
			m.t = _rng.randf() * 5.0
			m.clip = str(s[1]) if s[0] == "do" else ("Sit" if _nth(m) % 2 else "SitTalk")
			if s[0] == "sit": m.seat = s[1]
			m.face = INF
			if s[3] is Vector3:
				var d: Vector3 = s[3] - m.root.global_position
				m.face = atan2(d.x, d.z)
			elif s[3] != INF: m.face = float(s[3])
		"rise":
			m.left = .8
			m.clip = "StandUp"
			m.seat = s[1]
		"take": _load(m, str(s[1]))
		"leave": _load(m, "")
		"in": _gone(m)


# --- the hands ------------------------------------------------------------------------------------

func _load(m: Member, what: String) -> void:
	m.load_ = what
	_hold(m)


func _hold(m: Member) -> void:
	if m.held and is_instance_valid(m.held): m.held.queue_free()
	m.held = null
	if m.model == null or m.model.figure == null or m.load_ == "": return
	var sk := m.model.figure.skeleton
	if m.load_ in ["Broom", "Shovel"]:
		var both := Node3D.new()
		var tool_ := Hands.thing(m.load_)
		sk.add_child(both)
		both.add_child(tool_)
		var grip := Holding.new()
		grip.tool_ = tool_
		grip.player = m.model.figure.player
		sk.add_child(grip)
		both.tree_exited.connect(func() -> void: if is_instance_valid(grip): grip.queue_free())
		m.held = both
		return
	var hook := BoneAttachment3D.new()
	hook.bone_name = "chest"
	sk.add_child(hook)
	var rest := sk.get_bone_global_rest(sk.find_bone("chest"))
	var box := MeshInstance3D.new()
	box.mesh = EstateSkin.mesh(m.load_)
	box.material_override = EstateSkin.material()
	hook.add_child(box)
	box.transform = rest.affine_inverse() * Transform3D(Basis(Vector3.UP, 0.0), Vector3(0, .845, .40))
	m.held = hook


# --- one person, one frame ---------------------------------------------------------------------------

func _ground(p: Vector3) -> Vector3:
	if _town == null and Game.open_mode(): _town = get_tree().get_first_node_in_group("open_town")
	return Vector3(p.x, _town.surface(p.x, p.z) if _town else Game.height_at(p.x, p.z), p.z)


func _tick(m: Member, delta: float, me: Vector3) -> void:
	m.left -= delta
	var clip := m.clip
	if m.tie:
		if not is_instance_valid(m.tie): m.out = false; return
		m.root.global_transform = m.tie.global_transform * m.place
		m.t += delta * (m.speed if clip == "Walk" else 1.0)
		_draw(m, clip)
		return
	if m.leader and m.goal != Vector3.INF:
		if not m.leader.out or m.left <= 0.0: m.leader = null; m.goal = Vector3.INF; m.left = 0.0
		else:
			m.goal = m.leader.root.global_position - m.leader.root.global_basis.z * 1.1
			if m.leader.feet.stands and m.goal.distance_to(m.root.global_position) < 1.5: m.goal = m.root.global_position
	if m.goal != Vector3.INF:
		var was := m.root.global_position
		var at := _ground(m.feet.step(m.goal, m.pace, delta))
		m.root.global_position = at
		var v := m.feet.vel
		var fast := v.length()
		m.speed = lerpf(m.speed, Vector2(at.x - was.x, at.z - was.z).length() / maxf(delta, .001), 1.0 - exp(-7.0 * delta))
		m.t += Vector2(at.x - was.x, at.z - was.z).length()
		if fast > .12: m.root.rotation.y = lerp_angle(m.root.rotation.y, atan2(v.x, v.z), minf(1.0, delta * 7.0))
		# Shuffling to and fro is not getting anywhere: stand still, then think of something else to do.
		if m.mark.distance_squared_to(at) > .2:
			m.mark = at
			m.held_up = 0.0
		else: m.held_up += delta
		var moving := m.speed > (.24 if m.clip in ["Walk", "Run", "CarryWalk"] else .4) and m.held_up < .9
		if m.load_ != "" and not m.load_ in ["Broom", "Shovel"]: clip = "CarryWalk" if moving else "Carry"
		else: clip = ("Run" if fast > 2.1 else "Walk") if moving else "Idle"
		m.clip = clip
		# Catch walkers oscillating between two clear points around the same obstacle.
		m.sample_in -= delta
		if m.sample_in <= 0:
			m.sample_in = .4
			m.trail.append(at)
			if m.trail.size() > 6: m.trail.pop_front()
		if m.held_up > 1.7 or (m.trail.size() == 6 and m.trail.front().distance_to(at) < .85):
			# Let cross traffic through, then find a clear spot beside the route.
			var side := (m.goal-at).cross(Vector3.UP).normalized()
			var clear := Ways.room(_ground(at+side*1.6),2.0,m.root)
			m.leader = null
			m.steps.push_front(["go",clear,1.45])
			clip = "Idle"
			m.steps.push_front(["do","Idle",.65,INF])
			_next(m)
		elif not m.leader and (m.feet.there or m.left <= 0.0): _next(m)
	else:
		m.held_up = 0.0
		m.mark = Vector3.INF
		m.trail.clear()
		if not m.feet.stands: m.feet.halt()
		m.t += delta
		if m.seat != Vector3.INF: m.root.global_position = m.root.global_position.lerp(_ground(m.seat), 1.0 - exp(-4.0 * delta))
		else: m.root.global_position = m.feet.make_way(delta)
		if clip == "chat": clip = _chatting(m)
		if m.face != INF: m.root.rotation.y = lerp_angle(m.root.rotation.y, m.face, 1.0 - exp(-5.0 * delta))
		if m.asks and m.asks.beckoning and m.root.global_position.distance_to(me) < 12.0:
			m.root.rotation.y = lerp_angle(m.root.rotation.y, atan2(me.x - m.root.global_position.x, me.z - m.root.global_position.z), 1.0 - exp(-4.0 * delta))
		if m.left <= 0.0: _next(m)
	if m.out: _draw(m, clip)


func _draw(m: Member, clip: String) -> void:
	if m.whole and m.model:
		if m.model.has_anim(clip): m.model.play([clip, "Idle"])
	else:
		var tall := float(People.cast()[m.who].height) / float(People.parts()["body_" + m.body].height)
		var place := Transform3D(m.root.global_basis.scaled(Vector3.ONE * tall), m.root.global_position)
		var plain := _afar(clip)
		if plain == "Talk" and m.role == "onlooker" and absi(hash(m.who)) % 3: plain = "Idle"      # one in three talks with the hands
		far.show_one(m.body, place, plain, m.t, _shade(m))
		if m.load_ != "" and not m.load_ in ["Broom", "Shovel"]: far.show_load(m.load_, place * Transform3D(Basis.IDENTITY, Vector3(0, .845, .40)))


func _shade(m: Member) -> int:
	if m.shade < 0: m.shade = far.colours(m.who)
	return m.shade


func _afar(clip: String) -> String:
	match clip:
		"Walk", "Run", "CarryWalk", "Talk", "Sweep", "Work", "IdleCrossed": return clip
		"Sit", "SitTalk": return "Sit"
		"Carry": return "CarryWalk"
		"Laugh", "Cheer", "Wave", "Give", "Talk_2", "Talk_3": return "Talk"
		"PickUp", "Hammer": return "Work"
	return "Idle"


## The nearest are whole people.
func _choose_whole(me: Vector3) -> void:
	var cam := get_viewport().get_camera_3d()
	var from := cam.global_position if cam else me
	var near: Array = []
	for m in members:
		if m.out:
			var d := m.root.global_position.distance_to(from) - (1.5 if m.whole else 0.0) - (6.0 if m.asks else 0.0)
			if d < (NEAR if FarCrowd.has(m.body) else 60.0): near.append([d, m])
		elif m.whole: _show(m, false)
	near.sort_custom(func(a, b): return a[0] < b[0])
	var made := 0
	for i in near.size():
		if i == WHOLE - 1 and near.slice(0, WHOLE).any(func(r): return r[1].model == null): _beat = .3      # still arriving: the rest soon
		var m: Member = near[i][1]
		var whole := i < WHOLE
		if whole and m.model == null:
			if made >= 2: whole = false
			else:
				_body(m)
				made += 1
		if whole != m.whole: _show(m, whole)
	for m in members:
		if m.whole and not near.any(func(r): return r[1] == m): _show(m, false)


func _show(m: Member, whole: bool) -> void:
	m.whole = whole
	if m.model:
		m.model.visible = whole
		m.model.process_mode = Node.PROCESS_MODE_INHERIT if whole else Node.PROCESS_MODE_DISABLED
	if m.feet.body: m.feet.body.collision_layer = Ways.PEOPLE if whole and (m.tie == null or m.role == "carter") else 0


# --- talk ------------------------------------------------------------------------------------------

func _talk(delta: float) -> void:
	for r: Array in _rings:
		if r[0].size() < 2: continue
		r[2] -= delta
		if r[2] <= 0.0:
			r[1] = (int(r[1]) + 1 + _rng.randi() % maxi(1, r[0].size() - 1)) % r[0].size()
			r[2] = _rng.randf_range(3.0, 7.0)
			var who: Member = r[0][r[1]]
			if who.whole and who.model.figure: who.model.figure.face.speak("x".repeat(int(r[2] * 14.0)))
			for o: Member in r[0]:
				if o.whole and o.model.figure: o.model.figure.gaze.target = (r[0][(r[1] + 1) % r[0].size()] if o == who else who).root


func _chatting(m: Member) -> String:
	if m.ring < 0: return "Idle"
	var r: Array = _rings[m.ring]
	var i: int = r[0].find(m)
	if r[0].size() < 2: return "Idle"
	if i == int(r[1]): return ["Talk", "Talk_2", "Talk_3"][(i + m.ring) % 3]
	return "Listen" if (i + m.ring) % 2 else "Idle"


func _say(m: Member, text: String) -> void:
	_bubble_of = m
	_bubble.text = text
	_bubble_left = 1.8 + text.length() * .055
	_bubble.visible = true
	if m.whole and m.model.figure: m.model.figure.face.speak(text)


func _speech(delta: float, me: Vector3) -> void:
	_hush -= delta
	if _bubble_left > 0.0:
		_bubble_left -= delta
		if _bubble_left <= 0.0 or not _bubble_of.out or not is_instance_valid(_bubble_of.root): _bubble.visible = false; _bubble_left = 0.0
		else:
			_bubble.global_position = _bubble_of.root.global_position + Vector3.UP * (float(People.cast()[_bubble_of.who].height) + .34)
			_bubble.modulate.a = clampf(_bubble_left / .4, 0.0, 1.0)
			NPC.steady(_bubble, .0023, 3.0)
			if not NPC.clear_of_names(_bubble): _bubble.modulate.a = 0.0
			_bubble.outline_modulate.a = _bubble.modulate.a
	for id in _askers: _call(_askers[id], delta, me)
	if _hush > 0.0 or _bubble_left > 0.0 or Game.player.input_locked: return
	var sub := get_tree().get_first_node_in_group("subtitles")
	if sub and sub.has_method("is_busy") and sub.is_busy(): return
	var lines: Array = []
	if Game.mode == "novel":
		var e: Dictionary = Sim.world.flags.estate
		lines = gossip(e.done)
		if e.get("trust",0) < 0: lines = ["Get the price in writing first.", "Don’t let him promise you the moon."]
		if not e.get("history",{}).is_empty() and _rng.randf() < .45:
			lines = [e.history.values().back().line]
	elif not Game.open_mode():
		for row in TALK:
			if int(row[0]) <= chapter(): lines = row[1]
	if lines.is_empty(): return
	var near: Array = members.filter(func(m: Member) -> bool: return m.out and m.whole and m.asks == null and m.tie == null and m.role != "child" and m.root.global_position.distance_to(me) < 6.5)
	if near.is_empty(): return
	_hush = SPEECH + _rng.randf() * 9.0
	_say(near[_rng.randi() % near.size()], lines[_rng.randi() % lines.size()])


# --- the story's people -------------------------------------------------------------------------------

## Somebody with something to ask of Lloyd. `look`: a name from the cast ("mother"), or what to look like:
## {"kind": "man|woman|stout|oldman|oldwoman|child|guard", "n": any number, "top": "6b3a34", "low": ..., "hair": ...}.
## `doing` is the clip they stand there with. Add `yaw` to turn them. Returns the node to keep.
func asker(id: String, look: Variant, at: Vector3, doing := "Idle", prompt := "Talk", yaw := INF) -> Asker:
	if _askers.has(id): _dismiss(_askers[id])
	var a := Asker.new()
	a.name = "Asker_" + id
	a.id = id
	a.set_meta("doing", doing)
	a.set_meta("yaw", yaw)
	var m := Member.new()
	m.role = "asker"
	m.quarter = "market"
	m.asks = a
	a.member = m
	m.root = a
	if look is String: m.who = look
	else:
		m.kind = str(look.get("kind", "man"))
		var fix: Dictionary = look.duplicate()
		fix.erase("kind"); fix.erase("n")
		m.who = People.passerby(int(look.get("n", absi(hash(id)) % 900 + 2000)), m.kind, fix)
	_dress(m, m.who)
	_join(m)
	a.use = Interactable.new()
	a.use.prompt_text = prompt
	a.use.radius = 2.7
	a.use.position.y = .2
	a.add_child(a.use)
	a._mark = Label3D.new()
	a._mark.text = "!"
	a._mark.font_size = 96
	a._mark.pixel_size = .0011
	a._mark.fixed_size = true
	a._mark.no_depth_test = true
	a._mark.outline_size = 14
	a._mark.modulate = Color("#ffd24a")
	a._mark.billboard = BaseMaterial3D.BILLBOARD_ENABLED
	a._mark.position.y = float(People.cast()[m.who].height) + .62
	a._mark.visible = false
	a.add_child(a._mark)
	m.out = true
	m.feet.put(_ground(Ways.room(_ground(at), 3.0, a)))
	a.visible = true
	members.append(m)
	_askers[id] = a
	return a


func _dismiss(a: Asker) -> void:
	_askers.erase(a.id)
	members.erase(a.member)
	if _bubble_of == a.member: _bubble.visible = false; _bubble_left = 0.0
	a.queue_free()


func _call(a: Asker, delta: float, me: Vector3) -> void:
	if not a.beckoning: return
	a._mark.position.y = float(People.cast()[a.member.who].height) + .62 + sin(Time.get_ticks_msec() * .0032) * .06
	a._calls -= delta
	var d := a.global_position.distance_to(me)
	if a._calls <= 0.0 and d > 4.0 and d < 26.0 and a.member.whole:
		a._calls = 8.0
		a.member.clip = "Wave"
		a.member.t = 0.0
		a.member.left = 2.2


## Onlookers round something: `count` people in loose rows from `inner` metres out, over `arc` radians
## about the direction `yaw` (seen from the middle). They stay until `disperse`.
func gather(id: String, middle: Vector3, count: int, inner := 4.0, yaw := 0.0, arc := TAU) -> void:
	if _events.has(id): disperse(id)
	_events[id] = [middle, []]
	if cart.out and middle.distance_to(Vector3(-48, 6, 24)) < 34.0: cart.stop()      # no room for a cart in a crowd
	var made := 0
	var r := inner
	while made < count and r < inner + 14.0:
		var fits := maxi(1, int(arc * r / .82))
		for k in fits:
			if made >= count: break
			var a := yaw + (k + .5 - fits * .5) * arc / fits + _rng.randf_range(-.05, .05)
			var at := middle + Vector3(sin(a), 0, cos(a)) * (r + _rng.randf_range(-.22, .22))
			at = _ground(at)
			if not Ways.clear(at): continue
			var m := Member.new()
			m.role = "onlooker"
			m.quarter = ""
			m.event = id
			var n := absi(hash(id)) % 1000 + made * 3
			m.kind = ["man", "woman", "man", "woman", "stout", "oldman", "woman", "oldwoman", "child"][(n + made * 4) % 9]
			_dress(m, People.passerby(3000 + n, m.kind, {"height": 1.12 + .05 * (n % 5)} if m.kind == "child" else {}))
			_join(m)
			m.out = true
			m.feet.put(at)
			m.root.visible = true
			m.face = atan2(middle.x - at.x, middle.z - at.z)
			m.root.rotation.y = m.face
			members.append(m)
			if k and _events[id][1].size(): m.friend = _events[id][1][-1]
			_events[id][1].append(m)
			made += 1
			if m.kind == "man" and _rng.randf() < .24: _shoulders(id, m, n)
		r += .92


## A child up on its father's shoulders, holding on to his head.
func _shoulders(id: String, m: Member, n: int) -> void:
	var tall := float(People.cast()[m.who].height)
	var up := tied("up%d" % n, {"kind": "child", "n": 5000 + n, "height": 1.04}, m.root, Transform3D(Basis.IDENTITY, Vector3(0, tall * .82 - .13, .05)), "Sit")
	up.event = id
	m.friend = null
	_events[id][1].append(up)


func disperse(id: String) -> void:
	if not _events.has(id): return
	for m: Member in _events[id][1]:
		m.out = false
		if _bubble_of == m: _bubble.visible = false; _bubble_left = 0.0
		members.erase(m)
		m.root.queue_free()
	_events.erase(id)


## The crowds of the book, while their quest is on.
func _story() -> void:
	if Game.mode != "novel" or Game.story == null: return
	var quest := str(Game.story.current().get("id", ""))
	for id: String in GATHERINGS:
		if id == quest and not _events.has(id):
			var g: Array = GATHERINGS[id]
			var at: Vector3 = g[0] if g[0] is Vector3 else Game.world.place_position(g[0])
			gather(id, _ground(at), g[1], g[2], g[3], g[4])
		elif id != quest and _events.has(id): disperse(id)


## What onlookers do: mostly look, each in their own way; whisper to whoever is next to them, point, crane.
func _watch(m: Member) -> Array:
	var mid: Vector3 = _events[m.event][0]
	var to := mid - m.root.global_position
	var ahead := atan2(to.x, to.z)
	var n := absi(hash(m.who))
	if m.whole and m.model and m.model.figure: m.model.figure.gaze.target = null
	var luck := _rng.randf()
	if luck < .24 and m.friend and m.friend.out and m.friend.clip != "Talk_2":
		var o := m.friend
		var secs := _rng.randf_range(3.0, 6.5)
		if m.whole and m.model.figure: m.model.figure.gaze.target = o.root
		if m.whole and m.model.figure: m.model.figure.face.speak("x".repeat(int(secs * 13.0)))
		if o.whole and o.model.figure: o.model.figure.gaze.target = m.root
		var d := o.root.global_position - m.root.global_position
		o.steps = [["do", ["Listen", "Nod", "Laugh", "ShakeHead"][_rng.randi() % 4], secs * .8, atan2(-d.x, -d.z) + angle_difference(atan2(-d.x, -d.z), ahead) * .35]]
		o.left = minf(o.left, .3)
		return [["do", ["Talk_2", "Talk", "Talk_3"][n % 3], secs, atan2(d.x, d.z) + angle_difference(atan2(d.x, d.z), ahead) * .3]]
	if luck < .30: return [["do", "Point", 1.9, ahead]]
	if luck < .40:
		var one: Array = [["Laugh", 3.1], ["ShakeHead", 1.7], ["Nod", 1.3], ["TouchFace", 3.2], ["Shrug", 1.7], ["Clap", 2.4], ["Think", 4.0]][_rng.randi() % 7]
		return [["do", one[0], one[1], ahead + _rng.randf_range(-.2, .2)]]
	if luck < .52: return [["do", _stance(m, n), _rng.randf_range(2.0, 4.5), ahead + _rng.randf_range(.5, 1.1) * (1.0 if _rng.randf() < .5 else -1.0)]]
	return [["do", _stance(m, n), _rng.randf_range(4.0, 11.0), ahead + sin(n) * .28]]


## How somebody stands when they have nothing to do with their hands.
func _stance(m: Member, n: int) -> String:
	if m.kind in ["oldman", "oldwoman"]: return ["IdleOld", "Idle", "IdleFolded"][n % 3]
	if m.kind == "child": return ["Idle", "Idle_2", "IdleBehind"][n % 3]
	return ["Idle", "IdleCrossed", "Idle_2", "IdleBehind", "Idle", "TouchFace", "Idle_2", "IdleFolded"][n % 8]


# --- people tied to something ----------------------------------------------------------------------------

## Somebody who goes along with `to`, at `place` on it. They are drawn, and talk, like everyone else.
func tied(id: String, look: Variant, to: Node3D, place: Variant, clip := "Idle", yaw := 0.0) -> Member:
	var m := Member.new()
	m.role = id if id == "carter" else "tied"
	m.event = "tied"
	m.tie = to
	m.place = place if place is Transform3D else Transform3D(Basis(Vector3.UP, yaw), place)
	m.clip = clip
	if look is String: m.who = look
	else:
		m.kind = str(look.get("kind", "man"))
		var fix: Dictionary = look.duplicate()
		fix.erase("kind"); fix.erase("n")
		m.who = People.passerby(int(look.get("n", absi(hash(id)) % 900 + 4000)), m.kind, fix)
	_dress(m, m.who)
	_join(m)
	m.out = true
	m.root.visible = true
	members.append(m)
	return m


func away(m: Member) -> void:
	if m.whole: _show(m, false)
	m.out = false


## Is there one of the book's gatherings within `reach` of here?
func gathered(at: Vector3, reach: float) -> bool:
	for id in _events:
		if (_events[id][0] as Vector3).distance_to(at) < reach: return true
	return false


## The cart is coming: whoever this is, if they are standing about, steps out of its way.
func shoo(who: Node3D, from: Vector3, side: Vector3) -> void:
	for m in members:
		if m.root != who or m.asks or m.event != "" or m.goal != Vector3.INF: continue
		var s := signf((who.global_position - from).dot(side))
		if s == 0.0: s = 1.0
		var to := Ways.room(_ground(who.global_position + side * s * 1.9), 2.0, who)
		_free_of(m)
		m.steps = [["go", to, 1.7], ["do", "Idle", 2.0, INF]]
		m.left = 0.0
		return
