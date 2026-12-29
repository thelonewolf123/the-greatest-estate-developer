extends Node
# Estate builder: locked before the Ondol, places and breaks blocks with costs,
# digs clay with the shovel, and keeps every block through save and reload.
var main; var G; var fails := 0
func f(n: int) -> void:
	for i in n: await get_tree().physics_frame
func check(name: String, ok: bool, detail := "") -> void:
	print("T %s %s %s" % ["PASS" if ok else "FAIL", name, detail])
	if not ok: fails += 1
func boot(new_game: bool) -> void:
	if main: main.queue_free(); await f(5)
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	await f(20)
	main.menus._start(new_game)
	await f(30)
func _ready() -> void:
	G = get_tree().root.get_node("Game")
	G.use_test_save_root("test_builder")
	await boot(true)
	var b: Builder = Builder.get_instance()
	check("builder exists", b != null)
	b.toggle()
	check("locked before the ondol", not b.active)
	G.set_flag("ondol")
	b.toggle()
	check("opens after the ondol", b.active)
	var base := Vector3i(main.player.global_position.floor()) + Vector3i(4, 0, 0)
	var timber := int(b.stock().timber)
	var placed := 0
	for x in 3:
		for z in 3:
			if b.place_at(base + Vector3i(x, 0, z), 0): placed += 1
	check("placed nine planks", placed == 9 and b.block_count() == 9, str(placed))
	check("paid timber", int(b.stock().timber) == timber - 9)
	check("no double place", not b.place_at(base, 2))
	b.break_at(base)
	check("break refunds", b.block_count() == 8 and int(b.stock().timber) == timber - 8)
	b.place_at(base + Vector3i(0, 1, 0), 6)
	b.place_at(base + Vector3i(1, 1, 0), 7)
	# Collision: something falls onto the blocks and stops.
	var space = main.get_world_3d().direct_space_state
	var top := Vector3(base) + Vector3(1.5, 5, 1.5)
	var hit = space.intersect_ray(PhysicsRayQueryParameters3D.create(top, top + Vector3.DOWN * 10, 1))
	check("blocks collide", not hit.is_empty() and absf(hit.position.y - (base.y + 1.0)) < .05, str(hit.get("position")))
	# Dig: aim straight down at open ground beside Lloyd.
	var clay := int(b.stock().clay) + int(b.stock().stone)
	var p: Vector3 = main.player.global_position
	b.dig(p + Vector3(-3, 1.5, 0), Vector3.DOWN)
	check("dig gives clay or stone", int(b.stock().clay) + int(b.stock().stone) == clay + 1)
	var count := b.block_count()
	G.save()
	await boot(false)
	var b2: Builder = Builder.get_instance()
	check("blocks survive reload", b2 != null and b2.block_count() == count, str(b2.block_count() if b2 else -1))
	check("stock survives reload", int(b2.stock().timber) == timber - 9)
	print("T done, failures: ", fails)
	get_tree().quit(1 if fails else 0)
