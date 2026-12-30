class_name EstateTraces
extends EstateSteps
## What the steps leave behind where nothing gets built: the desk he drew at, a lantern by the air
## pocket, the board with the baron's words. A quest's traces come one step at a time, stay a moment
## after its last step, and are cleared away when the next quest gets going.

## quest: [place, what each step puts down, {step: what lies there until then, one group to a stroke}]
## A thing: [model, x, z, yaw, height, size]; "~model" is a plan only Lloyd sees, "@words" are painted on.
const LEFT := {
	"warrant": ["manor", [[["drawing_table", 1.5, -2.7, -1.3], ["stool", .75, -2.9, .3]], [["ledger", 1.45, .25, .3, .02], ["~hut_10x9_out", 1.6, .1, .5, .03, .10]], [["letters", 1.1, 2.7, .4, .02], ["candlestick", 1.5, 2.9, 0]]]],
	"summon": ["yard", [[["sack", -5.5, .7, .4], ["bucket", -5.0, 1.0, 1.0]], [["survey_stakes", -1.5, -1.1, 0], ["survey_stakes", -1.5, 1.1, 0]], [["level_staff", 2.4, -1.0, .4], ["survey_arrow", 1.4, 1.1, .3]], [["dig_hole", 7.0, 0, .5, -.02]]],
		{3: [[["outcrop", 7.0, 0, .4, -.05, .62]]]}],
	"safety": ["drillField", [[["helmet_rack", -2.2, -1.5, .1]], [["tool_rack", 2.7, -1.4, -.1], ["wheelbarrow", 3.4, .6, 1.9]]]],
	"briefing": ["yard", [[["travel_desk", -2.4, -1.2, .3], ["ledger", -2.4, -1.15, .3, .80]], [["drawing_table", 2.4, -1.2, -.3], ["brick_pile", 3.6, -.6, .2], ["ondol_flag", 2.2, 1.3, .4]]]],
	"challenge": ["court", [[["spear_stand", -2.6, -1.9, .1]], [["travel_desk", 2.4, -1.4, -.3], ["letters", 2.4, -1.35, -.2, .80]]]],
	"sleep": ["manor", [[["stool", .9, -2.9, .2], ["candlestick", .9, -2.9, 0, .46]], [["stool", 1.0, .2, .5], ["mug", 1.0, .25, 0, .46], ["loaf", .9, .12, 0, .46]], [["chair", 1.1, 2.7, -2.2], ["stool", 1.75, 2.5, .4], ["ledger", 1.75, 2.5, .8, .46]]]],
	"drill": ["yard", [[["survey_arrow", -11.7, .5, .3], ["bucket", -11.9, -.6, 0]], [["survey_arrow", .7, .5, .3]], [["survey_arrow", 11.7, .5, .3], ["bench", 12.3, -.9, .2], ["jug", 12.3, -.7, 0, .50], ["boots", 11.7, -1.2, .4]]],
		{0: [[["~survey_arrow", -11.7, .5, .3, 0, 1.6]]], 1: [[["~survey_arrow", .7, .5, .3, 0, 1.6]]], 2: [[["~survey_arrow", 11.7, .5, .3, 0, 1.6]]]}],
	"lesson": ["court", [[["pell", -2.7, -.9, .2]], [["rolled_rug", 2.3, -.9, .3], ["lantern", 3.0, -.3, 0, .40]]]],
	"circle": ["yard", [[["stool", -2.3, -.8, .3], ["ledger", -2.3, -.8, .5, .46]], [["dirt_circle", 2.2, .2, .3, .03]]]],
	"stance": ["yard", [[["chair", -3.6, -1.9, .1], ["bench", -5.0, -1.9, 1.57]], [["survey_stakes", 0, -1.2, 0], ["survey_stakes", 0, 1.2, 0]], [["spear_stand", 3.6, -1.9, 0], ["shovel", 3.8, -1.2, .5]]]],
	"letters": ["court", [[["travel_desk", -2.4, -1.3, .3], ["letters", -2.4, -1.25, .5, .80]], [["stool", 2.2, -.9, 0], ["letters", 2.2, -.9, 1.2, .46], ["candlestick", 2.3, -1.0, 0, .46]]]],
	"mouse": ["yard", [[["survey_stakes", 3.4, -1.5, 0], ["survey_stakes", 3.4, 1.5, 0]], [["dig_hole", 3.4, 0, .3, -.02, .85]]]],
	"route": ["east", [[["basket_onions", -2.1, -1.0, .4], ["jug", -1.7, -1.2, 0]], [["level_staff", 2.4, -.9, .3], ["survey_arrow", 2.6, .5, .3]]]],
	"grade": ["works", [[["survey_stakes", -1.5, -2.9, 0], ["survey_arrow", -2.1, 1.2, .3]], [["~road_bed", 0, 0, 0, .03], ["level_staff", 2.6, 2.9, .3]]]],
	"trapped": ["seam", [[["lantern", -1.9, -1.3, 0, .40]], []],
		{1: [[["spoil_heap", 2.0, -1.8, .3, 0, .62], ["stone_pile", 1.6, -2.3, .5]], [["stone_pile", 2.3, .1, 1.2, 0, 1.2]], [["spoil_heap", 2.1, 1.9, 1.5, 0, .55], ["stone_pile", 1.5, 2.4, 2.4]]]}],
	"double": ["mine", [[["survey_arrow", -2.3, -.9, .3]], []],
		{1: [[["spoil_heap", 2.4, -1.8, .3, 0, .62], ["stone_pile", 1.9, -2.3, .5]], [["stone_pile", 2.5, .1, 1.2, 0, 1.3]], [["spoil_heap", 2.5, 1.9, 1.5, 0, .55], ["stone_pile", 1.8, 2.4, 2.4]]]}],
	"return": ["mine", [[["survey_arrow", -3.6, 1.0, .3], ["level_staff", -3.8, -1.1, .3]], [["crate", .4, -1.4, .3]], [["ladder", 3.8, -1.9, .2]]],
		{1: [[["axe", .3, -.7, .9, .05]]]}],
	"arash": ["gate", [[["stool", -2.2, -1.0, .2], ["candlestick", -2.2, -1.0, 0, .46]], [["bucket", 2.1, -.8, 0], ["barrel_water", 2.7, -1.2, 0], ["mug", 1.7, -1.0, 0]]]],
	"protein": ["orcs", [[["skull_post", -2.7, -1.6, .2]], [["lift_stones", 2.6, -1.7, .1]]],
		{0: [[["tarpaulin", -2.7, -1.6, .2]]]}],
	"ice_contract": ["orcs", [[["ingots", -2.6, -1.3, .3], ["scales", -1.9, -1.5, .2]], [["standing_stone", 2.7, -1.4, .3]]]],
	"missing": ["flog", [[["stook", -2.4, -.9, .4, -.35, .7], ["tag", -1.7, -.9, 0, .1]], [["cairn", 2.6, -1.1, .2, 0, .8], ["survey_arrow", 1.9, .8, .3]]]],
	"reckoning": ["flog", [[], [["crate", .5, -1.3, .2], ["ledger", .5, -1.3, .5, .45], ["candlestick", .72, -1.4, 0, .45]], []]],
	"friends": ["orcs", [[["meat_rack", -2.2, -1.6, .1], ["ice_bale", -.3, -1.7, .2]], [["board_sign", 2.3, -1.4, -.2], ["@KEEP IT SHUT\nKEEP IT DARK\nKEEP IT DRY", 2.3, -1.4, -.2, 1.9, .20]]]],
	"creditors": ["manor", [[["travel_desk", 1.5, -2.6, -.4], ["letters", 1.5, -2.6, .2, .80]], [["stool", 1.3, .2, 0], ["ledger", 1.3, .2, .4, .46]], [["chair", 1.2, 2.8, -2.4], ["mug", 1.5, 2.2, 0]]]],
	"terms": ["court", [[["travel_desk", -2.4, -1.3, .3], ["ledger", -2.4, -1.25, .3, .80]], [["stool", 2.2, -.9, 0], ["scales", 2.2, -.9, .3, .46], ["letters", 1.6, -1.2, .3, .02]]]],
	"drawing": ["yard", [[["heap_peat", -3.6, -1.3, .2, 0, .7], ["survey_stakes", -3.2, 1.2, 0]], [["bucket", .7, -.9, 0], ["sack", -.5, -1.1, .4]], [["lantern", 3.9, -1.1, 0, .40], ["lantern", 2.2, -1.2, 0, .40], ["lantern", 3.1, 1.3, 0, .40]]]],
	"plans": ["manor", [[["~survey_stakes", 1.6, -.2, 0, .02], ["~survey_stakes", 1.6, 3.2, 0, .02]], [["~hut_10x9_out", 1.6, 1.5, .5, .03, .13]]]],
	"ultimatum": ["court", [[["notice_board", -2.5, -1.7, .2]], [["tool_rack", 2.3, -1.6, -.1], ["handcart_sacks", 4.0, -1.0, .4]]]],
	"devil": ["lacona", [[["trunk", -2.5, -.4, .3]], [["letters", 1.9, .7, .6, .02], ["mug", 2.4, .2, 0, .0]]]],
}
## Under the hill, where only the lanterns light things (at the mine's mouth: past the middle).
const BELOW := ["trapped", "double", "return"]


## Whose traces lie about now: [quest, steps done, strokes made of the next].
static func now(estate: Dictionary, active: String) -> Array:
	var lying := []
	if active == "" or (int(estate.stage) == 0 and int(estate.count) == 0):
		var last := ""
		for quest: Dictionary in Data.quests:
			if quest.id == active: break
			if estate.done.has(quest.id): last = quest.id
		if LEFT.has(last): lying.append([last, DONE, 0])
	if LEFT.has(active): lying.append([active, int(estate.stage), int(estate.count)])
	return lying


static func lay(root: Node3D, quest: String, stage: int, count: int) -> void:
	var place: Vector3 = Game.world.place_position(LEFT[quest][0])
	var spot := Node3D.new()
	spot.position = place
	root.add_child(spot)
	var steps: Array = LEFT[quest][1]
	for i in mini(stage, steps.size()):
		for thing: Array in steps[i]: _drop(spot, thing, place, quest)
	if LEFT[quest].size() < 3: return
	for i: int in LEFT[quest][2]:
		var groups: Array = LEFT[quest][2][i]
		if stage > i: continue
		for thing: Array in groups.slice(count if stage == i else 0).reduce(func(all: Array, g: Array) -> Array: return all + g, []): _drop(spot, thing, place, quest)


static func _drop(root: Node3D, thing: Array, place: Vector3, quest: String) -> void:
	var id: String = thing[0]
	var at := _at(thing[1], thing[4] if thing.size() > 4 else 0.0, thing[2], thing[3], thing[5] if thing.size() > 5 and not id.begins_with("@") else 1.0)
	at.origin.y += Game.height_at(place.x + thing[1], place.z + thing[2]) - place.y
	if id.begins_with("@"): _words(root, id.substr(1), at * Transform3D(Basis.IDENTITY, Vector3(0, 0, .08)), thing[5], Color("#2a1d12"))
	elif id.begins_with("~"): _ghost(root, id.substr(1), at, 60)
	else:
		var node := _put(root, id, at, 60)
		if quest in BELOW and (quest == "trapped" or thing[1] > 0): _lit_below(node)
