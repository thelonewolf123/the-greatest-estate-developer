extends Node
## Stills of the novel's opening inside the game.
##   godot --rendering-driver opengl3 res://tools/shot_novel.tscn --resolution 1280x720 -- <outdir>
var out := "/tmp"; var main
func f(n: int) -> void:
	for i in n: await get_tree().process_frame
func adv() -> void:
	Input.action_press("advance"); await f(2); Input.action_release("advance"); await f(5)
func shot(name: String) -> void:
	await f(3)
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out, name])
	print("SHOT ", name)
func line_text() -> String:
	return str(main.dialogue._body.get_parsed_text()) if main.dialogue.is_open() else ""
## Advance the dialogue until a line containing `needle` shows (or it closes).
func until(needle: String, guard := 80) -> void:
	for i in guard:
		if not main.dialogue.is_open(): return
		var btns = main.dialogue.find_children("*", "Button", true, false).filter(func(b): return b.is_visible_in_tree())
		if needle in line_text(): await f(25); return
		if btns.size() > 0: btns[1 if btns.size() > 1 else 0].emit_signal("pressed"); await f(8); continue
		await adv()
func work_step() -> void:
	main.player.teleport(main.story.work_point() + Vector3.UP * .25)
	for i in 40:
		if Sim.world.flags.estate.remaining <= 0: break
		await f(5)
	await f(6)
	Input.action_press("stake"); await f(3); Input.action_release("stake"); await f(10)
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var args := OS.get_cmdline_user_args()
	out = args[0] if args.size() > 0 else out
	get_tree().root.get_node("Game").use_test_save_root("shot_novel")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(30)
	Game.mode = "novel"
	main.menus._start(true)
	for i in 300:
		if main.dialogue.is_open(): break
		await f(1)
	await f(40)
	await shot("game-01-seoul")
	await until("red seizure sticker")
	await shot("game-02-sticker")
	await until("Knight of Blood and Iron:")
	await shot("game-03-novel")
	await until("opens the comments")
	await shot("game-04-comment")
	await until("Relationship Point")
	await f(30)
	await shot("game-05-system")
	await until("Silver hair")
	await shot("game-06-javier")
	await until("zzz-never")
	for i in 120:
		if main.story._ready_id == "road": break
		await f(2)
	await f(20)
	await shot("game-07-room")
	for k in 3: await work_step()
	await f(30)
	await shot("game-08-notices")
	await work_step()
	await f(30)
	await shot("game-09-mirror")
	for i in 200:
		if main.dialogue.is_open(): break
		await f(2)
	await until("fundraising")
	await shot("game-10-fundraising")
	await until("zzz-never")
	for i in 200:
		if main.story.current().get("id") == "hall": break
		await f(2)
	var mother = get_tree().get_nodes_in_group("npcs").filter(func(n): return n.npc_id == "baroness")
	if not mother.is_empty():
		main.player.teleport(mother[0].global_position + Vector3(0, .6, 2.2))
		for i in 200:
			if main.dialogue.is_open(): break
			await f(2)
		await until("drink again")
		await shot("game-11-baroness")
	get_tree().quit()
