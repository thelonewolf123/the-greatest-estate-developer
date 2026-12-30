class_name PrologueSet
extends CanvasLayer
## Suho's room in Seoul, for the novel campaign's prologue. A small lit set in
## its own world, drawn full screen under the dialogue box. Lines with
## bg "seoul" show it, their "shot" moves the camera, and their "phone" fills
## the phone in his hand. Any other line hides it.

const SHOTS := {
	# position, look at, field of view
	"room": [Vector3(0.75, 1.68, 1.95), Vector3(-0.2, 0.8, -1.6), 64.0],
	"desk": [Vector3(0.05, 1.28, -0.55), Vector3(0.35, 0.86, -1.85), 48.0],
	"door": [Vector3(0.0, 1.45, 0.35), Vector3(1.05, 1.3, 2.05), 50.0],
	"window": [Vector3(-0.15, 1.3, -0.85), Vector3(0.45, 1.5, -2.15), 56.0],
	"bed": [Vector3(0.75, 1.55, 1.25), Vector3(-1.05, 0.5, 0.25), 55.0],
	"phone": [Vector3(-0.55, 1.15, 0.75), Vector3(-1.0, 0.62, 0.45), 40.0],
	"dark": [Vector3(0.55, 1.5, 1.15), Vector3(-1.05, 0.55, 0.35), 50.0],
}
const EXPOSURE := {"room": 1.9, "desk": 1.15, "door": 2.6, "window": 1.35, "bed": 1.9, "phone": 2.0, "dark": 1.8}   # the eye gets used to each corner

var _view := SubViewport.new()
var _rect := TextureRect.new()
var _world := Node3D.new()
var _cam := Camera3D.new()
var _env := Environment.new()
var _fade := ColorRect.new()
var _title := Label.new()
var _phone: PanelContainer
var _phone_head: Label
var _phone_body: RichTextLabel
var _lamp: SpotLight3D
var _screen_light: OmniLight3D
var _phone_light: OmniLight3D
var _city_mat: ShaderMaterial
var _room_mat: ShaderMaterial
var _eye := 0.0
var _from := Transform3D.IDENTITY
var _to := Transform3D.IDENTITY
var _fov_from := 60.0
var _fov_to := 60.0
var _shot_fov := 60.0         ## as written for a 16:9 window
var _blend := 1.0
var _time := 0.0
var _shot := "room"
var _active := false
var _dark := 0.0
var _dark_to := 0.0


func _ready() -> void:
	layer = 8
	process_mode = Node.PROCESS_MODE_ALWAYS
	visible = false
	_view.own_world_3d = true
	_view.size = Vector2i(1280, 720)
	_view.msaa_3d = Viewport.MSAA_4X
	_view.render_target_update_mode = SubViewport.UPDATE_DISABLED
	add_child(_view)
	_view.add_child(_world)
	_build_room()
	_cam.current = true
	_world.add_child(_cam)
	_rect.texture = _view.get_texture()
	_rect.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_rect.expand_mode = TextureRect.EXPAND_IGNORE_SIZE
	_rect.stretch_mode = TextureRect.STRETCH_KEEP_ASPECT_COVERED
	add_child(_rect)
	_build_phone()
	_fade.color = Color.BLACK
	_fade.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_fade.mouse_filter = Control.MOUSE_FILTER_IGNORE
	add_child(_fade)
	_title.set_anchors_and_offsets_preset(Control.PRESET_FULL_RECT)
	_title.horizontal_alignment = HORIZONTAL_ALIGNMENT_CENTER
	_title.vertical_alignment = VERTICAL_ALIGNMENT_CENTER
	_title.add_theme_font_size_override("font_size", 30)
	_title.add_theme_color_override("font_color", Color("e9e2d4"))
	_title.modulate.a = 0.0
	add_child(_title)
	_place_camera("room", true)
	Events.dialogue_line_shown.connect(_on_line)
	Events.quest_started.connect(_on_quest)
	get_viewport().size_changed.connect(_fit)
	_fit()


func _exit_tree() -> void:
	if _active:
		get_tree().root.disable_3d = false


func _fit() -> void:
	var s := get_viewport().get_visible_rect().size
	if s.x < 8:
		return
	var scale := minf(1.0, 1600.0 / s.x)
	_view.size = Vector2i(int(s.x * scale), int(s.y * scale))
	_fov_to = Lens.fit(_shot_fov, s.x / s.y, .35)
	if _blend >= 1.0: _fov_from = _fov_to


func _on_quest(quest: Dictionary) -> void:
	var id := str(quest.get("id", ""))
	if id == "seoul":
		_show(true)
		_dark = 1.0
		_dark_to = 0.0
		_card("PROLOGUE\n\nOne more chapter", 3.0)
	elif _active:
		# The prologue is over: hold black, name the first chapter, then hand
		# over to the dialogue's own black backdrop.
		_dark_to = 1.0
		_phone.visible = false
		_card("CHAPTER 1\n\n" + str(quest.get("title", "")), 3.0)


func _on_line(line: Dictionary) -> void:
	var bg := str(line.get("bg", ""))
	if bg != "seoul":
		if _active and bg != "":
			_show(false)
		elif _active and bg == "":
			_show(false)
		return
	_show(true)
	var shot := str(line.get("shot", _shot))
	if shot != _shot:
		_place_camera(shot, false)
	_dark_to = 0.92 if shot == "dark" else (0.45 if shot == "phone" else 0.0)
	var phone = line.get("phone", null)
	if phone is Dictionary:
		_fill_phone(phone)
	_phone.visible = shot == "phone"


func _show(on: bool) -> void:
	if on == _active:
		return
	_active = on
	visible = on
	_view.render_target_update_mode = SubViewport.UPDATE_ALWAYS if on else SubViewport.UPDATE_DISABLED
	# The estate is hidden behind the room: don't spend a frame drawing it.
	get_tree().root.disable_3d = on
	if on:
		Events.scene_focus.emit(null)


func _card(text: String, seconds: float) -> void:
	_title.text = text
	var t := create_tween()
	t.tween_property(_title, "modulate:a", 1.0, 0.8)
	t.tween_interval(seconds)
	t.tween_property(_title, "modulate:a", 0.0, 0.8)


func _place_camera(shot: String, snap: bool) -> void:
	var s: Array = SHOTS.get(shot, SHOTS.room)
	_shot = shot
	_from = _cam.transform
	_fov_from = _cam.fov
	_to = Transform3D(Basis(), s[0]).looking_at(s[1], Vector3.UP)
	_shot_fov = float(s[2])
	_fov_to = Lens.fit(_shot_fov, Lens.aspect_of(get_viewport()), .35)
	_blend = 1.0 if snap else 0.0
	if snap:
		_cam.transform = _to
		_cam.fov = _fov_to


func _process(delta: float) -> void:
	if not _active:
		return
	_time += delta
	_blend = minf(1.0, _blend + delta / 1.8)
	var k := _blend * _blend * (3.0 - 2.0 * _blend)
	var base := _from.interpolate_with(_to, k)
	# A slow handheld drift so the frame breathes.
	var sway := Vector3(sin(_time * 0.37) * 0.012, sin(_time * 0.53) * 0.008, 0.0)
	_cam.transform = Transform3D(base.basis.rotated(base.basis.y.normalized(), sin(_time * 0.29) * 0.004), base.origin + base.basis * sway)
	_cam.fov = lerpf(_fov_from, _fov_to, k)
	_dark = move_toward(_dark, _dark_to, delta * 0.7)
	_fade.color.a = _dark
	if _screen_light:
		_screen_light.light_energy = 0.9 + sin(_time * 7.0) * 0.04 + sin(_time * 1.3) * 0.05
	if _phone_light:
		_phone_light.light_energy = 0.55 + (0.35 if _shot in ["phone", "dark", "bed"] else 0.0)
	_light_room(delta)


# --- the room ---------------------------------------------------------------
# Modelled and lit by asset-src/realism/seoul.py. The lights below are for whoever
# stands in the room; the room itself carries its light and reads their energy.

func _build_room() -> void:
	var we := WorldEnvironment.new()
	_env.background_mode = Environment.BG_COLOR
	_env.background_color = Color("030407")
	_env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_env.ambient_light_color = Color("3a3442")
	_env.ambient_light_energy = 0.35
	_env.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	we.environment = _env
	_world.add_child(we)
	_city_mat = ShaderMaterial.new()
	_city_mat.shader = load("res://assets/shaders/seoul_rain.gdshader")
	_city_mat.set_shader_parameter("city", load("res://assets/textures/seoul/city.png"))
	var city := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(1.42, 1.12)
	q.material = _city_mat
	city.mesh = q
	city.position = Vector3(0.4, 1.5, -2.165)
	_world.add_child(city)
	_room_mat = ShaderMaterial.new()
	_room_mat.shader = load("res://assets/shaders/seoul.gdshader")
	_room_mat.set_shader_parameter("prints", load("res://assets/textures/seoul/prints.png"))
	_room_mat.set_shader_parameter("city", load("res://assets/textures/seoul/city.png"))
	EstateSkin.dress(_room_mat)
	var room := MeshInstance3D.new()
	room.mesh = load("res://assets/models/seoul/suho_room.res")
	room.material_override = _room_mat
	_world.add_child(room)
	_lamp = SpotLight3D.new()
	_lamp.position = Vector3(-0.3, 1.14, -1.88)
	_lamp.rotation = Vector3(deg_to_rad(-70), deg_to_rad(-20), 0)
	_lamp.light_color = Color("ffc98a")
	_lamp.light_energy = 2.2
	_lamp.spot_range = 2.4
	_lamp.spot_angle = 42
	_world.add_child(_lamp)
	_screen_light = _glow(Vector3(0.55, 1.09, -1.7), Color("9fc2ff"), 0.9, 2.4)
	_phone_light = _glow(Vector3(-1.0, 0.6, 0.45), Color("aac6ff"), 0.6, 0.9)
	_glow(Vector3(1.0, 0.25, 1.9), Color("ffc580"), 0.3, 1.6)
	_glow(Vector3(-0.35, 0.28, -0.2), Color("ff8a45"), 0.9, 1.8)


func _glow(at: Vector3, c: Color, energy: float, reach: float) -> OmniLight3D:
	var l := OmniLight3D.new()
	l.position = at
	l.light_color = c
	l.light_energy = energy
	l.omni_range = reach
	_world.add_child(l)
	return l


func _light_room(delta: float) -> void:
	# A storm a long way off: once in a while the clouds behind the towers light up.
	var beat := fmod(_time, 23.0)
	var flash := exp(-absf(beat - 9.0) * 5.0) * 0.8 + exp(-absf(beat - 9.5) * 3.0) * 1.2
	_eye = lerpf(_eye, float(EXPOSURE.get(_shot, 1.6)), 1.0 if _blend >= 1.0 and _eye == 0.0 else minf(1.0, delta * 1.6))
	_room_mat.set_shader_parameter("exposure", _eye)
	_city_mat.set_shader_parameter("exposure", _eye)
	_room_mat.set_shader_parameter("lamp", _lamp.light_energy / 2.2)
	_room_mat.set_shader_parameter("monitor", _screen_light.light_energy / 0.9)
	_room_mat.set_shader_parameter("phone", _phone_light.light_energy / 0.9)
	_room_mat.set_shader_parameter("sky", 1.0 + flash)
	_city_mat.set_shader_parameter("sky", 1.0 + flash * 0.5)


# --- the phone --------------------------------------------------------------

func _build_phone() -> void:
	_phone = PanelContainer.new()
	var sb := StyleBoxFlat.new()
	sb.bg_color = Color("f6f4ef")
	sb.border_color = Color("111216")
	sb.set_border_width_all(14)
	sb.set_corner_radius_all(34)
	sb.content_margin_left = 30
	sb.content_margin_right = 30
	sb.content_margin_top = 42
	sb.content_margin_bottom = 34
	sb.shadow_color = Color(0, 0, 0, 0.55)
	sb.shadow_size = 30
	_phone.add_theme_stylebox_override("panel", sb)
	_phone.anchor_left = 0.5
	_phone.anchor_right = 0.5
	_phone.anchor_top = 0.03
	_phone.anchor_bottom = 0.64
	_phone.offset_left = -190
	_phone.offset_right = 190
	_phone.rotation = -0.035
	_phone.pivot_offset = Vector2(190, 300)
	var box := VBoxContainer.new()
	box.add_theme_constant_override("separation", 12)
	_phone.add_child(box)
	var app := Label.new()
	app.text = "◀   NOVEL READER        ☰"
	app.add_theme_font_size_override("font_size", 13)
	app.add_theme_color_override("font_color", Color("8a8a8a"))
	box.add_child(app)
	_phone_head = Label.new()
	_phone_head.add_theme_font_size_override("font_size", 21)
	_phone_head.add_theme_color_override("font_color", Color("1d1d1f"))
	_phone_head.autowrap_mode = TextServer.AUTOWRAP_WORD_SMART
	box.add_child(_phone_head)
	_phone_body = RichTextLabel.new()
	_phone_body.bbcode_enabled = true
	_phone_body.fit_content = false
	_phone_body.size_flags_vertical = Control.SIZE_EXPAND_FILL
	_phone_body.scroll_active = false
	_phone_body.add_theme_color_override("default_color", Color("2b2b2e"))
	_phone_body.add_theme_font_size_override("normal_font_size", 15)
	_phone_body.add_theme_font_size_override("bold_font_size", 15)
	box.add_child(_phone_body)
	_phone.visible = false
	add_child(_phone)


func _fill_phone(p: Dictionary) -> void:
	if p.has("comments"):
		_phone_head.text = "Comments  ·  1,204"
		var t := ""
		for c in p.comments:
			t += "[b]%s[/b]\n%s\n[color=#9a9a9a]♡ %d   Reply[/color]\n\n" % [str(c[0]), str(c[1]), 40 + (str(c[1]).length() * 7) % 300]
		_phone_body.text = t
		return
	_phone_head.text = str(p.get("title", ""))
	_phone_body.text = str(p.get("text", ""))
