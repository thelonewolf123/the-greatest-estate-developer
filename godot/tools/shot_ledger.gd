extends Node
## Stills of Lloyd's ledger: a townsperson calling him over in the street, and the journal page.
##   godot --rendering-driver opengl3 res://tools/shot_ledger.tscn --resolution 1280x720 -- <outdir>
var main
func f(n: int) -> void:
	for i in n: await get_tree().process_frame
func drive() -> void:
	for i in 300:
		if not main.dialogue.is_open():
			await f(3)
			if not main.dialogue.is_open(): return
		Input.action_press("advance"); await f(2); Input.action_release("advance"); await f(3)
func _ready() -> void:
	var out: String = OS.get_cmdline_user_args()[0]
	get_tree().root.get_node("Game").use_test_save_root("shot_ledger")
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(30)
	Game.mode = "novel"
	main.menus._start(true)
	await f(20)
	get_tree().root.disable_3d = true
	main.story.debug_jump("warrant")
	await f(20); await drive()
	Game.state.time = 10.0
	# Jumping past the prologue leaves its room up until a line clears it: clear it here.
	for c in main.get_children():
		if c is PrologueSet: c._show(false)
	var marta: Node3D
	for n in get_tree().get_nodes_in_group("npcs"):
		if n.npc_id == "marta": marta = n
	var to := Vector3(-1, 0, 1).normalized()
	main.player.teleport(marta.global_position - to * 12.0 + Vector3.UP * .5)
	await f(5)
	main.rig.yaw = atan2(-to.x, -to.z)
	get_tree().root.disable_3d = false
	for i in 400:
		await f(1)
		if marta.bark_text() != "": break
	await f(8)
	print("BARK ", marta.bark_text(), " | ", main.hud._quest_ledger.text)
	get_viewport().get_texture().get_image().save_png(out + "/ledger-street.png")
	main.menus.open_journal()
	await f(20)
	get_viewport().get_texture().get_image().save_png(out + "/ledger-journal.png")
	get_tree().quit()
