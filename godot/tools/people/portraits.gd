extends "res://tools/people/stage.gd"
## Redraws the little pictures beside the dialogue from the models themselves.
##   xvfb-run -a godot --path godot --fixed-fps 30 --rendering-driver opengl3 res://tools/people/portraits.tscn --resolution 672x792 -- [who=lloyd,javier]
const TURN := {"javier": -24.0}
## model, clip, where the camera looks from the head bone (metres), how far off, turn
const BEASTS := {"ppodong": ["hamster", "Idle", Vector3(0, -.35, .1), 6.4, -26.0], "bangul": ["ore_serpent", "Idle", Vector3(0, -.06, .16), 2.3, -32.0], "hamang": ["pool_hippo", "Idle", Vector3(0, -.05, .08), 2.6, -30.0]}


func _ready() -> void:
	for a in OS.get_cmdline_user_args(): A[a.get_slice("=", 0)] = a.get_slice("=", 1)
	Game.use_test_save_root("portraits")
	Game.state.time = 9.0
	add_child(Bare.new())
	var dn := DayNight.new()
	dn.paused = true
	add_child(dn)
	dn.debug_set(9.0, .35)
	dn.set_process(false)
	add_child(cam)
	cam.current = true
	# A dark painted backdrop, so the face carries the picture.
	var wall := MeshInstance3D.new()
	var q := QuadMesh.new()
	q.size = Vector2(6, 6)
	wall.mesh = q
	var m := ShaderMaterial.new()
	m.shader = Shader.new()
	m.shader.code = "shader_type spatial; render_mode unshaded, fog_disabled; void fragment() { float d = length((UV - vec2(.46, .42)) * vec2(1.0, 1.0)); ALBEDO = mix(vec3(.33, .27, .21), vec3(.06, .05, .05), smoothstep(.0, .13, d)); }"
	wall.material_override = m
	cam.add_child(wall)
	wall.position = Vector3(0, 0, -3)
	for id in str(A.get("who", ",".join(People.cast().keys()) + ",ppodong,bangul,hamang")).split(","):
		if BEASTS.has(id):
			await _beast(id)
			continue
		var c := CreatureModel.new()
		add_child(c)
		c.setup(id, 0.0)
		c.play("Idle", 0.0)
		c._player.seek(1.0, true)
		c.rotation_degrees.y = float(TURN.get(id, 22.0))
		c.figure.gaze.target = cam
		models = [c]
		for i in 26:
			var sk := c.figure.skeleton
			var at: Vector3 = sk.global_transform * ((sk.get_bone_global_pose(sk.find_bone("eye_L")).origin + sk.get_bone_global_pose(sk.find_bone("eye_R")).origin) * .5)
			cam.fov = 24
			cam.look_at_from_position(at + Vector3(0, .02, 1.12), at + Vector3(0, -.045, 0))
			c.figure.face._blink_in = 9.0
			await get_tree().process_frame
		await RenderingServer.frame_post_draw
		var im := get_viewport().get_texture().get_image()
		im.convert(Image.FORMAT_RGB8)
		im.resize(336, 396, Image.INTERPOLATE_LANCZOS)
		im.save_webp("res://assets/portraits/%s.webp" % id, true, .88)
		c.queue_free()
		await get_tree().process_frame
	get_tree().quit()


func _beast(id: String) -> void:
	var b := preload("res://scripts/people/beast.gd").new()
	add_child(b)
	var how: Array = BEASTS[id]
	b.setup(how[0])
	b.play(how[1], 0.0)
	b.player.seek(1.0, true)
	b.player.speed_scale = 0.0
	b.rotation_degrees.y = 0.0
	var a := deg_to_rad(float(how[4]))
	var wall := cam.get_child(0) as Node3D
	wall.position.z = -float(how[3]) * 2.4
	wall.scale = Vector3.ONE * float(how[3]) * .8
	await get_tree().process_frame
	var at: Vector3 = b.skeleton.global_transform * b.skeleton.get_bone_global_pose(b.skeleton.find_bone("head")).origin + how[2]
	cam.fov = 24
	cam.look_at_from_position(at + Vector3(-sin(a), .18, cos(a)) * float(how[3]), at)
	for i in 14: await get_tree().process_frame
	await RenderingServer.frame_post_draw
	var im := get_viewport().get_texture().get_image()
	im.convert(Image.FORMAT_RGB8)
	im.resize(336, 396, Image.INTERPOLATE_LANCZOS)
	im.save_webp("res://assets/portraits/%s.webp" % id, true, .88)
	b.queue_free()
	await get_tree().process_frame
