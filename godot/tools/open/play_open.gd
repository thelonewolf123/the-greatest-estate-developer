extends Node
# Plays the open-world slice from the title with real input: walks, reads, looks
# for things, uses the lens, draws, hires, digs and carries. Logs every step
# with the minutes played. Ends at a given step (or when stuck).
#   godot --headless --fixed-fps 60 --path . res://tools/open/play_open.tscn -- [until] [seed=N] [keep=dir] [from=step] [shots=dir]
var G: Node
var main: Node
var p: Player
var S: OpenStory
var until := "cart"
var shots := ""
var from := ""                    ## start from a kept save of this step
var keep := ""                    ## folder to keep a save of every step in
var frames := 0
var rng := RandomNumberGenerator.new()
var problems := 0
var designs := {
	"floor": {"spacing": 1, "slab": 1, "firebox": 0, "joists": 1, "bed": 1},
	"street": {"width": 1, "base": 1, "surface": 1, "drain": 2, "culvert": 1},
	"bridge": {"piers": 1, "build": 1, "footing": 1, "height": 1, "width": 1, "nose": 1},
}
var choice_order := ["pay", "fair", "half", "push", "ask", "hire", "yes", "money"]
var bad := false                  ## sign the untouched sheet the first time, then do it properly
var signed_once := {}
var log_steps := []

func pf(n := 1) -> void:
	for i in n:
		await get_tree().physics_frame
		frames += 1
func secs(s: float) -> void: await pf(maxi(1, int(s * 60)))
func mins() -> float: return frames / 3600.0
func note(t: String) -> void: print("[%5.1f min] %s" % [mins(), t])
func fail(t: String) -> void:
	problems += 1
	note("PROBLEM " + t)
	if problems >= 8: print("PLAY FAILED"); get_tree().quit(1)

func shot(tag: String) -> void:
	if shots == "" or DisplayServer.get_name() == "headless": return
	RenderingServer.render_loop_enabled = true
	await RenderingServer.frame_post_draw
	await RenderingServer.frame_post_draw
	get_viewport().get_texture().get_image().save_png("%s/%s.png" % [shots, tag])
	RenderingServer.render_loop_enabled = false
	print("SHOT ", tag)

var _snapped := {}
## One still the first time a point is passed.
func snap_near(at: Vector3, r: float, tag: String) -> void:
	if shots == "" or _snapped.has(tag) or flat(p.global_position, at) > r: return
	_snapped[tag] = true
	await shot(tag)
func passing() -> void:
	await snap_near(Vector3(22, 0, -78), 5, "way_court")
	await snap_near(Vector3(-20, 0, -55), 16, "way_row")
	await snap_near(Vector3(-48, 0, 26), 5, "way_square")
	await snap_near(Vector3(-48, 0, 48), 6, "way_street")
	await snap_near(Vector3(-110, 0, 60), 10, "way_track")
	await snap_near(Vector3(-156, 0, 60), 6, "way_river")
	await snap_near(Vector3(-195, 0, 60), 6, "way_bridge")

func _axis(a: String, b: String, v: float) -> void:
	if v > .05: Input.action_press(a, clampf(v, 0, 1)); Input.action_release(b)
	elif v < -.05: Input.action_press(b, clampf(-v, 0, 1)); Input.action_release(a)
	else: Input.action_release(a); Input.action_release(b)
func steer(dir: Vector3) -> void:
	dir.y = 0
	if dir.length() < .01: release(); return
	dir = dir.normalized()
	var fw := dir.dot(main.rig.forward_flat())
	var rt := dir.dot(main.rig.right_flat())
	var m := maxf(absf(fw), absf(rt))
	_axis("move_forward", "move_back", fw / m)
	_axis("move_right", "move_left", rt / m)
func release() -> void:
	for a in ["move_forward", "move_back", "move_left", "move_right", "sprint"]: Input.action_release(a)
func flat(a: Vector3, b: Vector3) -> float: return Vector2(a.x - b.x, a.z - b.z).length()
func tap(action: String, n := 4) -> void:
	Input.action_press(action); await pf(n); Input.action_release(action); await pf(4)

func busy() -> bool: return main.dialogue.is_open()
func dialogue() -> void:
	var guard := 0
	while busy() and guard < 400:
		guard += 1
		release()
		var btns: Array = main.dialogue.find_children("*", "Button", true, false).filter(func(b): return b.is_visible_in_tree())
		if btns.size() > 0:
			var pick: Button = null
			for c in choice_order:
				for b in btns:
					if pick == null and b.pressed.get_connections().any(func(k): return k.callable.get_bound_arguments() == [c]): pick = b
			if pick == null: pick = btns[rng.randi() % btns.size()]
			pick.emit_signal("pressed")
			await pf(16)
			continue
		if frames % 5 == 0: await snap_near(p.global_position, 1, "talk_%s" % S.st().step)
		var words: int = main.dialogue._length
		await secs(1.0 + words / 22.0)            # reading speed
		await tap("advance")
	await pf(4)

## Walk to a point. `route`: points to pass first (stairs).
func walk(goal_fn: Callable, arrive: float, cap := 120.0, route := []) -> bool:
	var t := 0.0
	var path := PackedVector3Array()
	var idx := 0
	var repath := 0.0
	var check: Vector3 = p.global_position
	var ct := 0.0
	var still := 0
	for r in route:
		var g := 0
		if flat(p.global_position, r) > 12: await walk(func(): return r, 3.0)
		while flat(p.global_position, r) > .7 and g < 900:
			if busy(): await dialogue()
			steer(r - p.global_position); await pf(); g += 1
		if g >= 900: fail("cannot reach waypoint %s from %s" % [str(r), str(p.global_position)])
	while t < cap:
		if busy(): await dialogue(); continue
		var goal: Vector3 = goal_fn.call()
		if goal == Vector3.INF: release(); return false
		if flat(p.global_position, goal) <= arrive: release(); return true
		repath -= 1.0 / 60
		if repath <= 0:
			repath = 1.5; path = PackedVector3Array() if p.global_position.y > 8.0 and goal.y > 8.0 else OpenRoute.find(p.global_position, goal); idx = 0
		while idx < path.size() and flat(p.global_position, path[idx]) < 1.1: idx += 1
		var to: Vector3 = (path[idx] if idx < path.size() else goal) - p.global_position
		if flat(p.global_position, goal) > 14: Input.action_press("sprint")
		else: Input.action_release("sprint")
		steer(to)
		ct += 1.0 / 60
		if ct >= 1.0:
			ct = 0
			if flat(p.global_position, check) < .35:
				still += 1
				if still == 1:          # step round whatever it is, as anyone would
					for a in ["move_left", "move_right"][rng.randi() % 2].split(","): Input.action_press(a); await pf(26); Input.action_release(a)
				if still == 4:
					fail("stuck at %s heading for %s (%.1f m)" % [str(p.global_position), str(goal), flat(p.global_position, goal)])
					var q := PhysicsShapeQueryParameters3D.new(); var sh := SphereShape3D.new(); sh.radius = 1.2; q.shape = sh
					q.transform = Transform3D(Basis(), p.global_position + Vector3(0, .9, 0)); q.exclude = [p.get_rid()]
					for hit in p.get_world_3d().direct_space_state.intersect_shape(q, 12):
						var o: Object = hit.collider
						note("   touching %s %s" % [o.get_path() if o is Node else str(o), str(o.global_position) if o is Node3D else ""])
				if still >= 4: Input.action_press("jump"); await pf(8); Input.action_release("jump")
				if still > 8: return false
			else: still = 0
			check = p.global_position
		await pf(); t += 1.0 / 60
		if shots != "": await passing()
	release()
	fail("walk timed out %.1f m from goal %s, me %s" % [flat(p.global_position, goal_fn.call()), str(goal_fn.call()), str(p.global_position)])
	return false

func face(at: Vector3) -> void:
	main.rig.yaw = atan2(-(at.x - p.global_position.x), -(at.z - p.global_position.z))
	await pf(3)

## Press the interact key once the prompt for `use` is the one on offer.
func use(i: Interactable, tries := 40, quiet := false) -> bool:
	var it: Interactor = p.find_children("*", "Interactor", true, false)[0]
	for n in tries:
		if busy() or not is_instance_valid(i): return true
		if it.current == i:
			await tap("interact", 4 + int(i.hold_time * 62))
			return true
		steer(i.global_position - p.global_position) if flat(i.global_position, p.global_position) > minf(1.6, i.radius * .7) else release()
		await pf(4)
	release()
	if quiet: return false
	fail("prompt never showed for '%s' at %s (me %s, offered %s)" % [i.prompt_text, str(i.global_position), str(p.global_position), it.current.prompt_text if it.current else "-"])
	return false

func talk(key: String) -> void:
	var a: Node3D = S.folk.actors[key]
	for attempt in 3:                       # in a crowd somebody else may answer first
		await walk(func(): return a.global_position, 2.0 if attempt == 0 else 1.2)
		if await use(a.use, 40, attempt < 2): break
		await secs(2.0)
	await dialogue()

func look(w: String) -> void:
	var guard := 0
	while str(S.st().step) == w + "_look" and guard < 14:
		guard += 1
		var next := S.site.nearest_finding(w)
		var target := ""
		for id in OpenWorks.FINDINGS[w]:
			if OpenSite.finding_at(w, id).distance_to(next) < .2: target = id
		await walk(func(): return next, 1.4)
		if not S.site._finds.has(target): break
		if not S.site._finds[target].use.enabled:
			await tap("skill"); await secs(.6); await snap_near(p.global_position, 1, "lens_" + w)
		if S.site._finds[target].use.enabled: await use(S.site._finds[target].use)
		else: fail("lens did not show " + target)
		await secs(2.0)
	if w == "floor" and not S.st().facts.has("nest_cleared") and S.site._finds.has("nest"):
		await walk(func(): return OpenSite.finding_at("floor", "nest"), 1.4)
		await use(S.site._finds.nest.use)
		await secs(1)
		if not S.st().facts.has("nest_cleared"): fail("nest not cleared")

func draw(w: String) -> void:
	var at := OpenSite.desk(w)
	await walk(func(): return at, 1.8)
	for c in S.site._root.get_children():
		if c is Interactable and c.prompt_text == "Draw " + OpenSite.NAMES[w]: await use(c)
	await pf(6)
	if not S.board.is_open(): fail("board did not open for " + w); return
	if bad and not signed_once.has(w):
		signed_once[w] = true
		for key in designs[w]: S.board._rows[key].buttons[int(OpenWorks.DEFAULTS[w][key])].emit_signal("pressed")
	else:
		for key in designs[w]: S.board._rows[key].buttons[int(designs[w][key])].emit_signal("pressed")
	await pf(20)
	await shot("board_" + w)
	if S.board._sign.disabled:          # can't afford it: find one that can be signed
		for d in _all(w):
			if int(OpenWorks.analyse(w, d, S.st().facts).worst) < OpenWorks.PASS: continue
			S.board.design = d.duplicate(); S.board._refresh()
			if not S.board._sign.disabled: note("cheaper drawing for %s: %s" % [w, str(d)]); break
	if S.board._sign.disabled:
		fail("cannot sign %s: %s (cash %d)" % [w, S.board._sign.text, S.st().cash]); S.board.close(); return
	S.board._sign.emit_signal("pressed")
	await pf(6)
	await dialogue()

func _all(w: String) -> Array:
	var out := [{}]
	for key in OpenWorks.OPTIONS[w]:
		var next := []
		for d in out:
			for i in OpenWorks.OPTIONS[w][key][1].size():
				var e: Dictionary = d.duplicate(); e[key] = i; next.append(e)
		out = next
	return out

func hire(keys: Array) -> void:
	for k in keys:
		if S.st().folk[k].crew: continue
		if OpenRules.can_hire(S.st(), k) != "": note("%s: %s" % [k, OpenRules.can_hire(S.st(), k)]); continue
		if S.folk.actors[k].global_position.y > 9 or not S.folk.actors[k].visible and flat(S.folk.actors[k].global_position, p.global_position) < 40: continue
		await talk(k)
		if S.st().folk[k].crew: note("hired %s at %d" % [k, S.st().folk[k].wage])
		elif not choice_order.is_empty(): fail("could not hire " + k)

func build(w: String) -> void:
	var guard := 0
	var hands := 0
	var acts := 0
	while str(S.st().step) == w + "_build" and guard < 400:
		guard += 1
		if busy(): await dialogue()
		var t := S.site.task()
		if t.is_empty(): await secs(1); continue
		var f := OpenRules.fraction(S.st(), w)
		if f > .25 and f < .36: await snap_near(p.global_position, 1, "build_%s_1" % w)
		if f > .6 and f < .75: await snap_near(p.global_position, 1, "build_%s_2" % w)
		if t.kind == "dig":
			await walk(func(): var n := S.site.task(); return n.at if n.has("at") else Vector3.INF, 1.6, 40)
			await face(t.at); await tap("attack"); await secs(.5)
		elif t.kind == "carry":
			if S.site.carrying == "":
				await walk(func(): return t.pile, 1.4, 40)
				await secs(.2); await use(S.site._pile_use)
				if S.site.carrying == "" and str(S.st().step) == w + "_build" and S.site.task().get("kind", "") == "carry": fail("did not pick up")
			else:
				await walk(func(): var n := S.site.task(); return n.at if n.has("at") else Vector3.INF, 1.4, 40)
				await secs(.2); await use(S.site._task_use); hands += 1
		else:
			await walk(func(): return t.at, 1.2, 40)
			await secs(.2); await use(S.site._task_use)
		acts += 1
		if w != "floor" and (hands >= 4 or acts > 16):        # done our share: let the crew work, fast
			if main.time_control.level < 3: await tap("time_speed")
			if main.time_control.is_night(Sim.world.clock.hour_f()): await sleep()
			await secs(2)
	if str(S.st().step) == w + "_build": fail("%s never finished (%.0f%%)" % [w, OpenRules.fraction(S.st(), w) * 100])
	main.time_control.set_level(0)

func sleep() -> void:
	var beds := [Vector3(6, 6, -105), Vector3(38, 6, -105)]
	if Sim.world.flags.estate.done.has("ondol"): beds = [Vector3(-48, 6, 4)]
	main.time_control.set_level(0)
	await walk(func(): return beds[0], 2.4, 90)
	await secs(.5)
	if main.time_control.rest_blocked() == "":
		await use(main.time_control._interact)
		var g := 0
		while main.time_control.resting and g < 2400: await pf(); g += 1
		note("slept; day %d %02d:00, %d silver" % [S.day(), S.hour(), S.st().cash])
	else: fail("could not sleep: " + main.time_control.rest_blocked())

func ask_javier(what: String) -> void:
	choice_order.push_front(what)
	await secs(1.5)
	await walk(func(): return S.javier.global_position, 1.8, 20)
	await secs(1)
	p.face_towards(S.javier.global_position)
	await use(S.javier.use)
	await dialogue()
	choice_order.pop_front()
	var g := 0
	while main.time_control.resting and g < 60 * 240:
		await pf(); g += 1
	note("waited; day %d %02d:00, %d silver, crew %d" % [S.day(), S.hour(), S.st().cash, OpenRules.crew(S.st()).size()])

func wait_until(day: int, hour: int) -> void:
	var g := 0
	while (S.day() < day or (S.day() == day and S.hour() < hour)) and g < 60:
		g += 1
		if busy(): await dialogue()
		if main.time_control.is_night(Sim.world.clock.hour_f()): await sleep()
		elif main.time_control.level < 3: await tap("time_speed")
		await secs(3)
	main.time_control.set_level(0)

var slot := ""

func _ready() -> void:
	if await boot():
		await run()
		finish()

func boot() -> bool:
	process_mode = Node.PROCESS_MODE_ALWAYS
	var args := OS.get_cmdline_user_args()
	if args.size() > 0: until = args[0]
	for a in args:
		if a.begins_with("from="): from = a.trim_prefix("from=")
		if a.begins_with("keep="): keep = a.trim_prefix("keep="); DirAccess.make_dir_recursive_absolute(keep)
		if a.begins_with("seed="): rng.seed = int(a.trim_prefix("seed="))
		if a == "bad": bad = true
		if a == "random": choice_order.clear()
		if a.begins_with("shots="): shots = a.trim_prefix("shots="); DirAccess.make_dir_recursive_absolute(shots)
	if shots != "": RenderingServer.render_loop_enabled = false     # software rendering is slow: draw only the stills
	G = get_tree().root.get_node("Game")
	var save_dir := "play_open_%d" % OS.get_process_id()
	G.use_test_save_root(save_dir)
	slot = ProjectSettings.globalize_path("user://test_saves/%s/saves/open.json" % save_dir)
	DirAccess.make_dir_recursive_absolute(slot.get_base_dir())
	if from != "" and DirAccess.copy_absolute("%s/%s.json" % [keep, from], slot) != OK: print("PLAY FAILED: no kept save"); get_tree().quit(1); return false
	main = load("res://scenes/main.tscn").instantiate()
	get_parent().add_child.call_deferred(main)
	for i in 20: await get_tree().physics_frame
	if from != "": main.menus._title_first.emit_signal("pressed")
	else: main.menus._on_new_game()              # the title's first button starts the novel
	for i in 20: await get_tree().physics_frame
	if G.mode != "open" or main.player == null: print("PLAY FAILED: title did not start the open world"); get_tree().quit(1); return false
	p = main.player
	S = main.story
	return true

func run() -> void:
	var last := ""
	var same := 0
	while str(S.st().step) != until and same < 4 and mins() < 200:
		var step := str(S.st().step)
		if step != last:
			if last != "": log_steps.append([last, mins()])
			note("STEP %s  |  %s  (day %d %02d:00, %d silver, rep %.0f)" % [step, S.objective().replace("\n", " / "), S.day(), S.hour(), S.st().cash, S.st().rep])
			last = step; same = 0
			if keep != "" and step != from:
				G.save(); DirAccess.copy_absolute(slot, "%s/%s.json" % [keep, step])
			await shot("step_%02d_%s" % [log_steps.size(), step])
		else: same += 1
		await dialogue()
		match step:
			"wake":
				for r in OpenStory.ROOM.slice(0, 4):
					if str(S.st().step) != "wake": break
					await walk(func(): return Vector3(r[1], r[2], r[3]), 1.3, 30)
					for n in S._nodes:
						if is_instance_valid(n) and n is Interactable and n.enabled and n.prompt_text == r[4]: await use(n)
					await secs(5)
				await secs(14)
			"javier":
				await walk(func(): return S.javier.global_position, 1.9, 30); await use(S.javier.use); await dialogue()
			"down":
				await walk(func(): return S.folk.actors.pell.global_position, 5.0, 60)
				await secs(1); await dialogue()
			"town": await walk(func(): return OpenTown.STAG + Vector3(0, 0, 4), 1.5); await secs(1); await dialogue()
			"wat": await talk("wat")
			"floor_look", "street_look", "bridge_look": await look(step.get_slice("_", 0))
			"floor_draw", "street_draw", "bridge_draw":
				if step == "bridge_draw": pass
				await draw(step.get_slice("_", 0))
			"floor_deal": await talk("bettany")
			"floor_hands": await hire(["dob", "tilda"])
			"floor_build", "street_build", "bridge_build":
				if step == "street_build": await hire(["corin", "joss", "sabeth", "hew"])
				await build(step.get_slice("_", 0))
			"floor_light":
				await walk(func(): return OpenTown.STAG + Vector3(1.0, 0, 2.6), 1.2); await secs(.4)
				if S._nodes.size(): await use(S._nodes[0])
				await dialogue()
			"cart", "street_open": await talk("garrick")
			"street_money": await talk("odile")
			"ferry": await talk("wenna")
			"tobiah": await talk("tobiah")
			"cross": await talk("elspeth")
			"calm": await ask_javier("wait"); await secs(3); await dialogue()
			"storm":
				if S.fight.nearest(16.0): await snap_near(p.global_position, 1, "storm_fight"); await fight(70)
				var t := S.site.task()
				if t.has("at"): await walk(func(): return t.at, 1.3, 60, [Vector3(-162, 0, 60)] if p.global_position.x > -163 else []); await secs(.4); await use(S.site._task_use)
			"after": await secs(30); await dialogue()
			"pay":
				if S.st().cash >= int(S.st().get("instalment", 300)): await talk("pell")
				else: await ask_javier("evening"); await secs(1)
			"done": break
		await pf(10)
	if keep != "": G.save(); DirAccess.copy_absolute(slot, "%s/%s.json" % [keep, S.st().step])

func finish() -> void:
	note("END at %s, day %d %02d:00, %d silver, rep %.0f, problems %d" % [S.st().step, S.day(), S.hour(), S.st().cash, S.st().rep, problems])
	print("PLAY ", "OK" if problems == 0 and reached() else "FAILED")
	for f in DirAccess.get_files_at(slot.get_base_dir()): DirAccess.remove_absolute(slot.get_base_dir() + "/" + f)
	get_tree().quit(0 if problems == 0 else 1)

func reached() -> bool: return str(S.st().step) == until

## Fight whatever is about: guard as it strikes, cut when it's over or behind.
func fight(cap := 60.0) -> void:
	var F: OpenFight = S.fight
	var t := 0.0
	while t < cap:
		var foe := F.nearest(20.0)
		if foe == null: break
		if busy(): await dialogue()
		var d := flat(foe.global_position, p.global_position)
		var s: String = foe.state
		var about_to: bool = (s == "ATTACK" and foe._time_in_state < .13) or (s == "CHARGING" and d < 4.4) or (s == "WINDUP" and foe._time_in_state > .33)
		if about_to and d < 5.0:
			release()
			Input.action_press("lock_on"); await pf(16); Input.action_release("lock_on"); t += .27
		elif s == "STUNNED" or (d < 2.6 and s in ["RECOVER", "HURT", "CHASE"]):
			if d > 1.9: steer(foe.global_position - p.global_position); await pf(3); t += .05
			else: release()
			main.rig.yaw = atan2(-(foe.global_position.x - p.global_position.x), -(foe.global_position.z - p.global_position.z))
			await tap("attack", 2); await pf(4); t += .16
		elif d > 7.0: steer(foe.global_position - p.global_position); await pf(2); t += .03
		else: release(); await pf(2); t += .03
	release()
	if F.nearest(20.0): fail("still fighting after %.0f s (hp %.0f)" % [cap, G.state.hp])
