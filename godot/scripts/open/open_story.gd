class_name OpenStory
extends Story
## Runs the open-world slice: five main quests as a list of steps, the side
## quests (OpenSide), and every conversation. All lines are written for this
## mode. Steps live in Game.state.open.step by id, so a save resumes exactly.

const QUESTS := [
	["item", "Item Nineteen", "Somebody is carrying your bed. You are in it."],
	["floor", "Cold Feet", "The Copper Stag has a fire, a landlady, and a floor that eats toes."],
	["street", "The Street That Ate a Pig", "Market Street swallows carts. Three earlier streets are already down there."],
	["bridge", "Fifty-Eight Metres", "Farside is close enough to shout at and eleven miles to walk to."],
	["water", "High Water", "The river rises on day six. The instalment falls due on day seven."],
]

## [id, quest, objective, marker]. Marker: "" none, "folk:key", "pos:x,z",
## "javier", "work:floor" (the next job on that site), "site:floor".
const STEPS := [
	["wake", 0, "Look round the room and work out where you are", ""],
	["javier", 0, "Talk to the man at the top of the stairs", "javier"],
	["down", 0, "Go down the stairs, towards the arguing", "folk:pell"],
	["town", 1, "See the town for yourself. Somebody out there has a problem worth paying for", ""],
	["wat", 1, "Ask the old man by the fire what's wrong", "folk:wat"],
	["floor_look", 1, "Find out what's wrong with this floor", "site:floor"],
	["floor_draw", 1, "Draw up a warm floor at the table by the door", "desk:floor"],
	["floor_deal", 1, "Agree a price with Bettany", "folk:bettany"],
	["floor_hands", 1, "Find two pairs of hands in the square", "folk:dob"],
	["floor_build", 1, "Build the floor", "work:floor"],
	["floor_light", 1, "Light the firebox", "pos:-46.4,3.5"],
	["cart", 2, "Somebody on Market Street is swearing at a cart", "folk:garrick"],
	["street_look", 2, "Find out why the street eats carts", "site:street"],
	["street_money", 2, "See who'll pay for a street. Try the Guildhall", "folk:odile"],
	["street_draw", 2, "Draw the new street at the table by the square", "desk:street"],
	["street_build", 2, "Build Market Street", "work:street"],
	["street_open", 2, "Let Garrick try it", "folk:garrick"],
	["ferry", 3, "The post rider at the south gate has a bag she can't deliver", "folk:wenna"],
	["tobiah", 3, "Follow the track west to the river and find the ferryman", "folk:tobiah"],
	["bridge_look", 3, "Read the river before you draw anything", "site:bridge"],
	["bridge_draw", 3, "Draw the bridge at Tobiah's table", "desk:bridge"],
	["bridge_build", 3, "Build the bridge", "work:bridge"],
	["cross", 3, "Walk across, and say good morning to Farside", "folk:elspeth"],
	["calm", 4, "The sky looks wrong. Be ready by the evening of day six", "pos:-160,62"],
	["storm", 4, "Keep the driftwood off the bridge", "work:storm"],
	["after", 4, "Wait out the night", "pos:-160,62"],
	["pay", 4, "Put the instalment in Octavia Pell's hand", "folk:pell"],
	["done", 4, "Frontera is yours to improve", ""],
]

## Things to look at in the bedroom: [id, x, y, z, prompt, line].
const ROOM := [
	["mirror", 6.5, 9.6, -97.2, "Look in the mirror", "Good coat. Good hair. Somebody else's face, wearing an expression I'd cross the road to avoid. There's a tag on the frame. ITEM 22, CRACKED (PRIOR)."],
	["desk", 11.6, 9.6, -94.0, "Read the letters", "Forty-one letters, none of them opened. The top one says FINAL NOTICE. So does the next. They get shorter as they go, like a man running out of breath."],
	["window", 7.2, 9.6, -86.2, "Look out of the window", "Mud. A gate. A forge smoking out of its own front door. A cart stuck in the main street with three men giving it advice. Twenty roofs and not one gutter. Nobody designed this. That's the finding."],
	["boots", 7.8, 9.6, -99.0, "Examine the boots", "Good boots. Dried mud to the knee, and under that, older mud. You could date it, like a tree."],
	["wardrobe", 3.9, 9.6, -89.7, "Open the wardrobe", "ITEM 20. Nine coats and not a single account book. I've found the family's problem and it's hanging up."],
]

var folk: OpenFolk
var town: OpenTown
var javier: OpenCompanion
var site: OpenSite
var board: OpenBoard
var side: OpenSide
var fight: OpenFight
var estate: OpenEstate
var _last_choice := ""
var _nodes: Array[Node] = []
var _busy_until := 0.0
var _step_time := 0.0
var _pending_events: Array = []


func st() -> Dictionary:
	return Game.state.open


func _ready() -> void:
	Game.story = self
	process_mode = Node.PROCESS_MODE_PAUSABLE
	Events.dialogue_finished.connect(_on_dialogue_finished)
	Events.choice_made.connect(func(id: String) -> void: _last_choice = id)
	Events.dialogue_line_shown.connect(_on_line_shown)
	Events.enemy_killed.connect(func(kind: String, at: Vector3) -> void: side.on_kill(kind, at))


func start(new_game := false) -> void:
	_started = true
	folk = get_tree().get_first_node_in_group("open_folk")
	town = get_tree().get_first_node_in_group("open_town")
	javier = get_tree().get_first_node_in_group("open_companion")
	site = get_tree().get_first_node_in_group("open_site")
	board = get_tree().get_first_node_in_group("open_board")
	side = OpenSide.new()
	side.story = self
	add_child(side)
	fight = OpenFight.new()
	fight.story = self
	add_child(fight)
	folk.talked.connect(talk_to)
	javier.use.interacted.connect(func(_p: Node3D) -> void: _talk_javier())
	for sys in Sim._systems:
		if sys is OpenEstate:
			estate = sys
			estate.hour_passed.connect(func(d: int, h: int, ev: Array) -> void:
				for e in ev: _pending_events.append([d, h, e])
				side.on_hour(h))
	site.rebuild()
	if new_game:
		st().step = "wake"
		_opening()
	elif str(st().step) == "wake":
		_opening()
	else:
		_enter(str(st().step), true)
		javier.teleport(Game.player.global_position + Vector3(1.2, .2, 1.0))
	Events.quest_started.emit(current())


# --- the interface the HUD, journal and player expect ----------------------------------

func _row(id := "") -> Array:
	if id == "": id = str(st().step)
	for r in STEPS:
		if r[0] == id: return r
	return STEPS[STEPS.size() - 1]


func step_index(id: String) -> int:
	for i in STEPS.size():
		if STEPS[i][0] == id: return i
	return -1


func past(id: String) -> bool:
	return step_index(str(st().step)) > step_index(id)


func current() -> Dictionary:
	if not Game.state.has("open"):
		return {"id": "", "title": "", "objective": "", "type": "open"}
	var r := _row()
	return {"id": r[0], "title": QUESTS[r[1]][1], "objective": objective(), "type": "open", "chapter": -1}


## What to do next, with the side job touched last under it.
func objective() -> String:
	var t := main_objective()
	if side and side.now_line() != "": t += "\n\n" + side.now_line()
	if fight and fight.spar: t = "Javier's lesson: raise your sword as his comes down"
	return t


func main_objective() -> String:
	var r := _row()
	var t := str(r[2])
	match r[0]:
		"wake":
			t += "  (%d of 3)\nWalk with %s. %s looks closer at anything that glints" % [mini(3, _seen_in_room()), "the left stick" if Inputs.mode == "gamepad" else "WASD", Inputs.label("interact")]
		"town":
			t += "\n%s%s opens your book" % ["Hold Shift to run. " if Inputs.mode == "keyboard" else "", Inputs.label("journal")]
		"floor_look", "street_look", "bridge_look":
			var w := str(r[0]).get_slice("_", 0)
			t += "\n%d of %d things found. %s shows what the eye misses" % [found_count(w), OpenWorks.FINDINGS[w].size(), Inputs.prompt("skill", "Survey").replace(" Survey", "")]
		"floor_hands":
			t += "  (%d of 2)" % mini(2, OpenRules.crew(st()).size())
		"floor_build", "street_build", "bridge_build":
			var w := str(r[0]).get_slice("_", 0)
			t += "\n%d%% done, %d on the crew" % [roundi(OpenRules.fraction(st(), w) * 100), OpenRules.crew(st()).size()]
			var job: Dictionary = site.task() if site else {}
			if not job.is_empty(): t += "\n" + str(job.text)
			if OpenRules.crew(st()).is_empty(): t += "\nNobody is hired. Ask around the square"
			elif w != "floor": t += "\n%s lets time run faster" % Inputs.label("time_speed")
		"pay":
			t += "\n%d silver by eight in the evening on day %d. You have %d" % [int(st().get("instalment", 300)), int(st().get("due", 7)), int(st().cash)]
		"storm":
			t += "  (%d of 3)" % int(st().flags.get("logs", 0))
		"calm":
			t = t.replace("day six", "day %d" % int(st().storm)) + "\nThere's time for odd jobs. Javier hears things, and he can let the days go by"
		"done":
			if st().works.bridge.st == "broken": t += "\nThe bridge wants drawing again, at Tobiah's table"
			elif OpenRules.active_site(st()) != "": t += "\n%s: %d%%" % [OpenWorks.TITLES[OpenRules.active_site(st())], roundi(OpenRules.fraction(st(), OpenRules.active_site(st())) * 100)]
	return t


func marker() -> Vector3:
	if not Game.state.has("open") or folk == null: return Vector3.INF
	var m := str(_row()[3])
	if m == "": return Vector3.INF
	if m == "javier": return javier.global_position
	var bits := m.split(":")
	match bits[0]:
		"folk":
			if folk.actors.has(bits[1]): return folk.actors[bits[1]].global_position
		"pos":
			var p := bits[1].split(",")
			return Vector3(float(p[0]), Game.height_at(float(p[0]), float(p[1])), float(p[1]))
		"site": return site.nearest_finding(bits[1])
		"desk": return OpenSite.desk(bits[1])
		"work":
			var job := site.task()
			return job.at if job.has("at") else OpenSite.CENTRE.get(bits[1], Vector3(-168, 5, 60))
	return Vector3.INF


func project_step() -> Array: return []
func can_work(_action: String) -> bool: return false
func work_point() -> Vector3: return Vector3.INF
func work(action: String) -> bool:
	return action == "attack" and ((side != null and side.strike()) or (site != null and site.strike()))


# --- conversations ---------------------------------------------------------------------

## lines: [[speaker, text] or [speaker, text, [[id, reply], ...]]]. cb gets the
## id of the last choice made ("" if none).
func scene(lines: Array, cb := Callable(), focus: Node3D = null) -> void:
	var out := []
	for l in lines:
		var d := {"s": l[0], "t": l[1]}
		if l.size() > 2 and l[2] is Array:
			d.choices = l[2].map(func(c): return {"id": c[0], "text": c[1]})
		if l.size() > 2 and l[2] is String: d.bg = l[2]
		out.append(d)
	_last_choice = ""
	# Chatter still queued belongs to the walk here, not to this conversation.
	var sub := get_tree().get_first_node_in_group("subtitles") as Subtitles
	if sub: sub.drop()
	if focus and focus.global_position.distance_to(Game.player.global_position) > 14.0: focus = null      # not in the room
	if focus: _live_anchor = focus
	else: _live_anchor = javier
	folk.listening = (focus as OpenFolk.Actor).key if focus is OpenFolk.Actor else ""
	Events.scene_focus.emit(_live_anchor if focus else null)
	play_lines(out, null, func() -> void:
		_live_anchor = null
		folk.speaking = ""
		folk.listening = ""
		Events.scene_focus.emit(null)
		javier.talking = false
		if cb.is_valid(): cb.call(_last_choice))


func aside(lines: Array) -> void:
	var out := []
	for l in lines: out.append({"s": l[0], "t": l[1]})
	Events.subtitles_requested.emit(Data.resolve_lines(out))


func _on_line_shown(line: Dictionary) -> void:
	if _live_anchor == null or folk == null: return
	var who := str(line.get("speaker", ""))
	folk.speaking = ""
	if who == "Javier":
		Events.scene_focus.emit(javier)
		return
	for key in OpenPeople.FOLK:
		if str(OpenPeople.FOLK[key].name) == who:
			var a: Node3D = folk.actors[key]
			folk.speaking = key
			if a.visible and a.global_position.distance_to(Game.player.global_position) < 16.0: Events.scene_focus.emit(a)
			return


func like(key: String, amount: float) -> void:
	var before := OpenPeople.tier(OpenRules.opinion(st(), key))
	OpenRules.like(st(), key, amount)
	var after := OpenPeople.tier(OpenRules.opinion(st(), key))
	if after != before:
		Events.toast.emit("%s: %s" % [OpenPeople.FOLK[key].name, OpenPeople.TIERS[after][1]])


func pay(amount: int, what: String) -> void:
	OpenRules.money(st(), day(), what, amount)
	Events.toast.emit("%s%d silver  •  %s" % ["+" if amount >= 0 else "−", absi(amount), what])
	Events.sfx.emit("collect", Vector3.INF)


func day() -> int:
	return OpenEstate.day(Sim.world)


func hour() -> int:
	return Sim.world.clock.hour()


# --- steps ------------------------------------------------------------------------------

func go(id: String) -> void:
	var before := int(_row()[1])
	st().step = id
	_step_time = 0.0
	var now := int(_row()[1])
	if now != before:
		var q: Array = QUESTS[now]
		Events.quest_completed.emit({"id": QUESTS[before][0]})
		Events.sfx.emit("quest", Vector3.INF)
		Events.chapter_started.emit({"title": q[1], "subtitle": "Day %d" % day()})
	_enter(id)
	Events.quest_started.emit(current())
	Game.save()


func refresh_objective() -> void:
	Events.quest_progress.emit(current(), 0)


## What must be in the world while a step is current (also after a reload).
func _enter(id: String, resumed := false) -> void:
	for n in _nodes:
		if is_instance_valid(n): n.queue_free()
	_nodes.clear()
	match id:
		"wake": _room_things()
		"javier":
			javier.stand(Vector3(6.7, 9.7, -101.9), .46)
		"down":
			if Game.player.global_position.y > 8.0:
				javier.lead([Vector3(6.2, 9.6, -101.6), Vector3(3.9, 9.6, -103.6), Vector3(3.8, 7.8, -99.4), Vector3(3.8, 6.1, -94.0), Vector3(5.8, 6, -90.3), Vector3(13.4, 6, -90.2), Vector3(17.6, 6, -94.6)])
			else: javier.follow()
		"cart", "street_look", "street_money", "street_draw": _cart()
		"street_build", "street_open": _cart(true)
		"floor_look", "floor_draw": open_site("floor")
		"bridge_look", "bridge_draw": open_site("bridge")
	if id in ["street_look", "street_money", "street_draw"]: open_site("street")
	if id == "storm": side.storm()
	if not resumed:
		for job in OpenSide.JOBS:                 # a step can open up trouble elsewhere
			if side.available(job): side.build(job)
	if id in ["floor_draw", "street_draw", "bridge_draw"]: _net(id.get_slice("_", 0))
	if id == "calm" and day() >= int(st().storm) and not st().flags.has("flood_tested"):
		st().storm = day() + 1             # it came and went before there was a bridge to test
	rank_people()
	folk.send("bettany", "@-47.2,4.6,0.1" if id == "town" else "@-45.7,6.6,1.0" if id == "floor_deal" else "")
	if id in ["wake", "javier", "down"]: _family_table()
	else:
		for k in ["pell", "grummet", "baron", "baroness"]:
			if st().flags.has("at_" + k): folk.send(k, "")


## In a crowd, the person this step needs answers first.
func rank_people() -> void:
	var also: Array = side.wanted()
	for k in folk.actors: folk.actors[k].use.priority = 1 if str(_row()[3]) == "folk:" + k or k in also else 0


func open_site(w: String) -> void:
	if st().works[w].st == "none": st().works[w].st = "open"
	site.rebuild()


func _family_table() -> void:
	# In the aisle between the two long tables (benches end at x 19.8 and 24.2), facing
	# each other across it: nobody stands in a table or on a bench.
	folk.send("pell", "@23.4,-97.4,-1.6")
	folk.send("baron", "@20.6,-98.6,1.2")
	folk.send("baroness", "@20.5,-96.6,1.7")
	if str(st().step) != "wake": folk.send("grummet", "@23.3,-95.0,-1.8")


func _thing(at: Vector3, prompt: String, cb: Callable, hold := 0.0, radius := 2.1) -> Interactable:
	var i := Interactable.new()
	i.prompt_text = prompt
	i.radius = radius
	i.hold_time = hold
	i.require_facing = false
	add_child(i)
	i.global_position = at
	if cb.is_valid(): i.interacted.connect(func(_p: Node3D) -> void: cb.call())
	_nodes.append(i)
	return i


# --- quest 1: Item Nineteen ----------------------------------------------------------------

func _opening() -> void:
	Game.player.teleport(Vector3(10.6, 9.75, -96.6))
	Game.player.respawn_point = Vector3(22, 6.4, -80)
	Game.player.camera_rig.yaw = 0.6
	Game.player.camera_rig.pitch = -0.18
	javier.teleport(Vector3(6.7, 9.75, -101.9))
	javier.stand(Vector3(6.7, 9.7, -101.9), .46)
	folk.send("grummet", "work")
	st().flags["bed_carry"] = true
	folk.refresh()
	folk.place("grummet", Vector3(11.6, 9.6, -99.4), .4)
	_enter("wake")
	scene([
		["Lloyd (thought)", "Scraping. Someone is moving furniture, at an hour when nobody should own furniture.", "black"],
		["Lloyd (thought)", "The furniture is moving under me.", "black"],
		["Grummet", "Morning, m'lord. Don't get up. Well. Do."],
		["Lloyd", "Why is my bed walking?"],
		["Grummet", "Item nineteen. One bed, oak, occupied. I'll put it down a minute, you look like you need it."],
		["Lloyd (thought)", "I design drains for a living. I fell asleep on a set of drawings, four payments behind, under a ceiling that did not have a coat of arms on it."],
		["Lloyd (thought)", "Right. New site. First rule of a new site: walk round it before you open your mouth."],
	], func(_c: String) -> void:
		st().flags.erase("bed_carry")
		refresh_objective(), folk.actors.grummet)


func _seen_in_room() -> int:
	var n := 0
	for r in ROOM:
		if st().flags.has("saw_" + r[0]): n += 1
	return n


func _room_things() -> void:
	for r in ROOM:
		if st().flags.has("saw_" + r[0]): continue
		var at := Vector3(r[1], r[2], r[3])
		var i := _thing(at, r[4], Callable(), 0.0, 2.0)
		_nodes.append(_glint(at + Vector3.UP * 1.1))
		var mark: Node = _nodes[_nodes.size() - 1]
		i.interacted.connect(func(_p: Node3D) -> void:
			if st().flags.has("saw_" + r[0]): return
			st().flags["saw_" + r[0]] = true
			i.enabled = false
			mark.queue_free()
			aside([["Lloyd (thought)", r[5]]])
			refresh_objective())


static func glint_mesh() -> Mesh:
	var m := SphereMesh.new()       # four sides and one ring: a small diamond
	m.radius = .055
	m.height = .17
	m.radial_segments = 4
	m.rings = 1
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = Color("ffdf8f")
	mat.emission_enabled = true
	mat.emission = Color("ffc654")
	m.material = mat
	return m


func _glint(at: Vector3) -> MeshInstance3D:
	var g := MeshInstance3D.new()
	g.mesh = glint_mesh()
	add_child(g)
	g.global_position = at
	var tw := g.create_tween().set_loops()
	tw.tween_property(g, "scale", Vector3.ONE * 1.7, .8).set_trans(Tween.TRANS_SINE)
	tw.tween_property(g, "scale", Vector3.ONE * .8, .8).set_trans(Tween.TRANS_SINE)
	return g


func _javier_wakes() -> void:
	go("javier")
	aside([["Javier", "You're upright. Before noon. Shall I send for a physician, or a witness?"]])


func _talk_javier() -> void:
	if _dialogue_open(): return
	javier.talking = true
	if str(st().step) == "javier":
		scene([
			["Javier", "Javier, sir. Your knight. We've met. Daily, for eleven years."],
			["Lloyd", "I hit my head. Pretend I need reminding. What am I like?"],
			["Javier", "In one word, sir, or with examples?", [["one", "One word."], ["examples", "Examples."], ["money", "How bad is the money?"]]],
		], func(c: String) -> void:
			var reply: Array = {"one": [["Javier", "Expensive."]],
				"examples": [["Javier", "You sold the chapel bell. You bought it back at twice the price. Then you rang it, all night, to celebrate the bargain."]],
				"money": [["Javier", "They were carrying your bed out, sir. With you as a sort of cushion."]]}.get(c, [])
			scene(reply + [
				["Javier", "Your parents are downstairs with Miss Pell, from the lenders. She hasn't raised her voice. That's how one knows it's serious."],
				["Lloyd", "Then let's go and be spoken to quietly."],
				["Javier", "After you, sir. I'm told it's safer."],
			], func(_c: String) -> void:
				st().flags["met_javier"] = true
				go("down"), javier), javier)
		return
	_javier_chat()


func _javier_chat() -> void:
	var s := st()
	var lines := []
	var op: int = int(s.flags.get("javier", 0))
	match str(s.step):
		"town": lines = [["Javier", "Well, sir. There's a town. You could try the Copper Stag, by the square, if you'd like to be shouted at indoors."]]
		"wat", "floor_look": lines = [["Javier", "You're on your knees in a public house and you haven't had a drink. I'll need a moment."]]
		"floor_draw", "floor_deal": lines = [["Javier", "If you draw it, sir, you'll have to build it. I'm not sure anyone's explained that part to you."]]
		"floor_hands": lines = [["Javier", "The big one's strong and naps. The girl's quick and asks questions. The old one built half this town and will mention it."]]
		"floor_build": lines = [["Javier", "I can carry stone. I'd ask you not to tell the other knights."]]
		"street_look", "cart": lines = [["Javier", "My grandfather remembered cobbles here. He was considered a fantasist."]]
		"street_money": lines = [["Javier", "The guild has money. It doesn't like it to be seen out with strangers."]]
		"bridge_look", "tobiah": lines = [["Javier", "The last bridge went on a Thursday. Eleven people were about to cross it. They stopped to argue about a cheese."]]
		"calm", "storm": lines = [["Javier", "My knee aches, sir. It's never been wrong about weather, and never right about anything else."]]
		_: lines = [["Javier", ["You've been working, sir. It suits you. I don't know who to tell.", "Your father asked me this morning whether you'd been replaced. I said I was looking into it.", "I used to follow you so I could apologise to people. I'd fallen out of practice at simply walking."][clampi(op, 0, 2)]]]
	var ask := [["news", "What needs doing?"], ["think", "What do you think of all this?"]]
	if str(s.step) == "calm" and (day() < int(st().storm) or hour() < 16): ask.append(["wait", "Let the days go by until the weather turns."])
	if str(s.step) == "pay" and int(s.cash) < int(s.get("instalment", 300)): ask.append(["evening", "Let's wait for this evening's takings."])
	if fight.can_teach(): ask.append(["lesson", "Teach me to use a sword." if not s.flags.has("lesson") else "Another lesson?"])
	ask.append(["bye", "Carry on."])
	lines.append(["Javier", "Was there something, sir?", ask])
	scene(lines, func(c: String) -> void:
		if c == "news": scene([["Javier", _advice()]] + ([["Javier", side.tip()]] if side.tip() != "" else []), Callable(), javier)
		elif c == "think": scene([["Javier", _opinion()]], Callable(), javier)
		elif c == "lesson": fight.lesson()
		elif c == "wait": _wait_for(int(st().storm), 17)
		elif c == "evening": _wait_for(day() if hour() < 18 else day() + 1, 19)
		return
	, javier)


func _wait_for(d: int, h: int) -> void:
	var tc := get_tree().get_first_node_in_group("time_control") as TimeControl
	if tc: tc.rest_until((d - 1) * 24.0 + h + .05)


func _advice() -> String:
	var s := st()
	var bits := [str(main_objective()).get_slice("\n", 0) + ", by my reckoning."]
	if int(s.cash) < OpenRules.wage_bill(s): bits.append("And we can't cover tonight's wages, which people do notice.")
	elif not s.paid: bits.append("The instalment is %d, and the purse holds %d." % [int(s.get("instalment", 300)), int(s.cash)])
	return " ".join(bits)


func _opinion() -> String:
	var rep := float(st().rep)
	if rep < -8: return "I think they'll throw something, sir. I've been standing on the side they throw from."
	if rep < 12: return "I think they're waiting to see where the trick is. So am I, a little."
	if rep < 35: return "A woman handed me an apple this morning and said it was for you. I checked it. It was just an apple."
	return "I think your bed's back upstairs, sir, and nobody was in it. I'd call that a good year, and it's been a week."


# --- the hall --------------------------------------------------------------------------------

func _hall() -> void:
	scene([
		["Octavia Pell", "Lord Frontera. On your feet. I'd been told to plan around you."],
		["The Baron", "Lloyd, this is a family matter."],
		["The Baroness", "He is family, dear. He's most of the matter."],
		["Octavia Pell", "Two thousand four hundred silver, borrowed over six years. Three hundred fell due on the first. Today I collect furniture. In seven days I collect the slates."],
		["Lloyd", "You'd take the roof off."],
		["Octavia Pell", "It's the only part of the house that's been paid for."],
		["Lloyd (thought)", "Flat voice, clean cuffs, columns added twice. She isn't cruel. She's accurate. I can work with accurate.", [
			["ask", "Seven days. I'll pay the three hundred."], ["bed", "What did you put the bed down at?"], ["charm", "Could I interest you in charm?"]]],
	], func(c: String) -> void:
		var mid: Array = {
			"ask": [["Octavia Pell", "With what?"], ["Lloyd", "I'll know by lunch."]],
			"bed": [["Octavia Pell", "Four silver."], ["Lloyd", "It's worth nine. You've the wrong timber in your ledger, that's oak."], ["Octavia Pell", "...So it is. Nobody has ever corrected me upwards."]],
			"charm": [["Octavia Pell", "I've seen it valued, my lord."], ["Lloyd", "Then silver. Seven days, three hundred."]]}.get(c, [])
		if c == "bed": OpenRules.like(st(), "pell", 12, 0)
		scene(mid + [
			["Octavia Pell", "Day seven. Eight in the evening. Counted out, on this table. I'd like to be wrong about you. It hasn't come up yet."],
			["The Baroness", "Here. Forty silver. It was in the tea."],
			["The Baron", "You told me we'd lost that."],
			["The Baroness", "I told you we'd lost it to tea."],
			["Lloyd (thought)", "Forty in hand. Three hundred in seven days. No tools, no crew, and a reputation I could use as a wrecking ball. Best go and find somebody with a problem."],
		], func(_c: String) -> void:
			Events.toast.emit("40 silver  •  the housekeeping")
			go("town"), folk.actors.pell), folk.actors.pell)


# --- quest 2: Cold Feet ---------------------------------------------------------------------------

func _stag_entry() -> void:
	st().flags["entered_stag"] = true
	scene([
		["Bettany Crake", "No."],
		["Lloyd", "I haven't said anything."],
		["Bettany Crake", "You came in. With you that's a whole sentence. One door, one window, one fiddle, nineteen suppers. Forty-six silver, and that's me being kind about the door.", [
			["sorry", "I'm sorry about the door."], ["pay", "I'll pay for all of it."], ["door", "In fairness, it was a bad door."]]],
	], func(c: String) -> void:
		var mid: Array = {
			"sorry": [["Bettany Crake", "Say that again. Slower. Dad, did you hear it?"], ["Old Wat Crake", "Hear what? I can't feel my ears."]],
			"pay": [["Bettany Crake", "With what? I watched your bed go down the hill."], ["Lloyd", "It's coming back up."]],
			"door": [["Bettany Crake", "That was my grandmother's door."], ["Lloyd", "It opened outwards, over a step, into a street. Somebody was going to lose a nose."], ["Bettany Crake", "...Somebody did."]]}.get(c, [])
		like("bettany", {"sorry": 10, "pay": 6, "door": -3}.get(c, 0))
		if c == "pay": st().flags["owes_tab"] = true
		scene(mid + [
			["Lloyd", "Why is everybody wearing a coat indoors?"],
			["Bettany Crake", "Because they're indoors. Put your hand on that floor. Go on. I'll wait."],
			["Lloyd (thought)", "Like touching a pond. There's a fire going that you could roast an ox on, and every bit of it is heating the sky."],
		], func(_c: String) -> void: go("wat"), folk.actors.bettany), folk.actors.bettany)


func _wat() -> void:
	scene([
		["Old Wat Crake", "Fire cooks my face and the floor eats my feet. The physician said to keep them warm. I said he was welcome to come and hold them."],
		["Lloyd", "How long has it been like this?"],
		["Old Wat Crake", "Since they built it. My wife used to say you could keep fish on it. One winter we did."],
		["Lloyd (thought)", "Hot smoke, straight up the chimney, gone. But smoke doesn't mind which way it goes. Send it under the floor first, let the stone drink the heat, and then let it leave."],
		["Lloyd", "Bettany. What would a warm floor be worth to you?"],
		["Bettany Crake", "I'd settle for a dry one."],
		["Lloyd", "Let me look at it. I won't break anything."],
		["Bettany Crake", "He won't break anything. Perrin, play something. Oh."],
	], func(_c: String) -> void:
		like("wat", 6)
		go("floor_look"), folk.actors.wat)


func found_count(w: String) -> int:
	var n := 0
	for f in OpenWorks.FINDINGS[w]:
		if st().facts.has(f): n += 1
	return n


## A finding was inspected on site.
func found(w: String, id: String) -> void:
	var f: Dictionary = OpenWorks.FINDINGS[w][id]
	if st().facts.has(id):
		if id == "nest" and not st().facts.has("nest_cleared"):
			st().facts["nest_cleared"] = true
			aside([["Javier", "There's a bird looking at me, sir."], ["Lloyd", "Tell it the lease is up."], ["Javier", "It says it was here before the inn. I've moved it to the stable. It drives a hard bargain."]])
			Events.sfx.emit("break", Game.player.global_position)
			site.rebuild()
			refresh_objective()
		return
	st().facts[id] = true
	st().notes.append([w, id])
	aside([["Lloyd (thought)", str(f.text)]])
	Events.toast.emit("Noted: " + str(f.note))
	Events.sfx.emit("unlock", Vector3.INF)
	site.rebuild()
	_check_look(w)
	refresh_objective()


func _check_look(w: String) -> void:
	var step := str(st().step)
	if step != w + "_look": return
	var need: Array = {"floor": ["nest", "joist"], "street": ["ruts", "gutters"], "bridge": ["flood", "silt"]}[w]
	if found_count(w) < 3 or not need.all(func(k): return st().facts.has(k)):
		if found_count(w) == 3:
			aside([["Lloyd (thought)", "Something's still missing. I can't draw around a question mark."]])
		return
	match w:
		"floor": go("floor_draw")
		"street": go("street_money")
		"bridge": go("bridge_draw")


## The story never leaves Lloyd unable to pay for the plainest sound drawing.
func _net(w: String) -> void:
	if w == "floor" and not st().flags.has("floor_redo"): return
	var gap := OpenRules.cheapest(st(), w) + 6 - int(st().cash)
	if gap <= 0: return
	var n := int(st().flags.get("lent", 0))
	st().flags["lent"] = n + 1
	st().debt += gap
	pay(gap, "Lent by the family")
	aside([["Javier", ["From your mother, sir. She says it was in the flour.", "From your father. He's sold the telescope. He says the stars will keep.", "From the cook, sir. She'd like it back before the baroness counts the spoons.", "There was a loose brick in the pantry. There isn't any more."][n % 4]], ["Lloyd (thought)", "On the debt it goes. A plain drawing this time. Nothing with a parade in it."]])


## The drawing board was signed.
func signed(w: String, design: Dictionary) -> void:
	st().works[w].design = design.duplicate()
	if str(st().step) == "done":           # free play: a rebuild has no part in the story
		OpenRules.start_work(st(), w, design)
		town.show_ghost({})
		site.rebuild()
		folk.refresh()
		refresh_objective()
		return
	if w == "floor" and st().flags.has("floor_redo"):
		OpenRules.buy(st(), day(), OpenRules.shortfall(st(), OpenWorks.materials("floor", design)))
		if OpenRules.crew(st()).is_empty(): go("floor_hands")
		else: _start_floor()
		return
	match w:
		"floor": go("floor_deal")
		_:
			OpenRules.start_work(st(), w, design)
			st().works[w].st = "building"
			town.show_ghost({})
			site.rebuild()
			go(w + "_build")
			if w == "street":
				aside([["Javier", "You've drawn a road, sir. With arrows."], ["Lloyd", "The arrows are water."], ["Javier", "Of course they are. They looked so sure of themselves."]])
			else:
				aside([["Tobiah Fen", "My father rowed people over this for forty years."], ["Lloyd", "What would he say?"], ["Tobiah Fen", "He'd say his back hurt."]])


func _floor_deal() -> void:
	var d: Dictionary = st().works.floor.design
	var cost := OpenWorks.material_cost(OpenWorks.materials("floor", d), st().price)
	scene([
		["Lloyd", "Channels under the boards. The smoke goes under the floor before it goes up the chimney, and the stone keeps the heat. Same fire. Same wood. Warm feet."],
		["Bettany Crake", "And when it doesn't work?"],
		["Lloyd", "Then you've a hole, and you've had one of those since I met you."],
		["Bettany Crake", "...How much?", [
			["fair", "Seventy silver. Half now."], ["steep", "Ninety. It's a very good hole."], ["kind", "Fifty, and we never speak of the door again."]]],
	], func(c: String) -> void:
		var price: int = {"fair": 70, "steep": 90, "kind": 50}.get(c, 70)
		var lines := []
		if c == "steep" and OpenRules.opinion(st(), "bettany") < -30:
			price = 75
			lines = [["Bettany Crake", "Seventy-five, and you wipe your boots."], ["Lloyd", "You're robbing me."], ["Bettany Crake", "Somebody should. It's your turn."]]
			like("bettany", -2)
		elif c == "steep":
			lines = [["Bettany Crake", "Ninety! For that I could have the fiddle back and a man to play it. ...Fine. But I'm watching the chalk."]]
			like("bettany", -5)
		elif c == "kind":
			lines = [["Bettany Crake", "Fifty. And the door." ], ["Old Wat Crake", "Take it, girl. He's either honest or concussed."]]
			like("bettany", 15)
			st().flags["door_forgiven"] = true
		else:
			lines = [["Bettany Crake", "Half now. If you spend it across that bar I'll know, because I'll be the one serving you."]]
		st().works.floor.price = price
		scene(lines + [["Lloyd (thought)", "A signed job. The stone and clay come out of the first half. Now I need two people willing to dig a hole for me, and I've met what this town thinks of me."]], func(_c: String) -> void:
			pay(price / 2, "Bettany, first half")
			_ensure_cash(cost)
			OpenRules.buy(st(), day(), OpenRules.shortfall(st(), OpenWorks.materials("floor", d)))
			go("floor_hands"), folk.actors.bettany), folk.actors.bettany)


## The story never strands a player who is short: the family makes up the gap
## and it goes on the debt.
func _ensure_cash(cost: int) -> void:
	var gap := cost - int(st().cash)
	if gap <= 0: return
	st().debt += gap
	pay(gap, "Lent by the Baroness")
	aside([["Javier", "From your mother, sir. She says it was in the flour."]])


func _start_floor() -> void:
	OpenRules.start_work(st(), "floor", st().works.floor.design)
	folk.refresh()
	site.rebuild()
	go("floor_build")
	aside([["Lloyd", "Chalk lines first. Dig on the line, not near it."], ["Dob Marrin" if st().folk.dob.crew else "Javier", "What's the difference?"], ["Lloyd", "About four silver a metre."]])


func _light_floor() -> void:
	st().flags["lit"] = true
	var g := str(st().works.floor.grade)
	town.refresh(true)
	Events.sfx.emit("burst", Game.player.global_position)
	Juice.burst(get_parent(), OpenTown.STAG + Vector3(1.4, .5, 1.5), Color("ff9a48"), 30, 3.0, .07, .9, 1.0)
	if g == "poor":
		scene([
			["Bettany Crake", "The floor is smoking."],
			["Lloyd", "It's settling in."],
			["Bettany Crake", "The floor is smoking, Perrin is coughing, and that corner is making a noise like soup."],
			["Lloyd (thought)", _why_poor()],
			["Lloyd", "I drew it wrong. I'll put it right, on my own money."],
			["Bettany Crake", "...He said it was his fault. Dad. Write down the date."],
		], func(_c: String) -> void:
			for f in OpenWorks.FINDINGS.floor: st().facts[f] = true
			st().facts["nest_cleared"] = true
			st().flags.erase("lit")
			OpenRules.salvage(st(), "floor", .6)
			st().flags["floor_redo"] = true
			like("bettany", 4)
			go("floor_draw"), folk.actors.bettany)
		return
	var warm: Array = {"fair": [["Old Wat Crake", "It's warm. In stripes, mind. I'm a warm zebra. I'll not complain."]],
		"good": [["Old Wat Crake", "It's in my boots. It's in my knees. Bettany! There's summer under the floor!"]],
		"fine": [["Old Wat Crake", "It's coming up through the soles of my... oh. Oh, that's my toes. Hello. I'd wondered where you'd gone."]]}[g]
	scene(warm + [
		["Bettany Crake", "Dad's got his boots off. He hasn't had his boots off since the wedding."],
		["Perrin Loy", "Is it me, or is nobody shivering in time any more? I had a whole song built on that."],
		["Bettany Crake", "Here's your other half. And there's stew. I'm not being nice, there's too much of it."],
		["Javier", "They're looking at you, sir."],
		["Lloyd", "Is something on fire?"],
		["Javier", "No, sir. That's what I can't account for."],
		["Lloyd (thought)", "Every cold house in this town just became a customer. And I've found the first thing about this body I like. It's good at being looked at."],
	], func(_c: String) -> void:
		var rest: int = int(st().works.floor.price) - int(st().works.floor.price) / 2
		if not st().flags.has("floor_redo"): pay(rest, "Bettany, second half")
		else: pay(rest / 2, "Bettany, second half, less the smoke")
		like("bettany", {"fair": 22, "good": 34, "fine": 44}[g])
		like("wat", 40)
		OpenRules.like_all(st(), {"fair": 5, "good": 8, "fine": 11}[g])
		st().orders = int(st().orders) + 2
		st().houses = 3
		st().flags["javier"] = 1
		go("cart"), folk.actors.wat)


func _why_poor() -> String:
	var t := OpenWorks.analyse("floor", st().works.floor.design, _all_facts("floor"))
	for m in t.measures:
		if int(m[2]) < OpenWorks.PASS and not m[0] in OpenWorks.SOFT:
			return {"warmth": "Ground water. I heated a puddle and called it a floor.", "draw": "The smoke can't get out. I built it a lovely home and no front door.", "strength": "That joist was rotten and I stood a quarry on it."}.get(m[0], "I missed something.")
	return "I missed something."


func _all_facts(w: String) -> Dictionary:
	var t := {}
	for f in OpenWorks.FINDINGS[w]: t[f] = true
	if st().facts.has("nest_cleared"): t["nest_cleared"] = true
	return t


# --- quest 3: the street ------------------------------------------------------------------------------

func _cart(beside := false) -> void:
	if town.has_node("Cart"):
		if beside: _set_cart_aside()
		return
	var c := Node3D.new()
	c.name = "Cart"
	town.add_child(c)
	c.position = Vector3(-47.2, 5.72, 63)
	c.rotation = Vector3(.1, .12, .16)
	var l := []
	l.append(OpenTown.b(Vector3(0, .95, 0), Vector3(1.5, .12, 2.9), OpenTown.OAK))
	for s in [-1, 1]:
		l.append(OpenTown.b(Vector3(s * .74, 1.25, 0), Vector3(.08, .5, 2.9), OpenTown.OAK))
		for z in [-.95, .95]:
			for k in 4: l.append(OpenTown.b(Vector3(s * .9, .58, z), Vector3(.07, 1.04, .07), OpenTown.OAK, 0, k * PI / 4))
			for k in 12:
				var a := k * TAU / 12
				l.append(OpenTown.b(Vector3(s * .9, .58 + cos(a) * .53, z + sin(a) * .53), Vector3(.1, .09, .3), OpenTown.DARK, 0, a))
	for i in 5: l.append(OpenTown.b(Vector3((i % 2) * .6 - .3, 1.3 + (i / 4) * .4, i * .5 - 1.0), Vector3(.56, .5, .56), Color("b99a6a").darkened(.05 * i), i * .3))
	l.append(OpenTown.b(Vector3(0, .8, 2.2), Vector3(.1, .1, 1.7), OpenTown.DARK))
	OpenTown.boxes(c, l, false, 1.0, 90)
	OpenTown.solid(c, Vector3(0, .9, 0), Vector3(1.9, 1.7, 3.0))
	if beside: _set_cart_aside()


## Out of the hole and onto the verge while the street is dug up.
func _set_cart_aside() -> void:
	var c: Node3D = town.get_node("Cart")
	c.position = Vector3(-42.6, 6.0, 69)
	c.rotation = Vector3(0, .5, 0)


func _garrick() -> void:
	scene([
		["Garrick Holt", "One, two, three, and... no. That's just how it sits now."],
		["Lloyd", "How often does this happen?"],
		["Garrick Holt", "Tuesdays. And the others. Eleven minutes, gate to square. I've a friend who walks it on his hands faster, for bets."],
		["Lloyd", "How long is the street?"],
		["Garrick Holt", "Seventy metres."],
		["Lloyd (thought)", "Seventy metres. Everything this town eats, burns or sells comes through that gate and spends eleven minutes sinking."],
		["Garrick Holt", "We lost a pig here once. Not lost as in wandered off."],
		["Lloyd", "Leave the cart. I want to see how far down it goes.", [["push", "But let's get you out first."], ["leave", "It's the best gauge I've got."]]],
	], func(c: String) -> void:
		if c == "push":
			like("garrick", 12)
			scene([["Javier", "On three, sir?"], ["Lloyd", "On three. One. Two."], ["Garrick Holt", "It moved! Nobody breathe on it."], ["Javier", "It's gone back, sir."], ["Garrick Holt", "Still. You put your shoulder in it. That coat'll never be the same. Neither will my opinion."]],
				func(_x: String) -> void: go("street_look"), folk.actors.garrick)
		else:
			like("garrick", 2)
			go("street_look"), folk.actors.garrick)


func _street_money() -> void:
	scene([
		["Odile Marsh", "The guild keeps a road fund. I've just looked. It's four silver and a button."],
		["Cosmo Vane", "It was a good button."],
		["Lloyd", "Garrick's cart takes eleven minutes from the gate. Your stone, your timber, your lime, all of it. How many carts give up and go to the next town?"],
		["Cosmo Vane", "...Odile, how many?"],
		["Odile Marsh", "Two in three. I put it in the minutes. Nobody reads the minutes."],
		["Lloyd", "So.", [["half", "The shops pay half. A hundred and ten."], ["toll", "Sixty now, and I set the cart toll."], ["bold", "A hundred and forty, or I pave the other street."]]],
	], func(c: String) -> void:
		var sum: int = {"half": 110, "toll": 60, "bold": 140}.get(c, 110)
		var lines := []
		if c == "bold" and float(st().rep) < -4.0:
			sum = 95
			lines = [["Cosmo Vane", "The other street has nothing on it but Linus."], ["Lloyd", "He'd have the best-connected bookshop in the county."], ["Cosmo Vane", "Ninety-five. And I'll deny I blinked."]]
		elif c == "bold":
			lines = [["Cosmo Vane", "You'd do it, too. A hundred and forty. Take it before I start feeling it."]]
			like("cosmo", -4)
		elif c == "toll":
			st().flags["own_toll"] = true
			lines = [["Odile Marsh", "A toll set by the person who built the road. I'll need a new column."], ["Cosmo Vane", "I don't like it when he smiles."]]
		else:
			lines = [["Cosmo Vane", "Half. Fair. I hate fair, there's nothing to push against."]]
			like("cosmo", 6)
		scene(lines, func(_c: String) -> void:
			pay(sum, "Market Street, from the shops")
			like("odile", 8)
			go("street_draw"), folk.actors.odile), folk.actors.odile)


func _street_open() -> void:
	var g := str(st().works.street.grade)
	if g == "poor":
		scene([
			["Garrick Holt", "She's rolling! She's rolling! She's... leaning."],
			["Lloyd", "Stop there."],
			["Garrick Holt", "She has stopped. She's doing it on her own. Downwards."],
			["Lloyd (thought)", "Four streets. There are now four streets down there."],
			["Lloyd", "I'll lift it and do it again. Properly this time. That's on me."],
		], func(_c: String) -> void:
			for f in OpenWorks.FINDINGS.street: st().facts[f] = true
			OpenRules.salvage(st(), "street", .6)
			go("street_draw"), folk.actors.garrick)
		return
	if town.has_node("Cart"): town.get_node("Cart").queue_free()
	scene([
		["Garrick Holt", "Two minutes. Gate to square. I stopped for a bun."],
		["Lloyd", "How did it feel?"],
		["Garrick Holt", "Flat. I kept bracing for the next bit and there wasn't one. I think I've pulled something."],
		["Sabeth Holt", "He came home with four wheels. Four! I've nothing to do. I've started a cupboard."],
		["Javier", "People are standing in the road, sir. On purpose."],
		["Lloyd", "Give it a day. Then somebody opens a stall. Then somebody opens a better one."],
		["Garrick Holt", "Wenna at the gate's been trying to catch your eye. She's got a bag for Farside, and a face on her."],
	], func(_c: String) -> void:
		like("garrick", 38)
		like("sabeth", 18)
		OpenRules.like_all(st(), {"fair": 6, "good": 10, "fine": 13}[g])
		st().houses = 9
		st().orders = int(st().orders) + 2
		st().flags["javier"] = 2
		go("ferry"), folk.actors.garrick)


# --- quest 4: the bridge ----------------------------------------------------------------------------------

func _wenna() -> void:
	scene([
		["Wenna Hale", "Thirty-one letters for Farside. I can see the house from the bank. I can see her washing. I can read the washing."],
		["Lloyd", "And the way round?"],
		["Wenna Hale", "Eleven miles. For fifty-eight metres of river. There was a bridge, before my time. There was a ferry, until spring."],
		["Lloyd (thought)", "Forty sacks of grain in a barn over there, and people over here paying double for bread. That's not a river. That's a bill."],
		["Wenna Hale", "Tobiah sits by the water, west of here, on Carters' Road and over the rise. He'll tell you it can't be done. He's lonely. Let him."],
	], func(_c: String) -> void:
		like("wenna", 6)
		go("tobiah"), folk.actors.wenna)


func _tobiah() -> void:
	scene([
		["Tobiah Fen", "Can't be done."],
		["Lloyd", "I haven't asked."],
		["Tobiah Fen", "Seven piers, the last one had. Oak. Took her in one night. I heard it from my bed. Like someone cracking knuckles."],
		["Lloyd", "Which way did they fall?"],
		["Tobiah Fen", "...What?"],
		["Lloyd", "Did they rot, or were they pushed? If they rotted I need better wood. If they were pushed, I need fewer of them."],
		["Tobiah Fen", "Forty years, and nobody's asked which way they fell. Go and look, then. My table's there if you want to draw. Mind the river. She's nicer from up here."],
	], func(_c: String) -> void:
		like("tobiah", 12)
		var grant: int = 200 + {"poor": 0, "fair": 20, "good": 40, "fine": 60}.get(str(st().works.street.grade), 0)
		st().flags["grant"] = grant
		pay(grant, "Guild grant for a crossing")
		aside([["Javier", "A note from Miss Marsh, sir. The guild has voted you %d silver for a bridge. The minutes record a gasp." % grant]])
		go("bridge_look"), folk.actors.tobiah)


func _elspeth() -> void:
	scene([
		["Elspeth Rowe", "You walked."],
		["Lloyd", "It's fifty-eight metres."],
		["Elspeth Rowe", "I've lived across from that town nineteen years and never had a visitor who was dry."],
		["Padric Rowe", "Mind the leeks."],
		["Elspeth Rowe", "Forty sacks in the barn. I'd given up on them. Here, a year's cartage, paid ahead. I don't want to owe a bridge."],
		["Lloyd (thought)", "Grain out, letters in, tolls both ways. I built a bridge and it turns out to be a till."],
		["Javier", "Wenna's crossing, sir. She's running. She appears to be crying and shouting at the same time."],
		["Lloyd", "Is that good?"],
		["Javier", "I believe that's the post arriving."],
	], func(_c: String) -> void:
		pay(130, "Farside, a year's cartage")
		like("elspeth", 45)
		like("padric", 40)
		like("wenna", 35)
		like("tobiah", 25)
		OpenRules.like_all(st(), 8)
		st().houses = 14
		go("calm"), folk.actors.elspeth)


# --- quest 5: high water ----------------------------------------------------------------------------------------

func _storm_begins() -> void:
	st().flags["storm_begun"] = true
	var built: bool = st().works.bridge.st == "done"
	folk.send("tobiah", "@-159.5,61.5,-1.5")
	scene([
		["Tobiah Fen", "She's coming up! She's brought half the forest with her!"],
		["Lloyd", "How fast?"],
		["Tobiah Fen", "A hand since I started this sentence."],
		["Lloyd", "The trunks will jam against the piers and the water will do the rest. That's what took the last one. We keep it clear."],
		["Javier", "And the things climbing up the bank, sir?"],
		["Lloyd", "What things?"],
		["Javier", "I'll take that as a yes."],
	] if built else [
		["Tobiah Fen", "She's coming up, and there's a half-built bridge standing in her way."],
		["Lloyd", "Then we save what's there. Keep the driftwood off it."],
	], func(_c: String) -> void:
		st().flags["logs"] = 0
		go("storm")
		, folk.actors.tobiah)


func storm_log() -> void:
	st().flags["logs"] = int(st().flags.get("logs", 0)) + 1
	Events.sfx.emit("break", Game.player.global_position)
	refresh_objective()
	if int(st().flags.logs) >= 3:
		aside([["Lloyd", "That's the last of the big ones. Now it's between her and the drawing."], ["Javier", "Who do we want to win, sir?"], ["Lloyd", "The drawing, Javier."]])
		st().river = maxf(float(st().river), .85)
		go("after")


func _flood(result: String) -> void:
	folk.send("tobiah", "")
	var built: bool = st().works.bridge.st in ["done", "broken"]
	if built and result == "holds":
		scene([
			["Tobiah Fen", "She's at the top of the willow."],
			["Javier", "It's holding, sir."],
			["Lloyd (thought)", "Every number on that sheet was a promise. Listen to it. Not a creak."],
			["Tobiah Fen", "She's going round it. She's going round it like it's in charge."],
			["Lloyd", "Forty years, Tobiah."],
			["Tobiah Fen", "Forty years. I'll sit on it tomorrow. I'll sit right in the middle and I won't do anything at all."],
		], func(_c: String) -> void:
			OpenRules.like_all(st(), 10)
			like("tobiah", 30)
			pay(90, "Guild, for a bridge that's still there")
			go("pay"), folk.actors.tobiah)
	elif built:
		scene([
			["Tobiah Fen", "There. Hear that? Knuckles."],
			["Lloyd (thought)", _why_bridge()],
			["Javier", "Was anyone on it?"],
			["Lloyd", "No. I shut it at dusk. That's the only thing I got right today."],
			["Tobiah Fen", "The ends are standing. Last time there weren't ends."],
			["Lloyd", "I'll draw it again. I know what she weighs now."],
		], func(_c: String) -> void:
			for f in OpenWorks.FINDINGS.bridge: st().facts[f] = true
			st().flags["bridge_lost"] = true
			go("pay"), folk.actors.tobiah)
	else:
		go("pay")


func _why_bridge() -> String:
	var t := OpenWorks.analyse("bridge", st().works.bridge.design, _all_facts("bridge"))
	for m in t.measures:
		if int(m[2]) < OpenWorks.PASS and not m[0] in OpenWorks.SOFT:
			return {"strength": "The spans were too long. I knew it and I liked the look of them.", "flood": "The deck sat in the water like a gate. I built her a dam and she took it personally.", "footing": "The footings walked. I stood a bridge on porridge."}.get(m[0], "")
	return "I missed something."


func _pay_pell() -> void:
	var due := int(st().get("instalment", 300))
	if int(st().cash) < due:
		scene([
			["Octavia Pell", "You have %d. I need %d." % [int(st().cash), due]],
			["Lloyd", "I can count."],
			["Octavia Pell", "I know. It's why I'm still being polite."],
		], Callable(), folk.actors.pell)
		return
	scene([
		["Octavia Pell", "Two hundred and ninety-eight. Two hundred and ninety-nine."],
		["Octavia Pell", "Three hundred." if due == 300 else "And there's the rest."],
		["The Baron", "He paid it. Marta, he paid it. With money."],
		["Octavia Pell", "I came here with a crowbar for the slates, Lord Frontera. I've had to carry it round town all week. People kept telling me about their feet."],
		["Lloyd", "How did I do?"],
		["Octavia Pell", "You're two thousand one hundred in debt, you've mud on your collar, and your books balance. I've never been so uncomfortable."],
	], func(_c: String) -> void:
		pay(-due, "Pell & Daughters, first instalment")
		st().debt = maxi(0, int(st().debt) - 300)
		st().paid = true
		like("pell", 30)
		like("baron", 25)
		like("baroness", 25)
		_ending(), folk.actors.pell)


func _ending() -> void:
	var s := st()
	var lost: bool = s.flags.has("bridge_lost")
	scene([
		["Grummet", "I put the bed back. Bit to the left. The light's better."],
		["Javier", "It's quiet, sir. No one's shouting. I went to the window to check it was still our house."],
		["Javier", "The Stag's full. There are carts on the street, moving. %s" % ("And there's a stump of a bridge with people standing on the end of it, arguing about how you'll fix it. How, sir. Not whether." if lost else "Farside sent leeks. There's a card. It says 'mind the leeks'.")],
		["Javier", "Are you satisfied, sir?"],
		["Lloyd (thought)", "Two thousand one hundred left to pay. One warm floor, one dry street, one bridge. And that field, behind the chapel. South-facing. Good drainage. Nobody's doing anything with it at all."],
		["Lloyd", "Javier. Who owns that field?"],
		["Javier", "Oh dear."],
	], func(_c: String) -> void:
		go("done")
		Events.chapter_started.emit({"title": "The First Instalment", "subtitle": "Paid, day %d" % day()})
		get_tree().create_timer(4.5).timeout.connect(func() -> void:
			aside([["Javier", "There's still work about, sir, if you listen for it. And the bridge won't mind being walked on."]])), javier)


func _due() -> void:
	if st().paid: return
	var s := st()
	s["due"] = int(s.get("due", 7)) + 3
	s["instalment"] = int(s.get("instalment", 300)) + 40
	OpenRules.like(s, "pell", -8, 0)
	scene([
		["Octavia Pell", "Eight o'clock, Lord Frontera."],
		["Lloyd", "I'm short."],
		["Octavia Pell", "I'd noticed. I'd also noticed the floor, and the street. I came to take a roof off and I find I'd be taking it off something. Three more days. Forty more silver. I don't do this."],
		["Lloyd", "You're doing it."],
		["Octavia Pell", "I'm rounding."],
	], refresh_objective.unbind(1))


# --- talking to people in general ---------------------------------------------------------------------------------

func talk_to(key: String) -> void:
	if _dialogue_open() or Game.player.input_locked: return
	var step := str(st().step)
	st().folk[key].met = true
	var hook: Callable = {
		"wat/wat": _wat, "bettany/floor_deal": _floor_deal, "garrick/cart": _garrick, "odile/street_money": _street_money, "cosmo/street_money": _street_money,
		"garrick/street_open": _street_open, "wenna/ferry": _wenna, "tobiah/tobiah": _tobiah, "elspeth/cross": _elspeth, "padric/cross": _elspeth, "pell/pay": _pay_pell,
	}.get(key + "/" + step, Callable())
	if hook.is_valid():
		hook.call()
		return
	if side.talk(key): return
	_small_talk(key)


func _small_talk(key: String) -> void:
	var f: Dictionary = OpenPeople.FOLK[key]
	var op := OpenRules.opinion(st(), key)
	var who := str(f.name)
	var talked := int(st().flags.get("talk_" + key, 0))
	st().flags["talk_" + key] = talked + 1
	var line := OpenPeople.greeting(key, op) if talked % 2 == 0 else str(f.say[3])
	var choices := []
	if f.has("ask") and not bool(st().folk[key].crew) and past("floor_deal"):
		choices.append(["hire", "Come and work for me."])
	if bool(st().folk[key].crew):
		choices.append(["fire", "I don't need you on the crew any more."])
	if op < 15: choices.append(["sorry", "I'd like to apologise. For whatever it was."])
	if key == "pell" and not st().paid and past("down") and not st().flags.has("borrowed"): choices.append(["borrow", "Could I borrow some more?"])
	if key == "cosmo": choices.append(["prices", "What's stone at today?"])
	if choices.is_empty():
		scene([[who, line]], Callable(), folk.actors[key])
		return
	choices.append(["bye", "Good day."])
	scene([[who, line, choices]], _small_choice.bind(key), folk.actors[key])


func _small_choice(c: String, key: String) -> void:
	var who := str(OpenPeople.FOLK[key].name)
	match c:
		"hire": _hire(key)
		"fire":
			OpenRules.dismiss(st(), key)
			folk.refresh()
			scene([[who, "Right. I'll tell people it was mutual."]], Callable(), folk.actors[key])
		"sorry": _apologise(key)
		"borrow": _borrow()
		"prices":
			var p: Dictionary = st().price
			scene([[who, "Stone's %.1f, timber %.1f, lime %.1f. Gravel's %.1f because it's gravel." % [p.stone, p.timber, p.lime, p.gravel]]], Callable(), folk.actors[key])


func _apologise(key: String) -> void:
	var who := str(OpenPeople.FOLK[key].name)
	if int(st().flags.get("sorry_" + key, -1)) == day():
		scene([[who, "You've done today's."]], Callable(), folk.actors[key])
		return
	st().flags["sorry_" + key] = day()
	like(key, 6 if not st().flags.has("sorry_once_" + key) else 2)
	var first: bool = not st().flags.has("sorry_once_" + key)
	st().flags["sorry_once_" + key] = true
	scene([[who, ["Well. I'd a speech ready for if you ever said that. I've forgotten it now.", "Hm. It was the hat, since you ask. You wore it into the soup.", "You don't remember which thing it was, do you? ...No. There were a few."][absi(hash(key)) % 3] if first else "You said. I'm still deciding."]], Callable(), folk.actors[key])


func _hire(key: String) -> void:
	var f: Dictionary = OpenPeople.FOLK[key]
	var who := str(f.name)
	var why := OpenRules.can_hire(st(), key)
	if why != "":
		scene([[who, "For you? No. Ask me when I've seen you finish something."]], Callable(), folk.actors[key])
		return
	var ask := int(f.ask)
	scene([[who, {"dob": "Work. Actual work. Five silver a day, and I don't do before breakfast.", "tilda": "Me? Really? Three. No, wait. Is three too much? Three.", "hew": "Seven. I'm slow and I'm right, and I charge for both.",
		"corin": "Five a day, paid at dusk. Joss as well. He's five, too.", "joss": "What Corin said.", "sabeth": "Six, and I bring my own chisels.", "tobiah": "Five. I've nothing to row."}.get(key, "%d silver a day." % ask),
		[["yes", "%d a day. Done." % ask], ["more", "%d. I pay well for good hands." % (ask + 1)], ["less", "I can do %d." % (ask - 1)], ["no", "Let me think about it."]]]], func(c: String) -> void:
		if c == "no" or c == "": return
		var wage := ask
		var reply := "Dusk, then. In money."
		if c == "more":
			wage = ask + 1
			reply = "More? Nobody's ever gone up. Say it again so I can enjoy it."
			like(key, 8)
		elif c == "less":
			if OpenRules.opinion(st(), key) > -8.0 and key != "hew":
				wage = ask - 1
				reply = "...Go on. But I'll work it a bit slower, and you'll know why."
			else:
				scene([[who, "And I can do nothing. Look, I'm doing it now. %d." % ask]], Callable(), folk.actors[key])
				return
		OpenRules.hire(st(), key, wage)
		folk.refresh()
		site.rebuild()
		Events.toast.emit("%s joins the crew  •  %d silver a day" % [who, wage])
		scene([[who, reply]], func(_c: String) -> void: refresh_objective(), folk.actors[key]), folk.actors[key])


func _borrow() -> void:
	scene([["Octavia Pell", "One hundred now. One hundred and forty added to what falls due. I want you to notice the difference between those numbers.", [["yes", "I've noticed. Done."], ["no", "I noticed. No, thank you."]]]], func(c: String) -> void:
		if c != "yes":
			OpenRules.like(st(), "pell", 5, 0)
			scene([["Octavia Pell", "Good."]], Callable(), folk.actors.pell)
			return
		st().flags["borrowed"] = true
		st()["instalment"] = int(st().get("instalment", 300)) + 140
		st().debt += 140
		pay(100, "Borrowed from Pell & Daughters"), folk.actors.pell)


# --- every frame ----------------------------------------------------------------------------------------------------

func _physics_process(delta: float) -> void:
	if not _started or folk == null: return
	# Reading doesn't use up the day.
	Sim.running = not (_playing or _dialogue_open())
	_step_time += delta
	if _playing or _dialogue_open() or Game.player.input_locked: return
	if not _pending_events.is_empty():
		_handle(_pending_events.pop_front())
		return
	var me: Vector3 = Game.player.global_position
	match str(st().step):
		"wake":
			if _seen_in_room() >= 3 and not _subtitles_busy(): _javier_wakes()
		"down":
			if me.y < 7.6 and me.distance_to(folk.actors.pell.global_position) < 7.5: _hall()
			elif _step_time > 2.0 and not st().flags.has("overheard"):
				st().flags["overheard"] = true
				aside([["The Baron", "The roof, Miss Pell? It's coming on to rain."], ["Octavia Pell", "Not until this evening. I checked."], ["The Baroness", "Would you like some tea? I should warn you, it rattles."]])
		"town":
			if me.distance_to(OpenTown.STAG) < 8.2 and me.y < 8 and me.z < 9.6: _stag_entry()
			elif not st().flags.has("town_hint") and (_step_time > 75.0 or int(st().flags.get("heard_stag", 0)) >= 2):
				st().flags["town_hint"] = true
				aside([["Javier", "If you'd like to be shouted at indoors, sir, the Copper Stag is on the square. They say the floor's worse than the welcome."]])
			elif not st().flags.has("court") and me.z > -84:
				st().flags["court"] = true
				aside([["Javier", "The town, sir. You'll find people remember you."], ["Lloyd", "Fondly?"], ["Javier", "Vividly."]])
			elif not st().flags.has("shutters") and me.z > -40:
				st().flags["shutters"] = true
				aside([["Lloyd", "Did that shop just close?"], ["Javier", "It saw you, sir. It'll open again. You once paid for a hat with a different hat."]])
		"floor_hands":
			var n := OpenRules.crew(st()).size()
			if n >= 2 or (n >= 1 and me.distance_to(OpenTown.STAG) < 9.0): _start_floor()
		"floor_light":
			if _nodes.is_empty(): _thing(OpenTown.STAG + Vector3(1.0, 0, 2.6), "Light the fire", _light_floor, .8, 2.2)
		"calm":
			var d := day()
			if (d == int(st().storm) and hour() >= 17) or (float(st().river) > .55): _storm_begins()
			elif st().flags.has("flood_tested"): go("pay")
			elif d > int(st().storm): st().storm = d + 1
		"after":
			if st().flags.has("flood_tested") and st().flags.has("flood_seen"): go("pay")
			elif _step_time > 25.0 and not st().flags.has("flood_tested"):
				# Don't make anyone stand in the rain for hours: bring the peak forward.
				st().flags["flood_tested"] = true
				var holds := OpenRules.bridge_survives(st()) if st().works.bridge.st == "done" else false
				if st().works.bridge.st == "done" and not holds: st().works.bridge.st = "broken"
				_pending_events.append([day(), hour(), ["flood", "holds" if holds else "falls"]])
	# The storm arrives whether or not the bridge is finished.
	if day() == OpenRules.STORM_DAY and hour() >= 19 and not st().flags.has("storm_begun") and str(st().step) in ["bridge_build", "bridge_draw", "bridge_look"]:
		st().flags["storm_begun"] = true
		if st().works.bridge.st == "building" and int(st().works.bridge.design.get("footing", 0)) == 0:
			st().works.bridge.prog = float(st().works.bridge.prog) * .6
			aside([["Javier", "The river's taken some of it, sir."], ["Lloyd", "It took the part standing on mud. Of course it did."]])
		else:
			aside([["Javier", "The river's up, sir. What you've built is still there."], ["Lloyd", "Then we keep going in the morning."]])


func _handle(row: Array) -> void:
	var e: Array = row[2]
	match str(e[0]):
		"finished": _finished(str(e[1]))
		"unpaid":
			Events.toast.emit("You couldn't pay everyone tonight")
			aside([["Javier", "%s went home without wages, sir. They were polite about it. That's worse." % str(e[1])]])
		"quit":
			folk.refresh()
			Events.toast.emit("%s has left the crew" % OpenPeople.FOLK[str(e[1])].name)
		"evening":
			var bill := OpenRules.wage_bill(st())
			if bill > 0: Events.toast.emit("Dusk  •  wages %d, purse %d" % [bill, int(st().cash)])
		"morning":
			Events.toast.emit("Day %d  •  %s" % [int(row[0]), ["Clear", "Rain", "Storm"][int(str(e[1]))]])
			Game.save()
		"flood":
			st().flags["flood_seen"] = true
			if str(st().step) in ["after", "storm", "calm"]: _flood(str(e[1]))
			elif str(e[1]) == "falls" and st().works.bridge.st == "broken": aside([["Javier", "The bridge, sir. It's gone from the middle."]])
		"due":
			if int(st().get("due", 7)) <= int(row[0]): _due()
	# The instalment's own calendar, once it has been moved.
	if str(e[0]) == "evening" and not st().paid and int(row[0]) > 7 and int(row[0]) >= int(st().get("due", 7)): _due()


## A site reached 100%, by the crew or by Lloyd's own hands.
func _finished(w: String) -> void:
	if st().works[w].st != "building": return
	st().works[w].st = "done"
	if w == "bridge" and st().flags.has("bridge_lost") and str(st().works.bridge.grade) != "poor": st().flags.erase("bridge_lost")
	Events.sfx.emit("build", Vector3.INF)
	site.rebuild()
	folk.refresh()
	town.refresh(true)
	match w:
		"floor": go("floor_light")
		"street":
			go("street_open")
			aside([["Hew Sallow" if st().folk.hew.crew else "Javier", "That's the last stone down."], ["Lloyd", "Nobody walk on it. ...All right. Everybody walk on it."]])
		"bridge":
			Events.toast.emit("The Farside bridge is open")
			if str(st().step) == "done":
				like("tobiah", 20)
				aside([["Tobiah Fen", "That's two bridges you've built me."], ["Lloyd", "One. The first was a survey."]])
				refresh_objective()
				return
			go("cross" if not st().flags.has("bridge_lost") else ("pay" if not st().paid else "done"))
