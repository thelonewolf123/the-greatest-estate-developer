class_name EstateSteps
extends EstateWorks
## What changes under the player's own hands while Lloyd builds: every step, and every stroke of a
## step, leaves something new where they stand. EstateWorks draws the finished works and their
## stages; this one puts up the sites that follow a job stroke by stroke (EstateWorks.strokes).
## Models: asset-src/realism/works_steps.py.


static func site(id: String, state: int, root: Node3D, estate: Dictionary, job := "") -> void:
	var n := func(quest: String) -> int: return strokes(estate, job, quest)
	match id:
		"lane": _model_room(root, n.call("orders"))
		"mine": _claim(root, n.call("fuel"), n.call("bangul"))
		"gate": _first_metre(root, n.call("bangul"), n.call("shield"))
		"seam": _heading(root, n.call("shield"))
		"works": pass
		"quarry": _quarry(root, n.call("quarry"))
		"flog":
			_gorge(root)
			_prison(root, n.call("reckoning"))
		"cave": _laboratory(root, n.call("traps"), n.call("asleep"), n.call("reckoning"))
		"marez": _marez(root, n)
		"ditch": _ditch(root, n.call("drain"), n.call("migration"))
		"farm": _farm(root, n)
		_:
			EstateWorks.site(id, state, root, estate, job)
			return
	_fell(id, true)


## World rectangles where the land has to be open for what lies below it.
static func holes(id: String, estate: Dictionary, job: String, at: Vector3) -> Array:
	var list := []
	match id:
		"works":
			var stage := int(estate.stage) if job == "avenue" else 0
			if stage in [2, 3]: list.append([12.5, -2.6, 17.88, 2.6])
		"cistern":
			var dug := strokes(estate, job, "reservoir")
			if dug >= 4: list.append([-6.65, 1.5, 6.65, 6.5])
			elif dug >= 1: list.append([-6.6, 1.8, 6.6, 6.2])
		"marez":
			if estate.done.has("drain"): list.append([-9.45, -4.05, 9.45, -2.25])
	return list.map(func(r: Array) -> Rect2: return Rect2(at.x + r[0], at.z + r[1], r[2] - r[0], r[3] - r[1]))


## Ground rectangles where no grass should grow. The drained Marez is narrower than the swamp was.
static func bare(id: String, state: int, estate: Dictionary, at: Vector3) -> Array:
	if id == "marez" and estate.done.has("drain"): return [Rect2(at.x - 11.6, at.z - 4.4, 23.0, 13.2), Rect2(at.x - 11.6, at.z - 13.0, 2.8, 9.0)]
	return EstateWorks.bare(id, state, estate, at)


## Painted or chalked words; they face +z of `at`.
static func _words(root: Node3D, text: String, at: Transform3D, size: float, ink := Color("#e9e2d0"), far := 40.0) -> void:
	var label := Label3D.new()
	label.text = text
	label.font_size = 64
	label.pixel_size = size / 64.0
	label.modulate = ink
	label.outline_size = 0
	label.shaded = false
	label.double_sided = false
	label.line_spacing = -8
	label.visibility_range_end = far
	label.transform = at
	root.add_child(label)


## A small warm light that costs nothing from afar.
static func _lamp(root: Node3D, at: Vector3, energy: float, reach: float, hue := Color("#ff9a4c")) -> void:
	var lamp := OmniLight3D.new()
	lamp.position = at
	lamp.light_color = hue
	lamp.light_energy = energy
	lamp.omni_range = reach
	lamp.distance_fade_enabled = true
	lamp.distance_fade_begin = 28
	lamp.distance_fade_length = 10
	root.add_child(lamp)


# --- the market square: a floor to look into, a desk to sign at ------------------------------

## 0 the model floor waits under its cloth, 1 it is shown and warm, 2 the desk stands, 3 (done)
## brochures gone, orders on the spike; then it all moves to the tavern's front, out of the way.
static func _model_room(root: Node3D, n: int) -> void:
	if n < 0: return
	var done := n >= 3
	var show := _at(-3.6, 0, -9.9, .12) if done else _at(-3, 0, -1.75, .12)
	var desk := _at(3.9, 0, -9.7, -.10) if done else _at(0, 0, -1.6)
	_put(root, "ord_sample", show, 60)
	if n == 0: _put(root, "ord_cover", show, 60)
	else:
		_lamp(root, show * Vector3(-1.35, .75, .1), .7, 2.4)
		_fire(root, show * _at(-1.13, .53, 0, -PI / 2), Vector2(.30, .20), 25)
		var smoke := _smoke(show * Vector3(1.0, 1.36, -.36), 7, .09, 2.6, .22)
		root.add_child(smoke)
	if n == 1: _ghost(root, "ord_desk", desk, 45)
	if n >= 2:
		_put(root, "ord_desk", desk, 70)
		_put(root, "ord_papers_few" if done else "ord_papers", desk, 30, false)
		var slate := desk * Transform3D(Basis(Vector3.UP, .35) * Basis(Vector3.RIGHT, -.12), Vector3(-1.52, 0, .18))
		_words(root, "HEATED FLOORS\nlarge or small\n89 rooms sold" if done else "HEATED FLOORS\nlarge or small\n10% off today\nfirst five get\nfree firewood", slate * Transform3D(Basis.IDENTITY, Vector3(0, .93, .0155)), .062, Color("#ece6d6"), 24)
	var bundles := []
	for i in (2 if done else 5): bundles.append((_at(6.0, 0, -9.9) if done else _at(3.0, 0, -1.75)) * _at([-.36, 0, .36, -.18, .18][i], 0.0 if i < 3 else .30, 0, .06 * ((i * 2) % 3 - 1)))
	_many(root, "faggot", bundles, 40, true)


# --- the mine: a signpost, then the shield ------------------------------------------------------

## Before the hill is opened: the sign lies ready (0), stands (1), and the bore is staked out (done).
static func _claim(root: Node3D, n: int, next: int) -> void:
	if n < 0 or next >= DONE: return
	var post := _at(-2.6, 0, 5.4, -PI / 2 + .2) if n >= DONE else _at(-1.3, 0, 2.1, -PI / 2 + .35)
	if n == 0:
		_put(root, "board_sign", Transform3D(Basis(Vector3.UP, .5) * Basis(Vector3.RIGHT, -PI / 2 + .04), Vector3(-1.2, .10, 3.6)), 60)
		_ghost(root, "board_sign", post, 45)
		_strew(root, [["hammer", -2.4, 1.7, .6], ["shovel", -2.7, 2.3, 1.2]], 45)
	else:
		_put(root, "board_sign", post, 70)
		_words(root, "COAL MINE TO COME\nNo beans. No cabbages.\nLloyd Frontera", post * Transform3D(Basis.IDENTITY, Vector3(0, 1.9, .08)), .17, Color("#2a1d12"), 45)
	if n == 1: _strew(root, [["survey_arrow", 1.5, 1.2, .3], ["shovel", -2.2, 1.6, .4]], 45)
	if n >= DONE and next < 0:
		_strew(root, [["survey_stakes", -1.6, -3.3, .1], ["survey_stakes", -1.6, 3.4, .1], ["survey_arrow", -3.4, 0, .3]], 60)
		_ghost(root, "sh_ring", _at(.2, 0, 0), 60)


## In the mine's own light: things made for daylight, lit by the nearest lantern.
static func _lit_below(node: GeometryInstance3D) -> void:
	if node == null: return
	node.layers = 2
	node.material_override = MineDressing.loose()
	node.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF


## The shield at the mountain's mouth: 0 its seat is empty, 1 Bangul is in it and red-hot steel comes
## out behind her, 2 the steel is measured and sorted, done: a metre further in, a ring left behind.
static func _first_metre(root: Node3D, n: int, below: int) -> void:
	if n < 0: return
	if below >= 0:                          # the crew has gone in; the crank and its pipe stay with them
		if below < DONE: _many(root, "sh_pipe", [_at(6.0, 0, 4.6, -.35), _at(11.4, 0, 2.9, -.2)], 60)
		return
	var on := 1.0 if n >= DONE else 0.0
	_put(root, "sh_drum", _at(6.6 + on, 0, 0), 130)
	if on > 0: _put(root, "sh_ring", _at(4.62, .0, 0), 110)
	else: _ghost(root, "sh_ring", _at(8.75, 0, 0), 60)
	_many(root, "timber_pile", [_at(4.6, 0, -4.9, .1)], 80, true)
	_strew(root, [["tool_rack", 1.6, -4.2, 0], ["anvil", -.4, -3.5, .4], ["bucket", .4, -3.1, 0], ["survey_arrow", 3.4, 2.6, .3]], 60)
	if n >= 1:
		_put(root, "sh_hot" if n == 1 else "sh_cut", _at(1.7, .02, 1.25) if n == 1 else _at(.9, .02, 1.7, .2), 60, false)
		_lamp(root, Vector3(1.4, .5, 1.3), 1.1, 4.0, Color("#ff7a2c"))
		root.add_child(_smoke(Vector3(1.6, .2, 1.3), 10, .35, 3.0, .16))
	if n >= 2: _put(root, "sh_cold", _at(-1.0, 0, 3.5, .08), 60)


## The heading in the coal: the shield at the face, the pipe on the ground. 1 scanned ahead, 2 she
## has eaten a metre and left it glowing, 3 cut to length; done: shield down, the seam lies open.
static func _heading(root: Node3D, n: int) -> void:
	if n < 0: return
	for x in [-6.0, 0.0, 6.0]: _lit_below(_put(root, "sh_pipe", _at(x, 0, 2.55, .03), 50, false))
	if n >= DONE:
		_lit_below(_put(root, "sh_plates", _at(10.6, 0, 2.9, .5), 50, false))
		return
	var on := 1.0 if n >= 2 else 0.0
	_lit_below(_put(root, "sh_drum", _at(10.4 + on, 0, 0), 60, false))
	_underground(_put(root, "sh_face", _at(12.5 + on, 0, 0), 60, false))
	_lamp(root, Vector3(9.4 + on, 3.0, .3), 1.5, 4.5, Color("#ffb870"))
	var rings := [_at(7.42, 0, 0)]
	if n >= 2: rings.append(_at(8.43, 0, 0))
	_lit_below(_many(root, "sh_ring", rings, 60, false))
	if n == 1: _ghost(root, "sh_ring", _at(13.2, 0, 0), 50)
	if n >= 2:
		var hot := _put(root, "sh_hot" if n == 2 else "sh_cut", _at(2.6, .04, .95) if n == 2 else _at(3.9, .04, 1.15, .3), 50, false)
		if hot: hot.material_override = MineDressing.loose()
		_lamp(root, Vector3(3.0, .6, 1.0), 1.6, 4.5, Color("#ff7a2c"))
	if n >= 3: _lit_below(_put(root, "sh_cold", _at(4.4, 0, -1.0, .06), 50, false))


# --- rock: the quarry, Flogia gorge, the laboratory ----------------------------------------------

## Two walls of layered rock six metres either side of the way, and in it the granite Lloyd wants:
## 0 as it lies, 1 staked out, 2 painted, then a third of it split at each stroke.
static func _quarry(root: Node3D, n: int) -> void:
	_put(root, "crag", _at(0, 0, -6.6), 260)
	_put(root, "crag", _at(.4, 0, 6.4, PI), 260)
	_put(root, "quarry_bench", _at(-1.6, 0, -5.2), 200)
	var spots := [_at(5.7, 0, -2.45, .16, 1.04), _at(6.3, 0, .15, -.16).scaled_local(Vector3(1.2, 1.24, .96)), _at(5.4, 0, 2.6, .36).scaled_local(Vector3(.95, .78, 1.02))]
	var split := 0 if n < 0 else clampi(n - 2, 0, 3)
	_many(root, "outcrop_split", spots.slice(0, split), 200, true)
	_many(root, "outcrop", spots.slice(split), 200, true)
	if n >= 2 and n < DONE:
		_many(root, "outcrop_marks", spots.slice(split), 60)
		_put(root, "paint_pot", _at(.9, .0, .7, .5), 40, false)
	if n in [0, 1]: _put(root, "paint_pot", _at(-3.6, .0, 1.0, .5), 40, false)
	if n == 1: _strew(root, [["survey_stakes", 3.9, -2.3, PI / 2], ["survey_stakes", 3.9, 1.0, PI / 2], ["survey_arrow", 3.7, .1, 0], ["survey_arrow", -3.0, .8, 1.2]], 60)
	if split < 3 and n >= 2: _ghost(root, "outcrop_marks", spots[split].translated(Vector3(-.012, 0, 0)), 40)
	if n >= DONE: _put(root, "crane", _at(-3.4, 0, 2.5, PI / 2), 200)
	_strew(root, [["ashlar_pile", 9.6, -3.4, .1], ["wheelbarrow", -2.6, -2.0, .5], ["ladder", 1.6, 3.6, PI], ["timber_pile", -4.8, -3.2, .1], ["tool_rack", 2.6, -4.0, 0], ["barrel_water", 2.2, 3.9, 0], ["wagon", 10.6, .4, 1.5]], 110)


## The same rock left alone: a narrow gorge, wet, ferny, with cold mist in it.
static func _gorge(root: Node3D) -> void:
	_put(root, "crag", _at(0, 0, -6.2), 260)
	_put(root, "crag", _at(.4, 0, 6.2, PI), 260)
	var rng := RandomNumberGenerator.new()
	rng.seed = 5
	var ferns := []
	var weeds := []
	for i in 54:
		var side := -1.0 if i % 2 else 1.0
		var at := _at(rng.randf_range(-7.4, 7.4), .0, side * rng.randf_range(2.9, 4.3), rng.randf() * TAU, rng.randf_range(.7, 1.3))
		(ferns if i % 3 else weeds).append(at)
	Plants.scatter(root, "Fern_1", ferns, 70)
	Plants.scatter(root, "wall_weeds", weeds, 60)
	for q in [[-4.6, -4.55, 0.0], [3.4, -4.5, 0.0], [-2.6, 4.55, PI], [4.8, 4.5, PI]]: Plants.put(root, "ivy_tall", _at(q[0], .2, q[1], q[2], 1.25), 80)
	Plants.scatter(root, "Rock_Medium_2", [_at(-6.6, -.1, 3.3, .5, .5), _at(5.8, -.1, -3.4, -.2, .42), _at(1.4, -.1, 3.6, 1.4, .3)], 110, true)
	var fog := _smoke(Vector3(0, .5, 0), 14, 3.0, 15.0, .15)
	fog.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	fog.emission_box_extents = Vector3(7, .2, 3.4)
	fog.gravity = Vector3(.006, .003, 0)
	fog.initial_velocity_min = .02
	fog.initial_velocity_max = .10
	fog.visibility_range_end = 80
	root.add_child(fog)


## Two cells in the gorge's wall by the way out. 0 hidden by timber panels, 1 the lever is down: panels
## aside, bars up; done: his steel chest stands open too.
static func _prison(root: Node3D, n: int) -> void:
	if n < 0: return
	var front := _at(-3.0, 0, -3.05, .04)
	var open := n >= 1
	_put(root, "prison_front", front, 90)
	if not open: _put(root, "prison_bars", front, 60)
	_many(root, "prison_panel", [front * _at(-3.05 if open else -1.19, 0, .17), front * _at(3.05 if open else 1.19, 0, .17)], 90, true)
	# The gorge grows back round what was cut into it.
	Plants.scatter(root, "Rock_Medium_2", [front * _at(-3.5, -.15, -.5, .6, .62), front * _at(3.45, -.15, -.45, 2.2, .55), front * _at(-1.2, 2.72, -.75, 1.4, .42), front * _at(1.6, 2.70, -.70, 3.0, .5)], 110, true)
	Plants.scatter(root, "Fern_1", [front * _at(-3.0, 0, .45, 1), front * _at(3.0, 0, .55, 2, .8), front * _at(.2, 2.9, -.3, 3, .7), front * _at(-2.2, 2.9, -.25, 4, .8)], 60)
	Plants.put(root, "ivy_tall", front * _at(2.45, .5, .06, 0, .9), 70)
	var lever := front * _at(1.35, 0, 1.55, .3)
	_put(root, "lever_base", lever, 50)
	_put(root, "lever_arm", lever * Transform3D(Basis(Vector3.BACK, -.85 if open else .62), Vector3(0, .30, 0)), 50)
	if open: _lamp(root, front * Vector3(0, 1.4, -.5), .9, 3.4)
	else: _ghost(root, "lever_arm", lever * Transform3D(Basis(Vector3.BACK, -.85), Vector3(0, .30, 0)), 30)
	var chest := _at(3.1, .0, -1.75, -.12)
	_put(root, "steel_chest", chest, 60)
	_put(root, "steel_lid", chest * Transform3D(Basis(Vector3.RIGHT, -1.75 if n >= DONE else 0.0), Vector3(0, .56, -.36)), 60)
	if n >= DONE: _lamp(root, chest * Vector3(0, .7, .1), .7, 2.2, Color("#8fe8c8"))
	_strew(root, [["lantern", 2.1, -1.9, .4], ["crate", 4.6, -2.3, .3]], 50)


## Ruperlan's laboratory, open to the west. Traps: 0 nothing to be seen, 1 the warded lines sensed,
## then one arrow wall down at a stroke. Asleep: 0 steel walls before and behind, gas from the roof,
## 1 the vents found, done: the hole they left by. The barrier goes up when the captives go free.
static func _laboratory(root: Node3D, traps: int, asleep: int, freed: int) -> void:
	_put(root, "cave_walls", Transform3D.IDENTITY, 200)
	_put(root, "lab", Transform3D.IDENTITY, 45, false)
	_put(root, "lab_circle", _at(-.4, .085, 0), 45, false)
	var glass := _put(root, "lab_glass", Transform3D.IDENTITY, 45, false)
	if glass:
		var lit := _glow(Color.WHITE, .85)
		lit.set_shader_parameter("own_colour", 1.0)
		glass.material_override = lit
	var plates := []
	for i in 5: plates.append(_at(-4 + i * 2.0, .05, 0))
	_many(root, "trap_plate", plates, 45, false)
	if traps >= 1 and traps < DONE:
		var lines := _many(root, "trap_line", plates.map(func(t: Transform3D) -> Transform3D: return t.translated(Vector3(0, .012, 0))), 45, false)
		if lines: lines.material_override = _glow(Color(1.0, .28, .55), 1.5)
		_lamp(root, Vector3(-1.5, .5, 0), .8, 4.0, Color("#ff5a9c"))
	# the arrow walls, before the great vats
	var down := clampi(traps - 1, 0, 3) if traps >= 0 else 0
	var walls := [_at(2.75, .03, -1.6), _at(2.75, .03, 0), _at(2.75, .03, 1.6)]
	_many(root, "slot_broken", walls.slice(0, down), 60, false)
	_many(root, "slot_wall", walls.slice(down), 60, true)
	if traps >= 1 and down < 3: _ghost(root, "slot_broken", walls[down], 30)
	_put(root, "cave_bars", _at(4.3, .04, 0) if freed < 1 else _at(4.3, 3.35, 0).scaled_local(Vector3(1, .42, 1)), 60)      # raised: drawn up into the rock
	if asleep >= 0:
		var shut := asleep < DONE
		_put(root, "steel_wall", _at(-4.75, 0, 0) if shut else _at(-4.75, 3.95, 0).scaled_local(Vector3(1, .2, 1)), 90)
		if shut: _put(root, "steel_wall", _at(3.75, 0, 0, PI), 90)
		var vents := [_at(-2.2, 4.7, -.9, .3), _at(-1.0, 4.75, 1.3, 2.2), _at(1.6, 4.7, .5, 4.0)]
		_many(root, "gas_vent", vents, 40)
		if shut:
			for t: Transform3D in vents:
				var gas := _smoke(t.origin + Vector3(0, -.35, 0), 12, .55, 5.0, .26 if asleep == 0 else .10)
				gas.direction = Vector3.DOWN
				gas.gravity = Vector3(.05, -.16, .02)
				root.add_child(gas)
				if asleep == 1: _ghost(root, "gas_vent", t.scaled_local(Vector3.ONE * 1.06), 30)
			if asleep == 1:
				_ghost(root, "dig_hole", _at(1.9, .05, .9), 30)
				_lamp(root, Vector3(-1.2, 3.6, .2), .9, 4.0, Color("#e8c0ff"))
		else: _put(root, "dig_hole", _at(1.9, .05, .9), 45, false)
	for z in [-2.97, 2.97]: _lamp(root, Vector3(2.4, 1.3, z * .8), .9, 5.5, Color("#7dffb0"))
	root.add_child(_smoke(Vector3(-3.1, 1.7, 3.75), 6, .22, 3.0, .16))


# --- Marez: swamp, drains, engines, fields --------------------------------------------------------

## Eleven beds two metres apart, in lengths of 4.25 from row `from` to row 3; green once somebody farms them.
static func _beds(root: Node3D, from: int, sown: bool, skip := Vector2i(99, 99)) -> void:
	var beds := []
	var ends := []
	var green := []
	for i in range(-5, 6):
		for j in range(from, 4):
			var outer := j == from or j == 3
			var at := _at(i * 2.0, .02, -6.375 + j * 4.25, (PI if j == from else 0.0) if outer else (PI if (i + j) % 2 else 0.0))
			(ends if outer else beds).append(at)
			if skip != Vector2i(i, j): green.append(at * Transform3D(Basis(Vector3.UP, PI if (i * 3 + j) % 4 < 2 else 0.0), Vector3.ZERO))
	for half in 2:                                # near and far halves, so the far one may be drawn simpler
		var side := func(t: Transform3D) -> bool: return (t.origin.x < 0) == (half == 0)
		_many(root, "field_tile", beds.filter(side), 110)
		_many(root, "field_end", ends.filter(side), 110)
	if not sown: return
	for i in range(-5, 6, 2):                     # four beds at a time, in full near the eye and with two leaves a plant beyond
		for half in 2:
			var few := green.filter(func(t: Transform3D) -> bool: return absf(t.origin.x - (i * 2.0 + 1.0)) < 1.5 and (t.origin.z < 0) == (half == 0))
			if few.size(): _instead(Plants.scatter(root, "crop_far", few, 85, false), [Plants.scatter(root, "crop_row", few, 0, false)], 15.0)


## Wet black ground with rushes in it: how the ditch and the farm lie until the drains work.
static func _mire(root: Node3D, seed_: int, wild := true) -> void:
	var tiles := []
	for i in 4:
		for j in 4: tiles.append(_at(-8.25 + i * 5.5, 0, -6.375 + j * 4.25))
	_many(root, "peat_rough", tiles, 120)
	_pool(root, "swamp", Vector3(0, .085, 0), Vector2(21.6, 16.6), 110)
	if not wild: return
	var rng := RandomNumberGenerator.new()
	rng.seed = seed_
	var sedge := []
	var reeds := []
	for i in 70:
		var at := _at(rng.randf_range(-10.6, 10.6), .04, rng.randf_range(-8.1, 8.1), rng.randf() * TAU, rng.randf_range(.6, 1.2))
		(reeds if i % 4 == 0 else sedge).append(at)
	Plants.scatter(root, "tussock", sedge, 90)
	Plants.scatter(root, "reedmace", reeds, 90, true)


static func _marez(root: Node3D, n: Callable) -> void:
	if n.call("drain") >= DONE:
		_waterworks(root, n.call("boundary"), n.call("migration"), n.call("ceremony"))
		return
	var rng := RandomNumberGenerator.new()
	rng.seed = hash("marez")
	var drink: int = n.call("hamang")
	_swamp(root, drink < DONE, rng)
	# Where the water stood: 1 staked all round and gauged, and the stakes stay to show how far it went.
	var shape := EstateSkin.mesh("shore_peg")
	if drink >= 1 and shape:
		var spots: Array = shape.get_meta("places", [])
		var ring := []
		for i in range(0, spots.size(), 4): ring.append(Transform3D(Basis(Vector3.UP, spots[i + 2]).scaled_local(Vector3(spots[i + 3], 1, 1)), Vector3(spots[i], .14, spots[i + 1])))
		_many(root, "shore_peg", ring, 90)
	if drink == 0: _ghost(root, "depth_staff", _at(-1.9, .02, -1.0, .3), 40)
	elif drink >= 1: _put(root, "depth_staff", _at(-1.9, .02, -1.0, .3), 60)
	var cores: int = n.call("bog")
	if cores >= 1:
		var pulled := []
		for i in clampi(cores - 1, 0, 3): pulled.append(_at(2.6 + .26 * i, .34, -.2, .05 * i))
		_many(root, "peat_core", pulled, 40)
		_strew(root, [["survey_arrow", -1.5, -.8, 1, .05]], 50)


static func _swamp(root: Node3D, wet: bool, rng: RandomNumberGenerator) -> void:
	_put(root, "swamp_bed", Transform3D.IDENTITY, 170, false)
	_surface(root, EstateSkin.mesh("swamp_water"), "swamp" if wet else "silt", Vector3(0, .135 if wet else .024, 0), 170)
	var sedge := []
	var reeds := []
	var pads := []
	for i in 64:
		var a := rng.randf() * TAU
		var edge := i % 3 != 0
		var d := rng.randf_range(.78, .97) if edge else sqrt(rng.randf()) * .85
		var at := Vector3(cos(a) * d * 15.4, 0, sin(a) * d * 13.6)
		if absf(at.x) < 3.4 and absf(at.z) < 2.6: continue          # where they stand to measure it
		sedge.append(_at(at.x, .0, at.z, rng.randf() * TAU, rng.randf_range(.7, 1.45)))
	for i in 26:
		var a := rng.randf() * TAU
		var d := rng.randf_range(.72, .99)
		var c := Vector2(cos(a) * d * 15.2, sin(a) * d * 13.4)
		if absf(c.x) < 4.4 and absf(c.y) < 4: continue
		for j in 5: reeds.append(_at(c.x + rng.randf_range(-.9, .9), .02, c.y + rng.randf_range(-.8, .8), rng.randf() * TAU, rng.randf_range(.8, 1.25)))
	for i in 26: pads.append(_at(rng.randf_range(-12, 12), .143, rng.randf_range(-10.5, 10.5), rng.randf() * TAU, rng.randf_range(.7, 1.4)))
	Plants.scatter(root, "tussock", sedge, 100)
	Plants.scatter(root, "reedmace", reeds, 100, true)
	for q in [[-11.0, -8.6, .55], [9.8, 8.4, .48], [12.4, -3.4, .40]]: Plants.put(root, "DeadTree_1" if q[2] < .5 else "DeadTree_2", _at(q[0], 0, q[1], q[0], q[2]), 130, true)
	if not wet: return
	_many(root, "lilies", pads, 70, false)
	var green := []
	for i in 34:
		var a := rng.randf() * TAU
		var d := sqrt(rng.randf()) * .93
		green.append(_at(cos(a) * d * 14.6, .139 + .001 * (i % 4), sin(a) * d * 12.8, rng.randf() * TAU, rng.randf_range(.5, 2.0)))
	_many(root, "scum", green, 80, false)
	var fog := _smoke(Vector3(0, .5, 0), 26, 3.4, 16.0, .13)
	fog.emission_shape = CPUParticles3D.EMISSION_SHAPE_BOX
	fog.emission_box_extents = Vector3(14, .15, 12)
	fog.gravity = Vector3(.004, .002, 0)
	fog.initial_velocity_min = .02
	fog.initial_velocity_max = .08
	fog.visibility_range_end = 90
	root.add_child(fog)


## South drains. 1 fifty holes in the peat, 2 to 4 hollow bamboo planted in them, a third at a stroke,
## done: Ppodong has rolled it flat and only the bamboo's mouths look out; farmed with the rest later.
static func _ditch(root: Node3D, n: int, settled: int) -> void:
	if settled >= DONE:
		_beds(root, 0, true)
		_strew(root, [["shovel", 2.6, 9.3, .5], ["wheelbarrow", 5.4, 9.8, 1.1]], 80)
		return
	if n < DONE: _mire(root, 7, n < 0)
	if n < 0: return
	var rows := [[], [], []]                     # by the stroke that plants them
	for j in 5:
		for i in 10: rows[[0, 0, 1, 2, 2][j]].append(_at(-9.0 + i * 2.0 + .12 * sin(i * 3.1 + j), .05, -6.4 + j * 3.2 + .10 * sin(i * 1.7 + j * 2.0), i * 1.3 + j))
	if n >= DONE:
		var tiles := []
		for i in 4:
			for j in 4: tiles.append(_at(-8.25 + i * 5.5, .01, -6.375 + j * 4.25))
		_many(root, "peat_flat", tiles, 130)
		_many(root, "bamboo_drain", (rows[0] + rows[1] + rows[2]).map(func(t: Transform3D) -> Transform3D: return t.translated(Vector3(0, -1.30, 0))), 70, true)
		_strew(root, [["heap_peat", -8.6, 9.8, .3], ["shovel", 3, 9.2, .5], ["wheelbarrow_earth", 4.6, 9.5, .3]], 80)
		return
	var holes_ := []
	for k in 3:
		if n - 1 > k: _many(root, "bamboo_drain", rows[k], 90, true)
		else: holes_.append_array(rows[k])
	if n >= 1: _many(root, "drain_hole", holes_, 60)
	else:
		for i in 3: _ghost(root, "drain_hole", _at(-3.0 + .9 * i - .9, .06, -1.0 + .8 * absf(i - 1.0)), 35)
	if n >= 1 and n < 4: for i in [3, 4, 5, 6]: _ghost(root, "bamboo_drain", rows[n - 1][i if n != 1 else i + 10], 50)
	if n == 4: _ghost(root, "peat_flat", _at(2.75, .22, 0), 60)
	if n < 4: _many(root, "bamboo_stack", [_at(-3.6, 0, 10.0, .1), _at(3.4, 0, 9.9, -.06)] if n < 3 else [_at(-3.6, 0, 10.0, .1)], 100, true)
	_strew(root, [["heap_sand", 7.6, 10.2, .3], ["heap_sand", -8.6, 9.9, 1.3], ["shovel", 1.2, 9.4, .5], ["wheelbarrow", 5.6, 9.2, .3]], 80)


## The tenants' plots. Boundary: 1 how far the peat has sunk, done: the old march staked across it.
## Migration: 1 the policy posted, done: the register open. Then board and desk go to the field's edge.
static func _farm(root: Node3D, n: Callable) -> void:
	if n.call("drain") < DONE:
		_mire(root, 11)
		return
	var border: int = n.call("boundary")
	var settled: int = n.call("migration")
	var sown := settled >= DONE
	_beds(root, 0, sown, Vector2i(1, 2))
	_many(root, "onions", [_at(2.0, .02, 2.125)], 60)
	_many(root, "rail_fence", range(7).map(func(i: int) -> Transform3D: return _at(-9.9 + i * 3.3, 0, -9.6)), 90)
	if border == 0: _ghost(root, "level_staff", _at(-1.0, .10, -1.35), 40)
	if border >= 1 and not sown: _put(root, "level_staff", _at(-1.0, .10, -1.35), 60)
	if border >= 0: _put(root, "border_stone", _at(1.0, .06, -1.7, .2), 80)
	if border >= DONE and not sown:
		var line := []
		for i in 8: line.append(_at(1.0, .08, -8.0 + i * 2.0, -PI / 2))
		_many(root, "shore_peg", line, 80)
		_many(root, "border_pole", [_at(1.0, .05, -8.4, .5), _at(1.0, .05, 8.4, .3), _at(1.35, .05, -2.0, .2)], 110, true)
	elif border == 1: _ghost(root, "border_pole", _at(1.35, .05, -2.0, .2), 40)
	var board := _at(-4.4, 0, 9.7) if sown else _at(-1.9, .06, -1.6, .12)
	if settled == 0 and border >= DONE: _ghost(root, "notice_board", board, 40)
	if settled >= 1: _put(root, "notice_board", board, 80)
	var desk := _at(1.8, 0, 10.2, PI + .1) if n.call("ceremony") >= 0 else _at(2.0, .06, -1.75, -.08)
	if settled == 1: _ghost(root, "reg_desk", desk, 40)
	if sown: _put(root, "reg_desk", desk, 70)
	_strew(root, [["cart_hay", 6.4, 10.6, 1.4], ["rake", 9.2, 9.4, .4], ["barrel_water", -9.6, 9.6, 0], ["sack_grain", -8.8, 9.7, .6]], 80)
	if sown: _strew(root, [["crop_cabbages", 10.9, -4, PI / 2, .02], ["crop_cabbages", 10.9, -1, PI / 2, .02], ["crop_leeks", 10.9, 2, PI / 2, .02], ["crop_pumpkins", 10.9, 5, PI / 2, .02]], 80)


## The levee with its engines on the north side of the new land, fields to the south. Every drain runs
## to one stone ditch; a waterwheel in the tributary's race turns one long shaft and six screws lift the
## water over. Ceremony: 0 built and still, rain standing in the furrows; 1 everything turns; done: dry.
static func _waterworks(root: Node3D, border: int, settled: int, feast: int) -> void:
	_put(root, "ww_levee", Transform3D.IDENTITY, 190)
	_put(root, "ww_ditch", Transform3D.IDENTITY, 110)
	_put(root, "ww_race", _at(-10.1, 0, -7.55), 170)
	_beds(root, 2, settled >= DONE)
	_wall_in(root)
	var turf := []
	var rng := RandomNumberGenerator.new()
	rng.seed = 40
	for i in 420:
		var x := rng.randf_range(-8.7, 9.6)
		var z := rng.randf_range(-12.0, -4.7)
		if absf(z + 8.0) < 1.1 or (z > -7.4 and absf(fposmod(x + 7.2, 2.4) - 1.2) < .62): continue
		var y: float = lerpf(1.38, .05, clampf((absf(z + 8.45) - 1.1) / 2.9, 0, 1))
		turf.append(_at(x, y - .03, z, rng.randf() * TAU, rng.randf_range(.6, 1.3)))
	Plants.scatter(root, "grass_clump", turf, 60)
	var built := feast >= 0
	var troughs := []
	for i in 6: troughs.append(_at(-6.0 + 2.4 * i, 0, 0))
	if border >= 0:
		_many(root, "ww_trough", troughs.slice(0, 3), 100, true)
		_many(root, "ww_trough", troughs.slice(3), 100, true)
		_put(root, "ww_frame", Transform3D.IDENTITY, 130)
	_pool(root, "race", Vector3(-10.1, .60, -7.55), Vector2(1.36, 10.2), 130)
	var depth := -.80 if feast < 0 else -.16 if feast == 0 else -.52
	_pool(root, "silt" if feast < DONE else "good", Vector3(0, depth, -3.16), Vector2(18.8, 1.72), 110)
	var hub := _at(-10.1, 2.72, -7.55)
	if not built:
		if border >= 0: _ghost(root, "ww_wheel", hub, 90)
		_strew(root, [["timber_pile", -5.2, -.9, .1], ["plank_pile", 5.6, -.9, 1.5], ["handcart_sacks", 8.6, -1.0, .3]], 80)
		return
	var works := Turning.new()
	root.add_child(works)
	var go := 0.0 if feast == 0 else 1.0
	var wheel := _put(root, "ww_wheel", hub, 200)
	var shaft := _put(root, "ww_shaft", _at(0, 2.72, -7.52), 110)
	const FOOT := Vector3(0, -.62, -3.25)
	const HEAD := Vector3(0, 1.98, -7.25)
	var rise := (HEAD - FOOT).normalized()
	var lie := Basis(Vector3.RIGHT, rise, Vector3.RIGHT.cross(rise))
	for i in 6:
		var screw := _put(root, "ww_screw", Transform3D(lie * Basis(Vector3.UP, i * 1.1), FOOT + Vector3(-6.0 + 2.4 * i, 0, 0)), 90)
		if go > 0: works.turn(screw, Vector3.UP, -2.1)
	if go > 0:
		works.turn(wheel, Vector3.RIGHT, .62)
		works.turn(shaft, Vector3.RIGHT, .62)
		_pool(root, "channel", Vector3(-.9, 1.47, -7.95), Vector2(16.4, .74), 90)
		for i in 6: _fall(root, Vector3(-6.0 + 2.4 * i, 1.66, -7.32), Vector3.FORWARD, .55, .20, 70)
		_fall(root, Vector3(-9.12, 1.45, -7.95), Vector3.LEFT, .60, .86, 90)
		var spray := _smoke(Vector3(-10.1, .8, -6.3), 10, .5, 1.6, .22)
		root.add_child(spray)
	if feast < DONE: _pool(root, "silt", Vector3(0, .115 if feast == 0 else .070, 4.25), Vector2(21.8, 8.4), 90)
	# the yard strip between ditch and field
	var gauge := _at(2.2, 0, -1.55, .2)
	var lever := _at(-2.0, .0, -1.35, .25)            # it lets the shaft in
	_put(root, "lever_base", lever, 50)
	_put(root, "lever_arm", lever * Transform3D(Basis(Vector3.BACK, -.75 if feast >= 1 else .62), Vector3(0, .30, 0)), 50)
	if feast == 0: _ghost(root, "lever_arm", lever * Transform3D(Basis(Vector3.BACK, -.75), Vector3(0, .30, 0)), 30)
	if feast == 1: _ghost(root, "level_staff", gauge, 30)
	if feast >= DONE:
		_put(root, "level_staff", gauge, 50)
		_put(root, "reg_desk", _at(4.6, .0, -1.35, -.1), 70)
	_strew(root, [["shovel", -2.6, 9.3, .5], ["bucket", -1.5, 9.4, 0], ["wheelbarrow_earth", 4.4, 9.8, 1.1], ["handcart_sacks", -8, 10.2, .3]], 80)


## Something to bump into and to walk up on: levee, race and the open ditch.
static func _wall_in(root: Node3D) -> void:
	var body := StaticBody3D.new()
	body.name = "Body"
	body.collision_layer = 1
	body.collision_mask = 0
	root.add_child(body)
	var bank := ConvexPolygonShape3D.new()
	var points := PackedVector3Array()
	for q in [[-12.2, 0.0], [-10.5, .95], [-9.4, 1.38], [-7.6, 1.34], [-6.4, .98], [-4.4, 0.0]]:
		for x in [-8.9, 9.2]: points.append(Vector3(x, q[1], q[0]))
	bank.points = points
	var add := func(shape: Shape3D, at: Vector3) -> void:
		var col := CollisionShape3D.new()
		col.shape = shape
		col.position = at
		body.add_child(col)
	add.call(bank, Vector3.ZERO)
	for q in [[Vector3(19.4, 1.4, 1.9), Vector3(0, .2, -3.16)], [Vector3(2.5, 2.4, 10.4), Vector3(-10.1, 1.0, -7.55)]]:
		var block := BoxShape3D.new()
		block.size = q[0]
		add.call(block, q[1])
