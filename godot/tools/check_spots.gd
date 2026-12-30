extends Node
## Every novel quest spot and work point: is it on walkable ground the player
## can reach from the quest's place? Prints the ones that are not.
## Nothing solid stands on the spot: a ray from 2.6 m up lands on the floor.
func _clear(p: Vector3) -> bool:
	var space := get_viewport().world_3d.direct_space_state
	var q := PhysicsRayQueryParameters3D.create(p + Vector3(0, 2.6, 0), p + Vector3(0, -1.5, 0))
	q.exclude = [Game.player.get_rid()] if Game.player else []
	var hit := space.intersect_ray(q)
	return hit.is_empty() or float(hit.position.y) < p.y + 0.35


func _ready() -> void:
	get_tree().root.get_node("Game").use_test_save_root("check_spots")
	var main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	for i in 30: await get_tree().physics_frame
	Game.mode = "novel"
	main.menus._start(true)
	for i in 60: await get_tree().physics_frame
	var bad := 0
	for q in Data.quests:
		var base: Vector3 = main.world.place_position(q.at)
		var plan: Array = Game.Estate.plan(q.id) if q.get("type") == "project" else []
		for k in plan.size():
			var step: Array = plan[k]
			var n := Game.Estate.step_count(step)
			for c in n:
				var off: Vector2 = Game.Estate.step_offset(str(q.id), step, c)
				var p := Vector3(base.x + off.x, 0, base.z + off.y)
				if q.has("floor"): continue  # upstairs, checked by the campaign test
				p.y = main.world.height_at(p.x, p.z)
				var ok := _clear(p)
				if not ok:
					bad += 1
					print("BLOCKED %s step %d.%d '%s' at %s" % [q.id, k, c, step[1], p])
	# The townspeople's jobs: where each client stands and where the work is, with room for a body.
	var body := CapsuleShape3D.new()
	body.radius = .32
	body.height = 1.3
	var ask := PhysicsShapeQueryParameters3D.new()
	ask.shape = body
	ask.collision_mask = 1
	for j: Dictionary in Data.raw.get("jobs", []):
		var spots := []                              # homes: check_staging, with the people themselves
		for step: Array in j.steps: spots.append([step[1], step[2]])
		for s: Array in spots:
			if s[1] is not Array: continue
			var b: Vector3 = main.world.place_position(s[1][0])
			var p := Vector3(b.x + s[1][1][0], 0, b.z + s[1][1][1])
			p.y = main.world.height_at(p.x, p.z)
			ask.transform.origin = p + Vector3.UP * 1.15
			var hit: Array = main.get_world_3d().direct_space_state.intersect_shape(ask, 4).filter(func(h: Dictionary) -> bool: return h.collider is StaticBody3D)
			if hit.is_empty() and main.nav.is_walkable(p): continue
			bad += 1
			print("BLOCKED job %s '%s' at %s: %s" % [j.id, s[0], p, hit.map(func(h: Dictionary) -> String: return str(h.collider.get_path()).right(60))])
	print("SPOTS checked, blocked: ", bad)
	for place in []:
		var b: Vector3 = main.world.place_position(place)
		var free := []
		for dx in range(-6, 7):
			for dz in range(-6, 7):
				var p := Vector3(b.x + dx, 0, b.z + dz)
				p.y = main.world.height_at(p.x, p.z)
				if main.nav.is_walkable(p) and not main.nav.find_path(b, p).is_empty(): free.append("%d,%d" % [dx, dz])
		print("FREE ", place, " ", " ".join(free))
	get_tree().quit()
