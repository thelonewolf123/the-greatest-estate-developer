extends Node
var main
var failed := false
func frames(n: int) -> void:
	for i in n: await get_tree().physics_frame

func shot(id: String) -> void:
	if DisplayServer.get_name() != "headless":
		await RenderingServer.frame_post_draw
		get_viewport().get_texture().get_image().save_png("/private/tmp/fps-"+id+".png")

func check(value: bool, label: String, detail := "") -> void:
	print(("PASS " if value else "FAIL ")+label+(" ("+detail+")" if detail != "" and not value else ""))
	if not value: failed = true

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	Game.use_test_save_root("test_strike")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await frames(12)
	main.menus._start(true)
	await frames(45)
	var p: Player = main.player
	var rig: CameraRig = main.rig
	check(rig.in_eyes() and not p.body.visible and p.shovel.visible,"First person")
	if DisplayServer.get_name() != "headless":
		check(Audio._music_player.playing and Audio._music_player.stream.get_length()>47,"Exploration score")
	await shot("idle")
	for mode in ["first","third"]:
		var ant = main.story._spawn_enemy("wild_ant",p.global_position + rig.forward_flat()*2.4,false)
		ant.set_physics_process(false)
		var hp: float = ant.hp
		var start: Vector3 = p.shovel.wrist.position
		Input.action_press("attack")
		await frames(3)
		Input.action_release("attack")
		check(p.lloyd.current=="ShovelStrike" and ant.hp==hp,mode+" windup")
		await frames(4)
		await shot(mode+"-lift")
		for i in 14:
			if p.struck: break
			await frames(1)
		await get_tree().process_frame
		check(ant.hp<hp and p.shovel.wrist.position.distance_to(start)>.15,mode+" contact", "hp %s->%s moved %.3f" % [hp, ant.hp, p.shovel.wrist.position.distance_to(start)])
		var damaged: float = ant.hp
		await shot(mode+"-hit")
		await frames(30)
		if DisplayServer.get_name() != "headless":
			check(Audio._boss_player.playing and Audio._boss_player.stream.get_length()>47,"Combat score")
		check(ant.hp==damaged and p.lloyd.current=="Idle",mode+" recovery, one hit")
		ant.queue_free()
		Input.action_press("view_mode")
		await frames(2)
		Input.action_release("view_mode")
		await frames(32)
		check(rig.in_eyes()==(mode=="third"),"Camera switch")
	var scout = main.story._spawn_enemy("wild_ant",p.global_position+rig.forward_flat()*2.8,false)
	scout.set_physics_process(false)
	scout._model.rotation.y = atan2(rig.forward_flat().x,rig.forward_flat().z)
	Input.action_press("quiet")
	await frames(5)
	check(p.quiet and not scout._can_see(p),"Quiet rear approach")
	Powers.complete("ondol",true)
	Powers.complete("warrant",true)
	Input.action_press("skill")
	await frames(3)
	Input.action_release("skill")
	check(scout.surveyed_until>Time.get_ticks_msec(),"Survey tags the ant")
	Input.action_press("attack")
	await frames(3)
	Input.action_release("attack")
	await frames(15)
	check(scout.hp<=0,"Rear strike")
	Input.action_release("quiet")
	await frames(22)
	check(absf(scout._model.rotation.z)>1.4,"Ant collapse")
	# Frame the growth gag with its actual subtitle after the combat test.
	await frames(104)
	while main.subtitles.is_busy():
		main.subtitles._next()
	rig.pitch = .1
	var lines := Data.resolve_lines(Data.quests[Data.quest_index("summon")].outro)
	Events.subtitles_requested.emit([lines.back()])
	await frames(57)
	var pet = main.subtitles.panel.stage.get_children().filter(func(n): return n.get("species")=="Ppodong" and n.visible)
	check(pet.size()==1 and pet[0].scale.x>4,"Red seed growth on the correct line")
	await shot("ppodong")
	main.subtitles.skip_scene()
	get_tree().quit(1 if failed else 0)
