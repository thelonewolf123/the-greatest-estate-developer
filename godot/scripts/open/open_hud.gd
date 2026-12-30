class_name OpenHud
extends CanvasLayer
## A small slate in the corner: day, hour, sky, silver and what is owed when.

var _day: Label
var _cash: Label
var _due: Label
var _shown := -99999
var _flash := 0.0
var _keys: Label


func _ready() -> void:
	name = "OpenHud"
	layer = 6
	add_to_group("open_hud")
	var p := PanelContainer.new()
	p.anchor_left = 1
	p.anchor_right = 1
	p.offset_left = -24
	p.offset_right = -24
	p.offset_top = 20
	p.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	p.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var s := OpenUi.panel(Color(.06, .08, .125, .74), 10, 10)
	s.content_margin_left = 14
	s.content_margin_right = 14
	p.add_theme_stylebox_override("panel", s)
	add_child(p)
	var v := VBoxContainer.new()
	v.add_theme_constant_override("separation", 1)
	v.mouse_filter = Control.MOUSE_FILTER_IGNORE
	p.add_child(v)
	_day = OpenUi.text("", 15, Color("d7e2f0"), false)
	_cash = OpenUi.text("", 21, Color("ffd58a"), false)
	_due = OpenUi.text("", 13, Color("9fb0c8"), false)
	for l in [_day, _cash, _due]:
		l.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
		v.add_child(l)
	_keys = OpenUi.text("", 17, Color("ffe9bf"), false)
	_keys.anchor_left = .5
	_keys.anchor_right = .5
	_keys.anchor_top = 1
	_keys.anchor_bottom = 1
	_keys.offset_top = -206
	_keys.offset_bottom = -180
	_keys.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_keys.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_keys.add_theme_constant_override("outline_size", 6)
	_keys.add_theme_color_override("font_outline_color", Color(0, 0, 0, .75))
	add_child(_keys)
	var tc := get_tree().get_first_node_in_group("time_control")
	if tc: tc._badge.offset_top = 112


func _process(delta: float) -> void:
	var s: Dictionary = Game.state.open
	var world: SimWorld = Sim.world
	if world == null: return
	var ui := get_tree().get_first_node_in_group("dialogue_ui")
	visible = not (ui and ui.is_open()) and str(s.step) != "wake"
	var fight := get_tree().get_first_node_in_group("open_fight") as OpenFight
	_keys.text = fight.hint() if fight else ""
	var h := world.clock.hour_f()
	var d := OpenEstate.day(world)
	_day.text = "Day %d  •  %d:%02d  •  %s" % [d, int(h), int(fmod(h, 1.0) * 6.0) * 10, ["clear", "rain", "storm"][OpenRules.sky(s, d)]]
	var cash := int(s.cash)
	if _shown == -99999: _shown = cash
	if _shown != cash:
		_flash = 1.0
		_shown = int(move_toward(_shown, cash, maxf(1, absi(cash - _shown) * delta * 5.0)))
	_flash = maxf(0, _flash - delta)
	_cash.text = "%d silver" % _shown
	_cash.add_theme_color_override("font_color", Color("ffd58a").lerp(Color.WHITE, _flash))
	if bool(s.paid): _due.text = "Debt %d" % int(s.debt)
	else:
		var left := int(s.get("due", 7)) - d
		_due.text = "%d due %s" % [int(s.get("instalment", 300)), "tonight at eight" if left == 0 else "tomorrow" if left == 1 else "in %d days" % left if left > 1 else "now"]
	var bill := OpenRules.wage_bill(s)
	if bill > 0: _due.text += "  •  wages %d" % bill
