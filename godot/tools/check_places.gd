extends Node
## Does anything the places' dressing put down stand in somebody's way?
##   godot --headless --path godot res://tools/check_places.tscn
## 1. nothing with a body on a country road or where a quest is worked,
## 2. a walker's capsule fits all along the paths between the story's places.
var bad := 0


func _ready() -> void:
	Game.use_test_save_root("check_places")
	var world := World.new()
	add_child(world)
	world.add_child(preload("res://scripts/world/frontera.gd").new())
	var nav := Nav.new()
	add_child(nav)
	await get_tree().physics_frame
	await get_tree().physics_frame
	var roads := World.roads().get_image()
	var spots := {}
	var path_of: Array[Vector3] = []
	for c in Data.raw.chapters:
		for q in c.quests:
			var p := world.place_position(q.at)
			path_of.append(p)
			for step in q.get("plan", []):
				var list: Array = step[2] if step[2] is Array and step[2][0] is Array else [step[2]]
				for o in list:
					if o is Array and absf(o[0]) < 60 and absf(o[1]) < 60 and not q.has("floor"): spots["%s %s" % [q.id, o]] = p + Vector3(o[0], 0, o[1])
	for site in world.find_children("*", "SiteDressing", true, false):
		for col: CollisionShape3D in site._body.get_children():
			var size: Vector3 = (col.shape as BoxShape3D).size
			var near := 99.0
			for a in [-.5, 0, .5]:
				for b in [-.5, 0, .5]:
					var p: Vector3 = col.global_transform * Vector3(size.x * a, 0, size.z * b)
					near = minf(near, roads.get_pixel(clampi(roundi(p.x) + 600, 0, 1200), clampi(roundi(p.z) + 600, 0, 1200)).r * 7.97)
			if near < 2.4: _tell("on the road", col.global_position, size)
			for id in spots:
				var q: Vector3 = col.global_transform.affine_inverse() * (spots[id] + Vector3.UP * .8)
				if Vector2(maxf(absf(q.x) - size.x * .5, 0), maxf(absf(q.z) - size.z * .5, 0)).length() < .7 and absf(q.y) < size.y * .5 + 1: _tell("at work point " + id, col.global_position, size)
	var body := CapsuleShape3D.new()
	body.radius = .34
	body.height = 1.5
	var ask := PhysicsShapeQueryParameters3D.new()
	ask.shape = body
	ask.collision_mask = 1
	var space := get_viewport().world_3d.direct_space_state
	var done := {}
	for i in path_of.size() - 1:
		var key := [path_of[i], path_of[i + 1]]
		if done.has(key): continue
		done[key] = true
		var path := nav.find_path(path_of[i], path_of[i + 1], 2000)
		for k in path.size() - 1:
			var n := ceili(path[k].distance_to(path[k + 1]) / .7)
			for j in n:
				var p := path[k].lerp(path[k + 1], float(j) / n)
				p.y = Game.height_at(p.x, p.z) + 1.35
				ask.transform = Transform3D(Basis.IDENTITY, p)
				for hit in space.intersect_shape(ask, 4):
					if hit.collider.get_parent() is SiteDressing: _tell("across a path", p, Vector3.ZERO)
	print("check_places: %d in the way" % bad)
	get_tree().quit(1 if bad else 0)


func _tell(what: String, at: Vector3, size: Vector3) -> void:
	bad += 1
	print("  %s: %.1f, %.1f  %s" % [what, at.x, at.z, size])
