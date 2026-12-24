extends Node
# Save / continue: play to chapter 3, save, rebuild the game from the title with Continue.
var G; var main
func f(n: int) -> void:
	for i in n: await get_tree().physics_frame
func boot() -> void:
	if main: main.queue_free(); await f(5)
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(20)
func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	G = get_tree().root.get_node("Game")
	get_tree().root.get_node("Game").use_test_save_root("test_save")
	await boot()
	main.menus._start(true)
	await f(10)
	main.story.debug_jump("letters")
	G.state.built = ["hearth"]; G.add_resources({"wood": 33})
	Powers.restore({})
	Powers.upgrade("survey")
	main.player.teleport(Vector3(12, G.height_at(12, 9) + 1, 9))
	await f(30)
	G.save()
	var before := {"q": G.state.quest_index, "built": G.state.built.duplicate(), "wood": G.state.resources.wood, "powers": G.state.powers.duplicate(true), "pos": main.player.global_position}
	G.reset()
	get_tree().paused = false
	await boot()
	print("S title has Continue: ", G.has_save())
	main.menus._start(false)
	await f(30)
	var after := {"q": G.state.quest_index, "built": G.state.built, "wood": G.state.resources.wood, "powers": G.state.powers, "pos": main.player.global_position}
	print("S before ", before)
	print("S after  ", after)
	var ok: bool = before.powers.rp == after.powers.rp and Powers.rank("survey")==2 and G.state.skills.summon and before.q == after.q and before.wood == after.wood and before.pos.distance_to(after.pos) < 2.0
	print("S quest=", main.story.current().get("id"), " ok=", ok)
	get_tree().quit(0 if ok else 1)
