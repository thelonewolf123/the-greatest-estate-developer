extends Node3D
# First-person hands and shovel on a plain backdrop, fast to render.
#   xvfb-run godot --path . --rendering-driver opengl3 res://tools/shot_hands.tscn -- <outdir>
var out := "/tmp/hands"
func f(n: int) -> void:
	for i in n: await get_tree().process_frame
func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	if args.size() > 0: out = args[0]
	DirAccess.make_dir_recursive_absolute(out)
	var env := WorldEnvironment.new()
	var e := Environment.new()
	e.background_mode = Environment.BG_COLOR
	e.background_color = Color("8a6a4c")
	e.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR
	e.ambient_light_color = Color("c9b49a")
	e.ambient_light_energy = .7
	env.environment = e
	add_child(env)
	var sun := DirectionalLight3D.new()
	sun.rotation = Vector3(-.9, .6, 0)
	sun.light_energy = 1.2
	add_child(sun)
	var floor := MeshInstance3D.new()
	var pm := PlaneMesh.new(); pm.size = Vector2(20, 20)
	floor.mesh = pm; floor.position = Vector3(0, -1.64, 0)
	var fm := StandardMaterial3D.new(); fm.albedo_color = Color("a65a33"); floor.material_override = fm
	add_child(floor)
	var cam := Camera3D.new(); cam.fov = 74; cam.near = .05; cam.current = true
	add_child(cam)
	cam.rotation.x = -.35
	var sh = preload("res://scripts/player/shovel.gd").new()
	cam.add_child(sh)
	sh.build()
	if args.size() > 2:
		var v := args[1].split(","); var r := args[2].split(",")
		sh.rest_pos = Vector3(float(v[0]), float(v[1]), float(v[2]))
		sh.rest_dir = Vector3(float(r[0]), float(r[1]), float(r[2]))
	if args.size() > 3: sh.rest_roll = float(args[3])
	for ph in [0.0, 0.2, 0.42, 0.7]:
		sh.pose_raw(ph, 0.0, 0.016)
		await f(6)
		get_viewport().get_texture().get_image().save_png("%s/hands_%02d.png" % [out, int(ph * 100)])
	get_tree().quit()
