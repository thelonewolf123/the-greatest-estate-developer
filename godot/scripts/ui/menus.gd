class_name Menus
extends CanvasLayer
## Title, pause, journal, settings and credits screens. Built entirely in code.
## Everything is keyboard/gamepad navigable: the first control of each screen
## grabs focus, 'menu' / ui_cancel walks back. Screens that pause the game use
## get_tree().paused and broadcast Events.paused_changed.

signal start_requested(new_game: bool)

const ACCENT := Color("#ffd58a")
const TEXT := Color("#eef4ff")
const SUBTLE := Color("#9fb0c8")
const PANEL_BG := Color("#0f1420")
const DOT_COLOR := Color("#5fa8ff")
const MAP_SIZE := 520.0
const MAP_SAMPLES := 601
const MAP_HALF := 600.0

const DEFAULT_SETTINGS := {
	"vol_Master": 1.0,
	"vol_Music": 0.35,
	"vol_SFX": 0.85,
	"vol_Voice": 1.0,
	"mouse_sensitivity": 0.0025,
	"stick_sensitivity": 2.6,
	"view_width": 90.0,
	"invert_y": false,
	"shake": true,
	"fullscreen": false,
	"shadows": true,
	"draw_distance": 700.0,
	"text_speed": 45.0,
}

var _theme: Theme
var _root: Control

var _title: Control
var _pause: Control
var _journal: Control
var _settings_panel: Control
var _credits: Control
var _confirm: Control
var _confirm_mode := "open"   # which campaign the "start over" box is for
var _earlier_open := false   # the title screen shows the earlier versions

var _title_buttons: VBoxContainer
var _title_first: Button = null
var _title_new_button: Button = null
var _pause_first: Button = null
var _time_button: Button = null
var _journal_first: Button = null
var _settings_first: Control = null
var _credits_first: Button = null
var _confirm_no: Button = null

var _journal_chapter: Label
var _journal_quest: Label
var _journal_objective: Label
var _rp_status: Label
var _rp_status_title: Label
var _rp_status_sep: HSeparator
var _journal_done: Label
var _journal_quests: VBoxContainer
var _journal_people: ScrollContainer
var _journal_people_list: VBoxContainer
var _journal_people_button: Button
var _system_button: Button
var _powers_panel: VBoxContainer
var _journal_map: Control
var _story_panel: ScrollContainer
var _story_text: RichTextLabel
var _story_button: Button

var _city_plan: Control
var _city_button: Button
var _map_overlay: Control
var _map_texture_rect: TextureRect
var _map_player: Label
var _map_marker: Label
var _map_texture: ImageTexture = null
var _map_labels_built := false

var _sliders: Dictionary = {}
var _slider_labels: Dictionary = {}
var _mouse_slider: HSlider
var _draw_option: OptionButton

var _settings_return := "title"
var _journal_return := "play"
var _playing := false

var _syncing := false
var _built := false


func _ready() -> void:
	layer = 20
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_to_group("menus")
	_build_theme()
	_build()
	_built = true
	apply_settings()


func _process(_delta: float) -> void:
	# Any open screen keeps the pointer usable.
	if is_open() and Input.mouse_mode != Input.MOUSE_MODE_VISIBLE:
		Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func is_open() -> bool:
	var book := get_tree().get_first_node_in_group("open_book") if is_inside_tree() else null
	if book and book.is_open(): return true
	return _vis(_title) or _vis(_pause) or _vis(_journal) \
		or _vis(_settings_panel) or _vis(_credits) or _vis(_confirm)


# --- construction -----------------------------------------------------------

func _build_theme() -> void:
	_theme = Theme.new()
	_theme.default_font_size = 18

	_theme.set_stylebox("normal", "Button", _button_style(
		Color(0.07, 0.09, 0.13, 0.88), Color(1.0, 1.0, 1.0, 0.10), 1))
	_theme.set_stylebox("hover", "Button", _button_style(
		Color(0.16, 0.14, 0.09, 0.95), ACCENT, 1))
	_theme.set_stylebox("pressed", "Button", _button_style(
		Color(0.22, 0.18, 0.10, 1.0), ACCENT, 1))
	_theme.set_stylebox("hover_pressed", "Button", _button_style(
		Color(0.24, 0.20, 0.11, 1.0), ACCENT, 1))
	_theme.set_stylebox("disabled", "Button", _button_style(
		Color(0.06, 0.07, 0.09, 0.6), Color(1.0, 1.0, 1.0, 0.06), 1))
	_theme.set_stylebox("focus", "Button", _focus_style())
	_theme.set_color("font_color", "Button", TEXT)
	_theme.set_color("font_hover_color", "Button", ACCENT)
	_theme.set_color("font_pressed_color", "Button", ACCENT)
	_theme.set_color("font_hover_pressed_color", "Button", ACCENT)
	_theme.set_color("font_focus_color", "Button", ACCENT)
	_theme.set_color("font_disabled_color", "Button", Color(0.5, 0.55, 0.62, 0.7))
	_theme.set_font_size("font_size", "Button", 20)
	_theme.set_stylebox("panel", "PanelContainer", _panel_style(0.88))


func _build() -> void:
	_root = Control.new()
	_root.name = "Root"
	_root.theme = _theme
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_full(_root)
	add_child(_root)

	_build_title()
	_build_pause()
	_build_journal()
	_build_settings()
	_build_credits()
	_build_confirm()


func _button_style(bg: Color, border: Color, width: int) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = bg
	sb.set_corner_radius_all(8)
	sb.corner_detail = 8
	sb.border_width_left = width
	sb.border_width_top = width
	sb.border_width_right = width
	sb.border_width_bottom = width
	sb.border_color = border
	sb.content_margin_left = 16.0
	sb.content_margin_right = 16.0
	sb.content_margin_top = 9.0
	sb.content_margin_bottom = 9.0
	return sb


func _focus_style() -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(0.0, 0.0, 0.0, 0.0)
	sb.set_corner_radius_all(8)
	sb.corner_detail = 8
	sb.border_width_left = 2
	sb.border_width_top = 2
	sb.border_width_right = 2
	sb.border_width_bottom = 2
	sb.border_color = ACCENT
	sb.content_margin_left = 16.0
	sb.content_margin_right = 16.0
	sb.content_margin_top = 9.0
	sb.content_margin_bottom = 9.0
	return sb


func _panel_style(alpha: float) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(PANEL_BG.r, PANEL_BG.g, PANEL_BG.b, alpha)
	sb.set_corner_radius_all(16)
	sb.corner_detail = 12
	sb.border_width_left = 1
	sb.border_width_top = 1
	sb.border_width_right = 1
	sb.border_width_bottom = 1
	sb.border_color = Color(1.0, 1.0, 1.0, 0.10)
	sb.content_margin_left = 26.0
	sb.content_margin_top = 22.0
	sb.content_margin_right = 26.0
	sb.content_margin_bottom = 22.0
	return sb


func _full(c: Control) -> void:
	c.anchor_left = 0.0
	c.anchor_top = 0.0
	c.anchor_right = 1.0
	c.anchor_bottom = 1.0
	c.offset_left = 0.0
	c.offset_top = 0.0
	c.offset_right = 0.0
	c.offset_bottom = 0.0


func _background(parent: Control, alpha: float) -> ColorRect:
	var bg := ColorRect.new()
	bg.color = Color(0.02, 0.03, 0.05, alpha)
	bg.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_full(bg)
	parent.add_child(bg)
	return bg


func _label(text: String, size: int, color: Color = TEXT) -> Label:
	var l := Label.new()
	l.text = text
	l.add_theme_font_size_override("font_size", size)
	l.add_theme_color_override("font_color", color)
	return l


func _title_label(text: String, size: int) -> Label:
	var l := _label(text, size, ACCENT)
	l.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	l.add_theme_color_override("font_outline_color", Color(0.0, 0.0, 0.0, 0.75))
	l.add_theme_constant_override("outline_size", 6)
	return l


func _menu_button(text: String, action: Callable) -> Button:
	var b := Button.new()
	b.text = text
	b.custom_minimum_size = Vector2(0.0, 46.0)
	b.focus_mode = Control.FOCUS_ALL
	b.action_mode = BaseButton.ACTION_MODE_BUTTON_PRESS
	b.add_theme_font_size_override("font_size", 20)
	b.pressed.connect(action)
	return b


func _screen(name: String) -> Control:
	var c := Control.new()
	c.name = name
	c.visible = false
	_full(c)
	_root.add_child(c)
	return c


func _centered_panel(screen: Control, width: float) -> VBoxContainer:
	var center := CenterContainer.new()
	center.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_full(center)
	screen.add_child(center)

	var panel := PanelContainer.new()
	panel.add_theme_stylebox_override("panel", _panel_style(0.9))
	Lens.keep_within(panel, width)
	center.add_child(panel)

	var box := VBoxContainer.new()
	box.name = "Body"
	box.add_theme_constant_override("separation", 12)
	panel.add_child(box)
	return box


func _spacer(parent: Control, height: float) -> Control:
	var s := Control.new()
	s.custom_minimum_size = Vector2(0.0, height)
	s.mouse_filter = Control.MOUSE_FILTER_IGNORE
	parent.add_child(s)
	return s


func _clear(container: Node) -> void:
	for child in container.get_children():
		container.remove_child(child)
		child.queue_free()


# --- title ------------------------------------------------------------------

func _build_title() -> void:
	_title = _screen("Title")
	_background(_title, 0.52)
	var box := _centered_panel(_title, 470.0)

	var title := _title_label(Data.title().replace(" Estate ", " Estate\n"), 37)
	box.add_child(title)

	var subtitle := _title_label("The Frontera Estate", 24)
	subtitle.add_theme_color_override("font_color", SUBTLE)
	box.add_child(subtitle)

	_spacer(box, 18.0)

	_title_buttons = VBoxContainer.new()
	_title_buttons.name = "Buttons"
	_title_buttons.add_theme_constant_override("separation", 8)
	box.add_child(_title_buttons)


func _rebuild_title_buttons() -> void:
	_clear(_title_buttons)
	_title_first = null
	_title_new_button = null

	if _earlier_open:
		# The two campaigns made before the novel mode, kept with their saves.
		var note := _label("These earlier versions don’t follow the novel. Your saves in them are kept.", 16)
		note.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		note.add_theme_color_override("font_color", SUBTLE)
		_title_buttons.add_child(note)
		if Game.has_open_save():
			_title_first = _menu_button("Continue the First Instalment", _on_continue)
			_title_buttons.add_child(_title_first)
		var open_new := _menu_button("New game: the First Instalment", _on_new_game)
		_title_buttons.add_child(open_new)
		_title_new_button = open_new
		if _title_first == null: _title_first = open_new
		_title_buttons.add_child(_menu_button("Continue Season One" if Game.has_save() else "New game: Season One", _on_season))
		_title_buttons.add_child(_menu_button("Back", _on_earlier.bind(false)))
		return

	# The novel is the game: Continue and New Game are its.
	if Saves.has_slot("novel56"):
		_title_first = _menu_button("Continue", _on_novel_continue)
		_title_buttons.add_child(_title_first)
	var new_game := _menu_button("New Game", _on_novel_new)
	_title_buttons.add_child(new_game)
	_title_new_button = new_game
	if _title_first == null:
		_title_first = new_game
	_title_buttons.add_child(_menu_button("Earlier versions", _on_earlier.bind(true)))

	_title_buttons.add_child(_menu_button("Settings", _on_settings_from_title))
	_title_buttons.add_child(_menu_button("Credits", _on_credits))
	if not OS.has_feature("web"):
		_title_buttons.add_child(_menu_button("Quit", _on_quit))


## Called by main at startup.
func show_title() -> void:
	_playing = false
	_hide_all()
	if get_tree().paused:
		get_tree().paused = false
		Events.paused_changed.emit(false)
	_earlier_open = false
	_rebuild_title_buttons()
	_show_screen(_title)
	_focus(_title_first)


func _on_novel() -> void:
	Game.mode = "novel"
	_start(not Saves.has_slot(Game.slot()))


func _on_novel_continue() -> void:
	Game.mode = "novel"
	_start(false)


func _on_novel_new() -> void:
	if Saves.has_slot("novel56"):
		_confirm_mode = "novel"
		_show_confirm()
	else:
		Game.mode = "novel"
		_start(true)


## The title screen's second page: the First Instalment and Season One.
func _on_earlier(open: bool) -> void:
	_earlier_open = open
	_rebuild_title_buttons()
	_focus(_title_first)


func _on_continue() -> void:
	Game.mode = "open"
	_start(false)


func _on_new_game() -> void:
	if Game.has_open_save():
		_confirm_mode = "open"
		_show_confirm()
	else:
		Game.mode = "open"
		_start(true)


## The earlier, linear campaign, in its own save slot.
func _on_season() -> void:
	Game.mode = "season"
	_start(not Game.has_save())


func _start(new_game: bool) -> void:
	_hide_all()
	_playing = true
	if get_tree().paused:
		get_tree().paused = false
		Events.paused_changed.emit(false)
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED
	start_requested.emit(new_game)


func _on_quit() -> void:
	get_tree().quit()


# --- pause ------------------------------------------------------------------

func _build_pause() -> void:
	_pause = _screen("Pause")
	_background(_pause, 0.6)
	var box := _centered_panel(_pause, 360.0)

	var title := _title_label("Paused", 40)
	box.add_child(title)
	_spacer(box, 8.0)

	var buttons := VBoxContainer.new()
	buttons.add_theme_constant_override("separation", 8)
	box.add_child(buttons)

	_pause_first = _menu_button("Resume", _on_resume)
	buttons.add_child(_pause_first)
	buttons.add_child(_menu_button("Journal", _on_journal_from_pause))
	buttons.add_child(_menu_button("Settings", _on_settings_from_pause))
	_time_button = _menu_button("Time  ×1", _on_time_from_pause)
	buttons.add_child(_time_button)
	buttons.add_child(_menu_button("Save Game", _on_save))
	buttons.add_child(_menu_button("Quit to Title", _on_quit_to_title))


func open_pause() -> void:
	if not _playing:
		return
	_hide_screens()
	_refresh_time_button()
	_pause.visible = true
	_pause_game()
	_focus(_pause_first)


## Pause › Time: cycle 1× / 2× / 4× / 8× (the controller's way to fast-forward).
func _on_time_from_pause() -> void:
	var tc := get_tree().get_first_node_in_group("time_control")
	if tc != null:
		tc.cycle()
	_refresh_time_button()


func _refresh_time_button() -> void:
	var tc := get_tree().get_first_node_in_group("time_control")
	if _time_button != null and tc != null:
		_time_button.text = "Time  ×%d   (%s)" % [int(tc.speed()), Inputs.label("time_speed")] \
			if Inputs.mode == "keyboard" else "Time  ×%d" % int(tc.speed())


func _on_resume() -> void:
	close_pause()


func close_pause() -> void:
	_hide_all()
	_resume()


func _resume() -> void:
	get_tree().paused = false
	Events.paused_changed.emit(false)
	Input.mouse_mode = Input.MOUSE_MODE_CAPTURED


func _pause_game() -> void:
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	if not get_tree().paused:
		get_tree().paused = true
		Events.paused_changed.emit(true)


func _on_save() -> void:
	Game.save()
	Events.toast.emit("Saved")


func _on_quit_to_title() -> void:
	Game.save()
	get_tree().paused = false
	Events.paused_changed.emit(false)
	_hide_all()
	get_tree().reload_current_scene()


# --- journal ----------------------------------------------------------------

func _build_journal() -> void:
	_journal = _screen("Journal")
	_background(_journal, 0.72)
	var box := _centered_panel(_journal, 920.0)

	var header := HBoxContainer.new()
	header.add_theme_constant_override("separation", 12)
	box.add_child(header)
	header.add_child(_title_label("Journal", 36))

	var header_gap := Control.new()
	header_gap.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	header_gap.mouse_filter = Control.MOUSE_FILTER_IGNORE
	header.add_child(header_gap)
	_system_button = _menu_button("System", _toggle_system)
	_system_button.custom_minimum_size = Vector2(115,0)
	_city_button = _menu_button("City", _show_city)
	header.add_child(_city_button)
	_city_button.visible = Data.places.has("manor")
	header.add_child(_system_button)
	_story_button = _menu_button("Story", _on_story_toggle)
	_story_button.custom_minimum_size = Vector2(110, 0)
	header.add_child(_story_button)
	_journal_people_button = _menu_button("Estate", _on_people_toggle)
	_journal_people_button.custom_minimum_size = Vector2(140.0, 0.0)
	header.add_child(_journal_people_button)
	var hint := _label("[" + Inputs.label("menu") + "] Back", 18, SUBTLE)
	header.add_child(hint)

	var content := BoxContainer.new()                # the map goes under the text in a narrow window
	var turn := func() -> void:
		content.vertical = get_viewport().get_visible_rect().size.x < 960.0
		hint.visible = not content.vertical                  # the Back button below says the same
		header.add_theme_constant_override("separation", 6 if content.vertical else 12)
	get_viewport().size_changed.connect(turn)
	turn.call()
	content.add_theme_constant_override("separation", 24)
	content.size_flags_vertical = Control.SIZE_EXPAND_FILL
	box.add_child(content)

	var left := VBoxContainer.new()
	left.custom_minimum_size = Vector2(340.0, 0.0)
	left.size_flags_vertical = Control.SIZE_EXPAND_FILL
	left.add_theme_constant_override("separation", 8)
	content.add_child(left)

	_journal_chapter = _label("", 18, ACCENT)
	_journal_chapter.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	left.add_child(_journal_chapter)

	_journal_quest = _label("", 24)
	_journal_quest.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	left.add_child(_journal_quest)

	_journal_objective = _label("", 18, SUBTLE)
	_journal_objective.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	left.add_child(_journal_objective)

	left.add_child(HSeparator.new())

	_rp_status_title = _label("Relationship Points", 18, ACCENT)
	left.add_child(_rp_status_title)
	_rp_status = _label("", 16, SUBTLE)
	_rp_status.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	left.add_child(_rp_status)

	_rp_status_sep = HSeparator.new()
	left.add_child(_rp_status_sep)

	_journal_done = _label("Completed quests", 18, ACCENT)
	left.add_child(_journal_done)

	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size = Vector2(340.0, 120.0)
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	left.add_child(scroll)

	_journal_quests = VBoxContainer.new()
	_journal_quests.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_journal_quests.add_theme_constant_override("separation", 4)
	scroll.add_child(_journal_quests)

	var map := _build_map()
	content.add_child(map)
	_journal_map = map

	# Estate accounts and crew allocation.
	_journal_people = ScrollContainer.new()
	_journal_people.name = "Estate"
	_journal_people.custom_minimum_size = Vector2(MAP_SIZE, MAP_SIZE)
	_journal_people.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_journal_people.visible = false
	content.add_child(_journal_people)
	_powers_panel = VBoxContainer.new()
	_powers_panel.custom_minimum_size = Vector2(MAP_SIZE,MAP_SIZE)
	_powers_panel.hide()
	content.add_child(_powers_panel)
	_story_panel = ScrollContainer.new()
	_story_panel.name = "Story"
	_story_panel.custom_minimum_size = Vector2(MAP_SIZE, MAP_SIZE)
	_story_panel.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	_story_panel.visible = false
	content.add_child(_story_panel)
	_story_text = RichTextLabel.new()
	_story_text.bbcode_enabled = true
	_story_text.meta_clicked.connect(_read_chapter)
	_story_text.fit_content = true
	_story_text.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_story_text.add_theme_font_size_override("normal_font_size", 16)
	_story_text.add_theme_font_size_override("bold_font_size", 19)
	_story_panel.add_child(_story_text)
	_journal_people_list = VBoxContainer.new()
	_journal_people_list.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	_journal_people_list.add_theme_constant_override("separation", 10)
	_journal_people.add_child(_journal_people_list)

	_journal_first = _menu_button("Back", _on_back)
	box.add_child(_journal_first)


func _build_map() -> Control:
	var overlay := Control.new()
	overlay.name = "Map"
	overlay.custom_minimum_size = Vector2(MAP_SIZE, MAP_SIZE)
	overlay.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	overlay.clip_contents = true
	overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_map_overlay = overlay

	_map_texture_rect = TextureRect.new()
	_map_texture_rect.name = "Terrain"
	_map_texture_rect.stretch_mode = TextureRect.STRETCH_SCALE
	_map_texture_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_map_texture_rect.texture_filter = CanvasItem.TEXTURE_FILTER_NEAREST
	_map_texture_rect.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_full(_map_texture_rect)
	overlay.add_child(_map_texture_rect)

	var frame := Panel.new()
	frame.mouse_filter = Control.MOUSE_FILTER_IGNORE
	var frame_style := StyleBoxFlat.new()
	frame_style.bg_color = Color(0.0, 0.0, 0.0, 0.0)
	frame_style.border_width_left = 2
	frame_style.border_width_top = 2
	frame_style.border_width_right = 2
	frame_style.border_width_bottom = 2
	frame_style.border_color = Color(1.0, 1.0, 1.0, 0.18)
	frame_style.set_corner_radius_all(4)
	frame.add_theme_stylebox_override("panel", frame_style)
	frame.z_index = 4
	_full(frame)
	overlay.add_child(frame)

	_build_map_labels()

	_map_player = _map_icon("●", 20, DOT_COLOR)
	overlay.add_child(_map_player)
	_map_marker = _map_icon("◆", 20, ACCENT)
	overlay.add_child(_map_marker)

	if Data.places.has("manor"):
		_city_plan = preload("res://scripts/ui/city_plan.gd").new()
		_city_plan.z_index = 6
		_full(_city_plan)
		_city_plan.hide()
		overlay.add_child(_city_plan)
	return overlay


func _build_map_labels() -> void:
	if _map_labels_built:
		return
	_map_labels_built = true
	for key in Data.places:
		var place = Data.places[key]
		if typeof(place) != TYPE_DICTIONARY:
			continue
		var at = place.get("at", [])
		if typeof(at) != TYPE_ARRAY or at.size() < 2:
			continue
		var p := _map_point(float(at[0]), float(at[1]))
		var offset = place.get("label", [4,-8])
		if offset == null:
			continue
		var dot := _map_icon("•", 15, ACCENT)
		dot.position = p - Vector2(4,10)
		_map_overlay.add_child(dot)
		var label := _label(str(place.get("name", key)), 12, Color("#f7f1e3"))
		label.add_theme_color_override("font_outline_color", Color(0.0, 0.0, 0.0, 0.9))
		label.add_theme_constant_override("outline_size", 3)
		label.position = p + Vector2(offset[0], offset[1])
		label.mouse_filter = Control.MOUSE_FILTER_IGNORE
		label.z_index = 2
		_map_overlay.add_child(label)


func _map_icon(glyph: String, size: int, color: Color) -> Label:
	var icon := _label(glyph, size, color)
	icon.add_theme_color_override("font_outline_color", Color(0.0, 0.0, 0.0, 0.9))
	icon.add_theme_constant_override("outline_size", 4)
	icon.mouse_filter = Control.MOUSE_FILTER_IGNORE
	icon.z_index = 3
	return icon


func open_journal(from_pause := false, map_only := false) -> void:
	if not _playing:
		return
	if Game.open_mode():
		var book := get_tree().get_first_node_in_group("open_book")
		if book and not map_only:
			_hide_screens()
			_pause_game()
			book.open(self)
			return
		for extra in [_system_button, _story_button, _journal_people_button, _rp_status_title, _rp_status, _rp_status_sep, _journal_done, _journal_quests]:
			extra.visible = false
	_journal_return = "pause" if from_pause else "play"
	_hide_screens()
	_journal.visible = true
	_pause_game()
	_refresh_journal()
	_focus(_journal_first)


func _on_journal_from_pause() -> void:
	open_journal(true)


## The open world's book hands the screen back here when it closes.
func book_closed() -> void:
	_hide_all()
	_resume()


func close_journal() -> void:
	if _journal_return == "pause" and _playing:
		_hide_screens()
		_pause.visible = true
		_focus(_pause_first)
		return
	_hide_all()
	_resume()


func _refresh_journal() -> void:
	var quest: Dictionary = {}
	if Game.story != null and is_instance_valid(Game.story) and Game.story.has_method("current"):
		var value = Game.story.call("current")
		if typeof(value) == TYPE_DICTIONARY:
			quest = value

	var quest_index := int(Game.state.get("quest_index", 0))
	var chapter_index := int(quest.get("chapter", 0))
	if quest.is_empty() and not Data.quests.is_empty():
		var last := clampi(quest_index, 0, Data.quests.size() - 1)
		var last_quest = Data.quests[last]
		if typeof(last_quest) == TYPE_DICTIONARY:
			chapter_index = int(last_quest.get("chapter", 0))

	if chapter_index >= 0 and chapter_index < Data.chapters.size():
		var chapter: Dictionary = Data.chapters[chapter_index]
		var subtitle := str(chapter.get("subtitle", ""))
		var title := str(chapter.get("title", ""))
		if subtitle == "":
			_journal_chapter.text = title
		else:
			_journal_chapter.text = subtitle + " — " + title
	else:
		_journal_chapter.text = ""

	if quest.is_empty():
		_journal_quest.text = "The story is complete."
		_journal_objective.text = "Every quest in this chapter has been finished."
	else:
		_journal_quest.text = str(quest.get("title", "Quest"))
		_journal_objective.text = str(quest.get("objective", ""))
		if quest.type == "project":
			var step: Array = Game.story.project_step()
			_journal_objective.text += "\n" + Inputs.prompt(step[0],step[1])

	_rp_status.text = "%d RP   •   %s" % [Powers.stats().rp,Powers.core_title()]
	if _powers_panel.visible:
		_refresh_system()

	_clear(_journal_quests)
	var completed := 0
	for entry in Data.quests:
		if typeof(entry) != TYPE_DICTIONARY:
			continue
		var q: Dictionary = entry
		if int(q.get("chapter", -1)) != chapter_index:
			continue
		if int(q.get("index", 0)) >= quest_index:
			continue
		var row := _label("✓  " + str(q.get("title", "Quest")), 18, TEXT)
		row.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		_journal_quests.add_child(row)
		completed += 1
	if completed == 0:
		_journal_quests.add_child(_label("No quests completed yet.", 18, SUBTLE))
	_ledger_rows()

	if _journal_people.visible: _refresh_people()
	_update_map()


## Lloyd's ledger in the novel: who wants him, what for, where, what it pays and what's next.
func _ledger_rows() -> void:
	var ledger := get_tree().get_first_node_in_group("novel_ledger")
	if ledger == null:
		return
	var rows: Array = ledger.call("rows")
	var done: int = ledger.call("done_count")
	_journal_done.text = "Completed quests"
	_journal_done.add_theme_color_override("font_color", ACCENT)
	if rows.is_empty() and done == 0:
		return
	# Open jobs go first, where the page opens; the chapter's finished quests follow.
	var added: Array[Control] = []
	_journal_done.text = "Lloyd’s ledger"
	_journal_done.add_theme_color_override("font_color", Color("#7fe0d0"))
	if rows.is_empty():
		added.append(_label("Nobody is waiting on you. %d job%s done." % [done, "" if done == 1 else "s"], 16, SUBTLE))
	for r in rows:
		var title := _label("%s  ·  %s, %s" % [r.title, r.who, r.where], 17, TEXT)
		title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		added.append(title)
		var body := _label("%s\nPays: %s\n%s" % [r.need, r.pays, r.next], 15, SUBTLE)
		body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		added.append(body)
		if r.status == "taken":
			var book := ledger as NovelLedger
			if book.job(r.id).get("floor",false):
				added.append(_menu_button("Cycle fee · +5 / gift +10 / high −5",_manage_job.bind(r.id,"terms")))
				var hire := _menu_button("Hire crew · %d silver · +3 trust" % book.wage(),_manage_job.bind(r.id,"hire"))
				var estate: Dictionary = Sim.world.flags.estate
				hire.disabled = estate.trust < 0 or Game.Estate.spendable(estate) < book.wage()
				if hire.disabled: hire.text = "Needs trust ≥ 0 and %d silver" % book.wage()
				added.append(hire)
			added.append(_menu_button("Break promise · −10 trust",_manage_job.bind(r.id,"abandon")))
	if done > 0 and not rows.is_empty():
		added.append(_label("%d job%s done." % [done, "" if done == 1 else "s"], 15, SUBTLE))
	var then := _label("Completed quests", 18, ACCENT)
	added.append(then)
	for item in added:
		if item is Button: item.add_theme_font_size_override("font_size",15)
	for k in added.size():
		_journal_quests.add_child(added[k])
		_journal_quests.move_child(added[k], k)


func _show_city() -> void:
	if not _city_plan: return
	_story_panel.hide()
	_story_button.text = "Story"
	_powers_panel.hide()
	_journal_people.hide()
	_journal_map.show()
	_journal_people_button.text = "Estate"
	_system_button.text = "System"
	_city_plan.visible = not _city_plan.visible
	_city_button.text = "World" if _city_plan.visible else "City"
	_city_plan.queue_redraw()

func _toggle_system() -> void:
	if _city_plan and _city_plan.visible: _show_city()
	_story_panel.hide()
	_story_button.text = "Story"
	_journal_people.hide()
	_journal_people_button.text = "Estate"
	_powers_panel.visible = not _powers_panel.visible
	_system_button.text = "Map" if _powers_panel.visible else "System"
	_journal_map.visible = not _powers_panel.visible
	if _powers_panel.visible:
		_refresh_system()

func _upgrade(key: String) -> void:
	if Powers.upgrade(key):
		Game.save()
		_refresh_journal()

func _switch_companion() -> void:
	var p := Powers.stats()
	p.companion = "Bangul" if p.companion == "Ppodong" else "Ppodong"
	Game.save()
	_refresh_system()

func _refresh_system() -> void:
	_clear(_powers_panel)
	var p := Powers.stats()
	_powers_panel.add_child(_label("Lloyd Frontera   •   %d RP free   /   %d reserved" % [Powers.available(),int(p.rp)-Powers.available()],20,ACCENT))
	_powers_panel.add_child(_label("Javier %+d     Baron %+d     Baroness %+d" % [p.approval.Javier,p.approval.Baron,p.approval.Baroness],16,SUBTLE))
	for key in Powers.TRACKS:
		var track: Array = Powers.TRACKS[key]
		var level := Powers.rank(key)
		var top := Powers.max_rank(key)
		var status := "Locked" if level==0 else "Mastered" if level>=top else "Upgrade • %d RP" % track[2]
		var button := _menu_button("%s   %d/%d     %s" % [track[0],level,top,status],_upgrade.bind(key))
		button.custom_minimum_size = Vector2(0,34)
		button.add_theme_font_size_override("font_size",17)
		button.disabled = level==0 or level>=top or (int(p.rp) if key=="core" else Powers.available())<track[2]
		_powers_panel.add_child(button)
		_powers_panel.add_child(_label(track[3],14,SUBTLE))
	if p.snake:
		_powers_panel.add_child(_menu_button("Summon • %s   ⇄   Switch" % p.companion,_switch_companion))
	if Powers.rank("core")==11:
		_powers_panel.add_child(_label("1  Energizer (10 min)      2  Latent Power Surge (20 s)",16,ACCENT))
	if p.saving:
		_powers_panel.add_child(_label("Power Saving Mode active",16,SUBTLE))

## Journal "Story" page: the plot so far in plain words, who's who, how to
## play, and where the original story goes next.
func _on_story_toggle() -> void:
	if _city_plan and _city_plan.visible: _show_city()
	_powers_panel.hide()
	_journal_people.hide()
	_system_button.text = "System"
	_journal_people_button.text = "Estate"
	var show := not _story_panel.visible
	_story_panel.visible = show
	_journal_map.visible = not show
	_story_button.text = "Map" if show else "Story"
	if show:
		_refresh_story()
		_story_panel.scroll_vertical = 0


func _chapter_file(n: int) -> String:
	var file := "%03d.txt" % n
	if OS.has_feature("editor"):
		return ProjectSettings.globalize_path("res://").path_join("../source-library/the-greatest-estate-developer/").path_join(file).simplify_path()
	return "user://novel/" + file


func _read_chapter(meta: Variant) -> void:
	if Game.mode != "novel": return
	if str(meta).begins_with("replay-"):
		var i := int(str(meta).trim_prefix("replay-"))
		if i < 0 or i >= mini(Data.quests.size(),int(Game.state.quest_index)): return
		var quest: Dictionary = Data.quests[i]
		close_pause()
		Events.subtitles_requested.emit(Data.resolve_lines(quest.intro + quest.outro))
		return
	var speech := str(meta).begins_with("speech-")
	var n := int(str(meta).trim_prefix("speech-"))
	if n < 1 or n > Data.quests.size():
		_refresh_story()
		_story_panel.scroll_vertical = 0
		return
	var page := _chapter_file(n)
	if not FileAccess.file_exists(page): return
	_story_text.clear()
	_story_text.append_text("[url=0]‹ Story index[/url]     ")
	var prefix := "speech-" if speech else ""
	if n > 1: _story_text.append_text("[url=%s%d]Previous[/url]     " % [prefix,n-1])
	if n < Data.quests.size(): _story_text.append_text("[url=%s%d]Next[/url]" % [prefix,n+1])
	_story_text.append_text("     [url=%s%d]%s[/url]\n\n" % ["" if speech else "speech-",n,"Full text" if speech else "Highlight dialogue"])
	var body := FileAccess.get_file_as_string(page)
	if speech:
		for paragraph in body.split("\n",false):
			var spoken := paragraph.strip_edges().begins_with("“")
			_story_text.push_color(ACCENT if spoken else Color("#b7bfcc"))
			_story_text.add_text(paragraph+"\n\n")
			_story_text.pop()
	else:
		_story_text.add_text(body)
	_story_text.append_text("\n[url=0]Story index[/url]")
	_story_panel.scroll_vertical = 0


func story_text() -> String:
	var gold := ACCENT.to_html(false)
	var t := "[b][color=#%s]The story so far[/color][/b]\n" % gold
	var index := int(Game.state.get("quest_index", 0))
	if Game.mode == "novel" and FileAccess.file_exists(_chapter_file(1)):
		var current_number := clampi(index+1,1,Data.quests.size())
		t += "[url=speech-%d]Read chapter %d with dialogue highlighted[/url]\n\n" % [current_number,current_number]
		t += "Full chapters • Web Novel Translations\n"
		for n in range(1,57):
			t += "[url=%d]%02d[/url]  " % [n,n]
			if n%8 == 0: t += "\n"
		t += "\n"
	var any := false
	for q in Data.quests:
		if int(q.get("index", 0)) >= index: break
		if q.has("recap"):
			t += "[b]%s.[/b] %s\n\n" % [str(q.title), str(q.recap)]
			if Game.mode == "novel":
				t += "[url=replay-%d]Replay chapter %d scene[/url]\n\n" % [q.index,q.cue]
			any = true
	if not any:
		t += "Suho Kim, a civil engineer buried in debt, has just woken up as Lloyd Frontera, the most hated young noble in a fantasy novel. The book ends with his family ruined. He intends to change the ending, and get rich doing it.\n\n"
	var cur: Dictionary = Game.story.current() if Game.story else {}
	if not cur.is_empty():
		t += "[b][color=#%s]Right now[/color][/b]\n%s: %s\n\n" % [gold, str(cur.title), str(cur.objective)]
	t += "[b][color=#%s]Who’s who[/color][/b]\n" % gold
	for c in Data.raw.get("cast", []):
		t += "[b]%s[/b] — %s\n" % [c[0], c[1]]
	t += "\n[b][color=#%s]How to play[/color][/b]\n" % gold
	t += "• Follow the gold marker on the compass and the gold brackets on the ground.\n"
	t += "• The top-left panel always shows the current step; the key to press appears in the middle of the screen when you are close enough.\n"
	t += "• [%s] shovel  •  [%s] job step  •  [%s] survey  •  [%s] summon  •  [%s] talk  •  [%s] skip chatter  •  [%s] first/third person\n" % [Inputs.label("attack"), Inputs.label("stake"), Inputs.label("skill"), Inputs.label("burst"), Inputs.label("interact"), Inputs.label("next_banter"), "H"]
	t += "• Estate Builder (after the first heated floor): [%s] to switch to blocks, [%s] break, [%s] place, mouse wheel or 3–0 to choose. Swing the shovel at bare ground to dig clay and stone. Timber, stone, clay, straw and glass arrive every morning at 7.\n" % [Inputs.label("build_mode"), Inputs.label("attack"), Inputs.label("lock_on")]
	if Game.mode == "novel": return t
	t += "\n[b][color=#%s]Where the story goes next[/color][/b]\n" % gold
	for n in Data.raw.get("next", []):
		t += "• %s\n" % n
	return t


func _refresh_story() -> void:
	_story_text.text = story_text()


func _on_people_toggle() -> void:
	if _city_plan and _city_plan.visible: _show_city()
	_story_panel.hide()
	_story_button.text = "Story"
	_powers_panel.hide()
	_system_button.text = "System"
	var show := not _journal_people.visible
	_journal_people.visible = show
	_journal_map.visible = not show
	_journal_people_button.text = "Map" if show else "Estate"
	if show:
		_refresh_people()


func _manage_job(id: String, action: String) -> void:
	NovelLedger.instance().manage(id,action)
	_refresh_journal()

func _refresh_people() -> void:
	for c in _journal_people_list.get_children():
		_journal_people_list.remove_child(c)
		c.queue_free()
	var e: Dictionary = Sim.world.flags.estate
	var list := _journal_people_list
	list.add_child(_label("Frontera   /   Day %d" % (Sim.world.clock.day()+1),21,ACCENT))
	list.add_child(_label("Treasury   %d silver      Debt   %d" % [e.cash,e.debt],17,ACCENT))
	list.add_child(_label("Receipts %d   •   Materials %d   •   Wages %d" % [e.sales,e.expenses,e.wages],15,SUBTLE))
	list.add_child(_label("Recovered %d   •   Repaid %d   •   Orders %d" % [e.get("recovered",0),e.paid,e.orders],15,SUBTLE))
	list.add_child(_label("%s   •   %d soldiers   •   %d paid hands" % [e.shift,e.soldiers,e.workers],16,ACCENT))
	list.add_child(_label("Floors installed %d   •   Coal loads sold %d" % [e.floors,e.coal],15,SUBTLE))
	if Game.mode == "novel":
		var district: Dictionary = e.district
		list.add_child(_label(["Under seizure","A warm room","A growing market","Debt free"][Neighbourhood.milestone(e)],19,ACCENT))
		list.add_child(_label("Town trust %+d   ·   Better rates for crews at +15" % e.trust,16,ACCENT))
		if e.has("sale"):
			list.add_child(_label(EstateLife.summary(e),14,SUBTLE))
			if e.get("advance",0): list.add_child(_label("%d silver prepaid against final bills" % e.advance,14,SUBTLE))
		if district.fault != "":
			list.add_child(_label("Repairs needed · "+("Tavern hearth" if district.fault == "ondol" else "Road ditch"),16,ACCENT))
		for id in Neighbourhood.DISCOVERIES:
			var clue: String = {"clay":"Sealing clay · behind the tavern","plans":"Mason’s notes · guild woodpile","cart":"Delivery cart · model room lane"}[id]
			list.add_child(_label(("✓ " if district.found.has(id) else "◆ ")+clue,15,SUBTLE))
		if district.training != "": list.add_child(_label("Crew technique · "+district.training,15,ACCENT))
		if district.bonus: list.add_child(_label("Families you helped · +%d floors per shift" % district.bonus,15,ACCENT))
		for k in e.works:
			list.add_child(_label("%s   ·   %s" % [EstateLife.WORKS[k].capitalize(),e.works[k].get("score","In progress")],15,SUBTLE))
	if e.active != "": list.add_child(_label(e.delivery+" on site",15,SUBTLE))
	if e.workers:
		list.add_child(_menu_button("Builders %d   /   Miners %d   •   Reassign 3" % [e.builders,e.workers-e.builders],_reassign))
		list.add_child(_label("Miners lay floors until the mine reopens." if not e.done.has("friends" if Game.mode == "novel" else "return") else "Three builders per floor. Miners sell coal.",14,SUBTLE))
	var amount := mini(100,mini(Game.Estate.spendable(e),int(e.debt)))
	var button := _menu_button("Repay %d silver" % amount if amount else ("Debt paid" if e.debt==0 else "Silver reserved for construction"),_repay)
	button.disabled = amount == 0
	list.add_child(button)
	for k in Game.Estate.COST:
		if e.done.has(k): list.add_child(_label("✓  "+str(Data.quests[Data.quest_index(k)].title),15,ACCENT))

	if Game.mode == "novel":
		var homes: Array = e.district.homes
		if not homes.is_empty():
			list.add_child(_label("Local rooms · %d signed" % homes.size(),17,ACCENT))
			for i in range(maxi(0,int(e.floors)-3),mini(homes.size(),int(e.floors)+3)):
				var home: Dictionary = homes[i]
				list.add_child(_label("Nº %d / %d   %s   ·   %s   ·   %s" % [home.address,home.room,home.family,home.type,"Warm" if home.warm else "Waiting"],15,SUBTLE))
		for entry in e.history.values():
			var row := _label("%+d   %s" % [entry.change,entry.line],15,SUBTLE)
			row.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
			list.add_child(row)

func _reassign() -> void:
	var e: Dictionary = Sim.world.flags.estate
	e.builders = 3 if e.builders >= e.workers else e.builders+3
	_refresh_people()

func _repay() -> void:
	Game.Estate.repay(Sim.world.flags.estate)
	Game.save()
	_refresh_people()

func _update_map() -> void:
	if _city_plan: _city_plan.queue_redraw()
	_ensure_map_texture()

	var player_ok := false
	if Game.player != null and is_instance_valid(Game.player):
		var pos: Vector3 = Game.player.global_position
		_map_player.position = _map_point(pos.x, pos.z) - Vector2(9.0, 12.0)
		player_ok = true
	_map_player.visible = player_ok

	var marker_ok := false
	if Game.story != null and is_instance_valid(Game.story) and Game.story.has_method("marker"):
		var marker = Game.story.call("marker")
		if typeof(marker) == TYPE_VECTOR3:
			var m: Vector3 = marker
			if absf(m.x) < 1.0e20 and absf(m.z) < 1.0e20:
				_map_marker.position = _map_point(m.x, m.z) - Vector2(8.0, 12.0)
				marker_ok = true
	_map_marker.visible = marker_ok


func _ensure_map_texture() -> void:
	if _map_texture != null:
		return

	var biome := FileAccess.get_file_as_bytes(Data.world_dir() + "biome.bin")
	var heights := FileAccess.get_file_as_bytes(Data.world_dir() + "height.bin").to_float32_array()
	var colors := PackedColorArray([
		Color("#3d8fb8"),  # 0 water
		Color("#d8c58f"),  # 1 sand
		Color("#6f8f45"),  # 2 grass
		Color("#4f6e35"),  # 3 forest
		Color("#8a8580"),  # 4 rock
		Color("#eef2f5"),  # 5 snow
		Color("#aa8255"),  # work yards
		Color("#f0c77e"),  # roads
	])

	var img := Image.create(MAP_SAMPLES, MAP_SAMPLES, false, Image.FORMAT_RGBA8)
	for j in MAP_SAMPLES:
		for i in MAP_SAMPLES:
			var idx := j * MAP_SAMPLES + i
			var b := 2
			if idx < biome.size():
				b = biome[idx]

			var col: Color = colors[clampi(b, 0, colors.size() - 1)]
			var shade := 1.0
			if idx < heights.size():
				var left := heights[j * MAP_SAMPLES + maxi(i - 1, 0)]
				var right := heights[j * MAP_SAMPLES + mini(i + 1, MAP_SAMPLES - 1)]
				var up := heights[maxi(j - 1, 0) * MAP_SAMPLES + i]
				var down := heights[mini(j + 1, MAP_SAMPLES - 1) * MAP_SAMPLES + i]
				# Light from the north-west, in world units per sample.
				shade = clampf(1.0 - ((right - left) + (down - up)) * 0.045, 0.68, 1.24)
			col = Color(col.r * shade, col.g * shade, col.b * shade, 1.0)
			img.set_pixel(i, j, col)

	if is_instance_valid(Game.world):
		for b in Game.world.meta.get("buildings",[]):
			var span := Vector2(b[3],b[4])*.5
			if b.size()>5 and int(b[5])%2: span = Vector2(span.y,span.x)
			img.fill_rect(Rect2i((Vector2(b[1],b[2])+Vector2.ONE*600-span)*.5,span),Color("#613f34"))
	_map_texture = ImageTexture.create_from_image(img)
	_map_texture_rect.texture = _map_texture


func _map_point(x: float, z: float) -> Vector2:
	var u := clampf((x + MAP_HALF) / (MAP_HALF * 2.0), 0.0, 1.0)
	var v := clampf((z + MAP_HALF) / (MAP_HALF * 2.0), 0.0, 1.0)
	return Vector2(u * MAP_SIZE, v * MAP_SIZE)


# --- settings ---------------------------------------------------------------

func _build_settings() -> void:
	_settings_panel = _screen("Settings")
	_background(_settings_panel, 0.8)
	var box := _centered_panel(_settings_panel, 660.0)

	box.add_child(_title_label("Settings", 40))

	var scroll := ScrollContainer.new()
	scroll.custom_minimum_size.y = 470.0
	Lens.keep_within(scroll, 600.0, 54.0)
	scroll.size_flags_vertical = Control.SIZE_EXPAND_FILL
	scroll.horizontal_scroll_mode = ScrollContainer.SCROLL_MODE_DISABLED
	box.add_child(scroll)

	var rows := VBoxContainer.new()
	rows.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	rows.add_theme_constant_override("separation", 10)
	scroll.add_child(rows)

	var s := _settings()

	_section(rows, "Audio")
	_volume_row(rows, "Master", "Master", float(s.get("vol_Master", 1.0)))
	_volume_row(rows, "Music", "Music", float(s.get("vol_Music", 0.35)))
	_volume_row(rows, "SFX", "SFX", float(s.get("vol_SFX", 0.85)))
	_volume_row(rows, "Voice", "Voice", float(s.get("vol_Voice", 1.0)))

	rows.add_child(HSeparator.new())
	_section(rows, "Controls")
	rows.add_child(_label("Shift  Sprint     Ctrl  Sneak     Alt  Footwork     H  Camera",16,SUBTLE))
	rows.add_child(_label("E  Survey     Q  Summon     U  Field status     Y  Next line",16,SUBTLE))
	_mouse_slider = _slider_row(rows, "mouse_sensitivity", "Mouse sensitivity",
		0.001, 0.006, 0.0001, float(s.get("mouse_sensitivity", 0.0025)))
	_slider_row(rows, "stick_sensitivity", "Stick sensitivity",
		1.0, 5.0, 0.1, float(s.get("stick_sensitivity", 2.6)))
	_toggle_row(rows, "Invert Y", bool(s.get("invert_y", false)), _on_invert_y)


	rows.add_child(HSeparator.new())
	_section(rows, "Display")
	_toggle_row(rows, "Fullscreen", bool(s.get("fullscreen", false)), _on_fullscreen)
	_toggle_row(rows, "Shadows", bool(s.get("shadows", true)), _on_shadows)
	_toggle_row(rows, "Camera shake", bool(s.get("shake", true)), _on_shake)
	_slider_row(rows, "view_width", "Field of view",
		70.0, 110.0, 1.0, float(s.get("view_width", 90.0)))
	_draw_distance_row(rows, float(s.get("draw_distance", 700.0)))

	rows.add_child(HSeparator.new())
	_section(rows, "Interface")
	_slider_row(rows, "text_speed", "Text speed",
		30.0, 90.0, 1.0, float(s.get("text_speed", 45.0)))

	box.add_child(_menu_button("Back", _on_back))
	_settings_first = _mouse_slider


func _section(parent: Control, text: String) -> void:
	var row := _label(text, 18, ACCENT)
	parent.add_child(row)


func _slider_row(parent: Control, key: String, text: String, min_value: float,
		max_value: float, step: float, value: float) -> HSlider:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	parent.add_child(row)

	var name_label := _label(text, 18)
	name_label.custom_minimum_size = Vector2(200.0, 0.0)
	name_label.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(name_label)

	var slider := HSlider.new()
	slider.min_value = min_value
	slider.max_value = max_value
	slider.step = step
	slider.value = value
	slider.custom_minimum_size = Vector2(220.0, 24.0)
	slider.size_flags_horizontal = Control.SIZE_EXPAND_FILL
	slider.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	slider.focus_mode = Control.FOCUS_ALL
	slider.value_changed.connect(_on_slider_changed.bind(key))
	row.add_child(slider)
	_sliders[key] = slider

	var value_label := _label("", 18, SUBTLE)
	value_label.custom_minimum_size = Vector2(70.0, 0.0)
	value_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_RIGHT
	value_label.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(value_label)
	_slider_labels[key] = value_label
	_update_slider_label(key, value)

	return slider


func _volume_row(parent: Control, bus: String, text: String, value: float) -> void:
	_slider_row(parent, "vol_" + bus, text, 0.0, 1.0, 0.01, value)


func _toggle_row(parent: Control, text: String, value: bool, action: Callable) -> CheckButton:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	parent.add_child(row)

	var name_label := _label(text, 18)
	name_label.custom_minimum_size = Vector2(200.0, 0.0)
	name_label.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(name_label)

	var toggle := CheckButton.new()
	toggle.button_pressed = value
	toggle.focus_mode = Control.FOCUS_ALL
	toggle.add_theme_font_size_override("font_size", 18)
	toggle.toggled.connect(action)
	row.add_child(toggle)
	return toggle


func _draw_distance_row(parent: Control, value: float) -> void:
	var row := HBoxContainer.new()
	row.add_theme_constant_override("separation", 12)
	parent.add_child(row)

	var name_label := _label("Draw distance", 18)
	name_label.custom_minimum_size = Vector2(200.0, 0.0)
	name_label.size_flags_vertical = Control.SIZE_SHRINK_CENTER
	row.add_child(name_label)

	_draw_option = OptionButton.new()
	_draw_option.add_item("Near (350)")
	_draw_option.add_item("Far (700)")
	_draw_option.selected = 1 if value >= 525.0 else 0
	_draw_option.custom_minimum_size = Vector2(220.0, 40.0)
	_draw_option.focus_mode = Control.FOCUS_ALL
	_draw_option.add_theme_font_size_override("font_size", 18)
	_draw_option.item_selected.connect(_on_draw_distance)
	row.add_child(_draw_option)


func _on_settings_from_title() -> void:
	_settings_return = "title"
	_hide_screens()
	_settings_panel.visible = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_focus(_settings_first)


func _on_settings_from_pause() -> void:
	_settings_return = "pause"
	_hide_screens()
	_settings_panel.visible = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_focus(_settings_first)


func _close_settings() -> void:
	if _settings_return == "pause" and _playing:
		_hide_screens()
		_pause.visible = true
		_focus(_pause_first)
	else:
		_hide_screens()
		_title.visible = true
		_focus(_title_first)


func _on_slider_changed(value: float, key: String) -> void:
	_update_slider_label(key, value)
	if _syncing:
		return

	var s := _settings()
	s[key] = value

	match key:
		"vol_Master", "vol_Music", "vol_SFX", "vol_Voice":
			Audio.set_volume(key.substr(4), value)
		"mouse_sensitivity":
			Inputs.mouse_sensitivity = clampf(value, 0.001, 0.006)
		"stick_sensitivity":
			Inputs.stick_sensitivity = clampf(value, 1.0, 5.0)
		"view_width":
			Lens.set_width(value)
		"text_speed":
			pass
	Game.save()


func _update_slider_label(key: String, value: float) -> void:
	if not _slider_labels.has(key):
		return
	var label: Label = _slider_labels[key]
	match key:
		"vol_Master", "vol_Music", "vol_SFX", "vol_Voice":
			label.text = "%d%%" % roundi(value * 100.0)
		"mouse_sensitivity":
			label.text = "%.4f" % value
		"stick_sensitivity":
			label.text = "%.1f" % value
		"view_width":
			label.text = "%d°" % roundi(value)
		"text_speed":
			label.text = "%d" % roundi(value)
		_:
			label.text = str(value)


func _on_invert_y(on: bool) -> void:
	if _syncing:
		return
	var s := _settings()
	s["invert_y"] = on
	Inputs.invert_y = on
	Game.save()


func _on_shake(on: bool) -> void:
	if _syncing:
		return
	var s := _settings()
	s["shake"] = on
	Game.save()


func _on_fullscreen(on: bool) -> void:
	if _syncing:
		return
	var s := _settings()
	s["fullscreen"] = on
	_apply_fullscreen(on)
	Game.save()


func _on_shadows(on: bool) -> void:
	if _syncing:
		return
	var s := _settings()
	s["shadows"] = on
	_apply_shadows(on)
	Game.save()


func _on_draw_distance(index: int) -> void:
	if _syncing:
		return
	var distance := 350.0 if index == 0 else 700.0
	var s := _settings()
	s["draw_distance"] = distance
	_apply_draw_distance(distance)
	Game.save()


## Applies the saved values to controls and the live systems. Main calls this
## once at startup; every settings change also applies immediately.
func apply_settings() -> void:
	var s := _settings()
	for key in DEFAULT_SETTINGS:
		if not s.has(key):
			s[key] = DEFAULT_SETTINGS[key]

	Audio.set_volume("Master", float(s.get("vol_Master", 1.0)))
	Audio.set_volume("Music", float(s.get("vol_Music", 0.35)))
	Audio.set_volume("SFX", float(s.get("vol_SFX", 0.85)))
	Audio.set_volume("Voice", float(s.get("vol_Voice", 1.0)))

	Inputs.mouse_sensitivity = clampf(float(s.get("mouse_sensitivity", 0.0025)), 0.001, 0.006)
	Inputs.stick_sensitivity = clampf(float(s.get("stick_sensitivity", 2.6)), 1.0, 5.0)
	Inputs.invert_y = bool(s.get("invert_y", false))
	Lens.set_width(float(s.get("view_width", 90.0)))

	_apply_fullscreen(bool(s.get("fullscreen", false)))
	_apply_shadows(bool(s.get("shadows", true)))
	_apply_draw_distance(float(s.get("draw_distance", 700.0)))

	if _built:
		_sync_settings_controls(s)


func _sync_settings_controls(s: Dictionary) -> void:
	_syncing = true
	_set_slider_value("vol_Master", float(s.get("vol_Master", 1.0)))
	_set_slider_value("vol_Music", float(s.get("vol_Music", 0.35)))
	_set_slider_value("vol_SFX", float(s.get("vol_SFX", 0.85)))
	_set_slider_value("vol_Voice", float(s.get("vol_Voice", 1.0)))
	_set_slider_value("mouse_sensitivity", float(s.get("mouse_sensitivity", 0.0025)))
	_set_slider_value("stick_sensitivity", float(s.get("stick_sensitivity", 2.6)))
	_set_slider_value("view_width", float(s.get("view_width", 90.0)))
	_set_slider_value("text_speed", float(s.get("text_speed", 45.0)))
	if _draw_option != null:
		_draw_option.selected = 1 if float(s.get("draw_distance", 700.0)) >= 525.0 else 0
	_syncing = false


func _set_slider_value(key: String, value: float) -> void:
	if not _sliders.has(key):
		return
	var slider: HSlider = _sliders[key]
	slider.value = value
	_update_slider_label(key, value)


func _apply_fullscreen(on: bool) -> void:
	var mode := DisplayServer.window_get_mode()
	if on:
		if mode != DisplayServer.WINDOW_MODE_FULLSCREEN \
				and mode != DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_FULLSCREEN)
	else:
		if mode == DisplayServer.WINDOW_MODE_FULLSCREEN \
				or mode == DisplayServer.WINDOW_MODE_EXCLUSIVE_FULLSCREEN:
			DisplayServer.window_set_mode(DisplayServer.WINDOW_MODE_WINDOWED)


func _apply_shadows(on: bool) -> void:
	if Game.world == null or not is_instance_valid(Game.world):
		return
	var lights = Game.world.find_children("*", "DirectionalLight3D", true, false)
	for node in lights:
		var light := node as DirectionalLight3D
		if light != null:
			light.shadow_enabled = on


func _apply_draw_distance(distance: float) -> void:
	if Game.world == null or not is_instance_valid(Game.world):
		return
	Game.world.set_draw_distance(distance)
	var grass := Game.world.get_node_or_null("Grass") as Grass
	if grass != null:
		var count: int = Grass.count_for(distance)
		if grass.multimesh == null or grass.multimesh.instance_count != count:
			grass.set_blade_count(count)


func _settings() -> Dictionary:
	var data = Game.state.get("settings", {})
	if typeof(data) != TYPE_DICTIONARY:
		data = {}
		Game.state["settings"] = data
	return data


# --- credits ----------------------------------------------------------------

func _build_credits() -> void:
	_credits = _screen("Credits")
	_background(_credits, 0.66)
	var box := _centered_panel(_credits, 520.0)

	box.add_child(_title_label("Credits", 40))
	_spacer(box, 6.0)

	var lines := [
		"The Greatest Estate Developer • Fan adaptation",
		"Nature models: Quaternius (CC0)",
		"Characters: Quaternius (CC0)",
		"Made with Godot Engine",
	]
	for text in lines:
		var label := _label(text, 20)
		label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
		label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
		box.add_child(label)

	_spacer(box, 10.0)
	_credits_first = _menu_button("Back", _on_back)
	box.add_child(_credits_first)


func _on_credits() -> void:
	_hide_screens()
	_credits.visible = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_focus(_credits_first)


# --- confirm ----------------------------------------------------------------

func _build_confirm() -> void:
	_confirm = _screen("Confirm")
	_background(_confirm, 0.55)
	var box := _centered_panel(_confirm, 440.0)

	box.add_child(_title_label("Start Over?", 34))

	var body := _label("Start over? Your save will be replaced.", 20)
	body.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	body.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(body)

	_spacer(box, 6.0)

	var buttons := HBoxContainer.new()
	buttons.alignment = BoxContainer.ALIGNMENT_END
	buttons.add_theme_constant_override("separation", 10)
	box.add_child(buttons)

	var yes := _menu_button("Start Over", _on_confirm_yes)
	yes.custom_minimum_size = Vector2(160.0, 46.0)
	buttons.add_child(yes)

	_confirm_no = _menu_button("Cancel", _on_confirm_no)
	_confirm_no.custom_minimum_size = Vector2(130.0, 46.0)
	buttons.add_child(_confirm_no)


func _show_confirm() -> void:
	_confirm.visible = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE
	_focus(_confirm_no)


func _cancel_confirm() -> void:
	_confirm.visible = false
	_focus(_title_new_button)


func _on_confirm_yes() -> void:
	_confirm.visible = false
	Game.mode = _confirm_mode
	_earlier_open = false
	_start(true)


func _on_confirm_no() -> void:
	_cancel_confirm()


# --- navigation -------------------------------------------------------------

func _input(event: InputEvent) -> void:
	if get_tree().paused:
		var board := get_tree().get_first_node_in_group("site_board") as SiteBoard
		if board and board.visible: return
	var sub := get_tree().get_first_node_in_group("subtitles") as Subtitles
	if sub and sub.in_cutscene():
		if event.is_action_pressed("menu") or event.is_action_pressed("ui_cancel"):
			sub.skip_scene()
		get_viewport().set_input_as_handled()
		return
	if event.is_action_pressed("menu"):
		_on_menu()
		get_viewport().set_input_as_handled()
		return

	if event.is_action_pressed("journal"):
		if _on_journal_action():
			get_viewport().set_input_as_handled()
			return

	if event.is_action_pressed("ui_cancel"):
		if _on_back():
			get_viewport().set_input_as_handled()
		return

	# Gamepad B / Circle also walks back, even if ui_cancel is unbound there.
	if event is InputEventJoypadButton:
		var button := event as InputEventJoypadButton
		if button.pressed and button.button_index == JOY_BUTTON_B and is_open():
			if _on_back():
				get_viewport().set_input_as_handled()


func _on_menu() -> void:
	var book := get_tree().get_first_node_in_group("open_book")
	if book and book.is_open():
		book.close()
		return
	var board := get_tree().get_first_node_in_group("open_board")
	if board and board.is_open():
		board.close()
		return
	if _vis(_confirm):
		_cancel_confirm()
		return
	if _vis(_title):
		return
	if _vis(_credits):
		_on_back()
		return
	if _vis(_settings_panel):
		_on_back()
		return
	if _vis(_journal):
		close_journal()
		return
	if _vis(_pause):
		close_pause()
		return
	if _playing:
		open_pause()


func _on_journal_action() -> bool:
	var book := get_tree().get_first_node_in_group("open_book")
	if book and book.is_open():
		book.close()
		return true
	var board := get_tree().get_first_node_in_group("open_board")
	if board and board.is_open(): return true
	if _vis(_journal):
		close_journal()
		return true
	if not _playing:
		return false
	if _vis(_title) or _vis(_pause) or _vis(_settings_panel) \
			or _vis(_credits) or _vis(_confirm):
		return false
	open_journal(false)
	return true


## Returns true when something was dismissed.
func _on_back() -> bool:
	var book := get_tree().get_first_node_in_group("open_book")
	if book and book.is_open():
		book.close()
		return true
	if _vis(_confirm):
		_cancel_confirm()
		return true
	if _vis(_credits):
		_hide_screens()
		_title.visible = true
		_focus(_title_first)
		return true
	if _vis(_settings_panel):
		_close_settings()
		return true
	if _vis(_journal):
		close_journal()
		return true
	if _vis(_pause):
		close_pause()
		return true
	if _vis(_title) and _earlier_open:
		_on_earlier(false)
		return true
	return false


func _show_screen(screen: Control) -> void:
	_hide_screens()
	screen.visible = true
	Input.mouse_mode = Input.MOUSE_MODE_VISIBLE


func _hide_screens() -> void:
	if _title != null:
		_title.visible = false
	if _pause != null:
		_pause.visible = false
	if _journal != null:
		_journal.visible = false
	if _settings_panel != null:
		_settings_panel.visible = false
	if _credits != null:
		_credits.visible = false


func _hide_all() -> void:
	_hide_screens()
	if _confirm != null:
		_confirm.visible = false


func _vis(c: Control) -> bool:
	return c != null and c.visible


func _focus(c: Control) -> void:
	if c != null and is_instance_valid(c) and c.visible and c.is_inside_tree():
		c.grab_focus()
