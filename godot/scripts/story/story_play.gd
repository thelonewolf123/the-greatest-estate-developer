class_name StoryPlay
extends CanvasLayer
## The parts of the story you play instead of read. A quest's `play` (one entry per step) or a
## line's `do` names one:
##   mash    press again and again          {n, say, sfx: []}
##   hold    keep a needle in the band      {say, low, high, secs}
##   timing  press as the mark crosses      {n, say, speed, sfx: []}
##   catch   run people down                {n, who: [cast ids], say, cry: [], speed, home, tame}
##   tail    follow, unseen, and listen     {who: [ids], path: [[x, z]], talk: [[i, text]], say}
##   laps    run from flag to flag          {points: [[x, z]], n, with, talk: [[i, text]], say}
## The first three also run inside a scene. Nobody can get stuck: every miss makes the next try easier.

signal over

static var me: StoryPlay
static var skip := false                 ## tests that only walk the story set this

const IN_SCENE := ["mash", "hold", "timing"]
const WORDS := ["SMACK", "BAM", "THWACK", "WHAP"]

var active := false
var kind := ""
var spec := {}
var progress := 0.0                      ## 0..1
var needle := 0.0
var _done := Callable()
var _at := Vector3.ZERO
var _easy := 0.0
var _hits := 0
var _t := 0.0
var _wait := 0.0
var _down := false
var _people: Array = []                  ## {m, home, state, cry}
var _leg := 0
var _said := 0
var _seen := 0.0
var _wait_for := 0.0                    ## seconds since the last one was caught
var _flag: MeshInstance3D
var _panel: Control
var _arrows := Control.new()              ## who to chase, where to run
var _label: Label
var _bar: Control
var _locked := false                      ## we took the player's hands off the shovel


func _ready() -> void:
	me = self
	layer = 12
	_arrows.set_anchors_preset(Control.PRESET_FULL_RECT)
	_arrows.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_arrows.draw.connect(_draw_arrows)
	add_child(_arrows)
	process_mode = Node.PROCESS_MODE_ALWAYS
	_panel = PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color.WHITE
	sb.border_color = Color("#17171b")
	sb.set_border_width_all(3)
	sb.set_corner_radius_all(6)
	sb.shadow_color = Color(0, 0, 0, .4)
	sb.shadow_offset = Vector2(6, 6)
	sb.shadow_size = 1
	sb.content_margin_left = 24
	sb.content_margin_right = 24
	sb.content_margin_top = 12
	sb.content_margin_bottom = 16
	_panel.add_theme_stylebox_override("panel", sb)
	_panel.anchor_left = .5
	_panel.anchor_right = .5
	_panel.anchor_top = 1.0
	_panel.anchor_bottom = 1.0
	_panel.offset_bottom = -64
	_panel.offset_top = -64
	_panel.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_panel.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_panel)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 8)
	_panel.add_child(box)
	_label = Label.new()
	_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_label.add_theme_font_override("font", load("res://assets/fonts/ComicRelief-Bold.ttf"))
	_label.add_theme_font_size_override("font_size", 26)
	_label.add_theme_color_override("font_color", Color("#17171b"))
	box.add_child(_label)
	_bar = Control.new()
	_bar.custom_minimum_size = Vector2(420, 26)
	_bar.draw.connect(_draw_bar)
	box.add_child(_bar)
	_panel.visible = false


func _exit_tree() -> void:
	if me == self: me = null


static func run(what: Dictionary, at: Vector3, done: Callable) -> void:
	if skip or me == null:
		done.call()
		return
	me._start(what, at, done)


func in_scene() -> bool:
	return active and kind in IN_SCENE


func _start(what: Dictionary, at: Vector3, done: Callable) -> void:
	_clear()
	spec = what
	kind = str(what.kind)
	_done = done
	_at = at
	active = true
	progress = 0.0
	needle = 0.0
	_hits = 0
	_t = 0.0
	_easy = 0.0
	_leg = 0
	_said = 0
	_seen = 0.0
	_wait_for = 0.0
	_wait = .25
	_down = true                          # the press that opened this is not the first hit
	_panel.visible = true
	_bar.visible = kind not in ["catch", "laps"]
	_locked = in_scene() and Game.player is Player and not (Game.player as Player).input_locked
	if _locked: (Game.player as Player).input_locked = true
	match kind:
		"catch":
			for i in int(spec.get("n", 1)):
				var a := TAU * i / maxf(1.0, float(spec.get("n", 1))) + .7
				_add(i, at + Vector3(cos(a), 0, sin(a)) * minf(5.0, float(spec.get("home", 13.0)) * .5))
		"tail":
			for i in (spec.who as Array).size(): _add(i, _spot(0) + Vector3(.45 - .9 * i, 0, 0))
		"laps":
			if spec.has("with"):
				spec = spec.duplicate()
				spec.who = [spec.with]
				_add(0, _spot(0) + Vector3(1, 0, 0))
			_raise_flag()
	_tell()


func _spot(i: int) -> Vector3:
	var list: Array = spec.get("path", spec.get("points", []))
	var o: Array = list[i % list.size()]
	return _reachable(_ground(_at + Vector3(float(o[0]), 0, float(o[1]))))


func _ground(p: Vector3) -> Vector3:
	# The ground, or the floor somebody stands on: whichever the feet would find.
	var hit := Game.player.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(Vector3(p.x, _at.y + 3.0, p.z), Vector3(p.x, _at.y - 6.0, p.z), 1))
	return hit.position if not hit.is_empty() else Vector3(p.x, Game.height_at(p.x, p.z), p.z)


## As near to `to` as one can walk straight from the middle of the play.
func _reachable(to: Vector3) -> Vector3:
	var from := _at + Vector3.UP
	var way := Vector3(to.x, from.y, to.z) - from
	if way.length() < .1: return to
	var hit := Game.player.get_world_3d().direct_space_state.intersect_ray(PhysicsRayQueryParameters3D.create(from, from + way, 1))
	if hit.is_empty(): return to
	return _ground(from + way.normalized() * maxf(0.0, from.distance_to(hit.position) - 1.0))


func _add(i: int, at: Vector3) -> void:
	at = _reachable(at)
	if spec.has("beast"):
		var pet := preload("res://scripts/world/estate_creature.gd").new()
		pet.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		Game.player.get_parent().add_child(pet)
		pet.build(str(spec.beast))
		pet.global_position = _ground(at)
		_people.append({"m": pet, "free": true, "way": Vector3.ZERO, "cry": 1.0, "id": ""})
		return
	var ids: Array = spec.get("who", [])
	var id := str(ids[i % ids.size()]) if not ids.is_empty() else ""
	if id == "" or not People.has(id): id = People.passerby(40 + i * 7, id if id in ["man", "woman", "oldman", "oldwoman", "child"] else "")
	var m := CreatureModel.new()
	m.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	Game.player.get_parent().add_child(m)
	m.setup("res://assets/models/citizens/%s.glb" % id, float(People.cast().get(id, {}).get("height", 0.0)))
	m.global_position = _ground(at)
	m.play("Idle")
	_people.append({"m": m, "free": true, "way": Vector3.ZERO, "cry": randf_range(.2, 1.2), "id": id})


static func _clip(m: Node3D, clip: String) -> void:
	if m is CreatureModel: (m as CreatureModel).play(clip)
	else: m.act(clip)


static func _figure(m: Node3D) -> Figure:
	return (m as CreatureModel).figure if m is CreatureModel else null


func _tell() -> void:
	var what := str(spec.get("say", ""))
	var key := Inputs.label("attack") if not in_scene() else Inputs.label("advance")
	match kind:
		"mash": _label.text = "%s   ×   [ %s ]" % [what, key]
		"hold": _label.text = "%s   hold   [ %s ]" % [what, key]
		"timing": _label.text = "%s   [ %s ]   %d / %d" % [what, key, _hits, int(spec.get("n", 3))]
		"catch": _label.text = "%s   %d / %d" % [what, _hits, int(spec.get("n", 1))]
		"laps": _label.text = "%s   %d / %d" % [what, _leg, (spec.points as Array).size() * int(spec.get("n", 1))]
		_: _label.text = what


func _pressed() -> bool:
	return Input.is_action_pressed("advance") or Input.is_action_pressed("attack") or Input.is_action_pressed("stake")


func _process(delta: float) -> void:
	if not active or get_tree().paused: return
	_t += delta
	_wait = maxf(0.0, _wait - delta)
	var now := _pressed()
	var hit := now and not _down and _wait <= 0.0
	_down = now
	match kind:
		"mash":
			progress = maxf(0.0, progress - delta * .07 * (1.0 - _easy))
			_easy = minf(1.0, _easy + delta * .05)
			if hit:
				_hits += 1
				progress += 1.0 / float(spec.get("n", 8))
				_smack()
		"hold":
			needle = clampf(needle + delta * (.62 if now else -.5), 0.0, 1.0)
			_easy = minf(.35, _easy + delta * .02)
			if needle > float(spec.get("low", .5)) - _easy and needle < float(spec.get("high", .8)) + _easy: progress += delta / float(spec.get("secs", 2.0))
		"timing":
			needle = pingpong(_t * float(spec.get("speed", 1.0)) * (1.0 - _easy * .5), 1.0)
			if hit:
				_wait = .22
				if absf(needle - .5) < .11 + _easy * .3:
					_hits += 1
					progress = _hits / float(spec.get("n", 3))
					_smack()
				else:
					_easy = minf(1.0, _easy + .2)
					Events.sfx.emit("place", Vector3.INF)
		"catch": _run_away(delta)
		"tail": _tail(delta)
		"laps": _laps(delta)
	_tell()
	_bar.queue_redraw()
	_arrows.queue_redraw()
	if active and progress >= .999: _win()


func _smack() -> void:
	var words: Array = spec.get("sfx", WORDS)
	var page := get_viewport().get_visible_rect().size
	var side := -1.0 if _hits % 2 else 1.0
	var b := Brush.burst(self, str(words[(_hits - 1) % words.size()]), Vector2(page.x * (.5 + side * randf_range(.12, .26)), page.y * randf_range(.24, .5)), Color(str(spec.get("ink", "#0c0c0e"))), .9)
	get_tree().create_timer(.4).timeout.connect(func() -> void: if is_instance_valid(b): b.leave())
	Events.sfx.emit(str(spec.get("sound", "hit")), Vector3.INF)
	if Game.player is Player and (Game.player as Player).camera_rig != null: (Game.player as Player).camera_rig.shake(.12)


func _move(p: Dictionary, way: Vector3, speed: float, delta: float) -> bool:
	var m: Node3D = p.m
	way.y = 0
	if way.length() < .05:
		_clip(m, "Idle")
		return true
	way = way.normalized()
	var space := m.get_world_3d().direct_space_state
	var chest := m.global_position + Vector3.UP * .9
	var free := false
	for turn: float in [0.0, .5, -.5, 1.0, -1.0, 1.6, -1.6, 2.4, -2.4]:
		var w := way.rotated(Vector3.UP, turn)
		if space.intersect_ray(PhysicsRayQueryParameters3D.create(chest, chest + w * 1.1, 129)).is_empty():
			way = w
			free = true
			break
	if not free:                               # cornered
		_clip(m, "Idle")
		return false
	var to := _ground(m.global_position + way * speed * delta)
	if absf(to.y - m.global_position.y) > .8: to.y = m.global_position.y
	m.global_position = to
	m.rotation.y = lerp_angle(m.rotation.y, atan2(way.x, way.z), 1.0 - exp(-delta * 10.0))
	_clip(m, "Run" if speed > 2.6 else "Walk")
	return false


func _run_away(delta: float) -> void:
	var you := Game.player.global_position
	var wide := float(spec.get("home", 13.0))
	_easy = minf(1.0, _easy + delta * .02)
	_wait_for += delta
	var spent := _wait_for > 18.0             # out of breath: they come back by themselves
	for p in _people:
		if not p.free: continue
		var m: Node3D = p.m
		var gap := m.global_position - you
		gap.y = 0
		if gap.length() < 1.55 + _easy or _wait_for > 32.0:      # ... or gives up
			p.free = false
			_hits += 1
			_wait_for = 0.0
			progress = _hits / float(spec.get("n", 1))
			_clip(m, "Idle" if spec.get("tame", false) else "Cower")
			m.rotation.y = atan2(-gap.x, -gap.z)
			_smack()
			var got: Array = spec.get("got", [])
			if not got.is_empty(): Chatter.say(_figure(m), str(got[(_hits - 1) % got.size()]), "weak", 2.2)
			continue
		var home := m.global_position - _at
		home.y = 0
		var way := gap.normalized() if gap.length() < 7.0 else Vector3.ZERO
		if way != Vector3.ZERO and home.length() > wide * .7: way = (way - home.normalized() * (home.length() / wide) * 1.3).normalized()
		p.way = (p.way as Vector3).lerp(way, 1.0 - exp(-delta * 5.0))
		_move(p, (_at - m.global_position if home.length() > 1.0 else Vector3.ZERO) if spent else p.way, float(spec.get("speed", 4.4)) * (1.0 - .4 * _easy), delta)
		p.cry -= delta
		if p.cry <= 0.0 and gap.length() < 9.0:
			p.cry = randf_range(2.6, 4.4)
			var cry: Array = spec.get("cry", [])
			if not cry.is_empty() and _figure(m) != null: Chatter.say(_figure(m), str(cry[randi() % cry.size()]), "shout")


func _tail(delta: float) -> void:
	var first: CreatureModel = _people[0].m
	var gap := Game.player.global_position.distance_to(first.global_position)
	var near := float(spec.get("near", 3.0))
	var far := float(spec.get("far", 11.0))
	_label.text = str(spec.get("say", ""))
	var path: Array = spec.path
	if gap < near and _t > 1.5:
		_seen = minf(1.0, _seen + delta * .7)
		if _seen > .55 and Chatter.me != null and int(_t * 2.0) % 6 == 0: Chatter.say(first.figure, "?", "beat", .8)
	else: _seen = maxf(0.0, _seen - delta * .5)
	needle = _seen
	if _seen >= 1.0:                         # noticed: whistle, look at the sky, try again from here
		_seen = 0.0
		_easy = minf(1.0, _easy + .34)
		Chatter.say(first.figure, str(spec.get("caught", "WHAT ARE YOU LOOKING AT?")), "shout")
		_wait = 1.6
	for i in _people.size():
		var p: Dictionary = _people[i]
		if gap > far or _wait > 0.0:
			p.m.play("Idle")
			continue
		var goal := _spot(_leg + 1) + Vector3(.45 - .9 * i, 0, 0)
		var to: Vector3 = goal - p.m.global_position
		to.y = 0
		_move(p, to, float(spec.get("speed", 1.5)), delta)
		if i == 0 and to.length() < .7: _leg += 1
	if gap <= far:
		var step := _t / maxf(1.0, float(spec.get("secs", 16.0)))
		_seen = _seen
		progress = minf(.99, progress + delta / float(spec.get("secs", 16.0))) if _wait <= 0.0 else progress
		var talk: Array = spec.get("talk", [])
		if _said < talk.size() and progress > float(_said) / talk.size() and step > 0.0:
			var l: Array = talk[_said]
			Chatter.say(_people[int(l[0])].m.figure, str(l[1]), "say", 3.2)
			_said += 1
	if _leg >= path.size() - 1 and _said >= (spec.get("talk", []) as Array).size() or progress >= .985: progress = 1.0


func _raise_flag() -> void:
	if _flag == null:
		_flag = MeshInstance3D.new()
		var ring := TorusMesh.new()
		ring.inner_radius = .95
		ring.outer_radius = 1.12
		_flag.mesh = ring
		var mat := StandardMaterial3D.new()
		mat.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
		mat.albedo_color = Color("#ffc92e")
		_flag.material_override = mat
		_flag.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		Game.player.get_parent().add_child(_flag)
	_flag.global_position = _spot(_leg) + Vector3.UP * .12


func _laps(delta: float) -> void:
	var total: int = (spec.points as Array).size() * int(spec.get("n", 1))
	var gap := Game.player.global_position - _flag.global_position
	gap.y = 0
	if gap.length() < 1.7:
		_leg += 1
		progress = _leg / float(total)
		Events.sfx.emit("place", Vector3.INF)
		if _leg < total: _raise_flag()
	if _people.is_empty(): return
	# He runs beside you, never hurried, and talks.
	var p: Dictionary = _people[0]
	var beside := Game.player.global_position + (_flag.global_position - Game.player.global_position).normalized() * 1.6 + Vector3(.9, 0, 0)
	var to: Vector3 = beside - p.m.global_position
	to.y = 0
	_move(p, to if to.length() > .4 else Vector3.ZERO, clampf(to.length() * 2.5, 0.0, 8.0), delta)
	var talk: Array = spec.get("talk", [])
	if _said < talk.size() and progress >= float(_said) / talk.size():
		var l: Array = talk[_said]
		var who: Figure = p.m.figure if int(l[0]) == 0 else null
		if who == null or not Chatter.say(who, str(l[1]), "say", 3.0): Events.subtitles_requested.emit([{"speaker": "Lloyd" if int(l[0]) else str(People.cast()[p.id].get("names", ["?"])[0]), "text": str(l[1])}])
		_said += 1


func _unlock() -> void:
	if _locked and Game.player is Player: (Game.player as Player).input_locked = false
	_locked = false


func _win() -> void:
	active = false
	_unlock()
	_panel.visible = false
	var done := _done
	_done = Callable()
	if kind == "catch" or kind == "tail": get_tree().create_timer(1.4).timeout.connect(_dismiss.bind(_people.duplicate()))
	else: _dismiss(_people)
	_people = []
	_arrows.queue_redraw()
	if _flag != null:
		_flag.queue_free()
		_flag = null
	over.emit()
	if done.is_valid(): done.call()


## Give up quietly: the quest changed, or the game went back to the title.
func _clear() -> void:
	active = false
	_unlock()
	_done = Callable()
	_dismiss(_people)
	_people = []
	_arrows.queue_redraw()
	if is_instance_valid(_flag): _flag.queue_free()
	_flag = null
	if _panel != null: _panel.visible = false


func _dismiss(who: Array) -> void:
	for p in who:
		if is_instance_valid(p.m): p.m.queue_free()


## A yellow arrow over whoever has to be caught or followed, or at the edge of the picture on their side.
func _draw_arrows() -> void:
	var cam := get_viewport().get_camera_3d()
	if not active or cam == null: return
	var goals: Array[Vector3] = []
	if _flag != null: goals.append(_flag.global_position + Vector3.UP * .8)
	elif kind == "catch":
		for p in _people: if p.free: goals.append(p.m.global_position + Vector3.UP * (.7 if spec.has("beast") else 2.15))
	elif kind == "tail" and not _people.is_empty(): goals.append(_people[0].m.global_position + Vector3.UP * 2.15)
	var page := _arrows.size
	for g in goals:
		var to := cam.global_transform.affine_inverse() * g
		var at := cam.unproject_position(g)
		var way := Vector2.DOWN
		if to.z > -.1 or not Rect2(Vector2.ZERO, page).grow(-40.0).has_point(at):
			way = Vector2(to.x, 0.0 if to.z > -.1 else -to.y).normalized()
			if way == Vector2.ZERO: way = Vector2.RIGHT
			at = page * .5 + way * Vector2(page.x * .5 - 70.0, page.y * .5 - 130.0)
		else: at.y -= 14.0 + absf(sin(_t * 5.0)) * 10.0
		var side := way.orthogonal()
		var tip := PackedVector2Array([at + way * 26.0, at - way * 20.0 + side * 26.0, at - way * 8.0, at - way * 20.0 - side * 26.0])
		_arrows.draw_colored_polygon(tip, Color("#ffc92e"))
		tip.append(tip[0])
		_arrows.draw_polyline(tip, Color("#17171b"), 3.0, true)


func _draw_bar() -> void:
	var r := Rect2(Vector2.ZERO, _bar.size)
	var ink := Color("#17171b")
	_bar.draw_rect(r, Color("#e8e6df"))
	match kind:
		"hold":
			var lo := maxf(0.0, float(spec.get("low", .5)) - _easy)
			var hi := minf(1.0, float(spec.get("high", .8)) + _easy)
			_bar.draw_rect(Rect2(r.size.x * lo, 0, r.size.x * (hi - lo), r.size.y), Color("#8fe07a"))
			_bar.draw_rect(Rect2(r.size.x * lo, 0, r.size.x * (hi - lo) * clampf(progress, 0, 1), r.size.y), Color("#2fa84f"))
			_bar.draw_rect(Rect2(r.size.x * needle - 4, -5, 8, r.size.y + 10), Color("#d8202c"))
		"timing":
			var w := .11 + _easy * .3
			_bar.draw_rect(Rect2(r.size.x * (.5 - w), 0, r.size.x * w * 2.0, r.size.y), Color("#ffc92e"))
			_bar.draw_rect(Rect2(r.size.x * needle - 4, -5, 8, r.size.y + 10), Color("#d8202c"))
		"tail":
			_bar.draw_rect(Rect2(0, 0, r.size.x * progress, r.size.y), Color("#5fa8ff"))
			_bar.draw_rect(Rect2(0, r.size.y - 8, r.size.x * _seen, 8), Color("#d8202c"))
		_: _bar.draw_rect(Rect2(0, 0, r.size.x * clampf(progress, 0, 1), r.size.y), Color("#ffc92e"))
	_bar.draw_rect(r, ink, false, 3.0)
