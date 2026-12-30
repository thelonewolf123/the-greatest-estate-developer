extends "res://tools/open/play_open.gd"
# The open world's own screens with nothing but a controller: title, talk,
# drawing table, pocket book, sword. Prints one line per check.

var bad_checks := 0

func check(good: bool, what: String) -> void:
	print(("PASS " if good else "FAIL ") + what)
	if not good: bad_checks += 1
func pad(btn: int) -> void:
	for down in [true, false]:
		var e := InputEventJoypadButton.new()
		e.button_index = btn
		e.pressed = down
		e.pressure = 1.0 if down else 0.0
		Input.parse_input_event(e)
		await pf(3)
func trigger(axis: int, v: float) -> void:
	var e := InputEventJoypadMotion.new()
	e.axis = axis
	e.axis_value = v
	Input.parse_input_event(e)
	await pf(2)
func focused() -> String:
	var c := get_viewport().gui_get_focus_owner()
	return (c as Button).text if c is Button else str(c)
func talk_through() -> void:
	var n := 0
	while main.dialogue.is_open() and n < 200:
		await pad(JOY_BUTTON_A); await pf(6); n += 1
	check(not main.dialogue.is_open(), "A walks through a conversation, choices and all (%d presses)" % n)

func _ready() -> void:
	until = "none"
	if not await boot(): return
	await pf(30)
	await talk_through()
	check(Inputs.mode == "gamepad" and S.objective().contains("left stick"), "the first hint talks about the stick (%s)" % S.objective().get_slice("\n", 1))
	# --- the drawing table
	for f in ["void", "joist", "nest", "nest_cleared"]: S.st().facts[f] = true
	S.st().flags["met_javier"] = true
	S.st().cash = 200
	S.go("floor_draw")
	await pf(10)
	S.board.open("floor")
	await pf(6)
	var start: Dictionary = S.board.design.duplicate()
	check(get_viewport().gui_get_focus_owner() is Button, "the drawing table has focus on '%s'" % focused())
	await pad(JOY_BUTTON_DPAD_RIGHT); await pad(JOY_BUTTON_A)
	await pad(JOY_BUTTON_DPAD_DOWN); await pad(JOY_BUTTON_A)
	check(S.board.is_open() and S.board.design != start, "D-pad and A change the drawing (%s)" % str(S.board.design))
	await pad(JOY_BUTTON_B)
	check(not S.board.is_open() and not get_tree().paused, "B puts the pencil down")
	S.board.open("floor")
	S.board.design = designs.floor.duplicate(); S.board._refresh()
	await pf(4)
	var seen := []
	for i in 14:
		if focused() == S.board._sign.text: break
		seen.append(focused()); await pad(JOY_BUTTON_DPAD_DOWN if i < 9 else JOY_BUTTON_DPAD_RIGHT)
	check(focused() == S.board._sign.text, "the line to sign on can be reached (via %s)" % ", ".join(seen))
	await pad(JOY_BUTTON_A); await pf(10)
	check(str(S.st().step) == "floor_deal", "A signs it (%s)" % S.st().step)
	await talk_through()
	# --- the pocket book
	await pad(JOY_BUTTON_DPAD_UP); await pf(6)
	var book: OpenBook = get_tree().get_first_node_in_group("open_book")
	check(book.is_open() and focused() == "Notebook", "D-pad up opens the book (%s)" % focused())
	for want in ["Accounts", "Crew", "People"]:
		await pad(JOY_BUTTON_DPAD_RIGHT); await pad(JOY_BUTTON_A); await pf(4)
		check(focused() == want, "right and A turn to %s (%s)" % [want, focused()])
	await pad(JOY_BUTTON_B); await pf(6)
	check(not book.is_open() and not get_tree().paused, "B shuts the book")
	# --- the sword
	p.teleport(Vector3(-20, 6.3, 32)); await pf(20)
	for g in S.side.spawn_gravelbacks(Vector3(-20, 6, 37), 1, "", false): g._set_state(Enemy.State.ALERT)
	await pf(30)
	check(S.fight.hint().contains("LT") and S.fight.hint().contains("RT"), "the fight hint shows pad buttons (%s)" % S.fight.hint())
	await trigger(JOY_AXIS_TRIGGER_LEFT, 1.0); await pf(6)
	check(S.fight.guard, "left trigger guards")
	await trigger(JOY_AXIS_TRIGGER_LEFT, 0.0); await pf(4)
	await trigger(JOY_AXIS_TRIGGER_RIGHT, 1.0); await pf(3)
	check(S.fight.busy(), "right trigger cuts")
	await trigger(JOY_AXIS_TRIGGER_RIGHT, 0.0); await pf(50)
	var mana: float = G.state.mana
	await pad(JOY_BUTTON_B)
	check(G.state.mana < mana, "B dodges")
	print("RESULT fails=%d" % bad_checks)
	for f in DirAccess.get_files_at(slot.get_base_dir()): DirAccess.remove_absolute(slot.get_base_dir() + "/" + f)
	get_tree().quit(1 if bad_checks else 0)
