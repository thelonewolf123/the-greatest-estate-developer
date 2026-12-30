extends Node

func frames(n: int) -> void:
	for i in n: await get_tree().process_frame

func _ready() -> void:
	Game.use_test_save_root("paint_review")
	var main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await frames(8)
	Game.mode = "novel"
	main.menus._start(true)
	await frames(10)
	var wildlife = main.world.get_node("Wildlife")
	var counts := [0,0,0,0]
	var deer
	for animal in wildlife.animals:
		counts[animal.kind] += 1
		if animal.kind == 0 and deer == null: deer = animal
	print("Local wildlife ",counts)
	assert(counts.min() > 0)
	main.daynight.skip_to(12.0)
	main.rig.first_person = false
	var cam := Camera3D.new()
	main.add_child(cam)
	cam.current = true
	cam.fov = 47
	for node in main.get_children():
		if node is CanvasLayer: node.visible = false
	for key in ["manor","arches","deer"]:
		var target: Vector3 = deer.position if key=="deer" else main.world.place_position(key)
		var eye := target + (Vector3(3,1.3,5) if key=="deer" else Vector3(2,5,31) if key=="manor" else Vector3(7,14,17))
		main.player.teleport(target + Vector3(0,1,19))
		cam.position = eye
		cam.look_at(target+Vector3.UP*(7 if key=="arches" else 3 if key=="manor" else 1))
		await frames(16)
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("/private/tmp/estate-"+key+".png")
	wildlife.tick(deer.position,true,5,.016)
	assert(deer.escape > 0)
	print("PASS wildlife flight")
	var group := Node3D.new()
	main.add_child(group)
	group.position = Vector3(0,220,0)
	var floor_mesh := MeshInstance3D.new()
	var platform := BoxMesh.new()
	platform.size = Vector3(17,.2,8)
	floor_mesh.mesh = platform
	floor_mesh.position.y = -.1
	group.add_child(floor_mesh)
	var backdrop := MeshInstance3D.new()
	backdrop.mesh = platform
	backdrop.rotation.x = PI/2
	backdrop.position.z = -1
	group.add_child(backdrop)
	var lineup := ["publican","baron","lloyd","javier","baroness","lender","foreman"]
	for i in lineup.size():
		var id: String = lineup[i]
		var actor := CreatureModel.new()
		group.add_child(actor)
		actor.position.x = (i-3)*.84
		var info: Dictionary = Data.npc(id)
		actor.setup(str(info.get("model","res://assets/models/citizens/lloyd.glb")),float(info.get("height",1.83)),info.get("tint",{}),id in ["lloyd","javier"])
		preload("res://scripts/npc/tailoring.gd").fit(actor,id)
		actor.play("Idle")
	cam.position = group.position+Vector3(0,1.16,6.9)
	cam.fov = 29
	cam.look_at(group.position+Vector3.UP)
	await frames(15)
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("/private/tmp/estate-cast.png")
	get_tree().quit()
