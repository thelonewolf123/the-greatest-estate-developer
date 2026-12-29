class_name OpenBoard
extends CanvasLayer
## The drawing table. Left: what can be chosen. Middle: the drawing, which moves
## the way the real thing would. Right: what the numbers say, what it costs and
## the line to sign on. Works with mouse, keyboard and pad.

var work := ""
var design := {}
var _screen: Control
var _title: Label
var _sheet: OpenSheet
var _options: VBoxContainer
var _measures: VBoxContainer
var _bill: Label
var _verdict: Label
var _sign: Button
var _down: Button
var _facts: Label
var _rows := {}                   ## option key: {buttons, note}
var _body: Control


func _ready() -> void:
	name = "OpenBoard"
	layer = 22
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_to_group("open_board")
	_build()
	_screen.visible = false


func is_open() -> bool:
	return _screen != null and _screen.visible


func st() -> Dictionary:
	return Game.state.open


func open(w: String) -> void:
	work = w
	var old: Dictionary = st().works[w].design
	design = (old if not old.is_empty() else OpenWorks.DEFAULTS[w]).duplicate()
	for k in OpenWorks.DEFAULTS[w]: design[k] = int(design.get(k, OpenWorks.DEFAULTS[w][k]))
	_fill()
	_screen.visible = true
	Game.player.input_locked = true
	if Game.player.has_method("stop"): Game.player.stop()
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	get_tree().paused = true
	Events.sfx.emit("page", Vector3.INF)
	var first: Dictionary = _rows[_rows.keys()[0]]
	first.buttons[int(design[_rows.keys()[0]])].grab_focus()


func close() -> void:
	if not is_open(): return
	_screen.visible = false
	get_tree().paused = false
	Game.player.input_locked = false
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	var town := get_tree().get_first_node_in_group("open_town") as OpenTown
	if town and work == "bridge" and st().works.bridge.st == "open": town.show_ghost(design)


# --- building the screen --------------------------------------------------------------

func _build() -> void:
	_screen = ColorRect.new()
	(_screen as ColorRect).color = Color(.05, .035, .025, .82)
	_screen.set_anchors_preset(Control.PRESET_FULL_RECT)
	add_child(_screen)
	var margin := MarginContainer.new()
	margin.set_anchors_preset(Control.PRESET_FULL_RECT)
	for side in ["left", "right", "top", "bottom"]: margin.add_theme_constant_override("margin_" + side, 22)
	_screen.add_child(margin)
	var frame := PanelContainer.new()
	frame.add_theme_stylebox_override("panel", OpenUi.panel(OpenUi.WOOD, 14, 12))
	margin.add_child(frame)
	var col := VBoxContainer.new()
	col.add_theme_constant_override("separation", 10)
	frame.add_child(col)
	var head := HBoxContainer.new()
	col.add_child(head)
	_title = OpenUi.text("", 24, Color("f3e3bd"), false)
	_title.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	head.add_child(_title)
	_down = OpenUi.button("Put the pencil down", close, 15)
	head.add_child(_down)
	var row := HBoxContainer.new()
	row.size_flags_vertical = Control.SIZE_EXPAND_FILL
	row.add_theme_constant_override("separation", 12)
	col.add_child(row)
	_body = row

	var left := _paper(row, 1.05)
	var scroll := ScrollContainer.new()
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	scroll.follow_focus = true
	left.add_child(scroll)
	_options = VBoxContainer.new()
	_options.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_options.add_theme_constant_override("separation", 9)
	scroll.add_child(_options)

	var mid := _paper(row, 1.35)
	_sheet = OpenSheet.new()
	_sheet.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_sheet.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	mid.add_child(_sheet)
	_facts = OpenUi.text("", 15, OpenUi.FADED)
	mid.add_child(_facts)

	var right := _paper(row, .95)
	_measures = VBoxContainer.new()
	_measures.add_theme_constant_override("separation", 8)
	right.add_child(_measures)
	right.add_child(OpenUi.line())
	_bill = OpenUi.text("", 17)
	right.add_child(_bill)
	var gap := Control.new()
	gap.size_flags_vertical = Control.SIZE_EXPAND_FILL
	right.add_child(gap)
	_verdict = OpenUi.text("", 19, OpenUi.INK)
	right.add_child(_verdict)
	_sign = OpenUi.button("Sign the drawing", _on_sign, 20, true)
	right.add_child(_sign)


func _paper(parent: Control, share: float) -> VBoxContainer:
	var p := PanelContainer.new()
	p.add_theme_stylebox_override("panel", OpenUi.panel(OpenUi.PAPER, 6, 14))
	p.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	p.size_flags_stretch_ratio = share
	parent.add_child(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 10)
	p.add_child(v)
	return v


func _fill() -> void:
	_title.text = OpenWorks.TITLES[work]
	OpenUi.clear(_options)
	_rows.clear()
	for key in OpenWorks.OPTIONS[work]:
		var opt: Array = OpenWorks.OPTIONS[work][key]
		_options.add_child(OpenUi.text(opt[0], 17, OpenUi.GOLD, false))
		var flow := HFlowContainer.new()
		flow.add_theme_constant_override("h_separation", 6)
		flow.add_theme_constant_override("v_separation", 6)
		_options.add_child(flow)
		var buttons := []
		for i in opt[1].size():
			var b := OpenUi.button(opt[1][i][0], _pick.bind(key, i), 16)
			flow.add_child(b)
			buttons.append(b)
		var note := OpenUi.text("", 15, OpenUi.FADED)
		_options.add_child(note)
		_rows[key] = {"buttons": buttons, "note": note}
	var known := []
	for id in OpenWorks.FINDINGS[work]:
		if st().facts.has(id): known.append("• " + str(OpenWorks.FINDINGS[work][id].note))
	_wire()
	_facts.text = "What you know\n" + "\n".join(known)
	_refresh()


## D-pad and arrow keys: left and right along a row of choices, up and down
## between rows, off the end of any row to the line to sign on.
func _wire() -> void:
	_down.text = "Put the pencil down  (%s)" % ("Esc" if Inputs.mode == "keyboard" else Inputs.label("dash"))
	var rows := _rows.values()
	for r in rows.size():
		var list: Array = rows[r].buttons
		for i in list.size():
			var b: Button = list[i]
			var above: Array = rows[r - 1].buttons if r > 0 else [_down]
			var below: Array = rows[r + 1].buttons if r < rows.size() - 1 else [_sign]
			b.focus_neighbor_left = b.get_path_to(list[maxi(0, i - 1)])
			b.focus_neighbor_right = b.get_path_to(list[i + 1] if i < list.size() - 1 else _sign)
			b.focus_neighbor_top = b.get_path_to(above[mini(i, above.size() - 1)])
			b.focus_neighbor_bottom = b.get_path_to(below[mini(i, below.size() - 1)])
	var last: Array = rows[rows.size() - 1].buttons
	_sign.focus_neighbor_left = _sign.get_path_to(last[0])
	_sign.focus_neighbor_top = _sign.get_path_to(last[0])
	_sign.focus_neighbor_bottom = _sign.get_path_to(_sign)
	_down.focus_neighbor_bottom = _down.get_path_to(rows[0].buttons[0])
	_down.focus_neighbor_left = _down.get_path_to(rows[0].buttons[0])


func _pick(key: String, i: int) -> void:
	design[key] = i
	Events.sfx.emit("step", Vector3.INF)
	_refresh()


func _refresh() -> void:
	for key in _rows:
		var row: Dictionary = _rows[key]
		for i in row.buttons.size(): OpenUi.style_button(row.buttons[i], false, i == int(design[key]))
		row.note.text = OpenWorks.OPTIONS[work][key][1][int(design[key])][1]
	var a := OpenWorks.analyse(work, design, st().facts, st().price)
	OpenUi.clear(_measures)
	for m in a.measures: _measures.add_child(OpenUi.measure(m[1], m[2], m[3]))
	var need := OpenRules.shortfall(st(), a.materials)
	var cost := OpenWorks.material_cost(need, st().price)
	var bits := []
	for k in a.materials:
		if int(a.materials[k]) > 0: bits.append("%s %d" % [str(OpenWorks.MATERIALS[k][0]).to_lower(), int(a.materials[k])])
	var crew := OpenRules.crew(st())
	var power := maxf(1.0, OpenRules.crew_power(st()))
	var days: float = float(a.hours) / (power * 11.0)
	var pace := "%d hours of work" % roundi(a.hours)
	if crew.size() > 0: pace += ", about %s for your crew of %d" % ["a day" if days < 1.2 else "%.1f days" % days, crew.size()]
	var advance := work == "floor"        # Bettany's first half pays for the floor
	_bill.text = "Materials: %s\nCost: %d silver%s\n%s" % [", ".join(bits), cost, "" if advance else "  (you have %d)" % int(st().cash), pace]
	var bill := OpenRules.wage_bill(st())
	if not advance and bill > 0:
		var income := 0
		for r in OpenRules.daily_income(st()): income += int(r[1])
		_bill.text += "\nEach evening: wages %d, coming in %d. Leaves %d in the purse tonight" % [bill, income, int(st().cash) - cost + income - bill]
	_verdict.text = "“%s”" % OpenWorks.verdict(a)
	_verdict.add_theme_color_override("font_color", OpenUi.INK if a.complete and int(a.worst) >= OpenWorks.PASS else OpenUi.BAD)
	var short: bool = not advance and int(st().cash) < cost
	_sign.disabled = short or not a.complete
	_sign.text = "Not enough silver" if short else "Still guessing" if not a.complete else "Sign it anyway" if int(a.worst) < OpenWorks.PASS else "Sign the drawing"
	_sheet.show_work(work, design, st().facts, a)
	var town := get_tree().get_first_node_in_group("open_town") as OpenTown
	if town and work == "bridge": town.show_ghost(design)


func _on_sign() -> void:
	var mats := OpenWorks.materials(work, design)
	if work != "floor" and not OpenRules.buy(st(), (Game.story as OpenStory).day(), OpenRules.shortfall(st(), mats)): return
	Events.sfx.emit("quest", Vector3.INF)
	close()
	(Game.story as OpenStory).signed(work, design)


func _unhandled_input(event: InputEvent) -> void:
	if is_open() and event.is_action_pressed("ui_cancel"):
		close()
		get_viewport().set_input_as_handled()
