extends "res://tools/open/play_open.gd"
# Plays the small troubles and the fights with real input, from a kept save.
#   godot --headless --fixed-fps 60 --path . res://tools/open/play_side.tscn -- fight,well,... from=calm keep=/tmp/keep [shots=dir]

func reached() -> bool: return true

func run() -> void:
	if from != "": await secs(1); await dialogue()
	for what in until.split(","):
		note("--- " + what)
		await call("do_" + what)
		await pf(20)

func do_fight() -> void:
	var at := Vector3(-20, 6, 32)
	p.teleport(at + Vector3(0, .3, 0)); S.javier.teleport(at + Vector3(1.5, .3, 0))
	await secs(1)
	S.side.spawn_gravelbacks(at + Vector3(0, 0, 14), 2)
	await secs(.5)
	await shot("beast_boulder")
	await walk(func(): return at + Vector3(0, 0, 11), 1.5, 20)
	await secs(.8)
	await shot("beast_awake")
	var was: float = G.state.hp
	if shots != "":
		for i in 14:
			await secs(.35); await shot("beast_fight_%02d" % i)
			Input.action_press("lock_on") if i % 3 == 0 else Input.action_release("lock_on")
			if i % 3 == 1: await tap("attack", 2)
		Input.action_release("lock_on")
	await fight(90)
	note("hp %.0f -> %.0f, parries %d, xp %d, level %d" % [was, G.state.hp, int(S.st().flags.get("parries", 0)), int(S.st().flags.get("sword_xp", 0)), S.fight.level()])

func do_lesson() -> void:
	p.teleport(Vector3(-20, 6.3, 32)); S.javier.teleport(Vector3(-18.5, 6.3, 32)); S.st().flags["lesson_day"] = 0
	await secs(1.5)
	choice_order.push_front("lesson")
	p.face_towards(S.javier.global_position)
	await use(S.javier.use); await dialogue()
	choice_order.pop_front()
	var g := 0
	while S.fight.spar and g < 3600:
		g += 1
		await pf()
		if S.javier.arm.move == "c" and S.javier.arm.at < .4 and not Input.is_action_pressed("lock_on"): Input.action_press("lock_on"); await shot("lesson_guard")
		if S.javier.arm.move == "": Input.action_release("lock_on")
		if S.javier.arm.move == "raise" and g % 9 == 0: await snap_near(p.global_position, 1, "lesson_raise")
	Input.action_release("lock_on")
	note("lesson: parries %d, xp %d" % [int(S.st().flags.get("parries", 0)), int(S.st().flags.get("sword_xp", 0))])
	if int(S.st().flags.get("parries", 0)) < 3: fail("the lesson didn't take")

# --- the ten side jobs --------------------------------------------------------------------

func go(at: Vector3, arrive := 1.4, cap := 150.0) -> void:
	await walk(func(): return at, arrive, cap)
	await secs(.2)
func side_use(id: String, n := 0) -> void:
	var list: Array = S.side._uses.get(id, []).filter(func(u): return is_instance_valid(u) and not u.is_queued_for_deletion())
	if list.size() <= n: fail("%s: nothing to use at step '%s'" % [id, S.side.at(id)]); return
	var u: Interactable = list[n]
	await walk(func(): return u.global_position if is_instance_valid(u) else Vector3.INF, 1.3)
	await secs(.2); await use(u); await secs(.3); await dialogue()
## Keys the builder listens for as events rather than polling.
func key(action: String) -> void:
	for down in [true, false]:
		var e := InputEventAction.new()
		e.action = action
		e.pressed = down
		Input.parse_input_event(e)
		await pf(3)
func expect(id: String, step: String) -> void:
	if S.side.at(id) != step: fail("%s is at '%s', not '%s'" % [id, S.side.at(id), step])
	else: note("%s: %s  (%d silver)  %s" % [id, step, S.st().cash, S.side.line(id)])
func at_hour(h: int) -> void:
	if S.hour() >= h and S.hour() < 22: return
	S._wait_for(S.day() + (0 if S.hour() < h else 1), h)
	var g := 0
	while main.time_control.resting and g < 9000: await pf(); g += 1

func do_well() -> void:
	await at_hour(8)
	await talk("maud"); expect("well", "look")
	await side_use("well"); expect("well", "trace")
	await tap("skill"); await secs(.6); await shot("side_well_lens"); expect("well", "dig")
	await go(OpenSideProps.MOUND, 1.7); await face(OpenSideProps.MOUND)
	for i in 7:
		if S.side.at("well") == "dig": await tap("attack"); await secs(.6)
	expect("well", "root"); await shot("side_well_root")
	await side_use("well"); expect("well", "tell"); await secs(3); await shot("side_well_full")
	await talk("maud"); expect("well", "done")

func do_forge() -> void:
	await talk("harl"); expect("forge", "look")
	await side_use("forge"); expect("forge", "build")
	for i in 4:
		await side_use("forge", 0)
		if S.side.carry != "stone": fail("no stone in hand")
		if i == 1: await shot("side_forge_build")
		await side_use("forge", 1)
	expect("forge", "tell"); await secs(4)
	await talk("harl"); expect("forge", "done")

func do_fiddle() -> void:
	choice_order.push_front("mend")
	await talk("perrin"); expect("fiddle", "parts")
	choice_order.pop_front()
	await talk("sabeth"); await talk("linus"); expect("fiddle", "bench")
	for i in 3: await side_use("fiddle"); await secs(.4)
	expect("fiddle", "give")
	await talk("perrin"); expect("fiddle", "done"); await shot("side_fiddle")

func do_goat() -> void:
	await at_hour(10)
	await talk("pim"); expect("goat", "up"); await shot("side_goat")
	# Stack a step the way a player would: look at the ground, place, look at the block, place.
	await go(Vector3(-22.5, 6, 31.0), .8)
	await key("build_mode"); await secs(.4)
	var B := Builder.get_instance()
	if not B.active: fail("the builder would not open"); return
	for cell in [Vector3i(-23, 6, 34), Vector3i(-23, 7, 34), Vector3i(-23, 6, 33)]:
		if not B.place_at(cell, B.selected): fail("could not place a block at %s" % str(cell))
		await secs(.3)
	await shot("side_goat_steps")
	await key("build_mode")
	var tries := 0
	while p.global_position.y < 9.3 and tries < 6:
		tries += 1
		await go(Vector3(-22.5, 6, 31.3), .5)
		for hop in [Vector3(-22.5, 7, 33.5), Vector3(-22.5, 8, 34.5), Vector3(-23.2, 9.4, 36.8)]:
			Input.action_press("jump"); steer(hop - p.global_position); await pf(6)
			var g := 0
			while g < 70 and (flat(p.global_position, hop) > .45 or not p.is_on_floor()):
				steer(hop - p.global_position) if flat(p.global_position, hop) > .3 else release()
				await pf(); g += 1
			Input.action_release("jump"); release(); await pf(8)
	if p.global_position.y < 9.3: fail("never got onto the shed (y %.1f)" % p.global_position.y); return
	await use(S.side._uses.goat[0]); await secs(.3)
	if S.side.carry != "goat": fail("no goat"); return
	await shot("side_goat_carry")
	steer(Vector3(0, 0, -1)); await secs(1.0); release(); await secs(.6)
	await talk("pim"); expect("goat", "done")

func do_bread() -> void:
	await at_hour(8)
	await talk("nessa"); expect("bread", "measure"); await shot("side_bread")
	for i in 4: await side_use("bread", 0)
	expect("bread", "jack")
	await side_use("bread", 0); expect("bread", "jack")          # the wrong corner first
	await side_use("bread", 3); await dialogue(); expect("bread", "done")

func do_tilda() -> void:
	await at_hour(8)
	await talk("tilda"); expect("tilda", "walls")
	for i in 3: await side_use("tilda", 0)
	expect("tilda", "say"); await shot("side_walls")
	await talk("tilda"); expect("tilda", "bench")
	await go(OpenSide.BENCH + Vector3(0, 0, -4.4), .8)
	await key("build_mode"); await secs(.3)
	var B := Builder.get_instance()
	for i in 8: B.place_at(Vector3i(6 + i % 4, 6 + i / 4, 38), B.selected); await secs(.2)
	await secs(1); await shot("side_bench"); await dialogue(); expect("tilda", "done")

func do_scales() -> void:
	await at_hour(9)
	await talk("ottilie"); expect("scales", "weigh")
	await side_use("scales"); expect("scales", "pan"); await shot("side_scales")
	await side_use("scales"); expect("scales", "face")
	await talk("cosmo"); expect("scales", "done")

func do_lamps() -> void:
	await at_hour(18)
	await talk("jory"); expect("lamps", "fund")
	await talk("odile"); expect("lamps", "light")
	var g := 0
	while S.side.at("lamps") == "light" and g < 14:
		g += 1
		await side_use("lamps", 0)
		if g == 6: await shot("side_lamps")
	await dialogue(); expect("lamps", "done"); await shot("side_lamps_done")

func do_mortar() -> void:
	await at_hour(8)
	await talk("hew"); expect("mortar", "wall")
	await side_use("mortar"); expect("mortar", "hunt"); await shot("side_wall")
	await go(Vector3(-78, 6, -26), 1.5)
	await go(OpenSide.CLAY + Vector3(9, 0, 1), 1.5); await shot("side_clay")
	await go(OpenSide.CLAY + Vector3(4, 0, 0), 1.5, 12)
	await fight(110); expect("mortar", "tell")
	note("hp %.0f, parries %d, level %d, knocked %d" % [G.state.hp, int(S.st().flags.get("parries", 0)), S.fight.level(), int(S.st().flags.get("knocked", 0))])
	await talk("hew"); expect("mortar", "done")

func do_letters() -> void:
	await at_hour(10)
	await talk("wenna"); expect("letters", "carry")
	await talk("elspeth"); await talk("padric")
	await side_use("letters"); expect("letters", "tell"); await shot("side_letterbox")
	await talk("wenna"); expect("letters", "done")

func do_reload() -> void:
	G.save()
	var f := FileAccess.open(slot, FileAccess.READ)
	var d: Dictionary = JSON.parse_string(f.get_as_text())
	note("saved with %d side jobs, %d done" % [S.st().side.size(), S.side.done_count()])
	if not str(d).contains("side_now"): fail("side jobs missing from the save")

## What a frame costs: script time everywhere, draw calls when there is a screen.
func do_perf() -> void:
	for row in [["manor hall", Vector3(22, 6.3, -92)], ["square", Vector3(-48, 6.3, 28)], ["street", Vector3(-48, 6.3, 60)], ["inside the Stag", Vector3(-48, 6.3, 6)], ["river", Vector3(-150, 8, 61)], ["farside", Vector3(-240, 9, 61)]]:
		p.teleport(row[1]); await secs(2)
		var t := 0.0
		var ph := 0.0
		for i in 60:
			await get_tree().process_frame
			t += Performance.get_monitor(Performance.TIME_PROCESS); ph += Performance.get_monitor(Performance.TIME_PHYSICS_PROCESS)
		if shots != "":
			RenderingServer.render_loop_enabled = true
			for i in 3: await RenderingServer.frame_post_draw
		note("%s: process %.2f ms, physics %.2f ms, nodes %d, draw calls %d, triangles %dk" % [row[0], t / 60 * 1000, ph / 60 * 1000, Performance.get_monitor(Performance.OBJECT_NODE_COUNT),
			RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_DRAW_CALLS_IN_FRAME), RenderingServer.get_rendering_info(RenderingServer.RENDERING_INFO_TOTAL_PRIMITIVES_IN_FRAME) / 1000])
		RenderingServer.render_loop_enabled = shots == ""

func do_eyes() -> void:
	p.teleport(Vector3(-20, 6.3, 32)); await secs(1)
	for g in S.side.spawn_gravelbacks(Vector3(-20, 6, 37), 1, "", false): g._set_state(Enemy.State.ALERT)
	main.rig.yaw = PI
	await tap("view_mode"); await secs(1.2); await shot("eyes_ready")
	await tap("attack", 2); await secs(.12); await shot("eyes_cut")
	Input.action_press("lock_on"); await secs(.4); await shot("eyes_guard"); Input.action_release("lock_on")
	await tap("view_mode")

## The main story up to a step, then whatever jobs the town has going.
func do_story() -> void:
	var was := until
	until = OS.get_environment("STORY_TO") if OS.has_environment("STORY_TO") else "done"
	await super.run()
	until = was

## Leaves three jobs half done and keeps the save as "mid"; do_after_reload picks them up from it.
func do_half() -> void:
	await at_hour(8)
	await talk("harl"); await side_use("forge")
	for i in 2: await side_use("forge", 0); await side_use("forge", 1)
	await talk("hew"); await side_use("mortar"); expect("mortar", "hunt")
	await talk("nessa"); await side_use("bread", 0)
	G.save(); DirAccess.copy_absolute(slot, keep + "/mid.json")

func do_after_reload() -> void:
	note("reloaded: %s" % S.side.now_line())
	if int(S.st().side.forge.n) != 2 or S._row()[0] != "calm": fail("the save lost its place")
	var beasts := get_tree().get_nodes_in_group("enemies").filter(func(e): return e is Gravelback).size()
	if beasts != 3: fail("%d gravelbacks after a reload, not 3" % beasts)
	for i in 2: await side_use("forge", 0); await side_use("forge", 1)
	expect("forge", "tell"); await talk("harl"); expect("forge", "done")
	for i in 3: await side_use("bread", 0)
	expect("bread", "jack")

## Losing a fight: carried home, a little poorer, everything still in place.
func do_lose() -> void:
	p.teleport(Vector3(-20, 6.3, 32)); await secs(1)
	var cash: int = S.st().cash
	for g in S.side.spawn_gravelbacks(Vector3(-20, 6, 37), 2, "", false): g._set_state(Enemy.State.ALERT)
	G.state.hp = 6.0
	var g := 0
	while not S.st().flags.has("knocked") and g < 3600: await pf(); g += 1
	await secs(1)
	note("knocked down: hp %.0f, %d silver (was %d), at %s" % [G.state.hp, S.st().cash, cash, str(p.global_position.snapped(Vector3.ONE))])
	if not S.st().flags.has("knocked") or p.input_locked or G.state.hp < 50: fail("did not come round")
	if p.global_position.distance_to(Vector3(-20, 6, 32)) < 12: fail("came round among them")
