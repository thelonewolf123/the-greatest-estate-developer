extends Node
## Every step of every construction must change what stands there. Walks each project quest
## through its stages and strokes and compares what project_sites.gd draws.
##   godot --headless --path godot res://tools/check_works.tscn
func f(n: int) -> void:
	for i in n: await get_tree().process_frame

func _look(ground: Node3D) -> String:
	var out := PackedStringArray()
	for root in ground.get_children():
		for n in root.find_children("*", "GeometryInstance3D", true, false):
			var mesh: Mesh = n.mesh if n is MeshInstance3D else (n.multimesh.mesh if n is MultiMeshInstance3D and n.multimesh else null)
			out.append("%s:%s:%s:%d" % [root.name, mesh.resource_path.get_file() if mesh else "", n.position.snappedf(.01), n.multimesh.instance_count if n is MultiMeshInstance3D and n.multimesh else 1])
	return "\n".join(out)

func _ready() -> void:
	Game.use_test_save_root("check_works")
	var main: Node = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(20)
	Game.mode = "novel"
	main.menus._start(true)
	await f(30)
	var sites: Node3D = main.get_node("EstateProjects")
	main.story.set_physics_process(false)
	var e: Dictionary = Sim.world.flags.estate
	var same := 0
	var was := ""
	for i in Data.quests.size():
		var q: Dictionary = Data.quests[i]
		if q.type == "project":
			Game.state.quest_index = i
			var plan: Array = Game.Estate.plan(q.id)
			for stage in plan.size():
				var strokes := int(plan[stage][3]) if plan[stage].size() > 3 else 1
				for count in strokes:
					e.stage = stage
					e.count = count
					sites.previous = ""
					await f(2)
					var now := _look(sites.ground)
					var how := "new" if now != was else "SAME"
					if now == was and stage + count > 0: same += 1
					was = now
					print("W %-12s step %d/%d stroke %d  %s  %d things  %s" % [q.id, stage + 1, plan.size(), count, how, now.count("\n") + 1, str(plan[stage][1]).left(50)])
		e.done[q.id] = true
		e.stage = 0
		e.count = 0
	print("W done, steps that look the same as the one before: ", same)
	get_tree().quit(0)
