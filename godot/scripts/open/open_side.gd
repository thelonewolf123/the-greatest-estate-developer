class_name OpenSide
extends Node
## The small troubles of the town. Nobody announces them: they are seen, heard
## or walked into. Each one has something to look at, something to work out and
## something to do with your hands, and leaves the town a little different.
## State is Game.state.open.side[id] = {"st": step, ...}; what a step needs in
## the world is rebuilt from it (OpenSideProps), so a reload never doubles it.

## id: [title, who can start it, main step it needs behind it, what they mutter first]
const JOBS := {
	"well": ["Two Buckets", ["maud"], "down", ["Four trips today. My arms have got longer.", "Forty steps to a well with nothing in it."]],
	"fiddle": ["A Fiddle's Price", ["perrin"], "wat", ["Hm, hm, hmm. That's the tune. You'll have to imagine the fiddle.", "I used to be the music. Now I'm just a man near a fire."]],
	"forge": ["The Smith's Cough", ["harl", "isolde"], "floor_light", ["Cough.", "Shut the door, the smoke's getting out. No. Open it."]],
	"goat": ["A Goat Is a Kind of Ladder", ["pim"], "floor_light", ["Come down! ...She says no.", "She was here, and then she was up there."]],
	"bread": ["The Leaning Loaf", ["alder", "nessa"], "floor_light", ["There goes a bun. North, this time.", "Hold that end. No, the low end."]],
	"tilda": ["The String Is Never Wrong", ["tilda"], "floor_light", ["Is that straight, or straight enough?", "I'd ask him, but he'd have to look at me."]],
	"scales": ["Honest Weights", ["ottilie"], "floor_light", ["That's never a pound of lime.", "Cosmo's pound is a slim pound."]],
	"lamps": ["Ten Posts, No Oil", ["jory"], "floor_light", ["Evening, post. Evening, other post.", "Dark again. It's very punctual."]],
	"mortar": ["Something Eats the Mortar", ["hew", "rufus", "hilde"], "street_open", ["There's less wall than there was on Monday.", "Somebody's been licking the west wall."]],
	"letters": ["Three Letters", ["wenna"], "cross", ["Ow. No, it's nothing. Ow.", "I can walk to Farside now! If I could walk."]],
}

const DOOR_LETTERS := ["elspeth", "padric", "box"]
const CORNERS := {"door": ["the door corner", Vector2(-3.3, 3.5), 0], "counter": ["the counter corner", Vector2(3.3, 3.4), 4], "bed": ["the bed corner", Vector2(-1.8, -2.9), 3], "shelf": ["the shelf corner", Vector2(3.5, -3.1), 9]}
const WALLS := {"tidy": ["the tidy wall", Vector3(4.0, 6, 33.4), "Four centimetres out over two metres. It's leaning like it's heard a rumour."], "tall": ["the tall wall", Vector3(8.0, 6, 33.4), "One centimetre. Honest work, on a bad day."], "ugly": ["the ugly wall", Vector3(12.0, 6, 33.4), "Dead true. Top to bottom. Whoever built this had no taste and a perfect eye."]}
const BENCH := Vector3(8, 6, 38.5)
const BENCH_BLOCKS := 8
const CLAY := Vector3(-107, 6, -23)
const SHED := Vector3(-24, 6, 37)
const LAMP_POSTS := 10

var story: OpenStory
var props: OpenSideProps
var carry := ""                  ## "", "stone" or "goat": what Lloyd has in his arms
var _uses := {}                  ## id: Array of Interactable
var _digs := {}                  ## id: {at, left, done}
var _bench_from := -1
var _tick := 0.0


func _ready() -> void:
	name = "OpenSide"
	props = OpenSideProps.new()
	props.side = self
	add_child(props)
	Events.surveyed.connect(_on_lens)
	for id in JOBS: build(id)


func st() -> Dictionary:
	return Game.state.open


func flags() -> Dictionary:
	return st().flags


# --- where each one stands ------------------------------------------------------------

## "" untouched, a step name, or "done".
func at(id: String) -> String:
	return str(st().side.get(id, {}).get("st", ""))


func available(id: String) -> bool:
	return at(id) == "" and story.past(JOBS[id][2])


func put(id: String, step: String) -> void:
	if not st().side.has(id):
		st().side[id] = {}
		Events.toast.emit("Written in the book: %s" % JOBS[id][0])
	st().side[id].st = step
	st()["side_now"] = id if step != "done" else ""
	build(id)
	story.rank_people()
	story.refresh_objective()
	Game.save()


func finish(id: String) -> void:
	put(id, "done")
	Events.toast.emit("✓ %s" % JOBS[id][0])
	Events.sfx.emit("quest", Vector3.INF)
	story.folk.refresh()


func done_count() -> int:
	return JOBS.keys().filter(func(id): return at(id) == "done").size()


## [title, what to do next, finished] for the notebook, newest work first.
func journal() -> Array:
	var open := []
	var shut := []
	for id in st().side:
		if not JOBS.has(id): continue
		if at(id) == "done": shut.append([JOBS[id][0], ENDINGS[id], true])
		else: open.append([JOBS[id][0], line(id), false])
	return open + shut


const ENDINGS := {
	"well": "The chapel well is full. Maud has put a bucket down.",
	"fiddle": "Perrin plays at the Stag of an evening. People stay for another.",
	"forge": "The smoke goes up. Harl can smell iron. The crew's tools are sharp.",
	"goat": "The goat came down. The goat went back up. She has stairs now.",
	"bread": "The bakehouse floor is level, and there's a loaf for everyone on the crew.",
	"tilda": "Tilda built a bench and believes the string.",
	"scales": "Cosmo's washer is out from under the pan.",
	"lamps": "Ten lamps, lit. The street has an evening now.",
	"mortar": "Three fewer un-masons. The west wall can be pointed again.",
	"letters": "Delivered, including the one from Lloyd.",
}


func line(id: String) -> String:
	match id + "/" + at(id):
		"well/look": return "Look down the dry well outside the chapel"
		"well/trace": return "The water is going somewhere else. Survey by the well with %s" % Inputs.label("skill")
		"well/dig": return "Dig up the mound by the plum tree with %s" % Inputs.label("attack")
		"well/root": return "Haul the root out of the pipe"
		"well/tell": return "Tell Maud she can put a bucket down"
		"forge/look": return "Look up at the forge chimney, round the west side"
		"forge/build": return "Raise the chimney: carry stones from the pile to the ladder (%d of 4)" % int(st().side.forge.get("n", 0))
		"forge/tell": return "See how Harl is breathing"
		"fiddle/parts": return "Bent ash from Sabeth the wheelwright%s, and glue from Linus the bookseller%s" % [" (got it)" if flags().has("ash") else "", " (got it)" if flags().has("glue") else ""]
		"fiddle/bench": return "Put the fiddle back together at the small table in the Stag (%d of 3)" % int(st().side.fiddle.get("n", 0))
		"fiddle/give": return "Give Perrin his fiddle"
		"goat/up": return "Take her back to Pim" if carry == "goat" else "Get the goat off the woodshed behind the bakery. %s builds steps out of blocks" % Inputs.label("build_mode")
		"bread/measure": return "Sight the level at the four corners of the bakehouse (%d of 4)" % _measured()
		"bread/jack": return "Set the jack under the corner that sank the most"
		"tilda/walls": return "Hang the string on the three walls by the chapel green (%d of 3)" % WALLS.keys().filter(func(k): return flags().has("wall_" + k)).size()
		"tilda/say": return "Hear which one Tilda picks"
		"tilda/bench": return "Build something to sit on inside the string. %s takes out the blocks (%d of %d)" % [Inputs.label("build_mode"), _bench_count(), BENCH_BLOCKS]
		"scales/weigh": return "Weigh Ottilie's jug on Cosmo's scales in the Guildhall"
		"scales/pan": return "Look under the pan"
		"scales/face": return "Have a word with Cosmo"
		"lamps/fund": return "Ten silver of lamp oil from Cosmo, or ask Odile about the lamp fund"
		"lamps/light": return "Light the ten lamps on Market Street once it's dark (%d of %d)" % [int(st().lamps), LAMP_POSTS]
		"mortar/wall": return "Look at the west wall, just inside the gate"
		"mortar/hunt": return "Follow the lime crumbs out of the west gate"
		"mortar/tell": return "Tell %s what was eating the wall" % OpenPeople.FOLK[str(st().side.mortar.get("who", "hew"))].name
		"letters/carry":
			var left := []
			if not flags().has("let_elspeth"): left.append("Elspeth Rowe")
			if not flags().has("let_padric"): left.append("Padric Rowe")
			if not flags().has("let_box"): left.append("the house with the blue door, at Farside")
			return "Letters for " + ", ".join(left)
		"letters/tell": return "Tell Wenna they've all gone"
	return ""


## One line for the corner of the screen: the job touched last.
func now_line() -> String:
	var id := str(st().get("side_now", ""))
	if id == "" or not JOBS.has(id) or at(id) in ["", "done"]: return ""
	return "%s: %s" % [JOBS[id][0], line(id)]


## What somebody with a problem says as Lloyd goes by, before he has asked.
func hint(key: String) -> String:
	for id in JOBS:
		if key in JOBS[id][1] and available(id): return str(JOBS[id][3][randi() % JOBS[id][3].size()])
	return ""


## People a job in hand is waiting on. In a crowd they answer first.
func wanted() -> Array:
	var out := []
	for row in [["well", "tell", ["maud"]], ["forge", "tell", ["harl", "isolde"]], ["fiddle", "give", ["perrin"]], ["goat", "up", ["pim"] if carry == "goat" else []], ["tilda", "say", ["tilda"]], ["scales", "face", ["cosmo"]],
		["lamps", "fund", ["odile", "cosmo"]], ["mortar", "tell", [str(st().side.get("mortar", {}).get("who", "hew"))]], ["letters", "tell", ["wenna"]]]:
		if at(row[0]) == row[1]: out.append_array(row[2])
	if at("fiddle") == "parts": out.append_array(["sabeth", "linus"])
	if at("letters") == "carry":
		for k in ["elspeth", "padric"]:
			if not flags().has("let_" + k): out.append(k)
	return out


## What Javier has noticed about town: the first trouble nobody has looked into.
const TIPS := {
	"well": "Maud Tansley has passed us twice today with the same two buckets, sir. There's a well outside the chapel, not forty steps from her door.",
	"fiddle": "The fiddler hums at the Stag. He used to have a fiddle. You'll remember. Everyone else does.",
	"forge": "The forge smokes out of the door, sir. I'd always assumed a chimney was the point.",
	"goat": "There's a goat on the woodshed behind the bakery. I thought I'd mention it, and see whether it became our problem.",
	"bread": "The bakery's bread has started leaving on its own, sir. Downhill.",
	"tilda": "Tilda's been measuring the guildhall with a piece of string. I believe she'd like to be asked about it.",
	"scales": "Ottilie the potter says Vane's pound is a slim pound.",
	"lamps": "Old Jory says good evening to ten lamp posts. None of them are lit, and none of them answer.",
	"mortar": "Something's been at the west wall, sir. Hew's taking it personally.",
	"letters": "The post rider's limping, with three letters left in the bag.",
}

func tip() -> String:
	for id in TIPS:
		if available(id): return TIPS[id]
	return ""


# --- helpers ------------------------------------------------------------------------------

func _use(id: String, pos: Vector3, prompt: String, cb: Callable, hold := 0.0, radius := 2.2) -> Interactable:
	var i := Interactable.new()
	i.prompt_text = prompt
	i.radius = radius
	i.hold_time = hold
	i.require_facing = false
	i.priority = 1
	add_child(i)
	i.global_position = pos
	i.interacted.connect(func(_p: Node3D) -> void: if not story._dialogue_open(): cb.call())
	if not _uses.has(id): _uses[id] = []
	_uses[id].append(i)
	return i


func _scene(lines: Array, key := "", cb := Callable()) -> void:
	story.scene(lines, cb, story.folk.actors[key] if key != "" else null)


## Somebody hurries over: if they're far off they turn up just behind Lloyd.
func _summon(key: String) -> void:
	var a: OpenFolk.Actor = story.folk.actors[key]
	var p: Player = Game.player
	if a.global_position.distance_to(p.global_position) < 8.0: return
	story.folk.place(key, p.global_position - p.camera_rig.forward_flat() * 1.6 + p.camera_rig.right_flat() * 1.9)


## Swinging the shovel at something a side job wants dug.
func strike() -> bool:
	var me: Vector3 = Game.player.global_position
	for id in _digs:
		var d: Dictionary = _digs[id]
		if int(d.left) <= 0 or Vector2(d.at.x - me.x, d.at.z - me.z).length() > 2.9: continue
		d.left = int(d.left) - 1
		Events.sfx.emit("dig", d.at)
		Juice.burst(story.get_parent(), d.at + Vector3.UP * .3, Color("7a5434"), 11, 2.8, .06, .5)
		props.dug(id, int(d.left))
		if int(d.left) <= 0: (d.done as Callable).call()
		return true
	return false


# --- what each step puts in the world -------------------------------------------------------

func build(id: String) -> void:
	for u in _uses.get(id, []):
		if is_instance_valid(u): u.queue_free()
	_uses[id] = []
	_digs.erase(id)
	match id + "/" + at(id):
		"well/look": _use(id, Vector3(30, 6, 29), "Look down the well", _well_look, 0.0, 2.6)
		"well/dig": _digs[id] = {"at": OpenSideProps.MOUND, "left": 5, "done": _well_root}
		"well/root": _use(id, OpenSideProps.MOUND, "Haul the root out", _well_full, 1.8, 2.6)
		"forge/look": _use(id, OpenSideProps.LADDER, "Look up at the chimney", _forge_look, 0.0, 2.6)
		"forge/build":
			_use(id, OpenSideProps.PILE, "Pick up a stone", func() -> void:
				if carry == "":
					carry = "stone"
					Events.sfx.emit("land", Game.player.global_position))
			_use(id, OpenSideProps.LADDER, "Hoist the stone up to the stack", _forge_raise, .7, 2.4)
		"fiddle/bench": _use(id, OpenTown.STAG + OpenSideProps.TABLE, ["Fit the new ribs", "Glue the front on", "String it"][clampi(int(st().side.fiddle.get("n", 0)), 0, 2)], _fiddle_bench, 1.4, 2.0)
		"goat/up":
			if carry != "goat": _use(id, SHED + Vector3(0, 3.5, 0), "Pick up the goat", _goat_grab, .6, 1.9)
		"bread/measure":
			for c in CORNERS:
				if not flags().has("lvl_" + c): _use(id, corner(c), "Sight the level at " + CORNERS[c][0], _bread_measure.bind(c), .7, 1.7)
		"bread/jack":
			for c in CORNERS: _use(id, corner(c), "Set the jack in " + CORNERS[c][0], _bread_jack.bind(c), 1.3, 1.7)
		"tilda/walls":
			for w in WALLS:
				if not flags().has("wall_" + w): _use(id, WALLS[w][1] + Vector3(0, 0, -1.0), "Hang the string on " + WALLS[w][0], _tilda_wall.bind(w), .8, 1.9)
		"scales/weigh": _use(id, OpenSideProps.scales() + Vector3(0, 1.3, 0), "Weigh the jug", _scales_weigh, .6, 2.2)
		"scales/pan": _use(id, OpenSideProps.scales() + Vector3(0, 1.3, 0), "Look under the pan", _scales_pan, .9, 2.2)
		"lamps/light":
			for i in LAMP_POSTS:
				if not flags().has("lamp_%d" % i): _use(id, OpenSideProps.lamp(i), "Light the lamp", _lamp_lit.bind(i), .6, 2.0)
		"mortar/wall": _use(id, OpenSideProps.HOLE + Vector3(1.0, -.9, 0), "Inspect the wall", _mortar_wall, 0.0, 2.6)
		"mortar/hunt": spawn_gravelbacks(CLAY, clampi(int(st().side.mortar.get("left", 3)), 1, 3), "mortar")
		"letters/carry":
			if not flags().has("let_box"): _use(id, OpenSideProps.letterbox(), "Post the letter", _letter_box, 0.0, 2.4)
	props.draw(id)
	if id == "goat" and story.folk and Game.player:
		story.folk.send("pim", "@-24.4,32.2,0,Talk" if available("goat") or at("goat") == "up" else "")
	if id == "tilda" and story.folk:
		if at(id) in ["walls", "say"]: story.folk.send("tilda", "@8.0,30.4,0")
		elif at(id) == "bench": story.folk.send("tilda", "@5.2,37.4,1.4")
		else: story.folk.send("tilda", "")


func corner(c: String) -> Vector3:
	var p: Vector2 = CORNERS[c][1]
	return OpenFolk.building(21) * Vector3(p.x, 0, p.y)


# --- talking ----------------------------------------------------------------------------------

## True when a side story had something to say to this person.
func talk(key: String) -> bool:
	match key + "/":
		"maud/":
			if at("well") == "tell": return _well_end()
		"harl/", "isolde/":
			if at("forge") == "tell": return _forge_end()
		"perrin/":
			if at("fiddle") == "give": return _fiddle_end()
		"sabeth/":
			if at("fiddle") == "parts" and not flags().has("ash"): return _fiddle_ash()
		"linus/":
			if at("fiddle") == "parts" and not flags().has("glue"): return _fiddle_glue()
		"pim/":
			if at("goat") == "up": return _goat_end()
		"tilda/":
			if at("tilda") == "say": return _tilda_say()
		"cosmo/":
			if at("scales") == "face": return _scales_face()
			if at("lamps") == "fund": return _lamps_buy()
		"odile/":
			if at("lamps") == "fund": return _lamps_fund()
		"elspeth/", "padric/":
			if at("letters") == "carry" and not flags().has("let_" + key): return _letter(key)
		"wenna/":
			if at("letters") == "tell": return _letters_end()
	if at("mortar") == "tell" and key == str(st().side.mortar.get("who", "")): return _mortar_end()
	for id in JOBS:
		if key in JOBS[id][1] and available(id):
			call("_%s_start" % id, key)
			return true
	return false


# --- 1. two buckets -----------------------------------------------------------------------------

func _well_start(_k: String) -> void:
	_scene([
		["Maud Tansley", "Mind yourself, young man. Eleven hundred steps and I've not spilt one."],
		["Lloyd", "There's a well outside the chapel. It's forty steps from your door."],
		["Maud Tansley", "There's a hole outside the chapel. It used to be a well. My Edmund dug it. It outlived him by a year."],
		["Lloyd", "Wells don't die of grief."],
		["Maud Tansley", "You didn't know Edmund.", [["look", "I'll have a look at it."], ["carry", "Give me a bucket first."]]],
	], "maud", func(c: String) -> void:
		if c == "carry":
			story.like("maud", 8)
			story.aside([["Maud Tansley", "You'll spill it."], ["Lloyd", "Probably."], ["Javier", "He did, madam. But in the right direction."]])
		put("well", "look"))


func _well_look() -> void:
	put("well", "trace")
	_scene([
		["Lloyd (thought)", "Dry. But the stones on the east side are wet, and there's moss on them. The water's still coming. It just isn't arriving."],
		["Javier", "Are you listening to it, sir?"],
		["Lloyd", "I'm asking where it went."],
	])


func _on_lens(pos: Vector3) -> void:
	if at("well") == "trace" and pos.distance_to(Vector3(30, 6, 29)) < 24.0:
		put("well", "dig")
		story.aside([["Lloyd", "There. It turns off underground and stops at that mound, by the plum tree."], ["Javier", "It's a very healthy plum tree, sir."], ["Lloyd", "Isn't it just."]])


func _well_root() -> void:
	put("well", "root")
	story.aside([["Lloyd", "A root as thick as my leg, straight down the pipe. It's been drinking the town's water for two years."], ["Javier", "The plums were excellent. Nobody asked why."]])


func _well_full() -> void:
	flags()["well_fixed"] = true
	put("well", "tell")
	Events.sfx.emit("burst", OpenSideProps.MOUND)
	Juice.burst(story.get_parent(), OpenSideProps.MOUND + Vector3.UP * .4, Color("8fd0ee"), 40, 5.5, .08, .9)
	story.town.refresh(true)
	story.folk.refresh()
	story.aside([["Javier", "That's water, sir."], ["Lloyd", "That's Edmund's water. Somebody ought to tell Maud she can put one of those down."]])


func _well_end() -> bool:
	_scene([
		["Maud Tansley", "It's sweet. It was always sweet. He used to make me taste it, and then he'd look smug."],
		["Maud Tansley", "I've four silver put by for a new yoke. I'll not be needing the yoke.", [["keep", "Keep it. Buy something useless."], ["take", "Four silver. Thank you."]]],
	], "maud", func(c: String) -> void:
		if c == "take":
			story.pay(4, "Maud Tansley, the well")
			story.like("maud", 18)
			OpenRules.like_all(st(), 2)
			story.aside([["Maud Tansley", "Fair's fair. You're the first Frontera who ever charged me for something I got."]])
		else:
			story.like("maud", 34)
			OpenRules.like_all(st(), 4)
			story.aside([["Maud Tansley", "A hat, then. I've always wanted to be looked at by the wrong people."]])
		finish("well"))
	return true


# --- 2. the smith's cough ----------------------------------------------------------------------------

func _forge_start(k: String) -> void:
	var away: bool = Game.player.global_position.distance_to(OpenFolk.building(7).origin) > 11.0
	_scene([
		["Harl Dunmore", "Cough."],
		["Lloyd", "That's a bad one."],
		["Harl Dunmore", "That's a good one. You should hear me at the forge. Cough. The smoke likes the door, see. It's never cared for the chimney."],
		["Lloyd (thought)", "Smoke doesn't have preferences. It has pressure. I should look at that chimney."],
	] if away and k == "harl" else [
		["Isolde Dunmore", "He's coughed since Candlemas. Candlemas before last. The forge smokes out of the door."],
		["Lloyd", "It should smoke out of the chimney."],
		["Isolde Dunmore", "I've told it. You did Bettany's. Do his, before I do it with a hammer."],
	] if away else [
		["Harl Dunmore", "Cough. What? Cough. Shut the door. No, open it."],
		["Lloyd", "Your smoke's coming out of the door."],
		["Harl Dunmore", "It likes the door."],
		["Isolde Dunmore", "He's coughed since Candlemas. Candlemas before last. You did Bettany's chimney. Do his, before I do it with a hammer."],
	], k, func(_c: String) -> void: put("forge", "look"))


func _forge_look() -> void:
	put("forge", "build")
	_scene([
		["Lloyd (thought)", "Flue's clean. Draught's fine. The trouble's across the yard. The Guildhall roof stands higher than this stack, so every east wind falls off it and lands in Harl's chimney."],
		["Javier", "So the guild has been blowing smoke in his face, sir."],
		["Lloyd", "For once that's not a figure of speech. Four courses more and it clears. There's dressed stone behind the forge."],
	])


func _forge_raise() -> void:
	if carry != "stone":
		story.aside([["Lloyd (thought)", "It'd help to have a stone. They're in the pile, by the back wall."]])
		return
	carry = ""
	var n := int(st().side.forge.get("n", 0)) + 1
	st().side.forge["n"] = n
	Events.sfx.emit("place", OpenSideProps.LADDER)
	if n == 2: story.aside([["Javier", "I could throw them up, sir."], ["Lloyd", "I'd like some of them to stay there."]])
	if n < 4:
		build("forge")
		story.refresh_objective()
		return
	flags()["forge_fixed"] = true
	put("forge", "tell")
	story.aside([["Javier", "It's going up."], ["Lloyd", "That's the direction we agreed on."]])


func _forge_end() -> bool:
	_scene([
		["Isolde Dunmore", "What? What is it?"],
		["Harl Dunmore", "I'm waiting for the cough."],
		["Isolde Dunmore", "Is it coming?"],
		["Harl Dunmore", "...I can smell the iron. I'd forgotten it had a smell. It smells of pennies."],
		["Harl Dunmore", "Eighteen silver. And your crew's tools sharp, for as long as I've an arm. Blunt shovels offend me."],
	], "harl", func(_c: String) -> void:
		story.pay(18, "Harl Dunmore, the chimney")
		story.like("harl", 34)
		story.like("isolde", 30)
		OpenRules.like_all(st(), 3)
		finish("forge"))
	return true


# --- 3. a fiddle's price ----------------------------------------------------------------------------------

func _fiddle_start(_k: String) -> void:
	_scene([
		["Perrin Loy", "Careful where you sit, my lord."],
		["Lloyd", "What did I do?"],
		["Perrin Loy", "Last harvest supper you wanted a stool. What you found was a fiddle."],
		["Perrin Loy", "I kept the pieces. Forty of them, in a flour sack. I take them out on Sundays.", [["mend", "Show me the sack."], ["buy", "What does a new one cost?"]]],
	], "perrin", func(c: String) -> void:
		if c == "buy":
			_scene([["Perrin Loy", "Thirty-five silver, from a man in a city who'll spell my name wrong.", [["pay", "Thirty-five. Here."], ["mend", "Show me the sack first."]] if OpenRules.afford(st(), 35) else [["mend", "...Show me the sack."]]]], "perrin", func(d: String) -> void:
				if d == "pay":
					story.pay(-35, "A fiddle for Perrin Loy")
					story.like("perrin", 38)
					flags()["fiddle"] = "new"
					_scene([["Perrin Loy", "You counted it out in front of people. I'll write you a verse. A short one. It'll rhyme with 'sorry'."]], "perrin", func(_x: String) -> void: finish("fiddle"))
				else: _fiddle_sack())
		else: _fiddle_sack())


func _fiddle_sack() -> void:
	_scene([
		["Lloyd (thought)", "The neck's whole. So's the front. It's only the ribs that are kindling. This is a box with opinions. I can do a box."],
		["Lloyd", "I need thin ash, bent by somebody who bends it for a living, and a glue that doesn't mind the damp."],
		["Perrin Loy", "There's Sabeth for the one, at the pottery end. And Linus holds his books together with something."],
	], "perrin", func(_c: String) -> void: put("fiddle", "parts"))


func _fiddle_part() -> void:
	if flags().has("ash") and flags().has("glue"): put("fiddle", "bench")
	else: story.refresh_objective()


func _fiddle_ash() -> bool:
	_scene([
		["Sabeth Holt", "Ash ribs, that thin? What sort of wheel is it?"],
		["Lloyd", "The sort that sings."],
		["Sabeth Holt", "Perrin's. Hm. Six, steamed and bent. No charge. Tell him to play something fast, I'm tired of humming."],
	], "sabeth", func(_c: String) -> void:
		flags()["ash"] = true
		story.like("sabeth", 5)
		_fiddle_part())
	return true


func _fiddle_glue() -> bool:
	_scene([
		["Linus Oake", "Bookbinder's glue. It has held up the collected sermons of Abbot Gower for sixty years, so it can hold up anything."],
		["Lloyd", "Nothing's fallen out?"],
		["Linus Oake", "Nobody's ever opened them to check."],
	], "linus", func(_c: String) -> void:
		flags()["glue"] = true
		story.like("linus", 5)
		_fiddle_part())
	return true


func _fiddle_bench() -> void:
	var n := int(st().side.fiddle.get("n", 0)) + 1
	st().side.fiddle["n"] = n
	Events.sfx.emit("place", Game.player.global_position)
	if n == 1: story.aside([["Lloyd", "Hold that. Gently. As if it owed you nothing."], ["Javier", "I've held swords by worse instructions, sir."]])
	if n < 3:
		build("fiddle")
		story.refresh_objective()
		return
	put("fiddle", "give")
	story.aside([["Lloyd (thought)", "Eleven joints. None of them pretty. All of them sound."]])


func _fiddle_end() -> bool:
	_scene([
		["Perrin Loy", "It's got a scar."],
		["Lloyd", "Eleven. I counted."],
		["Perrin Loy", "Give it here. ...Oh."],
		["Perrin Loy", "It's lower than it was. It sounds like it knows something now."],
		["Bettany Crake", "Are you crying or tuning?"],
		["Perrin Loy", "It's the same motion."],
	], "perrin", func(_c: String) -> void:
		flags()["fiddle"] = "mended"
		story.like("perrin", 62)
		story.like("bettany", 6)
		OpenRules.like_all(st(), 4)
		finish("fiddle"))
	return true


# --- 4. the goat -------------------------------------------------------------------------------------------

func _goat_start(_k: String) -> void:
	_scene([
		["Pim Finch", "She's up there."],
		["Lloyd", "Who is?"],
		["Pim Finch", "The goat. She was here, and then she was up there. I only sneezed."],
		["Lloyd", "How does a goat get onto a three-metre roof?"],
		["Pim Finch", "She doesn't say."],
		["Lloyd (thought)", "No ladder. But there are blocks in the yard, and I can stack. A step or two would do it."],
	], "pim", func(_c: String) -> void: put("goat", "up"))


func _goat_grab() -> void:
	carry = "goat"
	build("goat")
	story.refresh_objective()
	story.aside([["Lloyd", "Come on. Down we go. Don't eat that, it's a button."], ["Javier", "It was a button, sir."]])


func _goat_end() -> bool:
	if carry != "goat":
		_scene([["Pim Finch", "She's still up there. She waved. With her ear."]], "pim")
		return true
	carry = ""
	_scene([
		["Pim Finch", "You built her stairs!"],
		["Lloyd", "I built me stairs."],
		["Pim Finch", "She says they're hers."],
		["Pim Finch", "I'm going to tell everyone. I know nine people now."],
	], "pim", func(_c: String) -> void:
		story.like("pim", 40)
		OpenRules.like_all(st(), 4)
		flags()["goat_day"] = story.day()
		finish("goat"))
	return true


# --- 5. ten posts, no oil -----------------------------------------------------------------------------------------

func _lamps_start(_k: String) -> void:
	_scene([
		["Old Jory", "Evening, my lord. Evening, post."],
		["Lloyd", "You're saying good evening to a lamp post."],
		["Old Jory", "It's not its fault. My father lit these ten. Then the oil money stopped, and I kept the walk. A street likes to be looked in on.", [["oil", "What does the oil cost?"], ["who", "Who stopped the money?"]]],
	], "jory", func(c: String) -> void:
		_scene([["Old Jory", "Ten silver, at Vane's, does all ten till spring. But it isn't yours to pay. There was a lamp fund. The guild had it. I expect they still do. They never throw anything away."]] if c != "who" else
			[["Old Jory", "Nobody. That's the trouble with nobody, you can't go round and shout at him. Ask Odile at the guild. There was a fund. Or it's ten silver at Vane's."]], "jory", func(_x: String) -> void: put("lamps", "fund")))


func _lamps_buy() -> bool:
	if not OpenRules.afford(st(), 10):
		_scene([["Cosmo Vane", "Lamp oil! Ten silver. You have... ah. You have charm, my lord."]], "cosmo")
		return true
	_scene([["Cosmo Vane", "Lamp oil! Ten silver. For ten silver I'll even say something nice about the dark, while it lasts.", [["buy", "Ten silver. Done."], ["no", "I'll ask Odile first."]]]], "cosmo", func(c: String) -> void:
		if c != "buy": return
		story.pay(-10, "Lamp oil")
		_lamps_oil())
	return true


func _lamps_oil() -> void:
	put("lamps", "light")
	story.aside([["Javier", "Ten lamps, after dark. It'll be the first time I've seen sir on this street at night with somewhere to be."]])


func _lamps_fund() -> bool:
	_scene([
		["Odile Marsh", "The lamp fund. One moment. ...Here. Four silver a year paid in, for thirty-one years, and nobody has ever asked for it."],
		["Lloyd", "Why not?"],
		["Odile Marsh", "There's a form."],
		["Lloyd", "What's on the form?"],
		["Odile Marsh", "It asks the reason for the request.", [["dark", "It is dark."], ["long", "See attached darkness."], ["money", "A hundred and twenty-four silver? And the rest is for...?"]]],
	], "odile", func(c: String) -> void:
		story.like("odile", -3 if c == "money" else 10)
		_scene([{"long": ["Odile Marsh", "I'd have to attach some. ...I've held it up to the cupboard. Approved."],
			"money": ["Odile Marsh", "Lamps, Lord Frontera. Next year's, and the year after's. That's what a fund is. I'll give you the oil, and I'll give you a look."]}.get(c, ["Odile Marsh", "...Approved. That's the best form anyone's filled in at this desk."])], "odile", func(_x: String) -> void: _lamps_oil()))
	return true


func _lamp_lit(i: int) -> void:
	if not _dark():
		story.aside([["Lloyd (thought)", "Oil costs money and the sun's free. After six."]])
		return
	flags()["lamp_%d" % i] = true
	st().lamps = int(st().lamps) + 1
	Events.sfx.emit("pickup", OpenSideProps.lamp(i))
	Juice.burst(story.get_parent(), OpenSideProps.lamp(i) + Vector3.UP * 3.1, Color("ffcf73"), 14, 1.6, .05, .7)
	story.town.refresh(true)
	if int(st().lamps) == 3: story.aside([["Javier", "Somebody's opened a shutter."], ["Lloyd", "To complain?"], ["Javier", "To look, sir."]])
	if int(st().lamps) < LAMP_POSTS:
		build("lamps")
		story.refresh_objective()
		return
	_summon("jory")
	_scene([
		["Old Jory", "Look at her. Look at the length of her. I'd only ever known her by heart."],
		["Lloyd", "You'll have to say good evening properly now."],
		["Old Jory", "Good evening, post."],
		["Lloyd", "...Good evening, post."],
	], "jory", func(_c: String) -> void:
		story.like("jory", 45)
		OpenRules.like_all(st(), 6)
		finish("lamps"))


func _dark() -> bool:
	return story.hour() >= 18 or story.hour() < 6


# --- 6. the leaning loaf ----------------------------------------------------------------------------------------------

func _bread_start(k: String) -> void:
	var away: bool = Game.player.global_position.distance_to(OpenFolk.building(21).origin) > 8.0
	_scene([
		[str(OpenPeople.FOLK[k].name), "Do you know about floors? Not pub floors. Floors that stay where you put them."],
		["Lloyd", "What's yours doing?"],
		[str(OpenPeople.FOLK[k].name), "Leaving. Eleven years of leaning loaves. We tell people it's a style. Put a bun on our counter and it's in the street before you've paid."],
		["Lloyd (thought)", "That isn't the oven, it's the floor. One corner of the bakehouse is going down. Which one?"],
	] if away else [
		["Nessa Finch", "Catch that."],
		["Lloyd", "Is your bun running away?"],
		["Alder Finch", "They all do. Put one down on that counter and it's in the street before you've paid."],
		["Nessa Finch", "Eleven years of leaning loaves. He tells people it's a style."],
		["Lloyd (thought)", "It isn't the oven, it's the floor. One corner of this house is going down. Which one?"],
	], k, func(_c: String) -> void: put("bread", "measure"))


func _measured() -> int:
	return CORNERS.keys().filter(func(c): return flags().has("lvl_" + c)).size()


func _bread_measure(c: String) -> void:
	flags()["lvl_" + c] = true
	story.aside([["Lloyd", {"door": "Level, near enough. Call this one nought.", "counter": "Four centimetres low.", "bed": "Three centimetres low.", "shelf": "Nine! That's not a floor, that's a slide."}[c]]])
	if _measured() >= 4: put("bread", "jack")
	else:
		build("bread")
		story.refresh_objective()


func _bread_jack(c: String) -> void:
	if c != "shelf":
		Events.sfx.emit("land", Game.player.global_position)
		story.aside([["Alder Finch", "Now they're rolling the other way."], ["Nessa Finch", "That's not better. That's just different."], ["Lloyd (thought)", "Lift the corner that sank the most. Which was nine."]])
		return
	flags()["bread"] = true
	Events.sfx.emit("build", Game.player.global_position)
	Juice.dust_ring(story.get_parent(), corner("shelf"), .8)
	put("bread", "end")
	_scene([
		["Alder Finch", "It's... it's staying."],
		["Nessa Finch", "Don't breathe on it."],
		["Alder Finch", "It's flat, Ness. It's the same height all the way across."],
		["Nessa Finch", "He's crying on the dough again. It's all right. It's cheaper than salt."],
		["Nessa Finch", "Eight silver. And a loaf for every one of yours, every morning. People who've had breakfast dig straighter."],
	], "nessa", func(_c: String) -> void:
		story.pay(8, "Finch's bakery, one level floor")
		story.like("alder", 32)
		story.like("nessa", 32)
		OpenRules.like_all(st(), 3)
		finish("bread"))


# --- 7. three letters ------------------------------------------------------------------------------------------------------

func _letters_start(_k: String) -> void:
	_scene([
		["Wenna Hale", "Thirty-one letters for Farside, and for the first time in my life I can just walk over there. So naturally I've turned my ankle."],
		["Lloyd", "On the bridge?"],
		["Wenna Hale", "Dancing on the bridge."],
		["Wenna Hale", "Twenty-eight have gone. These three won't keep. Would you?", [["yes", "Give them here."], ["no", "Not today."]]],
	], "wenna", func(c: String) -> void: if c == "yes": put("letters", "carry"))


func _letter(key: String) -> bool:
	_scene([
		["Elspeth Rowe", "That's my sister's hand. She lives behind your baker's. We've not spoken since the ferry sank."],
		["Elspeth Rowe", "'Dear El. I can see your washing from here. The blue doesn't suit you. Come to supper.'"],
		["Elspeth Rowe", "...A whole year, and that's what she says. I'd better wear the blue."],
	] if key == "elspeth" else [
		["Padric Rowe", "From Tobiah! 'Queen takes bishop.' Queen takes... I'd no bishop there."],
		["Padric Rowe", "We've been playing by shouting across the water. I think we've been on different boards since August."],
		["Lloyd", "Who's winning?"],
		["Padric Rowe", "Both of us, by a distance."],
	], key, func(_c: String) -> void:
		flags()["let_" + key] = true
		story.like(key, 16)
		_letters_check())
	return true


func _letter_box() -> void:
	flags()["let_box"] = true
	_scene([
		["Lloyd (thought)", "'Whoever lives in the house with the blue door.' No name."],
		["Javier", "The sender's on the back, sir. It's from you. Last spring."],
		["Lloyd", "What does it say?"],
		["Javier", "You had me post it, so I couldn't help seeing. It says 'Sorry about the fence.'"],
		["Lloyd (thought)", "So he'd started. Before me. One fence at a time."],
	], "", func(_c: String) -> void: _letters_check())


func _letters_check() -> void:
	if DOOR_LETTERS.all(func(k): return flags().has("let_" + k)): put("letters", "tell")
	else:
		build("letters")
		story.refresh_objective()


func _letters_end() -> bool:
	_scene([
		["Wenna Hale", "All three? You didn't read them?"],
		["Lloyd", "They were read at me."],
		["Wenna Hale", "Twelve silver, that's the rate. I'd have paid double to see Elspeth's face. Was it the blue?"],
		["Lloyd", "It was the blue."],
	], "wenna", func(_c: String) -> void:
		story.pay(12, "Post, three letters")
		story.like("wenna", 28)
		finish("letters"))
	return true


# --- 8. something eats the mortar -----------------------------------------------------------------------------------------------

func _mortar_start(k: String) -> void:
	var who := str(OpenPeople.FOLK[k].name)
	_scene([
		[who, "You look at walls. Go and look at the west one, just inside the gate. Somebody's been licking it."],
		["Lloyd", "Licking it."],
		[who, "The stones are there. It's what goes between them that's gone. Clean as a plate."],
	], k, func(_c: String) -> void:
		put("mortar", "wall")
		st().side.mortar["who"] = k)


func _mortar_wall() -> void:
	st().side.mortar["left"] = 3
	_scene([
		["Lloyd (thought)", "No tool marks. The lime's been rasped out, a hand deep, and only the lime. Whatever did this has a tongue like a file and very particular tastes."],
		["Javier", "There's a white trail going out through the gate, sir."],
		["Lloyd", "Crumbs. It's a messy eater."],
		["Javier", "I'd like to go first. You may take that as professional or affectionate."],
	], "", func(_c: String) -> void: put("mortar", "hunt"))


func on_kill(kind: String, pos: Vector3) -> void:
	if kind != "gravelback": return
	if at("mortar") == "hunt" and pos.distance_to(CLAY) < 60.0:
		st().side.mortar["left"] = int(st().side.mortar.get("left", 3)) - 1
		if int(st().side.mortar.left) <= 0:
			put("mortar", "tell")
			get_tree().create_timer(2.0).timeout.connect(func() -> void: story.aside([["Javier", "Three fewer masons in the world, sir."], ["Lloyd", "Un-masons."], ["Javier", "I'll have the bill of fare corrected."]]))
	elif flags().has("storm_foes") and pos.distance_to(Vector3(-161, 6, 63)) < 70.0:
		flags()["storm_foes"] = maxi(0, int(flags().storm_foes) - 1)


func _mortar_end() -> bool:
	var k := str(st().side.mortar.get("who", "hew"))
	var who := str(OpenPeople.FOLK[k].name)
	_scene([
		["Lloyd", "Gravelbacks. Three. They've been eating the wall for the lime."],
		[who, "We've a word for things that eat walls. We used to say it was frost."],
		[who, "There's thirty silver from the guild for whoever stops it. And the shells are good stone. Better than ours, if I'm honest. It's been sorting it for us."],
	], k, func(_c: String) -> void:
		story.pay(30, "Guild, for the west wall")
		st().stock.stone = float(st().stock.stone) + 16.0
		for f in ["hew", "rufus", "hilde"]: story.like(f, 18)
		OpenRules.like_all(st(), 3)
		finish("mortar"))
	return true


func spawn_gravelbacks(pos: Vector3, n: int, tale := "", asleep := true) -> Array:
	var out := []
	for e in get_tree().get_nodes_in_group("enemies"):
		if tale != "" and e is Gravelback and e.tale == tale and e.hp > 0.0: e.queue_free()
	for i in n:
		var g := Gravelback.new()
		var a := TAU * i / n + .4
		var p := pos + Vector3(cos(a), 0, sin(a)) * (0.0 if n == 1 else 3.4)
		p.y = Game.height_at(p.x, p.z) + .1
		g.dormant = asleep
		g.tale = tale
		g.home = p
		g.position = p
		g.rotation.y = a * 2.0
		story.get_parent().add_child(g)
		out.append(g)
	return out


## What climbs out of the river on the night of the flood.
func storm() -> void:
	if not flags().has("storm_foes"): flags()["storm_foes"] = 2
	if int(flags().storm_foes) > 0:
		for g: Gravelback in spawn_gravelbacks(Vector3(-161, 6, 63), int(flags().storm_foes), "storm", false): g.sight = 30.0


# --- 9. honest weights ----------------------------------------------------------------------------------------------------------------

func _scales_start(_k: String) -> void:
	_scene([
		["Ottilie Reeve", "Would you call that a pound of lime?"],
		["Lloyd", "I'd call it a good handful."],
		["Ottilie Reeve", "Cosmo calls it a pound. I've no proof. I've a kiln full of cracked bowls and a feeling."],
		["Lloyd", "What's the heaviest thing you know the weight of?"],
		["Ottilie Reeve", "My jug. Filled to the line, it's two pounds exactly. I made it. I checked it against my conscience."],
		["Ottilie Reeve", "Take it. Don't drop it. You've a history."],
	], "ottilie", func(_c: String) -> void: put("scales", "weigh"))


func _scales_weigh() -> void:
	put("scales", "pan")
	Events.sfx.emit("place", Game.player.global_position)
	_scene([
		["Lloyd (thought)", "Two pounds of water. Cosmo's scales say two and a half. So every pound he sells is four fifths of one."],
		["Lloyd (thought)", "Water doesn't lie, and the beam looks straight. Something's helping."],
	])


func _scales_pan() -> void:
	put("scales", "face")
	_scene([
		["Lloyd (thought)", "A copper washer, stuck on with honey. It's not even in the middle."],
		["Javier", "You look offended, sir."],
		["Lloyd", "It's the workmanship."],
	])


func _scales_face() -> bool:
	_scene([
		["Cosmo Vane", "My lord! Browsing?"],
		["Lloyd", "This was under your pan."],
		["Cosmo Vane", "Ah. That's... that's been there since my uncle."],
		["Cosmo Vane", "What happens now?", [["fix", "It goes in the river, and everyone gets a true pound."], ["deal", "It goes in the river, and I buy at what things cost you."], ["coin", "That depends. What's my silence worth?"]]],
	], "cosmo", _scales_choice)
	return true


func _scales_choice(c: String) -> void:
	if c == "": c = "fix"
	flags()["scales"] = c
	if c == "fix":
		story.like("ottilie", 34)
		story.like("cosmo", -4)
		OpenRules.like_all(st(), 6)
		_scene([["Cosmo Vane", "Everyone?"], ["Lloyd", "Everyone. You'll sell less air. You'll be amazed how many come back for the rest."], ["Cosmo Vane", "...My uncle would have offered you a washer of your own."]], "cosmo", func(_x: String) -> void: finish("scales"))
	elif c == "deal":
		story.like("ottilie", 18)
		story.like("cosmo", -10)
		_scene([["Cosmo Vane", "At cost? At COST? You've a face like a choirboy and you've just been through my pockets."]], "cosmo", func(_x: String) -> void: finish("scales"))
	else:
		story.pay(40, "Cosmo Vane, for not mentioning it")
		flags()["coin_day"] = story.day()
		_scene([["Cosmo Vane", "Forty. And we never spoke."], ["Javier", "I was standing here, sir. I'd like that noted."]], "cosmo", func(_x: String) -> void: finish("scales"))


# --- 10. the string is never wrong --------------------------------------------------------------------------------------------------------

func _tilda_start(_k: String) -> void:
	_scene([
		["Tilda Brask", "Can I ask you something? How do you know a wall's straight? Really know?"],
		["Lloyd", "You hang a weight on a string. The string's never wrong. It's got nowhere to go but down."],
		["Tilda Brask", "That's all?"],
		["Lloyd", "That's most of it. The rest is believing the string when you don't like what it says."],
		["Lloyd", "There are three bits of old wall on the green by the chapel. One of them's true. Come and tell me which."],
	], "tilda", func(_c: String) -> void: put("tilda", "walls"))


func _tilda_wall(w: String) -> void:
	flags()["wall_" + w] = true
	story.aside([["Lloyd (thought)", WALLS[w][2]]])
	props.draw("tilda")
	if WALLS.keys().all(func(k): return flags().has("wall_" + k)): put("tilda", "say")
	else:
		build("tilda")
		story.refresh_objective()


func _tilda_say() -> bool:
	_scene([
		["Tilda Brask", "The tidy one's lovely. But the string hates it."],
		["Tilda Brask", "It's the ugly one. Is it the ugly one?", [["string", "What does the string say?"], ["tidy", "I'd have said the tidy one."]]],
	], "tilda", func(c: String) -> void:
		_scene(([["Tilda Brask", "The string says it's the ugly one."], ["Lloyd", "Then it's the ugly one, and you're a builder."]] if c != "tidy" else
			[["Tilda Brask", "...No. No, you're testing me. It's the ugly one. I believe the string."], ["Lloyd", "Good. That was the lesson."]]) + [
			["Tilda Brask", "What do I build?"],
			["Lloyd", "People carry things along this road all day and there's nowhere to put them down. A bench. A wall to lean on. You lay it out, I'll pass the blocks."],
		], "tilda", func(_x: String) -> void:
			st().side.tilda["from"] = _blocks()
			put("tilda", "bench")))
	return true


func _blocks() -> int:
	var b := Builder.get_instance()
	return b.count_near(BENCH, 3.4) if b else 0


func _bench_count() -> int:
	return clampi(_blocks() - int(st().side.get("tilda", {}).get("from", 0)), 0, BENCH_BLOCKS)


func _tilda_end() -> void:
	_summon("tilda")
	put("tilda", "end")
	_scene([
		["Tilda Brask", "It's a bench."],
		["Javier", "It's a wall, miss."],
		["Tilda Brask", "It's a wall you can sit on. That's a bench with ambition."],
		["Lloyd (thought)", "She's checked it with the string. Twice. Then she checked the string."],
	], "tilda", func(_c: String) -> void:
		story.like("tilda", 36)
		st().folk.tilda.skill = float(st().folk.tilda.skill) + .5
		OpenRules.like_all(st(), 3)
		finish("tilda"))


# --- time passing ------------------------------------------------------------------------------------------------------------------------------

func on_hour(hour: int) -> void:
	if hour == 7 and flags().has("goat_day") and not flags().has("goat_back") and story.day() > int(flags().goat_day):
		flags()["goat_back"] = true
		props.draw("goat")
	if hour == 10 and flags().has("coin_day") and not flags().has("coin_out") and story.day() > int(flags().coin_day):
		flags()["coin_out"] = true
		story.like("ottilie", -34)
		OpenRules.like_all(st(), -8)
		story.aside([["Javier", "Ottilie's found out about the washer, sir. And about the forty."], ["Lloyd", "How?"], ["Javier", "Cosmo told her. He's entered it as a business expense."]])
	props.on_hour(hour)


func _physics_process(delta: float) -> void:
	_tick -= delta
	if _tick > 0.0 or story == null or Game.player == null: return
	_tick = .25
	if at("tilda") == "bench":
		var n := _bench_count()
		if n != _bench_from:
			_bench_from = n
			story.refresh_objective()
		if n >= BENCH_BLOCKS and not story._dialogue_open() and not Game.player.input_locked:
			var b := Builder.get_instance()
			if b and b.active: b.toggle()
			_tilda_end()
	# A job that opens up mid-day (Pim and his goat) appears without a reload.
	if available("goat") and not flags().has("at_pim"): build("goat")
	if carry != "" and Game.player._dead: carry = ""
	if carry == "" and at("goat") == "up" and _uses.get("goat", []).is_empty(): build("goat")
