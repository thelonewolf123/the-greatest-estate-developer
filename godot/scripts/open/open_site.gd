class_name OpenSite
extends Node3D
## The work itself: the survey lens, the things worth inspecting at each site,
## the drawing tables, and the jobs Lloyd can do with his own hands while a
## design is being built.

const CENTRE := {"floor": Vector3(-48, 6, 2), "street": Vector3(-48, 6, 55), "bridge": Vector3(-195, 6, 60)}
const LENS_TIME := 14.0
const LENS_RANGE := 26.0
const NAMES := {"floor": "the warm floor", "street": "the street", "bridge": "the bridge"}

## Numbers that hang in the air while the lens is on: [x, height, z, text].
const READINGS := {
	"floor": [
		[-52.6, 9.2, -4.6, "Four fifths of the heat leaves here"],
		[-46.2, 6.5, 8.0, "Floor void 0.40 m"],
		[-44.5, 6.7, -1.0, "Air at head height 14°, at the floor 4°"],
		[-54.5, 6.7, 2.4, "Boards 28 mm over oak joists"],
	],
	"street": [
		[-48.0, 6.6, 40.0, "Falls 1 in 90 towards the square"],
		[-52.6, 9.8, 46.0, "20 roofs, 0 gutters"],
		[-47.0, 6.6, 68.0, "Loaded cart 4.1 t, wheel sinks 0.21 m"],
		[-48.0, 7.2, 24.0, "Street 70 m, gate to square"],
	],
	"bridge": [
		[-195.0, 3.4, 60.0, "Clear span 58 m"],
		[-172.0, 1.2, 60.0, "Water 1.2 m below datum today"],
		[-164.0, 8.6, 68.0, "High water mark +2.6 m"],
		[-205.0, 1.0, 60.0, "Current runs south, 1.1 m/s"],
	],
}

var story: OpenStory
var town: OpenTown
var lens := 0.0
var carrying := ""                 ## "" or what Lloyd has in his arms
var _root: Node3D
var _finds := {}                   ## id: {use, glint, work, lens}
var _task_use: Interactable
var _pile_use: Interactable
var _mark: MeshInstance3D
var _pile_mark: MeshInstance3D
var _load: Node3D
var _ground: MultiMeshInstance3D
var _reads: Array[Label3D] = []
var _hits := 0
var _tick := 0.0
var _last_task := ""


func _ready() -> void:
	name = "OpenSite"
	add_to_group("open_site")
	_root = Node3D.new()
	add_child(_root)
	_task_use = _use("", 2.3)
	_task_use.priority = 1
	_pile_use = _use("Pick up a stone", 2.3)
	_pile_use.priority = 1
	_task_use.interacted.connect(func(_p: Node3D) -> void: _task_done())
	_pile_use.interacted.connect(func(_p: Node3D) -> void: _pick_up())
	_mark = _marker(Color("ffd46a"))
	_pile_mark = _marker(Color("9fe3d0"))
	_load = Node3D.new()
	add_child(_load)
	_load.visible = false
	OpenTown.boxes(_load, [OpenTown.b(Vector3.ZERO, Vector3(.52, .26, .4), OpenTown.STONE)], false, 1.0, 60)


func st() -> Dictionary:
	return Game.state.open


func _use(prompt: String, radius: float) -> Interactable:
	var i := Interactable.new()
	i.prompt_text = prompt
	i.radius = radius
	i.require_facing = false
	i.enabled = false
	add_child(i)
	return i


## A gold ring on the ground where the next job is.
func _marker(c: Color) -> MeshInstance3D:
	var m := MeshInstance3D.new()
	var ring := TorusMesh.new()
	ring.inner_radius = .42
	ring.outer_radius = .5
	ring.rings = 24
	ring.ring_segments = 6
	var mat := StandardMaterial3D.new()
	mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	mat.albedo_color = c
	ring.material = mat
	m.mesh = ring
	m.visible = false
	m.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	add_child(m)
	return m


# --- where things are -------------------------------------------------------------

static func desk(w: String) -> Vector3:
	match w:
		"floor": return OpenTown.STAG + Vector3(4.2, 0, 6.2)
		"street": return Vector3(-41.6, 6, 22.4)
	return Vector3(-158, Game.height_at(-158, 55), 55)


static func finding_at(w: String, id: String) -> Vector3:
	var at: Array = OpenWorks.FINDINGS[w][id].at
	var p: Vector3 = CENTRE[w] + Vector3(at[0], 0, at[1])
	if w != "floor": p.y = Game.height_at(p.x, p.z)
	return p


## Where the objective arrow should point while studying a site: the closest
## thing not looked at yet that can be seen, else the closest hidden one.
func nearest_finding(w: String) -> Vector3:
	var me: Vector3 = Game.player.global_position
	var best := Vector3.INF
	var bd := INF
	for id in OpenWorks.FINDINGS[w]:
		if st().facts.has(id): continue
		var p := finding_at(w, id)
		var d := p.distance_to(me) + (0.0 if _visible(w, id) else 60.0)
		if d < bd:
			bd = d
			best = p
	return best if best != Vector3.INF else CENTRE[w]


func _visible(w: String, id: String) -> bool:
	return not OpenWorks.FINDINGS[w][id].has("lens") or st().flags.has("seen_" + id)


# --- findings and drawing tables --------------------------------------------------------

func rebuild() -> void:
	if story == null: story = Game.story as OpenStory
	if town == null: town = get_tree().get_first_node_in_group("open_town")
	for c in _root.get_children(): c.queue_free()
	_finds.clear()
	for w in ["floor", "street", "bridge"]:
		var broken: bool = st().works[w].st == "broken" and str(st().step) == "done"
		if st().works[w].st != "open" and not broken: continue
		for id in OpenWorks.FINDINGS[w]: _finding(w, id)
		var d := Interactable.new()
		d.prompt_text = "Draw " + NAMES[w]
		d.radius = 2.4
		d.require_facing = false
		_root.add_child(d)
		d.global_position = desk(w)
		d.interacted.connect(func(_p: Node3D) -> void: _open_board(w))


func _finding(w: String, id: String) -> void:
	var f: Dictionary = OpenWorks.FINDINGS[w][id]
	var at := finding_at(w, id)
	var known: bool = st().facts.has(id)
	var clear_nest: bool = id == "nest" and known and not st().facts.has("nest_cleared")
	if known and not clear_nest: return
	var i := Interactable.new()
	i.prompt_text = "Clear the nest out of the chimney" if clear_nest else "Inspect: " + str(f.title).to_lower()
	i.hold_time = 1.4 if clear_nest else 0.0
	i.radius = 2.3
	i.require_facing = false
	_root.add_child(i)
	i.global_position = at
	var g := MeshInstance3D.new()
	g.mesh = OpenStory.glint_mesh()
	_root.add_child(g)
	g.global_position = at + Vector3(0, .9 if w == "floor" else 1.2, 0)
	g.scale = Vector3.ONE * (1.4 if w == "floor" else 2.4)
	var on := _visible(w, id)
	i.enabled = on
	g.visible = on
	_finds[id] = {"use": i, "glint": g, "work": w}
	i.interacted.connect(func(_p: Node3D) -> void: story.found(w, id))


func _open_board(w: String) -> void:
	var step := str(st().step)
	if step == w + "_look" or (step in ["street_money"] and w == "street"):
		var need: Array = {"floor": ["nest", "joist"], "street": ["ruts", "gutters"], "bridge": ["flood", "silt"]}[w]
		var missing := need.filter(func(k): return not st().facts.has(k)).size()
		if step == "street_money": story.aside([["Lloyd (thought)", "I could draw it now. I couldn't pay for the pencil. The Guildhall first."]])
		elif missing > 0: story.aside([["Lloyd (thought)", "I'd be drawing what I hope is down there. A few more things to look at first."]])
		else: story.aside([["Lloyd (thought)", "Not enough yet. Three facts make a drawing. Two make a guess."]])
		return
	story.board.open(w)


# --- the survey lens ------------------------------------------------------------------------

func use_lens() -> void:
	if lens > LENS_TIME - 1.5: return
	lens = LENS_TIME
	Events.sfx.emit("quest", Vector3.INF)
	Events.surveyed.emit(Game.player.global_position)
	st().flags["used_lens"] = true
	_draw_ground()
	var me: Vector3 = Game.player.global_position
	var fresh := 0
	for id in _finds:
		var row: Dictionary = _finds[id]
		if row.use.enabled or row.use.global_position.distance_to(me) > LENS_RANGE: continue
		st().flags["seen_" + id] = true
		row.use.enabled = true
		row.glint.visible = true
		fresh += 1
	if fresh > 0:
		Events.toast.emit("%d hidden thing%s showing" % [fresh, "" if fresh == 1 else "s"])
	_draw_readings(me)


## Arrows on the ground showing which way water runs and how steeply.
func _draw_ground() -> void:
	if _ground: _ground.queue_free()
	_ground = null
	var me: Vector3 = Game.player.global_position
	var list := []
	var inside := OpenRoute.inside(me) >= 0 or me.y > Game.height_at(me.x, me.z) + 1.5
	if not inside:
		for ix in range(-7, 8):
			for iz in range(-7, 8):
				var x := snappedf(me.x, 2.2) + ix * 2.2
				var z := snappedf(me.z, 2.2) + iz * 2.2
				var y := Game.height_at(x, z)
				if y < Game.world.water_level or absf(y - me.y) > 6: continue
				var sx := Game.height_at(x + .8, z) - Game.height_at(x - .8, z)
				var sz := Game.height_at(x, z + .8) - Game.height_at(x, z - .8)
				var steep := Vector2(sx, sz).length() / 1.6
				# Flat streets still fall a little towards the square.
				var yaw := atan2(-sx, -sz) if steep > .01 else (PI if z > 24 else 0.0)
				var c := Color("6fd0ff").lerp(Color("ffb35c"), clampf(steep * 3.0, 0, 1))
				list.append(OpenTown.b(Vector3(x, y + .12, z), Vector3(.05, .02, .55 + minf(steep, .6)), c, yaw))
				var tip := Basis(Vector3.UP, yaw) * Vector3(0, 0, .3 + minf(steep, .6) * .5)
				list.append(OpenTown.b(Vector3(x, y + .12, z) + tip, Vector3(.17, .02, .17), c, yaw + PI / 4))
	if list.is_empty(): return
	_ground = OpenTown.boxes(self, list, false, .75, 60)


func _draw_readings(me: Vector3) -> void:
	for l in _reads: l.queue_free()
	_reads.clear()
	for w in READINGS:
		if CENTRE[w].distance_to(me) > (18.0 if w == "floor" else 60.0): continue
		for r in READINGS[w]:
			var l := Label3D.new()
			l.text = r[3]
			l.font_size = 44
			l.pixel_size = .0042 if w == "floor" else .008
			l.outline_size = 12
			l.modulate = Color("bfe9ff")
			l.billboard = BaseMaterial3D.BILLBOARD_ENABLED
			l.no_depth_test = w != "floor"
			add_child(l)
			l.global_position = Vector3(r[0], r[1], r[2])
			_reads.append(l)


# --- jobs for Lloyd's own hands -----------------------------------------------------------------

## The next thing Lloyd can do: {} or {work, kind, at, text, prompt, pile}.
## kind: dig (swing), carry (fetch then set down), hold.
func task() -> Dictionary:
	if story == null: return {}
	var step := str(st().step)
	if step == "storm":
		var n := int(st().flags.get("logs", 0))
		if n >= 3: return {}
		var z: float = [57.4, 62.6, 60.0][n]
		var x := -170.0 - n * 5.0 if st().works.bridge.st == "done" else OpenTown.BANK_E - 1.0
		var y := town.surface(x, 60.0) if st().works.bridge.st == "done" else Game.height_at(x, z)
		return {"work": "storm", "kind": "hold", "at": Vector3(x, y, [59.4, 60.6, 60.0][n] if st().works.bridge.st == "done" else z), "text": "Shove the driftwood clear", "prompt": "Shove the trunk clear", "hold": 1.6}
	var w := OpenRules.active_site(st())
	if w == "": return {}
	if not step.begins_with(w) and step != "done" and not step in ["pay", "calm", "after"]: return {}
	var f := OpenRules.fraction(st(), w)
	if f >= 1.0: return {}
	match w:
		"floor": return _floor_task(f)
		"street": return _street_task(f)
	return _bridge_task(f)


func _floor_task(f: float) -> Dictionary:
	var n: int = [3, 4, 5][int(st().works.floor.design.get("spacing", 1))]
	if f < .36:
		var i := clampi(floori(f / .36 * n), 0, n - 1)
		var part := fposmod(f / .36 * n, 1.0)
		var x := (i - (n - 1) * .5) * (1.9 / n)
		return {"work": "floor", "kind": "dig", "at": OpenTown.STAG + Vector3(x, 0, lerpf(2.3, -2.3, part)), "text": "Dig along the chalk line with %s" % Inputs.label("attack")}
	if f < .86:
		var row := clampi(floori((f - .36) / .5 * 8), 0, 7)
		return {"work": "floor", "kind": "carry", "at": OpenTown.STAG + Vector3(0, 0, -2.45 + row * .7), "pile": OpenTown.STAG + Vector3(-1.75, 0, 3.3),
			"text": "Set the stone on the channel" if carrying != "" else "Fetch a stone from the pile", "prompt": "Set the stone down", "pick": "Pick up a stone"}
	return {"work": "floor", "kind": "hold", "at": OpenTown.STAG + Vector3(sin(f * 40) * .8, 0, 1.5 - (f - .86) * 20), "text": "Pack the seams with clay, or the smoke gets out", "prompt": "Pack the seam with clay", "hold": 1.0}


func _street_task(f: float) -> Dictionary:
	var z := 90.0 - 72.0 * clampf(f / .55, 0, 1)
	if f < .3:
		return {"work": "street", "kind": "dig", "at": Vector3(-48 + sin(f * 60) * 1.6, 6, maxf(z - 1.0, 18)), "text": "Clear the mud ahead of the base with %s" % Inputs.label("attack")}
	var top := 90.0 - 72.0 * clampf((f - .3) / .7, 0, 1)
	return {"work": "street", "kind": "carry", "at": Vector3(-48 + sin(f * 60) * 1.4, 6, maxf(top - .6, 18)), "pile": Vector3(-52.0, 6, clampf(84 - 72.0 * clampf((f - .3) / .7, 0, 1), 20, 90)),
		"text": "Lay it at the end of the street" if carrying != "" else "Fetch a setting stone from the stack", "prompt": "Lay the stone", "pick": "Pick up a stone"}


func _bridge_task(f: float) -> Dictionary:
	if f < .4:
		return {"work": "bridge", "kind": "dig", "at": Vector3(-164.6, Game.height_at(-164.6, 59.5), 59.5), "text": "Drive the footing piles with %s" % Inputs.label("attack")}
	return {"work": "bridge", "kind": "carry", "at": Vector3(-165.2, Game.height_at(-165.2, 60), 60), "pile": Vector3(-158.4, Game.height_at(-158.4, 64.5), 64.5),
		"text": "Hand it down to the crew" if carrying != "" else "Fetch a block from the stack", "prompt": "Hand it to the crew", "pick": "Lift a block"}


## Lloyd swung his shovel. True when it was work rather than a fight.
func strike() -> bool:
	var t := task()
	if t.is_empty() or t.kind != "dig": return false
	var me: Vector3 = Game.player.global_position
	if Vector2(t.at.x - me.x, t.at.z - me.z).length() > 2.9 or absf(me.y - t.at.y) > 2.0: return false
	for e in get_tree().get_nodes_in_group("enemies"):
		if e is Enemy and e.hp > 0.0 and e.global_position.distance_to(me) < 5.0: return false
	Events.sfx.emit("dig", t.at)
	Juice.burst(get_parent(), t.at + Vector3.UP * .15, Color("7a5434"), 9, 2.4, .05, .5)
	if Game.player.camera_rig: Game.player.camera_rig.shake(.05)
	_hits += 1
	_work(str(t.work), _share(str(t.work), "dig"))
	return true


func _pick_up() -> void:
	var t := task()
	if t.is_empty() or t.kind != "carry" or carrying != "": return
	carrying = "stone"
	Events.sfx.emit("land", Game.player.global_position)
	_sync()


func _task_done() -> void:
	var t := task()
	if t.is_empty(): return
	if t.work == "storm":
		Juice.burst(get_parent(), t.at + Vector3(0, .4, 0), Color("9fc6d8"), 24, 3.6, .07, .7)
		story.storm_log()
	elif t.kind == "carry":
		if carrying == "": return
		carrying = ""
		Events.sfx.emit("place", t.at)
		Juice.burst(get_parent(), t.at + Vector3.UP * .1, Color("b9b0a0"), 7, 1.6, .05, .4)
		_work(str(t.work), _share(str(t.work), "carry"))
	else:
		Events.sfx.emit("place", t.at)
		_work(str(t.work), _share(str(t.work), "hold"))
	_sync()


## Worker-hours one of Lloyd's own actions is worth. The floor is small enough
## to count: five swings a channel, eleven stones, four seams.
func _share(w: String, kind: String) -> float:
	if w != "floor": return {"dig": .4, "carry": 1.2, "hold": 1.2}[kind]
	var need := float(st().works.floor.need)
	var n: int = [3, 4, 5][int(st().works.floor.design.get("spacing", 1))]
	return need * {"dig": .36 / (n * 5), "carry": .5 / 11, "hold": .14 / 4}[kind]


func _work(w: String, amount: float) -> void:
	st().flags["hand_" + w] = float(st().flags.get("hand_" + w, 0.0)) + amount
	var finished := OpenRules.add_progress(st(), w, amount)
	story.refresh_objective()
	if finished: story._finished(w)


## Interactables and markers follow the current job.
func _sync() -> void:
	var t := task()
	var calm: bool = not Game.player.input_locked
	_task_use.enabled = false
	_pile_use.enabled = false
	_mark.visible = false
	_pile_mark.visible = false
	if t.is_empty():
		carrying = ""
	else:
		_mark.global_position = t.at + Vector3(0, .1, 0)
		_task_use.global_position = t.at
		_task_use.hold_time = float(t.get("hold", 0.0))
		_task_use.prompt_text = str(t.get("prompt", ""))
		_mark.visible = true
		if t.kind == "carry":
			_pile_use.global_position = t.pile
			_pile_mark.global_position = t.pile + Vector3(0, .1, 0)
			_pile_use.prompt_text = str(t.pick)
			_pile_use.enabled = calm and carrying == ""
			_pile_mark.visible = carrying == ""
			_mark.visible = carrying != ""
			_task_use.enabled = calm and carrying != ""
		elif t.kind == "hold": _task_use.enabled = calm
	_load.visible = carrying != ""
	var key := str(t.get("text", ""))
	if key != _last_task:
		_last_task = key
		story.refresh_objective()


# --- every frame ----------------------------------------------------------------------------------

func _process(delta: float) -> void:
	if story == null or town == null or Game.player == null: return
	var spin := fmod(Time.get_ticks_msec() / 1000.0, TAU)
	for m in [_mark, _pile_mark]: m.scale = Vector3.ONE * (1.0 + .12 * sin(spin * 4.0))
	if carrying != "":
		var p: Player = Game.player
		_load.global_position = p.global_position + p.facing() * .52 + Vector3.UP * 1.05
		_load.rotation.y = p.body.rotation.y
	if lens > 0.0:
		lens -= delta
		if lens <= 0.0:
			if _ground: _ground.queue_free()
			_ground = null
			for l in _reads: l.queue_free()
			_reads.clear()
			story.refresh_objective()
	var float_y := sin(spin * 2.0) * .004
	for id in _finds:
		if is_instance_valid(_finds[id].glint):
			_finds[id].glint.position.y += float_y
			_finds[id].glint.rotation.y = spin * 2.0


func _physics_process(delta: float) -> void:
	if story == null or town == null: return
	var p: Player = Game.player
	if p == null: return
	if Input.is_action_just_pressed("skill") and not p.input_locked: use_lens()
	_tick -= delta
	if _tick > 0.0: return
	_tick = .15
	_sync()
	p.pace_scale = town.footing(p.global_position) * (.78 if carrying != "" or story.side.carry != "" else 1.0)
