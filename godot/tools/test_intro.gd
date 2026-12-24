extends Node
var G; var E; var main; var fails := 0; var first_lines: Array = []
func f(n: int) -> void:
	for i in n: await get_tree().physics_frame
func tap(a: String) -> void:
	Input.action_press(a); await f(2); Input.action_release(a); await f(2)
func check(ok: bool, what: String) -> void:
	print(("PASS " if ok else "FAIL ") + what)
	if not ok: fails += 1
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	G = get_tree().root.get_node("Game"); E = get_tree().root.get_node("Events")
	G.use_test_save_root("test_intro")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(20)
	E.subtitles_requested.connect(func(lines): if first_lines.is_empty(): first_lines = lines.duplicate())
	main.menus._start(true)
	await f(30)
	check(main.player.lloyd.has_anim("Run") and main.player.lloyd.has_anim("Idle"), "Lloyd rig loaded")
	check(main.story._find_npc("javier") != null, "Javier is present")
	check(G.state.skills == {"shovel":true}, "Only the shovel is available initially")
	check(not G.state.has("forms") and not G.state.has("organs"), "No legacy abilities")
	check(not first_lines.is_empty() and first_lines[0].text.contains("Suho Kim") and main.story.current().id == "pub" and not main.player.input_locked, "Road opening continues while walking to the pub")
	main.menus.open_journal()
	main.menus._toggle_system()
	check(main.menus._powers_panel.visible and not main.menus._journal_map.visible, "System panel opens")
	main.menus._on_people_toggle()
	check(not main.menus._powers_panel.visible and main.menus._journal_people.visible, "Estate replaces System")
	main.menus.close_journal()
	get_tree().quit(1 if fails else 0)
