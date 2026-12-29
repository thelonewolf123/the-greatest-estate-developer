extends Node
# Camera smoothness: walk forward at a 144 Hz frame rate (physics stays 60 Hz)
# and measure how evenly the first-person camera advances each frame.
# A camera that follows the raw physics body jumps 0, 1 or 2 ticks per frame.
var main; var G
func _ready() -> void:
	G = get_tree().root.get_node("Game")
	G.use_test_save_root("test_smooth")
	Engine.max_fps = 144
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	for i in 30: await get_tree().process_frame
	main.menus._start(true)
	for i in 60: await get_tree().process_frame
	main.story.process_mode = Node.PROCESS_MODE_DISABLED
	var p = main.player
	p.teleport(main.world.place_position("road") + Vector3(0, 1, 0))
	main.rig.yaw = 0
	for i in 30: await get_tree().process_frame
	Input.action_press("move_forward")
	for i in 60: await get_tree().process_frame
	var steps: Array[float] = []
	var last: Vector3 = main.rig.global_position
	for i in 240:
		await get_tree().process_frame
		var now: Vector3 = main.rig.global_position
		steps.append(Vector2(now.x - last.x, now.z - last.z).length())
		last = now
	Input.action_release("move_forward")
	var mean := 0.0
	for s in steps: mean += s
	mean /= steps.size()
	var dev := 0.0
	var zero := 0
	for s in steps:
		dev += (s - mean) * (s - mean)
		if s < mean * 0.2: zero += 1
	dev = sqrt(dev / steps.size())
	print("SMOOTH mean step %.4f m, spread %.4f m (%.0f%%), frozen frames %d of %d" % [mean, dev, 100.0 * dev / maxf(mean, 1e-6), zero, steps.size()])
	get_tree().quit(0 if dev / maxf(mean, 1e-6) < 0.35 else 1)
