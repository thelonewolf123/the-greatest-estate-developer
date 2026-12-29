extends Node3D
# Lineup of Frontera's market extras with their looks (Townsfolk).
#   godot res://tools/shot_townsfolk.tscn -- <out.png> [plain]
func _ready() -> void:
	var args := OS.get_cmdline_user_args()
	var out: String = args[0] if args.size() > 0 else "/tmp/townsfolk.png"
	var plain := "plain" in args
	var env := WorldEnvironment.new(); env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR; env.environment.background_color = Color("#8fb6d8")
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.environment.ambient_light_color = Color(0.42, 0.46, 0.52); env.environment.ambient_light_energy = 0.8; env.environment.tonemap_mode = Environment.TONE_MAPPER_ACES
	add_child(env)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-40, 30, 0); sun.light_energy = 1.1; add_child(sun)
	var ground := MeshInstance3D.new(); var pm := PlaneMesh.new(); pm.size = Vector2(20, 10); ground.mesh = pm
	var gm := StandardMaterial3D.new(); gm.albedo_color = Color("#8a7a62"); ground.material_override = gm; add_child(ground)
	var outfits := [Color("#8e3b2f"), Color("#3f5a77"), Color("#9a7b4f"), Color("#476845")]
	for i in 8:
		var m := CreatureModel.new(); add_child(m)
		if plain:
			m.setup("res://assets/models/citizens/citizen_human.glb", 1.64 + i % 4 * .06, {"Tunic": "=#" + outfits[i % 4].to_html(false)})
		else:
			m.setup("res://assets/models/citizens/citizen_human.glb", 1.64 + i % 4 * .06, Townsfolk.tint(i))
			Townsfolk.accessorize(m, i)
		m.position = Vector3((i - 3.5) * .85, 0, 0)
		m.rotation.y = .35 if i % 2 else -.2
		m.play("Idle")
	var cam := Camera3D.new(); add_child(cam); cam.fov = 45
	cam.position = Vector3(0, 1.6, 6.2); cam.look_at(Vector3(0, 1.0, 0))
	for f in 20: await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png(out)
	get_tree().quit()
