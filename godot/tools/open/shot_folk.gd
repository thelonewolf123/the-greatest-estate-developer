extends Node3D
# Line-up of the townsfolk on plain ground: godot res://tools/open/shot_folk.tscn -- <out.png> [from] [count]
func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	var from := int(a[1]) if a.size() > 1 else 0
	var count := int(a[2]) if a.size() > 2 else 8
	var env := WorldEnvironment.new(); env.environment = Environment.new()
	env.environment.background_mode = Environment.BG_COLOR; env.environment.background_color = Color("9fb4c4")
	env.environment.ambient_light_source = Environment.AMBIENT_SOURCE_COLOR; env.environment.ambient_light_color = Color("c8d4e0"); env.environment.ambient_light_energy = .6
	add_child(env)
	var sun := DirectionalLight3D.new(); sun.rotation_degrees = Vector3(-42, 28, 0); add_child(sun)
	var g := MeshInstance3D.new(); g.mesh = PlaneMesh.new(); (g.mesh as PlaneMesh).size = Vector2(40, 40); g.material_override = FolkBody.mat("7a6a54"); add_child(g)
	var keys := OpenPeople.FOLK.keys().slice(from, from + count)
	for i in keys.size():
		var b := FolkBody.new(); add_child(b)
		b.build(OpenPeople.FOLK[keys[i]].look, OpenPeople.FOLK[keys[i]].has("child"))
		b.position = Vector3((i - (keys.size() - 1) * .5) * .95, 0, 0)
		b.rotation.y = .25 if i % 2 else -.25
		b.play("Walk" if i % 3 == 1 else "Work" if i % 3 == 2 else "Idle")
		if i % 3 == 2: b.hold(["shovel", "hammer", "bucket"][i / 3 % 3])
	var cam := Camera3D.new(); cam.position = Vector3(0, 1.25, float(a[3]) if a.size() > 3 else 5.2); cam.rotation_degrees.x = -5; cam.fov = 50; add_child(cam); cam.make_current()
	for i in 12: await get_tree().process_frame
	get_viewport().get_texture().get_image().save_png(a[0] if a.size() else "/tmp/folk.png")
	get_tree().quit()
