extends Node
## First Instalment: where each townsperson stands at each hour, and whether that spot is
## inside a wall, a table or someone else. Prints FOLK lines and a count.
##   godot --headless res://tools/check_folk.tscn
func f(n: int) -> void:
	for i in n: await get_tree().physics_frame
func _ready() -> void:
	get_tree().root.get_node("Game").use_test_save_root("check_folk")
	var main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(30)
	Game.mode = "open"
	main.menus._start(true)
	await f(90)
	var folk = get_tree().get_first_node_in_group("open_folk")
	if folk == null:
		for n in main.find_children("*", "", true, false):
			if n.has_method("_spot_now") and "actors" in n: folk = n
	var space := get_viewport().world_3d.direct_space_state
	var bad := 0
	for hour in [7, 9, 12, 15, 18, 21]:
		var spots := {}
		for key in folk.actors:
			var a = folk.actors[key]
			folk._assign(a, folk._spot_now(key, hour))
			spots[key] = a.goal
		for key in spots:
			var at: Vector3 = spots[key]
			var y: float = at.y if at.y > 9.0 else folk._ground(at).y
			var q := PhysicsShapeQueryParameters3D.new()
			var cap := CapsuleShape3D.new(); cap.radius = .25; cap.height = 1.4
			q.shape = cap
			q.transform = Transform3D(Basis(), Vector3(at.x, y + 1.05, at.z))
			var why := []
			for hit in space.intersect_shape(q, 4):
				if hit.collider is CharacterBody3D or _person(hit): continue
				why.append("inside " + _what(hit))
			for other in spots:
				if str(other) > str(key) and Vector2(at.x - spots[other].x, at.z - spots[other].z).length() < .7 and absf(at.y - spots[other].y) < 1.0: why.append("on top of " + other)
			if not why.is_empty():
				bad += 1
				print("FOLK %02d %-10s %-6s %s %s" % [hour, key, folk.actors[key].spot, at.snapped(Vector3.ONE * .1), ", ".join(why)])
	for spot in [["pell", "@23.4,-97.4,-1.6"], ["baron", "@20.6,-98.6,1.2"], ["baroness", "@20.5,-96.6,1.7"], ["grummet", "@23.3,-95.0,-1.8"]]:
		var a = folk.actors[spot[0]]
		folk._assign(a, spot[1])
		var q := PhysicsShapeQueryParameters3D.new()
		var cap := CapsuleShape3D.new(); cap.radius = .25; cap.height = 1.4
		q.shape = cap
		q.transform = Transform3D(Basis(), Vector3(a.goal.x, folk._ground(a.goal).y + 1.05, a.goal.z))
		for hit in space.intersect_shape(q, 4):
			if hit.collider is CharacterBody3D or _person(hit): continue
			bad += 1
			print("FOLK hall %-10s inside %s" % [spot[0], _what(hit)])
	print("FOLK checked, problems: ", bad)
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
