extends Node
## Quick stills of chapter 1's bedside conversation and the hallway scene,
## for checking the conversation camera.
##   godot --rendering-driver opengl3 res://tools/shot_talk.tscn --resolution 1280x720 -- <outdir>
var out := "/tmp"; var main
func f(n: int) -> void:
	for i in n: await get_tree().process_frame
func shot(name: String) -> void:
	await f(3)
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [out, name])
	print("SHOT ", name)
func line_text() -> String:
	return str(main.dialogue._body.get_parsed_text()) if main.dialogue.is_open() else ""
func until(needle: String, guard := 80) -> void:
	for i in guard:
		if needle in line_text(): await f(40); return
		if main.dialogue.is_open():
			Input.action_press("advance"); await f(2); Input.action_release("advance")
		await f(6)
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var args := OS.get_cmdline_user_args()
	out = args[0] if args.size() > 0 else out
	get_tree().root.get_node("Game").use_test_save_root("shot_talk")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(30)
	Game.mode = "novel"
	main.menus._start(true)
	await f(20)
	main.story.debug_jump("road")
	await until("Silver hair", 120)
	await shot("talk-1-bedside")
	await until("buffalo horn")
	await shot("talk-2-damage")
	main.story.debug_jump("hall")
	var mother = get_tree().get_nodes_in_group("npcs").filter(func(n): return n.npc_id == "baroness")
	if not mother.is_empty():
		await f(20)
		main.player.teleport(mother[0].global_position + Vector3(0, .6, 2.4))
		await until("drink again", 120)
		await shot("talk-3-baroness")
	get_tree().quit()
