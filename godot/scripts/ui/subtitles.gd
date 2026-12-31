class_name Subtitles
extends CanvasLayer
## Ordinary lines stay playable. Authored cuts pause the world and use a second camera.
## Walking dialogue includes narration and Lloyd's inner voice shown as film
## subtitles near the bottom of the screen while the player keeps control.
## The story sends short scenes here (Story._stage) instead of stopping play
## for a dialogue box when nobody in the world is talking to Lloyd.
##
## Lines queue up and each stays long enough to read, then moves on by itself
## Y advances a line without swinging the shovel or jumping.
## They hold while a dialogue box is open.

const FADE := 0.09
const MIN_TIME := 1.1
const PER_CHAR := 0.044
const MAX_TIME := 7.5
## Only shorten unvoiced captions when dialogue piles up.
const STALE_AFTER := 25.0
var _clock := 0.0
const BACKLOG := 3
const BACKLOG_SCALE := 0.85
const SPEAKER_COLOR := Color("#b3541e")
const INK := Color("#1b1b20")
const PAPER := Color("#ffffff")
const THOUGHT_BG := Color("#eef1f6")
const SHADOW_COLOR := Color(0.106, 0.106, 0.125, 0.35)
const SPEECH_FONT := "res://assets/fonts/ComicRelief-Bold.ttf"

var _queue: Array = []
var _line: Dictionary = {}
var _time := 0.0
var _hold := 0.0
var _hurried := false

var panel := preload("res://scripts/ui/story_panels.gd").new()
var _cut := false
var _over := false                       ## this line is in a bubble over its speaker's head
var _box: PanelContainer
var _box_style: StyleBoxFlat
var _thought_style: StyleBoxFlat
var _label: RichTextLabel


func _ready() -> void:
	layer = 9
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_child(panel)
	add_to_group("subtitles")
	_build()
	Events.subtitles_requested.connect(_on_requested)


func is_busy() -> bool:
	return not _line.is_empty() or not _queue.is_empty()


## The line on screen, for tests ({} when idle).
func current() -> Dictionary:
	return _line


func _build() -> void:
	_box = PanelContainer.new()
	_box.name = "Subtitle"
	_box.anchor_left = 0.5
	_box.anchor_right = 0.5
	_box.anchor_top = 1.0
	_box.anchor_bottom = 1.0
	_box.offset_left = -400.0
	_box.offset_right = 400.0
	_box.offset_top = -150.0
	_box.offset_bottom = -110.0
	_box.grow_horizontal = Control.GROW_DIRECTION_BOTH
	_box.grow_vertical = Control.GROW_DIRECTION_BEGIN
	_box.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_box_style = StyleBoxFlat.new()
	_box_style.bg_color = Color(PAPER.r, PAPER.g, PAPER.b, 0.95)
	_box_style.set_corner_radius_all(22)
	_box_style.corner_detail = 10
	_box_style.border_width_left = 2
	_box_style.border_width_top = 2
	_box_style.border_width_right = 2
	_box_style.border_width_bottom = 2
	_box_style.border_color = INK
	_box_style.shadow_color = SHADOW_COLOR
	_box_style.shadow_size = 1
	_box_style.shadow_offset = Vector2(4.0, 4.0)
	_box_style.content_margin_left = 18.0
	_box_style.content_margin_right = 18.0
	_box_style.content_margin_top = 8.0
	_box_style.content_margin_bottom = 8.0
	_thought_style = _box_style.duplicate() as StyleBoxFlat
	_thought_style.bg_color = THOUGHT_BG
	_box.add_theme_stylebox_override("panel", _box_style)
	_box.modulate = Color(1, 1, 1, 0)
	_box.visible = false
	add_child(_box)

	var speech := FontVariation.new()
	speech.base_font = load(SPEECH_FONT) as Font
	var fallback: Array[Font] = [ThemeDB.fallback_font]
	speech.fallbacks = fallback

	_label = RichTextLabel.new()
	_label.bbcode_enabled = true
	_label.fit_content = true
	_label.scroll_active = false
	_label.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	_label.mouse_filter = Control.MOUSE_FILTER_IGNORE
	_label.add_theme_font_override("normal_font", speech)
	_label.add_theme_font_override("italics_font", speech)
	_label.add_theme_font_override("bold_font", speech)
	_label.add_theme_font_size_override("normal_font_size", 20)
	_label.add_theme_font_size_override("italics_font_size", 20)
	_label.add_theme_color_override("default_color", Color("#1b1b20"))
	_box.add_child(_label)


func _on_requested(lines: Array) -> void:
	for line in lines:
		if typeof(line) == TYPE_DICTIONARY:
			var queued := (line as Dictionary).duplicate()
			queued["_queued"] = _clock
			_queue.append(queued)
	if _line.is_empty():
		_next()
	else:
		_remember()


func _remember() -> void:
	var remaining := []
	for row in [_line]+_queue:
		if row.get("story",false):
			remaining.append(row)
	Game.state.banter = remaining



func in_cutscene() -> bool:
	return _cut

func skip_scene() -> void:
	if not _cut: return
	var id: String = _line.cut.id
	while not _queue.is_empty() and _queue[0].get("cut",{}).get("id","")==id:
		_queue.pop_front()
	_next()

## Forget chatter that is still queued (a conversation is starting).
func drop() -> void:
	if _cut: return
	_queue.clear()
	_line = {}
	_box.visible = false
	_box.modulate.a = 0.0
	_remember()


func _next() -> void:
	if _cut:
		panel.stop()
		_cut = false
		get_tree().paused = false
	if _queue.is_empty():
		var was := not _line.is_empty()
		_line = {}
		_remember()
		var tw := create_tween()
		tw.tween_property(_box, "modulate:a", 0.0, FADE)
		tw.tween_callback(func() -> void: _box.visible = _line.size() > 0)
		if was:
			Events.subtitles_finished.emit()
		return
	# Dialogue and punchlines stay in order even if the player sprints.
	while _queue.size()>1 and not _queue[0].get("story",false) and _clock-float(_queue[0]._queued)>STALE_AFTER:
		_queue.pop_front()
	_line = _queue.pop_front()
	_remember()
	var speaker := str(_line.get("speaker", ""))
	var text := str(_line.get("text", ""))
	var thought := speaker.ends_with("(thought)")
	var body := "[i]%s[/i]" % text if thought else text
	_box.add_theme_stylebox_override("panel", _thought_style if thought else _box_style)
	if speaker == "" or speaker == "Narrator" or thought:
		_label.text = "[center]%s[/center]" % body
	else:
		_label.text = "[center][color=#%s]%s:[/color] %s[/center]" % [SPEAKER_COLOR.to_html(false), speaker, body]
	_time = 0.0
	_hold = clampf(MIN_TIME + PER_CHAR * text.length(), MIN_TIME, MAX_TIME)
	_hurried = _queue.size() >= BACKLOG
	if _hurried:
		_hold = maxf(MIN_TIME * 0.75, _hold * BACKLOG_SCALE)
	var half := minf(400.0, get_viewport().get_visible_rect().size.x * .5 - 24.0)
	_box.offset_left = -half
	_box.offset_right = half
	_over = _overhead(speaker, text)
	_box.visible = not _over
	var tw := create_tween()
	tw.tween_property(_box, "modulate:a", 1.0, FADE)
	Events.dialogue_line_shown.emit(_line)
	if Audio.voice_playing():
		_hold = maxf(MIN_TIME, Audio.voice_length())
	elif _line.has("cut"):
		_hold = clampf(1.15+.038*text.length(),1.55,6.0)
	if _line.has("cut"):
		_cut = true
		_box.hide()
		get_tree().paused = true
		panel.play_line(_line,_hold)


## Somebody close by and in sight says it themselves.
func _overhead(speaker: String, text: String) -> bool:
	if Game.mode != "novel" or _line.has("cut") or text.length() > 90 or speaker in ["", "Narrator", "Lloyd", "System"] or speaker.ends_with("(thought)"): return false
	if Director.me == null or Game.player == null: return false
	var who := Director.me.find(speaker)
	if who == null or who.global_position.distance_to(Game.player.global_position) > 12.0: return false
	return Chatter.say(who, text, DialogueUI.kind_of(_line), _hold)


func _process(delta: float) -> void:
	if _line.is_empty() or (get_tree().paused and not _cut):
		return
	if _cut:
		panel.animate(delta)
		if Input.is_action_just_pressed("advance"):
			_next()
			return
	# A dialogue box takes the screen: hide and hold until it closes.
	var ui := get_tree().get_first_node_in_group("dialogue_ui")
	var boxed: bool = ui != null and ui.has_method("is_open") and bool(ui.call("is_open"))
	_box.visible = not boxed and not _cut and not _over
	if boxed:
		return
	if Input.is_action_just_pressed("next_banter"):
		_next()
		return
	_clock += delta
	_time += delta
	# Stay up for the whole spoken line, not just long enough to read it
	if _time >= _hold and (not Audio.voice_playing() or _time >= _hold + 12.0):
		_next()
