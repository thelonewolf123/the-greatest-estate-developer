extends Node
var main
var player: Player
var failed := false

func frames(count: int) -> void:
	for i in count: await get_tree().physics_frame

func check(ok: bool, label: String) -> void:
	print(("PASS " if ok else "FAIL ")+label)
	if not ok: failed = true

func shot(id: String, pos: Vector3, yaw := 0.0, pitch := 0.0) -> void:
	if DisplayServer.get_name()=="headless": return
	player.teleport(pos)
	main.rig.yaw = yaw
	main.rig.pitch = pitch
	await frames(5)
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("/private/tmp/city-"+id+".png")

func walk(start: Vector3, distance: float, height: float, label: String) -> void:
	player.teleport(start)
	main.rig.yaw = 0
	await frames(15)
	Input.action_press("move_forward")
	await frames(ceili(distance*8)+(16 if height>8 else 4))
	Input.action_release("move_forward")
	await frames(10)
	check(player.global_position.z < start.z-distance+.8 and absf(player.global_position.y-height)<.45,label+" "+str(player.global_position))

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Game.use_test_save_root("test_city")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await frames(12)
	main.menus._start(true)
	player = main.player
	await frames(24)
	main.daynight.skip_to(11.0)
	var space := player.get_world_3d().direct_space_state
	var blocked := []
	for b in main.world.meta.buildings:
		var center := Vector3(b[1],Game.height_at(b[1],b[2])+1.1,b[2])
		var out := Vector3.BACK.rotated(Vector3.UP,float(b[5] if b.size()>5 else 0)*PI/2)
		var q := PhysicsRayQueryParameters3D.create(center+out*(float(b[4])/2+1.3),center,1)
		if not space.intersect_ray(q).is_empty(): blocked.append([b[0],b[1],b[2]])
	check(blocked.is_empty(),"Entrance paths, blocked "+str(blocked))
	main.hud.hide()
	main.subtitles.hide()
	player.shovel.set_process(false)
	for node in player.shovel.get_children(): node.hide()
	await shot("gate",Vector3(-48,6.1,106),0,.19)
	await shot("street",Vector3(-48,6.1,71),0,.11)
	await shot("market",Vector3(-48,6.1,30),0,.13)
	await shot("bar",Vector3(-48,6.1,8),0,.035)
	await shot("manor",Vector3(22,6.1,-53),0,.17)
	await shot("hall",Vector3(22,6.1,-87),0,.06)
	await shot("gallery",Vector3(23,9.7,-105),PI,-.12)
	await shot("home",Vector3(-61,6.1,36),PI/2,-.08)
	if DisplayServer.get_name() != "headless":
		player.teleport(Vector3(-1,168,58))
		main.rig.yaw = 0
		main.rig.pitch = -1.13
		await frames(3)
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("/private/tmp/city-plan.png")
		main.menus.open_journal()
		main.menus._show_city()
		await frames(4)
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("/private/tmp/city-journal.png")
	else:
		await walk(Vector3(-48,6.1,99),18,6,"South gate")
		await walk(Vector3(-48,6.1,15),10,6,"Tavern door")
		await walk(Vector3(-56.24,6.1,7.5),11.4,9.6,"Tavern stairs")
		await descend("Tavern")
		await walk(Vector3(22,6.1,-78),15,6,"Manor door")
		await walk(Vector3(3.76,6.1,-93.5),11.5,9.6,"Manor stairs")
		await descend("Manor")
	get_tree().quit(1 if failed else 0)

func descend(label: String) -> void:
	Input.action_press("move_back")
	await frames(103)
	Input.action_release("move_back")
	await frames(16)
	check(absf(player.global_position.y-6)<.1,label+" descent "+str(player.global_position))
