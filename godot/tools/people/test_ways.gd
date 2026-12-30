extends Node
## Stands in the busy places, in the novel and in the open world, and watches everyone who is near: how
## often is somebody inside something solid, or inside somebody else, and does anybody get stuck?
##   godot --headless --fixed-fps 30 --path . res://tools/people/test_ways.tscn -- [novel|open] [place ...] [show]
const PLACES := {
	"hall": [Vector3(22, 6.4, -86.5), [8.0, 12.0, 20.0]],
	"tavern": [Vector3(-48, 6.4, 5.5), [12.0, 19.0]],
	"street": [Vector3(-48, 6.4, 58), [8.0, 13.0, 18.5]],
	"square": [Vector3(-48, 6.4, 24), [9.0, 16.0]],
	"court": [Vector3(22, 6.4, -72), [10.0]],
	"row": [Vector3(-22, 6.4, -40), [15.0]],
	"yard": [Vector3(-52, 6.4, -78), [9.0]],
	"west": [Vector3(-280, 9.4, -128), [11.0]],
}
const SECONDS := 40.0
const REACH := 45.0
var main: Node
var failed := 0
var show := false
var _shape := CapsuleShape3D.new()


func _ready() -> void:
	RenderingServer.render_loop_enabled = false
	_shape.radius = .16
	_shape.height = 1.1
	var args := Array(OS.get_cmdline_user_args())
	show = "show" in args
	var modes := ["novel", "open"].filter(func(m: String) -> bool: return m in args)
	if modes.is_empty(): modes = ["novel", "open"]
	var places := PLACES.keys().filter(func(p: String) -> bool: return p in args)
	if places.is_empty(): places = PLACES.keys()
	Game.use_test_save_root("ways_%d" % OS.get_process_id())
	for mode: String in modes:
		main = load("res://scenes/main.tscn").instantiate()
		get_parent().add_child.call_deferred(main)
		for i in 20: await get_tree().physics_frame
		Game.mode = mode
		main._start(true)
		for i in 60: await get_tree().physics_frame
		for q in get_tree().get_nodes_in_group("dialogue"): if q.has_method("skip"): q.skip()
		if mode == "novel" and Game.story.has_method("debug_jump"): Game.story.debug_jump("contract")
		for place: String in places:
			if mode == "open" and place == "west": continue
			for hour: float in PLACES[place][1]: await _watch(mode, place, PLACES[place][0], hour)
		main.queue_free()
		for i in 10: await get_tree().process_frame
	print("ways: %d problems" % failed)
	get_tree().quit(1 if failed else 0)


func _watch(mode: String, place: String, at: Vector3, hour: float) -> void:
	Sim.world.clock.set_hour(hour)
	var folk := get_tree().get_first_node_in_group("open_folk")
	if folk: folk.refresh()
	main.player.teleport(at)
	for i in 90: await get_tree().physics_frame
	var solid := {}
	var bumped := {}
	var looks := 0
	var who := {}
	var trail := {}
	var stuck := {}
	var walked := 0.0
	var was := {}
	var crowd := Crowd.here.spent
	var before: Array = Ways.here.spent.duplicate()
	for t in int(SECONDS * 5):
		for i in 6: await get_tree().physics_frame
		var people := _people(at)
		looks += people.size()
		for a: Node3D in people:
			var key := _name(a)
			who[key] = true
			if was.has(key): walked += was[key].distance_to(a.global_position)
			was[key] = a.global_position
			var into := _inside(a)
			if into != "":
				if not solid.has(key): solid[key] = [0, into, a.global_position]
				solid[key][0] += 1
			for b: Node3D in people + [main.player]:
				if a.get_instance_id() < b.get_instance_id() and a.global_position.distance_to(b.global_position) < .34:
					var pair := key + " & " + _name(b)
					bumped[pair] = int(bumped.get(pair, 0)) + 1
			var clip: String = (a as CreatureModel).current if a is CreatureModel else Crowd.here.members.filter(func(m): return m.root == a)[0].clip
			if clip in ["Walk", "Run", "CarryWalk"]:
				var row: Array = trail.get(key, [a.global_position, 0])
				if row[0].distance_to(a.global_position) > .5: row = [a.global_position, 0]
				else: row[1] += 1
				trail[key] = row
				if row[1] > 15: stuck[key] = a.global_position      # three seconds on the spot, legs still going
			else: trail.erase(key)
	var n := 0
	for k in solid: n += solid[k][0]
	var m := 0
	for k in bumped: m += bumped[k]
	var ok := looks > 0 and n * 200 <= looks and m * 100 <= looks and stuck.size() * 33 <= who.size()
	if not ok: failed += 1
	print("%s %s %s %04.1fh: %d people, inside something solid %.2f%% of looks (%d of them), inside each other %.2f%%, stuck %d, walked %d m, a frame costs %d + %d + %d µs, the crowd %d" % ["PASS" if ok else "FAIL", mode, place, hour, who.size(), 100.0 * n / maxi(1, looks), solid.size(), 100.0 * m / maxi(1, looks), stuck.size(), walked, _each(before, 0), _each(before, 1), _each(before, 2), (Crowd.here.spent - crowd) / (SECONDS * 30.0)])
	if show:
		for k in solid: print("    %s in %s ×%d at %s" % [k, solid[k][1], solid[k][0], solid[k][2]])
		for k in bumped: print("    %s ×%d" % [k, bumped[k]])
		for k in stuck: print("    stuck: %s at %s" % [k, stuck[k]])


## Microseconds a frame since `before`: reading the map, finding ways, walking.
func _each(before: Array, i: int) -> float:
	return (Ways.here.spent[i] - before[i]) / (SECONDS * 30.0)


func _people(at: Vector3) -> Array:
	var got: Array = get_tree().root.find_children("*", "CreatureModel", true, false).filter(func(n: Node) -> bool:
		var m := n as CreatureModel
		return m.is_visible_in_tree() and m.figure != null and m.global_position.distance_to(at) < REACH and not main.player.is_ancestor_of(m) and not str(m.current) in ["Sit", "SitTalk", "StandUp"])
	for m in Crowd.here.members:                 # those further off have no model of their own just now
		if m.out and not m.whole and m.seat == Vector3.INF and m.root.global_position.distance_to(at) < REACH: got.append(m.root)
	return got


func _name(a: Node3D) -> String:
	var up: Node = a
	while up and up != main and not (up is NPC or str(up.name).begins_with("Townsperson") or up is Crowd.Asker or str(up.name).begins_with("Folk_") or up is OpenCompanion or up is Player): up = up.get_parent()
	if up and up != main: return str(up.name)
	if not a is CreatureModel: return str(a.name)
	return "%s#%d" % [str((a as CreatureModel).figure.id) if "id" in (a as CreatureModel).figure else a.name, a.get_instance_id() % 10000]


## What the middle of a person's body is inside of, "" for nothing.
func _inside(a: Node3D) -> String:
	var q := PhysicsShapeQueryParameters3D.new()
	q.shape = _shape
	q.transform = Transform3D(Basis.IDENTITY, a.global_position + Vector3.UP * .95)
	q.collision_mask = 1
	for hit in a.get_world_3d().direct_space_state.intersect_shape(q, 6):
		var body: Object = hit.collider
		if body is StaticBody3D or body is AnimatableBody3D:
			var up: Node = body
			var path := str(up.name)
			while up.get_parent() and up.get_parent() != main and path.length() < 60:
				up = up.get_parent()
				path = str(up.name) + "/" + path
			var owner_id: int = (body as CollisionObject3D).shape_find_owner(hit.shape)
			var size := ""
			var sh: Shape3D = (body as CollisionObject3D).shape_owner_get_shape(owner_id, 0)
			if sh is BoxShape3D: size = str((sh as BoxShape3D).size)
			return path + " " + size
	return ""
