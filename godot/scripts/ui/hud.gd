class_name HUD
extends CanvasLayer
## In-game overlay: HP/mana vitals, the interaction prompt with hold progress,
## and transient toasts. Built entirely in code, themed by one Theme.

const BAR_SIZE := Vector2(260.0, 14.0)
const TRAIL_TIME := 0.4
const TOAST_HOLD := 2.5
const TOAST_FADE := 0.35

const HP_COLOR := Color("#38c172")
const MANA_COLOR := Color("#3b8bea")
const TRAIL_COLOR := Color("#e5484d")
const BAR_BG := Color("#d9dce2")
const PANEL_BG := Color("#ffffff")
const PANEL_ALPHA := 0.94
const INK := Color("#1b1b20")
const ACCENT := Color("#b3541e")
const MUTED := Color("#5b5f6b")
const TEXT_COLOR := Color("#1b1b20")
const SHADOW_COLOR := Color(0.106, 0.106, 0.125, 0.35)
const BOSS_RED := Color("#e05a5a")
const SPEECH_FONT := "res://assets/fonts/ComicRelief-Bold.ttf"
const MARKER_FONT := "res://assets/fonts/PermanentMarker-Regular.ttf"
const COMPASS_HALF_SPAN := 1.3962634  # 80 degrees
const QUEST_WIDTH := 340.0
const COMPASS_WIDTH := 520.0
const COMPASS_HEIGHT := 46.0
const BOSS_WIDTH := 600.0
const BOSS_BAR_HEIGHT := 16.0
var _root: Control
var _theme: Theme

var _stats: VBoxContainer
var _hp_fill: ProgressBar
var _hp_trail: ProgressBar
var _hp_label: Label
var _mana_fill: ProgressBar
var _mana_label: Label
var _system_label: Label

var _prompt: PanelContainer
var _prompt_label: Label
var _hold: ProgressBar

var _toasts: VBoxContainer
var _toast_queue: Array[String] = []
var _toast_active := false

var _hp_value := 100.0
var _hp_trail_value := 100.0
var _hp_trail_speed := 0.0
var _vitals_init := false
var _prompt_text := ""

# Quest tracker.
var _quest_panel: PanelContainer
var _quest_chapter: Label
var _quest_title: Label
var _quest_objective: Label
var _quest_progress: Label
var _quest_ledger: Label
const LEDGER_COLOR := Color("#1a7f77")
var _quest_current: Dictionary = {}
var _quest_progress_value := 0
var _quest_tween: Tween

# Compass.
var _compass_panel: PanelContainer
var _compass: Control

# Boss bar.
var _boss_panel: PanelContainer
var _boss_name: Label
var _boss_status: Label
var _boss_fill: ProgressBar
var _boss_trail: ProgressBar
var _boss_enemy: Node = null
var _boss_hp := 0.0
var _boss_trail_value := 0.0
var _boss_trail_speed := 0.0

# Skills.
var _skill_panel: PanelContainer
var _skill_row: HBoxContainer
var _skill_slots: Array[Dictionary] = []

# Quest complete banner.
var _quest_banner: PanelContainer
var _banner_tween: Tween

# Chapter title card.
var _chapter_card: Control
var _chapter_dim: ColorRect
var _chapter_content: VBoxContainer
var _chapter_subtitle: Label
var _chapter_title: Label
var _chapter_tween: Tween

# Damage vignette.
var _vignette: ColorRect
var _vignette_mat: ShaderMaterial
var _damage_flash := 0.0
var _vignette_time := 0.0

var _overlays_hidden := false
var _reticle: Control


class CompassStrip:
	extends Control

	var host: Node = null

	func _init(owner_hud: Node = null) -> void:
		host = owner_hud
		mouse_filter = Control.MOUSE_FILTER_IGNORE

	func _draw() -> void:
		if host != null:
			host.call("draw_compass", self)


func _ready() -> void:
	add_to_group("hud")
	layer = 5
	add_to_group("estate_hud")
	process_mode = Node.PROCESS_MODE_ALWAYS

	_theme = Theme.new()
	_theme.default_font_size = 18
	_theme.default_font = _font_with_fallback(SPEECH_FONT)

	_root = Control.new()
	_root.name = "Root"
	_root.anchor_right = 1.0
	_root.anchor_bottom = 1.0
	_root.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.theme = _theme
	add_child(_root)
	_reticle = Control.new()
	_reticle.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_reticle)
	_reticle.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_reticle.draw.connect(_draw_reticle)

	_build_vignette()
	_build_stats()
	_build_prompt()
	_build_toasts()
	_build_quest_tracker()
	_build_compass()
	_build_boss_bar()
	_build_skill_bar()
	_build_quest_banner()
	_build_chapter_card()

	Events.toast.connect(_on_toast)
	Events.interact_hint.connect(_on_interact_hint)
	Events.quest_started.connect(_on_quest_started)
	Events.objective_changed.connect(_on_quest_started)
	Events.quest_progress.connect(_on_quest_progress)
	Events.quest_completed.connect(_on_quest_completed)
	Events.chapter_started.connect(_on_chapter_started)
	Events.input_mode_changed.connect(_on_input_mode_changed)
	Events.boss_changed.connect(_on_boss_changed)
	Events.skill_unlocked.connect(_on_skill_unlocked)
	Events.player_damaged.connect(_on_player_damaged)
	Events.game_started.connect(_on_game_started)
	get_viewport().size_changed.connect(_layout)
	_layout()

	_quest_current = _current_quest()
	_quest_progress_value = int(Game.state.get("quest_progress", 0))
	_refresh_quest()
	_rebuild_skill_bar()


func _build_stats() -> void:
	_stats = VBoxContainer.new()
	_stats.name = "Vitals"
	_stats.anchor_left = 0.0
	_stats.anchor_top = 1.0
	_stats.anchor_right = 0.0
	_stats.anchor_bottom = 1.0
	_stats.offset_left = 24.0
	_stats.offset_top = -24.0
	_stats.offset_right = 24.0 + BAR_SIZE.x
	_stats.offset_bottom = -24.0
	_stats.grow_horizontal = Control.GROW_DIRECTION_END
	_stats.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_stats.add_theme_constant_override("separation", 6)
	_root.add_child(_stats)

	var hp := _make_bar(HP_COLOR, true)
	_hp_trail = hp["trail"] as ProgressBar
	_hp_fill = hp["fill"] as ProgressBar
	_hp_label = _make_label("HP 100 / 100")
	_stats.add_child(_hp_label)
	_stats.add_child(hp["holder"] as Control)

	var mana := _make_bar(MANA_COLOR, false)
	_mana_fill = mana["fill"] as ProgressBar
	_mana_label = _make_label("Mana 60 / 60")
	_stats.add_child(_mana_label)
	_stats.add_child(mana["holder"] as Control)
	_system_label = _make_label_sized("",14,ACCENT)
	_stats.add_child(_system_label)


func _make_label(text: String) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", 14)
	label.add_theme_color_override("font_color", TEXT_COLOR)
	return label


## Returns { holder, fill, trail }. `trail` is null when with_trail is false.
func _make_bar(color: Color, with_trail: bool) -> Dictionary:
	var holder := Control.new()
	holder.custom_minimum_size = BAR_SIZE
	holder.size_flags_horizontal = Control.SIZE_SHRINK_BEGIN
	holder.mouse_filter = Control.MOUSE_FILTER_IGNORE
	holder.clip_contents = false

	var background := Panel.new()
	background.anchor_right = 1.0
	background.anchor_bottom = 1.0
	background.offset_left = 0.0
	background.offset_top = 0.0
	background.offset_right = 0.0
	background.offset_bottom = 0.0
	background.mouse_filter = Control.MOUSE_FILTER_IGNORE
	background.add_theme_stylebox_override("panel", _bar_outline(2, 3))
	holder.add_child(background)

	var trail: ProgressBar = null
	if with_trail:
		trail = _make_progress(TRAIL_COLOR, 2.0)
		holder.add_child(trail)
		trail.value = 100.0

	var fill := _make_progress(color, 2.0)
	holder.add_child(fill)

	return {"holder": holder, "fill": fill, "trail": trail}


func _make_progress(color: Color, inset := 2.0) -> ProgressBar:
	var bar := ProgressBar.new()
	bar.anchor_right = 1.0
	bar.anchor_bottom = 1.0
	bar.offset_left = 0.0
	bar.offset_top = 0.0
	bar.offset_right = 0.0
	bar.offset_bottom = 0.0
	bar.mouse_filter = Control.MOUSE_FILTER_IGNORE
	bar.show_percentage = false
	bar.min_value = 0.0
	bar.max_value = 100.0
	bar.value = 100.0
	bar.add_theme_stylebox_override("background", StyleBoxEmpty.new())
	bar.add_theme_stylebox_override("fill", _bar_fill(color, inset))
	return bar


func _bar_outline(border := 2, radius := 3) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = BAR_BG
	sb.set_corner_radius_all(radius)
	sb.corner_detail = 6
	sb.border_width_left = border
	sb.border_width_top = border
	sb.border_width_right = border
	sb.border_width_bottom = border
	sb.border_color = INK
	return sb


func _bar_fill(color: Color, inset := 2.0, radius := 1) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = color
	sb.set_corner_radius_all(radius)
	sb.corner_detail = 6
	sb.expand_margin_left = -inset
	sb.expand_margin_top = -inset
	sb.expand_margin_right = -inset
	sb.expand_margin_bottom = -inset
	return sb


func _build_prompt() -> void:
	_prompt = PanelContainer.new()
	_prompt.name = "InteractPrompt"
	_prompt.anchor_left = 0.5
	_prompt.anchor_right = 0.5
	_prompt.anchor_top = 0.64
	_prompt.anchor_bottom = 0.64
	_prompt.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_prompt.grow_vertical = Control.GROW_DIRECTION_BOTH
	_prompt.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_prompt.add_theme_stylebox_override("panel", _pill_style())
	_prompt.visible = false
	_root.add_child(_prompt)

	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 4)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_prompt.add_child(box)

	_prompt_label = Label.new()
	_prompt_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_prompt_label.add_theme_color_override("font_color", TEXT_COLOR)
	_prompt_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	box.add_child(_prompt_label)

	_hold = ProgressBar.new()
	_hold.custom_minimum_size = Vector2(180.0, 6.0)
	_hold.show_percentage = false
	_hold.min_value = 0.0
	_hold.max_value = 1.0
	_hold.value = 0.0
	_hold.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_hold.add_theme_stylebox_override("background", _bar_outline(1, 2))
	_hold.add_theme_stylebox_override("fill", _bar_fill(ACCENT, 1.0, 1))
	_hold.visible = false
	box.add_child(_hold)


func _pill_style() -> StyleBoxFlat:
	return _paper_style(3, 18.0, 10.0)


func _build_toasts() -> void:
	_toasts = VBoxContainer.new()
	_toasts.name = "Toasts"
	_toasts.anchor_left = 0.5
	_toasts.anchor_right = 0.5
	_toasts.anchor_top = 0.0
	_toasts.anchor_bottom = 0.0
	_toasts.offset_top = 28.0
	_toasts.offset_bottom = 28.0
	_toasts.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_toasts.grow_vertical = Control.GROW_DIRECTION_END
	_toasts.alignment = BoxContainer.ALIGNMENT_BEGIN
	_toasts.add_theme_constant_override("separation", 6)
	_toasts.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_root.add_child(_toasts)


func _layout() -> void:
	if _stats != null:
		_stats.offset_right = 24.0 + BAR_SIZE.x
	if _toasts != null:
		_toasts.offset_top = 190.0
	# In a narrow window the compass moves right of the goal, and over it where there's no room beside.
	var room := get_viewport().get_visible_rect().size.x
	var beside := 24.0 + QUEST_WIDTH + 16.0 + COMPASS_WIDTH * .5
	var narrow := room < beside + COMPASS_WIDTH * .5 + 16.0
	if _compass_panel != null:
		var middle := 0.0 if narrow else maxf(0.0, beside - room * .5)
		_compass_panel.offset_left = middle - COMPASS_WIDTH * .5
		_compass_panel.offset_right = middle + COMPASS_WIDTH * .5
	if _quest_panel != null:
		_quest_panel.offset_top = 24.0 + (COMPASS_HEIGHT + 12.0 if narrow else 0.0)


func _process(delta: float) -> void:
	_tick_vitals(delta)
	_tick_prompt()
	_tick_overlays()
	_tick_quest()
	_tick_compass()
	_tick_boss(delta)
	_tick_skill_bar()
	_tick_vignette(delta)


func _tick_vitals(delta: float) -> void:
	var hp := float(Game.state.get("hp", 100.0))
	var hp_max := maxf(1.0, float(Game.state.get("hp_max", 100.0)))
	var mana := float(Game.state.get("mana", 0.0))
	var mana_max := maxf(1.0, float(Game.state.get("mana_max", 1.0)))

	if not _vitals_init:
		_vitals_init = true
		_hp_value = hp
		_hp_trail_value = hp
		_hp_trail_speed = 0.0
	elif hp > _hp_value + 0.001:
		# Healing: the trail snaps forward with the real bar.
		_hp_trail_value = hp
		_hp_trail_speed = 0.0
	elif hp < _hp_value - 0.001:
		# New damage: catch up over TRAIL_TIME from the current gap.
		_hp_trail_speed = maxf(0.0, _hp_trail_value - hp) / TRAIL_TIME
	_hp_value = hp

	if _hp_trail_value > hp:
		_hp_trail_value = maxf(hp, _hp_trail_value - _hp_trail_speed * delta)
	else:
		_hp_trail_value = hp

	_hp_fill.max_value = hp_max
	_hp_fill.value = hp
	if _hp_trail != null:
		_hp_trail.max_value = hp_max
		_hp_trail.value = _hp_trail_value
	_hp_label.text = "HP %d / %d" % [roundi(hp), roundi(hp_max)]

	var status := "%d RP   •   %s System" % [int(Powers.stats().rp),Inputs.label("journal")]
	if Powers.rank("core") > 0:
		status += "   •   %d%%" % roundi(100 * Powers.multiplier())
	if Game.state.skills.get("summon",false):
		status += "\n" + Inputs.label("burst") + "   " + str(Powers.stats().companion)
	if Game.open_mode():
		status = "%s your book   •   %s survey" % [Inputs.label("journal"), Inputs.label("skill")]
	for key in Powers.stats().remaining:
		status += "   %s %ds" % [str(key).capitalize(),ceili(Powers.stats().remaining[key])]
	_system_label.text = status
	_mana_fill.max_value = mana_max
	_mana_fill.value = mana
	_mana_label.text = ("Stamina %d / %d" if Game.open_mode() else "Mana %d / %d") % [roundi(mana), roundi(mana_max)]


var _task_prompt := ""


func _tick_prompt() -> void:
	if _prompt_text == "" and _task_prompt != "":
		_prompt.visible = true
		if _prompt_label.text != _task_prompt:
			_prompt_label.text = _task_prompt
		_hold.visible = false
		return
	if _prompt_text == "":
		_prompt.visible = false
		return

	_prompt.visible = true
	if _prompt_label.text != _prompt_text:
		_prompt_label.text = _prompt_text

	var progress := 0.0
	if Game.player != null and is_instance_valid(Game.player):
		for child in Game.player.get_children():
			var interactor := child as Interactor
			if interactor != null:
				progress = interactor.hold_progress
				break
	_hold.visible = progress > 0.0
	_hold.value = progress


func _draw_reticle() -> void:
	var center := _reticle.size*.5
	var player := Game.player as Player
	if not is_instance_valid(player): return
	var impact := player.connected and player.swing_length>0 and player.swing_time/player.swing_length<.66
	_reticle.draw_circle(center,3.4,Color(0,0,0,.55))
	_reticle.draw_circle(center,1.9,Color.WHITE)
	if player.quiet:
		_reticle.draw_arc(center,14,PI*.25,PI*.75,12,Color("#8be6c0"),2,true)
	if impact:
		for i in 4:
			var arm := Vector2.RIGHT.rotated(PI*.25+i*PI*.5)
			_reticle.draw_line(center+arm*6,center+arm*12,ACCENT,2,true)
	for enemy in get_tree().get_nodes_in_group("enemies"):
		if enemy.hp <= 0: continue
		if enemy.surveyed_until > Time.get_ticks_msec():
			var cam := player.camera_rig.camera
			var point: Vector3 = enemy.global_position+Vector3.UP*(enemy.model_height+.4)
			if cam.is_position_in_frustum(point):
				var pos := cam.unproject_position(point)
				_draw_diamond(_reticle,pos.x,pos.y,6,Color("#ff8759"))
				_draw_text_centered(_reticle,pos.x,pos.y-10,"%d m"%roundi(point.distance_to(player.global_position)),14,Color.WHITE)
		if enemy.state not in ["ALERT","CHASE","WINDUP","ATTACK"]: continue
		var to: Vector3 = enemy.global_position-player.global_position
		var bearing := atan2(to.dot(player.camera_rig.right_flat()),to.dot(player.camera_rig.forward_flat()))-PI*.5
		_reticle.draw_arc(center,72,bearing-.18,bearing+.18,12,Color("#ff6845"),3,true)

func _tick_overlays() -> void:
	var hidden := _overlays_hidden_now()
	_overlays_hidden = hidden
	if _stats != null:
		_stats.visible = not hidden and (Game.state.hp<Game.state.hp_max or Game.state.mana<Game.state.mana_max or Input.is_action_pressed("field_status"))
	_reticle.visible = not hidden
	if _toasts != null: _toasts.visible = not hidden
	_reticle.queue_redraw()
	if _quest_panel != null:
		_quest_panel.visible = not hidden and not _quest_current.is_empty()
	if _compass_panel != null:
		_compass_panel.visible = not hidden
	if _boss_panel != null:
		_boss_panel.visible = not hidden and _boss_enemy != null and is_instance_valid(_boss_enemy)
	if _skill_panel != null:
		_skill_panel.visible = not hidden and Input.is_action_pressed("field_status") and not _skill_slots.is_empty()



func _overlays_hidden_now() -> bool:
	if get_tree().paused:
		return true
	for node in get_tree().get_nodes_in_group("dialogue_ui"):
		if node.has_method("is_open") and bool(node.call("is_open")):
			return true
	for node in get_tree().get_nodes_in_group("menus"):
		if node.has_method("is_open"):
			return bool(node.call("is_open"))
	return false


func _dialogue_open() -> bool:
	for node in get_tree().get_nodes_in_group("dialogue_ui"):
		if node.has_method("is_open") and bool(node.call("is_open")):
			return true
	return false


func _on_interact_hint(text: String) -> void:
	_prompt_text = text
	if _prompt_label != null:
		_prompt_label.text = text
	if _prompt != null:
		_prompt.visible = text != ""
	if text == "":
		_hold.visible = false


func _on_toast(text: String) -> void:
	if text == "":
		return
	_toast_queue.append(text)
	if not _toast_active:
		_show_next_toast()


func _show_next_toast() -> void:
	if _toast_queue.is_empty():
		_toast_active = false
		return
	_toast_active = true
	var text: String = _toast_queue.pop_front()

	var panel := PanelContainer.new()
	panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	panel.add_theme_stylebox_override("panel", _pill_style())

	var label := Label.new()
	label.text = text
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	label.add_theme_color_override("font_color", TEXT_COLOR)
	panel.add_child(label)

	_toasts.add_child(panel)

	var tween := create_tween()
	tween.tween_interval(TOAST_HOLD)
	tween.tween_property(panel, "modulate:a", 0.0, TOAST_FADE)
	tween.tween_callback(_finish_toast.bind(panel))


func _finish_toast(panel: Control) -> void:
	if is_instance_valid(panel):
		panel.queue_free()
	_show_next_toast()


# --- shared styling ----------------------------------------------------------

func _panel_style(margin_x := 14.0, margin_y := 10.0) -> StyleBoxFlat:
	return _paper_style(3, margin_x, margin_y)


func _paper_style(radius: int, margin_x: float, margin_y: float) -> StyleBoxFlat:
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color(PANEL_BG.r, PANEL_BG.g, PANEL_BG.b, PANEL_ALPHA)
	sb.set_corner_radius_all(radius)
	sb.corner_detail = 6
	sb.border_width_left = 2
	sb.border_width_top = 2
	sb.border_width_right = 2
	sb.border_width_bottom = 2
	sb.border_color = INK
	sb.shadow_color = SHADOW_COLOR
	sb.shadow_size = 1
	sb.shadow_offset = Vector2(4.0, 4.0)
	sb.content_margin_left = margin_x
	sb.content_margin_top = margin_y
	sb.content_margin_right = margin_x
	sb.content_margin_bottom = margin_y
	return sb


func _slot_style(active := false) -> StyleBoxFlat:
	var sb := _paper_style(4, 6.0, 4.0)
	if active:
		sb.border_color = ACCENT
	return sb


func _make_label_sized(text: String, size: int, color: Color) -> Label:
	var label := Label.new()
	label.text = text
	label.add_theme_font_size_override("font_size", size)
	label.add_theme_color_override("font_color", color)
	label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	return label


func _font_with_fallback(path: String) -> FontVariation:
	var fv := FontVariation.new()
	fv.base_font = load(path) as Font
	var fallback: Array[Font] = [ThemeDB.fallback_font]
	fv.fallbacks = fallback
	return fv


func _hud_font() -> Font:
	if _theme != null and _theme.default_font != null:
		return _theme.default_font
	return ThemeDB.fallback_font


# --- quest tracker -----------------------------------------------------------

func _build_quest_tracker() -> void:
	_quest_panel = PanelContainer.new()
	_quest_panel.name = "QuestTracker"
	_quest_panel.offset_left = 24.0
	_quest_panel.offset_right = 24.0 + QUEST_WIDTH
	_quest_panel.offset_top = 24.0
	_quest_panel.offset_bottom = 24.0
	_quest_panel.grow_vertical = Control.GROW_DIRECTION_END
	_quest_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_quest_panel.add_theme_stylebox_override("panel", _panel_style(16.0, 12.0))
	_root.add_child(_quest_panel)

	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 4)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_quest_panel.add_child(box)

	_quest_chapter = _make_label_sized("", 14, MUTED)
	box.add_child(_quest_chapter)

	_quest_title = _make_label_sized("", 18, ACCENT)
	_quest_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(_quest_title)

	_quest_objective = _make_label_sized("", 15, TEXT_COLOR)
	_quest_objective.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(_quest_objective)

	_quest_progress = _make_label_sized("", 14, ACCENT)
	box.add_child(_quest_progress)

	# Lloyd's ledger (novel): the side job he is on, or who wants him. Smaller, teal,
	# under the chapter's own goal.
	_quest_ledger = _make_label_sized("", 13, LEDGER_COLOR)
	_quest_ledger.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_quest_ledger.visible = false
	box.add_child(_quest_ledger)

	_quest_panel.visible = false


func _current_quest() -> Dictionary:
	var story = Game.story
	if story != null and is_instance_valid(story) and story.has_method("current"):
		var value = story.call("current")
		if typeof(value) == TYPE_DICTIONARY and not (value as Dictionary).is_empty():
			return value as Dictionary
	var index := int(Game.state.get("quest_index", 0))
	if index >= 0 and index < Data.quests.size():
		var fallback = Data.quests[index]
		if typeof(fallback) == TYPE_DICTIONARY:
			return fallback as Dictionary
	return {}


func _refresh_quest() -> void:
	if _quest_panel == null:
		return
	if _quest_current.is_empty():
		_quest_panel.visible = false
		return

	var chapter_index := int(_quest_current.get("chapter", -1))
	var subtitle := ""
	if chapter_index >= 0 and chapter_index < Data.chapters.size():
		var chapter: Dictionary = Data.chapters[chapter_index]
		subtitle = str(chapter.get("subtitle", ""))
	if subtitle == "":
		subtitle = "Quest"
	_quest_chapter.visible = Game.mode == "novel"
	_quest_chapter.text = subtitle + ("   •   [%s] Trail" % Inputs.label("lens") if Game.mode == "novel" else "")

	_quest_title.text = str(_quest_current.get("title", ""))
	var objective := str(_quest_current.get("objective", ""))
	_quest_objective.text = _format_objective(objective)

	var kind := str(_quest_current.get("type", ""))
	if kind == "collect" or kind == "kill" or kind == "blocks":
		var count := maxi(1, int(_quest_current.get("count", 1)))
		var done := clampi(_quest_progress_value, 0, count)
		_quest_progress.text = "%d / %d" % [done, count]
		_quest_progress.visible = true
	else:
		_quest_progress.visible = false
	_quest_panel.visible = not _overlays_hidden


func _format_objective(text: String) -> String:
	var hint := Inputs.label("interact")
	var out := text.replace(" F)", " %s)" % hint)
	out = out.replace(" F ", " %s " % hint)
	out = out.replace("(press F", "(press " + hint)
	return out


func _on_quest_started(quest: Dictionary) -> void:
	_quest_current = quest
	_quest_progress_value = int(Game.state.get("quest_progress", 0))
	_refresh_quest()
	if quest.is_empty():
		return
	_quest_slide_in()


func _on_quest_progress(quest: Dictionary, progress: int) -> void:
	_quest_current = quest
	_quest_progress_value = progress
	_refresh_quest()


func _on_quest_completed(_quest: Dictionary) -> void:
	_quest_progress_value = maxi(_quest_progress_value, int(_quest_current.get("count", _quest_progress_value)))
	_refresh_quest()
	if _quest.get("id","") == ("devil" if Game.mode == "novel" else "protein"): _show_quest_banner()


func _tick_quest() -> void:
	_task_prompt = ""
	if _quest_ledger != null:
		var ledger := get_tree().get_first_node_in_group("novel_ledger")
		var line: String = ledger.call("hud_line") if ledger != null else ""
		_quest_ledger.text = line
		_quest_ledger.visible = line != ""
	if _quest_current.get("type") == "project" and Game.story:
		var step: Array = Game.story.project_step()
		if not step.is_empty():
			var e: Dictionary = Sim.world.flags.estate
			var distance := Game.player.global_position.distance_to(Game.story.work_point())
			var plan: Array = Game.Estate.plan(_quest_current.id)
			var reps: Vector2i = Game.story.step_progress()
			var label := str(step[1])
			if reps.y > 1: label += "  %d/%d" % [reps.x, reps.y]
			var prompt := Inputs.prompt(step[0], label)
			if e.remaining > 0: prompt = "Working…  " + label
			elif distance >= (Game.story.work_reach() if Game.mode == "novel" else 2.25): prompt = "%s  •  %d m away" % [label, ceili(distance)]
			elif Game.story.can_work(step[0]):
				# In range: say it in the middle of the screen too, with what it does.
				_task_prompt = Inputs.prompt(step[0], label)
				var hint := Game.Estate.step_hint(step)
				if hint != "": _task_prompt += "\n" + hint
			_quest_objective.text = "%s\nStep %d of %d   %s" % [_quest_current.objective, int(e.stage)+1, plan.size(), prompt]
	if _quest_current.is_empty():
		return
	if str(_quest_current.get("type", "")) in ["collect", "kill", "blocks"]:
		var current := int(Game.state.get("quest_progress", 0))
		if current != _quest_progress_value:
			_quest_progress_value = current
			_refresh_quest()


func _quest_slide_in() -> void:
	if _quest_panel == null:
		return
	if _quest_tween != null and _quest_tween.is_valid():
		_quest_tween.kill()
	var target_left := 24.0
	var target_right := 24.0 + QUEST_WIDTH
	_quest_panel.offset_left = target_left - 380.0
	_quest_panel.offset_right = target_right - 380.0
	_quest_panel.modulate.a = 0.0
	_quest_tween = create_tween()
	_quest_tween.set_parallel(true)
	_quest_tween.tween_property(_quest_panel, "offset_left", target_left, 0.32) \
		.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_quest_tween.tween_property(_quest_panel, "offset_right", target_right, 0.32) \
		.set_trans(Tween.TRANS_CUBIC).set_ease(Tween.EASE_OUT)
	_quest_tween.tween_property(_quest_panel, "modulate:a", 1.0, 0.24)


func _build_quest_banner() -> void:
	_quest_banner = PanelContainer.new()
	_quest_banner.name = "QuestComplete"
	_quest_banner.anchor_left = 0.5
	_quest_banner.anchor_right = 0.5
	_quest_banner.offset_top = 148.0
	_quest_banner.offset_bottom = 148.0
	_quest_banner.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_quest_banner.grow_vertical = Control.GROW_DIRECTION_END
	_quest_banner.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_quest_banner.add_theme_stylebox_override("panel", _panel_style(24.0, 10.0))
	_root.add_child(_quest_banner)

	var label := _make_label_sized("Quest complete", 18, ACCENT)
	label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_quest_banner.add_child(label)
	_quest_banner.visible = false


func _show_quest_banner() -> void:
	if _quest_banner == null:
		return
	if _banner_tween != null and _banner_tween.is_valid():
		_banner_tween.kill()
	_quest_banner.visible = true
	_quest_banner.modulate.a = 0.0
	_banner_tween = create_tween()
	_banner_tween.tween_property(_quest_banner, "modulate:a", 1.0, 0.18)
	_banner_tween.tween_interval(2.5)
	_banner_tween.tween_property(_quest_banner, "modulate:a", 0.0, 0.35)
	_banner_tween.tween_callback(_hide_quest_banner)


func _hide_quest_banner() -> void:
	if _quest_banner != null:
		_quest_banner.visible = false


# --- compass -----------------------------------------------------------------

func _build_compass() -> void:
	_compass_panel = PanelContainer.new()
	_compass_panel.name = "Compass"
	_compass_panel.anchor_left = 0.5
	_compass_panel.anchor_right = 0.5
	_compass_panel.offset_left = -COMPASS_WIDTH * 0.5
	_compass_panel.offset_right = COMPASS_WIDTH * 0.5
	_compass_panel.offset_top = 24.0
	_compass_panel.offset_bottom = 24.0 + COMPASS_HEIGHT
	_compass_panel.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_compass_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_compass_panel.add_theme_stylebox_override("panel", _panel_style(4.0, 4.0))
	_root.add_child(_compass_panel)

	_compass = CompassStrip.new(self)
	_compass.name = "Strip"
	_compass.custom_minimum_size = Vector2(COMPASS_WIDTH - 8.0, COMPASS_HEIGHT - 8.0)
	_compass_panel.add_child(_compass)


func _tick_compass() -> void:
	if _compass == null or _overlays_hidden:
		return
	_compass.queue_redraw()


func _player_position() -> Vector3:
	var p := Game.player
	if p != null and is_instance_valid(p) and p is Node3D:
		return (p as Node3D).global_position
	return Vector3.ZERO


func _camera_yaw() -> float:
	var p := Game.player
	if p != null and is_instance_valid(p):
		var rig = p.get("camera_rig")
		if rig != null and is_instance_valid(rig):
			var value = rig.get("yaw")
			if typeof(value) == TYPE_FLOAT or typeof(value) == TYPE_INT:
				return float(value)
	return 0.0


func _story_marker() -> Vector3:
	if Game.story == null or not is_instance_valid(Game.story):
		return Vector3.INF
	if not Game.story.has_method("marker"):
		return Vector3.INF
	var value = Game.story.marker()
	if typeof(value) == TYPE_VECTOR3:
		return value
	return Vector3.INF


func _draw_text_centered(c: Control, x: float, y: float, text: String, size: int, color: Color) -> void:
	var font := _hud_font()
	var width := font.get_string_size(text, HORIZONTAL_ALIGNMENT_LEFT, -1, size).x
	c.draw_string(font, Vector2(x - width * 0.5, y), text, HORIZONTAL_ALIGNMENT_LEFT, -1, size, color)


func _draw_diamond(c: Control, x: float, y: float, radius: float, color: Color) -> void:
	var points := PackedVector2Array([
		Vector2(x, y - radius),
		Vector2(x + radius, y),
		Vector2(x, y + radius),
		Vector2(x - radius, y),
	])
	c.draw_colored_polygon(points, color)


func draw_compass(c: Control) -> void:
	var width := c.size.x
	if width <= 1.0:
		return
	var center_x := width * 0.5
	var half_width := width * 0.5
	var yaw := _camera_yaw()
	var player := _player_position()

	var cardinals := ["N", "NE", "E", "SE", "S", "SW", "W", "NW"]
	for i in 16:
		var heading := TAU * float(i) / 16.0
		var rel := wrapf(heading + yaw, -PI, PI)
		if absf(rel) > COMPASS_HALF_SPAN:
			continue
		var x := center_x + (rel / COMPASS_HALF_SPAN) * half_width
		var major := i % 2 == 0
		var tick_alpha := 0.55 if major else 0.30
		var tick_color := Color(MUTED.r, MUTED.g, MUTED.b, tick_alpha)
		c.draw_line(Vector2(x, 15.0), Vector2(x, 22.0 if major else 19.0), tick_color, 1.0)
		if major:
			var label: String = cardinals[i / 2]
			_draw_text_centered(c, x, 12.0, label, 14, Color(TEXT_COLOR.r, TEXT_COLOR.g, TEXT_COLOR.b, 0.9))

	var marker := _story_marker()
	var marker_x := -9999.0
	if marker != Vector3.INF:
		var m_off := marker - player
		var m_rel := clampf(wrapf(atan2(m_off.x, -m_off.z) + yaw, -PI, PI), -COMPASS_HALF_SPAN, COMPASS_HALF_SPAN)
		marker_x = center_x + (m_rel / COMPASS_HALF_SPAN) * half_width

	# Place names: nearest first, never overlapping each other or the quest marker.
	var taken: Array = [marker_x]
	var nearby := []
	for key in Data.places.keys():
		var place: Dictionary = Data.places[key]
		var arr: Array = place.get("at", [])
		if arr.size() < 2:
			continue
		var dx := float(arr[0]) - player.x
		var dz := float(arr[1]) - player.z
		var d := Vector2(dx, dz).length()
		if d > 4.0 and d < 220.0:
			nearby.append([d, dx, dz, str(place.get("name", key))])
	nearby.sort_custom(func(p, q): return p[0] < q[0])
	for item in nearby:
		var rel := wrapf(atan2(item[1], -item[2]) + yaw, -PI, PI)
		if absf(rel) > COMPASS_HALF_SPAN:
			continue
		var x := center_x + (rel / COMPASS_HALF_SPAN) * half_width
		var clear := true
		for t in taken:
			if absf(float(t) - x) < 90.0:
				clear = false
				break
		c.draw_circle(Vector2(x, 25.0), 2.2, Color(MUTED.r, MUTED.g, MUTED.b, 0.8))
		if clear:
			taken.append(x)
			_draw_text_centered(c, x, 32.0, item[3], 11, Color(MUTED.r, MUTED.g, MUTED.b, 0.8))

	# Lloyd's ledger: small teal marks for people who want him and the job he is on.
	var ledger := get_tree().get_first_node_in_group("novel_ledger")
	if ledger != null:
		for item in ledger.call("compass_points"):
			var lo: Vector3 = item[0] - player
			var lrel := wrapf(atan2(lo.x, -lo.z) + yaw, -PI, PI)
			if absf(lrel) > COMPASS_HALF_SPAN and not item[1]:
				continue
			var lx := center_x + (clampf(lrel, -COMPASS_HALF_SPAN, COMPASS_HALF_SPAN) / COMPASS_HALF_SPAN) * half_width
			_draw_diamond(c, lx, 15.0, 4.0 if item[1] else 3.0, Color(LEDGER_COLOR.r, LEDGER_COLOR.g, LEDGER_COLOR.b, 0.95 if item[1] else 0.6))
			if item[1] and absf(lx - marker_x) > 40.0:
				_draw_text_centered(c, lx, 31.0, "%d m" % roundi(Vector2(lo.x, lo.z).length()), 12, Color(LEDGER_COLOR.r, LEDGER_COLOR.g, LEDGER_COLOR.b, 0.85))

	if marker != Vector3.INF:
		var offset := marker - player
		var bearing := atan2(offset.x, -offset.z)
		var rel := wrapf(bearing + yaw, -PI, PI)
		var clamped := clampf(rel, -COMPASS_HALF_SPAN, COMPASS_HALF_SPAN)
		var x := center_x + (clamped / COMPASS_HALF_SPAN) * half_width
		_draw_diamond(c, x, 15.0, 5.5, ACCENT)
		var distance := Vector2(offset.x, offset.z).length()
		_draw_text_centered(c, x, 31.0, "%d m" % roundi(distance), 14, Color(ACCENT.r, ACCENT.g, ACCENT.b, 0.92))


# --- boss bar ----------------------------------------------------------------

func _build_boss_bar() -> void:
	_boss_panel = PanelContainer.new()
	_boss_panel.name = "BossBar"
	_boss_panel.anchor_left = 0.5
	_boss_panel.anchor_right = 0.5
	_boss_panel.offset_left = -BOSS_WIDTH * 0.5
	_boss_panel.offset_right = BOSS_WIDTH * 0.5
	_boss_panel.offset_top = 64.0
	_boss_panel.offset_bottom = 64.0
	_boss_panel.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_boss_panel.grow_vertical = Control.GROW_DIRECTION_END
	_boss_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_boss_panel.add_theme_stylebox_override("panel", _panel_style(14.0, 8.0))
	_root.add_child(_boss_panel)

	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 4)
	box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_boss_panel.add_child(box)

	_boss_name = _make_label_sized("", 16, TEXT_COLOR)
	_boss_name.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	box.add_child(_boss_name)

	_boss_status = _make_label_sized("", 13, MUTED)
	_boss_status.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_boss_status.visible = false

	var bar := _make_bar(BOSS_RED, true)
	_boss_fill = bar.get("fill") as ProgressBar
	_boss_trail = bar.get("trail") as ProgressBar
	var holder := bar.get("holder") as Control
	holder.custom_minimum_size = Vector2(BOSS_WIDTH - 28.0, BOSS_BAR_HEIGHT)
	box.add_child(holder)
	box.add_child(_boss_status)
	_boss_panel.visible = false


func _on_boss_changed(enemy: Node) -> void:
	_boss_enemy = enemy
	if enemy == null or not is_instance_valid(enemy):
		_boss_enemy = null
		if _boss_panel != null:
			_boss_panel.visible = false
		return
	_boss_hp = _enemy_hp(enemy)
	_boss_trail_value = _boss_hp
	_boss_trail_speed = 0.0
	if _boss_name != null:
		var value = enemy.get("display_name")
		_boss_name.text = str(value) if value != null and str(value) != "" else str(enemy.name)
	if _boss_panel != null and not _overlays_hidden:
		_boss_panel.visible = true


func _enemy_hp(enemy: Node) -> float:
	var value = enemy.get("hp")
	if typeof(value) == TYPE_FLOAT or typeof(value) == TYPE_INT:
		return maxf(0.0, float(value))
	return 0.0


func _tick_boss(delta: float) -> void:
	if _boss_enemy == null:
		return
	if not is_instance_valid(_boss_enemy) or _boss_enemy.is_queued_for_deletion():
		_boss_enemy = null
		if _boss_panel != null:
			_boss_panel.visible = false
		return

	var hp := _enemy_hp(_boss_enemy)
	var max_hp = _boss_enemy.get("max_hp")
	var hp_max := 1.0
	if typeof(max_hp) == TYPE_FLOAT or typeof(max_hp) == TYPE_INT:
		hp_max = maxf(1.0, float(max_hp))

	if hp > _boss_hp + 0.001:
		_boss_trail_value = hp
		_boss_trail_speed = 0.0
	elif hp < _boss_hp - 0.001:
		_boss_trail_speed = maxf(0.0, _boss_trail_value - hp) / TRAIL_TIME
	_boss_hp = hp

	if _boss_trail_value > hp:
		_boss_trail_value = maxf(hp, _boss_trail_value - _boss_trail_speed * delta)
	else:
		_boss_trail_value = hp

	if _boss_status != null:
		var status := str(_boss_enemy.call("boss_status")) if _boss_enemy.has_method("boss_status") else ""
		_boss_status.text = status
		_boss_status.visible = status != ""
		_boss_status.add_theme_color_override("font_color", ACCENT if status.begins_with("ROOTS") else MUTED)

	if _boss_fill != null:
		_boss_fill.max_value = hp_max
		_boss_fill.value = hp
	if _boss_trail != null:
		_boss_trail.max_value = hp_max
		_boss_trail.value = _boss_trail_value

	if hp <= 0.0:
		_boss_enemy = null
		if _boss_panel != null:
			_boss_panel.visible = false


# --- skill bar ---------------------------------------------------------------

func _build_skill_bar() -> void:
	_skill_panel = PanelContainer.new()
	_skill_panel.name = "SkillBar"
	_skill_panel.anchor_left = 1.0
	_skill_panel.anchor_right = 1.0
	_skill_panel.anchor_top = 1.0
	_skill_panel.anchor_bottom = 1.0
	_skill_panel.offset_left = -24.0
	_skill_panel.offset_right = -24.0
	_skill_panel.offset_top = -24.0
	_skill_panel.offset_bottom = -24.0
	_skill_panel.grow_horizontal = Control.GROW_DIRECTION_BEGIN
	_skill_panel.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_skill_panel.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_skill_panel.add_theme_stylebox_override("panel", _panel_style(8.0, 8.0))
	_root.add_child(_skill_panel)

	_skill_row = HBoxContainer.new()
	_skill_row.add_theme_constant_override("separation", 6)
	_skill_row.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_skill_panel.add_child(_skill_row)
	_skill_panel.visible = false


func _rebuild_skill_bar() -> void:
	if _skill_row == null:
		return
	for child in _skill_row.get_children():
		child.queue_free()
	_skill_slots.clear()

	for id in _slot_order():
		var skill := Data.skill(id)
		_add_skill_slot(skill.action, skill.name, id, float(skill.cooldown))


## Base-body skills in button order (attack, skill, burst, dash), one per button.
func _slot_order() -> Array[String]:
	var out: Array[String] = []
	var skills: Dictionary = Game.state.get("skills", {})
	var all: Dictionary = Data.raw.get("skills", {})
	for action in ["attack", "skill", "burst", "dash"]:
		for id in all:
			if str((all[id] as Dictionary).get("action", "")) == action and bool(skills.get(id, false)):
				out.append(str(id))
				break
	return out


func _add_skill_slot(action: String, skill_name: String, cooldown_id: String, max_cooldown: float) -> void:
	var slot := Control.new()
	slot.custom_minimum_size = Vector2(98.0, 62.0)
	slot.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_skill_row.add_child(slot)

	var background := PanelContainer.new()
	background.anchor_right = 1.0
	background.anchor_bottom = 1.0
	background.mouse_filter = Control.MOUSE_FILTER_IGNORE
	background.add_theme_stylebox_override("panel", _slot_style())
	slot.add_child(background)

	var content := VBoxContainer.new()
	content.anchor_right = 1.0
	content.anchor_bottom = 1.0
	content.offset_left = 5.0
	content.offset_top = 4.0
	content.offset_right = -5.0
	content.offset_bottom = -4.0
	content.alignment = BoxContainer.ALIGNMENT_CENTER
	content.add_theme_constant_override("separation", 1)
	content.mouse_filter = Control.MOUSE_FILTER_IGNORE
	slot.add_child(content)

	var key_label := _make_label_sized(Inputs.label(action), 14, ACCENT)
	key_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	content.add_child(key_label)

	var name_label := _make_label_sized(skill_name, 14, TEXT_COLOR)
	name_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	name_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	name_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	name_label.size_flags_vertical = Control.SIZE_EXPAND_FILL
	content.add_child(name_label)

	var overlay := ColorRect.new()
	overlay.anchor_right = 1.0
	overlay.anchor_bottom = 1.0
	overlay.color = Color(INK.r, INK.g, INK.b, 0.66)
	overlay.mouse_filter = Control.MOUSE_FILTER_IGNORE
	overlay.visible = false
	slot.add_child(overlay)

	var cooldown_label := _make_label_sized("", 16, Color("#ffffff"))
	cooldown_label.anchor_right = 1.0
	cooldown_label.anchor_bottom = 1.0
	cooldown_label.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	cooldown_label.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	cooldown_label.visible = false
	slot.add_child(cooldown_label)

	_skill_slots.append({
		"overlay": overlay,
		"label": cooldown_label,
		"id": cooldown_id,
		"max": maxf(0.001, max_cooldown),
	})


func _tick_skill_bar() -> void:
	if _skill_panel == null:
		return
	var player := Game.player
	var has_cooldown := player != null and is_instance_valid(player) and player.has_method("cooldown_left")
	for entry in _skill_slots:
		var overlay := entry.get("overlay") as ColorRect
		var cooldown_label := entry.get("label") as Label
		if overlay == null:
			continue
		var left := 0.0
		if has_cooldown:
			left = maxf(0.0, _as_float(player.call("cooldown_left", entry.get("id", "")), 0.0))
		if left > 0.01:
			overlay.visible = true
			cooldown_label.visible = true
			cooldown_label.text = "%.1f" % left
			var total := float(entry.get("max", 1.0))
			overlay.color = Color(INK.r, INK.g, INK.b, clampf(0.35 + 0.45 * (left / total), 0.35, 0.8))
		else:
			overlay.visible = false
			cooldown_label.visible = false


func _as_float(value, fallback: float) -> float:
	if typeof(value) == TYPE_FLOAT or typeof(value) == TYPE_INT:
		return float(value)
	return fallback


func _on_skill_unlocked(_skill_id: String) -> void:
	_rebuild_skill_bar()


func _on_game_started(_new_game: bool) -> void:
	_quest_current = _current_quest()
	_quest_progress_value = int(Game.state.get("quest_progress", 0))
	_refresh_quest()
	_rebuild_skill_bar()


func _on_input_mode_changed(_mode: String, _family: String) -> void:
	_refresh_quest()
	_rebuild_skill_bar()


# --- chapter card ------------------------------------------------------------

func _build_chapter_card() -> void:
	_chapter_card = Control.new()
	_chapter_card.name = "ChapterCard"
	_chapter_card.anchor_right = 1.0
	_chapter_card.anchor_bottom = 1.0
	_chapter_card.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_chapter_card.visible = false
	_root.add_child(_chapter_card)

	_chapter_dim = ColorRect.new()
	_chapter_dim.anchor_right = 1.0
	_chapter_dim.anchor_bottom = 1.0
	_chapter_dim.color = Color(0.015, 0.022, 0.038, 0.0)
	_chapter_dim.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_chapter_card.add_child(_chapter_dim)

	_chapter_content = VBoxContainer.new()
	_chapter_content.anchor_left = 0.5
	_chapter_content.anchor_right = 0.5
	_chapter_content.anchor_top = 0.5
	_chapter_content.anchor_bottom = 0.5
	_chapter_content.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_chapter_content.grow_vertical = Control.GROW_DIRECTION_BOTH
	_chapter_content.alignment = BoxContainer.ALIGNMENT_CENTER
	_chapter_content.add_theme_constant_override("separation", 10)
	_chapter_content.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_chapter_card.add_child(_chapter_content)

	_chapter_subtitle = _make_label_sized("", 22, ACCENT)
	_chapter_subtitle.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_chapter_subtitle.add_theme_font_override("font", _font_with_fallback(MARKER_FONT))
	_chapter_content.add_child(_chapter_subtitle)

	_chapter_title = _make_label_sized("", 54, Color("#ffffff"))
	_chapter_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_chapter_title.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	Lens.keep_within(_chapter_title, 780.0)
	_chapter_title.add_theme_constant_override("outline_size", 12)
	_chapter_title.add_theme_color_override("font_outline_color", INK)
	_chapter_content.add_child(_chapter_title)


func _on_chapter_started(chapter: Dictionary) -> void:
	if _chapter_card == null:
		return
	_chapter_subtitle.text = str(chapter.get("subtitle", ""))
	_chapter_title.text = str(chapter.get("title", "")).to_upper()
	_chapter_card.visible = true
	_chapter_dim.color = Color(0.015, 0.022, 0.038, 0.0)
	_chapter_content.modulate.a = 0.0

	if _chapter_tween != null and _chapter_tween.is_valid():
		_chapter_tween.kill()
	_chapter_tween = create_tween()
	_chapter_tween.tween_property(_chapter_dim, "color:a", 0.62, 0.6)
	_chapter_tween.parallel().tween_property(_chapter_content, "modulate:a", 1.0, 0.6)
	_chapter_tween.tween_interval(2.0)
	_chapter_tween.tween_property(_chapter_dim, "color:a", 0.0, 0.6)
	_chapter_tween.parallel().tween_property(_chapter_content, "modulate:a", 0.0, 0.6)
	_chapter_tween.tween_callback(_hide_chapter_card)


func _hide_chapter_card() -> void:
	if _chapter_card != null:
		_chapter_card.visible = false


# --- damage vignette ---------------------------------------------------------

func _build_vignette() -> void:
	_vignette = ColorRect.new()
	_vignette.name = "DamageVignette"
	_vignette.anchor_right = 1.0
	_vignette.anchor_bottom = 1.0
	_vignette.color = Color.WHITE
	_vignette.mouse_filter = Control.MOUSE_FILTER_IGNORE

	var shader := Shader.new()
	shader.code = """
shader_type canvas_item;

uniform vec4 tint : source_color = vec4(0.72, 0.055, 0.055, 1.0);
uniform float intensity : hint_range(0.0, 1.0) = 0.0;

void fragment() {
	vec2 p = UV - vec2(0.5);
	p.x *= 1.12;
	float d = length(p) * 1.75;
	float edge = smoothstep(0.46, 1.08, d);
	COLOR = vec4(tint.rgb, edge * intensity);
}
"""
	_vignette_mat = ShaderMaterial.new()
	_vignette_mat.shader = shader
	_vignette_mat.set_shader_parameter("intensity", 0.0)
	_vignette.material = _vignette_mat
	_root.add_child(_vignette)


func _on_player_damaged(_amount: float) -> void:
	_damage_flash = 1.0


func _tick_vignette(delta: float) -> void:
	if _vignette_mat == null:
		return
	_vignette_time += delta
	_damage_flash = maxf(0.0, _damage_flash - delta * 2.4)
	var intensity := _damage_flash * 0.85
	var hp := float(Game.state.get("hp", 100.0))
	var hp_max := maxf(1.0, float(Game.state.get("hp_max", 100.0)))
	if hp / hp_max < 0.25:
		var pulse := 0.12 + 0.06 * (0.5 + 0.5 * sin(_vignette_time * 4.0))
		intensity = maxf(intensity, pulse)
	_vignette_mat.set_shader_parameter("intensity", clampf(intensity, 0.0, 1.0))

