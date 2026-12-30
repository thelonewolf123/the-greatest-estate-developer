extends Node3D
## Looks at finished meshes on a plain floor, without the game round them. About 5 s a picture.
##   xvfb-run -a godot --path godot --rendering-driver opengl3 --audio-driver Dummy res://tools/realism/bench.tscn --resolution 1280x720 -- <out.png> <id,id,...> [ex,ey,ez] [tx,ty,tz] [day|evening|inside|rain] [gap]
## ids are meshes in assets/models/estate; "id*3" repeats; they stand in a row along X.
func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var mood: String = args[4] if args.size() > 4 else "day"
	var gap := float(args[5]) if args.size() > 5 else .35
	var g := func(k: String, v: Variant) -> void: RenderingServer.global_shader_parameter_set(k, v)
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, 38, 0)
	sun.light_energy = 3.0
	sun.light_color = Color("fff0d8")
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 40
	match mood:
		"evening":
			sun.rotation_degrees = Vector3(-9, 60, 0); sun.light_energy = 1.7; sun.light_color = Color("ffb070")
			g.call("sky_zenith", Vector3(.16, .2, .36)); g.call("sky_horizon", Vector3(.4, .3, .26)); g.call("sky_glow", Vector3(.35, .17, .06)); g.call("sky_ground", Vector3(.1, .08, .07)); g.call("air_more", Vector4(1.0, 0, .35, 1))
		"inside":
			sun.visible = false
			g.call("sky_zenith", Vector3(.36, .5, .78)); g.call("air_more", Vector4(1.3, 0, 1, 1))
		"rain":
			sun.visible = false
			g.call("sky_zenith", Vector3(.5, .54, .6)); g.call("sky_horizon", Vector3(.4, .43, .47)); g.call("sky_glow", Vector3.ZERO); g.call("air_more", Vector4(1.0, 1, .7, .4))
	add_child(sun)
	g.call("sun_way", sun.basis.z)
	g.call("sun_split", true)
	var we := WorldEnvironment.new()
	we.environment = Environment.new()
	we.environment.background_mode = Environment.BG_COLOR
	we.environment.background_color = Color("a9bccb") if mood == "day" else Color("6a6460")
	we.environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	add_child(we)
	var floor_ := MeshInstance3D.new()
	floor_.mesh = PlaneMesh.new()
	floor_.mesh.size = Vector2(80, 80)
	var fm := ShaderMaterial.new()
	fm.shader = Shader.new()
	fm.shader.code = "shader_type spatial;\nrender_mode ambient_light_disabled, fog_disabled;\n#include \"res://assets/shaders/estate_light.gdshaderinc\"\nvoid fragment(){ vec3 n=normalize(NORMAL); Lit o = estate(vec3(.16,.14,.12),n,.95,0.,1.,vec3(0.),VERTEX,VIEW,INV_VIEW_MATRIX,0.); ESTATE_DONE(o); }\n#include \"res://assets/shaders/estate_light_pass.gdshaderinc\"\n"
	floor_.material_override = fm
	add_child(floor_)
	var box := AABB()
	var x := 0.0
	for word in args[1].split(","):
		var id := word.get_slice("*", 0)
		for k in (int(word.get_slice("*", 1)) if word.contains("*") else 1):
			var m := EstateSkin.mesh(id)
			if m == null: print("missing ", id); continue
			var b := m.get_aabb()
			var place := Transform3D(Basis.IDENTITY, Vector3(x - b.position.x, 0, 0))
			if "many" in args: EstateSkin.scatter(self, id, [place], 0.0, true)       # as the town does it
			else: EstateSkin.put(self, id, place, 0.0)
			b.position.x = x
			x += b.size.x + gap
			box = b if box.size == Vector3.ZERO else box.merge(b)
	var cam := Camera3D.new()
	add_child(cam)
	cam.fov = 45
	var c := box.get_center()
	var eye := c + Vector3(.35, .35, 1).normalized() * maxf(box.size.x * .75, box.size.y * 1.5 + box.size.z)
	var at := c
	if args.size() > 2 and args[2] != "": var e := args[2].split_floats(","); eye = Vector3(e[0], e[1], e[2])
	if args.size() > 3 and args[3] != "": var e := args[3].split_floats(","); at = Vector3(e[0], e[1], e[2])
	cam.look_at_from_position(eye, at)
	for i in 3: await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(args[0])
	print("SAVED ", args[0], " eye ", eye, " at ", at, " box ", box)
	get_tree().quit()
