extends World
## The sky and its light alone: open ground, a pond, a few plain shapes. About 6 s for four pictures.
##   gd.sh res://tools/realism/shot_sky.tscn --resolution 960x540 -- <outdir> <hour,hour,...> [yaw,yaw] [pitch] [rain] [fov] [nopond|bank]
func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	Game.world = self
	water_level = -.35
	half = 300; size = 2; step = 600
	_build_lighting()
	if args.size() < 7 or args[6] != "nopond": _build_water()
	var ground := SurfaceTool.new()
	ground.begin(Mesh.PRIMITIVE_TRIANGLES)
	var n := 120
	for j in n + 1:
		for i in n + 1:
			var x := (i - n * .5) * 1.5
			var z := (j - n * .5) * 1.5
			var y := -2.6 * smoothstep(5.0, 13.0, z) * smoothstep(62.0, 40.0, z) + .15 * sin(x * .3) * sin(z * .4) + 7.0 * smoothstep(62.0, 88.0, absf(z)) + 6.0 * smoothstep(60.0, 88.0, absf(x))
			ground.add_vertex(Vector3(x, y, z))
	for j in n:
		for i in n:
			var a := j * (n + 1) + i
			for k in [a, a + 1, a + n + 1, a + 1, a + n + 2, a + n + 1]: ground.add_index(k)
	ground.generate_normals()
	var g := MeshInstance3D.new()
	g.mesh = ground.commit()
	var fm := ShaderMaterial.new()
	fm.shader = Shader.new()
	fm.shader.code = "shader_type spatial;\nrender_mode ambient_light_disabled, fog_disabled;\n#include \"res://assets/shaders/estate_light.gdshaderinc\"\nvarying vec3 w;\nvoid vertex(){ w=(MODEL_MATRIX*vec4(VERTEX,1.)).xyz; }\nvoid fragment(){ vec3 n=normalize(NORMAL); float s=fract(sin(dot(floor(w.xz*5.),vec2(12.9,78.2)))*43758.5); vec3 c=mix(vec3(.085,.105,.035),vec3(.15,.12,.07),smoothstep(.2,-.3,w.y))*(.8+.4*s); NORMAL=n; Lit o=estate(c,n,.9,0.,1.,vec3(0.),VERTEX,VIEW,INV_VIEW_MATRIX,0.); ESTATE_DONE(o); }\n#include \"res://assets/shaders/estate_light_pass.gdshaderinc\"\n"
	g.material_override = fm
	add_child(g)
	g.create_trimesh_collision()
	var tones := [Vector4(.55, .52, .46, .9), Vector4(.16, .10, .06, .8), Vector4(.3, .29, .27, .95), Vector4(.8, .78, .74, .25), Vector4(.35, .10, .06, .85)]
	for i in 9:
		var m := MeshInstance3D.new()
		var t: Vector4 = tones[i % 5]
		if i % 3 == 2:
			m.mesh = SphereMesh.new()
			m.scale = Vector3.ONE * 1.6
		else:
			m.mesh = BoxMesh.new()
			m.mesh.size = Vector3(1.4, 2.2 + i % 4, 1.2)
		var bm := ShaderMaterial.new()
		bm.shader = Shader.new()
		bm.shader.code = "shader_type spatial;\nrender_mode ambient_light_disabled, fog_disabled;\n#include \"res://assets/shaders/estate_light.gdshaderinc\"\nuniform vec4 c;\nvoid fragment(){ vec3 n=normalize(NORMAL); NORMAL=n; Lit o=estate(c.rgb,n,c.a,0.,1.,vec3(0.),VERTEX,VIEW,INV_VIEW_MATRIX,0.); ESTATE_DONE(o); }\n#include \"res://assets/shaders/estate_light_pass.gdshaderinc\"\n"
		bm.set_shader_parameter("c", t)
		m.material_override = bm
		add_child(m)
		var a := i * TAU / 9.0
		m.position = Vector3(sin(a) * 13, .9, cos(a) * 13 - 9)
	var dn := DayNight.new()
	dn.paused = true
	add_child(dn)
	var cam := Camera3D.new()
	add_child(cam)
	cam.current = true
	cam.far = 900
	cam.fov = float(args[5]) if args.size() > 5 else 62.0
	var wet := WeatherView.new()
	add_child(wet)
	wet.set_process(false)
	var yaws: PackedStringArray = args[2].split(",") if args.size() > 2 else PackedStringArray(["0"])
	for h in args[1].split(","):
		dn.debug_set(float(h), float(args[4]) if args.size() > 4 else 0.0)
		for y in yaws:
			cam.position = Vector3(0, 1.45, 6.5) if args.size() > 6 and args[6] == "bank" else Vector3(0, 1.7, -9)
			# "s" looks towards the sun, "s+90" a quarter turn from it
			var yaw := deg_to_rad(float(y.trim_prefix("s")))
			if y.begins_with("s"): yaw += atan2(-sin(deg_to_rad(35 + float(h) * 7)), -cos(deg_to_rad(35 + float(h) * 7)))
			cam.rotation = Vector3(deg_to_rad(float(args[3]) if args.size() > 3 else 12.0), yaw, 0)
			for i in 3: await get_tree().process_frame
			if dn.overcast > 0:
				await get_tree().physics_frame
				wet._amount = 1.0
				for i in 14:
					wet.show_rain(true, .02)
				await get_tree().process_frame
			await RenderingServer.frame_post_draw
			var name_ := "%s/sky_%s_%s%s.png" % [args[0], h, y, "_rain" if dn.overcast > 0 else ""]
			get_viewport().get_texture().get_image().save_png(name_)
			print("SAVED ", name_)
	get_tree().quit()
