class_name TribeDressing
extends SiteDressing
## The Iron Sand village: gates and palisade across the two roads, the kettle, the smelters, the
## racks, the loom and the yard where stones are lifted before breakfast. Models are places.py's.
const HEART := Vector2(390, 138)
const RING := 30.0


func _ready() -> void:
	name = "IronSand"
	_gate(360.6, 140.2, atan2(-.99, .15))
	_gate(366.2, 119.0, atan2(-.64, -.77))
	# Trunks from gate to gate, round behind the lodge, and down to the southern huts.
	for run in [[185.0, 209.5, 3], [226.5, 264.0, 5], [116.0, 167.5, 7]]:
		for i in int(run[2]):
			var a := deg_to_rad(lerpf(run[0], run[1], (i + .5) / run[2]))
			place("palisade", HEART.x + cos(a) * RING, HEART.y + sin(a) * RING, PI / 2 - a, 1.0, -.05)
	all([["totem", 384.4, 126.4, .08], ["totem", 395.6, 126.4, -.08], ["war_drum", 400.4, 126.2, -.25], ["spear_stand", 380.6, 124.6, 0.0], ["cook_fire", 381.4, 146.4, .4],
		["log_seat", 376.6, 143.4, .75], ["log_seat", 384.0, 142.6, -.35], ["iron_weights", 404.0, 145.6, 0.0], ["pull_bar", 413.4, 145.8, 1.35], ["canopy", 401.8, 130.4, PI], ["tribe_loom", 406.6, 126.8, -PI / 2],
		["smelter", 365.4, 129.0, .75], ["smelter", 369.8, 131.6, .55], ["iron_sand", 364.4, 133.4, .3], ["ingots", 369.4, 134.4, .2], ["sluice", 420.4, 145.2, 2.0], ["hide_rack", 383.4, 152.4, .25], ["meat_rack", 397.6, 149.0, 1.25],
		["skull_post", 417.6, 133.4, -PI / 2], ["skull_post", 417.6, 142.6, -PI / 2], ["skull_post", 386.8, 158.4, .2], ["skull_post", 393.4, 158.4, -.2],
		["log_seat", 410.6, 141.9, .1], ["log_seat", 400.6, 141.9, -.06]])
	all([["firewood", 377.9, 139.9 + 7.8, 1.1], ["chopping_block", 378.6, 150.2], ["barrel_water", 384.9, 148.4], ["basket_onions", 383.9, 149.2], ["basket_eggs", 378.2, 144.2, 0.0, 1.1], ["sack_grain", 385.2, 144.9, .4], ["crate_cabbages", 384.6, 150.0, .5],
		["timber_pile", 361.9, 125.0, 1.2], ["barrel", 367.6, 133.4], ["bucket", 368.4, 134.0], ["wheelbarrow_earth", 362.6, 135.2, 2.6], ["anvil", 367.4, 126.2, .5], ["chopping_block", 366.6, 125.4, 0.0, 1.0], ["stone_pile", 414.8, 149.4, .4],
		["barrel", 402.2, 124.9], ["trough", 408.6, 134.0, PI / 2 * .1], ["hay_heap", 420.6, 134.2, .6], ["handcart_sacks", 396.4, 141.0 + 1.6, 2.5], ["firewood", 405.4, 133.6, PI], ["basket_laundry", 405.6, 129.4], ["stool", 399.2, 151.4], ["wagon", 371.2, 143.6, 1.4],
		["carry_stone", 422.8, 139.8, .3], ["carry_stone", 423.6, 140.6, 1.0], ["carry_stone", 422.4, 141.0, .7], ["crate", 419.6, 131.4, .3]])
	for q in [[363.0, 143.8, .3], [371.8, 118.2, .9], [372.2, 133.4, .2], [396.8, 132.6, 2.2], [386.4, 128.4, 1.2], [396.4, 143.8, .1], [386.4, 152.6, 2.9], [407.8, 132.6, 1.6], [408.2, 141.4, .4]]: place("clan_pole", q[0], q[1], q[2])
	flush(48.0, 100.0)
	for q in [[398.8, 141.9, "TwistedTree_2", .34], [373.4, 116.6, "CommonTree_4", .62], [416.6, 149.6, "TwistedTree_1", .32], [359.4, 146.8, "CommonTree_3", .8]]:
		Plants.tree(self, q[2], Transform3D(Basis(Vector3.UP, q[0]).scaled(Vector3.ONE * q[3]), Vector3(q[0], Game.height_at(q[0], q[1]) - .1, q[1])), 300)
		solid(Transform3D(Basis.IDENTITY, Vector3(q[0], Game.height_at(q[0], q[1]) + 1.5, q[1])), Vector3(.5, 3, .5))
	for q in [["cook_fire", 381.4, 146.4, 2.0, 8.0], ["smelter", 365.4, 129.0, 1.3, 5.5], ["smelter", 369.8, 131.6, 1.3, 5.5], ["meat_rack", 397.6, 149.0, .5, 3.0]]:
		var tall := 2.0 if q[0] == "smelter" else .4
		fire(Vector3(q[1], Game.height_at(q[1], q[2]) + tall, q[2]), q[3], q[4], true)
	var spots := []
	for i in 34:
		var a := deg_to_rad(lerpf(116.0, 264.0, i / 33.0))
		spots.append([HEART.x + cos(a) * RING, HEART.y + sin(a) * RING, 1.0, 4])
	weeds(spots + [[365.4, 128.0, 2.2, 8], [420.4, 145.2, 2.4, 12], [413.4, 146.0, 1.8, 6], [404.0, 148.4, 2.6, 8], [384.4, 126.4, .7, 5], [395.6, 126.4, .7, 5], [383.4, 152.6, 2.0, 8]], 21)


func _gate(x: float, z: float, yaw: float) -> void:
	var at := place("tribe_gate", x, z, yaw)
	for s in [-1, 1]: solid(at * Transform3D(Basis.IDENTITY, Vector3(s * 4.3, 2.4, 0)), Vector3(.9, 4.8, 1.6))
