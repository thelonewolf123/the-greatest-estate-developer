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
		_: EstateWorks.site(id, state, root, estate, job)


## World rectangles where the land has to be open for what lies below it.
static func holes(id: String, estate: Dictionary, job: String, at: Vector3) -> Array:
	var list := []
	match id:
		"works":
			var stage := int(estate.stage) if job == "avenue" else 0
			if stage in [2, 3]: list.append([12.5, -2.5, 17.72, 2.5])
	return list.map(func(r: Array) -> Rect2: return Rect2(at.x + r[0], at.z + r[1], r[2] - r[0], r[3] - r[1]))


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
		var smoke := _smoke(show * Vector3(1.0, 1.36, -.36), 7, .09, 2.6, .22)
		root.add_child(smoke)
	if n == 1: _ghost(root, "ord_desk", desk, 45)
	if n >= 2:
		_put(root, "ord_desk", desk, 70)
		_put(root, "ord_papers_few" if done else "ord_papers", desk, 30, false)
		var slate := desk * Transform3D(Basis(Vector3.UP, .35) * Basis(Vector3.RIGHT, -.12), Vector3(-1.52, 0, .18))
		_words(root, "HEATED FLOORS\nLarge or small\n89 rooms sold" if done else "HEATED FLOORS\nLarge or small\n10% off today\nFirst five: firewood free", slate * Transform3D(Basis.IDENTITY, Vector3(0, .93, .0155)), .085, Color("#ece6d6"), 24)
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
	var spots := [_at(5.7, 0, -2.45, .16, 1.04), _at(6.1, 0, .05, -.10, .92), _at(5.6, 0, 2.45, .30)]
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
	_put(root, "cave_bars", _at(4.3, .04 if freed < 1 else 3.35, 0), 60)
	if asleep >= 0:
		var shut := asleep < DONE
		_put(root, "steel_wall", _at(-4.75, 0.0 if shut else 3.9, 0), 90)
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
