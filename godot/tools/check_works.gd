extends Node
## Every step of every construction must change what stands there, near where the player stands.
## Walks each project quest stroke by stroke and compares what project_sites.gd draws before and
## after each: "new", with how far from the marker the nearest change is, or "SAME".
##   godot --headless --path godot res://tools/check_works.tscn
## (Without a display Godot forgets where scattered things stand and counts them all at the site's middle;
## under xvfb-run with --rendering-driver opengl3 the metres are true. Nothing is drawn either way.)
const NEAR := 8.0

func f(n: int) -> void:
	for i in n: await get_tree().process_frame


## Everything drawn, one line a thing, with where in the world it is.
func _look(ground: Node3D) -> Dictionary:
	var out := {}
	for root in ground.get_children():
		if root.is_queued_for_deletion(): continue
		for n in root.find_children("*", "GeometryInstance3D", true, false):
			var mesh: Mesh = n.mesh if n is MeshInstance3D else (n.multimesh.mesh if n is MultiMeshInstance3D and n.multimesh else null)
			var id := mesh.resource_path.get_file() if mesh else str(n.get_class())
			var glow: String = n.material_override.shader.resource_path.get_file() if n.material_override is ShaderMaterial and n.material_override.shader else ""
			var places: Array = [Transform3D.IDENTITY]
			if n is MultiMeshInstance3D and n.multimesh: places = range(n.multimesh.instance_count).map(func(i: int) -> Transform3D: return n.multimesh.get_instance_transform(i))
			for at: Transform3D in places:
				var box: AABB = n.global_transform * at * (mesh.get_aabb() if mesh else AABB(Vector3.ZERO, Vector3.ONE * .1))
				out["%s|%s|%s|%s|%d" % [root.name, id, glow, box.position.snappedf(.01), places.size() if DisplayServer.get_name() == "headless" else 0]] = box
	return out


## Metres from a spot to the nearest thing that is in one picture and not in the other.
func _nearest(a: Dictionary, b: Dictionary, at: Vector3) -> float:
	var best := INF
	for pair: Array in [[a, b], [b, a]]:
		for key: String in pair[0]:
			if pair[1].has(key): continue
			var box: AABB = pair[0][key]
			var p := at.clamp(box.position, box.end)
			best = minf(best, Vector2(p.x - at.x, p.z - at.z).length())
	return best


func _ready() -> void:
	get_viewport().disable_3d = true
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
	var shut := 0
	var body := CapsuleShape3D.new()
	body.radius = .32
	body.height = 1.3
	var ask := PhysicsShapeQueryParameters3D.new()
	ask.shape = body
	ask.collision_mask = 1
	var far := 0
	for i in Data.quests.size():
		var q: Dictionary = Data.quests[i]
		if q.type == "project":
			Game.state.quest_index = i
			var plan: Array = Game.Estate.plan(q.id)
			e.stage = 0
			e.count = 0
			sites.previous = ""
			await f(2)
			var was := _look(sites.ground)
			for stage in plan.size():
				var strokes: int = Game.Estate.step_count(plan[stage])
				for count in strokes:
					var off: Vector2 = Game.Estate.step_offset(q.id, plan[stage], count)
					var spot: Vector3 = Game.world.place_position(q.at) + Vector3(off.x, 0, off.y)
					await get_tree().physics_frame
					await get_tree().physics_frame
					ask.transform.origin = Vector3(spot.x, Game.height_at(spot.x, spot.z) + 1.15, spot.z)
					var hit: Array = sites.get_world_3d().direct_space_state.intersect_shape(ask, 4)
					if hit.any(func(h: Dictionary) -> bool: return h.collider is StaticBody3D):
						shut += 1
						print("W   NO ROOM to stand for %s step %d stroke %d at %s (%s)" % [q.id, stage + 1, count, q.at, hit.map(func(h: Dictionary) -> String: return str(h.collider.get_parent().name))])
					var last: bool = stage == plan.size() - 1 and count == strokes - 1
					if last:                       # the job is finished, the next not begun
						e.done[q.id] = true
						if q.id == "river": e.polluted = true
						if q.id == "flow": e.polluted = false
						e.stage = 0
						e.count = 0
						Game.state.quest_index = Data.quests.size()
					elif count == strokes - 1:
						e.stage = stage + 1
						e.count = 0
					else: e.count = count + 1
					sites.previous = ""
					await f(2)
					var now := _look(sites.ground)
					var gap := _nearest(was, now, spot)
					if gap == INF: same += 1
					elif gap > NEAR: far += 1
					print("W %-12s step %d/%d stroke %d  %s  %d things  %s" % [q.id, stage + 1, plan.size(), count, "SAME        " if gap == INF else "new %5.1f m " % gap, now.size(), str(plan[stage][1]).left(50)])
					was = now
		else: e.done[q.id] = true
	print("W done, strokes that change nothing: ", same, ", that change something only further than ", NEAR, " m off: ", far, ", marks with no room to stand: ", shut)
	get_tree().quit(0)
