extends Node
## Where each story person stands in each chapter of the novel: on open, walkable ground,
## not inside a wall or a table, and not on top of anybody else. Prints STAGE lines and a count.
##   godot --headless res://tools/check_staging.tscn
func f(n: int) -> void:
	for i in n: await get_tree().physics_frame
func _ready() -> void:
	get_tree().root.get_node("Game").use_test_save_root("check_staging")
	var main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(30)
	Game.mode = "novel"
	main.menus._start(true)
	await f(40)
	var director: NPCDirector = main.find_children("*", "NPCDirector", true, false)[0]
	var space := get_viewport().world_3d.direct_space_state
	var bad := 0
	for qi in Data.quests.size():
		Game.state.quest_index = qi
		var spots := {}
		director._taken.clear()
		for id in Data.raw.npcs:
			var e := director._choose_entry(Data.npc(id))
			if e.is_empty() or e.has("y"): continue
			var at: Vector3 = director._clear(director._ground(main.world.place_position(str(e.at)) + director._offset(e.get("offset", []))))
			director._taken.append(at)
			spots[id] = at
		for id in spots:
			var at: Vector3 = spots[id]
			var why := []
			if not main.nav.is_walkable(at): why.append("not walkable")
			var q := PhysicsShapeQueryParameters3D.new()
			var cap := CapsuleShape3D.new(); cap.radius = .3; cap.height = 1.6
			q.shape = cap
			q.transform = Transform3D(Basis(), Vector3(at.x, Game.height_at(at.x, at.z) + 1.25, at.z))
			q.collision_mask = 1
			for hit in space.intersect_shape(q, 4):
				var c = hit.collider
				if c is CharacterBody3D or _person(hit): continue
				if c.get_parent() and c.get_parent().name in ["Terrain", "Ground"]: continue
				why.append("inside " + _what(hit))
			for other in spots:
				if other != id and str(other) > str(id) and at.distance_to(spots[other]) < .9: why.append("on top of " + other)
			if not why.is_empty():
				bad += 1
				print("STAGE %-12s %-10s %s" % [Data.quests[qi].id, id, ", ".join(why)])
	# Nothing in the story sends Lloyd into a house whose rooms come with the second
	# download (assets/models/later): until it lands, those doors are barred.
	var later := {}
	for f in DirAccess.get_files_at("res://assets/models/later"):
		if f.ends_with("_in.res"): later[f.get_slice("_", 0)] = true
	var spots := []
	for q in Data.quests:
		spots.append([q.id + " place", main.world.place_position(str(q.get("at", "manor")))])
		if q.get("type") == "project":
			var plan: Array = Game.Estate.plan(str(q.id))
			for step in plan:
				var count := int(step[3]) if step.size() > 3 else 1
				for i in count:
					var off: Vector2 = Game.Estate.step_offset(str(q.id), step, i)
					var at: Vector3 = main.world.place_position(str(q.at)) + Vector3(off.x, 0, off.y)
					if not q.has("floor"): spots.append([q.id + " / " + str(step[1]), at])
	for j in Data.raw.get("jobs", []):
		spots.append([j.id + " client", main.world.place_position(str(j.home[0])) + Vector3(j.home[1][0], 0, j.home[1][1])])
		for st in j.steps:
			spots.append([j.id + " / " + str(st[1]), main.world.place_position(str(st[2][0])) + Vector3(st[2][1][0], 0, st[2][1][1])])
	var indoors := 0
	for sp in spots:
		var b := OpenRoute.inside(sp[1])
		if b < 0: continue
		var kind := str(Game.world.meta.buildings[b][0])
		indoors += 1
		if later.has(kind.get_slice("_", 0)) or later.has(kind):
			bad += 1
			print("STAGE barred door: %s is inside a %s" % [sp[0], kind])
	print("STAGING %d spots, %d indoors; kinds that wait for the second download: %s" % [spots.size(), indoors, ", ".join(later.keys())])
	print("STAGING checked, problems: ", bad)
	get_tree().quit()


## The named piece a hit belongs to (one big body holds many shapes).
func _what(hit: Dictionary) -> String:
	var c = hit.collider
	if c is CollisionObject3D:
		var owner_id: int = c.shape_find_owner(int(hit.shape))
		var o = c.shape_owner_get_owner(owner_id)
		if o is CollisionShape3D:
			var sh: Shape3D = o.shape
			var size := ""
			if sh is BoxShape3D: size = str((sh as BoxShape3D).size.snapped(Vector3.ONE * .1))
			elif sh is CylinderShape3D: size = "r%.1f h%.1f" % [sh.radius, sh.height]
			return "%s %s at %s" % [sh.get_class(), size, (o as Node3D).global_position.snapped(Vector3.ONE * .1)]
	return str(c.name)


## Somebody's own body (people carry a capsule now), not a wall or a table.
func _person(hit: Dictionary) -> bool:
	var c = hit.collider
	if c is CollisionObject3D:
		var o = c.shape_owner_get_owner(c.shape_find_owner(int(hit.shape)))
		return o is CollisionShape3D and (o as CollisionShape3D).shape is CapsuleShape3D
	return false
