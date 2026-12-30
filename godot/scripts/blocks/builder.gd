class_name Builder
extends Node3D
## Lloyd's estate builder: place and break one-metre blocks on a world grid,
## Minecraft-style, paid for from a materials stock. Unlocked by the System
## after the first Ondol. Press the build key to pick up blocks instead of the
## shovel; LMB breaks (refunds), RMB places, the wheel or number keys choose.
##
## Blocks live in Game.state.build so they save with everything else:
##   {cells: [[x, y, z, type], ...], stock: {timber: n, ...}, placed: n}

const REACH := 7.0
const MAX_BLOCKS := 4000
const MAX_LANTERN_LIGHTS := 12
## Each morning's delivery from the estate's woodlot, quarry and kilns.
const DAILY := {"timber": 12, "stone": 8, "clay": 6, "straw": 6, "glass": 2}
## The open world has no achievements, only Javier.
const REMARKS := {1: [["Javier", "What is it, sir?"], ["Lloyd", "It's a start."]], 10: [["Javier", "Ten. The neighbours are asking whether it's art."]], 25: [["Javier", "It has a shape now. I'm not saying which."]],
	50: [["Javier", "Your father asked if that's a second manor. I said I'd look into it."]], 100: [["Javier", "A hundred blocks, sir, and none of them have fallen on anyone. I've written home about it."]], 250: [["Lloyd (thought)", "Two hundred and fifty. Nobody asked for it, nobody's paying for it, and I haven't sat down since breakfast. I might be happy."]]}
const MILESTONES := {
	1: "Achievement • First Block. From hooligan to homeowner in one click.",
	10: "Achievement • Ten Blocks. Javier has started calling it ‘the incident’.",
	25: "Achievement • Twenty-five Blocks. Property value of Frontera rose by almost nothing.",
	50: "Achievement • Fifty Blocks. The baron asked if you are building a second manor. You did not deny it.",
	100: "Achievement • Master Builder. The System is mildly impressed. Clap.",
	250: "Achievement • Estate Developer. This is what you came to this world to do.",
}

var active := false
var selected := 0

var _cells := {}                ## Vector3i -> type
var _body: StaticBody3D
var _shapes := {}               ## Vector3i -> CollisionShape3D
var _views: Array[MultiMeshInstance3D] = []
var _lights: Array[OmniLight3D] = []
var _ghost: MeshInstance3D
var _outline: Node3D
var _held: MeshInstance3D
var _target_place := Vector3i.ZERO
var _target_break := Vector3i.ZERO
var _can_place := false
var _can_break := false
var _cooldown := 0.0
var _held_kick := 0.0
var _ui: CanvasLayer
var _slots: Array = []
var _stock_label: Label
var _help_label: Label
var _popup: Label
var _popup_t := 0.0
var _box := BoxShape3D.new()


func _ready() -> void:
	name = "Builder"
	Game.set_meta("builder", self)
	_box.size = Vector3.ONE
	_body = StaticBody3D.new()
	_body.name = "Blocks"
	_body.collision_layer = 1
	_body.collision_mask = 0
	add_child(_body)
	for t in Blocks.count():
		var mmi := MultiMeshInstance3D.new()
		var mm := MultiMesh.new()
		mm.transform_format = MultiMesh.TRANSFORM_3D
		mm.mesh = Blocks.cube()
		mmi.multimesh = mm
		mmi.material_override = Blocks.material(t)
		mmi.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
		add_child(mmi)
		_views.append(mmi)
	_build_cursor()
	_build_ui()
	_load()
	Events.quest_completed.connect(_on_quest_completed)
	Events.hour_changed.connect(_on_hour)


static func get_instance() -> Builder:
	return Game.get_meta("builder") if Game.has_meta("builder") and is_instance_valid(Game.get_meta("builder")) else null


func unlocked() -> bool:
	if Game.open_mode(): return Game.state.open.works.floor.st == "done"
	return Game.flag("ondol") or bool(_state().get("unlocked", false))


func _state() -> Dictionary:
	if not Game.state.has("build") or typeof(Game.state.build) != TYPE_DICTIONARY:
		Game.state.build = {}
	var b: Dictionary = Game.state.build
	if not b.has("cells"): b.cells = []
	if not b.has("stock"): b.stock = Blocks.START_STOCK.duplicate()
	if not b.has("placed"): b.placed = 0
	return b


func stock() -> Dictionary:
	return _state().stock


func _load() -> void:
	_cells.clear()
	for c in _state().cells:
		if c is Array and c.size() >= 4:
			_cells[Vector3i(int(c[0]), int(c[1]), int(c[2]))] = int(c[3])
	for k in stock().keys():
		stock()[k] = int(stock()[k])
	_state().placed = int(_state().placed)
	for cell in _cells:
		_add_shape(cell)
	_refresh_all()


func _save_cells() -> void:
	var out := []
	for cell in _cells:
		out.append([cell.x, cell.y, cell.z, _cells[cell]])
	_state().cells = out


# --- rendering ---------------------------------------------------------------

func _refresh_all() -> void:
	for t in Blocks.count():
		_refresh(t)


func _refresh(t: int) -> void:
	var mm := _views[t].multimesh
	var list: Array[Vector3i] = []
	for cell in _cells:
		if _cells[cell] == t:
			list.append(cell)
	mm.instance_count = list.size()
	for i in list.size():
		mm.set_instance_transform(i, Transform3D(Basis.IDENTITY, Vector3(list[i])))
	if Blocks.def(t).id == "lantern":
		_place_lights(list)


func _place_lights(list: Array[Vector3i]) -> void:
	for l in _lights:
		l.queue_free()
	_lights.clear()
	for i in mini(list.size(), MAX_LANTERN_LIGHTS):
		var l := OmniLight3D.new()
		l.light_color = Color("ffc56b")
		l.omni_range = 7.0
		l.light_energy = 1.6
		l.position = Vector3(list[i]) + Vector3(.5, .5, .5)
		add_child(l)
		_lights.append(l)


func _add_shape(cell: Vector3i) -> void:
	var cs := CollisionShape3D.new()
	cs.shape = _box
	cs.position = Vector3(cell) + Vector3(.5, .5, .5)
	_body.add_child(cs)
	_shapes[cell] = cs


func _build_cursor() -> void:
	_ghost = MeshInstance3D.new()
	_ghost.mesh = Blocks.cube()
	var gm := StandardMaterial3D.new()
	gm.transparency = BaseMaterial3D.TRANSPARENCY_ALPHA
	gm.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	gm.albedo_color = Color(1, 1, 1, .3)
	gm.no_depth_test = false
	_ghost.material_override = gm
	_ghost.visible = false
	_ghost.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(_ghost)
	_outline = Node3D.new()
	_outline.visible = false
	_outline.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	add_child(_outline)
	var om := StandardMaterial3D.new()
	om.shading_mode = BaseMaterial3D.SHADING_MODE_UNSHADED
	om.albedo_color = Color(0.05, 0.04, 0.03)
	for axis in 3:
		for a in [0.0, 1.0]:
			for b in [0.0, 1.0]:
				var e := MeshInstance3D.new()
				var bm := BoxMesh.new()
				var size := Vector3(.018, .018, .018)
				size[axis] = 1.02
				bm.size = size
				e.mesh = bm
				e.material_override = om
				var p := Vector3(a, b, 0)
				if axis == 0: p = Vector3(.5, a, b)
				elif axis == 1: p = Vector3(a, .5, b)
				else: p = Vector3(a, b, .5)
				e.position = p
				_outline.add_child(e)


func _ensure_held() -> void:
	if _held != null and is_instance_valid(_held):
		return
	var player := Game.player as Player
	if player == null or player.camera_rig == null or player.camera_rig.camera == null:
		return
	_held = MeshInstance3D.new()
	_held.mesh = Blocks.cube()
	_held.scale = Vector3.ONE * .2
	_held.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_held.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF
	player.camera_rig.camera.add_child(_held)


# --- UI ----------------------------------------------------------------------

func _build_ui() -> void:
	_ui = CanvasLayer.new()
	_ui.layer = 5
	add_child(_ui)
	var root := Control.new()
	root.set_anchors_preset(Control.PRESET_FULL_RECT)
	root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_ui.add_child(root)
	var col := VBoxContainer.new()
	col.anchor_left = .5
	col.anchor_right = .5
	col.anchor_top = 1.0
	col.anchor_bottom = 1.0
	col.grow_horizontal = Control.GROW_DIRECTION_BOTH
	col.grow_vertical = Control.GROW_DIRECTION_BEGIN
	col.offset_bottom = -18
	col.alignment = BoxContainer.ALIGNMENT_END
	col.add_theme_constant_override("separation", 6)
	col.mouse_filter = Control.MOUSE_FILTER_IGNORE
	root.add_child(col)
	_help_label = _label(14, Color("e9e2d0"))
	col.add_child(_help_label)
	_stock_label = _label(15, Color("ffd88a"))
	col.add_child(_stock_label)
	var bar := HBoxContainer.new()
	bar.alignment = BoxContainer.ALIGNMENT_CENTER
	bar.add_theme_constant_override("separation", 6)
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	col.add_child(bar)
	for t in Blocks.count():
		var slot := PanelContainer.new()
		slot.custom_minimum_size = Vector2(62, 74)
		slot.mouse_filter = Control.MOUSE_FILTER_IGNORE
		var v := VBoxContainer.new()
		v.alignment = BoxContainer.ALIGNMENT_CENTER
		v.mouse_filter = Control.MOUSE_FILTER_IGNORE
		slot.add_child(v)
		var icon := TextureRect.new()
		icon.texture = Blocks.texture(t)
		icon.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
		icon.custom_minimum_size = Vector2(40, 40)
		icon.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
		icon.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_CENTERED
		icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
		v.add_child(icon)
		var n := _label(12, Color.WHITE)
		v.add_child(n)
		bar.add_child(slot)
		_slots.append({"panel": slot, "count": n})
	_popup = _label(20, Color("ffe4a0"))
	_popup.anchor_left = .5
	_popup.anchor_right = .5
	_popup.anchor_top = .42
	_popup.anchor_bottom = .42
	_popup.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_popup.modulate.a = 0
	root.add_child(_popup)
	_ui.visible = false


func _label(size: int, color: Color) -> Label:
	var l := Label.new()
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	l.add_theme_color_override("font_outline_color", Color(0, 0, 0, .85))
	l.add_theme_constant_override("outline_size", 5)
	l.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return l


func _slot_style(on: bool) -> StyleBoxFlat:
	var s := StyleBoxFlat.new()
	s.bg_color = Color(0.08, 0.07, 0.06, .78) if not on else Color(.32, .24, .12, .92)
	s.border_color = Color("ffd27a") if on else Color(1, 1, 1, .18)
	s.set_border_width_all(3 if on else 1)
	s.set_corner_radius_all(6)
	s.content_margin_left = 4
	s.content_margin_right = 4
	return s


func _refresh_ui() -> void:
	var s := stock()
	var parts := []
	for k in Blocks.MATERIAL_NAMES:
		parts.append("%s %d" % [Blocks.MATERIAL_NAMES[k], int(s.get(k, 0))])
	_stock_label.text = "   ".join(parts)
	var d := Blocks.def(selected)
	var cost := []
	for k in d.cost:
		cost.append("%d %s" % [d.cost[k], str(Blocks.MATERIAL_NAMES[k]).to_lower()])
	_help_label.text = "%s  (%s)\n%s break   %s place   %s choose   %s back to the shovel" % [
		d.name, ", ".join(cost), Inputs.label("attack"), Inputs.label("lock_on"),
		"Wheel / 3-0" if Inputs.mode != "gamepad" else "LB / RB", Inputs.label("build_mode")]
	for t in _slots.size():
		var slot: Dictionary = _slots[t]
		(slot.panel as PanelContainer).add_theme_stylebox_override("panel", _slot_style(t == selected))
		(slot.count as Label).text = str(affordable(t))


func popup(text: String) -> void:
	_popup.text = text
	_popup_t = 1.4


# --- economy -------------------------------------------------------------------

func affordable(t: int) -> int:
	var best := 9999
	var d := Blocks.def(t)
	for k in d.cost:
		best = mini(best, int(stock().get(k, 0)) / int(d.cost[k]))
	return best


func _pay(t: int, sign: int) -> void:
	var d := Blocks.def(t)
	for k in d.cost:
		stock()[k] = maxi(0, int(stock().get(k, 0)) - sign * int(d.cost[k]))


func give(material: String, amount: int) -> void:
	stock()[material] = int(stock().get(material, 0)) + amount
	if active: _refresh_ui()


## A shovel strike that hit nothing: dig the ground ahead for clay or stone.
## Returns true when it dug.
func dig(from: Vector3, dir: Vector3) -> bool:
	if not unlocked() or Game.story == null:
		return false
	var space := get_world_3d().direct_space_state
	var q := PhysicsRayQueryParameters3D.create(from, from + dir * 3.2, 1)
	q.exclude = [Game.player.get_rid(), _body.get_rid()]
	var hit := space.intersect_ray(q)
	if hit.is_empty() or (hit.normal as Vector3).y < .6:
		return false
	var shape_owner = hit.collider
	var terrain := false
	if shape_owner is CollisionObject3D:
		for owner_id in (shape_owner as CollisionObject3D).get_shape_owners():
			for i in (shape_owner as CollisionObject3D).shape_owner_get_shape_count(owner_id):
				if (shape_owner as CollisionObject3D).shape_owner_get_shape(owner_id, i) is HeightMapShape3D:
					terrain = true
	if not terrain:
		return false
	var stone := randf() < .3
	give("stone" if stone else "clay", 1)
	Juice.burst(self, hit.position + Vector3.UP * .05, Color("8e8a85") if stone else Color("9b5a3a"), 12, 3.0, .06, .5, .8)
	Events.sfx.emit("dig", hit.position)
	popup("+1 %s" % ("Stone" if stone else "Clay"))
	return true


# --- input ---------------------------------------------------------------------

func toggle() -> void:
	if not active and not unlocked():
		Events.toast.emit("The builders' yard opens once the Copper Stag's floor is warm" if Game.open_mode() else "Estate Builder unlocks when the Copper Stag’s floor is warm. Finish the Ondol first.")
		return
	active = not active
	_ui.visible = active
	_ghost.visible = false
	_outline.visible = false
	if active:
		_ensure_held()
		_refresh_ui()
		if not bool(_state().get("taught", false)):
			_state().taught = true
			if Game.open_mode():
				Events.subtitles_requested.emit(Data.resolve_lines([{"s": "Lloyd (thought)", "t": "Blocks. One metre each way, honest corners. %s sets one down, %s knocks it out again, and the wheel picks the stuff." % [Inputs.label("lock_on"), Inputs.label("attack")]}]))
			else: Events.subtitles_requested.emit(Data.resolve_lines([
				{"s": "System", "t": "Estate Builder • Look at the ground and press %s to place a block. %s knocks one out and refunds it." % [Inputs.label("lock_on"), Inputs.label("attack")]},
				{"s": "Lloyd (thought)", "t": "One-metre blocks on a grid. Honestly, it’s the most sensible building code in this world."},
			]))
	if _held:
		_held.visible = active
	Events.sfx.emit("ui_select", Vector3.INF)


func _unhandled_input(event: InputEvent) -> void:
	if get_tree().paused or Game.player == null:
		return
	if event.is_action_pressed("build_mode") and not event.is_echo():
		if (Game.player as Player).input_locked:
			return
		toggle()
		get_viewport().set_input_as_handled()
		return
	if not active:
		return
	if event is InputEventMouseButton and event.pressed:
		var mb := event as InputEventMouseButton
		if mb.button_index == MOUSE_BUTTON_WHEEL_UP: _select(selected - 1)
		elif mb.button_index == MOUSE_BUTTON_WHEEL_DOWN: _select(selected + 1)
	if event is InputEventKey and event.pressed and not event.echo:
		var k := (event as InputEventKey).keycode
		if k >= KEY_3 and k <= KEY_9: _select(k - KEY_3)
		elif k == KEY_0: _select(7)
	if event.is_action_pressed("skill"): _select(selected + 1)
	if event.is_action_pressed("burst"): _select(selected - 1)


func _select(t: int) -> void:
	selected = posmod(t, Blocks.count())
	_refresh_ui()
	Events.sfx.emit("ui_move", Vector3.INF)


func _process(delta: float) -> void:
	_popup_t = maxf(0.0, _popup_t - delta)
	_popup.modulate.a = clampf(_popup_t * 1.6, 0.0, 1.0)
	_popup.offset_top = -40.0 * (1.4 - _popup_t)
	_ui.visible = active or _popup_t > 0.0
	var player := Game.player as Player
	if not active or player == null or not is_instance_valid(player):
		return
	_cooldown = maxf(0.0, _cooldown - delta)
	_held_kick = maxf(0.0, _held_kick - delta * 6.0)
	_aim(player)
	if _held:
		var sel := Blocks.material(selected)
		if _held.material_override != sel:
			_held.material_override = sel
		var speed := Vector2(player.velocity.x, player.velocity.z).length()
		var bob := sin(Time.get_ticks_msec() * .009) * minf(1.0, speed / 6.0) * .012
		_held.visible = active and player.camera_rig.in_eyes()
		_held.position = Vector3(.2, -.22 + bob - _held_kick * .05, -.36 + _held_kick * .06)
		_held.rotation = Vector3(.25 - _held_kick * .6, -.55, .12)
	if player.input_locked or _cooldown > 0.0:
		return
	if Input.is_action_pressed("attack") and _can_break:
		_break(_target_break)
		_cooldown = .22
	elif Input.is_action_pressed("lock_on") and _can_place:
		_place(_target_place, selected)
		_cooldown = .2


func _aim(player: Player) -> void:
	var cam := player.camera_rig.camera
	var from := cam.global_position
	var dir := -cam.global_transform.basis.z
	var space := get_world_3d().direct_space_state
	var q := PhysicsRayQueryParameters3D.create(from, from + dir * REACH, 1)
	q.exclude = [player.get_rid()]
	var hit := space.intersect_ray(q)
	_can_place = false
	_can_break = false
	if hit.is_empty():
		_ghost.visible = false
		_outline.visible = false
		return
	var p: Vector3 = hit.position
	var n: Vector3 = hit.normal
	if hit.collider == _body:
		_target_break = Vector3i((p - n * .05).floor())
		_can_break = _cells.has(_target_break)
		_target_place = _target_break + Vector3i(n.round())
	else:
		# Off the world: sit the block on whatever was hit.
		_target_place = Vector3i((p + n * .5).floor())
		if n.y > .6:
			_target_place.y = int(floor(p.y + .02))
	_outline.visible = _can_break
	if _can_break:
		_outline.position = Vector3(_target_break)
	_can_place = _placeable(_target_place, player)
	_ghost.visible = true
	_ghost.position = Vector3(_target_place)
	var gm := _ghost.material_override as StandardMaterial3D
	var ok := _can_place and affordable(selected) > 0
	gm.albedo_color = Color(.55, 1, .6, .28) if ok else Color(1, .35, .3, .25)
	if not ok:
		_can_place = false


func _placeable(cell: Vector3i, player: Player) -> bool:
	if _cells.has(cell) or _cells.size() >= MAX_BLOCKS:
		return false
	# Never inside Lloyd (or anyone standing right there).
	var box := AABB(Vector3(cell), Vector3.ONE)
	var p := player.global_position
	var body := AABB(p - Vector3(.5, 0, .5), Vector3(1.0, 1.85, 1.0))
	if box.intersects(body):
		return false
	return Vector3(cell).distance_to(p) < REACH + 1.0


func _place(cell: Vector3i, t: int) -> void:
	if affordable(t) <= 0:
		Events.toast.emit("Not enough materials. Dig for clay and stone, or wait for the morning delivery.")
		return
	_pay(t, 1)
	_cells[cell] = t
	_add_shape(cell)
	_refresh(t)
	_save_cells()
	_state().placed = int(_state().placed) + 1
	_held_kick = 1.0
	var at := Vector3(cell) + Vector3(.5, 0, .5)
	Events.sfx.emit("place", at)
	Juice.dust_ring(self, at, .35)
	(Game.player as Player).camera_rig.shake(.02)
	_refresh_ui()
	var placed := int(_state().placed)
	if MILESTONES.has(placed):
		var said: Array = REMARKS[placed].map(func(l): return {"s": l[0], "t": l[1]}) if Game.open_mode() else [{"s": "System", "t": MILESTONES[placed]}]
		Events.subtitles_requested.emit(Data.resolve_lines(said))
		Events.sfx.emit("unlock", Vector3.INF)
	if Blocks.def(t).id == "glass" and not bool(_state().get("glass_joke", false)):
		_state().glass_joke = true
		Events.subtitles_requested.emit(Data.resolve_lines([
			{"s": "Javier", "t": "Glass. Do you know what glass costs, Master Lloyd?"},
			{"s": "Lloyd", "t": "Less than a cold winter. Write that down."}]))


func _break(cell: Vector3i) -> void:
	if not _cells.has(cell):
		return
	var t: int = _cells[cell]
	_cells.erase(cell)
	if _shapes.has(cell):
		(_shapes[cell] as Node).queue_free()
		_shapes.erase(cell)
	_pay(t, -1)
	_refresh(t)
	_save_cells()
	_held_kick = .6
	var at := Vector3(cell) + Vector3(.5, .5, .5)
	Events.sfx.emit("break", at)
	Juice.burst(self, at, Color(Blocks.def(t).base), 16, 3.2, .09, .55, .6)
	_refresh_ui()


# --- story hooks ---------------------------------------------------------------

func _on_quest_completed(q: Dictionary) -> void:
	if str(q.get("id", "")) != "ondol" or bool(_state().get("announced", false)):
		return
	_state().unlocked = true
	_state().announced = true
	Events.subtitles_requested.emit(Data.resolve_lines([
		{"s": "System", "t": "New skill • Estate Builder. Press %s to build with blocks anywhere on the estate. Materials sold separately." % Inputs.label("build_mode")},
		{"s": "Lloyd (thought)", "t": "A building skill. For a civil engineer. Finally this world is speaking my language."},
		{"s": "Javier", "t": "Why are you smiling like that?"},
	]))


func _on_hour(hour: int) -> void:
	if hour != 7 or not unlocked():
		return
	for k in DAILY:
		give(k, int(DAILY[k]))
	Events.toast.emit("Morning delivery for the estate: 12 timber, 8 stone, 6 clay, 6 straw, 2 glass")


## Blocks within `radius` metres (on the ground plane) of `center`.
func count_near(center: Vector3, radius: float) -> int:
	var n := 0
	for cell in _cells:
		if Vector2(cell.x + .5 - center.x, cell.z + .5 - center.z).length() <= radius:
			n += 1
	return n


## Block count, for tests and the journal.
func block_count() -> int:
	return _cells.size()


## Place without the camera (tests, tools).
func place_at(cell: Vector3i, t: int) -> bool:
	if _cells.has(cell) or affordable(t) <= 0:
		return false
	_place(cell, t)
	return true


func break_at(cell: Vector3i) -> void:
	_break(cell)
