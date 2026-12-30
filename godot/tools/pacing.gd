extends Node
## Pacing sheet for the novel: per quest, lines to read, steps to do and the walk from the last place.
##   godot --headless res://tools/pacing.tscn
func f(n: int) -> void:
	for i in n: await get_tree().physics_frame
func _ready() -> void:
	get_tree().root.get_node("Game").use_test_save_root("pacing")
	var main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(30)
	Game.mode = "novel"
	main.menus._start(true)
	await f(30)
	var prev: Vector3 = main.world.place_position("manor")
	var tot_words := 0; var tot_walk := 0.0
	for q in Data.quests:
		var at: Vector3 = main.world.place_position(q.get("at", "manor"))
		var path: PackedVector3Array = main.nav.find_path(prev, at)
		var walk := 0.0
		for i in range(1, path.size()): walk += path[i].distance_to(path[i-1])
		var words := 0; var lines := 0
		for key in ["intro", "outro"]:
			for l in q.get(key, []):
				lines += 1; words += str(l.get("t", l.get("text", ""))).split(" ").size()
		var work := 0
		for w in q.get("work", []): for l in w: work += 1
		var steps: int = q.get("plan", []).size()
		tot_words += words; tot_walk += walk
		print("P %-12s %-6s lines %3d words %4d steps %d work %2d walk %5.0f m  %s" % [q.id, q.type, lines, words, steps, work, walk, q.get("objective", "")])
		prev = at
	print("P total words %d (~%d min reading), walking %.0f m (~%d min at 6 m/s)" % [tot_words, tot_words / 200, tot_walk, int(tot_walk / 6.0 / 60.0)])
	get_tree().quit()
