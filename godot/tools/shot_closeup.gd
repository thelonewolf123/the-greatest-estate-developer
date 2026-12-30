extends Node3D
# Close-up of a cast model: face, hands and a walk frame, for model polish.
#   godot res://tools/shot_closeup.tscn -- <res .glb> <out.png> [anim] [time]
func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var path: String = args[0]
	var out: String = args[1]
	var anim: String = args[2] if args.size() > 2 else "Idle"
	var mark: String = args[3] if args.size() > 3 else ""   # material to paint red
	var frame: String = args[4] if args.size() > 4 else ""   # hip | shoulder
	var env := WorldEnvironment.new(); env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR; env.environment.background_color = Color("#8fb6d8")
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.environment.ambient_light_color = Color(0.42, 0.46, 0.52); env.environment.ambient_light_energy = 0.8; env.environment.tonemap_mode = Environment.TONE_MAPPER_ACES
	add_child(env)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-35, 25, 0); sun.light_energy = 1.1; add_child(sun)
	var views := [[Vector3(0, 1.62, .75), Vector3(0, 1.6, 0)], [Vector3(.55, 1.0, .6), Vector3(.2, .95, 0)], [Vector3(1.6, 1.0, 2.2), Vector3(0, .9, 0)]]
	var img := Image.create(1920, 640, false, Image.FORMAT_RGBA8)
	var m := CreatureModel.new(); add_child(m); m.setup(path, 1.83, {}, mark == "")
	if mark != "": m._tint(m._instance, {mark: "=#ff2020"})
	if frame == "shoulder":
		views = [[Vector3(.75, 1.35, .45), Vector3(.18, 1.3, 0)], [Vector3(.45, 1.45, -.6), Vector3(.18, 1.3, 0)], [Vector3(0, 1.35, .8), Vector3(0, 1.3, 0)]]
	elif frame == "hip":
		views = [[Vector3(0, 1.0, 1.1), Vector3(0, .95, 0)], [Vector3(.8, 1.0, .8), Vector3(0, .95, 0)], [Vector3(-.8, 1.0, .8), Vector3(0, .95, 0)]]
	m.play(anim)
	var cam := Camera3D.new(); add_child(cam); cam.fov = 40
	for i in views.size():
		cam.position = views[i][0]; cam.look_at(views[i][1])
		for f in 12: await get_tree().process_frame
		var shot := get_viewport().get_texture().get_image()
		var side := mini(shot.get_width(),shot.get_height())
		shot = shot.get_region(Rect2i((shot.get_width()-side)/2,(shot.get_height()-side)/2,side,side))
		shot.resize(640,640,Image.INTERPOLATE_LANCZOS)
		img.blit_rect(shot, Rect2i(0, 0, 640, 640), Vector2i(640 * i, 0))
	img.save_png(out)
	get_tree().quit()
