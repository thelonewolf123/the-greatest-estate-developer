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
const WALL := Color("d8d2c6")
const WOOD := Color("8a6a4c")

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
var _from := Transform3D.IDENTITY
var _to := Transform3D.IDENTITY
var _fov_from := 60.0
var _fov_to := 60.0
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
	_fov_to = float(s[2])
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


# --- the room ---------------------------------------------------------------

func _mat(c: Color, rough := 0.85, emission := 0.0) -> StandardMaterial3D:
	var m := StandardMaterial3D.new()
	m.albedo_color = c
	m.roughness = rough
	if emission > 0.0:
		m.emission_enabled = true
		m.emission = c
		m.emission_energy_multiplier = emission
	return m


func _box(at: Vector3, size: Vector3, c: Color, rough := 0.85, emission := 0.0, yaw := 0.0) -> MeshInstance3D:
	var mesh := BoxMesh.new()
	mesh.size = size
	mesh.material = _mat(c, rough, emission)
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.position = at
	mi.rotation.y = yaw
	_world.add_child(mi)
	return mi


func _cyl(at: Vector3, r_top: float, r_bottom: float, h: float, c: Color, rough := 0.6) -> MeshInstance3D:
	var mesh := CylinderMesh.new()
	mesh.top_radius = r_top
	mesh.bottom_radius = r_bottom
	mesh.height = h
	mesh.radial_segments = 24
	mesh.material = _mat(c, rough)
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.position = at
	_world.add_child(mi)
	return mi


func _text(at: Vector3, text: String, size: int, c: Color, yaw := 0.0, pixel := 0.0012) -> Label3D:
	var l := Label3D.new()
	l.text = text
	l.font_size = size
	l.pixel_size = pixel
	l.modulate = c
	l.outline_size = 0
	l.position = at
	l.rotation.y = yaw
	l.double_sided = false
	l.shaded = true
	_world.add_child(l)
	return l


func _build_room() -> void:
	var we := WorldEnvironment.new()
	_env.background_mode = Environment.BG_COLOR
	_env.background_color = Color("05070c")
	_env.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	_env.ambient_light_color = Color("2a3346")
	_env.ambient_light_energy = 0.22
	_env.tonemap_mode = Environment.TONE_MAPPER_FILMIC
	_env.tonemap_exposure = 1.05
	_env.glow_enabled = true
	_env.glow_intensity = 0.7
	_env.glow_bloom = 0.12
	_env.glow_hdr_threshold = 0.9
	_env.adjustment_enabled = true
	_env.adjustment_saturation = 0.92
	_env.adjustment_contrast = 1.06
	we.environment = _env
	_world.add_child(we)

	# Shell: 3.2 wide (x -1.6..1.6), 4.2 deep (z -2.1..2.1), 2.4 high.
	_box(Vector3(0, -0.05, 0), Vector3(3.3, 0.1, 4.3), Color("7b5e44"), 0.6)          # laminate floor
	for i in 11:
		_box(Vector3(-1.6 + i * 0.32, 0.002, 0), Vector3(0.006, 0.004, 4.2), Color("5e4633"), 0.6)
	_box(Vector3(0, 2.45, 0), Vector3(3.3, 0.1, 4.3), Color("cfcac0"))                  # ceiling
	_box(Vector3(-1.65, 1.2, 0), Vector3(0.1, 2.4, 4.3), WALL)                          # left
	_box(Vector3(1.65, 1.2, 0), Vector3(0.1, 2.4, 4.3), WALL)                           # right
	_box(Vector3(0, 1.2, 2.15), Vector3(3.3, 2.4, 0.1), WALL)                           # front (door)
	# Back wall with the window opening (x -0.3..1.1, y 0.95..2.05).
	_box(Vector3(-0.95, 1.2, -2.15), Vector3(1.3, 2.4, 0.1), WALL)
	_box(Vector3(1.375, 1.2, -2.15), Vector3(0.55, 2.4, 0.1), WALL)
	_box(Vector3(0.4, 0.475, -2.15), Vector3(1.4, 0.95, 0.1), WALL)
	_box(Vector3(0.4, 2.225, -2.15), Vector3(1.4, 0.35, 0.1), WALL)
	for s in [Vector3(0.4, 0.94, -2.08), Vector3(0.4, 2.06, -2.1)]:
		_box(s, Vector3(1.5, 0.04, 0.12), Color("e6e3dc"), 0.4)
	for x in [-0.31, 0.4, 1.11]:
		_box(Vector3(x, 1.5, -2.12), Vector3(0.035, 1.12, 0.05), Color("e6e3dc"), 0.4)
	# Skirting and a water stain the landlord calls character.
	for z in [-1.0, 1.0]:
		_box(Vector3(-1.59, 0.04, z), Vector3(0.02, 0.08, 2.1), Color("bdb6a8"))
	var stain := _box(Vector3(-1.594, 2.05, -1.3), Vector3(0.01, 0.5, 0.7), Color("b8ad95"))
	stain.transparency = 0.5

	# The city outside: lights, haze and rain on the glass.
	var city := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(1.42, 1.12)
	city.mesh = q
	city.position = Vector3(0.4, 1.5, -2.14)
	_city_mat = ShaderMaterial.new()
	_city_mat.shader = _city_shader()
	city.material_override = _city_mat
	_world.add_child(city)
	var moon := OmniLight3D.new()
	moon.position = Vector3(0.4, 1.6, -1.8)
	moon.light_color = Color("6f86b8")
	moon.light_energy = 0.38
	moon.omni_range = 3.2
	_world.add_child(moon)

	# Desk under the window.
	var top := 0.74
	_box(Vector3(0.45, top, -1.75), Vector3(1.9, 0.04, 0.62), Color("e2ddd3"), 0.5)
	for x in [-0.45, 1.35]:
		for z in [-2.0, -1.5]:
			_box(Vector3(x, top / 2, z), Vector3(0.04, top, 0.04), Color("9c9a96"), 0.4)
	# Monitor with a drawing on it.
	_box(Vector3(0.55, top + 0.32, -1.92), Vector3(0.62, 0.38, 0.03), Color("15171c"), 0.3)
	var scr := MeshInstance3D.new()
	var sq := QuadMesh.new()
	sq.size = Vector2(0.58, 0.34)
	scr.mesh = sq
	scr.position = Vector3(0.55, top + 0.32, -1.903)
	var sm := ShaderMaterial.new()
	sm.shader = _screen_shader()
	scr.material_override = sm
	_world.add_child(scr)
	_box(Vector3(0.55, top + 0.08, -1.94), Vector3(0.05, 0.16, 0.05), Color("2b2d33"), 0.3)
	_box(Vector3(0.55, top + 0.01, -1.92), Vector3(0.2, 0.02, 0.14), Color("2b2d33"), 0.3)
	_screen_light = OmniLight3D.new()
	_screen_light.position = Vector3(0.55, top + 0.35, -1.7)
	_screen_light.light_color = Color("9fc2ff")
	_screen_light.light_energy = 0.9
	_screen_light.omni_range = 2.0
	_world.add_child(_screen_light)
	# Keyboard, mouse, sticky notes.
	_box(Vector3(0.52, top + 0.02, -1.6), Vector3(0.44, 0.02, 0.14), Color("2a2c31"), 0.5)
	_box(Vector3(0.88, top + 0.02, -1.6), Vector3(0.06, 0.025, 0.1), Color("2a2c31"), 0.4)
	for i in 3:
		_box(Vector3(0.84 + i * 0.075, top + 0.47 - i * 0.03, -1.905), Vector3(0.07, 0.07, 0.004), [Color("f3e27a"), Color("f6b8c8"), Color("f3e27a")][i], 0.9, 0.05)
	# Textbooks.
	var titles := ["SOIL MECHANICS", "STRUCTURAL ANALYSIS", "HYDRAULICS", "SURVEYING"]
	for i in 4:
		var c: Color = [Color("8c2f2f"), Color("2f4a7c"), Color("2f6b4f"), Color("7c6a2f")][i]
		var h := 0.045 + (i % 2) * 0.01
		_box(Vector3(-0.2, top + 0.025 + i * 0.05, -1.75), Vector3(0.3, h, 0.22), c, 0.7, 0.0, 0.08 * (i - 1.5))
		_text(Vector3(-0.049, top + 0.025 + i * 0.05, -1.75), titles[i], 32, Color("eee8d8"), PI / 2, 0.0009)
	# Instant noodles, half eaten, chopsticks across the lid.
	var cup := _cyl(Vector3(1.12, top + 0.06, -1.72), 0.06, 0.045, 0.12, Color("d9d1c3"), 0.6)
	cup.mesh.material = _mat(Color("c43b2e"), 0.6)
	_cyl(Vector3(1.12, top + 0.121, -1.72), 0.057, 0.057, 0.004, Color("e9d7a8"), 0.7)
	for s in [-1, 1]:
		_box(Vector3(1.1, top + 0.13, -1.72 + s * 0.008), Vector3(0.2, 0.006, 0.006), Color("d7b98a"), 0.6, 0.0, 0.4)
	# Two energy-drink cans.
	for i in 2:
		_cyl(Vector3(1.28 + i * 0.07, top + 0.065, -1.88 + i * 0.03), 0.03, 0.03, 0.13, Color("3d7fbf") if i == 0 else Color("8fa0b0"), 0.25)
	# Desk lamp: warm cone onto the books.
	_cyl(Vector3(-0.38, top + 0.01, -1.98), 0.07, 0.07, 0.02, Color("2b2d33"), 0.4)
	_box(Vector3(-0.38, top + 0.22, -1.98), Vector3(0.02, 0.42, 0.02), Color("2b2d33"), 0.4)
	_cyl(Vector3(-0.3, top + 0.42, -1.9), 0.03, 0.08, 0.1, Color("2b2d33"), 0.4)
	_lamp = SpotLight3D.new()
	_lamp.position = Vector3(-0.3, top + 0.4, -1.88)
	_lamp.rotation = Vector3(deg_to_rad(-70), deg_to_rad(-20), 0)
	_lamp.light_color = Color("ffc98a")
	_lamp.light_energy = 2.2
	_lamp.spot_range = 2.4
	_lamp.spot_angle = 42
	_lamp.shadow_enabled = true
	_world.add_child(_lamp)
	var bulb := _cyl(Vector3(-0.3, top + 0.37, -1.9), 0.02, 0.02, 0.01, Color("fff1d6"), 0.3)
	bulb.mesh.material = _mat(Color("fff1d6"), 0.3, 4.0)
	# Chair.
	_box(Vector3(1.05, 0.46, -0.95), Vector3(0.46, 0.06, 0.44), Color("3a3e47"), 0.6, 0.0, 0.6)
	_box(Vector3(1.17, 0.82, -0.77), Vector3(0.44, 0.6, 0.05), Color("3a3e47"), 0.6, 0.0, 0.6)
	_box(Vector3(1.05, 0.23, -0.95), Vector3(0.05, 0.42, 0.05), Color("8a8c92"), 0.3)
	# Light from the corridor, under the door and through the gap.
	var corridor := _box(Vector3(1.0, 0.006, 2.08), Vector3(0.84, 0.012, 0.03), Color("ffd59a"), 0.5, 3.0)
	corridor.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	var hall := OmniLight3D.new()
	hall.position = Vector3(1.0, 0.25, 1.9)
	hall.light_color = Color("ffc580")
	hall.light_energy = 0.22
	hall.omni_range = 1.6
	_world.add_child(hall)
	var warm := OmniLight3D.new()
	warm.position = Vector3(0.6, 2.2, 1.3)
	warm.light_color = Color("ffb877")
	warm.light_energy = 0.08
	warm.omni_range = 3.0
	_world.add_child(warm)

	# Bed along the left wall, duvet thrown back.
	_box(Vector3(-1.12, 0.18, 0.7), Vector3(0.9, 0.36, 2.0), Color("5d5348"), 0.7)
	_box(Vector3(-1.12, 0.4, 0.7), Vector3(0.86, 0.12, 1.94), Color("e8e4da"), 0.9)
	_box(Vector3(-1.1, 0.5, -0.12), Vector3(0.6, 0.1, 0.34), Color("f2efe7"), 0.95, 0.0, 0.08)
	var duvet := _box(Vector3(-1.08, 0.5, 1.05), Vector3(0.9, 0.12, 1.2), Color("56677d"), 0.95, 0.0, -0.06)
	duvet.rotation.z = 0.04
	_box(Vector3(-0.8, 0.53, 0.6), Vector3(0.5, 0.08, 0.5), Color("4b5a6e"), 0.95, 0.0, 0.5)
	# The phone, glowing on the sheet.
	_box(Vector3(-1.0, 0.475, 0.45), Vector3(0.075, 0.009, 0.155), Color("111216"), 0.2, 0.0, 0.3)
	var glow := _box(Vector3(-1.0, 0.48, 0.45), Vector3(0.066, 0.002, 0.142), Color("bcd2ff"), 0.2, 2.5, 0.3)
	glow.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	_phone_light = OmniLight3D.new()
	_phone_light.position = Vector3(-1.0, 0.6, 0.45)
	_phone_light.light_color = Color("aac6ff")
	_phone_light.light_energy = 0.6
	_phone_light.omni_range = 0.7
	_world.add_child(_phone_light)

	# Door, the notice and the hard hat.
	_box(Vector3(1.0, 1.0, 2.09), Vector3(0.86, 2.0, 0.04), Color("6f5a48"), 0.6)
	_box(Vector3(0.66, 1.0, 2.06), Vector3(0.05, 0.05, 0.05), Color("b9b2a3"), 0.3)
	var notice := _box(Vector3(1.0, 1.45, 2.065), Vector3(0.3, 0.4, 0.004), Color("c8322c"), 0.9, 0.25)
	notice.rotation.z = 0.03
	_text(Vector3(1.0, 1.58, 2.06), "NOTICE", 52, Color("fff1e6"), PI)
	_text(Vector3(1.0, 1.46, 2.06), "RENT OVERDUE\nPAY WITHIN 3 DAYS", 26, Color("fff1e6"), PI)
	_text(Vector3(1.0, 1.32, 2.06), "— the management", 20, Color("ffd9cc"), PI)
	for s in [-1, 1]:
		_box(Vector3(1.0 + s * 0.13, 1.66, 2.062), Vector3(0.07, 0.02, 0.005), Color("e8e2c8"), 0.9)
	_box(Vector3(1.55, 1.62, 1.6), Vector3(0.12, 0.03, 0.03), Color("9a9890"), 0.3)
	var hat := MeshInstance3D.new()
	var hs := SphereMesh.new()
	hs.radius = 0.15
	hs.height = 0.15
	hs.is_hemisphere = true
	hs.material = _mat(Color("f0b62a"), 0.45)
	hat.mesh = hs
	hat.position = Vector3(1.47, 1.63, 1.6)
	hat.rotation = Vector3(0.0, 0.0, 0.35)
	_world.add_child(hat)
	var brim := _cyl(Vector3(1.47, 1.63, 1.6), 0.19, 0.19, 0.012, Color("e5a922"), 0.45)
	brim.rotation.z = 0.35
	_box(Vector3(1.57, 1.15, 1.25), Vector3(0.04, 0.7, 0.45), Color("d9e84a"), 0.8, 0.15)   # hi-vis vest
	for y in [1.0, 1.25]:
		_box(Vector3(1.55, y, 1.25), Vector3(0.042, 0.04, 0.46), Color("d8d8d0"), 0.3, 0.6)
	# Work boots by the door, a mini fridge with a rice cooker on it.
	for i in 2:
		_box(Vector3(0.55 + i * 0.16, 0.08, 1.85), Vector3(0.12, 0.16, 0.28), Color("4a3a2a"), 0.8, 0.0, 0.1 * i)
	_box(Vector3(1.35, 0.42, -0.3), Vector3(0.5, 0.84, 0.5), Color("e3e3df"), 0.35)
	_cyl(Vector3(1.35, 0.95, -0.3), 0.14, 0.15, 0.2, Color("ecebe7"), 0.35)
	var led := _box(Vector3(1.45, 0.95, -0.15), Vector3(0.02, 0.012, 0.004), Color("ff5a3a"), 0.3, 3.0)
	led.cast_shadow = GeometryInstance3D.SHADOW_CASTING_SETTING_OFF
	# A calendar with one day circled.
	_box(Vector3(1.594, 1.55, -1.2), Vector3(0.005, 0.42, 0.32), Color("f4f2ec"), 0.9)
	_text(Vector3(1.59, 1.66, -1.2), "DECEMBER", 26, Color("333333"), -PI / 2)
	_text(Vector3(1.59, 1.5, -1.2), "EXAM 9:00\nRENT DUE", 22, Color("b0302a"), -PI / 2)
	# Laundry on a rack, because the room has nowhere else to put it.
	for i in 4:
		_box(Vector3(-0.7 + i * 0.13, 1.25, 1.85), Vector3(0.1, 0.5 + (i % 2) * 0.12, 0.01), [Color("3b4a5c"), Color("d8d2c2"), Color("7a2e34"), Color("3b4a5c")][i], 0.95)
	_box(Vector3(-0.5, 1.52, 1.85), Vector3(0.7, 0.015, 0.015), Color("c8c8c8"), 0.3)


func _city_shader() -> Shader:
	var s := Shader.new()
	s.code = """
shader_type spatial;
render_mode unshaded;
float hash(vec2 p) { return fract(sin(dot(p, vec2(41.3, 289.1))) * 45758.5453); }
void fragment() {
	vec2 uv = UV;
	vec3 sky = mix(vec3(0.10, 0.11, 0.20), vec3(0.03, 0.035, 0.07), uv.y * -1.0 + 1.0);
	vec3 col = sky;
	// Two rows of towers with lit windows.
	for (int layer = 0; layer < 2; layer++) {
		float f = layer == 0 ? 9.0 : 15.0;
		float cell = floor(uv.x * f);
		float h = 0.35 + hash(vec2(cell, float(layer))) * (layer == 0 ? 0.45 : 0.3);
		float tower = step(1.0 - h, uv.y);
		vec2 w = vec2(uv.x * f * 6.0, uv.y * 42.0);
		float lit = step(0.72, hash(floor(w) + float(layer) * 9.0)) * step(0.2, fract(w.x)) * step(0.25, fract(w.y));
		vec3 bcol = layer == 0 ? vec3(0.06, 0.07, 0.10) : vec3(0.035, 0.04, 0.06);
		vec3 wc = mix(vec3(1.0, 0.78, 0.45), vec3(0.7, 0.85, 1.0), hash(floor(w) + 3.0));
		col = mix(col, bcol + wc * lit * (layer == 0 ? 0.55 : 0.9), tower);
	}
	// Haze and a red aircraft light blinking far off.
	col += vec3(0.18, 0.12, 0.2) * smoothstep(0.55, 1.0, uv.y) * 0.25;
	float blink = step(0.5, fract(TIME * 0.5)) * smoothstep(0.012, 0.0, length(uv - vec2(0.78, 0.22)));
	col += vec3(1.0, 0.1, 0.05) * blink * 2.0;
	// Rain running down the glass.
	vec2 r = vec2(uv.x * 38.0, uv.y * 3.0 - TIME * 0.35);
	float id = hash(floor(vec2(r.x, 0.0)));
	float drop = smoothstep(0.08, 0.0, abs(fract(r.x) - 0.5)) * smoothstep(0.0, 0.6, fract(r.y + id * 7.0)) * step(0.62, id);
	col += vec3(0.35, 0.4, 0.5) * drop * 0.35;
	ALBEDO = col;
	EMISSION = col * 1.4;
}
"""
	return s


func _screen_shader() -> Shader:
	var s := Shader.new()
	s.code = """
shader_type spatial;
render_mode unshaded;
void fragment() {
	vec2 uv = UV;
	vec3 col = vec3(0.09, 0.11, 0.16);
	// A section drawing: a retaining wall, soil layers and a grid.
	vec2 g = fract(uv * vec2(24.0, 14.0));
	col += vec3(0.05, 0.07, 0.1) * (step(0.96, g.x) + step(0.94, g.y));
	float ground = step(0.55, uv.y) * step(uv.x, 0.62);
	col = mix(col, vec3(0.35, 0.27, 0.18) * 0.7, ground * 0.6);
	col += vec3(0.9, 0.9, 0.95) * smoothstep(0.004, 0.0, abs(uv.y - 0.55)) * step(uv.x, 0.62);
	col += vec3(0.95, 0.85, 0.4) * smoothstep(0.005, 0.0, abs(uv.x - 0.62)) * step(0.3, uv.y);
	col += vec3(0.4, 0.75, 1.0) * smoothstep(0.003, 0.0, abs(uv.y - 0.72 - sin(uv.x * 20.0) * 0.01)) * step(uv.x, 0.62) * 0.6;
	col += vec3(1.0, 0.35, 0.3) * smoothstep(0.004, 0.0, abs(uv.x - 0.2 - uv.y * 0.3)) * step(0.55, uv.y) * 0.5;
	// Title block.
	col = mix(col, vec3(0.18, 0.22, 0.3), step(0.78, uv.x) * step(0.8, uv.y));
	ALBEDO = col;
	EMISSION = col * 1.6;
}
"""
	return s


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
