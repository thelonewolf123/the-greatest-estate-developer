extends Node
# Prints ground heights, and what stands on the ground, along a line: x0 z0 x1 z1 [steps]
func _ready() -> void:
	var a := OS.get_cmdline_user_args()
	var w := World.new()
	w.name = "World"
	add_child(w)
	await get_tree().physics_frame
	Game.world = w
	var n := int(a[4]) if a.size() > 4 else 20
	var p := Vector2(float(a[0]), float(a[1]))
	var q := Vector2(float(a[2]), float(a[3]))
	var out := []
	for i in n + 1:
		var c := p.lerp(q, i / float(n))
		out.append("%.0f,%.0f:%.2f" % [c.x, c.y, w.height_at(c.x, c.y)])
	print(" ".join(out))
	for i in 3: await get_tree().physics_frame
	var space := w.get_world_3d().direct_space_state
	for i in n + 1:
		var c := p.lerp(q, i / float(n))
		var y := w.height_at(c.x, c.y) + 1.0
		var s := PhysicsShapeQueryParameters3D.new()
		var ball := SphereShape3D.new(); ball.radius = .5; s.shape = ball
		s.transform.origin = Vector3(c.x, y, c.y)
		for hit in space.intersect_shape(s, 3): print("  %s at %.1f,%.1f" % [hit.collider.get_path(), c.x, c.y])
	get_tree().quit()
