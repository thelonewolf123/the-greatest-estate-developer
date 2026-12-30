class_name TribeDressing
extends SiteDressing
## The Iron Sand village: gates and palisade across the two roads, the kettle, the smelters, the
## racks, the loom and the yard where stones are lifted before breakfast. Models are places.py's.
const HEART := Vector2(390, 138)
const RING := 30.0
const GYM := Vector2(401.5, 146.6)

## The tribe lifts gold until Lloyd is paid with it and cuts them the same in stone. [model, x, z, yaw]
const WEIGHTS := [["gym_boar", 402.0, 147.0, -2.264], ["gym_rack", 407.1, 144.1, -1.125], ["gym_bench", 411.8, 149.0, PI]]
var _gold: Node3D
var _stone: Node3D


func _ready() -> void:
	name = "IronSand"
	_gate(360.6, 140.2, atan2(-.99, .15))
	_gate(366.2, 119.0, atan2(-.64, -.77))
	# Trunks from gate to gate, round behind the lodge, and down to the southern huts.
	for run in [[185.0, 209.5, 3], [226.5, 264.0, 5], [116.0, 167.5, 7]]:
		for i in int(run[2]):
			var a := deg_to_rad(lerpf(run[0], run[1], (i + .5) / run[2]))
			place("palisade", HEART.x + cos(a) * RING, HEART.y + sin(a) * RING, PI / 2 - a, 1.0, -.05)
	# The meeting place in the middle, where every road of the village comes together.
	place("stone_ring", 389.6, 136.8, .4, 1.0, .0, 1.0)
	place("sand_ring", GYM.x, GYM.y, -.695, .86, .02)
	place("rib_arch", 397.2, 143.0, -2.264)
	for s in [-1, 1]: solid(Transform3D(Basis.IDENTITY, Vector3(397.2 - s * 1.55, Game.height_at(397.2, 143.0) + 1.5, 143.0 + s * 1.86)), Vector3(.8, 3, .8))
	all([["totem", 384.4, 126.4, .08], ["totem", 395.6, 126.4, -.08], ["war_drum", 400.4, 126.2, -.25], ["spear_stand", 380.6, 124.6, 0.0], ["cook_fire", 381.4, 146.4, .4],
		["log_seat", 376.6, 143.4, .75], ["log_seat", 383.2, 141.9, -.35], ["pull_bar", 415.0, 144.8, 1.35], ["canopy", 401.8, 130.4, PI], ["tribe_loom", 406.6, 126.8, -PI / 2], ["gym_mirror", 406.0, 150.2, -2.264],
		["smelter", 365.4, 129.0, .75], ["smelter", 369.8, 131.6, .55], ["iron_sand", 364.4, 133.4, .3], ["ingots", 369.4, 134.4, .2], ["sluice", 420.4, 145.2, 2.0], ["hide_rack", 383.4, 152.8, .25], ["meat_rack", 396.0, 154.0, 1.25],
		["feast_table", 385.7, 146.9, PI / 2], ["rug_ring", 393.6, 129.0, .3, .85], ["tribe_pots", 404.6, 131.8, 2.9], ["tribe_pots", 411.8, 133.6, PI + .1],
		["skull_post", 417.6, 133.4, -PI / 2], ["skull_post", 417.6, 142.6, -PI / 2], ["skull_post", 386.8, 158.4, .2], ["skull_post", 393.4, 158.4, -.2],
		["log_seat", 411.0, 141.4, .1], ["log_seat", 404.4, 140.6, -.2]])
	all([["firewood", 377.9, 147.7, 1.1], ["chopping_block", 378.6, 150.2], ["barrel_water", 383.0, 149.9], ["basket_onions", 382.2, 150.5], ["basket_eggs", 378.2, 144.2, 0.0, 1.1], ["sack_grain", 379.4, 143.2, .4], ["crate_cabbages", 381.2, 150.9, .5],
		["timber_pile", 361.9, 125.0, 1.2], ["barrel", 367.6, 133.4], ["bucket", 368.4, 134.0], ["wheelbarrow_earth", 362.6, 135.2, 2.6], ["anvil", 367.4, 126.2, .5], ["chopping_block", 366.6, 125.4, 0.0, 1.0], ["stone_pile", 414.8, 149.4, .4],
		["barrel", 402.2, 124.9], ["trough", 408.6, 134.0, PI / 2 * .1], ["hay_heap", 420.6, 134.2, .6], ["handcart_sacks", 395.4, 149.6, 2.0], ["firewood", 405.4, 133.6, PI], ["basket_laundry", 405.6, 129.4], ["stool", 394.8, 156.0], ["wagon", 371.2, 143.6, 1.4],
		["carry_stone", 422.8, 139.8, .3], ["carry_stone", 423.6, 140.6, 1.0], ["carry_stone", 422.4, 141.0, .7], ["crate", 419.6, 131.4, .3]])
	var poles := [[363.0, 143.8, .3], [371.8, 118.2, .9], [372.2, 133.4, .2], [396.8, 132.6, 2.2], [386.4, 128.4, 1.2], [395.0, 146.9, .1], [386.4, 152.6, 2.9], [407.8, 132.6, 1.6], [408.2, 141.0, .4]]
	for q in poles: place("clan_pole", q[0], q[1], q[2])
	# Lines of cloth and bone from pole to pole over the yard.
	for q in [[4, 3], [3, 5], [5, 6], [3, 7], [5, 8], [2, 4]]:
		var ends := [poles[q[0]], poles[q[1]]].map(func(c: Array) -> Vector3: return Vector3(c[0], Game.height_at(c[0], c[1]) + 4.9, c[1]))
		var way: Vector3 = ends[1] - ends[0]
		var x := way.normalized()
		var z := x.cross(Vector3.UP).normalized()
		place_at("pennants", Transform3D(Basis(x * way.length() / 10.0, Vector3.UP, z), (ends[0] + ends[1]) * .5))
	_gym()
	flush(48.0, 100.0)
	for q in [[394.6, 151.6, "TwistedTree_2", .34], [373.4, 116.6, "CommonTree_4", .62], [416.6, 149.6, "TwistedTree_1", .32], [359.4, 146.8, "CommonTree_3", .8]]:
		Plants.tree(self, q[2], Transform3D(Basis(Vector3.UP, q[0]).scaled(Vector3.ONE * q[3]), Vector3(q[0], Game.height_at(q[0], q[1]) - .1, q[1])), 300)
		solid(Transform3D(Basis.IDENTITY, Vector3(q[0], Game.height_at(q[0], q[1]) + 1.5, q[1])), Vector3(.5, 3, .5))
	for q in [["cook_fire", 381.4, 146.4, 2.0, 8.0], ["smelter", 365.4, 129.0, 1.3, 5.5], ["smelter", 369.8, 131.6, 1.3, 5.5], ["meat_rack", 396.0, 154.0, .5, 3.0]]:
		var tall := 2.0 if q[0] == "smelter" else .4
		fire(Vector3(q[1], Game.height_at(q[1], q[2]) + tall, q[2]), q[3], q[4], true)
	var spots := []
	for i in 34:
		var a := deg_to_rad(lerpf(116.0, 264.0, i / 33.0))
		spots.append([HEART.x + cos(a) * RING, HEART.y + sin(a) * RING, 1.0, 4])
	weeds(spots + [[365.4, 128.0, 2.2, 8], [420.4, 145.2, 2.4, 12], [413.4, 146.0, 1.8, 6], [407.6, 147.4, 1.2, 6], [384.4, 126.4, .7, 5], [395.6, 126.4, .7, 5], [383.4, 152.6, 2.0, 8]], 21)


func _gate(x: float, z: float, yaw: float) -> void:
	var at := place("tribe_gate", x, z, yaw)
	for s in [-1, 1]: solid(at * Transform3D(Basis.IDENTITY, Vector3(s * 4.3, 2.4, 0)), Vector3(.9, 4.8, 1.6))


func _gym() -> void:
	_gold = Node3D.new()
	_stone = Node3D.new()
	for set: Array in [[_gold, ""], [_stone, "_stone"]]:
		add_child(set[0])
		for q: Array in WEIGHTS:
			var at := Transform3D(Basis(Vector3.UP, q[3]), Vector3(q[1], Game.height_at(q[1], q[2]), q[2]))
			EstateSkin.scatter(set[0], q[0] + set[1], [at], 150.0, true)
	for q: Array in WEIGHTS:
		var at := Transform3D(Basis(Vector3.UP, q[3]), Vector3(q[1], Game.height_at(q[1], q[2]), q[2]))
		for b: Array in {"gym_boar": [[0, 1.0, 0, 2.0, 2.0, 1.7]], "gym_rack": [[0, .8, .1, 3.4, 1.6, 1.0]], "gym_bench": [[0, .9, 0, 2.5, 1.8, 1.2], [2.75, .6, .1, 2.0, 1.2, 1.9]]}[q[0]]:
			solid(at * Transform3D(Basis.IDENTITY, Vector3(b[0], b[1], b[2])), Vector3(b[3], b[4], b[5]))
	var beat := Timer.new()
	beat.wait_time = 1.7
	beat.autostart = true
	beat.timeout.connect(_paid)
	add_child(beat)
	_paid()


## Chapter 32: "payment in the exercise gear the tribe uses now".
func _paid() -> void:
	var paid: bool = Game.state.get("estate", {}).get("done", {}).has("ice_contract")
	_gold.visible = not paid
	_stone.visible = paid
