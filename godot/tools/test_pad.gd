extends Node
# Controller-only menus and on-site construction prompts.
var G; var main; var fails := 0
func f(n: int) -> void:
	for i in n: await get_tree().process_frame
func check(ok: bool, what: String) -> void:
	print(("PASS " if ok else "FAIL ") + what)
	if not ok: fails += 1
func pad(btn: int) -> void:
	var e := InputEventJoypadButton.new(); e.button_index = btn; e.pressed = true; e.pressure = 1.0
	Input.parse_input_event(e); await f(3)
	var r := InputEventJoypadButton.new(); r.button_index = btn; r.pressed = false
	Input.parse_input_event(r); await f(3)
func focused() -> String:
	var c := get_viewport().gui_get_focus_owner()
	return (c as Button).text if c is Button else str(c)
func _wipe(path: String) -> void:
	var d := DirAccess.open(path)
	if d == null: return
	for sub in d.get_directories(): _wipe(path + "/" + sub); d.remove(sub)
	for file in d.get_files(): d.remove(file)

func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	G = get_tree().root.get_node("Game")
	G.use_test_save_root("test_pad")
	_wipe("user://test_saves/test_pad")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(30)

	# --- A: title screen on the pad ------------------------------------------
	check(main.menus.is_open() and focused() == "New Game", "A title has pad focus on New Game (%s)" % focused())
	await pad(JOY_BUTTON_DPAD_DOWN)
	var second := focused()
	await pad(JOY_BUTTON_DPAD_UP)
	check(second != "New Game" and focused() == "New Game", "A D-pad moves through the title buttons")
	await pad(JOY_BUTTON_DPAD_DOWN)
	check(focused() == "Season One", "A the linear campaign is one press down (%s)" % focused())
	await pad(JOY_BUTTON_A)
	await f(20)
	check(not main.menus.is_open() and G.mode == "season", "A pad A starts Season One")
	check(Inputs.mode == "gamepad", "A input mode switched to gamepad")
	for i in 900:
		if main.dialogue.is_open(): break
		await f(1)
	var n := 0
	while main.dialogue.is_open() and n < 120:
		await pad(JOY_BUTTON_A); await f(4); n += 1
	check(not main.dialogue.is_open(), "A pad A advances the whole Prologue (%d presses)" % n)
	await f(30)
	while main.dialogue.is_open():
		await pad(JOY_BUTTON_A); await f(4)

	await pad(JOY_BUTTON_START)
	check(main.menus._vis(main.menus._pause) and get_tree().paused and focused() == "Resume", "B Start opens pause")
	for i in 2: await pad(JOY_BUTTON_DPAD_DOWN)
	check(focused() == "Settings", "B D-pad reaches Settings (%s)" % focused())
	await pad(JOY_BUTTON_A); await f(4)
	check(main.menus._vis(main.menus._settings_panel), "B pad A opens Settings")
	var sf: Control = get_viewport().gui_get_focus_owner()
	check(sf != null and main.menus._settings_panel.is_ancestor_of(sf), "B Settings has pad focus (%s)" % sf)
	if sf is HSlider:
		var before: float = sf.value
		await pad(JOY_BUTTON_DPAD_RIGHT)
		check(sf.value != before, "B D-pad right changes the focused slider")
	await pad(JOY_BUTTON_B); await f(4)
	check(main.menus._vis(main.menus._pause), "B pad B walks back to pause")
	await pad(JOY_BUTTON_B); await f(4)
	check(not main.menus.is_open() and not get_tree().paused, "B pad B resumes play")

	main.story.debug_jump("contract")
	main.player.teleport(main.story.work_point()+Vector3.UP*.25)
	await f(20)
	check(main.hud._quest_objective.text.contains("D-Pad Right"),"Controller shows the contract control")
	await pad(JOY_BUTTON_DPAD_RIGHT)
	await f(20)
	check(main.story.current().id == "ondol","D-pad signs the contract in the tavern")
	print("RESULT fails=%d" % fails)
	get_tree().quit(1 if fails > 0 else 0)
