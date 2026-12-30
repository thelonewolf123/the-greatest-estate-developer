class_name Turning
extends Node3D
## Turns waterwheels, shafts and screws while somebody is near enough to see it.
const SEEN := 90.0

var parts := []                            ## [node, axis in its own frame, radians a second]


func turn(node: Node3D, axis: Vector3, speed: float) -> void:
	if node == null: return
	node.physics_interpolation_mode = Node.PHYSICS_INTERPOLATION_MODE_OFF        # moved every frame, not by physics
	parts.append([node, axis, speed])


func _process(delta: float) -> void:
	var eye := get_viewport().get_camera_3d()
	if eye == null or eye.global_position.distance_squared_to(global_position) > SEEN * SEEN: return
	for p: Array in parts: (p[0] as Node3D).rotate_object_local(p[1], float(p[2]) * delta)
