extends Node3D
## Plants side by side on plain turf, or (first argument "portraits") the pictures of far trees.
##   xvfb-run -a godot --path godot --rendering-driver opengl3 --audio-driver Dummy res://tools/realism/bench_plants.tscn --resolution 1280x720 -- <out.png> <id,id> [ex,ey,ez] [tx,ty,tz] [scale] [gap]
##   ... res://tools/realism/bench_plants.tscn --resolution 512x512 -- portraits <dir>
func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var we := WorldEnvironment.new()
	we.environment = Environment.new()
	we.environment.background_mode = Environment.BG_COLOR
	we.environment.tonemap_mode = Environment.TONE_MAPPER_LINEAR
	add_child(we)
	var cam := Camera3D.new()
	add_child(cam)
	if args[0] == "portraits":
		get_viewport().transparent_bg = true
		we.environment.background_mode = Environment.BG_CLEAR_COLOR
		RenderingServer.set_default_clear_color(Color(0, 0, 0, 0))
		var mat := Plants.material().duplicate() as ShaderMaterial
		mat.set_shader_parameter("portrait", 1.0)
		cam.projection = Camera3D.PROJECTION_ORTHOGONAL
		for i in Plants.TREES.size():
			var node := Plants.put(self, Plants.TREES[i], Transform3D.IDENTITY, 0.0)
			node.material_override = mat
			var s: float = Plants.PORTRAIT[i]
			cam.size = s
			cam.look_at_from_position(Vector3(0, s * .5, 40), Vector3(0, s * .5, 0))
			for k in 2: await get_tree().process_frame
			await RenderingServer.frame_post_draw
			get_viewport().get_texture().get_image().save_png("%s/%02d.png" % [args[1], i])
			node.free()
		get_tree().quit()
		return
	we.environment.background_color = Color("a9bccb")
	var sun := DirectionalLight3D.new()
	sun.rotation_degrees = Vector3(-42, 38, 0)
	sun.light_energy = 3.0
	sun.light_color = Color("fff0d8")
	sun.shadow_enabled = true
	sun.directional_shadow_max_distance = 60
	add_child(sun)
	RenderingServer.global_shader_parameter_set("sun_way", sun.basis.z)
	var ground := MeshInstance3D.new()
	ground.mesh = PlaneMesh.new()
	ground.mesh.size = Vector2(200, 200)
	var gm := ShaderMaterial.new()
	gm.shader = Shader.new()
	gm.shader.code = "shader_type spatial;\nrender_mode ambient_light_disabled, fog_disabled;\n#include \"res://assets/shaders/estate_light.gdshaderinc\"\n#include \"res://assets/shaders/estate_skin.gdshaderinc\"\nvarying vec3 at; void vertex(){ at = VERTEX; }\nvoid fragment(){ vec3 n=normalize(NORMAL); vec3 c; vec4 r; skin(at.xz/3.0, 14.0, c, r); n=bump(n,VERTEX,at.xz,r.xy); NORMAL=n; Lit o = estate(lin(c),n,.95,0.,r.w,vec3(0.),VERTEX,VIEW,INV_VIEW_MATRIX,0.); ESTATE_DONE(o); }\n#include \"res://assets/shaders/estate_light_pass.gdshaderinc\"\n"
	EstateSkin.dress(gm)
	ground.material_override = gm
	add_child(ground)
	var k := float(args[4]) if args.size() > 4 else 1.0
	var gap := float(args[5]) if args.size() > 5 else .4
	var x := 0.0
	var box := AABB()
	for id in args[1].split(","):
		var b := Plants.mesh(id).get_aabb()
		Plants.put(self, id, Transform3D(Basis().scaled(Vector3.ONE * k), Vector3(x - b.position.x * k, 0, 0)), 0.0, true)
		b = AABB(Vector3(x, 0, b.position.z * k), b.size * k)
		x += b.size.x + gap
		box = b if box.size == Vector3.ZERO else box.merge(b)
	cam.fov = 45
	var c := box.get_center()
	var eye := c + Vector3(.15, .12, 1).normalized() * maxf(box.size.x * .82, box.size.y * 1.45 + box.size.z)
	eye.y = maxf(eye.y, 1.65)
	if args.size() > 2 and args[2] != "": var e := args[2].split_floats(","); eye = Vector3(e[0], e[1], e[2])
	if args.size() > 3 and args[3] != "": var e := args[3].split_floats(","); c = Vector3(e[0], e[1], e[2])
	cam.look_at_from_position(eye, c)
	for i in 3: await get_tree().process_frame
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png(args[0])
	print("SAVED ", args[0], " eye ", eye, " at ", c)
	get_tree().quit()
